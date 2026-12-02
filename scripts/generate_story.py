#!/usr/bin/env python3
"""Generate a fresh Bruno Tales episode with a local Qwen3 model via llama.cpp."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


MODEL_DEFAULT = "Qwen/Qwen3-1.7B-GGUF:Q8_0"
BRUNO_ANCHOR = (
    "Bruno must match the approved reference exactly: a cute, small, fluffy teddy-bear cub "
    "with warm caramel-brown fur, a large round head, rounded ears with pink inner ears, "
    "large glossy dark-brown eyes, a light cream muzzle and cheeks, a small dark-brown nose, "
    "and a gentle smile. He always wears a teal/forest-green short-sleeved collared shirt "
    "under a khaki-beige safari utility vest with front pockets and visible stitching, "
    "brown padded backpack shoulder straps with small buckles, and a small brass-colored "
    "compass pendant at the center of his chest. Soft plush fur, child-friendly proportions, "
    "polished cinematic 3D storybook animation. Never add a blue T-shirt, green scarf, "
    "yellow backpack, blue eyes, hat, or shoes."
)


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def next_episode_number(stories_dir: Path) -> int:
    numbers = []
    for path in stories_dir.glob("episode_*.json"):
        match = re.fullmatch(r"episode_(\d{3,})", path.stem)
        if match:
            numbers.append(int(match.group(1)))
    return max(numbers, default=0) + 1


def previous_story_summaries(stories_dir: Path, limit: int = 12) -> str:
    summaries = []
    for path in sorted(stories_dir.glob("episode_*.json"))[-limit:]:
        try:
            episode = load_json(path)
        except (OSError, json.JSONDecodeError):
            continue
        scene_bits = [
            (scene.get("title", "") + ": " + scene.get("narration", "")).strip()
            for scene in episode.get("scenes", [])[:5]
        ]
        summaries.append({
            "title": episode.get("title", path.stem),
            "moral": episode.get("moral", ""),
            "plot": " ".join(scene_bits)[:850]
        })
    return json.dumps(summaries, ensure_ascii=False, indent=2)


def extract_json(text: str):
    """Extract the first complete JSON object, tolerating fences and trailing tokens."""
    start = text.find("{")
    if start < 0:
        raise ValueError("The model response did not contain a JSON object")
    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start:index + 1])
    raise ValueError("The model response contained an incomplete JSON object")


def build_prompt(character: dict, previous: str, episode_number: int) -> str:
    identity = character.get("visual_identity", {}).get("description", BRUNO_ANCHOR)
    return f"""/no_think
You are the head writer of Bruno Tales, an original, gentle English-language 3D storybook cartoon for children aged 3–7.

Create episode {episode_number:03d}. It must be a NEW, self-contained, emotionally warm adventure and must not repeat the central problem, setting, helper character, discovery, or solution from the previous episodes.

BRUNO CANONICAL DESIGN (must remain identical in every visual prompt):
{identity}
Continuity rules: {json.dumps(character.get("visual_identity", {}).get("continuity_rules", []), ensure_ascii=False)}

VOICE AND LANGUAGE:
- Write natural, simple American English for a warm male storybook narrator.
- Use short sentences, clear words, gentle humor, and dialogue suitable for young children.
- Do not use scary danger, violence, bullying, cruelty, or unsafe instructions.
- Give the story a positive ending and one simple emotional lesson.
- Use original characters only. Do not mention copyrighted cartoon characters, brands, or existing franchises.

FORMAT:
Return ONLY one valid JSON object. No Markdown fences, no explanations, and no thinking text.
The object must contain these exact top-level fields:
"title", "themes", "moral", "scenes".
"scenes" must contain exactly 5 objects. Each scene must contain:
"id", "title", "duration_seconds", "visual_prompt", "narration", "dialogue".
Use ids scene_01 through scene_05.
"duration_seconds" can be 10 for each scene.
"visual_prompt" must be a detailed image-generation prompt and explicitly preserve Bruno's canonical design wherever Bruno appears.
"narration" must contain all story narration in English.
"dialogue" must be an array of objects with "speaker" and "text". Use no more than 2 short dialogue lines in any scene.
Make the combined narration and dialogue approximately 65–85 spoken words total, suitable for a 40–55 second YouTube Short. Be concise: one short narration sentence and at most one brief dialogue exchange per scene.
Give the adventure a clear beginning, a small problem, a kind/helpful response, and a satisfying ending.
Do not reuse previous episode titles or plots.

PREVIOUS EPISODES — avoid all these story ideas:
{previous}
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stories-dir", default="stories")
    parser.add_argument("--character", default="characters/bruno.json")
    parser.add_argument("--llama", default="llama")
    parser.add_argument("--model", default=MODEL_DEFAULT)
    parser.add_argument("--timeout", type=int, default=1200)
    args = parser.parse_args()

    stories_dir = Path(args.stories_dir)
    stories_dir.mkdir(parents=True, exist_ok=True)
    character = load_json(Path(args.character))
    episode_number = next_episode_number(stories_dir)
    episode_id = f"episode_{episode_number:03d}"
    target = stories_dir / f"{episode_id}.json"
    if target.exists():
        print(f"ERROR: Refusing to overwrite {target}", file=sys.stderr)
        return 2

    previous = previous_story_summaries(stories_dir)
    prompt = build_prompt(character, previous, episode_number)
    command = [
        args.llama, "cli", "-hf", args.model,
        "--single-turn", "--no-display-prompt", "--jinja",
        "--temp", "0.7", "--top-p", "0.8", "--top-k", "20",
        "--presence-penalty", "1.5",
        "-c", "8192", "-n", "1400", "-t", "4",
        "-p", prompt
    ]
    try:
        completed = subprocess.run(
            command, check=False, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=args.timeout
        )
    except subprocess.TimeoutExpired:
        print(f"ERROR: Qwen3 generation timed out after {args.timeout} seconds", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"ERROR: Could not start llama.cpp: {exc}", file=sys.stderr)
        return 1

    if completed.returncode != 0:
        print("ERROR: Qwen3 generation failed.", file=sys.stderr)
        print(completed.stderr[-5000:], file=sys.stderr)
        return 1

    try:
        raw = extract_json(completed.stdout)
        scenes = raw.get("scenes")
        if not isinstance(scenes, list) or len(scenes) != 5:
            raise ValueError("The model must return exactly five scenes")
        required = ("title", "themes", "moral")
        for field in required:
            if field not in raw:
                raise ValueError(f"Missing field: {field}")
        for index, scene in enumerate(scenes, start=1):
            for field in ("title", "visual_prompt", "narration", "dialogue"):
                if field not in scene:
                    raise ValueError(f"Scene {index} is missing {field}")
            if not isinstance(scene["dialogue"], list):
                raise ValueError(f"Scene {index} dialogue must be a list")
            if not str(scene["narration"]).strip():
                raise ValueError(f"Scene {index} narration is empty")
            scene["id"] = f"scene_{index:02d}"
            scene["duration_seconds"] = 10
            if BRUNO_ANCHOR.lower() not in scene["visual_prompt"].lower():
                scene["visual_prompt"] = BRUNO_ANCHOR + " " + scene["visual_prompt"]

        title = str(raw["title"]).strip()
        existing_titles = {
            str(load_json(p).get("title", "")).strip().casefold()
            for p in stories_dir.glob("episode_*.json")
        }
        if not title or title.casefold() in existing_titles:
            raise ValueError("Generated title is empty or duplicates a previous episode")

        episode = {
            "episode_id": episode_id,
            "series": "Bruno Tales",
            "title": title,
            "language": "en-US",
            "target_age": "3–7",
            "themes": raw["themes"] if isinstance(raw["themes"], list) else [],
            "moral": str(raw["moral"]),
            "formats": {
                "short": {"enabled": True, "target_seconds": 55, "aspect_ratio": "9:16"},
                "long": {"enabled": False, "target_seconds": 300, "aspect_ratio": "16:9"}
            },
            "scenes": scenes,
            "assets": {f"scene_{i:02d}": f"scene_{i:02d}.png" for i in range(1, 6)}
        }
        target.write_text(json.dumps(episode, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"ERROR: Invalid story returned by Qwen3: {exc}", file=sys.stderr)
        print(completed.stdout[-5000:], file=sys.stderr)
        return 1

    print(f"Generated {episode_id}: {title}")
    print(f"STORY_FILE={target.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
