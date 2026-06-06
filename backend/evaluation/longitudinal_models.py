"""FERPA-aware data models for longitudinal outcome tracking (Tier 3–4)."""

from datetime import date, datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class ConsentType(str, Enum):
    ROADMAP_GENERATION = "roadmap_generation"
    OUTCOME_RESEARCH = "outcome_research"
    TRANSCRIPT_STORAGE = "transcript_storage"
    COUNSELOR_SHARING = "counselor_sharing"


class ConsentRecord(BaseModel):
    student_id: str
    consent_type: ConsentType
    granted: bool
    granted_by: str  # student, parent, guardian
    recorded_at: datetime
    expires_at: Optional[datetime] = None
    school_id: Optional[str] = None
    irb_protocol_id: Optional[str] = None


class TranscriptCourse(BaseModel):
    name: str
    level: Optional[str] = None
    grade_letter: Optional[str] = None
    credits: Optional[float] = None
    term: str  # e.g. "2025-Fall"


class SemesterTranscript(BaseModel):
    student_id: str
    grade_level: int
    term: str
    gpa_unweighted: Optional[float] = None
    gpa_weighted: Optional[float] = None
    courses: List[TranscriptCourse] = Field(default_factory=list)
    collected_at: datetime
    source: str = "school_export"  # school_export, manual, counselor


class TestScore(BaseModel):
    student_id: str
    test_type: str  # SAT, ACT, AP
    subject: Optional[str] = None
    score: float
    test_date: date
    collected_at: datetime


class ActivityRecord(BaseModel):
    student_id: str
    name: str
    role: Optional[str] = None
    hours_per_week: Optional[float] = None
    grade_levels: List[int] = Field(default_factory=list)
    awards: List[str] = Field(default_factory=list)
    collected_at: datetime


class ApplicationOutcome(BaseModel):
    student_id: str
    college_name: str
    tier: Optional[str] = None  # reach, match, safety
    status: str  # applied, admitted, denied, waitlisted, enrolled
    intended_major_at_apply: Optional[str] = None
    decision_date: Optional[date] = None
    collected_at: datetime


class RoadmapAdherenceEvent(BaseModel):
    """Tracks planned vs actual for Tier 2 proxy metrics."""
    student_id: str
    roadmap_id: str
    item_type: str  # course, activity, milestone
    item_key: str
    planned_value: str
    actual_value: Optional[str] = None
    status: str  # completed, skipped, modified, pending
    reason_code: Optional[str] = None
    recorded_at: datetime


class EvalScore(BaseModel):
    roadmap_id: str
    reviewer_id: str
    scores: dict  # rubric criterion -> 1-5
    weighted_overall: float
    blind_scored: bool = True
    recorded_at: datetime


class LongitudinalCohortMember(BaseModel):
    """Links grade-9 roadmap to later outcomes for cohort analysis."""
    student_id: str
    cohort_id: str
    roadmap_id_at_enrollment: str
    enrolled_grade: int
    school_id: Optional[str] = None
    consent_ids: List[str] = Field(default_factory=list)
