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
        if len(words(narration)) < 8:
            raise ValueError(f"Scene {index} has too little distinct story content")
        for sentence in re.split(r"(?<=[.!?])\s+", narration):
            sentence_key = " ".join(words(sentence))
            # Ignore short stock phrases; only reject substantial verbatim repetition.
            if len(sentence_key.split()) >= 14:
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
            {"title": scene.get("title", ""), "narration": scene.get("narration", ""), "dialogue": scene.get("dialogue", [])}
            for scene in short_scenes
        ]
    }

    beats = [
        "Establish the exact setting, main characters, and central problem from the approved Short",
        "Show Bruno noticing the problem and deciding how he can help",
        "Let the other character explain or demonstrate what is wrong",
        "Explore the setting and discover the first useful clue",
        "Try a simple solution that does not work as expected",
        "Show how the first attempt changes the situation",
        "Meet or involve a supporting character who belongs in this story",
        "Gather or prepare something appropriate to the approved story",
        "Work together on a second, more thoughtful plan",
        "Introduce a small harmless complication connected to the main problem",
        "Let Bruno listen carefully and understand a new detail",
        "Use that detail to improve the plan",
        "Show the characters making progress through a clear action",
        "Pause for a warm moment that develops their friendship",
        "Reveal the final obstacle or missing detail",
        "Search, ask, or investigate in a way that fits this story",
        "Solve the main problem through kindness and teamwork",
        "Show the result clearly and how each character feels",
        "Celebrate the outcome with a fitting story-specific moment",
        "End naturally in the approved setting with the Short's original lesson",
    ]
    prompt = f""" /no_think
Write a gentle, original Bruno Tales story for children aged 3–7.
Approved title: {short.get("title", "")}
Approved story facts: {json.dumps(source_summary, ensure_ascii=False)}
Keep the exact premise, characters, setting, problem, and resolution established by the approved Short. Do not invent a different animal, problem, location, or plot. Every scene must logically continue the approved story; use the approved title as the true subject of the story. Natural simple American English. No danger, cruelty, bullying, unsafe instructions, brands, or copyrighted characters.
Write exactly 20 lines, one for each beat below, in order:
{chr(10).join(f"{i+1:02d}. {beat}" for i, beat in enumerate(beats))}
FORMAT EACH LINE EXACTLY: NN|Short scene title|One complete narration sentence of 16–20 words.
Output ONLY those 20 lines. No JSON, no markdown fences, no introduction, no dialogue, no extra lines.
Each line must describe a new action or discovery, not repeat earlier information. Keep the plot coherent and emotionally warm. Preserve the approved story's specific details.
"""
    command = [args.llama, "cli", "-hf", args.model, "--single-turn", "--no-display-prompt", "--jinja", "--temp", "0.55", "--top-p", "0.82", "--top-k", "32", "--presence-penalty", "1.1", "-c", "8192", "-n", "1400", "-t", "4", "-p", prompt]

    last_error = None
    episode = None
    for attempt in range(1, 5):
        print(f"Generating long-form episode, attempt {attempt}/4: {short.get('title', '')}", flush=True)
        try:
            completed = subprocess.run(command, check=False, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=args.timeout)
            if completed.returncode != 0:
                raise RuntimeError((completed.stderr or "llama.cpp failed")[-3000:])
            lines = [line.strip() for line in completed.stdout.splitlines() if line.strip()]
            parsed = []
            for line in lines:
                # Accept the requested pipe format plus common numbered-list variants
                # emitted by small instruction-tuned models (e.g. "Scene 1: ...").
                cleaned = re.sub(r"^[-*•]+\\s*", "", line)
                match = re.match(
                    r"^\\s*(?:scene\\s*)?(\\d{1,2})\\s*[|.)\]:-]\\s*(.*?)\\s*(?:[|:]|—|–)\\s*(.+?)\\s*$",
                    cleaned,
                    flags=re.IGNORECASE,
                )
                if not match:
                    match = re.match(
                        r"^\\s*(?:scene\\s*)?(\\d{1,2})\\s*[|.)\]:-]\\s*(.+?)\\s*$",
                        cleaned,
                        flags=re.IGNORECASE,
                    )
                    if match:
                        number = int(match.group(1))
                        remainder = match.group(2).strip()
                        parts = re.split(r"\\s+[—–]\\s+|\\s*\\|\\s*", remainder, maxsplit=1)
                        title, narration = (parts[0], parts[1]) if len(parts) == 2 else ("", remainder)
                    else:
                        continue
                else:
                    number, title, narration = int(match.group(1)), match.group(2).strip(), match.group(3).strip()
                if 1 <= number <= 20 and narration:
                    parsed.append((number, title, narration))
            if not parsed:
                preview = completed.stdout.strip().replace("\\n", " | ")[:1200]
                print(f"Model output did not match numbered format. Preview: {preview}", file=sys.stderr)
            by_number = {number: (title, narration) for number, title, narration in parsed}
            if len(by_number) != 20:
                raise ValueError(f"Expected 20 numbered story lines; received {len(by_number)}")
            processed = []
            for index in range(1, 21):
                title, narration = by_number[index]
                if not narration:
                    raise ValueError(f"Scene {index} narration is empty")
                if not title:
                    title = title_from_narration(narration, index)
                processed.append({"id": f"scene_{index:02d}", "title": title, "duration_seconds": 20, "visual_prompt": BRUNO_ANCHOR + " Show this distinct story moment: " + narration + ". Use a child-friendly cinematic 3D storybook composition, warm natural light, clear character expressions, and a distinct camera angle. No text or watermark.", "narration": narration, "dialogue": []})

            spoken = " ".join(scene["narration"] + " " + " ".join(line["text"] for line in scene["dialogue"]) for scene in processed)
            word_count = len(spoken.split())
            if not 200 <= word_count <= 420:
                raise ValueError(f"Long-form narration must be 200–420 words; got {word_count}")
            validate_scene_progression(processed)
            titles = [scene["title"].strip().lower() for scene in processed]
            if len(set(titles)) != len(titles):
                raise ValueError("Every scene must have a unique descriptive title")

            episode = {"episode_id": short["episode_id"] + "_long", "series": "Bruno Tales", "title": short["title"], "language": "en-US", "target_age": "3–7", "themes": short.get("themes", []), "moral": str(short.get("moral", "")), "source_short_episode": short["episode_id"], "formats": {"short": {"enabled": False, "target_seconds": 55, "aspect_ratio": "9:16"}, "long": {"enabled": True, "target_seconds": 420, "aspect_ratio": "16:9"}}, "scenes": processed, "assets": {scene["id"]: scene["id"] + ".png" for scene in processed}}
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
