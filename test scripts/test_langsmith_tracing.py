#!/usr/bin/env python3
"""
Test LangSmith tracing for the College Advisor API.

Verifies health reports tracing status and optionally runs one roadmap request.
"""

import json
import os
import sys
import time
from datetime import datetime

import requests

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
RUN_GENERATION = os.getenv("RUN_GENERATION", "false").lower() == "true"
TIMEOUT = int(os.getenv("TEST_TIMEOUT", "300"))


def test_health_tracing() -> bool:
    print("Testing /health tracing status...")
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=10)
        response.raise_for_status()
        data = response.json()
        tracing = data.get("tracing")
        print(f"  tracing={tracing}")
        if tracing != "langsmith":
            print(
                "  WARN: Expected tracing=langsmith. Set LANGSMITH_API_KEY in backend/.env "
                "and restart uvicorn main:app"
            )
            return False
        return True
    except requests.RequestException as exc:
        print(f"  FAIL: {exc}")
        return False


def test_generate_roadmap() -> bool:
    print("Testing POST /api/generate-roadmap (may take several minutes)...")
    payload = {
        "grade_level": 9,
        "intended_major": "Computer Science",
        "academic_interests": ["math", "programming"],
        "extracurricular_interests": ["robotics club"],
    }
    try:
        start = time.time()
        response = requests.post(
            f"{API_BASE_URL}/api/generate-roadmap",
            json=payload,
            timeout=TIMEOUT,
        )
        elapsed = time.time() - start
        if response.status_code != 200:
            print(f"  FAIL: HTTP {response.status_code}: {response.text[:500]}")
            return False
        data = response.json()
        years = data.get("years", [])
        print(f"  OK: {len(years)} years in plan ({elapsed:.1f}s)")
        print("  Check https://smith.langchain.com for run 'generate_college_plan'")
        return True
    except requests.RequestException as exc:
        print(f"  FAIL: {exc}")
        return False


def main() -> int:
    print("College Advisor - LangSmith Tracing Test")
    print("=" * 50)
    print(f"API: {API_BASE_URL}")
    print(f"RUN_GENERATION: {RUN_GENERATION}")
    print(f"Timestamp: {datetime.now().isoformat()}\n")

    ok = test_health_tracing()
    if not ok:
        print("\nStart the server: cd backend && uvicorn main:app --host 127.0.0.1 --port 8000")
        return 1

    if RUN_GENERATION:
        ok = test_generate_roadmap() and ok
    else:
        print("\nSkipping generation (set RUN_GENERATION=true to run a full roadmap).")

    if ok:
        print("\nLangSmith tracing checks passed.")
        return 0
    print("\nSome checks failed.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
