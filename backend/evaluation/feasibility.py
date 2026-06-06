"""Score roadmap recommendations against a school catalog."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Set, Tuple

from evaluation.school_models import FeasibilityResult, SchoolCatalog


def _normalize(name: str) -> str:
    return re.sub(r"\s+", " ", name.lower().strip())


def _catalog_course_names(catalog: SchoolCatalog) -> Set[str]:
    return {_normalize(c.name) for c in catalog.courses}


def _catalog_activity_names(catalog: SchoolCatalog) -> Set[str]:
    return {_normalize(a.name) for a in catalog.activities}


def _fuzzy_match(name: str, catalog_names: Set[str]) -> bool:
    norm = _normalize(name)
    if norm in catalog_names:
        return True
    for cn in catalog_names:
        if norm in cn or cn in norm:
            return True
    return False


def score_catalog_feasibility(
    roadmap: Dict[str, Any],
    catalog: SchoolCatalog,
) -> FeasibilityResult:
    """Compute % of recommended courses/activities offered at the school."""
    course_names = _catalog_course_names(catalog)
    activity_names = _catalog_activity_names(catalog)

    recommended_courses: List[str] = []
    recommended_activities: List[str] = []
    load_violations: List[str] = []

    for year in roadmap.get("years", []):
        grade = year.get("grade")
        for sem in year.get("semesters", []):
            sem_name = sem.get("semester", "")
            courses = sem.get("courses", [])
            if len(courses) > catalog.max_courses_per_semester:
                load_violations.append(
                    f"Grade {grade} {sem_name}: {len(courses)} courses "
                    f"(max {catalog.max_courses_per_semester})"
                )
            for c in courses:
                name = c.get("name", c) if isinstance(c, dict) else str(c)
                recommended_courses.append(name)
            for a in sem.get("extracurriculars") or sem.get("activities") or []:
                if isinstance(a, dict):
                    recommended_activities.append(a.get("name", str(a)))
                else:
                    recommended_activities.append(str(a))

    unsched_courses = [c for c in recommended_courses if not _fuzzy_match(c, course_names)]
    unsched_activities: List[str] = []
    if activity_names:
        unsched_activities = [
            a for a in recommended_activities if not _fuzzy_match(a, activity_names)
        ]

    course_rate = 1.0
    if recommended_courses:
        schedulable = len(recommended_courses) - len(unsched_courses)
        course_rate = round(schedulable / len(recommended_courses), 3)

    activity_rate = 1.0
    if recommended_activities and activity_names:
        schedulable_a = len(recommended_activities) - len(unsched_activities)
        activity_rate = round(schedulable_a / len(recommended_activities), 3)

    weights = (0.7, 0.3) if activity_names else (1.0, 0.0)
    overall = round(weights[0] * course_rate + weights[1] * activity_rate, 3)

    return FeasibilityResult(
        schedulable_course_rate=course_rate,
        schedulable_activity_rate=activity_rate,
        overall_feasibility=overall,
        unschedulable_courses=unsched_courses,
        unschedulable_activities=unsched_activities,
        course_load_violations=load_violations,
    )
