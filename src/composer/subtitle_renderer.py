"""Render viral kinetic animated captions as transparent PNG overlays with Pillow."""

from pathlib import Path
from typing import List, Tuple
from PIL import Image, ImageDraw, ImageFont
from src.generators.voice import WordTimestamp


def _get_font(size: int = 68) -> ImageFont.FreeTypeFont:
    """Load a clean, punchy font available on the system."""
    system_fonts = [
        "/System/Library/Fonts/Supplemental/Impact.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf"
    ]
    for path in system_fonts:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def render_caption_frame(
    chunk_words: List[str],
    active_idx: int,
    output_path: Path,
    width: int = 1080,
    height: int = 1920
) -> Path:
    """
    Render a single transparent 1080x1920 PNG frame containing the chunk words,
    with the active word enlarged and highlighted in bright yellow/amber with thick black outline.
    """
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    font_regular = _get_font(68)
    font_active = _get_font(74)

    # Compute bounding boxes to center text horizontally
    # Word measurements:
    measurements = []
    total_text_width = 0
    space_width = font_regular.getlength(" ")

    for idx, word in enumerate(chunk_words):
        f = font_active if idx == active_idx else font_regular
        w = f.getlength(word)
        measurements.append((word, f, w))
        total_text_width += w
    total_text_width += space_width * (len(chunk_words) - 1)

    # Center horizontally, place at lower-middle safe zone (y = 1380)
    current_x = max(40.0, (width - total_text_width) / 2.0)
    base_y = 1380

    for idx, (word, f, w) in enumerate(measurements):
        is_active = (idx == active_idx)
        text_color = (255, 220, 0, 255) if is_active else (255, 255, 255, 255)
        stroke_color = (0, 0, 0, 255)
        stroke_width = 7 if is_active else 5
        y_offset = -4 if is_active else 0

        # Draw text with stroke outline
        draw.text(
            (current_x, base_y + y_offset),
            word,
            font=f,
            fill=text_color,
            stroke_width=stroke_width,
            stroke_fill=stroke_color
        )
        current_x += w + space_width

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, "PNG")
    return output_path


def generate_subtitle_cues(
    words: List[WordTimestamp],
    frames_dir: Path,
    chunk_size: int = 4
) -> List[Tuple[Path, float, float]]:
    """
    Generate all transparent PNG caption frames and their active time ranges:
    returns [(frame_path, start_time, end_time), ...]
    """
    frames_dir.mkdir(parents=True, exist_ok=True)
    cues: List[Tuple[Path, float, float]] = []

    if not words:
        return cues

    frame_counter = 0
    for i in range(0, len(words), chunk_size):
        chunk = words[i:i + chunk_size]
        chunk_texts = [w.word.upper().strip() for w in chunk]

        for target_idx, active_word in enumerate(chunk):
            frame_path = frames_dir / f"caption_{frame_counter:04d}.png"
            render_caption_frame(chunk_texts, target_idx, frame_path)
            cues.append((frame_path, active_word.start, active_word.end))
            frame_counter += 1

    return cues
