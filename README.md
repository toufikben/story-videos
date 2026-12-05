# Story videos — cloud pipeline (GitHub Actions)

Sample videos generated **entirely in the cloud** (GitHub Actions runners). Nothing renders on the local PC —
the machine only downloads the finished MP4 and extracts 3–4 single frames to check quality.

## Repo
`toufikben/story-videos` (private) — https://github.com/toufikben/story-videos

## How it works
1. `story_sample.py` — builds a vertical 1080×1920 story video:
   - 6 scenes: problem → event → loss → solution (app, indirect) → calm result → QR close
   - artwork drawn programmatically with Pillow (no paid image API needed)
   - Arabic voice-over with **edge-tts** `ar-DZ-AminaNeural` (best free Arabic TTS on GitHub),
     `gTTS` as fallback
   - Arabic text shaped with **HarfBuzz (Pillow + libraqm)**, `arabic_reshaper` + `python-bidi` fallback
   - ffmpeg merges scenes, adds fade-in, `+faststart` for streaming
2. `.github/workflows/build.yml` — runs on `ubuntu-latest`:
   `install deps → build → gh release create sample-latest out/story_sample.mp4`

## Why release assets, not artifacts
The first run failed at `actions/upload-artifact`:
> Failed to CreateArtifact: Artifact storage quota has been hit.

GitHub Actions **artifact storage quota is separate from release storage**. Publishing the MP4 as a
release asset (`gh release create`) works even with the artifact quota exhausted, and gives a stable
download URL for every build.

## Download the latest sample
```
gh release download sample-latest --repo toufikben/story-videos --pattern story_sample.mp4 --dir . --clobber
```
or open https://github.com/toufikben/story-videos/releases/tag/sample-latest

## Local quality check only (no rendering)
```
python inspect_sample.py     # ffprobe + 4 evenly spaced frames into frames/
```

## v1 → v2 fixes
| Bug | Cause | Fix |
|---|---|---|
| Arabic letters disconnected, word order reversed | text wrapped *after* bidi shaping; no HarfBuzz | wrap logical text first, shape per line, draw with `direction="rtl"` |
| Captions under TikTok's UI icons | text placed at y≈1700 | caption block now ends at y≈1630 |
| Latin and Arabic overlapped | both anchored at same y | Arabic block stacked above English subtitle |

## Extending
- More scenes: append to `SCENES`, add an `art_*` function keyed in `ART`.
- Other apps: change `PLAY` + the scene copy; voice stays Arabic, add an English voice variant with a second TTS pass.
- Longer formats: raise `-t` per scene or add narration pacing control.
