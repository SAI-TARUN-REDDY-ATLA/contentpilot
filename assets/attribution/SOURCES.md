# Asset sources and rights

The MVP uses no downloaded images, music, fonts, or recordings. Its backgrounds,
stars, moon, and typography are generated from SVG and rendered by FFmpeg.

Before adding an asset, record its author, source URL, license, retrieval date, and
whether commercial use is allowed. Do not commit API keys, OAuth tokens, or private
platform credentials.

## Stickman story structure

`src/director/stickman_engine.py` adapts the five-beat story flow and the
"concrete action, never idle" direction rule from
[kaomei/stickman-video-director](https://github.com/kaomei/stickman-video-director)
(MIT License, retrieved 2026-10-02). No code, images or media were copied; the
stick figure, props and captions are drawn procedurally.
