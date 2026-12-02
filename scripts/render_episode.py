#!/usr/bin/env python3
"""Render storyboard cards and mix a Piper narration WAV into an MP4."""
import argparse
import json
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg


def get_font(size: int):
    for candidate in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def make_card(scene, index, total, out: Path, size):
    w, h = size
    img = Image.new("RGB", size, (31, 83, 67))
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, w, int(h * .48)), fill=(126, 181, 133))
    draw.rectangle((0, int(h * .48), w, h), fill=(73, 132, 91))
    draw.ellipse((int(w * .72), int(h * .08), int(w * .88), int(h * .22)), fill=(255, 224, 132))
    cx, cy = w // 2, int(h * .40)
    r = min(w, h) // 7
    fur, outline = (132, 82, 53), (80, 48, 34)
    draw.ellipse((cx-r, cy-r, cx+r, cy+r), fill=fur, outline=outline, width=max(2, r//18))
    draw.ellipse((cx-r*.85, cy-r*1.05, cx-r*.35, cy-r*.55), fill=fur)
    draw.ellipse((cx+r*.35, cy-r*1.05, cx+r*.85, cy-r*.55), fill=fur)
    draw.ellipse((cx-r*.58, cy-r*.25, cx-r*.18, cy+r*.12), fill="white")
    draw.ellipse((cx+r*.18, cy-r*.25, cx+r*.58, cy+r*.12), fill="white")
    draw.ellipse((cx-r*.42, cy-r*.16, cx-r*.25, cy+r*.02), fill=(45, 28, 20))
    draw.ellipse((cx+r*.25, cy-r*.16, cx+r*.42, cy+r*.02), fill=(45, 28, 20))
    draw.ellipse((cx-r*.14, cy+r*.18, cx+r*.14, cy+r*.38), fill=(50, 35, 28))
    # Teal collared shirt, khaki safari vest, shoulder straps, and compass pendant.
    draw.rounded_rectangle((cx-r, cy+r*.85, cx+r, cy+r*2.15), radius=max(5, r//3), fill=(30, 112, 91))
    draw.polygon([(cx-r*.55, cy+r*.88), (cx-r*.10, cy+r*1.02), (cx-r*.38, cy+r*1.32)], fill=(210, 224, 207))
    draw.polygon([(cx+r*.55, cy+r*.88), (cx+r*.10, cy+r*1.02), (cx+r*.38, cy+r*1.32)], fill=(210, 224, 207))
    draw.rounded_rectangle((cx-r*1.05, cy+r*.88, cx-r*.42, cy+r*2.05), radius=max(4, r//4), fill=(116, 91, 62), outline=(74, 58, 42), width=max(2,r//25))
    draw.rounded_rectangle((cx+r*.42, cy+r*.88, cx+r*1.05, cy+r*2.05), radius=max(4, r//4), fill=(116, 91, 62), outline=(74, 58, 42), width=max(2,r//25))
    draw.rounded_rectangle((cx-r*.82, cy+r*1.35, cx-r*.43, cy+r*1.78), radius=max(3,r//7), fill=(157, 127, 91), outline=(74,58,42), width=max(1,r//30))
    draw.rounded_rectangle((cx+r*.43, cy+r*1.35, cx+r*.82, cy+r*1.78), radius=max(3,r//7), fill=(157, 127, 91), outline=(74,58,42), width=max(1,r//30))
    draw.line((cx-r*.75, cy+r*.88, cx-r*.88, cy+r*2.0), fill=(77, 58, 39), width=max(3,r//9))
    draw.line((cx+r*.75, cy+r*.88, cx+r*.88, cy+r*2.0), fill=(77, 58, 39), width=max(3,r//9))
    draw.ellipse((cx-r*.10, cy+r*1.10, cx+r*.10, cy+r*1.36), fill=(196, 151, 62), outline=(87,64,33), width=max(1,r//35))
    title_font, body_font = get_font(max(24, w//24)), get_font(max(16, w//48))
    draw.text((w//2, int(h*.07)), f"BRUNO TALES  •  SCENE {index}/{total}", font=body_font, fill="white", anchor="mm")
    draw.multiline_text((w//2, int(h*.69)), textwrap.fill(scene["title"], width=24), font=title_font, fill="white", anchor="mm", align="center", spacing=8)
    caption = textwrap.fill(scene["narration"], width=44 if w > h else 22)
    draw.rounded_rectangle((int(w*.05), int(h*.82), int(w*.95), int(h*.97)), radius=18, fill=(12, 35, 29))
    draw.multiline_text((w//2, int(h*.895)), caption, font=body_font, fill="white", anchor="mm", align="center", spacing=5)
    img.save(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("episode")
    parser.add_argument("--output", default="output/episode_001")
    parser.add_argument("--ffmpeg", default=None)
    parser.add_argument("--aspect", choices=("vertical", "horizontal"), default="vertical")
    parser.add_argument("--audio", default="output/episode_001/voice/narration.wav")
    parser.add_argument("--timings", default="output/episode_001/voice/scene_timings.json")
    args = parser.parse_args()

    try:
        ffmpeg = args.ffmpeg or imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        print(f"ERROR: Cannot locate bundled FFmpeg: {exc}", file=sys.stderr)
        return 1
    if args.ffmpeg and not shutil.which(args.ffmpeg):
        print("ERROR: Requested FFmpeg executable not found", file=sys.stderr)
        return 1
    episode_path = Path(args.episode)
    output = Path(args.output)
    audio_path = Path(args.audio)
    timing_path = Path(args.timings)
    if not audio_path.is_file() or not timing_path.is_file():
        print("ERROR: Narration audio or scene timing file is missing", file=sys.stderr)
        return 1

    episode = json.loads(episode_path.read_text(encoding="utf-8"))
    timing_data = json.loads(timing_path.read_text(encoding="utf-8"))
    timings = timing_data["scenes"]
    if len(timings) != len(episode["scenes"]):
        print("ERROR: Scene timing count does not match episode scenes", file=sys.stderr)
        return 1

    width, height = (1080, 1920) if args.aspect == "vertical" else (1920, 1080)
    work = output / args.aspect
    work.mkdir(parents=True, exist_ok=True)
    clips_list = work / "clips.txt"
    clip_lines = []
    audio_duration = float(timing_data["duration_seconds"])
    elapsed = 0.0
    scenes = episode["scenes"]

    for index, (scene, timing) in enumerate(zip(scenes, timings), start=1):
        frame = work / f"scene_{index:02d}.png"
        asset_name = episode.get("assets", {}).get(scene["id"])
        generated_asset = output / "scenes" / f"{scene['id']}.png"
        repository_asset = episode_path.parent.parent / "assets" / "scenes" / episode["episode_id"] / asset_name if asset_name else None
        asset = generated_asset if generated_asset.is_file() else repository_asset
        if asset and asset.is_file():
            with Image.open(asset) as source:
                source.convert("RGB").resize((width, height)).save(frame)
        else:
            make_card(scene, index, len(scenes), frame, (width, height))

        if index < len(scenes):
            clip_duration = float(timing["video_duration"])
        else:
            # Make the final scene fill the remaining audio duration exactly.
            clip_duration = max(0.1, audio_duration - elapsed)
        frame_count = max(1, round(clip_duration * 24))
        clip_path = work / f"clip_{index:02d}.mp4"
        clip_cmd = [
            ffmpeg, "-y", "-loop", "1", "-framerate", "24", "-i", str(frame),
            "-frames:v", str(frame_count),
            "-vf", f"zoompan=z='min(1.0+on*0.00055,1.035)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={width}x{height}:fps=24,format=yuv420p",
            "-r", "24", "-c:v", "libx264", "-preset", "veryfast",
            "-pix_fmt", "yuv420p", "-an", str(clip_path)
        ]
        subprocess.run(clip_cmd, check=True)
        clip_lines.append(f"file '{clip_path.resolve()}'")
        elapsed += frame_count / 24.0

    clips_list.write_text("\n".join(clip_lines) + "\n", encoding="utf-8")
    target = output / f"{episode['episode_id']}_{args.aspect}_narrated.mp4"
    cmd = [
        ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(clips_list),
        "-i", str(audio_path),
        "-t", f"{audio_duration:.3f}",
        "-vf", "format=yuv420p",
        "-r", "24", "-c:v", "libx264", "-preset", "veryfast",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", str(target)
    ]
    subprocess.run(cmd, check=True)
    print(f"Created narrated video: {target}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: Render failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
