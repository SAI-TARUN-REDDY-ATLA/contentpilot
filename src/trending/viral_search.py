"""Trending Topic Fetcher and Viral Competitor Analysis."""

import json
import urllib.request
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class TrendingTopic:
    title: str
    niche: str
    source_url: str
    engagement_score: int
    context: str
    suggested_hook: str


NICHE_SUBREDDITS = {
    "mystery": "unresolvedmysteries",
    "history": "todayilearned",
    "tech": "technews",
    "science": "science"
}


def fetch_daily_trending_topic(niche: str = "mystery") -> TrendingTopic:
    """
    Fetch trending topics for the chosen niche from top public communities
    without requiring third-party API keys.
    """
    sub = NICHE_SUBREDDITS.get(niche.lower(), "todayilearned")
    url = f"https://www.reddit.com/r/{sub}/top.json?t=day&limit=10"
    
    headers = {"User-Agent": "Mozilla/5.0 (ContentPilot Viral Bot v1.0)"}

    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            posts = data.get("data", {}).get("children", [])

            for p in posts:
                item = p.get("data", {})
                title = item.get("title", "")
                score = item.get("score", 0)
                permalink = "https://reddit.com" + item.get("permalink", "")
                selftext = item.get("selftext", "")[:300]

                # Clean Reddit prefixes like "TIL that..."
                clean_title = title
                if clean_title.lower().startswith("til that "):
                    clean_title = clean_title[9:]
                elif clean_title.lower().startswith("til "):
                    clean_title = clean_title[4:]

                if score > 50 and len(clean_title) > 20:
                    hook = f"Did you know that {clean_title}?"
                    return TrendingTopic(
                        title=clean_title,
                        niche=niche,
                        source_url=permalink,
                        engagement_score=score,
                        context=selftext or title,
                        suggested_hook=hook
                    )
    except Exception as e:
        print(f"[trending] Public feed lookup warning ({e}), using curated trending story...")

    # Curated trending fallback
    fallback_topics = {
        "mystery": TrendingTopic(
            title="The Locked Elevator That Swallowed A Man Whole",
            niche="mystery",
            source_url="https://youtube.com/shorts/elevator-mystery",
            engagement_score=95000,
            context="In 1974, a security guard stepped into an elevator that descended into the basement, where he vanished without a trace.",
            suggested_hook="In 1974, a security guard stepped into an elevator on the 14th floor, and the doors never opened again."
        ),
        "history": TrendingTopic(
            title="The 1904 Olympic Marathon Chaos",
            niche="history",
            source_url="https://youtube.com/shorts/1904-marathon",
            engagement_score=85000,
            context="The 1904 Olympic marathon featured a competitor who took a nap, another chased by wild dogs, and rat poison as a performance drink.",
            suggested_hook="The 1904 Olympic Marathon was the most unhinged sporting event in human history."
        )
    }
    return fallback_topics.get(niche, fallback_topics["mystery"])
