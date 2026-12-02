#!/usr/bin/env python3
"""Synthesize episode narration with Piper and write scene timings + SRT."""
import argparse
import json
import sys
import wave
from pathlib import Path

from piper import PiperVoice


def scene_text(scene):
    parts = []
    narration = (scene.get("narration") or "").strip()
    if narration:
        parts.append(narration)
    for line in scene.get("dialogue", []):
        speaker = (line.get("speaker") or "A friend").strip()
        words = (line.get("text") or "").strip()
        if words:
            parts.append(f"{speaker} said, {words}")
    return " ".join(parts)


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wav:
        return wav.getnframes() / float(wav.getframerate())


def srt_time(seconds: float) -> str:
    millis = int(round(seconds * 1000))
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("episode")
    parser.add_argument("--voice-dir", default="assets/voices")
    parser.add_argument("--model", default="en_US-bryce-medium")
    parser.add_argument("--output", default="output/episode_001/voice")
    parser.add_argument("--pause", type=float, default=0.25)
    args = parser.parse_args()

    episode_path = Path(args.episode)
    voice_dir = Path(args.voice_dir)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    model_path = voice_dir / f"{args.model}.onnx"
    if not model_path.is_file():
        print(f"ERROR: Voice model not found: {model_path}", file=sys.stderr)
        return 1

    episode = json.loads(episode_path.read_text(encoding="utf-8"))
    voice = PiperVoice.load(str(model_path))
    scene_files = []
    scene_timings = []
    cursor = 0.0

    for index, scene in enumerate(episode["scenes"], start=1):
        text = scene_text(scene)
        if not text:
            print(f"ERROR: Scene {scene.get('id', index)} has no narration or dialogue", file=sys.stderr)
            return 1
        scene_wav = output_dir / f"scene_{index:02d}.wav"
        with wave.open(str(scene_wav), "wb") as wav_file:
            voice.synthesize_wav(text, wav_file)
        duration = wav_duration(scene_wav)
        video_duration = duration + (args.pause if index < len(episode["scenes"]) else 0.0)
        scene_files.append(scene_wav)
        scene_timings.append({
            "scene_id": scene["id"],
            "start": round(cursor, 3),
            "end": round(cursor + duration, 3),
            "duration": round(duration, 3),
            "video_duration": round(video_duration, 3),
            "subtitle": text
        })
        cursor += video_duration

    narration_path = output_dir / "narration.wav"
    with wave.open(str(scene_files[0]), "rb") as first:
        params = first.getparams()
    with wave.open(str(narration_path), "wb") as combined:
        combined.setparams((params.nchannels, params.sampwidth, params.framerate, 0, params.comptype, params.compname))
        silence_frames = int(params.framerate * args.pause)
        silence = b"\x00" * silence_frames * params.nchannels * params.sampwidth
        for index, scene_wav in enumerate(scene_files):
            with wave.open(str(scene_wav), "rb") as source:
                source_params = source.getparams()
                source_format = (source_params.nchannels, source_params.sampwidth, source_params.framerate, source_params.comptype, source_params.compname)
                expected_format = (params.nchannels, params.sampwidth, params.framerate, params.comptype, params.compname)
                if source_format != expected_format:
                    raise RuntimeError("Piper generated inconsistent WAV audio formats")
                combined.writeframes(source.readframes(source.getnframes()))
            if index < len(scene_files) - 1 and silence:
                combined.writeframes(silence)

    srt_lines = []
    for index, item in enumerate(scene_timings, start=1):
        srt_lines.extend([
            str(index),
            f"{srt_time(item['start'])} --> {srt_time(item['end'])}",
            item["subtitle"],
            ""
        ])
    (output_dir / "narration.srt").write_text("\n".join(srt_lines), encoding="utf-8")
    (output_dir / "scene_timings.json").write_text(
        json.dumps({"duration_seconds": round(wav_duration(narration_path), 3), "scenes": scene_timings}, indent=2),
        encoding="utf-8"
    )
    print(f"Created narrated audio: {narration_path} ({wav_duration(narration_path):.1f}s)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: Voice synthesis failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
