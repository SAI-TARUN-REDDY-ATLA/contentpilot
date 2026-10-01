"""Brainrot trending topics fetcher using Reddit, Twitter trends, and curated viral meme events."""

import json
import urllib.request
from dataclasses import dataclass
from typing import List
import random


@dataclass
class BrainrotTrend:
    title: str
    meme_characters: List[str]  # e.g. ["CaseOh", "Skibidi"]
    hook: str
    context: str
    source: str


BRAINROT_SUBREDDITS = [
    "okbuddyretard", "youngpeopleyoutube", "genzedong", "absolutelynotme",
    "redscarepod", "2american4you", "brainrot"
]

CURATED_BRAINROT_TRENDS = [
    BrainrotTrend(
        title="CaseOh's Midnight Fridge Raid Gone Wrong",
        meme_characters=["CaseOh", "Skibidi Toilet"],
        hook="CaseOh opened his fridge at 3AM and found the entire Skibidi army waiting inside.",
        context="CaseOh is a popular streamer known for his size and appetite. Skibidi Toilet is a YouTube series villain.",
        source="curated"
    ),
    BrainrotTrend(
        title="GigaChad Sigma Lore vs Baby Gronk",
        meme_characters=["GigaChad", "Baby Gronk", "Livvy Dunne"],
        hook="GigaChad hit Baby Gronk with a level ten sigma stare and Baby Gronk immediately started mewing.",
        context="GigaChad = ultimate alpha male meme. Baby Gronk = kid athlete who got rizzed by Livvy Dunne.",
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
        title="Skibidi Toilet Fanum Tax Raid on Kai Cenat",
        meme_characters=["Skibidi Toilet", "Kai Cenat", "Fanum"],
        hook="Skibidi Toilet tried to fanum tax Kai Cenat's entire streaming setup but got mogged instantly.",
        context="Fanum Tax = stealing food. Kai Cenat = top Twitch streamer. Mogged = defeated by looks.",
        source="curated"
    ),
    BrainrotTrend(
        title="Mewing vs Looksmaxxing Ohio Tournament",
        meme_characters=["Ohio Sigma", "Mewing King", "GigaChad"],
        hook="The Ohio mewing tournament went completely wrong when GigaChad showed up with a bone-smashing rizz aura.",
        context="Mewing = jawline exercise trend. Looksmaxxing = maximizing looks. Sigma = lone wolf archetype.",
        source="curated"
    ),
    BrainrotTrend(
        title="CaseOh Ate the Entire Grimace Shake",
        meme_characters=["CaseOh", "Grimace", "McDonald's"],
        hook="CaseOh drank 47 Grimace Shakes in one sitting and unlocked an ability nobody expected.",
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
        title="Baby Gronk's Ultimate Rizz Arc",
        meme_characters=["Baby Gronk", "Livvy Dunne", "Kai Cenat"],
        hook="Baby Gronk just unlocked his final rizz form and even Kai Cenat was speechless.",
        context="Baby Gronk = 11-year-old kid who went viral claiming to be a football prodigy with maximum rizz.",
        source="curated"
    ),
]


def fetch_brainrot_trending(count: int = 5) -> List[BrainrotTrend]:
    """
    Fetch brainrot trending topics. Tries Reddit first, then returns
    curated viral trends shuffled for daily variety.
    """
    trends: List[BrainrotTrend] = []

    # Try Reddit r/okbuddyretard for trending meme topics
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
    pool = CURATED_BRAINROT_TRENDS.copy()
    random.shuffle(pool)
    for trend in pool:
        if len(trends) >= count:
            break
        trends.append(trend)

    return trends[:count]
