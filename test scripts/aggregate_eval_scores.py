#!/usr/bin/env python3
"""Aggregate counselor blind scores from CSV."""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from evaluation.rubric import RUBRIC_CRITERIA, weighted_overall_score

SCORES_PATH = ROOT / "evaluation" / "scores" / "blind_scores_template.csv"


def main():
    if not SCORES_PATH.exists():
        print(f"Missing {SCORES_PATH}")
        return 1

    rows = []
    with open(SCORES_PATH) as f:
        reader = csv.DictReader(f)
        for row in reader:
            scores = {}
            for c in RUBRIC_CRITERIA:
                val = row.get(c, "").strip()
                if val:
                    scores[c] = float(val)
            if scores:
                rows.append({
                    "profile_id": row.get("profile_id"),
                    "reviewer_id": row.get("reviewer_id"),
                    "scores": scores,
                    "weighted": weighted_overall_score(scores),
                })

    if not rows:
        print("No scored rows found. Fill in blind_scores_template.csv first.")
        return 1

    overall_mean = sum(r["weighted"] for r in rows) / len(rows)
    by_criterion = {}
    for c in RUBRIC_CRITERIA:
        vals = [r["scores"][c] for r in rows if c in r["scores"]]
        if vals:
            by_criterion[c] = round(sum(vals) / len(vals), 2)

    print(f"Scored roadmaps: {len(rows)}")
    print(f"Mean weighted overall: {overall_mean:.2f}")
    print("Mean by criterion:")
    for c, m in by_criterion.items():
        print(f"  {c}: {m}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
