"""Kinetic animated subtitles generator (.ass format) for YouTube Shorts."""

from pathlib import Path
from typing import List
from src.generators.voice import WordTimestamp


def _format_time(seconds: float) -> str:
    """Format seconds into ASS timestamp: H:MM:SS.cs"""
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    centis = int(round((seconds - int(seconds)) * 100))
    if centis == 100:
        centis = 99
    return f"{hrs}:{mins:02d}:{secs:02d}.{centis:02d}"


ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Impact,75,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,2,0,1,6,3,2,60,60,480,1
Style: Highlight,Impact,78,&H0000E5FF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,105,105,2,0,1,7,4,2,60,60,480,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def generate_kinetic_subtitles(
    words: List[WordTimestamp],
    output_ass: Path,
    chunk_size: int = 4
) -> Path:
    """
    Generate an ASS subtitle file that groups words into short 3-5 word chunks
    and highlights the currently spoken word with a vibrant color and pop.
    """
    output_ass.parent.mkdir(parents=True, exist_ok=True)
    events: List[str] = []

    if not words:
        output_ass.write_text(ASS_HEADER, encoding="utf-8")
        return output_ass

    # Break words into chunks of `chunk_size`
    for i in range(0, len(words), chunk_size):
        chunk = words[i:i + chunk_size]
        # For each word in the chunk, create a sub-event where that word is highlighted
        for target_idx, active_word in enumerate(chunk):
            start_str = _format_time(active_word.start)
            end_str = _format_time(active_word.end)
            
            # Format text: words before active, active word (with yellow/cyan color override & pop), words after
            formatted_words = []
            for idx, w in enumerate(chunk):
                word_clean = w.word.upper().strip()
                if idx == target_idx:
                    # Highlight color (Yellow in ASS BGR is &H0000FFFF&) with slightly enlarged font
                    formatted_words.append(r"{\c&H001BFB&\fscx112\fscy112}" + word_clean + r"{\r}")
                else:
                    formatted_words.append(r"{\c&H00FFFFFF&}" + word_clean)
            
            dialogue_line = " ".join(formatted_words)
            events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{dialogue_line}")

    content = ASS_HEADER + "\n".join(events) + "\n"
    output_ass.write_text(content, encoding="utf-8")
    return output_ass
