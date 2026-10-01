"""Master Pipeline CLI: orchestrates daily trending topic ingestion to finished 1080x1920 Short."""

import argparse
import json
import sys
from pathlib import Path

import src.config  # Auto-loads .env if present
from src.trending.viral_search import fetch_daily_trending_topic
from src.director.story_engine import generate_blueprint_from_topic
from src.director.schemas import StoryBlueprint
from src.generators.voice import generate_voiceover
from src.generators.music import generate_soundtrack
from src.generators.video import generate_all_scenes
from src.composer.mixer import mix_voice_and_music
from src.composer.subtitle_renderer import generate_subtitle_cues
from src.composer.assemble import assemble_final_video


def run_pipeline(
    niche: str = "mystery",
    topic_query: str = None,
    output_video: Path = Path("output/daily_short.mp4"),
    upload: bool = False,
    privacy: str = "private"
) -> Path:
    print("=" * 60)
    print("🚀 CONTENTPILOT: AUTOMATED VIRAL SHORT PIPELINE")
    print("=" * 60)

    # 1. Trending Topic Discovery
    if not topic_query:
        print(f"\n[1/6] 🔍 Ingesting daily trending topic for niche: '{niche}'...")
        trend = fetch_daily_trending_topic(niche=niche)
        print(f"      Selected Trend: {trend.title}")
        print(f"      Suggested Hook: {trend.suggested_hook}")
        chosen_topic = trend.title
    else:
        chosen_topic = topic_query
        print(f"\n[1/6] 🎯 Using specified topic: {chosen_topic}")

    # 2. AI Director & Story Blueprint
    print("\n[2/6] 🎬 Directing story blueprint, scenes, voice & music prompts...")
    blueprint = generate_blueprint_from_topic(chosen_topic, niche=niche)
    blueprint_path = output_video.with_suffix(".json")
    blueprint.save(blueprint_path)
    print(f"      Title: {blueprint.title}")
    print(f"      Hook: {blueprint.hook}")
    print(f"      Total Scenes: {len(blueprint.scenes)}")

    work_dir = output_video.parent / f"work_{blueprint.id}"
    work_dir.mkdir(parents=True, exist_ok=True)

    # 3. Voiceover & Word Alignment
    print("\n[3/6] 🎙️ Generating AI voiceover with word-level timestamps...")
    raw_voice_path = work_dir / "voiceover.mp3"
    voice_res = generate_voiceover(blueprint, raw_voice_path, voice=blueprint.voice_name)
    print(f"      Voiceover duration: {voice_res.total_duration:.2f}s")
    print(f"      Words aligned: {len(voice_res.words)}")

    # 4. Background Music & Audio Ducking
    print("\n[4/6] 🎵 Synthesizing background music & auto-ducking audio...")
    raw_music_path = work_dir / "music.mp3"
    generate_soundtrack(blueprint.music, raw_music_path, duration=voice_res.total_duration + 1.0)
    
    mixed_audio_path = work_dir / "mixed_audio.aac"
    mix_voice_and_music(raw_voice_path, raw_music_path, mixed_audio_path)
    print("      Audio track mixed with sidechain ducking.")

    # 5. Video Scene Generation
    print("\n[5/6] 🎨 Generating scene clips...")
    scene_durations = [end - start for start, end in voice_res.scene_timings]
    clips_dir = work_dir / "clips"
    clip_paths = generate_all_scenes(blueprint.scenes, scene_durations, clips_dir)

    # 6. Kinetic Subtitles & Final Video Assembly
    print("\n[6/6] 🎞️ Rendering kinetic subtitles & assembling final video...")
    caption_frames_dir = work_dir / "captions"
    caption_cues = generate_subtitle_cues(voice_res.words, caption_frames_dir)
    print(f"      Generated {len(caption_cues)} dynamic subtitle cues.")

    assemble_final_video(
        clip_paths=clip_paths,
        audio_path=mixed_audio_path,
        caption_cues=caption_cues,
        output_path=output_video
    )

    print("\n" + "=" * 60)
    print(f"✅ VIDEO READY: {output_video}")
    print(f"📄 Blueprint Manifest: {blueprint_path}")
    print("=" * 60)

    # Optional YouTube Upload
    if upload:
        print(f"\n📤 Auto-uploading to YouTube ({privacy})...")
        from src.youtube_upload import youtube_metadata, upload
        yt_meta = {
            "title": blueprint.youtube.title,
            "description": blueprint.youtube.description,
            "youtube": {
                "tags": blueprint.youtube.tags,
                "category_id": blueprint.youtube.category_id
            }
        }
        meta_payload = youtube_metadata(yt_meta, privacy, made_for_kids=False)
        video_id = upload(output_video, meta_payload)
        print(f"🎉 Published to YouTube: https://youtu.be/{video_id}")

    return output_video


def main():
    parser = argparse.ArgumentParser(description="ContentPilot Automated Viral Shorts Generator")
    parser.add_argument("--niche", default="mystery", choices=["mystery", "history", "tech", "science"])
    parser.add_argument("--topic", help="Optional specific topic query")
    parser.add_argument("--output", type=Path, default=Path("output/viral_short.mp4"))
    parser.add_argument("--upload", action="store_true", help="Upload directly to YouTube")
    parser.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"])
    args = parser.parse_args()

    run_pipeline(
        niche=args.niche,
        topic_query=args.topic,
        output_video=args.output,
        upload=args.upload,
        privacy=args.privacy
    )


if __name__ == "__main__":
    main()
