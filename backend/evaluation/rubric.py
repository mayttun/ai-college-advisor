"""Counselor rubric constants and scoring helpers."""

from typing import Dict, List, Optional

RUBRIC_CRITERIA: List[str] = [
    "major_fit",
    "progression",
    "workload",
    "specificity",
    "milestone_quality",
    "holistic_balance",
    "overall_usefulness",
]

DEFAULT_WEIGHTS: Dict[str, float] = {
    "major_fit": 0.20,
    "progression": 0.15,
    "workload": 0.15,
    "specificity": 0.15,
    "milestone_quality": 0.15,
    "holistic_balance": 0.10,
    "overall_usefulness": 0.10,
}


def weighted_overall_score(scores: Dict[str, float], weights: Optional[Dict[str, float]] = None) -> float:
    """Compute weighted mean from criterion scores (each 1–5)."""
    w = weights or DEFAULT_WEIGHTS
    total_w = 0.0
    total = 0.0
    for criterion, weight in w.items():
        if criterion in scores:
            total += scores[criterion] * weight
            total_w += weight
    if total_w == 0:
        return 0.0
    return round(total / total_w, 2)


def validate_rubric_scores(scores: Dict[str, float]) -> List[str]:
    """Return list of validation errors for score dict."""
    errors = []
    for criterion in RUBRIC_CRITERIA:
        if criterion not in scores:
            errors.append(f"Missing score for {criterion}")
            continue
        val = scores[criterion]
        if not isinstance(val, (int, float)) or val < 1 or val > 5:
            errors.append(f"{criterion} must be between 1 and 5, got {val}")
    return errors
