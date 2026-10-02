"""
Brainrot Pipeline: Daily 5-video automated brainrot short factory.
Each video = Split-screen: animated meme character (top) + 60FPS Minecraft parkour (bottom)
"""

import argparse
import json
import sys
from pathlib import Path
from typing import List

import src.config
from src.trending.brainrot_trends import fetch_brainrot_trending, BrainrotTrend
from src.director.brainrot_engine import generate_brainrot_blueprint, FALLBACK_BRAINROT_STORIES
from src.generators.voice import generate_voiceover
from src.generators.music import generate_soundtrack
from src.composer.mixer import mix_voice_and_music
from src.composer.subtitle_renderer import generate_subtitle_cues
from src.generators.brainrot_video import (
    render_top_scene, render_end_card, render_caption_overlay,
    composite_brainrot_video, GAMEPLAY_PATH
)

CHANNEL_NAME = "BrainrotHub"
BRAINROT_DESCRIPTION_TEMPLATE = """{hook}

👉 LIKE if you laughed! SUBSCRIBE for daily brainrot 💀
💬 Comment your mewing streak below!

#shorts #{tag1} #{tag2} #brainrot #fyp #viral #sigma #rizz #ohio #memes #skibidi #snackzilla #funny #trending"""


def build_youtube_description(blueprint) -> str:
    tags = blueprint.youtube.tags[:2] if blueprint.youtube.tags else ["brainrot", "memes"]
    return BRAINROT_DESCRIPTION_TEMPLATE.format(
        hook=blueprint.hook,
        tag1=tags[0].replace(" ", "").lower(),
        tag2=tags[1].replace(" ", "").lower() if len(tags) > 1 else "shorts"
    )


def run_single_brainrot(trend: BrainrotTrend, output_video: Path, video_num: int = 1) -> Path:
    print(f"\n{'='*55}")
    print(f"🧠 BRAINROT VIDEO {video_num}: {trend.title}")
    print(f"{'='*55}")

    # Step 1 – Director
    print("[1/6] 🎬 Generating brainrot blueprint...")
    blueprint = generate_brainrot_blueprint(topic=f"{trend.title}: {trend.hook}")
    # Inject brainrot SEO description
    blueprint.youtube.description = build_youtube_description(blueprint)
    blueprint_path = output_video.with_suffix(".json")
    # Write compat manifest for youtube_upload.py
    fallback_ids = {s["id"] for s in FALLBACK_BRAINROT_STORIES}
    manifest = {
        "script": blueprint.full_script,  # read by src.quality_gate
        "source": "fallback" if blueprint.id in fallback_ids else "gemini",
        "pipeline": "brainrot",
        "topic": trend.title,  # analytics groups performance by topic
        "hook": blueprint.hook,
        "title": blueprint.youtube.title,
        "description": blueprint.youtube.description,
        "youtube": {
            "title": blueprint.youtube.title,
            "description": blueprint.youtube.description,
            "tags": blueprint.youtube.tags,
            "category_id": blueprint.youtube.category_id
        }
    }
    blueprint_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"      Title: {blueprint.youtube.title}")
    print(f"      Scenes: {len(blueprint.scenes)}")

    work_dir = output_video.parent / f"work_brainrot_{video_num}"
    work_dir.mkdir(parents=True, exist_ok=True)

    # Step 2 – Voice (fast-paced: +15% speed, higher pitch for energy)
    print("[2/6] 🎙️ Generating high-energy brainrot voiceover...")
    raw_voice = work_dir / "voice.mp3"
    voice_res = generate_voiceover(blueprint, raw_voice,
                                   voice="en-US-ChristopherNeural")
    print(f"      Duration: {voice_res.total_duration:.1f}s | Words: {len(voice_res.words)}")

    # Step 3 – Music (phonk / hype)
    print("[3/6] 🎵 Generating phonk background score...")
    raw_music = work_dir / "music.mp3"
    generate_soundtrack(blueprint.music, raw_music, duration=voice_res.total_duration + 2)
    mixed_audio = work_dir / "mixed.aac"
    mix_voice_and_music(raw_voice, raw_music, mixed_audio)

    # Step 4 – Top scene images per scene
    print("[4/6] 🎨 Rendering vibrant meme character scenes...")
    top_scenes: List[Path] = []
    scene_durations: List[float] = []
    for i, scene in enumerate(blueprint.scenes):
        dur = (voice_res.scene_timings[i][1] - voice_res.scene_timings[i][0]) if i < len(voice_res.scene_timings) else scene.estimated_duration
        dur = max(dur, 0.1)
        img_path = work_dir / f"scene_{i:02d}.png"
        render_top_scene(scene.narration_line, i, img_path)
        top_scenes.append(img_path)
        scene_durations.append(dur)
        print(f"      Scene {i+1}/{len(blueprint.scenes)}: {scene.narration_line[:45]}...")

    # End card scene (Like/Subscribe/Comment)
    print("      + End card: Like / Subscribe / Comment 💀")
    end_img = work_dir / "end_card.png"
    render_end_card(end_img, channel_name=CHANNEL_NAME)
    top_scenes.append(end_img)
    scene_durations.append(4.0)  # 4-second end card

    # Step 5 – Kinetic captions
    print("[5/6] 💬 Generating kinetic word-pop captions...")
    cap_dir = work_dir / "captions"
    caption_cues = generate_subtitle_cues(voice_res.words, cap_dir, chunk_size=3)
    print(f"      Generated {len(caption_cues)} caption cues")

    # Step 6 – Composite
    print("[6/6] 🎞️ Compositing split-screen brainrot video...")
    if not GAMEPLAY_PATH.exists():
        print("      ⚡ Gameplay file not found — generating via FFmpeg...")
        _generate_gameplay()

    composite_brainrot_video(
        top_scene_images=top_scenes,
        scene_durations=scene_durations,
        caption_cues=caption_cues,
        audio_path=mixed_audio,
        gameplay_path=GAMEPLAY_PATH,
        output_path=output_video
    )

    print(f"\n✅ VIDEO READY → {output_video}")
    return output_video


def _generate_gameplay():
    """Generate procedural animated Minecraft-style gameplay strip using FFmpeg.
    Works in CI with no auth, no yt-dlp, no external dependencies."""
    import subprocess
    GAMEPLAY_PATH.parent.mkdir(parents=True, exist_ok=True)
    print("      Generating procedural gameplay background via FFmpeg...")
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i",
        "color=c=0x0d1b0a:s=1080x880:r=30,"
        "geq="
        "r='clip(128+80*sin(2*PI*X/60+T*4)+40*cos(2*PI*Y/90+T*2),0,255)':"
        "g='clip(80+60*sin(2*PI*X/80+T*3)+30*sin(2*PI*Y/60+T*5),0,255)':"
        "b='clip(20+15*cos(2*PI*(X+Y)/120+T*6),0,255)'",
        "-t", "70",
        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
        str(GAMEPLAY_PATH)
    ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    print(f"      ✅ Gameplay generated ({GAMEPLAY_PATH.stat().st_size // 1024} KB)")


def run_daily_batch(count: int = 5, output_dir: Path = Path("output/brainrot")) -> List[Path]:
    print(f"\n🚀 CONTENTPILOT BRAINROT FACTORY: Daily {count}-Video Batch\n")
    output_dir.mkdir(parents=True, exist_ok=True)

    trends = fetch_brainrot_trending(count=count)
    print(f"📡 Fetched {len(trends)} trending brainrot topics:")
    for i, t in enumerate(trends, 1):
        print(f"  {i}. {t.title}")

    outputs = []
    for i, trend in enumerate(trends, 1):
        safe_id = trend.title.lower().replace(" ", "_")[:30].replace("'", "").replace(",", "")
        out = output_dir / f"{i:02d}_{safe_id}.mp4"
        try:
            path = run_single_brainrot(trend, out, video_num=i)
            outputs.append(path)
        except Exception as e:
            print(f"  ⚠️  Video {i} failed: {e}")

    print(f"\n{'='*55}")
    print(f"🎉 BATCH COMPLETE: {len(outputs)}/{count} videos produced!")
    for p in outputs:
        print(f"   → {p}")
    print(f"{'='*55}\n")
    return outputs


def main():
    parser = argparse.ArgumentParser(description="ContentPilot Brainrot Short Factory")
    parser.add_argument("--batch", type=int, default=1, help="Number of videos to produce (1-5)")
    parser.add_argument("--topic", help="Custom brainrot topic (optional)")
    parser.add_argument("--output", type=Path, default=Path("output/brainrot"))
    parser.add_argument("--upload", action="store_true")
    parser.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    args = parser.parse_args()

    batch = max(1, min(args.batch, 10))

    if args.topic and batch == 1:
        from src.trending.brainrot_trends import BrainrotTrend
        trend = BrainrotTrend(
            title=args.topic, meme_characters=[], hook=args.topic,
            context=args.topic, source="manual"
        )
        out = args.output / "custom_brainrot.mp4"
        args.output.mkdir(parents=True, exist_ok=True)
        run_single_brainrot(trend, out, video_num=1)
        if args.upload:
            _upload(out, args.privacy)
    else:
        outputs = run_daily_batch(count=batch, output_dir=args.output)
        if args.upload:
            for p in outputs:
                _upload(p, args.privacy)


def _upload(video_path: Path, privacy: str):
    from src.youtube_upload import youtube_metadata, upload
    manifest_path = video_path.with_suffix(".json")
    if manifest_path.exists():
        data = json.loads(manifest_path.read_text())
        try:
            meta = youtube_metadata(data, privacy, made_for_kids=False)
            vid = upload(video_path, meta)
            print(f"🎉 YouTube: https://youtu.be/{vid}")
        except Exception as e:
            print(f"⚠️ Upload failed: {e}")


if __name__ == "__main__":
    main()
