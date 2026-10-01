"""Validation and deterministic scene metadata for rhyme definitions."""

import json
import re
from pathlib import Path


SAFE_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")


def load_rhyme(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    validate_rhyme(data)
    return data


def validate_rhyme(data: dict) -> None:
    if not isinstance(data, dict):
        raise ValueError("rhyme must be a JSON object")
    rhyme_id = data.get("id")
    if not isinstance(rhyme_id, str) or not SAFE_ID.fullmatch(rhyme_id):
        raise ValueError("id must contain 2-64 lowercase letters, numbers, _ or -")
    for key in ("title", "background", "accent"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
    if data.get("width") != 1080 or data.get("height") != 1920:
        raise ValueError("MVP output must be 1080x1920 vertical video")
    lines = data.get("lines")
    if not isinstance(lines, list) or not lines:
        raise ValueError("lines must be a non-empty list")
    for item in lines:
        if not isinstance(item, dict) or not isinstance(item.get("text"), str):
            raise ValueError("each line needs text and duration")
        if not item["text"].strip() or not isinstance(item.get("duration"), (int, float)) or item["duration"] <= 0:
            raise ValueError("each line needs non-empty text and positive duration")


def manifest(data: dict) -> dict:
    total = round(sum(float(line["duration"]) for line in data["lines"]), 3)
    return {"id": data["id"], "title": data["title"], "width": data["width"],
            "height": data["height"], "duration": total,
            "line_count": len(data["lines"]), "audio": False}
