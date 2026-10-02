"""Tests for upload retries and the GitHub job summary."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.youtube_upload import upload_with_retry, write_job_summary


class _HttpError(Exception):
    def __init__(self, status):
        super().__init__(f"HTTP {status}")
        self.resp = mock.Mock(status=status)


class UploadRetryTests(unittest.TestCase):
    def test_retries_transient_then_succeeds(self):
        calls = mock.Mock(side_effect=[_HttpError(503), ConnectionError("reset"), "vid123"])
        sleeps = []
        vid = upload_with_retry(Path("v.mp4"), {}, _upload=calls, _sleep=sleeps.append)
        self.assertEqual(vid, "vid123")
        self.assertEqual(calls.call_count, 3)
        self.assertEqual(sleeps, [10.0, 20.0])

    def test_success_is_not_resent(self):
        calls = mock.Mock(return_value="once")
        self.assertEqual(upload_with_retry(Path("v.mp4"), {}, _upload=calls, _sleep=lambda s: None), "once")
        self.assertEqual(calls.call_count, 1)

    def test_quota_or_auth_errors_are_final(self):
        for err in (_HttpError(403), _HttpError(400), RuntimeError("no id"), FileNotFoundError("v.mp4")):
            calls = mock.Mock(side_effect=err)
            with self.assertRaises(type(err)):
                upload_with_retry(Path("v.mp4"), {}, _upload=calls, _sleep=lambda s: None)
            self.assertEqual(calls.call_count, 1, err)

    def test_gives_up_after_three(self):
        calls = mock.Mock(side_effect=_HttpError(500))
        with self.assertRaises(_HttpError):
            upload_with_retry(Path("v.mp4"), {}, _upload=calls, _sleep=lambda s: None)
        self.assertEqual(calls.call_count, 3)


class JobSummaryTests(unittest.TestCase):
    def test_rows_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            summary = Path(tmp) / "summary.md"
            with mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(summary)}):
                write_job_summary(Path("a.mp4"), "Title | one", video_id="abc")
                write_job_summary(Path("b.mp4"), "Two", error="quotaExceeded")
            text = summary.read_text()
        self.assertEqual(text.count("| Video |"), 1)
        self.assertIn("https://youtu.be/abc", text)
        self.assertIn("❌ quotaExceeded", text)
        self.assertIn("Title / one", text)

    def test_noop_outside_actions(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            write_job_summary(Path("a.mp4"), "T", video_id="x")  # must not raise


if __name__ == "__main__":
    unittest.main()
