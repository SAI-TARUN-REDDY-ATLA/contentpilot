import json
import tempfile
import unittest
from pathlib import Path

from src.youtube_auth import SCOPES, client_config


class YouTubeAuthTests(unittest.TestCase):
    def test_scopes_include_upload_and_analytics(self):
        self.assertIn("https://www.googleapis.com/auth/youtube.upload", SCOPES)
        self.assertIn("https://www.googleapis.com/auth/yt-analytics.readonly", SCOPES)

    def test_config_from_env(self):
        cfg = client_config({"YOUTUBE_CLIENT_ID": "id", "YOUTUBE_CLIENT_SECRET": "s"}, search_dir="/nonexistent")
        self.assertEqual(cfg["installed"]["client_id"], "id")

    def test_config_from_file_and_rejects_web_client(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "client_secret_123.json"
            p.write_text(json.dumps({"installed": {"client_id": "f"}}))
            self.assertEqual(client_config({}, tmp)["installed"]["client_id"], "f")
            p.write_text(json.dumps({"web": {"client_id": "w"}}))
            with self.assertRaises(SystemExit):
                client_config({}, tmp)

    def test_nothing_configured(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(SystemExit):
            client_config({}, tmp)


if __name__ == "__main__":
    unittest.main()
