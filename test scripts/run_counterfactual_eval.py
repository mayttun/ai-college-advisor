#!/usr/bin/env python3
"""Counterfactual major test: same profile, different majors -> divergence score."""

import json
import os
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from evaluation.validators import major_divergence_score

API_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
TIMEOUT = int(os.getenv("EVAL_TIMEOUT", "300"))

BASE_PROFILE = {
    "grade_level": 9,
    "academic_interests": ["math", "science", "writing"],
    "extracurricular_interests": ["clubs", "volunteering"],
}

MAJORS = ["Computer Science", "Biology", "Business"]


def generate(major: str) -> dict:
    payload = {**BASE_PROFILE, "intended_major": major}
    r = requests.post(f"{API_BASE}/api/generate-roadmap", json=payload, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def main():
    print("Counterfactual major divergence test")
    roadmaps = {}
    for major in MAJORS:
        print(f"  Generating for {major}...")
        roadmaps[major] = generate(major)

    pairs = [
        (MAJORS[0], MAJORS[1]),
        (MAJORS[0], MAJORS[2]),
        (MAJORS[1], MAJORS[2]),
    ]
    print("\nDivergence scores (higher = more different, target >= 0.3):")
    for a, b in pairs:
        score = major_divergence_score(
            {"years": roadmaps[a]["years"]},
            {"years": roadmaps[b]["years"]},
        )
        ok = "OK" if score >= 0.3 else "LOW"
        print(f"  {a} vs {b}: {score} [{ok}]")

    out = ROOT / "evaluation" / "counterfactual_results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        json.dump({m: {"years": roadmaps[m]["years"]} for m in MAJORS}, f, indent=2)
    print(f"\nSaved roadmaps to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
