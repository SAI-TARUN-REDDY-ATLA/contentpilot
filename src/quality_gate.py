"""Pre-upload quality gate: a video must pass every check before it reaches YouTube.

    python -m src.quality_gate check  --video V.mp4 --input V.json --history H.json
    python -m src.quality_gate record --video V.mp4 --input V.json --history H.json --video-id ID

`check` exits 1 with the reasons when any check fails. `record` appends the upload to
the history file used for duplicate detection (the workflow keeps it in the Actions cache).
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

BLOCKLIST_PATH = Path(__file__).resolve().parent.parent / "config" / "blocklist.txt"
MIN_SECONDS, MAX_SECONDS = 15.0, 60.0
MIN_LUFS = -35.0  # quieter than this is effectively silent
MIN_SCRIPT_WORDS = 40
HISTORY_LIMIT = 300


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", "", re.sub(r"\s+", " ", text.lower())).strip()


def content_hash(text: str) -> str:
    return hashlib.sha256(_norm(text).encode("utf-8")).hexdigest()[:16]


def load_blocklist(path: Path = BLOCKLIST_PATH) -> List[str]:
    if not path.is_file():
        return []
    return [_norm(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")]


def load_history(path: Optional[Path]) -> List[Dict]:
    if not path or not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []


def probe(video: Path) -> Dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
         "-of", "json", str(video)], capture_output=True, text=True, check=True).stdout
    data = json.loads(out)
    streams = data.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    return {
        "duration": float(data.get("format", {}).get("duration", 0) or 0),
        "width": v.get("width"), "height": v.get("height"),
        "has_audio": any(s.get("codec_type") == "audio" for s in streams),
    }


def integrated_loudness(video: Path) -> Optional[float]:
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vn",
                          "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    found = re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", err)
    if not found:
        return None
    return float("-inf") if found[-1] == "-inf" else float(found[-1])


def text_checks(manifest: Dict, history: List[Dict], blocklist: List[str]) -> List[str]:
    """Checks that need only the manifest (title, script, policy, duplicates)."""
    problems = []
    yt = manifest.get("youtube", {})
    title = str(yt.get("title") or manifest.get("title") or "").strip()
    script = str(manifest.get("script") or "").strip()
    if not 1 <= len(title) <= 100:
        problems.append(f"title length {len(title)} not in 1-100")
    words = len(script.split())
    if words < MIN_SCRIPT_WORDS:
        problems.append(f"script/captions too short ({words} words, need {MIN_SCRIPT_WORDS})")

    haystack = " " + _norm(" ".join([title, str(yt.get("description") or manifest.get("description") or ""),
                                     " ".join(yt.get("tags") or []), script])) + " "
    hits = sorted({term for term in blocklist if f" {term} " in haystack})
    if hits:
        problems.append("policy: blocked terms/real people: " + ", ".join(hits))

    seen_scripts = {h.get("script_hash") for h in history}
    seen_titles = {h.get("title_hash") for h in history}
    if script and content_hash(script) in seen_scripts:
        kind = "fallback story already published once" if manifest.get("source") == "fallback" else "duplicate script"
        problems.append(f"{kind} (matches an earlier upload)")
    if title and content_hash(title) in seen_titles:
        problems.append("duplicate title (matches an earlier upload)")
    return problems


def check(video: Path, manifest: Dict, history: List[Dict], blocklist: List[str]) -> List[str]:
    # Policy (real people / likeness) first: public uploads make it the strike risk.
    problems = sorted(text_checks(manifest, history, blocklist), key=lambda p: not p.startswith("policy"))
    if not video.is_file():
        return problems + [f"video file missing: {video}"]
    info = probe(video)
    if not MIN_SECONDS <= info["duration"] <= MAX_SECONDS:
        problems.append(f"duration {info['duration']:.1f}s not in {MIN_SECONDS:.0f}-{MAX_SECONDS:.0f}s")
    if (info["width"], info["height"]) != (1080, 1920):
        problems.append(f"resolution {info['width']}x{info['height']}, need 1080x1920")
    if not info["has_audio"]:
        problems.append("no audio stream")
    else:
        lufs = integrated_loudness(video)
        if lufs is None or lufs < MIN_LUFS:
            problems.append(f"audio too quiet/silent ({lufs} LUFS, need >= {MIN_LUFS})")
    return problems


def record(history_path: Path, manifest: Dict, video: Path, video_id: str) -> None:
    yt = manifest.get("youtube", {})
    title = str(yt.get("title") or manifest.get("title") or "")
    history = load_history(history_path)
    history.append({
        "video_id": video_id, "file": video.name, "title": title,
        "title_hash": content_hash(title), "script_hash": content_hash(str(manifest.get("script") or "")),
        "source": manifest.get("source", "unknown"),
        "topic": manifest.get("topic", ""), "hook": manifest.get("hook", ""),
        "pipeline": manifest.get("pipeline", ""),
        "uploaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    history_path.parent.mkdir(parents=True, exist_ok=True)
    history_path.write_text(json.dumps(history[-HISTORY_LIMIT:], indent=1), encoding="utf-8")


def uploads_today(history: List[Dict], pipeline: str, today: Optional[str] = None) -> int:
    """Uploads recorded for `pipeline` on this UTC day (untagged older entries count as brainrot)."""
    today = today or datetime.now(timezone.utc).date().isoformat()
    return sum(1 for h in history if str(h.get("uploaded_at", "")).startswith(today)
               and (h.get("pipeline") or "brainrot") == pipeline)


def main() -> None:
    parser = argparse.ArgumentParser(description="ContentPilot pre-upload quality gate")
    parser.add_argument("command", choices=["check", "record", "count-today"])
    parser.add_argument("--pipeline", default="brainrot", help="count-today: which pipeline")
    parser.add_argument("--day", help="count-today: UTC date YYYY-MM-DD (default today)")
    parser.add_argument("--video", type=Path)
    parser.add_argument("--input", type=Path, help="upload manifest JSON")
    parser.add_argument("--history", type=Path, default=Path(".upload-history/history.json"))
    parser.add_argument("--video-id", help="YouTube id (record only)")
    args = parser.parse_args()
    if args.command == "count-today":
        print(uploads_today(load_history(args.history), args.pipeline, args.day))
        return
    if not args.video or not args.input:
        parser.error(f"{args.command} needs --video and --input")
    manifest = json.loads(args.input.read_text(encoding="utf-8"))

    if args.command == "record":
        if not args.video_id:
            parser.error("record needs --video-id")
        record(args.history, manifest, args.video, args.video_id)
        return

    problems = check(args.video, manifest, load_history(args.history), load_blocklist())
    if problems:
        for p in problems:
            print(f"GATE FAIL {args.video.name}: {p}", file=sys.stderr)
        raise SystemExit(1)
    print(f"GATE PASS {args.video.name}")


if __name__ == "__main__":
    main()
