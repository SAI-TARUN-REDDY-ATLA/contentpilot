import io
import unittest
import urllib.error
from unittest import mock

from src.director.gemini_retry import is_transient, with_retries


def http(code):
    return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO())


class GeminiRetryTests(unittest.TestCase):
    def test_retries_503_then_succeeds(self):
        call = mock.Mock(side_effect=[http(503), http(429), {"ok": 1}])
        sleeps = []
        self.assertEqual(with_retries(call, sleep=sleeps.append, delays=[1, 2, 3]), {"ok": 1})
        self.assertEqual(sleeps, [1, 2])

    def test_non_transient_fails_fast(self):
        for err in (http(400), http(403), ValueError("bad json")):
            call = mock.Mock(side_effect=err)
            with self.assertRaises(type(err)):
                with_retries(call, sleep=lambda s: None, delays=[1, 2])
            self.assertEqual(call.call_count, 1)

    def test_gives_up(self):
        call = mock.Mock(side_effect=http(503))
        with self.assertRaises(urllib.error.HTTPError):
            with_retries(call, sleep=lambda s: None, delays=[1, 2])
        self.assertEqual(call.call_count, 3)

    def test_classification(self):
        self.assertTrue(is_transient(urllib.error.URLError("dns")))
        self.assertTrue(is_transient(TimeoutError()))
        self.assertFalse(is_transient(KeyError("candidates")))

    def test_brainrot_engine_retries_before_fallback(self):
        from src.director import brainrot_engine
        good = {"id": "g", "title": "T", "scenes": [{"scene_index": 1, "narration_line": "hi", "visual_prompt": "v"}]}
        body = mock.MagicMock()
        body.__enter__.return_value.read.return_value = (
            '{"candidates":[{"content":{"parts":[{"text":%s}]}}]}' % __import__("json").dumps(__import__("json").dumps(good))).encode()
        with mock.patch("urllib.request.urlopen", side_effect=[http(503), body]), \
             mock.patch("src.director.gemini_retry.time.sleep"), \
             mock.patch.dict("os.environ", {"CONTENTPILOT_INSIGHTS": "/nonexistent"}):
            bp = brainrot_engine.generate_brainrot_blueprint("topic", api_key="k")
        self.assertEqual(bp.id, "g")


if __name__ == "__main__":
    unittest.main()
