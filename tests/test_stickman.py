"""Tests for the stickman director, animator and upload manifest."""

import json
import math
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw

from src.director.stickman_engine import (
    ACTIONS, FALLBACK_STORIES, FALLBACK_STORY, PROPS, blueprint_from_dict,
    generate_stickman_blueprint,
)
from src.generators.stickman_video import (
    H, W, draw_figure, draw_prop, pose_for, render_stickman_video, scene_at,
)
from src.generators.voice import WordTimestamp
from src.youtube_upload import youtube_metadata
from src.stickman_pipeline import DEFAULT_TOPICS, SCHEDULE_CRONS, SCHEDULE_UTC_HOURS, default_topics_for_run


class TestStickmanDirector(unittest.TestCase):
    def test_fallback_without_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            bp = generate_stickman_blueprint(topic="anything", style="dark")
        self.assertEqual(bp.style, "dark")
        self.assertGreaterEqual(len(bp.scenes), 5)
        self.assertIn("#shorts", bp.youtube.title)

    def test_invalid_values_are_clamped(self):
        bp = blueprint_from_dict({
            "title": "T",
            "scenes": [{"narration_line": "Hello there.", "action": "moonwalk", "prop": "Light Bulb", "accent": "neon"},
                       {"narration_line": "   "}],
        }, style="sepia")
        self.assertEqual(len(bp.scenes), 1)  # blank narration dropped
        s = bp.scenes[0]
        self.assertEqual((s.action, s.prop, s.accent), ("present", "lightbulb", "red"))
        self.assertEqual(bp.style, "light")
        self.assertEqual(bp.youtube.title, "T #shorts")

    def test_no_scenes_raises(self):
        with self.assertRaises(ValueError):
            blueprint_from_dict({"scenes": []})

    def test_gemini_failure_falls_back(self):
        with mock.patch("src.director.stickman_engine._call_gemini", side_effect=RuntimeError("quota")):
            bp = generate_stickman_blueprint(topic="x", api_key="fake")
        self.assertEqual(bp.id, FALLBACK_STORY["id"])

    def test_manifest_is_uploadable(self):
        bp = blueprint_from_dict(FALLBACK_STORY)
        meta = youtube_metadata(bp.manifest(), "private", made_for_kids=False)
        self.assertEqual(meta["status"]["privacyStatus"], "private")
        self.assertLessEqual(len(meta["snippet"]["title"]), 100)
        m = bp.manifest()
        self.assertEqual(m["source"], "fallback")
        self.assertGreaterEqual(len(m["script"].split()), 40)

    def test_known_topics_use_distinct_fallback_stories(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            blueprints = [generate_stickman_blueprint(topic=topic) for topic in DEFAULT_TOPICS]
        self.assertEqual(len({bp.id for bp in blueprints}), len(DEFAULT_TOPICS))
        self.assertEqual(len({bp.full_script for bp in blueprints}), len(DEFAULT_TOPICS))
        self.assertTrue(all(bp.manifest()["source"] == "fallback" for bp in blueprints))
        self.assertEqual({bp.id for bp in blueprints}, {story["id"] for story in FALLBACK_STORIES})

    def test_scheduled_slots_are_unique_and_date_deterministic(self):
        from datetime import datetime, timezone

        day = datetime(2026, 10, 7, tzinfo=timezone.utc)
        selected = [default_topics_for_run(1, day.replace(hour=hour))[0]
                    for hour in SCHEDULE_UTC_HOURS]
        self.assertEqual(len(set(selected)), len(SCHEDULE_UTC_HOURS))
        self.assertEqual(selected, [default_topics_for_run(1, day.replace(hour=hour))[0]
                                    for hour in SCHEDULE_UTC_HOURS])

    def test_fallback_variation_key_changes_story_identity(self):
        with mock.patch.dict(os.environ, {"CONTENTPILOT_VARIATION_KEY": "run-123456"}, clear=True):
            blueprint = generate_stickman_blueprint(topic=DEFAULT_TOPICS[0])
        self.assertIn("Episode 123456", blueprint.youtube.title)
        self.assertIn("Episode 123456", blueprint.full_script)
        self.assertEqual(blueprint.manifest()["source"], "fallback")

    def test_schedule_cron_selects_slot_even_when_runner_is_delayed(self):
        from datetime import datetime, timezone

        delayed = datetime(2026, 10, 7, 18, 59, tzinfo=timezone.utc)
        with mock.patch.dict(os.environ, {"CONTENTPILOT_SCHEDULE_CRON": SCHEDULE_CRONS[2]}, clear=True):
            selected = default_topics_for_run(1, delayed)[0]
        expected = default_topics_for_run(1, delayed.replace(hour=SCHEDULE_UTC_HOURS[2]))[0]
        self.assertEqual(selected, expected)


class TestStickmanAnimator(unittest.TestCase):
    def test_every_action_and_prop_draws(self):
        img = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(img)
        for action in ACTIONS:
            for t in (0.0, 0.1, 0.7, 2.3):
                pose = pose_for(action, t)
                self.assertTrue(all(math.isfinite(v) for v in vars(pose).values()), action)
                draw_figure(d, pose, 420, (0, 0, 0))
        for prop in PROPS:
            for t in (0.0, 0.01, 0.2, 1.0):
                draw_prop(d, prop, t, (0, 0, 0), (255, 0, 0))

    def test_scene_at(self):
        self.assertEqual(scene_at(0.0, [0, 4, 9]), 0)
        self.assertEqual(scene_at(4.5, [0, 4, 9]), 1)
        self.assertEqual(scene_at(20, [0, 4, 9]), 2)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_render_short_clip(self):
        bp = blueprint_from_dict(FALLBACK_STORY)
        words = [WordTimestamp("You", 0.0, 0.3), WordTimestamp("procrastinate", 0.3, 0.9)]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "clip.mp4"
            render_stickman_video(bp.scenes[:2], [(0.0, 0.5), (0.5, 1.0)], words, None, out,
                                  title=bp.title, end_card_seconds=0.4, fps=5)
            probe = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "json", str(out)],
                capture_output=True, text=True, check=True)
            stream = json.loads(probe.stdout)["streams"][0]
            self.assertEqual((stream["width"], stream["height"]), (1080, 1920))


if __name__ == "__main__":
    unittest.main()
