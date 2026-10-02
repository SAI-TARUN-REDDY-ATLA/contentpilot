"""Tests for the pre-upload quality gate."""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from src.quality_gate import (
    check, content_hash, load_blocklist, load_history, record, text_checks,
)

SCRIPT = " ".join(["word"] * 30 + ["a", "clean", "original", "story", "about", "why", "the", "sky", "looks", "blue", "today"])


def manifest(**kw):
    m = {"script": SCRIPT, "source": "gemini",
         "youtube": {"title": "Why Is The Sky Blue? #shorts", "description": "Light scattering.", "tags": ["science"]}}
    m.update(kw)
    return m


class TextCheckTests(unittest.TestCase):
    def setUp(self):
        self.blocklist = load_blocklist()

    def test_clean_manifest_passes(self):
        self.assertEqual(text_checks(manifest(), [], self.blocklist), [])

    def test_real_person_blocked_anywhere(self):
        for field in ("script", "title"):
            m = manifest()
            if field == "script":
                m["script"] = SCRIPT + " and then CaseOh showed up"
            else:
                m["youtube"]["title"] = "Kai Cenat reacts #shorts"
            problems = text_checks(m, [], self.blocklist)
            self.assertTrue(any("policy" in p for p in problems), field)

    def test_whole_word_only(self):
        m = manifest(script=SCRIPT + " drakes and dragons")  # 'drake' must not match 'drakes'
        self.assertEqual(text_checks(m, [], self.blocklist), [])

    def test_short_script_and_bad_title(self):
        m = manifest(script="too short")
        m["youtube"]["title"] = ""
        m["title"] = ""
        problems = text_checks(m, [], self.blocklist)
        self.assertTrue(any("too short" in p for p in problems))
        self.assertTrue(any("title length" in p for p in problems))

    def test_duplicates_and_once_only_fallback(self):
        hist = [{"script_hash": content_hash(SCRIPT), "title_hash": "x"}]
        self.assertTrue(any("duplicate script" in p for p in text_checks(manifest(), hist, self.blocklist)))
        fb = text_checks(manifest(source="fallback"), hist, self.blocklist)
        self.assertTrue(any("fallback story already published" in p for p in fb))
        # punctuation/case changes don't dodge the duplicate check
        self.assertEqual(content_hash("Hello, World!"), content_hash("hello world"))

    def test_record_then_detects(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Path(tmp) / "h" / "history.json"
            record(h, manifest(), Path("v.mp4"), "abc123")
            hist = load_history(h)
            self.assertEqual(hist[0]["video_id"], "abc123")
            self.assertTrue(any("duplicate title" in p for p in text_checks(manifest(script=SCRIPT + " x"), hist, self.blocklist)))

    def test_corrupt_history_is_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Path(tmp) / "history.json"
            h.write_text("{not json")
            self.assertEqual(load_history(h), [])


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
class MediaCheckTests(unittest.TestCase):
    def _make(self, path, seconds, size="1080x1920", audio=True, volume=0.5):
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=white:s={size}:r=5:d={seconds}"]
        if audio:
            cmd += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}", "-af", f"volume={volume}", "-shortest"]
        cmd += ["-pix_fmt", "yuv420p", str(path)]
        subprocess.run(cmd, check=True)

    def test_good_video_passes_and_bad_ones_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            good, short, wide, silent = (Path(tmp) / n for n in ("g.mp4", "s.mp4", "w.mp4", "q.mp4"))
            self._make(good, 20)
            self._make(short, 5)
            self._make(wide, 20, size="1920x1080")
            self._make(silent, 20, audio=False)
            self.assertEqual(check(good, manifest(), [], []), [])
            self.assertTrue(any("duration" in p for p in check(short, manifest(), [], [])))
            self.assertTrue(any("resolution" in p for p in check(wide, manifest(), [], [])))
            self.assertTrue(any("no audio" in p for p in check(silent, manifest(), [], [])))
            self.assertEqual(check(Path(tmp) / "missing.mp4", manifest(), [], []), [f"video file missing: {Path(tmp) / 'missing.mp4'}"])
            bad = manifest(script=SCRIPT + " starring caseoh")
            self.assertTrue(check(short, bad, [], ["caseoh"])[0].startswith("policy"))

    def test_near_silent_audio_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            quiet = Path(tmp) / "quiet.mp4"
            self._make(quiet, 20, volume=0.0005)
            self.assertTrue(any("too quiet" in p for p in check(quiet, manifest(), [], [])))


if __name__ == "__main__":
    unittest.main()


class UploadsTodayTests(unittest.TestCase):
    def test_counts_only_today_and_pipeline(self):
        from src.quality_gate import uploads_today
        hist = [{"uploaded_at": "2026-10-02T06:01:00+00:00"},                          # untagged = brainrot
                {"uploaded_at": "2026-10-02T13:01:00+00:00", "pipeline": "brainrot"},
                {"uploaded_at": "2026-10-02T14:01:00+00:00", "pipeline": "stickman"},
                {"uploaded_at": "2026-10-01T23:59:00+00:00", "pipeline": "brainrot"}]
        self.assertEqual(uploads_today(hist, "brainrot", "2026-10-02"), 2)
        self.assertEqual(uploads_today(hist, "stickman", "2026-10-02"), 1)
