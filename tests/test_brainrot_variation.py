import os
import unittest
from unittest import mock

from src.director.brainrot_engine import generate_brainrot_blueprint


class BrainrotVariationTests(unittest.TestCase):
    def test_fallback_variation_key_changes_title_and_script(self):
        with mock.patch.dict(os.environ, {"CONTENTPILOT_VARIATION_KEY": "run-654321"}, clear=True):
            blueprint = generate_brainrot_blueprint(topic="a fictional meme creature showdown")
        self.assertIn("Episode 654321", blueprint.youtube.title)
        self.assertIn("Episode 654321", blueprint.full_script)


if __name__ == "__main__":
    unittest.main()
