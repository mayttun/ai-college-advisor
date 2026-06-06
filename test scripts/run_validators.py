#!/usr/bin/env python3
"""Run rule-based validators on a roadmap JSON file or sample."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from evaluation.validators import validate_roadmap, major_divergence_score


def main():
    if len(sys.argv) < 2:
        print("Usage: python run_validators.py <roadmap.json> [intended_major]")
        return 1

    path = Path(sys.argv[1])
    major = sys.argv[2] if len(sys.argv) > 2 else None
    with open(path) as f:
        data = json.load(f)

    roadmap = data if "years" in data else data.get("years") and data or {"years": data.get("years", [])}
    if "years" not in roadmap and "years" in data:
        roadmap = data

    report = validate_roadmap(roadmap, intended_major=major)
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
