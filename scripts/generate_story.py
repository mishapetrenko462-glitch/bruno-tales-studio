#!/usr/bin/env python3
"""Generate a fresh, child-safe Bruno Tales episode using local Qwen3."""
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

PLANS = [
    {
        "title": "Bruno and the Tiny Bridge",
        "outline": "A tiny snail wants to cross a shallow woodland stream to reach a fresh green patch. Bruno helps make a safe little bridge from broad stones beside the bank.",
        "friend": "a tiny garden snail", "setting": "a shallow woodland stream",
        "goal": "reach a fresh green patch on the other side",
        "problem": "the stepping stones are too far apart",
        "clue": "several broad, flat stones beside the bank",
        "tool": "the flat stones, one at a time",
        "result": "the snail reaches the green patch and waves happily",
        "lesson": "patient teamwork makes small steps possible",
        "tags": ["snail", "bridge", "stepping stones", "crossing"]
    },
    {
        "title": "Bruno and the Lantern with No Light",
        "outline": "A young hedgehog is preparing a lantern walk, but the paper lantern looks plain in the evening. Bruno helps decorate it with safe flowers and colorful leaves, without using candles or fire.",
        "friend": "a young hedgehog", "setting": "a little clearing at sunset",
        "goal": "make a lantern for the evening walk",
        "problem": "the paper lantern has no light and looks plain",
        "clue": "bright fallen leaves and flower shapes nearby",
        "tool": "colorful leaves and flower shapes as decorations",
        "result": "the hedgehog proudly carries a beautiful decorated lantern",
        "lesson": "imagination can brighten an ordinary day",
        "tags": ["lantern", "hedgehog", "decoration", "sunset"]
    },
    {
        "title": "Bruno's Windy-Day Kite",
        "outline": "A rabbit's kite keeps tumbling in a gusty meadow. Bruno helps the rabbit build a small low-flying kite and take turns guiding it safely.",
        "friend": "a playful rabbit", "setting": "a breezy meadow",
        "goal": "fly a little handmade kite",
        "problem": "the strong breeze keeps turning the kite sideways",
        "clue": "a sheltered spot behind a low hedge",
        "tool": "a short ribbon tail and a light paper frame",
        "result": "the little kite glides gently above the grass",
        "lesson": "trying a new plan can turn frustration into fun",
        "tags": ["kite", "rabbit", "wind", "meadow"]
    },
    {
        "title": "Bruno and the Sleepy Bee",
        "outline": "A tired bee needs a quiet place to rest after a long morning among flowers. Bruno helps find a calm patch of blossoms and gives the bee space to rest.",
        "friend": "a sleepy honeybee", "setting": "a sunny flower garden",
        "goal": "find a quiet place for a short rest",
        "problem": "the busiest flowers are full of noise and movement",
        "clue": "a peaceful corner with soft clover blossoms",
        "tool": "a calm flower patch and a little shade",
        "result": "the bee rests peacefully and later buzzes off refreshed",
        "lesson": "everyone needs time to pause and recharge",
        "tags": ["bee", "rest", "clover", "garden"]
    },
    {
        "title": "Bruno's Missing Music Note",
        "outline": "A young songbird forgets the tune for the forest concert. Bruno helps the bird listen to raindrops, rustling leaves, and acorns to find a new melody.",
        "friend": "a young songbird", "setting": "the forest music stage",
        "goal": "remember a tune for the woodland concert",
        "problem": "the first music note has slipped from the bird's memory",
        "clue": "a gentle rhythm in the raindrops and rustling leaves",
        "tool": "the sounds of nature as a new rhythm",
        "result": "the bird sings a fresh tune with confidence",
        "lesson": "a new idea can grow when we listen closely",
        "tags": ["songbird", "music", "concert", "melody"]
    },
    {
        "title": "Bruno and the Pebble Painter",
        "outline": "An otter wants to decorate a riverside pebble garden. Bruno helps arrange smooth stones and fallen leaves into patterns without taking anything living.",
        "friend": "a cheerful river otter", "setting": "a quiet bend in the river",
        "goal": "create a pretty pebble garden",
        "problem": "the stones all look the same when piled together",
        "clue": "different shapes and colors among the smooth pebbles",
        "tool": "pebbles and fallen leaves arranged in patterns",
        "result": "the riverbank becomes a lovely little pebble garden",
        "lesson": "creativity helps us notice beauty in simple things",
        "tags": ["otter", "pebbles", "patterns", "river"]
    },
    {
        "title": "Bruno's Snowflake Surprise",
        "outline": "On the first gentle snowfall, Bruno helps a young fox notice how every snowflake has a different shape. They make a little snowflake gallery using drawings.",
        "friend": "a curious young fox", "setting": "a snowy forest clearing",
        "goal": "make a gallery of snowflake shapes",
        "problem": "the snowflakes melt before they can be studied",
        "clue": "each flake leaves a different pattern on a dark mitten",
        "tool": "simple drawings on a sheet of blue paper",
        "result": "the fox makes a gallery of wonderfully different snowflakes",
        "lesson": "small details make the world special",
        "tags": ["snowflake", "fox", "winter", "snow"]
    },
    {
        "title": "Bruno and the Garden of Big Feelings",
        "outline": "A young rabbit feels impatient because garden seedlings grow slowly. Bruno helps the rabbit care for the plants and understand that growth takes time.",
        "friend": "a young rabbit", "setting": "a little vegetable garden",
        "goal": "help the seedlings grow tall",
        "problem": "the tiny plants seem to change very slowly",
        "clue": "a new green leaf at the edge of one seedling",
        "tool": "gentle watering and a simple growth chart",
        "result": "the rabbit notices a new leaf and feels proud",
        "lesson": "good things often need patience and care",
        "tags": ["garden", "seedlings", "rabbit", "watering"]
    },
    {
        "title": "Bruno's Acorn Delivery",
        "outline": "A squirrel needs to deliver acorns to several tree hollows before sunset. Bruno helps make a simple map so the squirrel can remember each stop.",
        "friend": "a busy red squirrel", "setting": "a path winding between old oak trees",
        "goal": "deliver acorns to different tree hollows",
        "problem": "the squirrel keeps forgetting which hollow comes next",
        "clue": "a mossy stone near the first tree",
        "tool": "a simple leaf map with clear marks",
        "result": "every acorn reaches the right hollow before sunset",
        "lesson": "a little planning makes teamwork easier",
        "tags": ["squirrel", "acorns", "map", "delivery"]
    },
    {
        "title": "Bruno and the Quiet Drum",
        "outline": "A shy badger wants to join the forest band but worries about making a loud sound. Bruno helps the friends find a gentle rhythm everyone can play.",
        "friend": "a shy young badger", "setting": "a small woodland music circle",
        "goal": "join the forest band",
        "problem": "the badger is worried the drum will be too loud",
        "clue": "a soft tapping rhythm made by falling seeds",
        "tool": "quiet taps and a slow shared beat",
        "result": "the badger joins the music with a gentle rhythm",
        "lesson": "everyone can contribute in their own way",
        "tags": ["badger", "drum", "music", "rhythm"]
    },
    {
        "title": "Bruno's Rainbow Puddle",
        "outline": "After a rain shower, Bruno and a duck explore rainbow reflections in puddles and help a little frog find its favorite pond.",
        "friend": "a little green frog", "setting": "a path dotted with rain puddles",
        "goal": "find the frog's favorite pond",
        "problem": "the rain has made several puddles look alike",
        "clue": "a rainbow reflection beside a patch of reeds",
        "tool": "the frog's memory and a row of familiar reeds",
        "result": "the frog finds its pond and gives a joyful hop",
        "lesson": "careful observation can help us find our way",
        "tags": ["rainbow", "puddle", "frog", "pond"]
    },
    {
        "title": "Bruno and the Paper Boat Parade",
        "outline": "A mouse wants to hold a tiny stream parade. Bruno helps fold leaf boats from fallen leaves and plans a gentle parade along the stream edge.",
        "friend": "a cheerful field mouse", "setting": "a calm streamside picnic spot",
        "goal": "organize a tiny boat parade",
        "problem": "the mouse has no boats for the celebration",
        "clue": "large fallen leaves with strong veins",
        "tool": "folded fallen leaves and a safe shallow runnel",
        "result": "the leaf boats float past the friends in a cheerful parade",
        "lesson": "sharing a simple idea can bring everyone together",
        "tags": ["mouse", "leaf boat", "parade", "stream"]
    },
    {
        "title": "Bruno's Starry Picnic",
        "outline": "Clouds cover the sky just before a planned stargazing picnic. Bruno and friends make a star map from memory and wait together for the clouds to part.",
        "friend": "a curious little fox", "setting": "a hilltop picnic blanket",
        "goal": "enjoy a night of stargazing",
        "problem": "soft clouds cover the stars",
        "clue": "the shape of the Big Dipper remembered by the fox",
        "tool": "a hand-drawn star map and patient waiting",
        "result": "a clear patch opens and the friends spot their favorite stars",
        "lesson": "good company can make waiting worthwhile",
        "tags": ["stars", "picnic", "clouds", "star map"]
    },
    {
        "title": "Bruno and the Helpful Shadow",
        "outline": "A little lamb mistakes its long evening shadow for a stranger. Bruno shows how shadows change shape and turns the worry into a playful shadow game.",
        "friend": "a little lamb", "setting": "a sunny hill at late afternoon",
        "goal": "understand a strange shape on the path",
        "problem": "the lamb thinks its long shadow is someone following it",
        "clue": "the shadow moves when the lamb moves",
        "tool": "sunlight and a playful shadow game",
        "result": "the lamb laughs as it makes funny shadow shapes",
        "lesson": "understanding something new can turn worry into curiosity",
        "tags": ["shadow", "lamb", "sunset", "silhouette"]
    },
    {
        "title": "Bruno's Floating Garden",
        "outline": "An otter wants to make a tiny floating garden beside the river. Bruno helps arrange fallen leaves and discover which seeds travel on the water.",
        "friend": "a thoughtful river otter", "setting": "a calm bend in the river",
        "goal": "make a tiny floating garden",
        "problem": "the first leaf raft tips to one side",
        "clue": "a broad leaf that floats steadily",
        "tool": "a balanced leaf raft and a few fallen seeds",
        "result": "a tiny floating garden drifts gently along the bank",
        "lesson": "experiments help us learn what works",
        "tags": ["floating", "garden", "otter", "seeds"]
    },
    {
        "title": "Bruno and the Museum of Little Things",
        "outline": "On a rainy afternoon, forest friends create a tiny museum of ordinary treasures: a feather, a smooth stone, and a curled leaf.",
        "friend": "a thoughtful field mouse", "setting": "a cozy treehouse room during rain",
        "goal": "create a tiny museum",
        "problem": "the friends think only rare things are worth showing",
        "clue": "a feather, smooth stone, and curled leaf",
        "tool": "small labels and a shared display shelf",
        "result": "visitors enjoy the little museum and tell their own stories",
        "lesson": "ordinary things can hold wonderful memories",
        "tags": ["museum", "feather", "stone", "leaf"]
    },
    {
        "title": "Bruno's Berry Basket Mix-Up",
        "outline": "Two friends mix up their berry baskets before a picnic. Bruno helps sort them fairly and reminds everyone to ask before assuming.",
        "friend": "a squirrel and a rabbit", "setting": "a picnic clearing near berry bushes",
        "goal": "prepare the baskets for a shared picnic",
        "problem": "the friends cannot remember which basket belongs to whom",
        "clue": "a tiny ribbon tied to one handle",
        "tool": "careful questions and matching basket labels",
        "result": "the baskets are sorted and everyone shares the picnic",
        "lesson": "asking kindly is better than guessing",
        "tags": ["berries", "basket", "picnic", "sharing"]
    },
    {
        "title": "Bruno and the First Spring Bud",
        "outline": "Bruno notices one early bud and helps friends look for gentle signs of spring without picking any plants.",
        "friend": "a curious young deer", "setting": "a woodland path after winter",
        "goal": "find the first signs of spring",
        "problem": "the forest still looks brown and quiet",
        "clue": "a tiny green bud on a branch",
        "tool": "careful looking and a simple nature notebook",
        "result": "the friends spot several new signs of spring",
        "lesson": "hope can begin with one small sign",
        "tags": ["spring", "bud", "deer", "blossom"]
    },
    {
        "title": "Bruno's Little Library",
        "outline": "A young fox wants to share favorite stories. Bruno and friends create a weather-safe book nook and take turns reading.",
        "friend": "a book-loving young fox", "setting": "a sheltered corner of the treehouse",
        "goal": "share favorite stories with friends",
        "problem": "the books need a dry and tidy place",
        "clue": "an unused wooden shelf under the roof",
        "tool": "a small shelf and a turn-taking reading list",
        "result": "the friends open a cozy little story corner",
        "lesson": "stories become more special when shared",
        "tags": ["library", "fox", "books", "reading"]
    },
    {
        "title": "Bruno and the Echoing Hill",
        "outline": "Bruno hears his own voice echo from a hill and helps a curious lamb discover how echoes work through a gentle call-and-response game.",
        "friend": "a curious young lamb", "setting": "a grassy hill above the forest",
        "goal": "understand the funny repeated sound",
        "problem": "the lamb thinks another animal is hiding nearby",
        "clue": "the sound repeats after Bruno calls",
        "tool": "a gentle call-and-response game",
        "result": "the lamb learns to make its own cheerful echo",
        "lesson": "curiosity helps us understand the world",
        "tags": ["echo", "hill", "lamb", "voice"]
    }
]

STOPWORDS = set("""
bruno the and a an to of in on at with for is was were be it its his her they
them their he she we you i as by from that this then when where what who how
but so very little one friend friends forest said looked look helped help found
new day morning kind kindness smiled smile
""".split())


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def next_episode_number(stories_dir):
    numbers = []
    for path in stories_dir.glob("episode_*.json"):
        match = re.fullmatch(r"episode_(\d{3,})", path.stem)
        if match:
            numbers.append(int(match.group(1)))
    return max(numbers, default=0) + 1


def read_history(stories_dir):
    history = []
    for path in sorted(stories_dir.glob("episode_*.json")):
        try:
            episode = load_json(path)
        except (OSError, json.JSONDecodeError):
            continue
        scenes = episode.get("scenes", [])
        plot = " ".join(
            "{} {} {}".format(
                scene.get("title", ""),
                scene.get("narration", ""),
                " ".join(line.get("text", "") for line in scene.get("dialogue", []) if isinstance(line, dict))
            )
            for scene in scenes
        )
        history.append({
            "episode": path.stem,
            "title": str(episode.get("title", "")),
            "moral": str(episode.get("moral", "")),
            "plot": plot[:1600]
        })
    return history


def content_words(text):
    return {
        word for word in re.findall(r"[a-z']{3,}", str(text).lower())
        if word not in STOPWORDS
    }


def jaccard(text_a, text_b):
    words_a, words_b = content_words(text_a), content_words(text_b)
    if not words_a or not words_b:
        return 0.0
    return len(words_a & words_b) / len(words_a | words_b)


def select_plan(episode_number, history):
    used_titles = {item["title"].strip().casefold() for item in history if item["title"].strip()}
    history_words = content_words(" ".join(item["title"] + " " + item["plot"] for item in history))
    start = (episode_number - 8) % len(PLANS)
    for offset in range(len(PLANS)):
        plan = PLANS[(start + offset) % len(PLANS)]
        if plan["title"].casefold() in used_titles:
            continue
        overlap = sum(1 for tag in plan["tags"] if content_words(tag) & history_words)
        if overlap >= 3:
            continue
        return plan
    raise RuntimeError("The story plan bank is exhausted. Add new original story plans.")


def extract_json(output):
    start = output.find("{")
    if start < 0:
        raise ValueError("No JSON object in model response")
    depth, in_string, escaped = 0, False, False
    for index in range(start, len(output)):
        char = output[index]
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


def build_prompt(character, history, episode_number, plan, retry_note=""):
    identity = character.get("visual_identity", {}).get("description", BRUNO_ANCHOR)
    previous = [
        {"episode": item["episode"], "title": item["title"], "moral": item["moral"], "plot": item["plot"][:450]}
        for item in history
    ]
    return f"""/no_think
You are the lead writer of Bruno Tales, an original English-language storybook cartoon for children aged 3–7.

Create episode {episode_number:03d}. Use this exact, distinctive story plan. Do not replace it with a generic forest mystery.
EXACT TITLE: {plan["title"]}
STORY PREMISE: {plan["outline"]}
REQUIRED ELEMENTS: {", ".join(plan["tags"])}

BRUNO'S CANONICAL DESIGN:
{identity}
Every visual_prompt must explicitly include:
{BRUNO_ANCHOR}

Write natural, simple American English for a warm male storybook narrator. Use short sentences, gentle humor, kindness, and a positive ending. Avoid danger, violence, bullying, cruelty, or unsafe instructions. Use original characters only.

Return ONLY valid JSON, with no Markdown or commentary.
Required top-level keys: "title", "themes", "moral", "scenes".
The title must be exactly "{plan["title"]}".
There must be exactly five scenes. Every scene requires: "id", "title", "duration_seconds", "visual_prompt", "narration", "dialogue".
Use ids scene_01 through scene_05; duration_seconds is 10.
Narration: one short sentence per scene. Dialogue: an array of objects with "speaker" and "text"; maximum one short dialogue line per scene.
Total spoken words across narration and dialogue: 65–85.
Each scene must advance the specified premise. Do not reuse the events, problem, solution, characters, or discovery in previous episodes.

PREVIOUS EPISODES — avoid their plots and titles:
{json.dumps(previous, ensure_ascii=False, indent=2)}

{retry_note}
"""


def make_fallback(episode_id, plan, character):
    identity = character.get("visual_identity", {}).get("description", BRUNO_ANCHOR)
    friend = plan["friend"]
    narrations = [
        f"On a bright morning, Bruno met {friend} beside {plan['setting']}.",
        f"{friend.capitalize()} hoped to {plan['goal']}, but {plan['problem']} made it tricky.",
        f"Bruno listened carefully and noticed {plan['clue']}, which gave them a helpful idea.",
        f"Together, they used {plan['tool']}, taking turns and helping each other along the way.",
        f"At last, {plan['result']}. They smiled proudly, learning that {plan['lesson']}."
    ]
    scenes = []
    scene_titles = [
        "A Forest Meeting", "A Little Challenge", "Bruno Notices Something",
        "A Plan Made Together", "A Happy Ending"
    ]
    actions = [
        f"Bruno greets {friend} beside {plan['setting']}; warm forest morning.",
        f"{friend.capitalize()} explains the small problem to Bruno; both look thoughtful and calm.",
        f"Bruno notices {plan['clue']}; clear, child-friendly view of the discovery.",
        f"Bruno and {friend} use {plan['tool']}; show gentle teamwork and safe actions.",
        f"Bruno and {friend} celebrate: {plan['result']}; cheerful forest ending."
    ]
    for index in range(5):
        scenes.append({
            "id": f"scene_{index + 1:02d}",
            "title": scene_titles[index],
            "duration_seconds": 10,
            "visual_prompt": f"{BRUNO_ANCHOR} {identity} {actions[index]} Polished 3D storybook scene, warm natural lighting, no text in image.",
            "narration": narrations[index],
            "dialogue": []
        })
    spoken = " ".join(scene["narration"] for scene in scenes)
    count = len(spoken.split())
    if count < 60:
        scenes[-1]["narration"] += " It was a lovely day."
        count = len(" ".join(scene["narration"] for scene in scenes).split())
    if count > 90:
        raise RuntimeError(f"Fallback voiceover is too long: {count} words")
    return {
        "episode_id": episode_id,
        "series": "Bruno Tales",
        "title": plan["title"],
        "language": "en-US",
        "target_age": "3–7",
        "themes": ["kindness", "teamwork", "curiosity"],
        "moral": plan["lesson"],
        "formats": {
            "short": {"enabled": True, "target_seconds": 55, "aspect_ratio": "9:16"},
            "long": {"enabled": False, "target_seconds": 300, "aspect_ratio": "16:9"}
        },
        "scenes": scenes,
        "assets": {scene["id"]: scene["id"] + ".png" for scene in scenes}
    }


def validate_model_story(raw, episode_id, plan, history, character):
    if not isinstance(raw, dict):
        raise ValueError("Model output is not a JSON object")
    if str(raw.get("title", "")).strip().casefold() != plan["title"].casefold():
        raise ValueError(f'Title must be exactly "{plan["title"]}"')
    if not isinstance(raw.get("themes"), list) or not raw.get("moral"):
        raise ValueError("Themes and moral are required")
    if not isinstance(raw.get("scenes"), list) or len(raw["scenes"]) != 5:
        raise ValueError("Exactly five scenes are required")

    identity = character.get("visual_identity", {}).get("description", BRUNO_ANCHOR)
    scenes = []
    for index, scene in enumerate(raw["scenes"], start=1):
        for field in ("title", "visual_prompt", "narration", "dialogue"):
            if field not in scene:
                raise ValueError(f"Scene {index} is missing {field}")
        if not isinstance(scene["dialogue"], list):
            raise ValueError(f"Scene {index} dialogue must be a list")
        if not str(scene["narration"]).strip():
            raise ValueError(f"Scene {index} narration is empty")
        dialogue = [
            {"speaker": str(line.get("speaker", "Bruno")), "text": str(line.get("text", "")).strip()}
            for line in scene["dialogue"][:1]
            if isinstance(line, dict) and str(line.get("text", "")).strip()
        ]
        scenes.append({
            "id": f"scene_{index:02d}",
            "title": str(scene["title"]).strip(),
            "duration_seconds": 10,
            "visual_prompt": f"{BRUNO_ANCHOR} {identity} {str(scene['visual_prompt']).strip()}",
            "narration": str(scene["narration"]).strip(),
            "dialogue": dialogue
        })

    spoken = " ".join(
        scene["narration"] + " " + " ".join(line["text"] for line in scene["dialogue"])
        for scene in scenes
    )
    count = len(spoken.split())
    if not 60 <= count <= 90:
        raise ValueError(f"Voiceover length should be 65–85 words; model produced {count}")

    generated_plot = plan["title"] + " " + str(raw["moral"]) + " " + " ".join(
        scene["title"] + " " + scene["narration"] + " " + " ".join(line["text"] for line in scene["dialogue"])
        for scene in scenes
    )
    for previous in history:
        previous_plot = previous["title"] + " " + previous["moral"] + " " + previous["plot"]
        if jaccard(generated_plot, previous_plot) >= 0.38:
            raise ValueError(f"Story resembles previous episode {previous['episode']}")

    return {
        "episode_id": episode_id,
        "series": "Bruno Tales",
        "title": plan["title"],
        "language": "en-US",
        "target_age": "3–7",
        "themes": raw["themes"],
        "moral": str(raw["moral"]),
        "formats": {
            "short": {"enabled": True, "target_seconds": 55, "aspect_ratio": "9:16"},
            "long": {"enabled": False, "target_seconds": 300, "aspect_ratio": "16:9"}
        },
        "scenes": scenes,
        "assets": {scene["id"]: scene["id"] + ".png" for scene in scenes}
    }


def main():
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

    history = read_history(stories_dir)
    plan = select_plan(episode_number, history)
    episode = None
    rejection = ""
    for attempt in range(1, 3):
        prompt = build_prompt(character, history, episode_number, plan, rejection)
        command = [
            args.llama, "cli", "-hf", args.model,
            "--single-turn", "--no-display-prompt", "--jinja",
            "--temp", str(0.65 if attempt == 1 else 0.78),
            "--top-p", "0.85", "--top-k", "30",
            "--presence-penalty", "1.5",
            "-c", "8192", "-n", "1200", "-t", "4", "-p", prompt
        ]
        print(f"Qwen3 generation attempt {attempt}/2: {plan['title']}", flush=True)
        try:
            completed = subprocess.run(
                command, check=False, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=args.timeout
            )
            if completed.returncode != 0:
                raise RuntimeError((completed.stderr or "llama.cpp failed")[-2500:])
            raw = extract_json(completed.stdout)
            episode = validate_model_story(raw, episode_id, plan, history, character)
            print("Qwen3 story passed title, duplicate, scene, and length validation.", flush=True)
            break
        except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError, RuntimeError) as exc:
            rejection = f"Your previous output was rejected: {exc}. Correct the issue and return only the required JSON, following the exact title and story premise."
            print(f"WARNING: attempt {attempt} rejected: {exc}", file=sys.stderr)

    if episode is None:
        print("Qwen3 did not produce a valid story. Using the curated unique fallback for this episode.", file=sys.stderr)
        episode = make_fallback(episode_id, plan, character)

    target.write_text(json.dumps(episode, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {episode_id}: {episode['title']}")
    print(f"STORY_FILE={target.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
