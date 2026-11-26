"""Core Pydantic v2 domain models for SCHEDULYX X (faculty-agnostic by design)."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class TimeSlot(BaseModel):
    slot_id: str
    day: str
    day_index: int = Field(ge=0, le=6)
    slot_index: int = Field(ge=0, le=10)
    start_time: str
    end_time: str
    period: Literal["Morning", "Afternoon"]


class Room(BaseModel):
    room_id: str
    name: str
    faculty_id: str = "FAC_EXACT"
    home_department: str
    building_zone: str
    capacity: int = Field(gt=0)
    room_type: str  # Cours, TD, TP, etc. (CSV-driven)
    equipment: str = "Whiteboard"
    unavailable_slots: list[str] = Field(default_factory=list)


class Course(BaseModel):
    course_code: str
    title: str
    faculty_id: str = "FAC_EXACT"
    department_id: str
    cohort_id: str
    home_zone: str
    cours_per_week: int = Field(ge=0, default=1)
    td_per_week: int = Field(ge=0, default=1)
    tp_per_week: int = Field(ge=0, default=0)
    tp_equipment: str = ""
    allowed_days: list[str] = Field(default_factory=list)


class StudentRecord(BaseModel):
    student_code: str
    synthetic_name: str
    faculty_id: str = "FAC_EXACT"
    department_id: str
    cohort_id: str
    level: str


class StudentGroup(BaseModel):
    group_id: str
    cohort_id: str
    faculty_id: str = "FAC_EXACT"
    department_id: str
    name: str
    alphabetical_range: str
    student_count: int = Field(gt=0)
    student_codes: list[str] = Field(default_factory=list)


class TeacherWish(BaseModel):
    wish_id: str
    teacher_id: str
    teacher_label: str
    teacher_category: Literal["permanent", "admin_post", "vacataire"] = "permanent"
    faculty_id: str = "FAC_EXACT"
    home_department: str
    course_code: str
    session_types: list[str]
    rank: int = Field(ge=1, default=1)
    max_teaching_days: int = Field(ge=1, le=5, default=2)
    lives_far: bool = False
    earliest_start: str = "08:00"
    latest_end: str = "17:00"
    preferred_days: list[str] = Field(default_factory=list)
    unavailable_slots: list[str] = Field(default_factory=list)
    priority: Literal["hard", "soft"] = "soft"


class TeacherProfile(BaseModel):
    teacher_id: str
    teacher_label: str
    teacher_category: Literal["permanent", "admin_post", "vacataire"] = "permanent"
    faculty_id: str = "FAC_EXACT"
    home_department: str
    max_teaching_days: int = 2
    lives_far: bool = False
    earliest_start: str = "08:00"
    latest_end: str = "17:00"
    preferred_days: list[str] = Field(default_factory=list)
    unavailable_slots: list[str] = Field(default_factory=list)
    priority: Literal["hard", "soft"] = "soft"
    effective_rules_note: str = ""


class Session(BaseModel):
    session_id: str
    faculty_id: str = "FAC_EXACT"
    department_id: str
    cohort_id: str
    home_zone: str
    course_code: str
    course_title: str
    session_type: str  # Cours, TD, TP
    teacher_id: str
    group_ids: list[str]  # All cohort groups for Cours; single group for TD/TP
    student_count: int = Field(gt=0)
    required_room_type: str
    required_equipment: str = ""
    allowed_days: list[str] = Field(default_factory=list)


class AllocationConflict(BaseModel):
    course_code: str
    session_type: str
    issue_type: Literal["overlap_claim", "uncovered"]
    teacher_ids: list[str]
    message: str


class ProposedAllocation(BaseModel):
    course_code: str
    session_type: str
    assigned_teacher_id: str
    assigned_teacher_label: str
    reason: str
    had_conflict: bool = False


class VoeuxReviewReport(BaseModel):
    conflicts: list[AllocationConflict]
    proposed_allocations: list[ProposedAllocation]
    teacher_profiles: list[TeacherProfile]
    teacher_load_sessions: dict[str, int]
    teacher_load_td_eq_hours: dict[str, float] = Field(default_factory=dict)
    teacher_overtime_td_eq_hours: dict[str, float] = Field(default_factory=dict)
    approved: bool = False


class ValidationIssue(BaseModel):
    severity: Literal["error", "warning"]
    code: str
    message: str


class ValidationReport(BaseModel):
    is_valid: bool
    issues: list[ValidationIssue] = Field(default_factory=list)


class Assignment(BaseModel):
    session_id: str
    course_code: str
    course_title: str
    department_id: str
    cohort_id: str
    session_type: str
    teacher_id: str
    group_ids: list[str]
    student_count: int
    slot_id: str
    day: str
    start_time: str
    end_time: str
    room_id: str
    room_name: str
    room_capacity: int
    building_zone: str
    is_cross_department_room: bool = False
    wasted_seats: int = 0
    explanation: str = ""


class RepairDiffItem(BaseModel):
    session_id: str
    course_code: str
    teacher_id: str
    group_ids: list[str]
    old_slot_id: str
    new_slot_id: str
    old_room_id: str
    new_room_id: str
    changed: bool
    reason: str


class ScheduleMetrics(BaseModel):
    hard_violations: int
    scheduled_sessions: int
    total_sessions: int
    total_wasted_seats: int
    seat_fill_rate_pct: float
    total_student_gaps: int
    cross_department_assignments: int
    cross_wing_consecutive_moves: int
    teacher_days_exceeded: int
    solve_time_ms: float
    peak_ram_mb: float
    stability_rate_pct: Optional[float] = None
    changed_sessions: Optional[int] = None


class ScheduleResult(BaseModel):
    status: Literal["OPTIMAL", "FEASIBLE", "INFEASIBLE", "UNKNOWN"]
    objective_value: Optional[float] = None
    assignments: list[Assignment] = Field(default_factory=list)
    metrics: ScheduleMetrics
    repair_diffs: list[RepairDiffItem] = Field(default_factory=list)
    infeasibility_reasons: list[str] = Field(default_factory=list)
    solver_message: str = ""


class BaselineComparison(BaseModel):
    cpsat_metrics: ScheduleMetrics
    greedy_metrics: ScheduleMetrics
    seat_waste_reduction: int
    gap_reduction: int
    cross_dept_reduction: int
    summary: str


class RoomUtilizationItem(BaseModel):
    room_id: str
    room_name: str
    building_zone: str
    room_type: str
    equipment: str
    capacity: int
    used_slots: int
    total_slots: int
    occupancy_pct: float
    avg_seat_fill_pct: float
    status_flag: Literal["UNDERUTILIZED", "BALANCED", "HIGH_DEMAND"]


class UtilizationReport(BaseModel):
    overall_seat_fill_pct: float
    total_wasted_seats: int
    rooms: list[RoomUtilizationItem]
    underutilized_labs: list[str]
    peak_slots: list[dict[str, object]]
    off_peak_slots: list[dict[str, object]]


class FreeRoomCandidate(BaseModel):
    room_id: str
    room_name: str
    building_zone: str
    home_department: str
    capacity: int
    room_type: str
    equipment: str
    wasted_seats: int
    same_zone: bool
    reason: str
