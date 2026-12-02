#!/usr/bin/env python3
"""Create vertical story scenes while preserving the approved Bruno reference image intact."""
import argparse
import json
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H = 1080, 1920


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
    resized = image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)
    x = (resized.width - w) // 2
    y = (resized.height - h) // 2
    return resized.crop((x, y, x + w, y + h))


def fit_square(image, max_size):
    scale = min(max_size / image.width, max_size / image.height)
    return image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("episode")
    parser.add_argument("--reference-image", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    episode = json.loads(Path(args.episode).read_text(encoding="utf-8"))
    reference_path = Path(args.reference_image)
    if not reference_path.is_file():
        raise FileNotFoundError(f"Approved Bruno reference not found: {reference_path}")
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)

    with Image.open(reference_path) as source:
        reference = source.convert("RGB")

    # Use a blurred, darkened full-frame copy as a background. The foreground
    # reference is placed unaltered so Bruno's face, outfit and proportions survive.
    square = fit_square(reference, 1000)
    scene_tints = [
        (14, 43, 30, 95),
        (18, 54, 43, 100),
        (35, 48, 28, 90),
        (24, 54, 42, 100),
        (12, 42, 35, 100),
    ]

    for index, scene in enumerate(episode["scenes"]):
        background = cover(reference, (W, H)).filter(ImageFilter.GaussianBlur(34))
        background = ImageEnhance.Brightness(background).enhance(0.52)
        canvas = background.convert("RGBA")
        overlay = Image.new("RGBA", (W, H), scene_tints[index % len(scene_tints)])
        canvas = Image.alpha_composite(canvas, overlay)

        # Keep the approved reference artwork intact; no AI cutout or repainting.
        x = (W - square.width) // 2
        y = 265
        canvas.paste(square, (x, y))

        draw = ImageDraw.Draw(canvas)
        draw.rounded_rectangle(
            (48, 48, W - 48, 220), radius=34,
            fill=(8, 36, 27, 222), outline=(238, 222, 174, 170), width=2
        )
        title = textwrap.fill(scene.get("title", f"Scene {index + 1}"), width=26)
        draw.multiline_text(
            (W // 2, 134), title, font=font(43), fill=(255, 250, 232),
            anchor="mm", align="center", spacing=5
        )

        caption = textwrap.fill(scene.get("narration", ""), width=48)
        panel_top = 1370
        draw.rounded_rectangle(
            (42, panel_top, W - 42, 1870), radius=32,
            fill=(7, 33, 25, 235), outline=(239, 222, 174, 160), width=2
        )
        draw.multiline_text(
            (W // 2, panel_top + 250), caption, font=font(31),
            fill=(255, 250, 236), anchor="mm", align="center", spacing=10
        )
        target = output / f"{scene['id']}.png"
        canvas.convert("RGB").save(target, quality=95)
        print(f"Created intact-reference scene: {target}")

    print(f"Created {len(episode['scenes'])} scenes using the approved Bruno image unchanged.")


if __name__ == "__main__":
    main()
