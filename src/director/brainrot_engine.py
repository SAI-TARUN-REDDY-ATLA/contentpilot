"""Brainrot Director Engine: Generates viral Skibidi, Snackzilla, the Sigma Final Boss, and Meme Lore shorts."""

import copy
import json
import os
import re
import urllib.request
from typing import Optional, Dict, Any
from .schemas import StoryBlueprint, SceneDefinition, MusicPromptDefinition, YouTubeSEO


BRAINROT_SYSTEM_PROMPT = """You are an elite Brainrot YouTube Shorts Director who creates viral 30-45 second animated meme stories with millions of views.
Your target audience loves chaotic Gen-Z and Gen-Alpha brainrot lore (Skibidi Toilet, Snackzilla, the Sigma Final Boss, Captain Rizz, the Mewing Queen, the Streamer King, Fanum Tax, Grimace Shake, Mewing, Looksmaxxing, Ohio, Italian Brainrot).

HARD RULE: NEVER name, depict, voice or impersonate a real person (streamers, athletes, celebrities, influencers, politicians) or any real child. Use original characters or fictional meme creatures only.

RETENTION RULES FOR BRAINROT SHORTS:
1. THE HOOK (0s - 3s):
   - Loud, absurd, impossible claim or clash of two meme titans.
   - Example: "Snackzilla just broke into the Skibidi Toilet bunker looking for a midnight snack, but what he found was terrifying."
2. THE ESCALATION (4s - 25s):
   - Rapid-fire chaotic dialogue packed with brainrot slang (rizz, gyatt, fanum tax, mogging, mewing, sigma, ohio).
   - Total narration: 80 to 110 words (fast pacing, ~35-40 seconds).
3. THE TWIST (26s - 32s):
   - The unexpected absurdity or ultimate mogging moment.
4. MANDATORY ENDING CTA (33s - 38s):
   - The script MUST end with a chaotic Brainrot Like/Subscribe/Comment call to action!
   - Example: "Drop a like, subscribe, and comment your mewing streak right now, or Snackzilla will eat your Wi-Fi router tonight! 💀"
5. SCENE BREAKDOWN (5 to 7 scenes, each 4-6 seconds):
   - Each scene must have:
     * narration_line: spoken words.
     * character_visual: specific 3D vibrant meme character description for the top half (e.g. "3D Pixar style Snackzilla in orange hoodie screaming at refrigerator, vibrant colorful lighting").
     * sfx_cue: vine_boom, metal_pipe, bruh, huh, or what_the_hell.
"""

BRAINROT_JSON_SCHEMA = """
Respond ONLY with valid JSON:
{
  "id": "slug-name",
  "niche": "brainrot",
  "title": "Short Brainrot Title",
  "hook": "The opening 1-sentence hook",
  "target_duration": 35,
  "voice_name": "en-US-ChristopherNeural",
  "music": {
    "genre": "brazilian phonk meme beat",
    "mood": "hyperactive, bass boosted, chaotic",
    "tempo_bpm": 130,
    "prompt": "Aggressive Brazilian phonk bass boost meme beat with cowbells, 130 BPM"
  },
  "scenes": [
    {
      "scene_index": 1,
      "narration_line": "...",
      "visual_prompt": "3D vibrant cartoon render of Skibidi Toilet singing in Ohio, high saturation, 8k Pixar style",
      "camera_motion": "fast zoom punch",
      "estimated_duration": 5.0,
      "sfx_cue": "vine_boom"
    }
  ],
  "youtube": {
    "title": "Viral Clickbait Title with Emojis 💀 #shorts",
    "description": "Like and subscribe or you get sent to Ohio! 😂👇\\n\\n#shorts #brainrot #skibidi #snackzilla #memes #fyp #viral #sigma #rizz",
    "tags": ["brainrot", "skibidi", "snackzilla", "memes", "shorts", "sigma", "rizz", "ohio", "fyp"],
    "category_id": "23"
  }
}
"""


FALLBACK_BRAINROT_STORIES = [
    {
        "id": "snackzilla-vs-skibidi",
        "niche": "brainrot",
        "title": "Snackzilla vs The Final Skibidi Boss",
        "hook": "Snackzilla just broke into the Skibidi Toilet headquarters because he heard they had an unlimited buffet.",
        "target_duration": 36,
        "voice_name": "en-US-ChristopherNeural",
        "music": {
            "genre": "brazilian phonk",
            "mood": "hyperactive bass boost",
            "tempo_bpm": 135,
            "prompt": "Aggressive Brazilian phonk beat with heavy 808 bass and meme energy, 135 BPM"
        },
        "scenes": [
            {
                "scene_index": 1,
                "narration_line": "Snackzilla just broke into the Skibidi Toilet headquarters because he heard they had an unlimited buffet.",
                "visual_prompt": "3D cartoon Snackzilla wearing giant orange hoodie smashing through brick wall of futuristic glowing laboratory, vibrant colors, 8k Pixar style",
                "camera_motion": "fast zoom punch",
                "estimated_duration": 5.2,
                "sfx_cue": "vine_boom"
            },
            {
                "scene_index": 2,
                "narration_line": "The Skibidi King tried to hit him with the ultimate Ohio laser, but Snackzilla's gravitational pull absorbed it instantly.",
                "visual_prompt": "Giant golden Skibidi toilet with glowing red laser eyes shooting energy beam at huge smiling streamer character, electric sparks, 3D render",
                "camera_motion": "camera shake",
                "estimated_duration": 5.5,
                "sfx_cue": "laser_boom"
            },
            {
                "scene_index": 3,
                "narration_line": "Then Captain Rizz showed up to rizz up the camera crew, while the Mewing Queen was doing a mewing streak in the corner.",
                "visual_prompt": "Funny 3D stylized Captain Rizz flexing with golden chain next to the Mewing Queen mewing with jawline pointer finger, vibrant neon background",
                "camera_motion": "pan right",
                "estimated_duration": 5.8,
                "sfx_cue": "huh_sound"
            },
            {
                "scene_index": 4,
                "narration_line": "That's when the Sigma Final Boss entered the room and hit everyone with a level ten sigma mogging stare.",
                "visual_prompt": "Chiseled 3D the Sigma Final Boss in black suit with glowing sunglasses staring intensely, sharp jawline, cinematic gold lighting",
                "camera_motion": "slow push in",
                "estimated_duration": 5.0,
                "sfx_cue": "vine_boom"
            },
            {
                "scene_index": 5,
                "narration_line": "Snackzilla ate the entire building in one bite and asked where the dessert was.",
                "visual_prompt": "Hilarious giant cartoon character taking a massive bite out of a skyscraper like a chocolate bar, funny crumbs, 3D animated",
                "camera_motion": "zoom out",
                "estimated_duration": 4.5,
                "sfx_cue": "metal_pipe"
            },
            {
                "scene_index": 6,
                "narration_line": "Subscribe, like, and comment your mewing streak right now, or Snackzilla will eat your refrigerator tonight! 💀",
                "visual_prompt": "Funny Snackzilla looking directly at viewer holding giant fork and knife with glowing red eyes, glowing Subscribe button in neon",
                "camera_motion": "fast punch in",
                "estimated_duration": 5.5,
                "sfx_cue": "vine_boom"
            }
        ],
        "youtube": {
            "title": "Snackzilla Ate The Skibidi Toilet Boss?! 💀 #shorts",
            "description": "Like, subscribe, and comment your mewing streak or Snackzilla will raid your kitchen! 😂👇\n\n#shorts #brainrot #snackzilla #skibidi #sigma #mewing #memes #fyp #viral",
            "tags": ["shorts", "brainrot", "snackzilla", "skibidi", "sigma", "mewing", "memes", "fyp", "funny"],
            "category_id": "23"
        }
    }
]


def generate_brainrot_blueprint(
    topic: Optional[str] = None,
    api_key: Optional[str] = None
) -> StoryBlueprint:
    """Generate a chaotic viral Brainrot Short blueprint using Gemini or curated brainrot templates."""
    gemini_key = api_key or os.getenv("GEMINI_API_KEY")
    prompt_topic = topic or "Snackzilla vs Skibidi Toilet Rizzler showdown in Ohio"

    from src.insights import prompt_addendum
    prompt = (f"{BRAINROT_SYSTEM_PROMPT}{prompt_addendum()}\n\nTOPIC TO DIRECT:\nTopic: {prompt_topic}"
              f"\n\n{BRAINROT_JSON_SCHEMA}")

    if gemini_key:
        models = ["gemini-3.5-flash", "gemini-3.8-flash"]
        from src.director.gemini_retry import with_retries

        def call(m: str) -> Dict[str, Any]:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={gemini_key}"
            req_data = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.9, "responseMimeType": "application/json"}
            }
            req = urllib.request.Request(url, data=json.dumps(req_data).encode("utf-8"), headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read().decode("utf-8"))
            text = result["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip()))

        for m in models:
            try:
                return _dict_to_blueprint(with_retries(lambda: call(m), label=f"brainrot_engine/{m}"))
            except Exception as e:
                print(f"[brainrot_engine] Gemini ({m}) error: {e}, attempting fallback...")

    # Return high-converting fallback
    data = copy.deepcopy(FALLBACK_BRAINROT_STORIES[0])
    if topic:
        # Keep fallback titles ≤ 100 chars
        short_topic = topic[:60] if len(topic) > 60 else topic
        data["title"] = f"{short_topic.title()} #shorts"[:100]
        data["youtube"]["title"] = f"{short_topic.title()} Gone Wrong! 💀 #shorts"[:100]
    # Gemini outages should not cause the same fallback script/title to be
    # rejected forever. GitHub supplies a per-run key for scheduled jobs; the
    # suffix is visible as an episode marker and changes the narrated ending.
    variation_key = re.sub(r"[^a-zA-Z0-9-]", "", os.getenv("CONTENTPILOT_VARIATION_KEY", ""))
    variation_key = re.sub(r"^run-", "", variation_key)[-8:]
    if variation_key:
        label = f"Episode {variation_key}"
        data["title"] = f"{data['title'].replace(' #shorts', '')} — {label}"[:100]
        data["youtube"]["title"] = f"{data['youtube']['title'].replace(' #shorts', '')} — {label} #shorts"[:100]
        data["scenes"][-1]["narration_line"] = (
            data["scenes"][-1]["narration_line"].rstrip(" !?.")
            + f" This is {label}; comment what chaos happens next!"
        )
    return _dict_to_blueprint(data)


def _dict_to_blueprint(data: Dict[str, Any]) -> StoryBlueprint:
    scenes = [SceneDefinition.from_dict(s) for s in data["scenes"]]
    music = MusicPromptDefinition.from_dict(data.get("music", {}))
    youtube = YouTubeSEO.from_dict(data.get("youtube", {}))
    # Enforce YouTube's 100-char title limit at source
    raw_title = data["title"]
    if len(raw_title) > 100:
        raw_title = raw_title[:97].rstrip() + "..."
    if len(youtube.title) > 100:
        youtube = YouTubeSEO(
            title=youtube.title[:97].rstrip() + "...",
            description=youtube.description,
            tags=youtube.tags,
            category_id=youtube.category_id
        )
    return StoryBlueprint(
        id=data.get("id", "brainrot-viral"),
        niche="brainrot",
        title=raw_title,
        hook=data.get("hook", scenes[0].narration_line if scenes else ""),
        target_duration=int(data.get("target_duration", 35)),
        voice_name=data.get("voice_name", "en-US-ChristopherNeural"),
        music=music,
        scenes=scenes,
        youtube=youtube,
    )
