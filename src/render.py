"""Render deterministic bitmap scenes and encode them with FFmpeg."""

import subprocess
import tempfile
from pathlib import Path


FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01111 10000 10000 10000 10000 10000 01111", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01111 10000 10000 10111 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "11111 00100 00100 00100 00100 00100 11111", "J": "00111 00010 00010 00010 10010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 10000 11110 00001 00001 11110",
    "6": "01110 10000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00001 01110",
    "?": "01110 10001 00001 00010 00100 00000 00100"
}


def _rgb(value: str):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def _text(pixels, text, x, y, scale, color):
    width = 6 * scale
    for char in text.upper():
        if char == " ":
            x += width
            continue
        rows = FONT.get(char, FONT["?"]).split()
        for row, bits in enumerate(rows):
            for col, bit in enumerate(bits):
                if bit == "1":
                    for dy in range(scale):
                        for dx in range(scale):
                            px, py = x + col * scale + dx, y + row * scale + dy
                            if 0 <= px < 1080 and 0 <= py < 1920:
                                pixels[py * 1080 + px] = color
        x += width


def _scene(data, line, index, total, path):
    bg, accent, white = _rgb(data["background"]), _rgb(data["accent"]), (255, 255, 255)
    pixels = [bg] * (1080 * 1920)
    for i in range(18):
        cx, cy = 80 + (i * 137) % 900, 180 + (i * 193) % 1450
        for y in range(max(0, cy - 5), min(1920, cy + 6)):
            for x in range(max(0, cx - 5), min(1080, cx + 6)):
                if (x - cx) ** 2 + (y - cy) ** 2 < 25:
                    pixels[y * 1080 + x] = accent
    for y in range(470, 710):
        for x in range(420, 660):
            if (x - 540) ** 2 + (y - 590) ** 2 < 120 ** 2:
                pixels[y * 1080 + x] = accent
    line = line[:34]
    start = max(20, (1080 - len(line) * 6 * 7) // 2)
    _text(pixels, line, start, 1040, 7, white)
    title = data["title"][:28]
    _text(pixels, title, max(20, (1080 - len(title) * 6 * 4) // 2), 1500, 4, accent)
    _text(pixels, f"{index + 1} / {total}", 480, 1580, 4, white)
    with path.open("wb") as handle:
        handle.write(b"P6\n1080 1920\n255\n")
        handle.write(b"".join(bytes(pixel) for pixel in pixels))


def render(data: dict, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rhyme-forge-") as tmp:
        folder = Path(tmp)
        inputs = []
        for index, item in enumerate(data["lines"]):
            ppm = folder / f"scene-{index:03d}.ppm"
            _scene(data, item["text"], index, len(data["lines"]), ppm)
            inputs.extend(["-loop", "1", "-t", str(float(item["duration"])), "-i", str(ppm)])
        labels = "".join(f"[{i}:v]" for i in range(len(data["lines"])))
        filter_graph = f"{labels}concat=n={len(data['lines'])}:v=1:a=0,format=yuv420p[v]"
        command = ["ffmpeg", "-y", *inputs, "-filter_complex", filter_graph, "-map", "[v]",
                   "-r", "30", "-an", "-movflags", "+faststart", str(output)]
        subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
