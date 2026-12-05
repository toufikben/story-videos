# Story videos — cloud pipeline (GitHub Actions)

Sample videos generated **entirely in the cloud** (GitHub Actions runners). Nothing renders on the local PC —
the machine only downloads finished MP4s and extracts a single contact sheet to check quality.

## Repo
`toufikben/story-videos` (private) — https://github.com/toufikben/story-videos
Latest build: **https://github.com/toufikben/story-videos/releases/tag/samples**

## What it makes
Vertical 1080×1920 story videos, ~36s, per app:
- 6 scenes: **problem → event → loss → solution (app appears indirectly) → calm result → QR card**
- Arabic VO with **edge-tts** `ar-DZ-AminaNeural` (best free Arabic TTS on GitHub), `gTTS` fallback
- Bilingual captions: Arabic (shaped with **HarfBuzz / Pillow + libraqm**) + English subtitle
- artwork drawn programmatically with Pillow (no image API, no royalties)
- ffmpeg: per-scene H.264 (CRF 23) + AAC, fade-in, `+faststart` concat

Six apps configured in `stories.json`: Winrah, Phone Fortress, Pulse, Private Diary, Trailmark,
Companion: Breeder Records. English voices (`en-US-AriaNeural`) for the five English-first stories.

## Trigger
```bash
# all six apps
gh workflow run build-story --repo toufikben/story-videos -f app=all
# just one
gh workflow run build-story --repo toufikben/story-videos -f app=winrah
```
Any `git push` builds the Winrah sample (quick smoke). Build time: ~2 min for all six.

## Download
```bash
gh release download samples --repo toufikben/story-videos --pattern "*_story.mp4" --dir . --clobber
```
Assets: `winrah_story.mp4`, `phonefortress_story.mp4`, `pulse_story.mp4`,
`privatediary_story.mp4`, `trailmark_story.mp4`, `companion_story.mp4`.

## Why release assets, not artifacts
The first run failed at `actions/upload-artifact`:
> Failed to CreateArtifact: Artifact storage quota has been hit.

GitHub Actions **artifact storage quota is separate from release storage**. Publishing MP4s as
release assets (`gh release create samples <files>`) works even with the artifact quota exhausted
and gives stable download URLs. Each asset must have a unique name (`<app>_story.mp4`).

## Caption pipeline bugs fixed (v1 → v4)
| Bug | Cause | Fix |
|---|---|---|
| Arabic disconnected / reversed | wrapping after bidi, no HarfBuzz | wrap logical text first, `direction="rtl"` + libraqm on runner |
| Tofu boxes for Latin ("Android") | Noto Sans Arabic has no Latin glyphs | per-character script runs, Latin drawn with DejaVu |
| Tofu for em dash / hyphen | punctuation drawn with Arabic font | neutral chars routed to Latin font |
| Lost spaces between scripts | runs joined without separators | whitespace runs drawn explicitly |
| Captions under TikTok UI | placed at y≈1700 | caption block ends at y≈1524 |

## Local quality check only (no rendering)
```
python inspect_sample.py     # ffprobe + contact sheet into frames/
```

## Extending
- New scenes: append to a story's `scenes` in `stories.json`, add an `art_*` function keyed in `ART`.
- New app: add a key to `stories.json` (package + scenes); artwork reuses the generic set.
- Longer format: raise per-scene `-t` (currently `max(3.4, voice+0.7)`), or add a pacing scene.
- Subtitles burned or sidecar `.srt` — could add a TTS-driven subtitle track.
