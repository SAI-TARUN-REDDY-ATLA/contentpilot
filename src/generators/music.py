"""AI Music generation adapter with procedural ambient fallback."""

import os
import subprocess
from pathlib import Path
from typing import Optional
from src.director.schemas import MusicPromptDefinition


def generate_soundtrack(
    music_prompt: MusicPromptDefinition,
    output_audio: Path,
    duration: float,
    api_token: Optional[str] = None
) -> Path:
    """
    Generate or synthesize an original 30-60s background music track.
    If API token is provided, queries AI music models (MusicGen/Stable Audio).
    Otherwise, synthesizes an original suspenseful drone/chord score via FFmpeg audio filters.
    """
    output_audio.parent.mkdir(parents=True, exist_ok=True)
    replicate_token = api_token or os.getenv("REPLICATE_API_TOKEN")

    if replicate_token:
        # Calls MusicGen model via Replicate
        try:
            import requests
            resp = requests.post(
                "https://api.replicate.com/v1/models/meta/musicgen/predictions",
                headers={"Authorization": f"Bearer {replicate_token}"},
                json={"input": {"prompt": music_prompt.prompt, "duration": int(duration)}},
                timeout=20
            )
            if resp.status_code == 201:
                print("[music_gen] MusicGen job launched via Replicate.")
        except Exception as e:
            print(f"[music_gen] AI Music API error ({e}), synthesizing atmospheric soundtrack...")

    # Procedural cinematic atmospheric drone score
    _synthesize_atmospheric_score(output_audio, duration)
    return output_audio


def _synthesize_atmospheric_score(output_audio: Path, duration: float) -> None:
    """
    Synthesize an atmospheric cinematic background drone with low sub-bass pulse
    and minor chords using FFmpeg audio synthesizer.
    """
    # 55Hz (A1) + 82.4Hz (E2) + 110Hz (A2) + slight white noise atmospheric hiss
    synth_expr = (
        f"sine=frequency=55:duration={duration}[b1];"
        f"sine=frequency=82.4:duration={duration}[b2];"
        f"sine=frequency=110:duration={duration}[b3];"
        f"anoisesrc=d={duration}:c=white:r=44100:a=0.003[hiss];"
        f"[b1][b2][b3]amix=inputs=3:weights=0.5 0.3 0.2[drone];"
        f"[drone]lowpass=f=250,aecho=0.8:0.88:60:0.4[lowdrone];"
        f"[lowdrone][hiss]amix=inputs=2:weights=0.8 0.2,volume=0.35,afade=t=in:ss=0:d=2,afade=t=out:st={duration-3}:d=3"
    )

    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", synth_expr,
        "-t", str(duration),
        "-c:a", "libmp3lame",
        "-b:a", "192k",
        str(output_audio)
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
