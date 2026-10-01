import json
import tempfile
import unittest
from pathlib import Path

from src.youtube_upload import youtube_metadata


class YouTubeMetadataTests(unittest.TestCase):
    def setUp(self):
        self.data = {"title": "A rhyme", "description": "A description", "youtube": {"category_id": "24", "tags": ["rhyme"]}}

    def test_metadata_includes_kids_declaration_and_privacy(self):
        result = youtube_metadata(self.data, "private", True)
        self.assertEqual(result["status"]["privacyStatus"], "private")
        self.assertTrue(result["status"]["selfDeclaredMadeForKids"])
        self.assertEqual(result["snippet"]["categoryId"], "24")

    def test_invalid_title_and_privacy_are_rejected(self):
        with self.assertRaises(ValueError):
            youtube_metadata({"title": "", "description": ""}, "private", True)
        with self.assertRaises(ValueError):
            youtube_metadata(self.data, "live", True)

    def test_dry_run_cli_does_not_need_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "rhyme.json"
            source.write_text(json.dumps(self.data), encoding="utf-8")
            import subprocess, sys
            result = subprocess.run([sys.executable, "-m", "src.youtube_upload", "--video", str(source), "--input", str(source), "--dry-run"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn("selfDeclaredMadeForKids", result.stdout)


if __name__ == "__main__":
    unittest.main()
