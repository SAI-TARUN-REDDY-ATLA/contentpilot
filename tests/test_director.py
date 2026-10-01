"""Tests for the AI Director schemas and Story Engine."""

import unittest
from pathlib import Path
from src.director.schemas import StoryBlueprint, SceneDefinition, MusicPromptDefinition, YouTubeSEO
from src.director.story_engine import generate_blueprint_from_topic


class TestDirector(unittest.TestCase):
    def test_schema_serialization(self):
        bp = StoryBlueprint(
            id="test-story",
            niche="mystery",
            title="Test Mystery",
            hook="In 1974, something vanished.",
            target_duration=45,
            voice_name="en-US-ChristopherNeural",
            music=MusicPromptDefinition("suspense", "dark", 120, "ominous drone"),
            scenes=[
                SceneDefinition(1, "In 1974, something vanished.", "cinematic 9:16", "zoom in", 5.0)
            ],
            youtube=YouTubeSEO("Test Video #shorts", "Description", ["mystery", "shorts"])
        )
        data = bp.to_dict()
        self.assertEqual(data["id"], "test-story")
        self.assertEqual(len(data["scenes"]), 1)
        self.assertEqual(data["scenes"][0]["camera_motion"], "zoom in")

    def test_generate_blueprint_from_topic(self):
        bp = generate_blueprint_from_topic("The Disappearing Lighthouse", niche="mystery")
        self.assertIsInstance(bp, StoryBlueprint)
        self.assertTrue(len(bp.scenes) >= 5)
        self.assertTrue(len(bp.hook) > 10)
        self.assertIn("#shorts", bp.youtube.title)


if __name__ == "__main__":
    unittest.main()
