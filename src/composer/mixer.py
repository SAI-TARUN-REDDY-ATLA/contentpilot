"""Audio mixing module with automatic ducking of music under voiceover."""

import subprocess
from pathlib import Path


def mix_voice_and_music(
    voice_path: Path,
    music_path: Path,
    output_audio: Path,
    music_volume: float = 0.22,
    voice_volume: float = 1.2
) -> Path:
    """
    Mix voiceover and background music with sidechain compression (ducking).
    Whenever voiceover is detected, the music level automatically ducks down,
    producing professional broadcaster sound quality.
    """
    output_audio.parent.mkdir(parents=True, exist_ok=True)

    # sidechaincompress filter:
    # 0:a is voiceover (main voice & trigger)
    # 1:a is background music
    # [1:a][0:a] sidechaincompress ducks music based on voice volume
    filter_graph = (
        f"[0:a]volume={voice_volume},asplit=2[voice_main][voice_side];"
        f"[1:a]volume={music_volume}[bg_music];"
        f"[bg_music][voice_side]sidechaincompress=threshold=0.08:ratio=6:attack=50:release=350[ducked_music];"
        f"[voice_main][ducked_music]amix=inputs=2:duration=first:dropout_transition=2[out]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", str(voice_path),
        "-i", str(music_path),
        "-filter_complex", filter_graph,
        "-map", "[out]",
        "-c:a", "aac",
        "-b:a", "192k",
        str(output_audio)
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return output_audio
