"""Final Video Assembly: stitches AI video clips, mixed audio, and burns animated captions."""

import subprocess
import tempfile
from pathlib import Path
from typing import List, Tuple


def assemble_final_video(
    clip_paths: List[Path],
    audio_path: Path,
    caption_cues: List[Tuple[Path, float, float]],
    output_path: Path,
    fps: int = 30
) -> Path:
    """
    Assemble scene clips into a single video, mix audio track, and overlay kinetic captions.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="contentpilot-assembly-") as tmpdir:
        tmppath = Path(tmpdir)
        concat_txt = tmppath / "concat.txt"
        
        # 1. Create FFmpeg concat list for video clips
        with concat_txt.open("w", encoding="utf-8") as f:
            for clip in clip_paths:
                f.write(f"file '{clip.resolve()}'\n")

        base_video = tmppath / "base_concatenated.mp4"

        # 2. Concat video clips with fast re-encode
        cmd_concat = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_txt),
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-pix_fmt", "yuv420p",
            str(base_video)
        ]
        subprocess.run(cmd_concat, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        # 3. Build overlay filtergraph for subtitle frames if any cues exist
        if not caption_cues:
            # Simple multiplex with audio
            cmd_final = [
                "ffmpeg", "-y",
                "-i", str(base_video),
                "-i", str(audio_path),
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-c:v", "copy",
                "-c:a", "aac",
                "-shortest",
                "-movflags", "+faststart",
                str(output_path)
            ]
            subprocess.run(cmd_final, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            return output_path

        # Generate subtitle overlay filter
        # To keep FFmpeg command line clean and robust, we build an image sequence concat for subtitles
        sub_concat_txt = tmppath / "sub_concat.txt"
        with sub_concat_txt.open("w", encoding="utf-8") as f:
            prev_end = 0.0
            blank_png = tmppath / "blank.png"
            from PIL import Image
            Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)).save(blank_png, "PNG")

            for frame_path, start, end in caption_cues:
                if start > prev_end:
                    gap = start - prev_end
                    f.write(f"file '{blank_png.resolve()}'\nduration {gap:.3f}\n")
                dur = max(0.05, end - start)
                f.write(f"file '{frame_path.resolve()}'\nduration {dur:.3f}\n")
                prev_end = end
            f.write(f"file '{blank_png.resolve()}'\n")

        # Overlay subtitle stream on base video and combine audio
        cmd_final = [
            "ffmpeg", "-y",
            "-i", str(base_video),
            "-f", "concat", "-safe", "0", "-i", str(sub_concat_txt),
            "-i", str(audio_path),
            "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto[v]",
            "-map", "[v]",
            "-map", "2:a:0",
            "-c:v", "libx264",
            "-preset", "fast",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            str(output_path)
        ]
        subprocess.run(cmd_final, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    return output_path
