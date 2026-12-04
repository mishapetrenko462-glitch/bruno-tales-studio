#!/usr/bin/env python3
"""Expand an approved Bruno Tales Short into an original 5–7 minute long-form story."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

MODEL_DEFAULT = "Qwen/Qwen3-1.7B-GGUF:Q8_0"
BRUNO_ANCHOR = (
    "Bruno must match the user-approved reference image exactly: a small fluffy "
    "caramel-brown teddy bear cub, large round head, rounded ears with soft pink "
    "inner ears, large glossy dark-brown eyes, cream muzzle and cheeks, small dark "
    "brown nose and a gentle smile. He wears a teal-green collared short-sleeved "
    "shirt, a khaki-beige safari vest with front pockets and visible stitching, "
    "brown backpack shoulder straps with small buckles, and a small brass compass "
    "pendant at the center of his chest. Keep this design unchanged in every scene. "
    "No blue T-shirt, green scarf, yellow backpack, blue eyes, hat, or shoes."
)


def extract_json(output):
    start = output.find("{")
    if start < 0:
        raise ValueError("No JSON object in model response")
    depth, in_string, escaped = 0, False, False
    for index, char in enumerate(output[start:], start=start):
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
                return json.loads(output[start:index + 1])
    raise ValueError("Incomplete JSON object returned by Qwen3")


def words(text):
    return re.findall(r"[a-z0-9']+", str(text).lower())


def title_from_narration(narration, index):
    first = re.split(r"(?<=[.!?])\s+", narration.strip())[0]
    tokens = re.findall(r"[A-Za-z0-9']+", first)
    title = " ".join(tokens[:7]).strip(" ,.!?")
    if len(title) < 3:
        return f"Story Scene {index:02d}"
    return title[0].upper() + title[1:]


def validate_scene_progression(scenes):
    normalized = []
    seen_sentences = set()
    for index, scene in enumerate(scenes, start=1):
        narration = scene["narration"]
        tokens = set(words(narration))
        if len(tokens) < 12:
            raise ValueError(f"Scene {index} has too little distinct story content")
        for sentence in re.split(r"(?<=[.!?])\s+", narration):
            sentence_key = " ".join(words(sentence))
            if len(sentence_key.split()) >= 8:
                if sentence_key in seen_sentences:
                    raise ValueError(f"Repeated narration sentence in scene {index}")
                seen_sentences.add(sentence_key)
        for previous_index, previous in enumerate(normalized, start=1):
            overlap = len(tokens & previous) / max(1, len(tokens | previous))
            if overlap >= 0.68:
                raise ValueError(
                    f"Scenes {previous_index} and {index} are too similar "
                    f"(word overlap {overlap:.2f}); every scene must move the story forward"
                )
        normalized.append(tokens)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("short_episode")
    parser.add_argument("--output", required=True)
    parser.add_argument("--llama", default="llama")
    parser.add_argument("--model", default=MODEL_DEFAULT)
    parser.add_argument("--timeout", type=int, default=1800)
    args = parser.parse_args()

    source_path = Path(args.short_episode)
    target = Path(args.output)
    if not source_path.is_file():
        print(f"ERROR: Source Short not found: {source_path}", file=sys.stderr)
        return 2
    if target.exists():
        print(f"ERROR: Long-form episode already exists: {target}", file=sys.stderr)
        return 2

    short = json.loads(source_path.read_text(encoding="utf-8"))
    short_scenes = short.get("scenes", [])
    if len(short_scenes) != 5:
        print("ERROR: Source Short must have exactly five scenes", file=sys.stderr)
        return 1

    source_summary = {
        "title": short.get("title", ""),
        "moral": short.get("moral", ""),
        "themes": short.get("themes", []),
        "scenes": [
            {
                "title": scene.get("title", ""),
                "narration": scene.get("narration", ""),
                "dialogue": scene.get("dialogue", [])
            }
            for scene in short_scenes
        ]
    }

    prompt = f"""/no_think
You are the head writer of Bruno Tales, an original, gentle English-language 3D storybook cartoon for children aged 3–7.

Expand the approved short story below into a complete long-form episode for a 5–7 minute YouTube cartoon.
Keep the same central premise, main characters, setting, and happy ending. Add meaningful intermediate moments, kind interactions, a small age-appropriate setback, a thoughtful solution, and a warm emotional payoff. Do not simply repeat the short narration with extra filler.

APPROVED STORY:
{json.dumps(source_summary, ensure_ascii=False, indent=2)}

BRUNO'S CANONICAL DESIGN:
{BRUNO_ANCHOR}

VOICE AND TONE:
- Natural, simple American English for a warm male storybook narrator.
- Suitable for children aged 3–7.
- Gentle humor, clear emotions, short sentences, and a hopeful ending.
- No violence, frightening danger, cruelty, bullying, unsafe instructions, brands, or copyrighted characters.
- Keep the same story world and character relationships as the approved Short.

OUTPUT:
Return ONLY one valid JSON object, no Markdown fences or commentary.
Top-level keys: "title", "themes", "moral", "scenes".
The title must be exactly "{short.get('title', '')}".
Create exactly 20 sequential scenes with ids scene_01 through scene_20.
Follow this distinct 20-beat story progression in order; do not merge or repeat beats:
1. Establish the place and Bruno's immediate goal.
2. Introduce the friend and their specific need.
3. Discover the problem clearly.
4. Try a first solution that does not work.
5. Notice a useful clue in the environment.
6. Form a simple plan together.
7. Gather the first needed material.
8. Build or prepare something together.
9. Encounter a small complication.
10. Pause and listen to the friend's feelings.
11. Offer a new idea based on the clue.
12. Test the new idea.
13. Show the result from a new location or angle.
14. Help another forest friend along the way.
15. Discover one missing piece.
16. Work together to find that piece.
17. Complete the solution through teamwork.
18. Use the solution to help the friend reach their goal.
19. Share a distinct celebration and emotional payoff.
20. Close with a new action and a clear gentle lesson.
Every scene must contain: "id", "title", "duration_seconds", "visual_prompt", "narration", "dialogue".
Set duration_seconds to 20 for each scene.
Each narration should be a complete, natural paragraph of about 35–50 spoken words. A few shorter scenes are acceptable when the total story remains within the required word count.
Dialogue must be an array of objects with "speaker" and "text"; at most one brief line per scene.
The combined narration and dialogue MUST contain 750–1000 spoken words total; aim for 800–900. Never submit fewer than 750 words.
Do not repeat sentences, scene openings, actions, settings, or emotional beats. Every scene must introduce new story information.
Give every scene a specific, descriptive title (never "Story Moment" or "Scene 1").
Each visual_prompt must describe a different visible action, prop, location, or camera composition. Avoid repeating "sitting on a log" or "looking at the lantern".
Use a clear beginning, development, setback, teamwork, resolution, and closing message across the 20 scenes.
Every visual_prompt should describe a distinct shot or action, and it must explicitly say Bruno matches the exact canonical design above.
No text, titles, captions, logos, or watermarks inside the image itself.
"""
    command = [
        args.llama, "cli", "-hf", args.model,
        "--single-turn", "--no-display-prompt", "--jinja",
        "--temp", "0.68", "--top-p", "0.86", "--top-k", "32",
        "--presence-penalty", "1.4",
        "-c", "12288", "-n", "3600", "-t", "4", "-p", prompt
    ]

    last_error = None
    episode = None
    for attempt in range(1, 7):
        print(f"Generating long-form episode, attempt {attempt}/6: {short.get('title', '')}", flush=True)
        try:
            attempt_prompt = prompt if attempt == 1 else (
                prompt + "\nRETRY REQUIREMENT: The previous response was rejected because "
                + str(last_error) + ". Produce a complete response with all 20 scenes and "
                + "at least 750 spoken words, 20 distinct scenes, no repeated sentences, and a different action in every scene. Do not shorten or omit scenes."
            )
            attempt_command = command[:-1] + [attempt_prompt]
            completed = subprocess.run(
                attempt_command, check=False, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=args.timeout
            )
            if completed.returncode != 0:
                raise RuntimeError((completed.stderr or "llama.cpp failed")[-3000:])
            raw = extract_json(completed.stdout)
            if str(raw.get("title", "")).strip() != str(short.get("title", "")).strip():
                raise ValueError("Long-form title must match the approved Short")
            if not isinstance(raw.get("themes"), list) or not raw.get("moral"):
                raise ValueError("Long-form story must include themes and a moral")
            scenes = raw.get("scenes")
            if not isinstance(scenes, list) or len(scenes) != 20:
                raise ValueError("Long-form story must contain exactly 20 scenes")

            processed = []
            for index, scene in enumerate(scenes, start=1):
                if not isinstance(scene, dict):
                    raise ValueError(f"Scene {index} must be a JSON object")

                narration = str(scene.get("narration", scene.get("voiceover", ""))).strip()
                if not narration:
                    raise ValueError(f"Scene {index} narration is empty")

                # Small local models occasionally omit optional creative metadata.
                # Recover it from the actual narration rather than rejecting a usable story.
                title = str(
                    scene.get("title")
                    or scene.get("scene_title")
                    or scene.get("heading")
                    or ""
                ).strip()
                if not title or re.fullmatch(r"(story moment|scene|story scene)(\s+\d+)?", title, re.I):
                    title = title_from_narration(narration, index)
                visual_prompt = str(
                    scene.get("visual_prompt")
                    or scene.get("image_prompt")
                    or (
                        "Show this distinct story moment: " + narration
                        + ". Match Bruno to the exact approved reference image and canonical clothing. "
                        + "Use a child-friendly cinematic 3D storybook composition, warm natural light, "
                        + "clear character expressions, and a distinct camera angle. No text or watermark."
                    )
                ).strip()
                raw_dialogue = scene.get("dialogue", [])
                if raw_dialogue is None:
                    raw_dialogue = []
                if not isinstance(raw_dialogue, list):
                    raise ValueError(f"Scene {index} dialogue must be a list")
                dialogue = [
                    {
                        "speaker": str(line.get("speaker", "Bruno")),
                        "text": str(line.get("text", "")).strip()
                    }
                    for line in raw_dialogue[:1]
                    if isinstance(line, dict) and str(line.get("text", "")).strip()
                ]
                scene_word_count = len((narration + " " + " ".join(line["text"] for line in dialogue)).split())
                if not 15 <= scene_word_count <= 65:
                    raise ValueError(f"Scene {index} must contain 15–65 spoken words; got {scene_word_count}")
                processed.append({
                    "id": f"scene_{index:02d}",
                    "title": title,
                    "duration_seconds": 20,
                    "visual_prompt": BRUNO_ANCHOR + " " + visual_prompt,
                    "narration": narration,
                    "dialogue": dialogue
                })

            spoken = " ".join(
                scene["narration"] + " " + " ".join(line["text"] for line in scene["dialogue"])
                for scene in processed
            )
            word_count = len(spoken.split())
            if not 750 <= word_count <= 1000:
                raise ValueError(f"Long-form narration must be 750–1000 words; got {word_count}")
            validate_scene_progression(processed)
            titles = [scene["title"].strip().lower() for scene in processed]
            if len(set(titles)) != len(titles):
                raise ValueError("Every scene must have a unique descriptive title")

            episode = {
                "episode_id": short["episode_id"] + "_long",
                "series": "Bruno Tales",
                "title": short["title"],
                "language": "en-US",
                "target_age": "3–7",
                "themes": raw["themes"],
                "moral": str(raw["moral"]),
                "source_short_episode": short["episode_id"],
                "formats": {
                    "short": {"enabled": False, "target_seconds": 55, "aspect_ratio": "9:16"},
                    "long": {"enabled": True, "target_seconds": 420, "aspect_ratio": "16:9"}
                },
                "scenes": processed,
                "assets": {scene["id"]: scene["id"] + ".png" for scene in processed}
            }
            break
        except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError, RuntimeError, json.JSONDecodeError) as exc:
            last_error = str(exc)
            print(f"WARNING: long-form attempt {attempt} rejected: {last_error}", file=sys.stderr)

    if episode is None:
        print(f"ERROR: Could not create a valid long-form story: {last_error}", file=sys.stderr)
        return 1

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(episode, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Created long-form story: {target} ({word_count} spoken words)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
