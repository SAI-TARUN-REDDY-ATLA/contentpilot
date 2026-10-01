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
Automatic script generation, narration, and multi-account management are not
implemented yet. YouTube upload is supported after OAuth secrets are configured.

## Add a rhyme

Copy `examples/twinkle.json` and edit the title, colors, and lines. Each line must
include a positive `duration` in seconds. Keep text original or document the source
and license in `assets/attribution/SOURCES.md`.

## GitHub Actions

The workflow in `.github/workflows/render.yml` renders the example rhyme when
manually started from the Actions tab, stores the MP4 as a short-lived artifact,
then uploads it to YouTube. It does not schedule daily runs.

### Configure YouTube upload

1. In Google Cloud, create a project, enable **YouTube Data API v3**, configure the
   OAuth consent screen, and create an OAuth **Desktop app** client.
2. Authorize the intended YouTube channel locally with the
   `https://www.googleapis.com/auth/youtube.upload` scope and obtain an offline
   refresh token. Do not put credentials in this repository or chat.
3. In GitHub, open **Settings → Secrets and variables → Actions** and add:
   - `YOUTUBE_CLIENT_ID`
   - `YOUTUBE_CLIENT_SECRET`
   - `YOUTUBE_REFRESH_TOKEN`
4. Create a GitHub environment named `youtube-production`. Add required reviewers
   when your GitHub plan permits it, and restrict it to the `main` branch.
5. Run **ContentPilot video render** from Actions. It defaults to **private**;
   choose `public` only after checking the generated content.

The child-rhyme workflow explicitly declares the upload **made for kids**. Change
that declaration if you later publish content with a different intended audience.
The first upload may require Google/YouTube application verification or an API audit
before public visibility is permitted. OAuth apps left in Testing can have
short-lived refresh tokens. A token must belong to the channel you intend to use.

For a credential-free metadata check:

```bash
python3 -m src.youtube_upload --video output/twinkle.mp4 --input examples/twinkle.json --made-for-kids --dry-run
```

Install `requirements.txt` for real uploading. Never expose upload secrets to
untrusted branches or pull requests. Failed workflows should be inspected before
rerunning, because rerunning a successful upload can create duplicate videos.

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
