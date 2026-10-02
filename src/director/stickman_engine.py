"""Stickman Director Engine: writes explainer scripts for animated stick-figure shorts.

The story structure (five-beat flow and "concrete action, never idle" rule) is adapted
from kaomei/stickman-video-director (MIT). See assets/attribution/SOURCES.md.
"""

import json
import os
import re
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from .schemas import MusicPromptDefinition, YouTubeSEO

ACTIONS = [
    "idle", "walk", "run", "jump", "point", "think", "wave",
    "celebrate", "shrug", "facepalm", "sad", "present",
]
PROPS = [
    "none", "lightbulb", "question", "exclamation", "money", "clock",
    "heart", "chart_up", "chart_down", "phone", "book", "globe",
]
ACCENTS = ["red", "blue", "gold", "green", "orange", "purple", "cyan"]
BEATS = ["hook", "disrupt", "unveil", "truth", "elevate"]
STYLES = ["light", "dark"]


@dataclass
class StickmanScene:
    scene_index: int
    beat: str
    narration_line: str
    action: str
    prop: str
    accent: str
    estimated_duration: float = 5.0

    @classmethod
    def from_dict(cls, data: Dict[str, Any], index: int) -> "StickmanScene":
        def pick(value: Any, allowed: List[str], default: str) -> str:
            value = str(value or "").strip().lower().replace(" ", "_").replace("-", "_")
            if value in allowed:
                return value
            return value.replace("_", "") if value.replace("_", "") in allowed else default

        return cls(
            scene_index=int(data.get("scene_index", index + 1)),
            beat=pick(data.get("beat"), BEATS, BEATS[min(index, len(BEATS) - 1)]),
            narration_line=str(data["narration_line"]).strip(),
            action=pick(data.get("action"), ACTIONS, "present"),
            prop=pick(data.get("prop"), PROPS, "none"),
            accent=pick(data.get("accent"), ACCENTS, "red"),
            estimated_duration=float(data.get("estimated_duration", 5.0)),
        )

    def to_dict(self) -> Dict[str, Any]:
        return dict(self.__dict__)


@dataclass
class StickmanBlueprint:
    id: str
    title: str
    hook: str
    style: str
    voice_name: str
    music: MusicPromptDefinition
    scenes: List[StickmanScene]
    youtube: YouTubeSEO
    niche: str = "stickman"
    full_script: str = field(default="")

    def __post_init__(self):
        if not self.full_script:
            self.full_script = " ".join(s.narration_line for s in self.scenes)

    def manifest(self) -> Dict[str, Any]:
        """Shape read by src.youtube_upload (same as the brainrot manifest)."""
        return {
            "script": self.full_script,  # read by the quality gate (duplicate + length checks)
            "source": "fallback" if self.id == FALLBACK_STORY["id"] else "gemini",
            "pipeline": "stickman",
            "title": self.youtube.title,
            "description": self.youtube.description,
            "youtube": self.youtube.to_dict(),
            "stickman": {
                "style": self.style,
                "scenes": [s.to_dict() for s in self.scenes],
            },
        }

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self.manifest(), indent=2), encoding="utf-8")


STICKMAN_SYSTEM_PROMPT = f"""You direct 30-45 second animated stick-figure explainer shorts (YouTube Shorts, Reels, TikTok).
One minimalist stick figure acts out every idea. It is NEVER idle: each scene is a concrete physical action.

Write the narration as a five-beat flow:
1. hook     (0-3s): a counter-intuitive question or striking contrast that stops the scroll.
2. disrupt  : state what most people believe, then overturn it in one line.
3. unveil   : reveal a little-known detail or mechanism.
4. truth    : the clear answer that closes the loop.
5. elevate  : one memorable line plus a question that invites comments.

Rules:
- 6 to 8 scenes, each 4-6 seconds, 10-16 spoken words each. Total 80-110 words.
- Plain spoken English. No emojis, hashtags or stage directions in narration_line.
- Do not invent statistics, quotes or facts you are not sure of; prefer well-known, verifiable ideas.
- action must be one of: {", ".join(ACTIONS)}
- prop (an icon beside the figure) must be one of: {", ".join(PROPS)}
- accent must be one of: {", ".join(ACCENTS)}
"""

STICKMAN_JSON_SCHEMA = """
Respond ONLY with valid JSON:
{
  "id": "slug-name",
  "title": "Short title",
  "hook": "The opening line",
  "music": {"genre": "lofi", "mood": "curious, upbeat", "tempo_bpm": 90, "prompt": "Light curious lofi beat, 90 BPM"},
  "scenes": [
    {"scene_index": 1, "beat": "hook", "narration_line": "...", "action": "think", "prop": "question", "accent": "red", "estimated_duration": 4.5}
  ],
  "youtube": {
    "title": "Curiosity title under 70 characters #shorts",
    "description": "Two sentence summary.\\n\\n#shorts #stickman #explained",
    "tags": ["stickman", "explained", "shorts"],
    "category_id": "27"
  }
}
"""

FALLBACK_STORY: Dict[str, Any] = {
    "id": "why-you-procrastinate",
    "title": "Why You Procrastinate",
    "hook": "You don't procrastinate because you're lazy.",
    "music": {"genre": "lofi", "mood": "curious, warm", "tempo_bpm": 88,
              "prompt": "Warm curious lofi beat with soft keys, 88 BPM"},
    "scenes": [
        {"beat": "hook", "narration_line": "You don't procrastinate because you're lazy. So why do you keep putting things off?",
         "action": "think", "prop": "question", "accent": "red"},
        {"beat": "disrupt", "narration_line": "Most people think the fix is more discipline, so they push harder and feel worse.",
         "action": "run", "prop": "clock", "accent": "orange"},
        {"beat": "unveil", "narration_line": "But putting a task off is usually a way to escape a bad feeling, like boredom or fear of failing.",
         "action": "sad", "prop": "heart", "accent": "blue"},
        {"beat": "unveil", "narration_line": "Your brain picks the quick relief of your phone over the slow reward of the task.",
         "action": "shrug", "prop": "phone", "accent": "purple"},
        {"beat": "truth", "narration_line": "So make the first step tiny. Open the file, write one line, and the feeling fades.",
         "action": "walk", "prop": "book", "accent": "green"},
        {"beat": "truth", "narration_line": "Starting is the hard part. Momentum does the rest of the work for you.",
         "action": "jump", "prop": "chart_up", "accent": "gold"},
        {"beat": "elevate", "narration_line": "You were never lazy, just protecting yourself. What is the one task you will start today?",
         "action": "present", "prop": "lightbulb", "accent": "gold"},
    ],
    "youtube": {
        "title": "You're Not Lazy. Here's Why You Procrastinate #shorts",
        "description": "Procrastination is about feelings, not laziness. Here's the tiny-step fix.\n\n#shorts #stickman #psychology #productivity",
        "tags": ["stickman", "procrastination", "psychology", "productivity", "shorts", "explained"],
        "category_id": "27",
    },
}

DEFAULT_MODELS = ["gemini-3.5-flash", "gemini-3.8-flash"]


def _call_gemini(prompt: str, key: str, model: str) -> Dict[str, Any]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.8, "responseMimeType": "application/json"},
    }
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        result = json.loads(resp.read().decode("utf-8"))
    text = result["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip()))


def generate_stickman_blueprint(
    topic: Optional[str] = None,
    style: str = "light",
    api_key: Optional[str] = None,
) -> StickmanBlueprint:
    """Write a stickman script with Gemini; fall back to a built-in story without a key."""
    key = api_key or os.getenv("GEMINI_API_KEY")
    style = style if style in STYLES else "light"
    if key:
        subject = topic or "a surprising, little-known fact about everyday psychology"
        prompt = f"{STICKMAN_SYSTEM_PROMPT}\nTOPIC: {subject}\n{STICKMAN_JSON_SCHEMA}"
        models = [m for m in os.getenv("GEMINI_MODELS", "").split(",") if m] or DEFAULT_MODELS
        for model in models:
            try:
                from src.director.gemini_retry import with_retries
                data = with_retries(lambda: _call_gemini(prompt, key, model), label=f"stickman_engine/{model}")
                return blueprint_from_dict(data, style)
            except Exception as e:  # network, quota, bad JSON: try the next model
                print(f"[stickman_engine] Gemini ({model}) error: {e}")
    if topic:
        print(f"[stickman_engine] No script for '{topic}' (no GEMINI_API_KEY or Gemini failed); using built-in story.")
    return blueprint_from_dict(FALLBACK_STORY, style)


def blueprint_from_dict(data: Dict[str, Any], style: str = "light") -> StickmanBlueprint:
    raw_scenes = [s for s in data.get("scenes", []) if str(s.get("narration_line", "")).strip()]
    if not raw_scenes:
        raise ValueError("blueprint has no scenes with narration")
    scenes = [StickmanScene.from_dict(s, i) for i, s in enumerate(raw_scenes)]
    yt_data = data.get("youtube") or {}
    yt = YouTubeSEO.from_dict(yt_data)
    title = str(data.get("title") or yt_data.get("title") or "Stickman Explains")
    yt_title = str(yt_data.get("title") or f"{title} #shorts")
    if len(yt_title) > 100:
        yt_title = yt_title[:97].rstrip() + "..."
    youtube = YouTubeSEO(title=yt_title, description=yt.description or title,
                         tags=yt_data.get("tags") or ["stickman", "shorts"], category_id=str(yt_data.get("category_id", "27")))
    return StickmanBlueprint(
        id=str(data.get("id") or "stickman"),
        title=title[:100],
        hook=str(data.get("hook") or scenes[0].narration_line),
        style=style if style in STYLES else "light",
        voice_name=str(data.get("voice_name") or "en-US-AndrewNeural"),
        music=MusicPromptDefinition.from_dict(data.get("music", {})),
        scenes=scenes,
        youtube=youtube,
    )
