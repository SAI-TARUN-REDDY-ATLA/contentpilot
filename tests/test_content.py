import unittest

from src.content import load_rhyme, manifest, validate_rhyme


class ContentTests(unittest.TestCase):
    def test_example_is_valid_and_duration_is_deterministic(self):
        data = load_rhyme(__import__("pathlib").Path("examples/twinkle.json"))
        self.assertEqual(manifest(data)["duration"], 10.0)

    def test_bad_id_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_rhyme({"id": "Not Safe", "title": "x", "background": "#000", "accent": "#fff", "width": 1080, "height": 1920, "lines": [{"text": "x", "duration": 1}]})


if __name__ == "__main__":
    unittest.main()
