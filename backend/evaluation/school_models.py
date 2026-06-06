"""School catalog schema for feasibility evaluation."""

from typing import List, Optional

from pydantic import BaseModel, Field


class CatalogCourse(BaseModel):
    name: str
    level: Optional[str] = None  # Regular, Honors, AP, IB
    prerequisites: List[str] = Field(default_factory=list)
    terms_offered: List[str] = Field(default_factory=lambda: ["Fall", "Spring"])


class CatalogActivity(BaseModel):
    name: str
    category: Optional[str] = None


class GraduationRequirements(BaseModel):
    min_total_credits: Optional[int] = None
    required_subjects: List[str] = Field(default_factory=list)


class SchoolCatalog(BaseModel):
    school_id: str
    school_name: str
    state: Optional[str] = None
    district: Optional[str] = None
    max_courses_per_semester: int = 7
    courses: List[CatalogCourse] = Field(default_factory=list)
    activities: List[CatalogActivity] = Field(default_factory=list)
    graduation: Optional[GraduationRequirements] = None
    counselor_notes: Optional[str] = None


class FeasibilityRequest(BaseModel):
    roadmap: dict
    catalog: SchoolCatalog


class FeasibilityResult(BaseModel):
    schedulable_course_rate: float
    schedulable_activity_rate: float
    overall_feasibility: float
    unschedulable_courses: List[str] = Field(default_factory=list)
    unschedulable_activities: List[str] = Field(default_factory=list)
    course_load_violations: List[str] = Field(default_factory=list)
