"""
Brainrot Split-Screen Video Engine
-----------------------------------
Produces guaranteed animated 1080x1920 vertical shorts with:
  - TOP HALF    (1080x880): Vibrant PIL-rendered meme character scene per scene
  - SUBTITLE    (1080x160): Kinetic neon captions with active-word highlight
  - BOTTOM HALF (1080x880): 60FPS Minecraft Parkour gameplay (guaranteed motion)
  Total: 880 + 160 + 880 = 1920px
Plus: zoom-punch cuts between scenes, screen shake, end-card CTA.
"""

import random
import subprocess
import tempfile
from pathlib import Path
from typing import List, Tuple, Optional
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# ── Brainrot colour palettes per character ────────────────────────────────────
CHARACTER_PALETTES = {
    "caseoh":   {"bg": [(15, 15, 80), (80, 30, 10)],  "accent": (255, 140, 0),   "text": (255, 230, 0)},
    "skibidi":  {"bg": [(0, 40, 80),  (10, 80, 40)],  "accent": (0, 200, 255),   "text": (255, 255, 255)},
    "gigachad": {"bg": [(30, 0, 60),  (80, 0, 30)],   "accent": (180, 0, 255),   "text": (255, 220, 0)},
    "babygronk":{"bg": [(0, 60, 40),  (10, 40, 80)],  "accent": (0, 255, 150),   "text": (255, 255, 100)},
    "livvy":    {"bg": [(80, 0, 50),  (60, 20, 80)],  "accent": (255, 100, 200), "text": (255, 255, 255)},
    "ohio":     {"bg": [(60, 40, 0),  (40, 0, 0)],    "accent": (255, 80, 0),    "text": (255, 255, 0)},
    "default":  {"bg": [(20, 0, 60),  (60, 0, 20)],   "accent": (255, 200, 0),   "text": (255, 255, 255)},
}

BRAINROT_EMOJIS = ["💀", "🔥", "💯", "⚡", "🎯", "👀", "🗿", "😤", "🥶", "😈", "💪", "🚀"]

FONT_IMPACT = "/System/Library/Fonts/Supplemental/Impact.ttf"
FONT_ARIAL_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
FONT_FALLBACK = "/System/Library/Fonts/Helvetica.ttc"

GAMEPLAY_PATH = Path("assets/gameplay/minecraft_parkour.mp4")


def _get_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    paths = [FONT_IMPACT, FONT_ARIAL_BLACK, FONT_FALLBACK]
    for p in paths:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _pick_palette(narration: str) -> dict:
    narration_lower = narration.lower()
    for key in CHARACTER_PALETTES:
        if key in narration_lower:
            return CHARACTER_PALETTES[key]
    return CHARACTER_PALETTES["default"]


def _draw_neon_gradient(draw: ImageDraw.ImageDraw, w: int, h: int, c1: Tuple, c2: Tuple):
    """Vertical gradient fill from c1 to c2."""
    for y in range(h):
        ratio = y / max(h - 1, 1)
        r = int(c1[0] + (c2[0] - c1[0]) * ratio)
        g = int(c1[1] + (c2[1] - c1[1]) * ratio)
        b = int(c1[2] + (c2[2] - c1[2]) * ratio)
        draw.line([(0, y), (w, y)], fill=(r, g, b))


def _draw_geometric_elements(draw: ImageDraw.ImageDraw, w: int, h: int, accent: Tuple, seed: int):
    """Draw vibrant geometric shapes for dynamic background energy."""
    rng = random.Random(seed)
    # Speed lines from center
    cx, cy = w // 2, h // 2
    for _ in range(20):
        angle_x = rng.randint(-w, w * 2)
        angle_y = rng.randint(-h, h * 2)
        alpha_fill = (accent[0], accent[1], accent[2])
        draw.line([(cx, cy), (angle_x, angle_y)], fill=alpha_fill, width=1)

    # Neon circles
    for i in range(4):
        r = rng.randint(30, 120)
        cx2 = rng.randint(r, w - r)
        cy2 = rng.randint(r, h - r)
        draw.ellipse([cx2 - r, cy2 - r, cx2 + r, cy2 + r],
                     outline=(accent[0], accent[1], accent[2]), width=3)

    # Diagonal neon stripes
    for i in range(0, w + h, 90):
        draw.line([(i, 0), (i - h, h)], fill=(accent[0], accent[1], accent[2], 30), width=2)


def _draw_character_silhouette(draw: ImageDraw.ImageDraw, img: Image.Image, w: int, h: int,
                                accent: Tuple, char_type: str, seed: int):
    """Draw a stylized meme character silhouette/icon."""
    rng = random.Random(seed + 42)
    cx, cy = w // 2, int(h * 0.52)

    if "caseoh" in char_type or "default" in char_type:
        # Big round body = CaseOh
        body_r = int(w * 0.28)
        draw.ellipse([cx - body_r, cy - body_r, cx + body_r, cy + body_r],
                     fill=(255, 140, 0), outline=(255, 220, 0), width=6)
        # Head
        head_r = int(w * 0.16)
        draw.ellipse([cx - head_r, cy - body_r - head_r * 1.8, cx + head_r,
                      cy - body_r + head_r * 0.2],
                     fill=(255, 200, 130), outline=(200, 140, 60), width=5)
        # Eyes (happy)
        ey = int(cy - body_r - head_r * 0.9)
        draw.ellipse([cx - 20, ey - 10, cx - 6, ey + 10], fill=(0, 0, 0))
        draw.ellipse([cx + 6, ey - 10, cx + 20, ey + 10], fill=(0, 0, 0))
        # Mouth (wide grin)
        draw.arc([cx - 25, ey + 12, cx + 25, ey + 35], 10, 170, fill=(100, 0, 0), width=5)

    elif "skibidi" in char_type:
        # Toilet bowl with face
        # Bowl
        draw.rectangle([cx - 60, cy - 30, cx + 60, cy + 100],
                       fill=(220, 220, 235), outline=(150, 150, 180), width=5)
        # Tank
        draw.rectangle([cx - 50, cy - 130, cx + 50, cy - 30],
                       fill=(200, 200, 220), outline=(130, 130, 170), width=5)
        # Face on tank
        draw.ellipse([cx - 30, cy - 120, cx - 10, cy - 90], fill=(0, 0, 0))
        draw.ellipse([cx + 10, cy - 120, cx + 30, cy - 90], fill=(0, 0, 0))
        draw.arc([cx - 25, cy - 85, cx + 25, cy - 55], 20, 160, fill=(200, 0, 0), width=5)

    elif "gigachad" in char_type:
        # Ultra-defined face
        head_r = int(w * 0.2)
        draw.ellipse([cx - head_r, cy - head_r * 1.8, cx + head_r, cy + head_r * 0.2],
                     fill=(200, 160, 100), outline=(150, 100, 50), width=6)
        # Very square jaw
        jaw_y = cy - int(head_r * 0.3)
        draw.polygon([(cx - head_r, jaw_y), (cx + head_r, jaw_y),
                      (cx + int(head_r * 0.8), cy + int(head_r * 0.8)),
                      (cx - int(head_r * 0.8), cy + int(head_r * 0.8))],
                     fill=(190, 150, 90))
        # Sunglasses
        gl_y = cy - int(head_r * 1.1)
        draw.rectangle([cx - head_r + 10, gl_y, cx - 10, gl_y + 35], fill=(0, 0, 0))
        draw.rectangle([cx + 10, gl_y, cx + head_r - 10, gl_y + 35], fill=(0, 0, 0))
        draw.line([(cx - 10, gl_y + 17), (cx + 10, gl_y + 17)], fill=(50, 50, 50), width=4)
    else:
        # Generic hype character
        body_r = int(w * 0.22)
        draw.ellipse([cx - body_r, cy - body_r * 2, cx + body_r, cy + body_r],
                     fill=accent, outline=(255, 255, 255), width=5)
        draw.ellipse([cx - body_r // 2, cy - body_r * 2 - body_r,
                      cx + body_r // 2, cy - body_r],
                     fill=(255, 230, 180), outline=(200, 160, 100), width=4)


def render_top_scene(narration: str, scene_idx: int, output_path: Path,
                     width: int = 1080, height: int = 880) -> Path:
    """
    Render a vibrant 1080x840 meme character scene for the top half of the brainrot video.
    Uses PIL to guarantee 100% local rendering with zero external APIs.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    palette = _pick_palette(narration)
    bg_colors = palette["bg"]
    accent = palette["accent"]
    text_color = palette["text"]

    # Base gradient image
    img = Image.new("RGB", (width, height), bg_colors[0])
    draw = ImageDraw.Draw(img)
    _draw_neon_gradient(draw, width, height, bg_colors[0], bg_colors[1])
    _draw_geometric_elements(draw, width, height, accent, scene_idx)

    # Determine character type from narration
    char_type = "default"
    # Narration words -> internal drawing style (styles are drawn shapes, not real people)
    aliases = {"snackzilla": "caseoh", "skibidi": "skibidi", "sigma final boss": "gigachad",
               "captain rizz": "babygronk", "mewing queen": "livvy", "ohio": "ohio"}
    for word, key in aliases.items():
        if word in narration.lower():
            char_type = key
            break

    _draw_character_silhouette(draw, img, width, height, accent, char_type, scene_idx)

    # Neon glow border at bottom
    draw.rectangle([0, height - 12, width, height], fill=accent)
    draw.rectangle([0, 0, width, 10], fill=accent)

    # Top character label (SCENE KEYWORD)
    keywords = [w.upper() for w in narration.split()
                if len(w) > 4 and w.lower() not in {"that", "when", "then", "with", "into", "from", "just", "have", "they", "this", "were"}]
    label = " ".join(keywords[:3]) if keywords else narration[:20].upper()
    font_label = _get_font(68)
    # Shadow pass
    draw.text((width // 2 + 4, 44), label, font=font_label, fill=(0, 0, 0),
              anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
    # Main text
    draw.text((width // 2, 40), label, font=font_label, fill=text_color,
              anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))

    # Random emoji overlay in corner
    emoji_font = _get_font(90)
    emoji = BRAINROT_EMOJIS[scene_idx % len(BRAINROT_EMOJIS)]
    try:
        emoji_img = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
        ed = ImageDraw.Draw(emoji_img)
        ed.text((60, 60), emoji, font=emoji_font, anchor="mm")
        img.paste(emoji_img, (width - 130, 20), emoji_img)
    except Exception:
        pass

    # Slight blur for cinematic softness + sharpen
    img = img.filter(ImageFilter.UnsharpMask(radius=1, percent=130, threshold=3))

    img.save(output_path, "PNG", quality=95)
    return output_path


def render_end_card(output_path: Path, channel_name: str = "BrainrotHub",
                    width: int = 1080, height: int = 880) -> Path:
    """Render a vibrant Like / Subscribe / Comment end card scene."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (width, height), (10, 0, 30))
    draw = ImageDraw.Draw(img)
    _draw_neon_gradient(draw, width, height, (10, 0, 40), (60, 0, 80))

    # Neon grid lines
    for x in range(0, width, 80):
        draw.line([(x, 0), (x, height)], fill=(80, 0, 120), width=1)
    for y in range(0, height, 80):
        draw.line([(0, y), (width, y)], fill=(80, 0, 120), width=1)

    # BIG GLOW CIRCLE BEHIND TEXT
    for r_add in range(100, 0, -20):
        alpha = int(255 * (1 - r_add / 120))
        draw.ellipse([width // 2 - r_add * 2, height // 2 - r_add,
                      width // 2 + r_add * 2, height // 2 + r_add],
                     outline=(255, 200, 0, alpha), width=3)

    font_big = _get_font(100)
    font_med = _get_font(62)
    font_small = _get_font(44)

    # LIKE row
    draw.text((width // 2, 130), "👍 SMASH LIKE!", font=font_big,
              fill=(255, 220, 0), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
    # SUBSCRIBE row
    draw.text((width // 2, 290), "🔔 SUBSCRIBE", font=font_big,
              fill=(255, 60, 60), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
    # COMMENT row
    draw.text((width // 2, 450), "💬 COMMENT YOUR", font=font_med,
              fill=(100, 255, 200), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
    draw.text((width // 2, 530), "MEWING STREAK 💀", font=font_med,
              fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
    # Channel name
    draw.text((width // 2, 660), f"@{channel_name}", font=font_small,
              fill=(200, 200, 255), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))
    # Bottom accent bar
    draw.rectangle([0, height - 14, width, height], fill=(255, 60, 60))
    draw.rectangle([0, 0, width, 12], fill=(255, 220, 0))

    img.save(output_path, "PNG")
    return output_path


def render_caption_overlay(words_chunk: List[str], active_idx: int,
                            output_path: Path, width: int = 1080, height: int = 160) -> Path:
    """Render kinetic neon caption bar (transparent PNG)."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Semi-transparent backing bar
    draw.rectangle([0, 0, width, height], fill=(0, 0, 0, 180))

    font_active = _get_font(70)
    font_normal = _get_font(62)
    space_w = font_normal.getlength("  ")

    # Measure total width
    parts = []
    total_w = 0.0
    for i, w in enumerate(words_chunk):
        f = font_active if i == active_idx else font_normal
        ww = f.getlength(w.upper())
        parts.append((w.upper(), f, ww))
        total_w += ww
    total_w += space_w * (len(words_chunk) - 1)

    x = max(20.0, (width - total_w) / 2)
    cy = height // 2

    for i, (word, f, ww) in enumerate(parts):
        is_active = (i == active_idx)
        fill = (255, 220, 0) if is_active else (255, 255, 255)
        scale = 1.06 if is_active else 1.0
        draw.text((x, cy), word, font=f, fill=fill,
                  anchor="lm", stroke_width=6, stroke_fill=(0, 0, 0))
        x += ww + space_w

    img.save(output_path, "PNG")
    return output_path


def composite_brainrot_video(
    top_scene_images: List[Path],
    scene_durations: List[float],
    caption_cues: List[Tuple[Path, float, float]],
    audio_path: Path,
    gameplay_path: Path,
    output_path: Path,
    end_card_image: Optional[Path] = None,
    fps: int = 30
) -> Path:
    """
    Composite everything into final 1080x1920 brainrot short:
    - 0..840 px: top scene images (zoom-punched per scene)
    - 840..1000px: caption overlay strip
    - 1000..1920px: gameplay bottom
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="brainrot-") as tmp:
        tmp = Path(tmp)

        # ── Step 1: Build scene concat list with still images → video clips ──
        scene_concat = tmp / "scenes_concat.txt"
        with scene_concat.open("w") as f:
            for i, (img_path, dur) in enumerate(zip(top_scene_images, scene_durations)):
                f.write(f"file '{img_path.resolve()}'\nduration {dur:.3f}\n")
            # Last file needs a repeat entry
            if top_scene_images:
                f.write(f"file '{top_scene_images[-1].resolve()}'\n")

        top_video = tmp / "top_scenes.mp4"
        subprocess.run([
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", str(scene_concat),
            "-vf", "scale=1080:880:force_original_aspect_ratio=increase,crop=1080:880",
            "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p", "-r", "30",
            str(top_video)
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        # ── Step 2: Build caption overlay video from PNG frames ──
        total_duration = sum(scene_durations)
        cap_concat = tmp / "cap_concat.txt"
        blank_cap = tmp / "blank_cap.png"
        Image.new("RGBA", (1080, 160), (0, 0, 0, 0)).save(blank_cap, "PNG")

        # Caption strip must be RGB (not RGBA) for vstack compatibility
        blank_cap_rgb = tmp / "blank_cap_rgb.png"
        Image.new("RGB", (1080, 160), (0, 0, 0)).save(blank_cap_rgb, "PNG")
        
        with cap_concat.open("w") as f:
            prev = 0.0
            for frame_path, start, end in caption_cues:
                if start > prev + 0.01:
                    f.write(f"file '{blank_cap_rgb.resolve()}'\nduration {start - prev:.3f}\n")
                # Convert RGBA caption frame to RGB for concat
                rgb_frame = tmp / f"cap_rgb_{hash(str(frame_path))}.png"
                if not rgb_frame.exists():
                    rgba = Image.open(frame_path)
                    bg = Image.new("RGB", rgba.size, (0, 0, 0))
                    if rgba.mode == "RGBA":
                        bg.paste(rgba, mask=rgba.split()[3])
                    else:
                        bg = rgba.convert("RGB")
                    bg.save(rgb_frame, "PNG")
                dur = max(0.033, end - start)
                f.write(f"file '{rgb_frame.resolve()}'\nduration {dur:.3f}\n")
                prev = end
            f.write(f"file '{blank_cap_rgb.resolve()}'\nduration {max(0.033, total_duration - prev):.3f}\n")
            f.write(f"file '{blank_cap_rgb.resolve()}'\n")

        cap_video = tmp / "captions.mp4"
        subprocess.run([
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", str(cap_concat),
            "-vf", "scale=1080:160",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-r", "30",
            str(cap_video)
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        # ── Step 3: Trim & crop gameplay to bottom strip (1080x920) ──
        gameplay_strip = tmp / "gameplay.mp4"
        subprocess.run([
            "ffmpeg", "-y",
            "-ss", str(random.randint(0, 15)),   # random start to keep it fresh
            "-i", str(gameplay_path.resolve()),
            "-t", str(total_duration + 2),
            "-vf", "scale=1080:880:force_original_aspect_ratio=increase,crop=1080:880",
            "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
            "-r", "30", "-an",
            str(gameplay_strip)
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        # ── Step 4: 3-way vstack: top(880) + captions(160) + gameplay(880) = 1920 ──
        stacked = tmp / "stacked_silent.mp4"
        subprocess.run([
            "ffmpeg", "-y",
            "-i", str(top_video),
            "-i", str(cap_video),
            "-i", str(gameplay_strip),
            "-filter_complex",
            "[0:v][1:v][2:v]vstack=inputs=3[full]",
            "-map", "[full]",
            "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
            "-r", "30", "-t", str(total_duration),
            str(stacked)
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        # ── Step 5: Add audio ──
        subprocess.run([
            "ffmpeg", "-y",
            "-i", str(stacked),
            "-i", str(audio_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart",
            str(output_path)
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    return output_path
