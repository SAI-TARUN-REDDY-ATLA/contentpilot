"""Analytics + insights feedback tests (YouTube APIs mocked)."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.analytics import build_insights, per_video_metrics, render_markdown, score, video_details
from src.insights import is_avoided, load_insights, prompt_addendum


def fake_analytics(rows, optional_fails=False):
    svc = mock.Mock()
    core = {"columnHeaders": [{"name": n} for n in ["video", "views", "averageViewPercentage", "averageViewDuration",
                                                       "subscribersGained", "likes"]], "rows": rows}
    opt = {"columnHeaders": [{"name": "video"}, {"name": "videoThumbnailImpressions"},
                             {"name": "videoThumbnailImpressionsClickRate"}], "rows": [[rows[0][0], 1000, 4.5]]}
    calls = [mock.Mock(execute=mock.Mock(return_value=core)),
             mock.Mock(execute=mock.Mock(side_effect=RuntimeError("bad metric")) if optional_fails
                       else mock.Mock(return_value=opt))]
    svc.reports.return_value.query.side_effect = calls
    return svc


ROWS = [[f"v{i}", 1000 - i * 100, 90 - i * 8, 30, 10 - i, 5] for i in range(10)]
HISTORY = [{"video_id": f"v{i}", "title": f"T{i}", "topic": f"topic{i}", "hook": f"hook {i}"} for i in range(10)]


class AnalyticsTests(unittest.TestCase):
    def test_metrics_merge_optional(self):
        vids = per_video_metrics(fake_analytics(ROWS), "2026-09-01", "2026-09-28")
        self.assertEqual(vids["v0"]["videoThumbnailImpressionsClickRate"], 4.5)
        self.assertEqual(vids["v3"]["views"], 700)

    def test_optional_metric_failure_is_tolerated(self):
        vids = per_video_metrics(fake_analytics(ROWS, optional_fails=True), "a", "b")
        self.assertNotIn("videoThumbnailImpressions", vids["v0"])
        self.assertEqual(len(vids), 10)

    def test_video_details_batches(self):
        yt = mock.Mock()
        yt.videos.return_value.list.return_value.execute.return_value = {
            "items": [{"id": "v1", "snippet": {"title": "One", "publishedAt": "2026-09-10T06:00:00Z"}}]}
        d = video_details(yt, [f"v{i}" for i in range(120)])
        self.assertEqual(yt.videos.return_value.list.call_count, 3)
        self.assertEqual(d["v1"]["title"], "One")

    def test_insights_top_bottom_and_hours(self):
        vids = per_video_metrics(fake_analytics(ROWS), "a", "b")
        details = {f"v{i}": {"title": f"Title {i}", "published_at": f"2026-09-1{i}T0{i % 3}:30:00Z"} for i in range(10)}
        ins = build_insights(vids, details, HISTORY)
        self.assertEqual(ins["top_hooks"], ["hook 0", "hook 1"])  # top 20% of 10
        self.assertEqual(ins["avoid_topics"], ["topic8", "topic9"])  # bottom 20% of topics
        self.assertEqual(sum(v["videos"] for v in ins["views_by_publish_hour_utc"].values()), 10)
        md = render_markdown(ins, "a", "b")
        self.assertIn("4.5%", md)
        self.assertIn("swiped-away", md)

    def test_too_little_data_changes_nothing(self):
        vids = per_video_metrics(fake_analytics(ROWS[:3]), "a", "b")
        ins = build_insights(vids, {}, HISTORY)
        self.assertEqual((ins["top_hooks"], ins["avoid_topics"]), ([], []))
        self.assertEqual(prompt_addendum(ins), "")

    def test_channel_name(self):
        from src.analytics import channel_name
        yt = mock.Mock()
        yt.channels.return_value.list.return_value.execute.return_value = {"items": [{"snippet": {"title": "Thousand Sunny"}}]}
        self.assertEqual(channel_name(yt), "Thousand Sunny")
        yt.channels.return_value.list.return_value.execute.return_value = {"items": []}
        self.assertIn("no channel", channel_name(yt))

    def test_score_prefers_retention_at_same_reach(self):
        self.assertGreater(score({"views": 100, "averageViewPercentage": 90}),
                           score({"views": 100, "averageViewPercentage": 40}))


class InsightsFeedbackTests(unittest.TestCase):
    def test_prompt_and_topic_filter_from_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "insights.json"
            p.write_text(json.dumps({"top_hooks": ["Big hook"], "avoid_topics": ["Dull Topic"]}))
            with mock.patch.dict(os.environ, {"CONTENTPILOT_INSIGHTS": str(p)}):
                self.assertIn('"Big hook"', prompt_addendum())
                self.assertTrue(is_avoided("dull topic"))
                from src.trending.brainrot_trends import CURATED_BRAINROT_TRENDS, fetch_brainrot_trending
                p.write_text(json.dumps({"avoid_topics": [CURATED_BRAINROT_TRENDS[0].title]}))
                with mock.patch("urllib.request.urlopen", side_effect=OSError("offline")):
                    titles = [t.title for t in fetch_brainrot_trending(count=7)]
                self.assertNotIn(CURATED_BRAINROT_TRENDS[0].title, titles)

    def test_missing_or_broken_file(self):
        with mock.patch.dict(os.environ, {"CONTENTPILOT_INSIGHTS": "/nonexistent/x.json"}):
            self.assertEqual(load_insights(), {})
            self.assertEqual(prompt_addendum(), "")


if __name__ == "__main__":
    unittest.main()
