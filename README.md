# ContentPilot

Automated AI Video Studio for generating high-retention 30–60s viral YouTube Shorts, Reels, and TikToks from trending topics.

ContentPilot automates the complete daily production loop:
1. **Daily Trend Ingestion**: Finds trending topics across niches (Mysteries, Dark History, Tech Breakthroughs, Science).
2. **AI Director**: Structures high-retention scripts with the 3-act viral formula (Hook, Escalation, Climax, Infinite Loop).
3. **AI Voice & Subtitles**: Generates expressive neural voiceovers with word-level timestamps and burns kinetic active-word pop subtitles.
4. **AI Music & Sound Design**: Generates or synthesizes original background scores with automatic sidechain audio ducking.
5. **AI Video Scene Generation**: Generates 9:16 vertical scene clips via AI video models (Kling, Luma, Wan 2.1, Replicate).
6. **Publishing**: Uploads automatically to YouTube via the official YouTube Data API v3 with SEO-optimized titles, descriptions, and tags.

## Quick start

```bash
# 1. Activate environment
source .venv/bin/activate

# 2. Run the automated viral pipeline for a mystery story
python3 -m src.pipeline --niche mystery --output output/daily_mystery.mp4

# 3. Or generate for a specific topic query
python3 -m src.pipeline --topic "The 1904 Olympic Marathon Chaos" --output output/marathon.mp4

# 4. Inspect the generated 1080x1920 vertical video
ffprobe -v error -show_entries stream=width,height,duration output/daily_mystery.mp4
```

## Stickman videos

Animated stick-figure explainer shorts, drawn entirely in code (no video model, no
downloaded art), so they render free in CI.

```bash
python3 -m src.stickman_pipeline --topic "why we procrastinate" --style light   # or --style dark
python3 -m src.stickman_pipeline --batch 3                                      # built-in topic list
```

- **Script:** Gemini (`GEMINI_API_KEY`) writes a five-beat explainer (hook, disrupt,
  unveil, truth, elevate). Each scene picks an action (walk, jump, think, point...),
  a prop icon and an accent colour. Without a key it uses a built-in story.
- **Voice / music:** edge-tts plus the procedural score, with ducking.
- **Video:** `src/generators/stickman_video.py` animates the figure frame by frame
  with Pillow and pipes the frames to FFmpeg. Output is 1080x1920 at 30 fps, with word-by-word captions.

GitHub Actions: **ContentPilot Stickman Video Factory** (`.github/workflows/stickman.yml`)
runs only when started by hand. Upload is off by default; when on, it uses the same
`youtube-production` secrets and defaults to **private**.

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
