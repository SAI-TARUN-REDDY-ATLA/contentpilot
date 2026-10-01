"""Upload a generated video through the official YouTube Data API."""

import argparse
import json
import os
import sys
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
    try:
        video_id = upload(args.video, metadata)
    except Exception as error:
        print(f"YouTube upload failed: {error}", file=sys.stderr)
        raise SystemExit(1)
    print(f"Uploaded YouTube video: https://youtu.be/{video_id}")


if __name__ == "__main__":
    main()
