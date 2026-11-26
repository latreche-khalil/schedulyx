"""CSV/Excel data importer and normalizer (faculty-agnostic, zero-PII)."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.schemas.domain import Course, Room, StudentRecord, TeacherWish, TimeSlot


def _split_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [item.strip() for item in str(raw).replace(",", ";").split(";") if item.strip()]


def _parse_bool(raw: Any) -> bool:
    return str(raw or "").strip().lower() in {"true", "1", "yes", "oui", "vrai"}


def _read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Required CSV file not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_time_slots(path: Path) -> list[TimeSlot]:
    return [
        TimeSlot(
            slot_id=r["slot_id"].strip(),
            day=r["day"].strip(),
            day_index=int(r["day_index"]),
            slot_index=int(r["slot_index"]),
            start_time=r["start_time"].strip(),
            end_time=r["end_time"].strip(),
            period=r["period"].strip(),
        )
        for r in _read_csv_rows(path)
    ]


def load_rooms(path: Path) -> list[Room]:
    return [
        Room(
            room_id=r["room_id"].strip(),
            name=r["name"].strip(),
            faculty_id=(r.get("faculty_id") or "FAC_EXACT").strip(),
            home_department=r["home_department"].strip(),
            building_zone=r["building_zone"].strip(),
            capacity=int(r["capacity"]),
            room_type=r["room_type"].strip(),
            equipment=(r.get("equipment") or "Whiteboard").strip(),
            unavailable_slots=_split_list(r.get("unavailable_slots")),
        )
        for r in _read_csv_rows(path)
    ]


def load_courses(path: Path) -> list[Course]:
    return [
        Course(
            course_code=r["course_code"].strip(),
            title=r["title"].strip(),
            faculty_id=(r.get("faculty_id") or "FAC_EXACT").strip(),
            department_id=r["department_id"].strip(),
            cohort_id=r["cohort_id"].strip(),
            home_zone=r["home_zone"].strip(),
            cours_per_week=int(r.get("cours_per_week") or 0),
            td_per_week=int(r.get("td_per_week") or 0),
            tp_per_week=int(r.get("tp_per_week") or 0),
            tp_equipment=(r.get("tp_equipment") or "").strip(),
            allowed_days=_split_list(r.get("allowed_days")),
        )
        for r in _read_csv_rows(path)
    ]


def load_students(path: Path) -> list[StudentRecord]:
    return [
        StudentRecord(
            student_code=r["student_code"].strip(),
            synthetic_name=r["synthetic_name"].strip(),
            faculty_id=(r.get("faculty_id") or "FAC_EXACT").strip(),
            department_id=r["department_id"].strip(),
            cohort_id=r["cohort_id"].strip(),
            level=r["level"].strip(),
        )
        for r in _read_csv_rows(path)
    ]


def load_teacher_wishes(path: Path) -> list[TeacherWish]:
    wishes: list[TeacherWish] = []
    for r in _read_csv_rows(path):
        lives_far = _parse_bool(r.get("lives_far"))
        earliest = (r.get("earliest_start") or "").strip()
        latest = (r.get("latest_end") or "").strip()
        if not earliest:
            earliest = settings.far_commute_earliest_start if lives_far else "08:00"
        if not latest:
            latest = settings.far_commute_latest_end if lives_far else "17:00"

        max_days_raw = (r.get("max_teaching_days") or "").strip()
        max_days = int(max_days_raw) if max_days_raw else settings.default_max_teaching_days

        cat_raw = (r.get("teacher_category") or "permanent").strip().lower()
        teacher_cat = cat_raw if cat_raw in {"permanent", "admin_post", "vacataire"} else "permanent"

        wishes.append(
            TeacherWish(
                wish_id=r["wish_id"].strip(),
                teacher_id=r["teacher_id"].strip(),
                teacher_label=(r.get("teacher_label") or r["teacher_id"]).strip(),
                teacher_category=teacher_cat,
                faculty_id=(r.get("faculty_id") or "FAC_EXACT").strip(),
                home_department=r["home_department"].strip(),
                course_code=r["course_code"].strip(),
                session_types=_split_list(r.get("session_types")),
                rank=int(r.get("rank") or 1),
                max_teaching_days=max_days,
                lives_far=lives_far,
                earliest_start=earliest,
                latest_end=latest,
                preferred_days=_split_list(r.get("preferred_days")),
                unavailable_slots=_split_list(r.get("unavailable_slots")),
                priority=((r.get("priority") or "soft").strip().lower()),
            )
        )
    return wishes


def load_faculty_dataset(data_dir: Path | None = None) -> dict[str, list[Any]]:
    base = data_dir or settings.data_dir
    return {
        "time_slots": load_time_slots(base / "time_slots.csv"),
        "rooms": load_rooms(base / "rooms.csv"),
        "courses": load_courses(base / "courses.csv"),
        "students": load_students(base / "students_cohort.csv"),
        "wishes": load_teacher_wishes(base / "fiche_de_voeux.csv"),
    }
