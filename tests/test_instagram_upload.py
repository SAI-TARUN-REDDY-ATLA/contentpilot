"""Instagram Reels publisher tests: all HTTP is mocked."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.instagram_upload import InstagramClient, InstagramError, build_caption


def resp(status=200, body=None):
    r = mock.Mock(status_code=status, text=str(body))
    r.json.return_value = body if body is not None else {}
    return r


class FakeGraph:
    """Records calls and answers like the Graph API."""

    def __init__(self, quota_usage=3, statuses=("IN_PROGRESS", "FINISHED"), publish_error=None):
        self.calls, self.statuses, self.quota_usage, self.publish_error = [], list(statuses), quota_usage, publish_error

    def get(self, url, params=None, timeout=None):
        self.calls.append(("GET", url, params))
        if url.endswith("/me"):
            return resp(body={"user_id": "1784001", "username": "thousandsunny"})
        if url.endswith("refresh_access_token"):
            return resp(body={"access_token": "NEW", "token_type": "bearer", "expires_in": 5184000})
        if url.endswith("content_publishing_limit"):
            return resp(body={"data": [{"quota_usage": self.quota_usage, "config": {"quota_total": 50}}]})
        if params and params.get("fields") == "status_code,status":
            return resp(body={"status_code": self.statuses.pop(0)})
        return resp(body={"permalink": "https://www.instagram.com/reel/abc/"})

    def post(self, url, data=None, headers=None, timeout=None):
        self.calls.append(("POST", url, headers or (data if isinstance(data, dict) else "<file>")))
        if url.endswith("/media"):
            return resp(body={"id": "C1", "uri": "https://rupload.facebook.com/x"})
        if "rupload" in url:
            return resp(body={"success": True})
        if url.endswith("media_publish"):
            return resp(400, {"error": {"message": self.publish_error}}) if self.publish_error else resp(body={"id": "M9"})
        raise AssertionError(url)


class InstagramTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.video = Path(self.tmp.name) / "v.mp4"
        self.video.write_bytes(b"\x00" * 1234)

    def tearDown(self):
        self.tmp.cleanup()

    def client(self, graph):
        return InstagramClient("IG1", "TOKEN", session=graph, sleep=lambda s: None)

    def test_full_resumable_flow(self):
        g = FakeGraph()
        self.assertEqual(self.client(g).post_reel(self.video, "cap"), "M9")
        posts = [c for c in g.calls if c[0] == "POST"]
        self.assertEqual(posts[0][2]["media_type"], "REELS")
        self.assertEqual(posts[0][2]["upload_type"], "resumable")
        self.assertEqual(posts[1][2]["file_size"], "1234")
        self.assertEqual(posts[1][2]["Authorization"], "OAuth TOKEN")
        self.assertEqual(posts[2][2]["creation_id"], "C1")

    def test_video_url_mode_skips_file_upload(self):
        g = FakeGraph(statuses=["FINISHED"])
        self.client(g).post_reel(self.video, "cap", video_url="https://x/v.mp4")
        self.assertFalse(any("rupload" in c[1] for c in g.calls))

    def test_quota_guard(self):
        g = FakeGraph(quota_usage=50)
        with self.assertRaisesRegex(InstagramError, "limit"):
            self.client(g).post_reel(self.video, "cap")
        self.assertFalse(any(c[0] == "POST" for c in g.calls))

    def test_processing_error_and_api_error(self):
        with self.assertRaisesRegex(InstagramError, "ERROR"):
            self.client(FakeGraph(statuses=["ERROR"])).post_reel(self.video, "cap")
        with self.assertRaisesRegex(InstagramError, "token expired"):
            self.client(FakeGraph(publish_error="token expired")).post_reel(self.video, "cap")

    def test_missing_credentials(self):
        with self.assertRaises(InstagramError):
            InstagramClient("IG1", "", session=FakeGraph())

    def test_instagram_login_defaults(self):
        from src import instagram_upload
        self.assertEqual(instagram_upload.GRAPH, "https://graph.instagram.com")
        g = FakeGraph()
        client = InstagramClient("", "TOKEN", session=g, sleep=lambda s: None)  # no IG_USER_ID: looked up
        self.assertEqual(client.user_id, "1784001")
        client.post_reel(self.video, "cap")
        self.assertTrue(any(c[1].endswith("/1784001/media_publish") for c in g.calls))
        self.assertTrue(all(c[1].startswith(("https://graph.instagram.com/", "https://rupload")) for c in g.calls))

    def test_refresh_token(self):
        from src.instagram_upload import refresh_token
        g = FakeGraph()
        g.get = mock.Mock(return_value=resp(body={"access_token": "NEW", "expires_in": 5184000}))
        g.get.return_value.content = b"x"
        self.assertEqual(refresh_token("OLD", session=g)["access_token"], "NEW")
        _, kwargs = g.get.call_args
        self.assertEqual(kwargs["params"]["grant_type"], "ig_refresh_token")
        bad = mock.Mock(get=mock.Mock(return_value=resp(400, {"error": {"message": "expired"}})))
        bad.get.return_value.content = b"x"
        with self.assertRaisesRegex(InstagramError, "expired"):
            refresh_token("OLD", session=bad)

    def test_caption(self):
        tags = " ".join(f"#t{i}" for i in range(40))
        cap = build_caption({"youtube": {"title": "Why We Forget #shorts", "description": "Memory.\n\n#shorts " + tags}})
        self.assertTrue(cap.startswith("Why We Forget"))
        self.assertNotIn("#shorts", cap)
        self.assertIn("#reels", cap)
        self.assertEqual(cap.count("#"), 30)
        self.assertLessEqual(len(build_caption({"title": "x" * 5000})), 2200)


if __name__ == "__main__":
    unittest.main()
