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


def make_horizontal(reference, scene, index, total, output):
    w, h = 1920, 1080
    canvas = add_background(reference, (w, h), PALETTES[index % len(PALETTES)])

    # Wide composition: keep the original square reference on the left,
    # use a separate readable story panel on the right.
    square = fit_square(reference, 900)
    canvas.paste(square, (70, (h - square.height) // 2))

    draw = ImageDraw.Draw(canvas)
    left = 1030
    right = w - 60
    draw.rounded_rectangle(
        (left, 78, right, 310), radius=38,
        fill=(8, 36, 27, 228), outline=(238, 222, 174, 175), width=3
    )
    title = textwrap.fill(scene.get("title", f"Scene {index + 1}"), width=26)
    draw.multiline_text(
        ((left + right) // 2, 195), title, font=font(58),
        fill=(255, 250, 232), anchor="mm", align="center", spacing=8
    )

    draw.rounded_rectangle(
        (left, 350, right, 1000), radius=38,
        fill=(7, 33, 25, 235), outline=(239, 222, 174, 165), width=3
    )
    caption = textwrap.fill(scene.get("narration", ""), width=36)
    draw.multiline_text(
        ((left + right) // 2, 675), caption, font=font(43),
        fill=(255, 250, 236), anchor="mm", align="center", spacing=14
    )
    draw.text(
        (right - 20, 1030), f"BRUNO TALES  •  SCENE {index + 1}/{total}",
        font=font(22), fill=(255, 246, 220), anchor="rs"
    )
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
