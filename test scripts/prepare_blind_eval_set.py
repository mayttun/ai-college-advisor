#!/usr/bin/env python3
"""Generate roadmaps for 30 sample profiles and export blind scoring packets."""

import json
import os
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
PACKETS_DIR = ROOT / "evaluation" / "blind_packets"
PROFILES_PATH = BACKEND / "evaluation" / "sample_profiles.json"
API_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
TIMEOUT = int(os.getenv("EVAL_TIMEOUT", "300"))


def load_profiles():
    with open(PROFILES_PATH) as f:
        return json.load(f)


def generate_roadmap(profile: dict) -> dict:
    payload = {
        "grade_level": profile["grade_level"],
        "intended_major": profile["intended_major"],
        "academic_interests": profile["academic_interests"],
        "extracurricular_interests": profile["extracurricular_interests"],
    }
    r = requests.post(f"{API_BASE}/api/generate-roadmap", json=payload, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def blind_packet(profile_id: str, profile: dict, roadmap: dict) -> dict:
    """Strip major and interests for blind counselor review."""
    return {
        "profile_id": profile_id,
        "grade_level": profile.get("grade_level"),
        "roadmap_id": roadmap.get("roadmap_id"),
        "generated_at": roadmap.get("generated_at"),
        "years": roadmap.get("years", []),
        "validation": roadmap.get("validation"),
        "_masked_fields": ["intended_major", "academic_interests", "extracurricular_interests"],
    }


def main():
    print("Blind eval set preparation")
    print(f"API: {API_BASE}")
    PACKETS_DIR.mkdir(parents=True, exist_ok=True)

    profiles = load_profiles()
    manifest = []

    for p in profiles:
        pid = p["id"]
        print(f"Generating {pid}...")
        try:
            roadmap = generate_roadmap(p)
            packet = blind_packet(pid, p, roadmap)
            out_path = PACKETS_DIR / f"{pid}_blind.json"
            with open(out_path, "w") as f:
                json.dump(packet, f, indent=2)
            manifest.append({
                "profile_id": pid,
                "packet_file": str(out_path.relative_to(ROOT)),
                "roadmap_id": roadmap.get("roadmap_id"),
                "intended_major": p["intended_major"],
            })
        except Exception as exc:
            print(f"  FAILED {pid}: {exc}")
            manifest.append({"profile_id": pid, "error": str(exc)})

    manifest_path = PACKETS_DIR / "manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"Wrote {len(manifest)} entries to {manifest_path}")
    print(f"Score using {ROOT / 'evaluation/scores/blind_scores_template.csv'}")
    return 0 if all("error" not in m for m in manifest) else 1


if __name__ == "__main__":
    sys.exit(main())
