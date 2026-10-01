"""AI Voice generation module with word-level subtitle alignment."""

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import List, Dict, Any, Tuple
import edge_tts


@dataclass
class WordTimestamp:
    word: str
    start: float  # seconds
    end: float    # seconds

    def to_dict(self) -> Dict[str, Any]:
        return {"word": self.word, "start": round(self.start, 3), "end": round(self.end, 3)}


@dataclass
class VoiceResult:
    audio_path: Path
    total_duration: float
    words: List[WordTimestamp]
    scene_timings: List[Tuple[float, float]]  # (start_time, end_time) for each scene


async def _generate_voice_edge(
    text: str,
    output_audio: Path,
    voice: str = "en-US-ChristopherNeural",
    rate: str = "+0%",
    pitch: str = "+0Hz"
) -> List[WordTimestamp]:
    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        pitch=pitch,
        boundary="WordBoundary"
    )
    words: List[WordTimestamp] = []
    
    with output_audio.open("wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                # offset and duration in 100ns units (ticks)
                start_sec = chunk["offset"] / 10_000_000
                duration_sec = chunk["duration"] / 10_000_000
                words.append(WordTimestamp(
                    word=chunk["text"],
                    start=start_sec,
                    end=start_sec + duration_sec
                ))
    return words


def generate_voiceover(
    blueprint,
    output_audio: Path,
    voice: str = "en-US-ChristopherNeural"
) -> VoiceResult:
    """Generate audio and word timestamps for the full script in the StoryBlueprint."""
    output_audio.parent.mkdir(parents=True, exist_ok=True)
    full_text = " ".join(s.narration_line.strip() for s in blueprint.scenes)
    
    words = asyncio.run(_generate_voice_edge(full_text, output_audio, voice=voice))
    
    # Calculate scene timings by matching scene narration words
    scene_timings: List[Tuple[float, float]] = []
    word_idx = 0
    total_words = len(words)
    
    current_time = 0.0
    for scene in blueprint.scenes:
        scene_words_count = len(scene.narration_line.split())
        start_t = words[word_idx].start if word_idx < total_words else current_time
        target_end_idx = min(word_idx + scene_words_count - 1, total_words - 1)
        end_t = words[target_end_idx].end if target_end_idx >= 0 and target_end_idx < total_words else start_t + scene.estimated_duration
        
        # Ensure non-zero positive duration
        if end_t <= start_t:
            end_t = start_t + scene.estimated_duration
            
        scene_timings.append((start_t, end_t))
        word_idx += scene_words_count
        current_time = end_t
        
    total_duration = words[-1].end if words else sum(s.estimated_duration for s in blueprint.scenes)
    return VoiceResult(
        audio_path=output_audio,
        total_duration=total_duration,
        words=words,
        scene_timings=scene_timings
    )
