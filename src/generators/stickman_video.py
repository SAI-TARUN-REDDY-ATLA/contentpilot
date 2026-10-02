"""Procedural stick-figure animator: draws every frame with Pillow and pipes it to FFmpeg.

No video model, no downloaded art: the figure, props and captions are all drawn in code,
so it runs free in CI. Frames are drawn at 2x and halved for smooth (anti-aliased) lines.
"""

import math
from functools import lru_cache
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

from src.generators.voice import WordTimestamp

W, H, FPS, SS = 1080, 1920, 30, 2  # output size, frame rate, supersample factor
GROUND_Y = 1420
FIGURE_X = 420
PROP_POS = (810, 900)

ACCENT_RGB: Dict[str, Tuple[int, int, int]] = {
    "red": (235, 64, 52), "blue": (40, 120, 235), "gold": (240, 180, 20),
    "green": (40, 175, 90), "orange": (245, 130, 30), "purple": (140, 80, 220),
    "cyan": (20, 180, 210),
}
THEMES = {
    "light": {"bg": (250, 250, 248), "ink": (20, 20, 20), "muted": (215, 215, 210)},
    "dark": {"bg": (14, 14, 16), "ink": (245, 245, 245), "muted": (60, 60, 66)},
}

# Figure proportions at 1x
HEAD_R, TORSO, UPPER_ARM, FOREARM, THIGH, SHIN, LINE = 78, 320, 175, 165, 225, 215, 17


@dataclass
class Pose:
    """Absolute limb angles in radians, measured from straight down; +pi/2 points right."""
    lean: float = 0.0
    head_tilt: float = 0.0
    l_arm: float = -0.25
    l_fore: float = -0.15
    r_arm: float = 0.25
    r_fore: float = 0.15
    l_leg: float = -0.12
    l_shin: float = -0.12
    r_leg: float = 0.12
    r_shin: float = 0.12
    lift: float = 0.0  # pixels the hips rise (jumps, bounces)


def pose_for(action: str, t: float) -> Pose:
    """Pose of `action` at `t` seconds into its scene. Every action keeps moving."""
    s = math.sin
    if action == "walk":
        p = s(t * 6.0) * 0.45
        return Pose(lean=0.04, l_arm=p, l_fore=p + 0.3, r_arm=-p, r_fore=-p + 0.3,
                    l_leg=-p, l_shin=-p - max(0, s(t * 6.0)) * 0.5,
                    r_leg=p, r_shin=p - max(0, -s(t * 6.0)) * 0.5, lift=abs(s(t * 6.0)) * 8)
    if action == "run":
        p = s(t * 10.0) * 0.8
        return Pose(lean=0.22, l_arm=p, l_fore=p + 1.2, r_arm=-p, r_fore=-p + 1.2,
                    l_leg=-p, l_shin=-p - 0.6 - max(0, s(t * 10.0)) * 0.6,
                    r_leg=p, r_shin=p - 0.6 - max(0, -s(t * 10.0)) * 0.6, lift=abs(s(t * 10.0)) * 22)
    if action == "jump":
        phase = (t * 1.4) % 1.0
        air = max(0.0, s(phase * math.pi))
        crouch = 1.0 - air
        return Pose(l_arm=-0.4 - air * 2.4, l_fore=-0.4 - air * 2.6, r_arm=0.4 + air * 2.4,
                    r_fore=0.4 + air * 2.6, l_leg=-0.15 - crouch * 0.5, l_shin=-0.15 + crouch * 0.6,
                    r_leg=0.15 + crouch * 0.5, r_shin=0.15 - crouch * 0.6, lift=air * 170 - crouch * 30)
    if action == "point":
        bob = s(t * 4.0) * 0.06
        return Pose(lean=-0.05, head_tilt=0.12, l_arm=-0.3, l_fore=-0.1,
                    r_arm=1.5 + bob, r_fore=1.55 + bob, lift=abs(s(t * 2.0)) * 6)
    if action == "think":
        tap = s(t * 5.0) * 0.12
        return Pose(head_tilt=0.18 + s(t * 1.5) * 0.06, l_arm=0.6, l_fore=1.9,
                    r_arm=0.35, r_fore=3.0 + tap, l_leg=-0.08, r_leg=0.2, r_shin=0.05)
    if action == "wave":
        w = s(t * 9.0) * 0.45
        return Pose(head_tilt=-0.08, l_arm=-0.25, l_fore=-0.15, r_arm=2.4, r_fore=2.9 + w,
                    lift=abs(s(t * 3.0)) * 6)
    if action == "celebrate":
        b = abs(s(t * 5.0))
        return Pose(l_arm=-2.5 - b * 0.3, l_fore=-2.8, r_arm=2.5 + b * 0.3, r_fore=2.8,
                    l_leg=-0.25, l_shin=-0.1 + (1 - b) * 0.4, r_leg=0.25, r_shin=0.1 - (1 - b) * 0.4,
                    lift=b * 70)
    if action == "shrug":
        up = (s(t * 3.0) + 1) / 2
        return Pose(head_tilt=0.15 * s(t * 1.5), l_arm=-0.9 - up * 0.2, l_fore=-2.4 - up * 0.3,
                    r_arm=0.9 + up * 0.2, r_fore=2.4 + up * 0.3, lift=up * 10)
    if action == "facepalm":
        shake = s(t * 7.0) * 0.06
        return Pose(lean=0.1, head_tilt=0.3 + shake, l_arm=-0.2, l_fore=-0.1,
                    r_arm=0.5, r_fore=3.1 + shake)
    if action == "sad":
        sway = s(t * 1.6) * 0.05
        return Pose(lean=0.18, head_tilt=0.45 + sway, l_arm=-0.18 + sway, l_fore=-0.05,
                    r_arm=0.22 + sway, r_fore=0.0, l_leg=-0.08, r_leg=0.08)
    if action == "present":
        g = s(t * 3.5) * 0.15
        return Pose(head_tilt=0.1, l_arm=-0.8, l_fore=-1.6 + g, r_arm=1.1 + g, r_fore=1.9 + g,
                    lift=abs(s(t * 1.75)) * 8)
    # idle: breathing sway
    b = s(t * 2.0)
    return Pose(head_tilt=b * 0.04, l_arm=-0.22 - b * 0.03, r_arm=0.22 + b * 0.03, lift=b * 3)


def _vec(angle: float, length: float) -> Tuple[float, float]:
    return math.sin(angle) * length, math.cos(angle) * length


def _seg(d: ImageDraw.ImageDraw, a: Tuple[float, float], angle: float, length: float,
         ink, k: float) -> Tuple[float, float]:
    dx, dy = _vec(angle, length * k)
    b = (a[0] + dx, a[1] + dy)
    d.line([a, b], fill=ink, width=int(LINE * k))
    r = LINE * k / 2
    d.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=ink)  # round joints
    return b


def draw_figure(d: ImageDraw.ImageDraw, pose: Pose, x: float, ink, k: float = 1.0) -> None:
    hip = (x * k, (GROUND_Y - THIGH - SHIN - pose.lift) * k)
    r = LINE * k / 2
    d.ellipse([hip[0] - r, hip[1] - r, hip[0] + r, hip[1] + r], fill=ink)
    for leg, shin in ((pose.l_leg, pose.l_shin), (pose.r_leg, pose.r_shin)):
        _seg(d, _seg(d, hip, leg, THIGH, ink, k), shin, SHIN, ink, k)
    neck = _seg(d, hip, math.pi - pose.lean, TORSO, ink, k)  # +lean tilts right
    shoulder = (neck[0] - math.sin(pose.lean) * 18 * k, neck[1] + 18 * k)
    for arm, fore in ((pose.l_arm, pose.l_fore), (pose.r_arm, pose.r_fore)):
        _seg(d, _seg(d, shoulder, arm, UPPER_ARM, ink, k), fore, FOREARM, ink, k)
    hx, hy = _vec(math.pi - pose.lean - pose.head_tilt, (HEAD_R + 10) * k)
    c = (neck[0] + hx, neck[1] + hy)
    hr = HEAD_R * k
    d.ellipse([c[0] - hr, c[1] - hr, c[0] + hr, c[1] + hr], outline=ink, width=int(LINE * k))


@lru_cache(maxsize=64)
def _font(size: int) -> ImageFont.FreeTypeFont:
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                 "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                 "/System/Library/Fonts/Helvetica.ttc"):
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default(size)


def draw_prop(d: ImageDraw.ImageDraw, prop: str, t: float, ink, accent, k: float = 1.0) -> None:
    """Icon beside the figure; pops in over the first 0.3s, then floats."""
    if prop == "none":
        return
    pop = min(1.0, t / 0.3)
    scale = (1.0 + 0.25 * math.sin(pop * math.pi)) * pop * k
    if scale <= 0:
        return
    cx, cy = PROP_POS[0] * k, (PROP_POS[1] + math.sin(t * 2.2) * 18) * k
    u = 105 * scale  # icon half-size
    lw = max(1, int(LINE * scale))

    def box(rx, ry=None):
        ry = rx if ry is None else ry
        return [cx - rx, cy - ry, cx + rx, cy + ry]

    def glyph(ch: str, color):
        f = _font(max(8, int(150 * scale)))
        d.text((cx, cy), ch, font=f, fill=color, anchor="mm")

    if prop == "lightbulb":
        d.ellipse(box(u * 0.8), fill=accent, outline=ink, width=lw)
        d.rectangle([cx - u * 0.35, cy + u * 0.7, cx + u * 0.35, cy + u * 1.1], fill=ink)
        for i in range(8):  # rays
            a = i * math.pi / 4 + t
            d.line([(cx + math.cos(a) * u * 1.05, cy + math.sin(a) * u * 1.05),
                    (cx + math.cos(a) * u * 1.35, cy + math.sin(a) * u * 1.35)], fill=accent, width=lw)
    elif prop in ("question", "exclamation"):
        d.ellipse(box(u), fill=accent)
        glyph("?" if prop == "question" else "!", (255, 255, 255))
    elif prop == "money":
        d.ellipse(box(u), fill=accent, outline=ink, width=lw)
        glyph("$", (255, 255, 255))
    elif prop == "clock":
        d.ellipse(box(u), outline=ink, width=lw)
        for a, ln in ((t * 6.0, 0.75), (t * 0.5, 0.5)):
            d.line([(cx, cy), (cx + math.sin(a) * u * ln, cy - math.cos(a) * u * ln)], fill=accent, width=lw)
    elif prop == "heart":
        beat = 1 + 0.08 * math.sin(t * 8)
        r = u * 0.55 * beat
        d.ellipse([cx - 2 * r, cy - r * 1.2, cx, cy + r * 0.8], fill=accent)
        d.ellipse([cx, cy - r * 1.2, cx + 2 * r, cy + r * 0.8], fill=accent)
        d.polygon([(cx - 1.95 * r, cy), (cx + 1.95 * r, cy), (cx, cy + 2.1 * r)], fill=accent)
    elif prop in ("chart_up", "chart_down"):
        d.line([(cx - u, cy - u), (cx - u, cy + u), (cx + u, cy + u)], fill=ink, width=lw)
        heights = [0.4, 0.7, 1.1, 1.6] if prop == "chart_up" else [1.6, 1.1, 0.7, 0.4]
        bw = u * 0.35
        for i, h in enumerate(heights):
            x0 = cx - u + bw * 0.4 + i * bw * 1.25
            top = cy + u - h * u * min(1.0, t / 0.8)
            if top < cy + u - lw / 2:
                d.rectangle([x0, top, x0 + bw, cy + u - lw / 2], fill=accent)
    elif prop == "phone":
        d.rounded_rectangle(box(u * 0.55, u), radius=int(u * 0.18), outline=ink, width=lw, fill=accent)
        d.rectangle(box(u * 0.38, u * 0.72), fill=(255, 255, 255))
    elif prop == "book":
        d.polygon([(cx, cy - u * 0.6), (cx - u, cy - u * 0.8), (cx - u, cy + u * 0.6), (cx, cy + u * 0.8)],
                  fill=accent, outline=ink)
        d.polygon([(cx, cy - u * 0.6), (cx + u, cy - u * 0.8), (cx + u, cy + u * 0.6), (cx, cy + u * 0.8)],
                  fill=accent, outline=ink)
        d.line([(cx, cy - u * 0.6), (cx, cy + u * 0.8)], fill=ink, width=lw)
    elif prop == "globe":
        d.ellipse(box(u), fill=accent, outline=ink, width=lw)
        rx = abs(math.cos(t * 1.5)) * u
        d.ellipse(box(max(1, rx), u), outline=ink, width=max(1, lw // 2))
        d.line([(cx - u, cy), (cx + u, cy)], fill=ink, width=max(1, lw // 2))


def caption_chunks(words: Sequence[WordTimestamp], size: int = 3) -> List[List[WordTimestamp]]:
    return [list(words[i:i + size]) for i in range(0, len(words), size)]


def draw_caption(d: ImageDraw.ImageDraw, chunks: List[List[WordTimestamp]], t: float,
                 ink, accent, font) -> None:
    """Three words at a time below the ground; the spoken word is enlarged in the accent colour."""
    chunk = next((c for c in chunks if c[0].start <= t < (c[-1].end + 0.25)), None)
    if not chunk:
        return
    texts = [w.word.upper().strip(" ,.") for w in chunk]
    widths = [font.getlength(x) for x in texts]
    gap = font.getlength(" ")
    span = sum(widths) + gap * (len(texts) - 1)
    if span > W - 100:  # shrink long chunks to fit the frame
        font = _font(max(28, int(font.size * (W - 100) / span)))
        widths = [font.getlength(x) for x in texts]
        gap = font.getlength(" ")
    x = (W - sum(widths) - gap * (len(texts) - 1)) / 2
    for w, text, wd in zip(chunk, texts, widths):
        active = w.start <= t < w.end + 0.05
        d.text((x, 1600), text, font=font, fill=accent if active else ink, anchor="ls",
               stroke_width=3 if active else 0, stroke_fill=ink)
        x += wd + gap


def scene_at(t: float, starts: Sequence[float]) -> int:
    idx = 0
    for i, s in enumerate(starts):
        if t >= s:
            idx = i
    return idx


def render_stickman_video(
    scenes: Sequence,  # StickmanScene-like: .action .prop .accent
    scene_timings: Sequence[Tuple[float, float]],
    words: Sequence[WordTimestamp],
    audio_path: Optional[Path],
    output_path: Path,
    style: str = "light",
    title: str = "",
    end_card_seconds: float = 2.5,
    fps: int = FPS,
) -> Path:
    """Draw every frame and encode to a 1080x1920 H.264 MP4 (with audio when given)."""
    theme = THEMES.get(style, THEMES["light"])
    bg, ink, muted = theme["bg"], theme["ink"], theme["muted"]
    starts = [0.0] + [s for s, _ in scene_timings[1:]]
    speech_end = scene_timings[-1][1] if scene_timings else 0.0
    total = speech_end + end_card_seconds
    n_frames = max(1, int(math.ceil(total * fps)))
    chunks = caption_chunks(words)
    cap_font, title_font, end_font = _font(84), _font(54), _font(88)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
    if audio_path:
        cmd += ["-i", str(audio_path), "-map", "0:v", "-map", "1:a", "-af", "apad", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-t", f"{total:.3f}", "-movflags", "+faststart", str(output_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    try:
        for f in range(n_frames):
            t = f / fps
            ending = t >= speech_end
            i = scene_at(t, starts)
            scene = scenes[i]
            local_t = t - starts[i]
            accent = ACCENT_RGB.get(scene.accent, ACCENT_RGB["red"])
            action = "wave" if ending else scene.action

            big = Image.new("RGB", (W * SS, H * SS), bg)
            d = ImageDraw.Draw(big)
            d.line([(120 * SS, GROUND_Y * SS + LINE * SS), ((W - 120) * SS, GROUND_Y * SS + LINE * SS)],
                   fill=muted, width=6 * SS)
            draw_figure(d, pose_for(action, local_t), FIGURE_X, ink, SS)
            if not ending:
                draw_prop(d, scene.prop, local_t, ink, accent, SS)
            frame = big.reduce(SS)

            d = ImageDraw.Draw(frame)
            d.rectangle([0, 0, int(W * min(1.0, t / total)), 14], fill=accent)  # progress bar
            if title:
                d.text((W / 2, 220), title.upper()[:34], font=title_font, fill=ink, anchor="mm")
            if ending:
                d.text((W / 2, 1600), "FOLLOW FOR MORE", font=end_font, fill=accent, anchor="mm")
            else:
                draw_caption(d, chunks, t, ink, accent, cap_font)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass
    except Exception:
        proc.kill()
        proc.wait()
        output_path.unlink(missing_ok=True)  # never leave a truncated MP4 behind
        raise
    err = proc.stderr.read().decode("utf-8", "replace")
    proc.stderr.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed: {err.strip()[-800:]}")
    return output_path
