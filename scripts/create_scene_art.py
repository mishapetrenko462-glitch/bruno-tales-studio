#!/usr/bin/env python3
"""Create vertical or widescreen story scenes while preserving Bruno's reference image intact."""
import argparse
import json
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance


PALETTES = [
    (14, 43, 30, 95),
    (18, 54, 43, 100),
    (35, 48, 28, 90),
    (24, 54, 42, 100),
    (12, 42, 35, 100),
]


def font(size):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def cover(image, size):
    w, h = size
    scale = max(w / image.width, h / image.height)
    resized = image.resize(
        (int(image.width * scale), int(image.height * scale)),
        Image.Resampling.LANCZOS
    )
    x = (resized.width - w) // 2
    y = (resized.height - h) // 2
    return resized.crop((x, y, x + w, y + h))


def fit_square(image, max_size):
    scale = min(max_size / image.width, max_size / image.height)
    return image.resize(
        (int(image.width * scale), int(image.height * scale)),
        Image.Resampling.LANCZOS
    )


def add_background(reference, size, tint):
    background = cover(reference, size).filter(ImageFilter.GaussianBlur(34))
    background = ImageEnhance.Brightness(background).enhance(0.52)
    canvas = background.convert("RGBA")
    overlay = Image.new("RGBA", size, tint)
    return Image.alpha_composite(canvas, overlay)


def make_vertical(reference, scene, index, total, output):
    w, h = 1080, 1920
    canvas = add_background(reference, (w, h), PALETTES[index % len(PALETTES)])
    square = fit_square(reference, 1000)

    # Preserve the approved image without segmentation, repainting, or stretching.
    x = (w - square.width) // 2
    y = 265
    canvas.paste(square, (x, y))

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        (48, 48, w - 48, 220), radius=34,
        fill=(8, 36, 27, 222), outline=(238, 222, 174, 170), width=2
    )
    title = textwrap.fill(scene.get("title", f"Scene {index + 1}"), width=26)
    draw.multiline_text(
        (w // 2, 134), title, font=font(43), fill=(255, 250, 232),
        anchor="mm", align="center", spacing=5
    )

    caption = textwrap.fill(scene.get("narration", ""), width=48)
    panel_top = 1370
    draw.rounded_rectangle(
        (42, panel_top, w - 42, 1870), radius=32,
        fill=(7, 33, 25, 235), outline=(239, 222, 174, 160), width=2
    )
    draw.multiline_text(
        (w // 2, panel_top + 250), caption, font=font(31),
        fill=(255, 250, 236), anchor="mm", align="center", spacing=10
    )
    canvas.convert("RGB").save(output, quality=95)


def scene_theme(scene):
    title = str(scene.get("title", "")).lower()
    narration = str(scene.get("narration", "")).lower()
    text = title + " " + narration
    themes = (
        ("stream", ("stream", "river", "water", "pond")),
        ("treehouse", ("treehouse", "tree house", "branch")),
        ("night", ("stars", "starry", "moon", "night", "evening", "sky")),
        ("food", ("bread", "cheese", "snack", "picnic")),
        ("leaves", ("leaf", "leaves", "flower", "petal", "blossom")),
        ("path", ("path", "walk", "trail", "forest edge", "travel")),
        ("lantern", ("lantern", "light", "glow")),
        ("friend", ("hedgehog", "friend", "help", "together")),
    )
    scores = []
    for order, (theme, words) in enumerate(themes):
        score = sum(text.count(word) for word in words)
        score += 2 * sum(title.count(word) for word in words)
        scores.append((score, -order, theme))
    best = max(scores)
    return best[2] if best[0] else "forest"


def draw_scene_vignette(draw, box, theme):
    import math
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    if theme == "lantern":
        draw.line((cx, y0 + 20, cx, cy - 48), fill=(235, 207, 130), width=7)
        draw.rounded_rectangle((cx - 48, cy - 58, cx + 48, cy + 58), radius=16, outline=(245, 218, 153), width=8)
        draw.ellipse((cx - 23, cy - 25, cx + 23, cy + 28), fill=(255, 218, 116))
        for a in range(0, 360, 45):
            px, py = cx + int(math.cos(math.radians(a))*72), cy + int(math.sin(math.radians(a))*72)
            draw.ellipse((px-5, py-5, px+5, py+5), fill=(255, 231, 157))
    elif theme == "stream":
        for off in (-34, 0, 34):
            draw.arc((x0+35, cy+off-25, x1-35, cy+off+25), 5, 175, fill=(128, 207, 220), width=8)
        draw.ellipse((cx+42, cy-60, cx+62, cy-40), fill=(230, 241, 222))
    elif theme == "leaves":
        for dx, dy in ((-48,-18),(18,-45),(54,20),(-10,48)):
            x, y = cx+dx, cy+dy
            draw.ellipse((x-35,y-17,x+35,y+17), fill=(126,177,104), outline=(220,218,155), width=3)
            draw.line((x-25,y,x+25,y), fill=(224,226,164), width=3)
    elif theme == "treehouse":
        draw.polygon(((cx-100,cy-5),(cx,cy-88),(cx+100,cy-5)), fill=(139,91,56), outline=(226,194,135))
        draw.rectangle((cx-76,cy-5,cx+76,cy+75), fill=(176,130,79), outline=(238,211,154), width=5)
        draw.rectangle((cx-18,cy+22,cx+18,cy+75), fill=(83,61,44))
    elif theme == "night":
        draw.ellipse((cx-50,cy-50,cx+50,cy+50), fill=(245,224,164))
        draw.ellipse((cx-25,cy-65,cx+75,cy+35), fill=(25,65,54))
        for dx,dy in ((-90,-45),(90,-55),(80,70),(-90,70),(0,-95)):
            draw.ellipse((cx+dx-6,cy+dy-6,cx+dx+6,cy+dy+6), fill=(255,232,164))
    elif theme == "food":
        draw.ellipse((cx-105,cy-42,cx+105,cy+48), fill=(191,145,86), outline=(245,219,168), width=6)
        draw.ellipse((cx-58,cy-23,cx+58,cy+25), fill=(245,218,151))
    elif theme == "path":
        draw.polygon(((cx-40,y1),(cx+40,y1),(cx+120,y0),(cx-120,y0)), fill=(168,143,100))
        for dx,dy in ((-70,40),(60,5),(-35,-35),(40,-65)):
            draw.ellipse((cx+dx-8,cy+dy-8,cx+dx+8,cy+dy+8), fill=(229,213,167))
    else:
        draw.ellipse((cx-58,cy-50,cx+58,cy+65), fill=(190,145,103), outline=(239,211,165), width=5)
        for dx in range(-48,49,24):
            draw.line((cx+dx,cy-35,cx+dx*1.35,cy-90), fill=(107,82,62), width=7)
        draw.ellipse((cx-28,cy-3,cx-14,cy+12), fill=(55,42,34))
        draw.ellipse((cx+14,cy-3,cx+28,cy+12), fill=(55,42,34))


def make_horizontal(reference, scene, index, total, output):
    w, h = 1920, 1080
    theme = scene_theme(scene)
    shift = {"lantern":0,"stream":1,"leaves":2,"treehouse":3,"night":4,"path":1,"food":2,"friend":3}.get(theme,0)
    canvas = add_background(reference, (w, h), PALETTES[(index + shift) % len(PALETTES)])
    # Keep the canonical Bruno artwork intact; vary framing and add a story-specific vignette.
    square = fit_square(reference, 790 + (index % 4) * 34)
    x = 55 + (index % 3) * 24
    y = (h - square.height) // 2 + ((index % 3) - 1) * 18
    canvas.paste(square, (x, y))
    draw = ImageDraw.Draw(canvas)
    left, right = 1000, w - 55
    draw.rounded_rectangle((left,48,right,300), radius=34, fill=(8,36,27,225), outline=(238,222,174,185), width=3)
    title = textwrap.fill(scene.get("title", f"Scene {index+1}"), width=25)
    draw.multiline_text(((left+right)//2,170), title, font=font(55), fill=(255,250,232), anchor="mm", align="center", spacing=8)
    draw.rounded_rectangle((left+22,325,right-22,605), radius=30, fill=(18,61,48,220), outline=(239,222,174,140), width=2)
    draw_scene_vignette(draw, (left+30,333,right-30,597), theme)
    draw.rounded_rectangle((left,630,right,1005), radius=34, fill=(7,33,25,238), outline=(239,222,174,165), width=3)
    caption = textwrap.fill(scene.get("narration", ""), width=39)
    draw.multiline_text(((left+right)//2,817), caption, font=font(37), fill=(255,250,236), anchor="mm", align="center", spacing=12)
    draw.text((right-20,1040), f"BRUNO TALES  •  SCENE {index+1}/{total}", font=font(22), fill=(255,246,220), anchor="rs")
    canvas.convert("RGB").save(output, quality=95)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("episode")
    parser.add_argument("--reference-image", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--aspect", choices=("vertical", "horizontal"), default="vertical")
    args = parser.parse_args()

    episode = json.loads(Path(args.episode).read_text(encoding="utf-8"))
    reference_path = Path(args.reference_image)
    if not reference_path.is_file():
        raise FileNotFoundError(f"Approved Bruno reference not found: {reference_path}")
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    with Image.open(reference_path) as source:
        reference = source.convert("RGB")

    scenes = episode.get("scenes", [])
    if not scenes:
        raise ValueError("Episode must contain at least one scene")

    for index, scene in enumerate(scenes):
        target = output_dir / f"{scene['id']}.png"
        if args.aspect == "horizontal":
            make_horizontal(reference, scene, index, len(scenes), target)
        else:
            make_vertical(reference, scene, index, len(scenes), target)
        print(f"Created {args.aspect} intact-reference scene: {target}")

    print(f"Created {len(scenes)} {args.aspect} scenes using Bruno's approved image unchanged.")


if __name__ == "__main__":
    main()
