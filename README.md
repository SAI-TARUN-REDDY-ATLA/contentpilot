# ContentPilot

Free-first video automation starter, beginning with child-rhyme Shorts/Reels and designed to expand to other content types.

The MVP creates a vertical MP4 from a reviewed rhyme definition using only Python's
standard library and FFmpeg. It intentionally does **not** download copyrighted
children's media or call paid AI services. Narration and publishing adapters can be
added later after platform accounts and licenses are configured.

## Quick start

```bash
python3 -m src.generate --input examples/twinkle.json --output output/twinkle.mp4
ffprobe -v error -show_entries stream=width,height,duration -of default=nw=1 output/twinkle.mp4
```

Requirements: Python 3.9+ and FFmpeg. The output is a silent 1080x1920 video with
static bitmap scenes and timed on-screen lyrics. No API key is required.
Automatic script generation, narration, multi-account management, and platform
publishing are not implemented yet.

## Add a rhyme

Copy `examples/twinkle.json` and edit the title, colors, and lines. Each line must
include a positive `duration` in seconds. Keep text original or document the source
and license in `assets/attribution/SOURCES.md`.

## GitHub Actions

The workflow in `.github/workflows/render.yml` renders the example rhyme when
manually started from the Actions tab and stores the MP4 as a short-lived artifact.
It does not schedule daily runs or publish to any platform. Publishing adapters
and secure account authorization are future work.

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
