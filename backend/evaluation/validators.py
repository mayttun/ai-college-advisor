"""Rule-based roadmap validators for Tier 1 evaluation."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set, Tuple

AP_PATTERN = re.compile(r"\bAP\b", re.I)
HONORS_PATTERN = re.compile(r"\bhonors?\b", re.I)
HOURS_PATTERN = re.compile(r"(\d+)\s*(?:hours?|hrs?|h)\s*(?:/|per)?\s*week", re.I)

# Typical prereq order (lower index = earlier expected)
COURSE_SEQUENCE = [
    "algebra i",
    "geometry",
    "algebra ii",
    "pre-calculus",
    "precalculus",
    "calculus ab",
    "calculus bc",
    "ap computer science principles",
    "ap computer science a",
    "ap biology",
    "ap chemistry",
    "ap physics",
    "ap statistics",
    "ap english language",
    "ap english literature",
]

MAJOR_KEYWORDS: Dict[str, List[str]] = {
    "computer science": ["computer", "programming", "calculus", "statistics", "cs", "coding"],
    "biology": ["biology", "chemistry", "research", "lab", "ap bio"],
    "pre-med": ["biology", "chemistry", "physics", "clinical", "hosa", "anatomy"],
    "business": ["economics", "statistics", "deca", "fbla", "entrepreneur"],
    "engineering": ["physics", "calculus", "robotics", "cad", "engineering"],
    "english": ["english", "literature", "writing", "debate"],
    "arts": ["art", "portfolio", "studio", "music", "theater", "performance"],
}


def _normalize_course(name: str) -> str:
    return re.sub(r"\s+", " ", name.lower().strip())


def _iter_semesters(years: List[Dict[str, Any]]):
    for year in years:
        grade = year.get("grade")
        for semester in year.get("semesters", []):
            yield grade, semester.get("semester"), semester


def validate_json_structure(roadmap: Dict[str, Any]) -> List[str]:
    """Validate top-level roadmap shape."""
    errors: List[str] = []
    if "years" not in roadmap:
        errors.append("Missing 'years' key")
        return errors
    years = roadmap["years"]
    if not isinstance(years, list) or len(years) == 0:
        errors.append("'years' must be a non-empty list")
        return errors
    for year in years:
        if "grade" not in year:
            errors.append("Year missing 'grade'")
        if "semesters" not in year:
            errors.append(f"Grade {year.get('grade')}: missing 'semesters'")
            continue
        for sem in year.get("semesters", []):
            if "semester" not in sem:
                errors.append(f"Grade {year.get('grade')}: semester missing name")
            if "courses" not in sem:
                errors.append(f"Grade {year.get('grade')} {sem.get('semester')}: missing 'courses'")
    return errors


def validate_no_duplicate_courses(years: List[Dict[str, Any]]) -> List[str]:
    """Flag same course repeated in consecutive semesters without level change."""
    errors: List[str] = []
    seen_by_grade: Dict[int, Set[str]] = {}
    for grade, _sem_name, semester in _iter_semesters(years):
        seen_by_grade.setdefault(grade, set())
        for course in semester.get("courses", []):
            name = _normalize_course(course.get("name", ""))
            if not name:
                continue
            if name in seen_by_grade[grade]:
                errors.append(f"Duplicate course in grade {grade}: {course.get('name')}")
            seen_by_grade[grade].add(name)
    return errors


def validate_ap_timing(years: List[Dict[str, Any]], start_grade: int = 9) -> List[str]:
    """Flag AP courses in 9th grade unless profile started later."""
    errors: List[str] = []
    for grade, sem_name, semester in _iter_semesters(years):
        if grade is None:
            continue
        if grade == 9 and start_grade == 9:
            for course in semester.get("courses", []):
                name = course.get("name", "")
                level = course.get("level", "")
                if AP_PATTERN.search(name) or AP_PATTERN.search(level):
                    errors.append(f"AP course in 9th grade may be unrealistic: {name} ({sem_name})")
    return errors


def validate_course_load(years: List[Dict[str, Any]], max_per_semester: int = 7) -> List[str]:
    """Flag semesters with too many courses."""
    errors: List[str] = []
    for grade, sem_name, semester in _iter_semesters(years):
        count = len(semester.get("courses", []))
        if count > max_per_semester:
            errors.append(
                f"Grade {grade} {sem_name}: {count} courses exceeds max {max_per_semester}"
            )
    return errors


def validate_prereq_order(years: List[Dict[str, Any]]) -> List[str]:
    """Check known math/science sequences appear in plausible order."""
    errors: List[str] = []
    encountered: List[Tuple[int, str, str]] = []
    for grade, sem_name, semester in _iter_semesters(years):
        for course in semester.get("courses", []):
            norm = _normalize_course(course.get("name", ""))
            for seq_name in COURSE_SEQUENCE:
                if seq_name in norm or norm in seq_name:
                    idx = COURSE_SEQUENCE.index(seq_name)
                    encountered.append((idx, f"Grade {grade} {sem_name}", course.get("name", "")))
                    break

    for i in range(1, len(encountered)):
        prev_idx, prev_loc, prev_name = encountered[i - 1]
        curr_idx, curr_loc, curr_name = encountered[i]
        if curr_idx < prev_idx:
            errors.append(
                f"Prereq order issue: {curr_name} at {curr_loc} before {prev_name} at {prev_loc}"
            )
    return errors


def validate_activity_hours(years: List[Dict[str, Any]], max_weekly_hours: float = 20.0) -> List[str]:
    """Sum declared activity hours per semester when parseable."""
    errors: List[str] = []
    for grade, sem_name, semester in _iter_semesters(years):
        total_hours = 0.0
        activities = semester.get("extracurriculars") or semester.get("activities") or []
        for act in activities:
            if isinstance(act, str):
                text = act
            else:
                text = " ".join(
                    str(act.get(k, "")) for k in ("name", "description", "time_commitment", "hours")
                )
            for match in HOURS_PATTERN.finditer(text):
                total_hours += float(match.group(1))
            if isinstance(act, dict) and act.get("hours_per_week"):
                total_hours += float(act["hours_per_week"])
        if total_hours > max_weekly_hours:
            errors.append(
                f"Grade {grade} {sem_name}: estimated {total_hours:.0f} activity hrs/week "
                f"exceeds {max_weekly_hours}"
            )
    return errors


def major_keyword_overlap(roadmap: Dict[str, Any], intended_major: str) -> float:
    """Fraction of major keywords found in roadmap text (0–1)."""
    major_key = intended_major.lower()
    keywords: List[str] = []
    for key, kws in MAJOR_KEYWORDS.items():
        if key in major_key or major_key in key:
            keywords = kws
            break
    if not keywords:
        keywords = [w for w in re.split(r"\W+", major_key) if len(w) > 3]

    text_parts: List[str] = []
    for year in roadmap.get("years", []):
        text_parts.extend(year.get("key_milestones", []))
        for sem in year.get("semesters", []):
            for c in sem.get("courses", []):
                if isinstance(c, dict):
                    text_parts.append(c.get("name", ""))
                else:
                    text_parts.append(str(c))
            for a in sem.get("extracurriculars") or sem.get("activities") or []:
                text_parts.append(str(a))
    blob = " ".join(text_parts).lower()
    if not keywords:
        return 0.0
    hits = sum(1 for kw in keywords if kw in blob)
    return round(hits / len(keywords), 3)


def major_divergence_score(
    roadmap_a: Dict[str, Any],
    roadmap_b: Dict[str, Any],
) -> float:
    """
    Jaccard distance between course+activity sets from two roadmaps.
    Higher = more different (good for counterfactual major test).
    """
    def extract_items(roadmap: Dict[str, Any]) -> Set[str]:
        items: Set[str] = set()
        for year in roadmap.get("years", []):
            for sem in year.get("semesters", []):
                for c in sem.get("courses", []):
                    name = c.get("name", c) if isinstance(c, dict) else c
                    items.add(_normalize_course(str(name)))
                for a in sem.get("extracurriculars") or sem.get("activities") or []:
                    if isinstance(a, dict):
                        items.add(_normalize_course(a.get("name", str(a))))
                    else:
                        items.add(_normalize_course(str(a)))
        return {i for i in items if i}

    set_a = extract_items(roadmap_a)
    set_b = extract_items(roadmap_b)
    if not set_a and not set_b:
        return 0.0
    union = set_a | set_b
    intersection = set_a & set_b
    jaccard_sim = len(intersection) / len(union) if union else 0.0
    return round(1.0 - jaccard_sim, 3)


def validate_roadmap(
    roadmap: Dict[str, Any],
    intended_major: Optional[str] = None,
    start_grade: int = 9,
) -> Dict[str, Any]:
    """Run all validators and return structured report."""
    years = roadmap.get("years", [])
    all_errors: List[str] = []
    all_errors.extend(validate_json_structure(roadmap))
    if years:
        all_errors.extend(validate_no_duplicate_courses(years))
        all_errors.extend(validate_ap_timing(years, start_grade))
        all_errors.extend(validate_course_load(years))
        all_errors.extend(validate_prereq_order(years))
        all_errors.extend(validate_activity_hours(years))

    major_overlap = None
    if intended_major:
        major_overlap = major_keyword_overlap(roadmap, intended_major)

    return {
        "passed": len(all_errors) == 0,
        "error_count": len(all_errors),
        "errors": all_errors,
        "major_keyword_overlap": major_overlap,
        "checks_run": [
            "json_structure",
            "no_duplicate_courses",
            "ap_timing",
            "course_load",
            "prereq_order",
            "activity_hours",
        ],
    }
