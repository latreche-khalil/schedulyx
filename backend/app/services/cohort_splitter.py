"""Stage 1: Capacity-aware alphabetical cohort splitter."""

from __future__ import annotations

import math
from collections import defaultdict

from app.schemas.domain import Course, Room, StudentGroup, StudentRecord


def _max_safe_capacity_for_cohort(
    cohort_id: str,
    courses: list[Course],
    rooms: list[Room],
    default_max_size: int = 25,
) -> int:
    """Compute the tightest room/lab workstation cap required by any TD/TP course of this cohort."""
    cohort_courses = [c for c in courses if c.cohort_id == cohort_id]
    required_caps: list[int] = []

    for course in cohort_courses:
        if course.tp_per_week > 0:
            tp_rooms = [
                r.capacity
                for r in rooms
                if r.room_type == "TP"
                and (not course.tp_equipment or r.equipment == course.tp_equipment)
            ]
            if tp_rooms:
                # Guarantee every group fits even in the smallest compatible TP lab
                required_caps.append(min(tp_rooms))
        if course.td_per_week > 0:
            td_rooms = [r.capacity for r in rooms if r.room_type == "TD"]
            if td_rooms:
                required_caps.append(min(td_rooms))

    return min(required_caps) if required_caps else default_max_size


def split_cohorts_alphabetically(
    students: list[StudentRecord],
    courses: list[Course],
    rooms: list[Room],
    override_max_group_size: int | None = None,
) -> list[StudentGroup]:
    """Partition each specialty cohort alphabetically into balanced groups <= safe room/lab capacity.

    Handles arbitrary or prime cohort sizes (e.g., 103 students with 25-seat labs -> 5 groups of
    21, 21, 21, 20, 20) so no group ever overflows its laboratory workstation ceiling.
    """
    by_cohort: dict[str, list[StudentRecord]] = defaultdict(list)
    for st in students:
        by_cohort[st.cohort_id].append(st)

    groups: list[StudentGroup] = []
    for cohort_id in sorted(by_cohort.keys()):
        cohort_students = sorted(
            by_cohort[cohort_id], key=lambda s: (s.synthetic_name.upper(), s.student_code)
        )
        total = len(cohort_students)
        if total == 0:
            continue

        cap = override_max_group_size or _max_safe_capacity_for_cohort(cohort_id, courses, rooms)
        num_groups = max(1, math.ceil(total / cap))
        base_size, remainder = divmod(total, num_groups)

        idx = 0
        for g_num in range(1, num_groups + 1):
            size = base_size + (1 if g_num <= remainder else 0)
            chunk = cohort_students[idx : idx + size]
            idx += size

            first_letter = chunk[0].synthetic_name[0].upper()
            last_letter = chunk[-1].synthetic_name[0].upper()
            alpha_range = f"{first_letter}--{last_letter}" if first_letter != last_letter else first_letter
            sample = chunk[0]

            groups.append(
                StudentGroup(
                    group_id=f"{cohort_id}_G{g_num}",
                    cohort_id=cohort_id,
                    faculty_id=sample.faculty_id,
                    department_id=sample.department_id,
                    name=f"{cohort_id} G{g_num} ({alpha_range})",
                    alphabetical_range=alpha_range,
                    student_count=len(chunk),
                    student_codes=[s.student_code for s in chunk],
                )
            )

    return groups
