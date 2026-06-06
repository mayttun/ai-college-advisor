"""Log roadmap generations to a LangSmith dataset for offline evaluation."""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any, Dict, Optional

PROMPT_VERSION = os.getenv("PROMPT_VERSION", "v1.0")
DATASET_NAME = os.getenv("LANGSMITH_EVAL_DATASET", "college-advisor-roadmaps")


def log_roadmap_to_dataset(
    profile: Dict[str, Any],
    roadmap: Dict[str, Any],
    metadata: Optional[Dict[str, Any]] = None,
    run_id: Optional[str] = None,
) -> Optional[str]:
    """
    Append one example to LangSmith dataset. Returns example id or None if skipped.
    """
    api_key = os.getenv("LANGSMITH_API_KEY")
    if not api_key:
        return None

    try:
        from langsmith import Client

        client = Client()
        dataset = client.list_datasets(dataset_name=DATASET_NAME)
        ds = next(iter(dataset), None)
        if ds is None:
            ds = client.create_dataset(
                DATASET_NAME,
                description="College advisor roadmap inputs/outputs for offline eval",
            )

        inputs = {
            "grade_level": profile.get("grade_level"),
            "intended_major": profile.get("intended_major"),
            "academic_interests": profile.get("academic_interests"),
            "extracurricular_interests": profile.get("extracurricular_interests"),
            "optional_data": profile.get("optional_data"),
        }
        outputs = {
            "years": roadmap.get("years", []),
            "roadmap_id": roadmap.get("roadmap_id"),
        }
        meta = {
            "prompt_version": PROMPT_VERSION,
            "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            "logged_at": datetime.utcnow().isoformat(),
            **(metadata or {}),
        }
        if run_id:
            meta["langsmith_run_id"] = run_id

        example = client.create_example(
            inputs=inputs,
            outputs=outputs,
            dataset_id=ds.id,
            metadata=meta,
        )
        return str(example.id)
    except Exception as exc:
        print(f"⚠️ LangSmith dataset log failed: {exc}")
        return None
