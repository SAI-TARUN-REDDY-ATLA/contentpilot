"""Data models and schemas for the Master Story Blueprint and production assets."""

from dataclasses import dataclass
from typing import List, Optional, Dict, Any
import json
from pathlib import Path


@dataclass
class SceneDefinition:
    scene_index: int
    narration_line: str
    visual_prompt: str
    camera_motion: str  # e.g., "slow zoom in", "slow pan left", "low angle push in"
    estimated_duration: float  # seconds
    sfx_cue: Optional[str] = None  # e.g., "deep_thud", "whoosh", "glitch"
    video_clip_path: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scene_index": self.scene_index,
            "narration_line": self.narration_line,
            "visual_prompt": self.visual_prompt,
            "camera_motion": self.camera_motion,
            "estimated_duration": self.estimated_duration,
            "sfx_cue": self.sfx_cue,
            "video_clip_path": self.video_clip_path,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SceneDefinition":
        return cls(
            scene_index=data["scene_index"],
            narration_line=data["narration_line"],
            visual_prompt=data["visual_prompt"],
            camera_motion=data.get("camera_motion", "slow zoom in"),
            estimated_duration=float(data.get("estimated_duration", 5.0)),
            sfx_cue=data.get("sfx_cue"),
            video_clip_path=data.get("video_clip_path"),
        )


@dataclass
class MusicPromptDefinition:
    genre: str
    mood: str
    tempo_bpm: int
    prompt: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "genre": self.genre,
            "mood": self.mood,
            "tempo_bpm": self.tempo_bpm,
            "prompt": self.prompt,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MusicPromptDefinition":
        return cls(
            genre=data.get("genre", "cinematic suspense"),
            mood=data.get("mood", "tense, mysterious, rhythmic"),
            tempo_bpm=int(data.get("tempo_bpm", 115)),
            prompt=data.get("prompt", "Dark suspenseful orchestral strings with a heavy ticking pulse"),
        )


@dataclass
class YouTubeSEO:
    title: str
    description: str
    tags: List[str]
    category_id: str = "24"  # Entertainment / Education

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "description": self.description,
            "tags": self.tags,
            "category_id": self.category_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "YouTubeSEO":
        return cls(
            title=data.get("title", "Viral Story #shorts"),
            description=data.get("description", ""),
            tags=data.get("tags", ["shorts", "mystery", "viral"]),
            category_id=str(data.get("category_id", "24")),
        )


@dataclass
class StoryBlueprint:
    id: str
    niche: str
    title: str
    hook: str
    target_duration: int  # in seconds (e.g. 50-60)
    voice_name: str  # e.g., "en-US-ChristopherNeural"
    music: MusicPromptDefinition
    scenes: List[SceneDefinition]
    youtube: YouTubeSEO
    full_script: str = ""

    def __post_init__(self):
        if not self.full_script:
            self.full_script = " ".join(s.narration_line for s in self.scenes)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "niche": self.niche,
            "title": self.title,
            "hook": self.hook,
            "target_duration": self.target_duration,
            "voice_name": self.voice_name,
            "music": self.music.to_dict(),
            "scenes": [s.to_dict() for s in self.scenes],
            "youtube": self.youtube.to_dict(),
            "full_script": self.full_script,
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "StoryBlueprint":
        data = json.loads(path.read_text(encoding="utf-8"))
        scenes = [SceneDefinition.from_dict(s) for s in data.get("scenes", [])]
        music = MusicPromptDefinition.from_dict(data.get("music", {}))
        youtube = YouTubeSEO.from_dict(data.get("youtube", {}))
        return cls(
            id=data["id"],
            niche=data.get("niche", "mystery"),
            title=data["title"],
            hook=data.get("hook", ""),
            target_duration=int(data.get("target_duration", 55)),
            voice_name=data.get("voice_name", "en-US-ChristopherNeural"),
            music=music,
            scenes=scenes,
            youtube=youtube,
            full_script=data.get("full_script", ""),
        )
