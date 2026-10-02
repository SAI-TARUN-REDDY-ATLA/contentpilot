"""Performance insights from src.analytics, fed back into topic choice and the Gemini prompt.

The daily analytics job writes insights.json; the render job restores it (Actions cache)
and points CONTENTPILOT_INSIGHTS at it. Missing or broken file = no change in behaviour.
"""

import json
import os
from pathlib import Path
from typing import Dict

DEFAULT_PATH = Path(".insights/insights.json")


def load_insights(path: Path = None) -> Dict:
    path = Path(path or os.environ.get("CONTENTPILOT_INSIGHTS") or DEFAULT_PATH)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def prompt_addendum(insights: Dict = None) -> str:
    """Extra prompt text: imitate the best hooks, steer away from the weakest topics."""
    ins = load_insights() if insights is None else insights
    top = [h for h in ins.get("top_hooks", []) if h][:5]
    avoid = [t for t in ins.get("avoid_topics", []) if t][:10]
    if not top and not avoid:
        return ""
    parts = ["\n\nCHANNEL PERFORMANCE DATA (last 28 days, from YouTube Analytics):"]
    if top:
        parts.append("Hooks that kept viewers watching longest. Match their energy and structure, do not copy them:")
        parts += [f'- "{h}"' for h in top]
    if avoid:
        parts.append("Topics that underperformed. Do not repeat them or close variants:")
        parts += [f"- {t}" for t in avoid]
    return "\n".join(parts)


def is_avoided(topic: str, insights: Dict = None) -> bool:
    ins = load_insights() if insights is None else insights
    return topic.strip().lower() in {t.strip().lower() for t in ins.get("avoid_topics", [])}
