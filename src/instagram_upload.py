"""Publish a ContentPilot video to Instagram as a Reel through the official Graph API.

    python -m src.instagram_upload --video V.mp4 --input V.json            # upload
    python -m src.instagram_upload --video V.mp4 --input V.json --dry-run  # show caption only

Needs IG_USER_ID and IG_ACCESS_TOKEN (see docs/instagram-setup.md). The video is sent
with the resumable upload API, so it needs no public URL; pass --video-url to use a
hosted file instead. Flow: create REELS container -> upload -> poll status -> publish.
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Callable, Dict, Optional

API_VERSION = os.environ.get("IG_API_VERSION", "v23.0")
GRAPH = os.environ.get("IG_GRAPH_HOST", "https://graph.facebook.com")
RUPLOAD = "https://rupload.facebook.com/ig-api-upload"
MAX_CAPTION, MAX_HASHTAGS = 2200, 30
POLL_SECONDS, POLL_LIMIT = 10, 60  # up to 10 minutes of processing


class InstagramError(RuntimeError):
    pass


def build_caption(manifest: Dict) -> str:
    """Title + description, trimmed to Instagram's 2,200 characters and 30 hashtags."""
    yt = manifest.get("youtube", {})
    title = str(yt.get("title") or manifest.get("title") or "").replace("#shorts", "").strip()
    desc = str(yt.get("description") or manifest.get("description") or "").strip()
    desc = re.sub(r"#shorts\b", "#reels", desc, flags=re.I)
    caption = f"{title}\n\n{desc}".strip() if desc else title
    seen = 0

    def keep(match):
        nonlocal seen
        seen += 1
        return match.group(0) if seen <= MAX_HASHTAGS else ""

    caption = re.sub(r"#\w+", keep, caption)
    caption = re.sub(r"[ \t]+", " ", caption).strip()
    return caption[:MAX_CAPTION]


class InstagramClient:
    def __init__(self, user_id: str, token: str, session=None, sleep: Callable[[float], None] = time.sleep):
        if not user_id or not token:
            raise InstagramError("IG_USER_ID and IG_ACCESS_TOKEN must be set")
        import requests
        self.user_id, self.token = user_id, token
        self.http = session or requests.Session()
        self.sleep = sleep

    def _url(self, path: str) -> str:
        return f"{GRAPH}/{API_VERSION}/{path}"

    def _json(self, resp) -> Dict:
        try:
            data = resp.json()
        except ValueError:
            data = {}
        if resp.status_code >= 400 or "error" in data:
            err = data.get("error", {})
            raise InstagramError(f"Graph API {resp.status_code}: {err.get('message') or resp.text[:300]}")
        return data

    def quota_left(self) -> int:
        data = self._json(self.http.get(self._url(f"{self.user_id}/content_publishing_limit"),
                                        params={"fields": "quota_usage,config", "access_token": self.token}, timeout=30))
        row = (data.get("data") or [{}])[0]
        total = int((row.get("config") or {}).get("quota_total", 50))
        return total - int(row.get("quota_usage", 0))

    def create_container(self, caption: str, video_url: Optional[str] = None) -> Dict:
        params = {"media_type": "REELS", "caption": caption, "share_to_feed": "true", "access_token": self.token}
        if video_url:
            params["video_url"] = video_url
        else:
            params["upload_type"] = "resumable"
        return self._json(self.http.post(self._url(f"{self.user_id}/media"), data=params, timeout=60))

    def upload_file(self, container_id: str, video: Path) -> None:
        size = video.stat().st_size
        with video.open("rb") as fh:
            resp = self.http.post(f"{RUPLOAD}/{API_VERSION}/{container_id}", data=fh, timeout=600,
                                  headers={"Authorization": f"OAuth {self.token}", "offset": "0",
                                           "file_size": str(size)})
        if not self._json(resp).get("success", False):
            raise InstagramError("video upload was not accepted")

    def wait_until_ready(self, container_id: str) -> None:
        for _ in range(POLL_LIMIT):
            data = self._json(self.http.get(self._url(container_id),
                                            params={"fields": "status_code,status", "access_token": self.token}, timeout=30))
            code = data.get("status_code")
            if code == "FINISHED":
                return
            if code in ("ERROR", "EXPIRED"):
                raise InstagramError(f"processing {code}: {data.get('status', '')}")
            self.sleep(POLL_SECONDS)
        raise InstagramError("processing timed out")

    def publish(self, container_id: str) -> str:
        data = self._json(self.http.post(self._url(f"{self.user_id}/media_publish"),
                                         data={"creation_id": container_id, "access_token": self.token}, timeout=60))
        return data["id"]

    def permalink(self, media_id: str) -> str:
        try:
            data = self._json(self.http.get(self._url(media_id),
                                            params={"fields": "permalink", "access_token": self.token}, timeout=30))
            return data.get("permalink", "")
        except InstagramError:
            return ""

    def post_reel(self, video: Path, caption: str, video_url: Optional[str] = None) -> str:
        if self.quota_left() <= 0:
            raise InstagramError("Instagram 24h publishing limit reached; skipping")
        container = self.create_container(caption, video_url)
        if not video_url:
            self.upload_file(container["id"], video)
        self.wait_until_ready(container["id"])
        return self.publish(container["id"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish a video to Instagram Reels")
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True, help="upload manifest JSON")
    parser.add_argument("--video-url", help="public HTTPS URL of the MP4 instead of uploading the file")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    caption = build_caption(json.loads(args.input.read_text(encoding="utf-8")))
    if args.dry_run:
        print(caption)
        return
    if not args.video.is_file() and not args.video_url:
        raise SystemExit(f"video not found: {args.video}")
    try:
        client = InstagramClient(os.environ.get("IG_USER_ID", ""), os.environ.get("IG_ACCESS_TOKEN", ""))
        media_id = client.post_reel(args.video, caption, args.video_url)
    except InstagramError as error:
        print(f"Instagram upload failed: {error}", file=sys.stderr)
        raise SystemExit(1)
    print(f"Published Instagram Reel: {client.permalink(media_id) or media_id}")


if __name__ == "__main__":
    main()
