"""Stage 2: Fiche de voeux conflict detection, balanced load suggestion, and approval gate."""

from __future__ import annotations

from collections import defaultdict

from app.schemas.domain import (
    AllocationConflict,
    Course,
    ProposedAllocation,
    Session,
    StudentGroup,
    TeacherProfile,
    TeacherWish,
    VoeuxReviewReport,
)


def build_teacher_profiles(wishes: list[TeacherWish]) -> list[TeacherProfile]:
    """Consolidate per-teacher effective human-aware constraints from CSV wishes."""
    profiles: dict[str, TeacherProfile] = {}
    for w in wishes:
        if w.teacher_id in profiles:
            continue
        notes = [f"max {w.max_teaching_days} days/week ({w.priority})"]
        if w.lives_far:
            notes.append(f"long-commute flag active ({w.earliest_start}--{w.latest_end}, no address stored)")
        else:
            notes.append(f"window {w.earliest_start}--{w.latest_end}")
        if w.unavailable_slots:
            notes.append(f"unavailable: {', '.join(w.unavailable_slots)}")

        profiles[w.teacher_id] = TeacherProfile(
            teacher_id=w.teacher_id,
            teacher_label=w.teacher_label,
            teacher_category=w.teacher_category,
            faculty_id=w.faculty_id,
            home_department=w.home_department,
            max_teaching_days=w.max_teaching_days,
            lives_far=w.lives_far,
            earliest_start=w.earliest_start,
            latest_end=w.latest_end,
            preferred_days=list(w.preferred_days),
            unavailable_slots=list(w.unavailable_slots),
            priority=w.priority,
            effective_rules_note="; ".join(notes),
        )
    return list(profiles.values())


def review_voeux(
    courses: list[Course],
    wishes: list[TeacherWish],
    groups: list[StudentGroup],
) -> VoeuxReviewReport:
    """Detect overlapping teacher claims and uncovered courses; propose balanced allocations."""
    profiles = build_teacher_profiles(wishes)
    groups_by_cohort: dict[str, list[StudentGroup]] = defaultdict(list)
    for g in groups:
        groups_by_cohort[g.cohort_id].append(g)

    wishes_by_key: dict[tuple[str, str], list[TeacherWish]] = defaultdict(list)
    for w in wishes:
        for stype in w.session_types:
            wishes_by_key[(w.course_code, stype)].append(w)

    conflicts: list[AllocationConflict] = []
    proposed: list[ProposedAllocation] = []
    teacher_load: dict[str, int] = defaultdict(int)
    teacher_td_eq: dict[str, float] = defaultdict(float)
    profile_map = {p.teacher_id: p for p in profiles}
    statutory_td_eq_cap = {"permanent": 9.0, "admin_post": 4.5, "vacataire": 6.0}

    for course in courses:
        cohort_groups = groups_by_cohort.get(course.cohort_id, [])
        num_groups = max(1, len(cohort_groups))

        required_specs = []
        if course.cours_per_week > 0:
            required_specs.append(("Cours", course.cours_per_week))
        if course.td_per_week > 0:
            required_specs.append(("TD", course.td_per_week * num_groups))
        if course.tp_per_week > 0:
            required_specs.append(("TP", course.tp_per_week * num_groups))

        for stype, session_count in required_specs:
            candidates = sorted(
                wishes_by_key.get((course.course_code, stype), []),
                key=lambda x: (x.rank, teacher_load[x.teacher_id], x.teacher_id),
            )
            if not candidates:
                conflicts.append(
                    AllocationConflict(
                        course_code=course.course_code,
                        session_type=stype,
                        issue_type="uncovered",
                        teacher_ids=[],
                        message=f"No teacher requested {course.course_code} ({stype}).",
                    )
                )
                continue

            top_rank = candidates[0].rank
            top_claimants = [c for c in candidates if c.rank == top_rank]
            had_conflict = len(top_claimants) > 1
            if had_conflict:
                conflicts.append(
                    AllocationConflict(
                        course_code=course.course_code,
                        session_type=stype,
                        issue_type="overlap_claim",
                        teacher_ids=[c.teacher_id for c in top_claimants],
                        message=(
                            f"Overlapping rank-{top_rank} claim on {course.course_code} ({stype}) "
                            f"by {', '.join(c.teacher_id for c in top_claimants)}."
                        ),
                    )
                )

            # Balance load among top claimants (or pick lowest-load backup for TD/TP)
            chosen = min(top_claimants, key=lambda c: (teacher_load[c.teacher_id], c.teacher_id))
            teacher_load[chosen.teacher_id] += session_count
            # Decree 08-130 / 24-103: 1h30 Cours = 2.25 TD-eq hours; 1h30 TD/TP = 1.50 TD-eq hours
            td_eq_per_session = 2.25 if stype == "Cours" else 1.5
            teacher_td_eq[chosen.teacher_id] += session_count * td_eq_per_session
            proposed.append(
                ProposedAllocation(
                    course_code=course.course_code,
                    session_type=stype,
                    assigned_teacher_id=chosen.teacher_id,
                    assigned_teacher_label=chosen.teacher_label,
                    reason=(
                        f"Rank {chosen.rank} wish; balanced load ({teacher_load[chosen.teacher_id]} sessions, "
                        f"{teacher_td_eq[chosen.teacher_id]:.2f}h TD-eq)"
                        if not had_conflict
                        else f"Resolved rank-{top_rank} overlap by selecting lower-load teacher ({chosen.teacher_id})"
                    ),
                    had_conflict=had_conflict,
                )
            )

    overtime_map: dict[str, float] = {}
    for tid, hours in teacher_td_eq.items():
        cat = profile_map[tid].teacher_category if tid in profile_map else "permanent"
        cap = statutory_td_eq_cap.get(cat, 9.0)
        overtime_map[tid] = round(max(0.0, hours - cap), 2)

    return VoeuxReviewReport(
        conflicts=conflicts,
        proposed_allocations=proposed,
        teacher_profiles=profiles,
        teacher_load_sessions=dict(teacher_load),
        teacher_load_td_eq_hours={k: round(v, 2) for k, v in teacher_td_eq.items()},
        teacher_overtime_td_eq_hours=overtime_map,
        approved=False,
    )


def approve_and_build_sessions(
    courses: list[Course],
    groups: list[StudentGroup],
    review: VoeuxReviewReport,
    approved: bool,
    manual_overrides: dict[tuple[str, str], str] | None = None,
) -> list[Session]:
    """Enforce the Department Head approval gate and materialize teaching sessions."""
    if not approved:
        raise PermissionError(
            "Department Head approval is required before generating scheduling sessions."
        )

    overrides = manual_overrides or {}
    alloc_map: dict[tuple[str, str], str] = {
        (a.course_code, a.session_type): a.assigned_teacher_id for a in review.proposed_allocations
    }
    alloc_map.update(overrides)

    # Verify all required course/session types now have an approved teacher
    missing = []
    for c in courses:
        for stype, count in (("Cours", c.cours_per_week), ("TD", c.td_per_week), ("TP", c.tp_per_week)):
            if count > 0 and (c.course_code, stype) not in alloc_map:
                missing.append(f"{c.course_code} ({stype})")
    if missing:
        raise ValueError(f"Cannot approve pedagogical load; uncovered sessions remain: {', '.join(missing)}")

    groups_by_cohort: dict[str, list[StudentGroup]] = defaultdict(list)
    for g in groups:
        groups_by_cohort[g.cohort_id].append(g)

    sessions: list[Session] = []
    for course in courses:
        cohort_groups = groups_by_cohort.get(course.cohort_id, [])
        if not cohort_groups:
            continue
        total_cohort_students = sum(g.student_count for g in cohort_groups)

        # Whole-cohort lectures (Cours)
        for idx in range(1, course.cours_per_week + 1):
            sessions.append(
                Session(
                    session_id=f"{course.course_code}_COURS_{idx}",
                    faculty_id=course.faculty_id,
                    department_id=course.department_id,
                    cohort_id=course.cohort_id,
                    home_zone=course.home_zone,
                    course_code=course.course_code,
                    course_title=course.title,
                    session_type="Cours",
                    teacher_id=alloc_map[(course.course_code, "Cours")],
                    group_ids=[g.group_id for g in cohort_groups],
                    student_count=total_cohort_students,
                    required_room_type="Cours",
                    required_equipment="Projector",
                    allowed_days=list(course.allowed_days),
                )
            )

        # Per-group TD sessions
        for g in cohort_groups:
            for idx in range(1, course.td_per_week + 1):
                sessions.append(
                    Session(
                        session_id=f"{course.course_code}_TD_{g.group_id}_{idx}",
                        faculty_id=course.faculty_id,
                        department_id=course.department_id,
                        cohort_id=course.cohort_id,
                        home_zone=course.home_zone,
                        course_code=course.course_code,
                        course_title=course.title,
                        session_type="TD",
                        teacher_id=alloc_map[(course.course_code, "TD")],
                        group_ids=[g.group_id],
                        student_count=g.student_count,
                        required_room_type="TD",
                        required_equipment="Whiteboard",
                        allowed_days=list(course.allowed_days),
                    )
                )

            # Per-group TP sessions (strict equipment matching)
            for idx in range(1, course.tp_per_week + 1):
                sessions.append(
                    Session(
                        session_id=f"{course.course_code}_TP_{g.group_id}_{idx}",
                        faculty_id=course.faculty_id,
                        department_id=course.department_id,
                        cohort_id=course.cohort_id,
                        home_zone=course.home_zone,
                        course_code=course.course_code,
                        course_title=course.title,
                        session_type="TP",
                        teacher_id=alloc_map[(course.course_code, "TP")],
                        group_ids=[g.group_id],
                        student_count=g.student_count,
                        required_room_type="TP",
                        required_equipment=course.tp_equipment,
                        allowed_days=list(course.allowed_days),
                    )
                )

    return sessions
