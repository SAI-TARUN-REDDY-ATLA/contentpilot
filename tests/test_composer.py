"""Unit tests for the composer modules (mixer, subtitle_renderer)."""

import unittest
import tempfile
from pathlib import Path
from src.generators.voice import WordTimestamp
from src.composer.subtitle_renderer import generate_subtitle_cues, render_caption_frame


class TestComposer(unittest.TestCase):
    def test_caption_frame_rendering(self):
        with tempfile.TemporaryDirectory() as tmp:
            frame_path = Path(tmp) / "frame.png"
            render_caption_frame(["IN", "1974", "A", "MAN"], active_idx=1, output_path=frame_path)
            self.assertTrue(frame_path.is_file())
            self.assertTrue(frame_path.stat().st_size > 500)

    def test_generate_subtitle_cues(self):
        with tempfile.TemporaryDirectory() as tmp:
            frames_dir = Path(tmp) / "frames"
            words = [
                WordTimestamp("HELLO", 0.0, 0.5),
                WordTimestamp("WORLD", 0.5, 1.0)
            ]
            cues = generate_subtitle_cues(words, frames_dir, chunk_size=2)
            self.assertEqual(len(cues), 2)
            self.assertTrue(cues[0][0].is_file())
            self.assertEqual(cues[0][1], 0.0)
            self.assertEqual(cues[0][2], 0.5)


if __name__ == "__main__":
    unittest.main()
