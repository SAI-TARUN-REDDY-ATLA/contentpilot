import unittest

from src.trending.brainrot_trends import BRAINROT_SUBREDDITS


class TrendSourceTests(unittest.TestCase):
    def test_excluded_subreddits_stay_out(self):
        for banned in ("okbuddyretard", "genzedong", "redscarepod", "2american4you"):
            self.assertNotIn(banned, BRAINROT_SUBREDDITS)


if __name__ == "__main__":
    unittest.main()
