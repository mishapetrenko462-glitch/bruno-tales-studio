#!/usr/bin/env python3
"""Validate a Bruno Tales episode JSON file."""
import json
import sys
from pathlib import Path

REQUIRED = ("episode_id", "title", "language", "scenes")

def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python scripts/validate_episode.py stories/episode_001.json")
        return 2
    path = Path(sys.argv[1])
    try:
        episode = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: Cannot read episode JSON: {exc}")
        return 1
    missing = [key for key in REQUIRED if key not in episode]
    if missing:
        print("ERROR: Missing required fields: " + ", ".join(missing))
        return 1
    if not isinstance(episode["scenes"], list) or not episode["scenes"]:
        print("ERROR: scenes must be a non-empty list")
        return 1
    for i, scene in enumerate(episode["scenes"], start=1):
        for key in ("id", "title", "duration_seconds", "visual_prompt", "narration"):
            if key not in scene:
                print(f"ERROR: Scene {i} is missing {key}")
                return 1
        if not isinstance(scene["duration_seconds"], (int, float)) or scene["duration_seconds"] <= 0:
            print(f"ERROR: Scene {i} has invalid duration_seconds")
            return 1
    print(f"OK: {episode['episode_id']} — {episode['title']} ({len(episode['scenes'])} scenes)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
