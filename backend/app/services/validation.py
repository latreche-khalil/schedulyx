"""Pre-solve input and structural feasibility validation."""

from __future__ import annotations

from collections import defaultdict

from app.schemas.domain import (
    Room,
    Session,
    TeacherProfile,
    TimeSlot,
    ValidationIssue,
    ValidationReport,
)


def is_room_compatible(session: Session, room: Room) -> bool:
    if room.capacity < session.student_count:
        return False
    # Smart anti-waste rule: small lectures (e.g., 25-student Master Cours) may use regular TD rooms
    # instead of wasting a 150-seat amphitheater, while TP labs remain strictly equipment-matched.
    if session.required_room_type == "Cours":
        return room.room_type in {"Cours", "TD"}
    if room.room_type != session.required_room_type:
        return False
    if session.required_equipment and room.equipment != session.required_equipment:
        return False
    return True


def is_slot_allowed_for_session(slot: TimeSlot, session: Session) -> bool:
    if session.allowed_days and slot.day not in session.allowed_days:
        return False
    return True


def is_slot_allowed_for_teacher(slot: TimeSlot, teacher: TeacherProfile | None) -> bool:
    if teacher is None:
        return True
    if slot.slot_id in teacher.unavailable_slots:
        return False
    if teacher.priority == "hard":
        if slot.start_time < teacher.earliest_start:
            return False
        if slot.end_time > teacher.latest_end:
            return False
    return True


def validate_scheduling_inputs(
    sessions: list[Session],
    rooms: list[Room],
    time_slots: list[TimeSlot],
    teachers: list[TeacherProfile],
) -> ValidationReport:
    issues: list[ValidationIssue] = []
    teacher_map = {t.teacher_id: t for t in teachers}

    # Check duplicate IDs
    if len({r.room_id for r in rooms}) != len(rooms):
        issues.append(ValidationIssue(severity="error", code="DUP_ROOM", message="Duplicate room_id detected."))
    if len({s.session_id for s in sessions}) != len(sessions):
        issues.append(ValidationIssue(severity="error", code="DUP_SESSION", message="Duplicate session_id detected."))
    if len({t.slot_id for t in time_slots}) != len(time_slots):
        issues.append(ValidationIssue(severity="error", code="DUP_SLOT", message="Duplicate slot_id detected."))

    teacher_counts: dict[str, int] = defaultdict(int)
    group_counts: dict[str, int] = defaultdict(int)

    for sess in sessions:
        teacher_counts[sess.teacher_id] += 1
        for gid in sess.group_ids:
            group_counts[gid] += 1

        compat_rooms = [r for r in rooms if is_room_compatible(sess, r)]
        if not compat_rooms:
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="NO_COMPATIBLE_ROOM",
                    message=(
                        f"Session {sess.session_id} ({sess.student_count} students, "
                        f"type={sess.required_room_type}, equip={sess.required_equipment}) "
                        f"has zero compatible rooms across the entire faculty."
                    ),
                )
            )

        teacher = teacher_map.get(sess.teacher_id)
        valid_pairs = sum(
            1
            for r in compat_rooms
            for sl in time_slots
            if sl.slot_id not in r.unavailable_slots
            and is_slot_allowed_for_session(sl, sess)
            and is_slot_allowed_for_teacher(sl, teacher)
        )
        if compat_rooms and valid_pairs == 0:
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="NO_AVAILABLE_PAIR",
                    message=f"Session {sess.session_id} has no available (slot, room) pair for teacher {sess.teacher_id}.",
                )
            )

    for tid, needed in teacher_counts.items():
        teacher = teacher_map.get(tid)
        avail = sum(1 for sl in time_slots if is_slot_allowed_for_teacher(sl, teacher))
        if needed > avail:
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="TEACHER_OVERLOADED",
                    message=f"Teacher {tid} has {needed} sessions but only {avail} available time slots.",
                )
            )

    for gid, needed in group_counts.items():
        if needed > len(time_slots):
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="GROUP_OVERLOADED",
                    message=f"Student group {gid} has {needed} sessions exceeding {len(time_slots)} weekly slots.",
                )
            )

    has_errors = any(i.severity == "error" for i in issues)
    return ValidationReport(is_valid=not has_errors, issues=issues)
