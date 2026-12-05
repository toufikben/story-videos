# Story videos — publish plan (v1, 2026-12-05)

Six story videos built in GitHub Actions (`toufikben/story-videos`), release tag `samples`:
`winrah_story.mp4` · `phonefortress_story.mp4` · `pulse_story.mp4` · `privatediary_story.mp4`
· `trailmark_story.mp4` · `companion_story.mp4` — all 1080×1920, ~36s, Arabic VO + bilingual
captions, QR card last. Local machine only downloaded + verified (no local rendering).

## Verification status
| App | Duration | QR match | Arabic text | Sheet |
|---|---|---|---|---|
| Winrah | 36.3s | pending | pending | pending |
| Phone Fortress | pending | pending | pending | pending |
| Pulse | pending | pending | pending | pending |
| Private Diary | pending | pending | pending | pending |
| Trailmark | pending | pending | pending | pending |
| Companion | pending | pending | pending | pending |

Pending = `frames/stories/*_sheet.png` (contact sheets) + `verify_qr.py` (QR decode) still running.
Fill this table before publishing.

## Release schedule (TikTok ≤2/day per account)
- Day 1: `winrah_story.mp4` → @winrah.train (AR) · `phonefortress_story.mp4` → @phone.fortress (EN)
- Day 2: `pulse_story.mp4` → @pulse8947 · `privatediary_story.mp4` → @pulse8947 (same account, user OK)
- Day 3: `trailmark_story.mp4` · `companion_story.mp4` (channels to confirm)
- YouTube Shorts: all six, one per day, title/desc from `CAPTIONS_STORY.md`
- Facebook page `Just Found This App`: reels with QR image in post
- X: text-only ≤280 chars, no link (QR is in the video only)
- Reddit: only as a comment on a real question (r/DogBreeding for Companion, r/Journaling for PD)

## Captions
Ready in `promo/story-videos/CAPTIONS_STORY.md` per app × {TikTok, YouTube, X, FB, Reddit}.

## Rules enforced
- Always disclose: "أنا من فريق التطبيق" / "I'm on the team behind …"
- No app name where sub rules ban it (Reddit).
- X: no external links in body, ≤280 chars.
- FB: QR image in the post (text links fail).
- Winrah = Algeria only (the user fixed the Play page; promo resumed 2026-12-05).
