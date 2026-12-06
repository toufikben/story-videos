# Story videos — publish plan (v1, 2026-12-06)

Six story videos built in GitHub Actions (`toufikben/story-videos`), release tag `samples`:
`winrah_story.mp4` · `phonefortress_story.mp4` · `pulse_story.mp4` · `privatediary_story.mp4`
· `trailmark_story.mp4` · `companion_story.mp4` — all 1080×1920 H.264 + AAC, vertical, Arabic or
English voice + bilingual captions, QR card last. Local PC only downloaded + verified (no render).

## Verification status — ALL PASS ✅

| App | Duration | Size | QR match | Arabic/Latin text | Frame check |
|---|---|---|---|---|---|
| Winrah | 36.3s | 780KB | ✅ `dz.winrah.trainradar` | ✅ shaped, no tofu | ✅ contact sheet + last frame |
| Phone Fortress | 26.2s | 584KB | ✅ `com.toufikbendjeddah.phonefortress` | ✅ | ✅ last frame |
| Pulse | 26.7s | 614KB | ✅ `com.nabd.journal` | ✅ | ✅ last frame |
| Private Diary | 28.5s | 638KB | ✅ `com.app.imanotediary` | ✅ | ✅ last frame |
| Trailmark | 23.4s | 541KB | ✅ `dev.toufik.trailmark` | ✅ | ✅ last frame |
| Companion | 27.3s | 627KB | ✅ `com.toufikben.ledger` | ✅ | ✅ last frame |

Evidence: `frames/stories/*_qr.png` + `frames/stories/qr_report.json` + `*_sheet.png`.
Note: `com.nabd.journal` was previously only *inferred* from the dev page — the Pulse QR in this
video now **confirms** it (QR decoded from the actual last frame).

## Verdict
**Ready to publish.** Two caveats:
1. Artwork is programmatic flat illustration (not AI-generated art), so visuals are simple but
   clean and legible — fine for short-form, no licensing risk.
2. Winrah = Algeria only. "I'm on the team" disclosure must stay in every caption.

## Release schedule (TikTok ≤2/day per account)
- Day 1: `winrah_story.mp4` → @winrah.train (AR) · `phonefortress_story.mp4` → @phone.fortress (EN)
- Day 2: `pulse_story.mp4` → @pulse8947 · `privatediary_story.mp4` → @pulse8947 (same account, user OK)
- Day 3: `trailmark_story.mp4` · `companion_story.mp4` (channels to confirm)
- YouTube Shorts: all six, one per day, title/desc from `CAPTIONS_STORY.md`
- Facebook page `Just Found This App`: reels with QR image in the post
- X: text-only ≤280 chars, no link (QR is in the video only)
- Reddit: only as a comment on a real question (r/DogBreeding for Companion, r/Journaling for PD)

## Captions
Ready in `promo/story-videos/CAPTIONS_STORY.md` per app × {TikTok, YouTube, X, FB, Reddit}.

## Rules enforced
- Always disclose: "أنا من فريق التطبيق" / "I'm on the team behind …"
- No app name where sub rules ban it (Reddit).
- X: no external links in body, ≤280 chars.
- FB: QR image in the post (text links fail).
- Winrah = Algeria only (Play page fixed 2026-12-05; promo resumed).
