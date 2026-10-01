"""Story Engine: creates high-retention 30-60s video blueprints from trending topics."""

import json
import os
import re
import urllib.request
from typing import Optional, Dict, Any
from .schemas import StoryBlueprint, SceneDefinition, MusicPromptDefinition, YouTubeSEO
from .prompts import SYSTEM_DIRECTOR_PROMPT, JSON_SCHEMA_INSTRUCTION


TEMPLATE_MYSTERY_ELEVATOR = {
    "id": "mystery-locked-elevator",
    "niche": "mystery",
    "title": "The Locked Elevator Phenomenon",
    "hook": "In 1974, a security guard stepped into an elevator on the 14th floor, and the doors never opened again.",
    "target_duration": 50,
    "voice_name": "en-US-ChristopherNeural",
    "music": {
        "genre": "cinematic suspense",
        "mood": "dark, rhythmic, tense pulse",
        "tempo_bpm": 115,
        "prompt": "Dark suspenseful cello and deep sub-bass pulse with faint ticking clock ambience, 115 BPM"
    },
    "scenes": [
        {
            "scene_index": 1,
            "narration_line": "In 1974, a security guard stepped into an elevator on the 14th floor, and the doors never opened again.",
            "visual_prompt": "Cinematic vertical 9:16 shot, dim 1970s corporate skyscraper hallway, flickering fluorescent light, security guard stepping into dark elevator, noir film grain, hyperrealistic 8k",
            "camera_motion": "slow push in",
            "estimated_duration": 5.2,
            "sfx_cue": "door_slam"
        },
        {
            "scene_index": 2,
            "narration_line": "The building control room showed the elevator car descending steadily through every single floor.",
            "visual_prompt": "Retro 1970s analog control room, glowing CRT monitors with blinking elevator floor indicators descending, vintage dials, moody lighting, 9:16 vertical composition",
            "camera_motion": "slow pan right",
            "estimated_duration": 4.8,
            "sfx_cue": "analog_beep"
        },
        {
            "scene_index": 3,
            "narration_line": "Until it hit the lowest basement level and the signal completely flatlined.",
            "visual_prompt": "Spooky subterranean concrete elevator shaft, water dripping from rusted pipes, total darkness illuminated only by a single red emergency strobe, 9:16 vertical",
            "camera_motion": "downward tilt",
            "estimated_duration": 4.5,
            "sfx_cue": "heavy_impact"
        },
        {
            "scene_index": 4,
            "narration_line": "When engineers forced the doors open an hour later, the cabin was completely empty.",
            "visual_prompt": "Two mechanics prying open heavy steel industrial elevator doors with crowbars, revealing an eerie empty elevator car bathed in dust and fog, 9:16 vertical",
            "camera_motion": "slow reveal push in",
            "estimated_duration": 5.0,
            "sfx_cue": "metal_creak"
        },
        {
            "scene_index": 5,
            "narration_line": "His flashlight and keys were sitting untouched on the floor, but the emergency roof hatch was locked from the outside.",
            "visual_prompt": "Close-up macro shot on dirty elevator floor, brass vintage keys and a heavy metal flashlight still illuminated, dramatic shadow, high contrast 9:16",
            "camera_motion": "slow low-angle pan",
            "estimated_duration": 6.0,
            "sfx_cue": "tense_riser"
        },
        {
            "scene_index": 6,
            "narration_line": "Forty years later, a blueprints scan revealed a hidden sealed corridor behind the elevator shaft.",
            "visual_prompt": "Modern architectural 3D blueprint wireframe hologram revealing secret hidden passageway behind the concrete elevator shaft, glowing cyan and amber lines, 9:16 vertical",
            "camera_motion": "3D orbital rotation",
            "estimated_duration": 5.5,
            "sfx_cue": "synth_pulse"
        },
        {
            "scene_index": 7,
            "narration_line": "Proving that some secrets were never meant to be uncovered, which explains why...",
            "visual_prompt": "Dramatic silhouette of a detective standing before a mysterious bricked-up underground doorway, smoke drifting across the frame, eerie golden backlight, 9:16 vertical",
            "camera_motion": "slow cinematic pull back",
            "estimated_duration": 5.0,
            "sfx_cue": "bass_drop"
        }
    ],
    "youtube": {
        "title": "The Locked Elevator That Swallowed A Man Whole 😱 #shorts",
        "description": "In 1974, a security guard vanished inside a moving elevator. The truth remained hidden for 40 years... Subscribe for daily unexplained mysteries! #mystery #history #shorts #creepy",
        "tags": ["mystery", "unexplained", "truestory", "shorts", "scary", "history"],
        "category_id": "24"
    }
}


def _clean_json_response(raw_text: str) -> str:
    cleaned = raw_text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
    if match:
        cleaned = match.group(1).strip()
    return cleaned


def generate_blueprint_from_topic(
    topic: str,
    niche: str = "mystery",
    api_key: Optional[str] = None,
    provider: str = "auto"
) -> StoryBlueprint:
    """Generate a StoryBlueprint using an LLM or viral high-converting blueprint."""
    gemini_key = api_key or os.getenv("GEMINI_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")
    
    prompt = f"{SYSTEM_DIRECTOR_PROMPT}\n\nTOPIC TO DIRECT:\nNiche: {niche}\nTopic: {topic}\n\n{JSON_SCHEMA_INSTRUCTION}"

    # Try Gemini API if key is available
    if gemini_key and (provider in {"gemini", "auto"}):
        import time
        models_to_try = ["gemini-3.5-flash", "gemini-3.8-flash", "gemma-4-26b-a4b-it"]
        for model in models_to_try:
            for attempt in range(2):
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}"
                    req_data = {
                        "contents": [{"parts": [{"text": prompt}]}]
                    }
                    if "gemma" not in model:
                        req_data["generationConfig"] = {"temperature": 0.7, "responseMimeType": "application/json"}
                    req = urllib.request.Request(
                        url,
                        data=json.dumps(req_data).encode("utf-8"),
                        headers={"Content-Type": "application/json"}
                    )
                    with urllib.request.urlopen(req, timeout=35) as resp:
                        result = json.loads(resp.read().decode("utf-8"))
                        text = result["candidates"][0]["content"]["parts"][0]["text"]
                        data = json.loads(_clean_json_response(text))
                        return _dict_to_blueprint(data)
                except Exception as e:
                    time.sleep(1.0)
                    continue

    # Fallback to rich structured viral blueprint
    data = dict(TEMPLATE_MYSTERY_ELEVATOR)
    if topic:
        data["title"] = f"Mystery of {topic.title()}"
        data["youtube"]["title"] = f"The Truth Behind {topic.title()} Will Shock You 😱 #shorts"
    return _dict_to_blueprint(data)


def _dict_to_blueprint(data: Dict[str, Any]) -> StoryBlueprint:
    scenes = [SceneDefinition.from_dict(s) for s in data["scenes"]]
    music = MusicPromptDefinition.from_dict(data.get("music", {}))
    youtube = YouTubeSEO.from_dict(data.get("youtube", {}))
    return StoryBlueprint(
        id=data.get("id", "viral-story"),
        niche=data.get("niche", "mystery"),
        title=data["title"],
        hook=data.get("hook", scenes[0].narration_line if scenes else ""),
        target_duration=int(data.get("target_duration", 55)),
        voice_name=data.get("voice_name", "en-US-ChristopherNeural"),
        music=music,
        scenes=scenes,
        youtube=youtube,
    )
