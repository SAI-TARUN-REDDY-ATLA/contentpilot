"""Brainrot trending topics fetcher using Reddit, Twitter trends, and curated viral meme events."""

import json
import urllib.request
from dataclasses import dataclass
from typing import List
import random


@dataclass
class BrainrotTrend:
    title: str
    meme_characters: List[str]  # e.g. ["Snackzilla", "Skibidi"]
    hook: str
    context: str
    source: str


# Only general meme/humour subreddits. Post titles are used as video topics on public
# uploads, so sources known for slurs, politics or harassment are excluded.
BRAINROT_SUBREDDITS = [
    "youngpeopleyoutube", "absolutelynotme", "brainrot"
]

CURATED_BRAINROT_TRENDS = [
    BrainrotTrend(
        title="Snackzilla's Midnight Fridge Raid Gone Wrong",
        meme_characters=["Snackzilla", "Skibidi Toilet"],
        hook="Snackzilla opened his fridge at 3AM and found the entire Skibidi army waiting inside.",
        context="Snackzilla = original bottomless-appetite snack monster. Skibidi Toilet is a YouTube series villain.",
        source="curated"
    ),
    BrainrotTrend(
        title="the Sigma Final Boss Sigma Lore vs Captain Rizz",
        meme_characters=["the Sigma Final Boss", "Captain Rizz", "the Mewing Queen"],
        hook="the Sigma Final Boss hit Captain Rizz with a level ten sigma stare and Captain Rizz immediately started mewing.",
        context="Original characters: the Sigma Final Boss (ultimate alpha meme), Captain Rizz (overconfident rookie), the Mewing Queen (jawline champion).",
        source="curated"
    ),
    BrainrotTrend(
        title="Ohio vs Italy Brainrot Final Boss",
        meme_characters=["Ohio Final Boss", "Italian Brainrot", "Bombardino Crocodillo"],
        hook="The Ohio Final Boss challenged Bombardino Crocodillo to a rizz battle and nobody survived.",
        context="Ohio = cursed place meme. Italian Brainrot = animated Italian creatures with chaotic names.",
        source="curated"
    ),
    BrainrotTrend(
        title="Skibidi Toilet Fanum Tax Raid on the Streamer King",
        meme_characters=["Skibidi Toilet", "the Streamer King", "Fanum"],
        hook="Skibidi Toilet tried to fanum tax a streamer's entire streaming setup but got mogged instantly.",
        context="Fanum Tax = stealing food. The Streamer King = original fictional streamer. Mogged = defeated by looks.",
        source="curated"
    ),
    BrainrotTrend(
        title="Mewing vs Looksmaxxing Ohio Tournament",
        meme_characters=["Ohio Sigma", "Mewing King", "the Sigma Final Boss"],
        hook="The Ohio mewing tournament went completely wrong when the Sigma Final Boss showed up with a bone-smashing rizz aura.",
        context="Mewing = jawline exercise trend. Looksmaxxing = maximizing looks. Sigma = lone wolf archetype.",
        source="curated"
    ),
    BrainrotTrend(
        title="Snackzilla Ate the Entire Grimace Shake",
        meme_characters=["Snackzilla", "Grimace", "McDonald's"],
        hook="Snackzilla drank 47 Grimace Shakes in one sitting and unlocked an ability nobody expected.",
        context="Grimace Shake = viral McDonald's purple shake trend with horror content in 2023.",
        source="curated"
    ),
    BrainrotTrend(
        title="Skibidi Toilet vs Titan Cameraman",
        meme_characters=["Skibidi Toilet", "Titan Cameraman", "Speakerman"],
        hook="The Titan Cameraman got hit with a phonk remix and started sigma walking through the entire Skibidi base.",
        context="Titan Cameraman and Speakerman = heroes in the Skibidi Toilet YouTube universe.",
        source="curated"
    ),
    BrainrotTrend(
        title="Captain Rizz's Ultimate Rizz Arc",
        meme_characters=["Captain Rizz", "the Mewing Queen", "the Streamer King"],
        hook="Captain Rizz just unlocked his final rizz form and even the Streamer King was speechless.",
        context="Captain Rizz = original fictional rookie who believes he has maximum rizz.",
        source="curated"
    ),
]


def fetch_brainrot_trending(count: int = 5) -> List[BrainrotTrend]:
    """
    Fetch brainrot trending topics. Tries Reddit first, then returns
    curated viral trends shuffled for daily variety.
    """
    trends: List[BrainrotTrend] = []

    # Try Reddit meme subreddits for trending topics
    for sub in BRAINROT_SUBREDDITS[:2]:
        url = f"https://www.reddit.com/r/{sub}/top.json?t=day&limit=10"
        headers = {"User-Agent": "Mozilla/5.0 (ContentPilot Brainrot Bot v1.0)"}
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                posts = data.get("data", {}).get("children", [])
                for p in posts:
                    item = p.get("data", {})
                    score = item.get("score", 0)
                    title = item.get("title", "").strip()
                    if score > 100 and len(title) > 20 and len(trends) < 3:
                        trends.append(BrainrotTrend(
                            title=title,
                            meme_characters=["Brainrot Character"],
                            hook=f"{title[:80]}... and nobody was ready for what happened next.",
                            context=title,
                            source=f"reddit/r/{sub}"
                        ))
        except Exception:
            pass

    # Always supplement with curated brainrot trends shuffled daily
    from src.insights import is_avoided
    pool = [t for t in CURATED_BRAINROT_TRENDS if not is_avoided(t.title)] or CURATED_BRAINROT_TRENDS.copy()
    random.shuffle(pool)
    for trend in pool:
        if len(trends) >= count:
            break
        trends.append(trend)

    return trends[:count]
