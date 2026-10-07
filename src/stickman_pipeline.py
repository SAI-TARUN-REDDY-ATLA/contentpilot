"""
Stickman Pipeline: animated stick-figure explainer shorts.
Gemini writes the script (built-in story without a key) -> edge-tts voice -> procedural
music -> Pillow-drawn stickman animation with word captions -> 1080x1920 MP4 + upload manifest.
"""

import argparse
import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import src.config  # noqa: F401  (loads .env like the other pipelines)
from src.director.stickman_engine import STYLES, generate_stickman_blueprint
from src.generators.voice import generate_voiceover
from src.generators.music import generate_soundtrack
from src.composer.mixer import mix_voice_and_music
from src.generators.stickman_video import render_stickman_video

END_CARD_SECONDS = 2.5
DEFAULT_TOPICS = [
    "why we procrastinate",
    "why time feels faster as you get older",
    "why your brain loves bad news",
    "how compound interest quietly makes people rich",
    "why we forget dreams minutes after waking",
]
# These are the UTC hours used by .github/workflows/stickman.yml.  Keeping the
# slot mapping here means scheduled runs can choose a different topic without
# changing the workflow or adding state to the upload contract.
SCHEDULE_UTC_HOURS = (1, 4, 7, 10, 14)
SCHEDULE_CRONS = tuple(f"30 {hour} * * *" for hour in SCHEDULE_UTC_HOURS)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:40] or "stickman"


def default_topics_for_run(count: int, now: Optional[datetime] = None) -> List[str]:
    """Choose a deterministic, date-rotated topic sequence for a run.

    A scheduled single-video run uses its UTC schedule slot, so the five daily
    slots select five distinct topics.  Batch/manual runs start at the first
    topic in that day's rotated sequence and remain deterministic for a given
    date.
    """
    if count <= 0:
        return []
    now = now or datetime.now(timezone.utc)
    day_offset = now.date().toordinal() % len(DEFAULT_TOPICS)
    ordered = [DEFAULT_TOPICS[(day_offset + i) % len(DEFAULT_TOPICS)]
               for i in range(len(DEFAULT_TOPICS))]
    scheduled_cron = os.getenv("CONTENTPILOT_SCHEDULE_CRON", "")
    if count == 1 and scheduled_cron in SCHEDULE_CRONS:
        return [ordered[SCHEDULE_CRONS.index(scheduled_cron)]]
    if count == 1 and now.hour in SCHEDULE_UTC_HOURS:
        start = SCHEDULE_UTC_HOURS.index(now.hour)
        return [ordered[start]]
    return [ordered[i % len(ordered)] for i in range(count)]


def run_single_stickman(topic: Optional[str], output_video: Path, style: str = "light") -> Path:
    print(f"\n🎬 STICKMAN: {topic or '(Gemini picks a topic)'}  [{style}]")
    blueprint = generate_stickman_blueprint(topic=topic, style=style)
    blueprint.save(output_video.with_suffix(".json"))
    print(f"[1/4] Script: {blueprint.title} ({len(blueprint.scenes)} scenes)")

    work = output_video.parent / f"work_{output_video.stem}"
    work.mkdir(parents=True, exist_ok=True)

    voice = generate_voiceover(blueprint, work / "voice.mp3", voice=blueprint.voice_name)
    print(f"[2/4] Voice: {voice.total_duration:.1f}s, {len(voice.words)} words")

    music = generate_soundtrack(blueprint.music, work / "music.mp3",
                                duration=voice.total_duration + END_CARD_SECONDS + 1)
    # Pad the voice with silence so the mix (which follows the voice length) keeps music under the end card
    padded = work / "voice_padded.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(voice.audio_path),
                    "-af", f"apad=pad_dur={END_CARD_SECONDS + 0.5}", str(padded)], check=True)
    mixed = mix_voice_and_music(padded, music, work / "mixed.aac")
    print("[3/4] Music mixed under voice")

    render_stickman_video(
        scenes=blueprint.scenes, scene_timings=voice.scene_timings, words=voice.words,
        audio_path=mixed, output_path=output_video, style=blueprint.style,
        title=blueprint.title, end_card_seconds=END_CARD_SECONDS,
    )
    print(f"[4/4] ✅ {output_video}")
    return output_video


def run_batch(count: int, output_dir: Path, style: str, topic: Optional[str] = None) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    topics = [topic] if topic else default_topics_for_run(count)
    outputs = []
    for i, t in enumerate(topics, 1):
        out = output_dir / f"{i:02d}_{slugify(t or f'stickman_{i}')}.mp4"
        try:
            outputs.append(run_single_stickman(t, out, style))
        except Exception as e:
            print(f"⚠️  Stickman video {i} failed: {e}")
    print(f"\n🎉 {len(outputs)}/{len(topics)} stickman videos produced")
    return outputs


def main():
    parser = argparse.ArgumentParser(description="ContentPilot stickman video generator")
    parser.add_argument("--topic", help="Topic to explain (default: built-in topic list)")
    parser.add_argument("--batch", type=int, default=1, help="Number of videos (1-5)")
    parser.add_argument("--style", choices=STYLES, default="light", help="light = black on white, dark = white on black")
    parser.add_argument("--output", type=Path, default=Path("output/stickman"))
    parser.add_argument("--upload", action="store_true")
    parser.add_argument("--privacy", default="private", choices=["public", "unlisted", "private"])
    args = parser.parse_args()

    outputs = run_batch(max(1, min(args.batch, 5)), args.output, args.style, args.topic)
    if args.upload:
        from src.youtube_upload import youtube_metadata, upload
        for p in outputs:
            meta = youtube_metadata(json.loads(p.with_suffix(".json").read_text()), args.privacy, made_for_kids=False)
            print(f"🎉 YouTube: https://youtu.be/{upload(p, meta)}")
    if not outputs:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
