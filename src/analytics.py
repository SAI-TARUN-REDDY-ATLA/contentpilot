"""Daily channel analytics: a markdown report plus insights.json for the content loop.

    python -m src.analytics --days 28 --out analytics/ [--history .upload-history/history.json]

Needs the YOUTUBE_* secrets with the yt-analytics.readonly + youtube.readonly scopes
(see src/youtube_auth.py). Per video, last N days: views, average % viewed, average
view duration, subscribers gained, likes, plus impressions and click-through rate when
the API offers them for this channel. Two things YouTube does not expose through the API
are reported as such: Shorts "swiped away" rate, and views by hour of day. For timing,
the report uses views grouped by the UTC hour each video was published.
"""

import argparse
import json
import math
import os
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional

SCOPES = [
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.readonly",
]
CORE_METRICS = ["views", "averageViewPercentage", "averageViewDuration", "subscribersGained", "likes"]
OPTIONAL_METRICS = ["videoThumbnailImpressions", "videoThumbnailImpressionsClickRate"]
MIN_VIEWS_TO_RANK = 20  # too few views = noise, not signal


def credentials():
    missing = [n for n in ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN") if not os.environ.get(n)]
    if missing:
        raise RuntimeError("Missing secrets: " + ", ".join(missing))
    from google.oauth2.credentials import Credentials
    return Credentials(token=None, refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
                       token_uri="https://oauth2.googleapis.com/token",
                       client_id=os.environ["YOUTUBE_CLIENT_ID"],
                       client_secret=os.environ["YOUTUBE_CLIENT_SECRET"], scopes=SCOPES)


def _rows(resp: Dict) -> List[Dict]:
    names = [h["name"] for h in resp.get("columnHeaders", [])]
    return [dict(zip(names, r)) for r in resp.get("rows", []) or []]


def per_video_metrics(analytics, start: str, end: str) -> Dict[str, Dict]:
    """{video_id: {metric: value}}; optional metrics merged in when the API allows them."""
    base = analytics.reports().query(ids="channel==MINE", startDate=start, endDate=end, dimensions="video",
                                     metrics=",".join(CORE_METRICS), sort="-views", maxResults=200).execute()
    videos = {r["video"]: {k: v for k, v in r.items() if k != "video"} for r in _rows(base)}
    try:
        extra = analytics.reports().query(ids="channel==MINE", startDate=start, endDate=end, dimensions="video",
                                          metrics=",".join(OPTIONAL_METRICS), sort="-videoThumbnailImpressions",
                                          maxResults=200).execute()
        for r in _rows(extra):
            videos.setdefault(r["video"], {}).update({k: v for k, v in r.items() if k != "video"})
    except Exception as e:  # metric not offered for this channel/API version
        print(f"[analytics] impressions/CTR unavailable: {e}")
    return videos


def video_details(youtube, ids: List[str]) -> Dict[str, Dict]:
    out = {}
    for i in range(0, len(ids), 50):
        resp = youtube.videos().list(part="snippet", id=",".join(ids[i:i + 50])).execute()
        for item in resp.get("items", []):
            sn = item["snippet"]
            out[item["id"]] = {"title": sn.get("title", ""), "published_at": sn.get("publishedAt", "")}
    return out


def score(m: Dict) -> float:
    """Reach x retention: log-scaled views times the share of the video watched."""
    return math.log1p(float(m.get("views", 0))) * float(m.get("averageViewPercentage", 0)) / 100


def build_insights(videos: Dict[str, Dict], details: Dict[str, Dict], history: List[Dict]) -> Dict:
    hist = {h.get("video_id"): h for h in history}
    rows = []
    for vid, m in videos.items():
        h = hist.get(vid, {})
        d = details.get(vid, {})
        rows.append({"video_id": vid, "title": d.get("title") or h.get("title", ""), "published_at": d.get("published_at", ""),
                     "topic": h.get("topic", ""), "hook": h.get("hook", ""), "score": round(score(m), 3), **m})
    rows.sort(key=lambda r: r["score"], reverse=True)

    ranked = [r for r in rows if float(r.get("views", 0)) >= MIN_VIEWS_TO_RANK]
    n = max(1, len(ranked) // 5) if len(ranked) >= 5 else 0  # top/bottom 20%, only with enough data
    top, bottom = ranked[:n], ranked[-n:] if n else []

    by_topic = defaultdict(list)
    for r in ranked:
        if r["topic"]:
            by_topic[r["topic"]].append(r["score"])
    topic_avg = sorted(((sum(s) / len(s), t) for t, s in by_topic.items()), reverse=True)
    k = len(topic_avg) // 5 if len(topic_avg) >= 5 else 0
    avoid_topics = [t for _, t in topic_avg[-k:]] if k else []

    by_hour = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["published_at"]:
            hr = datetime.fromisoformat(r["published_at"].replace("Z", "+00:00")).hour
            by_hour[hr][0] += int(float(r.get("views", 0)))
            by_hour[hr][1] += 1

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "videos": rows,
        "top_hooks": [r["hook"] or r["title"] for r in top],
        "bottom_titles": [r["title"] for r in bottom],
        "avoid_topics": avoid_topics,
        "views_by_publish_hour_utc": {str(h): {"views": v, "videos": c, "avg": round(v / c, 1)}
                                      for h, (v, c) in sorted(by_hour.items())},
        "totals": {
            "videos": len(rows),
            "views": sum(int(float(r.get("views", 0))) for r in rows),
            "subscribers_gained": sum(int(float(r.get("subscribersGained", 0))) for r in rows),
            "avg_view_percentage": round(sum(float(r.get("averageViewPercentage", 0)) for r in rows) / len(rows), 1) if rows else 0,
        },
    }


def channel_name(youtube) -> str:
    """Title of the channel the token belongs to, so a wrong-channel token is obvious."""
    items = youtube.channels().list(part="snippet", mine=True).execute().get("items", [])
    return items[0]["snippet"]["title"] if items else "(no channel on this token)"


def render_markdown(ins: Dict, start: str, end: str) -> str:
    t = ins["totals"]
    has_ctr = any("videoThumbnailImpressionsClickRate" in r for r in ins["videos"])
    lines = [f"# Channel analytics: {ins.get('channel', '?')} · {start} → {end}", "",
             f"**{t['videos']} videos · {t['views']:,} views · avg {t['avg_view_percentage']}% watched · "
             f"+{t['subscribers_gained']} subscribers**", "",
             "| # | Video | Views | Avg % viewed | Avg duration (s) | Subs | Impr. CTR | Score |",
             "|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(ins["videos"][:30], 1):
        ctr = f"{float(r['videoThumbnailImpressionsClickRate']):.1f}%" if "videoThumbnailImpressionsClickRate" in r else "n/a"
        title = (r["title"] or r["video_id"]).replace("|", "/")[:60]
        lines.append(f"| {i} | [{title}](https://youtu.be/{r['video_id']}) | {int(float(r.get('views', 0))):,} | "
                     f"{float(r.get('averageViewPercentage', 0)):.0f}% | {float(r.get('averageViewDuration', 0)):.0f} | "
                     f"{int(float(r.get('subscribersGained', 0)))} | {ctr} | {r['score']} |")
    lines += ["", "## Views by publish hour (UTC)", "", "| Hour | Videos | Views | Avg views |", "|---|---|---|---|"]
    for h, v in ins["views_by_publish_hour_utc"].items():
        lines.append(f"| {int(h):02d}:00 | {v['videos']} | {v['views']:,} | {v['avg']:,} |")
    lines += ["", "## Fed back into tomorrow's scripts",
              "**Top hooks (imitate):** " + ("; ".join(ins["top_hooks"]) or "not enough data yet (need 5+ videos with 20+ views)"),
              "", "**Topics dropped (bottom 20%):** " + ("; ".join(ins["avoid_topics"]) or "none yet"), "",
              "_YouTube Analytics lags 1-2 days: videos uploaded in the last ~48h may not appear yet._", "",
              "_Not available from the YouTube API: Shorts swiped-away rate, views by hour of day."
              + ("" if has_ctr else " Impressions/CTR were not returned for this channel.") + "_"]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="ContentPilot channel analytics")
    parser.add_argument("--days", type=int, default=28)
    parser.add_argument("--out", type=Path, default=Path("analytics"))
    parser.add_argument("--history", type=Path, default=Path(".upload-history/history.json"))
    args = parser.parse_args()

    from googleapiclient.discovery import build
    from src.quality_gate import load_history
    end = date.today() - timedelta(days=1)  # analytics lag about a day
    start = end - timedelta(days=args.days - 1)
    creds = credentials()
    analytics = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)

    videos = per_video_metrics(analytics, start.isoformat(), end.isoformat())
    ins = build_insights(videos, video_details(youtube, list(videos)), load_history(args.history))
    ins["channel"] = channel_name(youtube)
    report = render_markdown(ins, start.isoformat(), end.isoformat())

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "insights.json").write_text(json.dumps(ins, indent=1), encoding="utf-8")
    (args.out / "report.md").write_text(report, encoding="utf-8")
    summary: Optional[str] = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(report)
    print(report)


if __name__ == "__main__":
    main()
