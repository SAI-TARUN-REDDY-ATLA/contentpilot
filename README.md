# RhymeForge

Free-first, GitHub Actions-ready generator for original child-rhyme Shorts/Reels.

The MVP creates a vertical MP4 from a reviewed rhyme definition using only Python's
standard library and FFmpeg. It intentionally does **not** download copyrighted
children's media or call paid AI services. Narration and publishing adapters can be
added later after platform accounts and licenses are configured.

## Quick start

```bash
python3 -m src.generate --input examples/twinkle.json --output output/twinkle.mp4
ffprobe -v error -show_entries stream=width,height,duration -of default=nw=1 output/twinkle.mp4
```

Requirements: Python 3.9+ and FFmpeg. The output is 1080x1920, with animated
original vector scenes and timed on-screen lyrics. No API key is required.

## Add a rhyme

Copy `examples/twinkle.json` and edit the title, colors, and lines. Each line must
include a positive `duration` in seconds. Keep text original or document the source
and license in `assets/attribution/SOURCES.md`.

## GitHub Actions

The workflow in `.github/workflows/daily.yml` renders one reviewed rhyme on a daily
schedule and stores the MP4 as a short-lived artifact. It can also be started from
the Actions tab. Scheduling is intentionally separated from publishing: YouTube and
Instagram credentials must be added later as repository secrets, and publishing
should remain approval-gated until tested.

## Safety and monetization

Use original scripts, artwork, audio, and music or assets with clear commercial
rights. Traditional rhyme titles do not automatically make a particular recording,
illustration, adaptation, or arrangement public domain. This project does not promise
monetization.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

License: MIT for this repository's code. See `assets/attribution/SOURCES.md` for
third-party assets.
