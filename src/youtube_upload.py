"""Upload a generated video through the official YouTube Data API."""

import argparse
import json
import os
import sys
import time
from pathlib import Path

SCOPE = "https://www.googleapis.com/auth/youtube.upload"


def youtube_metadata(data: dict, privacy_status: str, made_for_kids: bool) -> dict:
    if privacy_status not in {"private", "unlisted", "public"}:
        raise ValueError("privacy status must be private, unlisted, or public")
    config = data.get("youtube", {})
    title = str(config.get("title") or data.get("title", "")).strip()
    description = str(config.get("description") or data.get("description", "")).strip()
    if not title:
        raise ValueError("YouTube title cannot be empty")
    # Auto-truncate to YouTube's limits instead of hard-crashing
    if len(title) > 100:
        title = title[:97].rstrip() + "..."
    if len(description) > 5000:
        description = description[:4997].rstrip() + "..."
    tags = config.get("tags", [])
    if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
        raise ValueError("youtube.tags must be a list of strings")
    return {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": str(config.get("category_id", "24")),
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": made_for_kids,
        },
    }


def _credentials():
    missing = [name for name in ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN") if not os.environ.get(name)]
    if missing:
        raise RuntimeError("Missing GitHub secrets/environment variables: " + ", ".join(missing))
    from google.oauth2.credentials import Credentials
    return Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=[SCOPE],
    )


def upload(video: Path, metadata: dict) -> str:
    if not video.is_file():
        raise FileNotFoundError(video)
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    service = build("youtube", "v3", credentials=_credentials(), cache_discovery=False)
    request = service.videos().insert(
        part="snippet,status",
        body=metadata,
        media_body=MediaFileUpload(str(video), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True),
    )
    response = request.execute()
    video_id = response.get("id")
    if not video_id:
        raise RuntimeError("YouTube returned no video id")
    return video_id


RETRYABLE_STATUS = {500, 502, 503, 504}


def _is_retryable(error: Exception) -> bool:
    """Transient network/server errors only. Quota, auth and bad-request errors are final."""
    status = getattr(getattr(error, "resp", None), "status", None)
    if status is not None:
        return int(status) in RETRYABLE_STATUS
    if isinstance(error, (FileNotFoundError, PermissionError)):
        return False
    return isinstance(error, (ConnectionError, TimeoutError, OSError))


def upload_with_retry(video: Path, metadata: dict, attempts: int = 3, base_delay: float = 10.0,
                      _upload=None, _sleep=time.sleep) -> str:
    """Retry only when the API raised before returning a video id, so a success is never re-sent."""
    _upload = _upload or upload
    for attempt in range(1, attempts + 1):
        try:
            return _upload(video, metadata)
        except Exception as error:
            if attempt == attempts or not _is_retryable(error):
                raise
            delay = base_delay * 2 ** (attempt - 1)
            print(f"Upload attempt {attempt} failed ({error}); retrying in {delay:.0f}s", file=sys.stderr)
            _sleep(delay)
    raise RuntimeError("unreachable")


def write_job_summary(video: Path, title: str, video_id: str = "", error: str = "") -> None:
    """Append one row to the GitHub Actions job summary (no-op outside Actions)."""
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary:
        return
    path = Path(summary)
    new = not path.exists() or path.stat().st_size == 0
    with path.open("a", encoding="utf-8") as fh:
        if new:
            fh.write("| Video | Title | Result |\n|---|---|---|\n")
        title = title.replace("|", "/")
        result = f"✅ [{video_id}](https://youtu.be/{video_id})" if video_id else f"❌ {error.replace('|', '/')[:200]}"
        fh.write(f"| {video.name} | {title} | {result} |\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload a ContentPilot video to YouTube")
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    parser.add_argument("--made-for-kids", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    metadata = youtube_metadata(data, args.privacy, args.made_for_kids)
    if args.dry_run:
        print(json.dumps(metadata, indent=2))
        return
    title = metadata["snippet"]["title"]
    try:
        video_id = upload_with_retry(args.video, metadata)
    except Exception as error:
        write_job_summary(args.video, title, error=str(error))
        print(f"YouTube upload failed: {error}", file=sys.stderr)
        raise SystemExit(1)
    write_job_summary(args.video, title, video_id=video_id)
    print(f"Uploaded YouTube video: https://youtu.be/{video_id}")


if __name__ == "__main__":
    main()
