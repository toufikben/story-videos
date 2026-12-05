"""
Story video generator v2 (runs on GitHub Actions, NOT locally).

Fixes vs v1:
  - Real Arabic shaping via HarfBuzz (Pillow + libraqm, direction="rtl"),
    with arabic_reshaper/bidi only as a fallback.
  - Correct wrapping: logical text wrapped first, shaping applied per line.
  - Captions moved out of TikTok's bottom UI dead zone (kept above y=1650).
  - Explicit Arabic font discovery (Noto Sans Arabic / Naskh / Kufi).

Output: out/story_sample.mp4 (1080x1920 H.264 + AAC)
"""
import os
import re
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageFilter, features

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
except Exception:  # pragma: no cover
    arabic_reshaper = None
    get_display = None

W, H = 1080, 1920
BG_TOP = (14, 30, 36)
BG_BOT = (22, 48, 54)
AMBER = (235, 158, 63)
TERRA = (196, 98, 60)
CREAM = (245, 240, 230)
MUTED = (140, 172, 180)
GREEN = (86, 168, 140)
DARK = (12, 22, 26)

PLAY = "https://play.google.com/store/apps/details?id=dz.winrah.trainradar"
VOICE = "ar-DZ-AminaNeural"

SCENES = [
    dict(art="station",
         ar="سبعة صباحاً. محطة مزدحمة، والقطار تأخر.",
         en="7 AM. A crowded station. The train is late."),
    dict(art="board",
         ar="لوحة المحطة مطفية. ما نعرفش وين راه القطار.",
         en="The station board is dead. No idea where the train is."),
    dict(art="sad",
         ar="طلع القطار وسبقني بثانية. ضاع يوم كامل.",
         en="It left one second early. A whole day gone."),
    dict(art="phone",
         ar="صاحبي نصحني بتطبيق يعطي المواعيد الحقيقية وينبّه قبل المحطة.",
         en="A friend gave me an app with real times and stop alerts."),
    dict(art="calm",
         ar="توا نعرف متى نخرج، ونوصل في وقته. بلا ضغط.",
         en="Now I know when to leave and I arrive on time. No stress."),
    dict(art="qr",
         ar="وين راه تران — مجاني على Android، الجزائر فقط.",
         en="Winrah - free on Android, Algeria only."),
]

HAS_RAQM = False
try:
    HAS_RAQM = features.check("raqm")
except Exception:
    HAS_RAQM = False


def _arabic_candidates():
    found = []
    try:
        out = subprocess.check_output(["fc-list", ":lang=ar", "file"], text=True)
        for line in out.splitlines():
            p = line.split(":")[0].strip()
            if p.lower().endswith((".ttf", ".otf")):
                found.append(p)
    except Exception:
        pass
    # Windows / dev-machine fonts (no fc-list there); layout can still be
    # pre-checked locally even though shaping needs raqm on the runner.
    for win in ("C:/Windows/Fonts/segoeui.ttf",
                "C:/Windows/Fonts/trado.ttf",
                "C:/Windows/Fonts/arial.ttf"):
        if os.path.exists(win):
            found.append(win)
    preferred = []
    for kw in ("NotoSansArabic-Regular", "NotoNaskhArabic-Regular",
               "NotoKufiArabic-Regular", "NotoSansArabicUI", "Amiri-Regular",
               "NotoSansArabic"):
        for p in found:
            if kw.lower() in os.path.basename(p).lower() and p not in preferred:
                preferred.append(p)
    for p in found:
        if p not in preferred and "bold" not in os.path.basename(p).lower():
            preferred.append(p)
    fallback = [
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    return preferred + [p for p in fallback if p not in preferred]


CANDS = _arabic_candidates()
AR_FONT_PATH = CANDS[0] if CANDS else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
LAT_FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
if not os.path.exists(LAT_FONT_PATH):
    LAT_FONT_PATH = AR_FONT_PATH

print("raqm:", HAS_RAQM, "| arabic font:", AR_FONT_PATH)
print("latin font:", LAT_FONT_PATH)

AR_FONT = ImageFont.truetype(AR_FONT_PATH, 58)
LAT_FONT = ImageFont.truetype(LAT_FONT_PATH, 33)


def _shape_fallback(s):
    if not arabic_reshaper:
        return s
    return get_display(arabic_reshaper.reshape(s))


ARABIC_RANGES = (
    (0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF),
    (0xFB50, 0xFDFF), (0xFE70, 0xFEFF),
)


def char_class(ch):
    """'ar' | 'la' | 'neu' for one character.

    'neu' (spaces, hyphens, em dashes, dots, digits-punctuation) is drawn with
    the Latin font, which is guaranteed to carry those glyphs — the Arabic
    Noto subset does not, and that is what produced tofu boxes.
    """
    cp = ord(ch)
    for lo, hi in ARABIC_RANGES:
        if lo <= cp <= hi:
            return "ar"
    if ch.isascii() and (ch.isalnum() or ch in "@#&%$"):
        return "la"
    if ch.isspace():
        return "neu"
    if ch.isalnum():
        return "la"
    return "neu"


def split_runs(text):
    """Split a line into [(chunk, cls)] at every script boundary."""
    runs = []
    for ch in text:
        c = char_class(ch)
        if runs and runs[-1][1] == c:
            runs[-1][0] += ch
        else:
            runs.append([ch, c])
    # merge whitespace-only runs into their neighbours to avoid stray gaps
    return [(t, c) for t, c in runs if t]


def _seg_width(draw, text, cls):
    if cls == "ar":
        if HAS_RAQM:
            return draw.textlength(text, font=AR_FONT, direction="rtl",
                                   language="ar")
        return draw.textlength(_shape_fallback(text), font=AR_FONT)
    return draw.textlength(text, font=LAT_FONT)


def line_width(draw, text):
    return sum(_seg_width(draw, t, c) for t, c in split_runs(text))


def _draw_run(draw, x, y, chunk, cls, fill):
    """Draw one run ending at x (right-aligned), return its advance width."""
    if cls == "ar" and chunk.strip():
        if HAS_RAQM:
            draw.text((x, y), chunk, font=AR_FONT, fill=fill,
                      anchor="rm", direction="rtl", language="ar")
        else:
            draw.text((x, y), _shape_fallback(chunk), font=AR_FONT,
                      fill=fill, anchor="rm")
    elif chunk.strip():
        draw.text((x, y), chunk, font=LAT_FONT, fill=fill, anchor="rm")
    # whitespace runs are drawn as a space so gaps survive between scripts
    if not chunk.strip():
        draw.text((x, y), " ", font=LAT_FONT, fill=fill, anchor="rm")


def draw_mixed(draw, y, text, fill, anchor_right=None):
    """Draw one line, choosing a font per script run."""
    segs = split_runs(text)
    total = sum(_seg_width(draw, t, c) for t, c in segs)
    x = (anchor_right if anchor_right is not None else W // 2 + total / 2)
    for chunk, cls in segs:
        w = _seg_width(draw, chunk, cls)
        _draw_run(draw, x, y, chunk, cls, fill)
        x -= w


def draw_plain(draw, y, text, fill):
    draw.text((W // 2, y), text, font=LAT_FONT, fill=fill, anchor="mm")


def wrap(draw, text, maxw, rtl):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if line_width(draw, test) <= maxw or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def bg_card():
    img = Image.new("RGB", (W, H), BG_TOP)
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=(
            int(BG_TOP[0] + (BG_BOT[0] - BG_TOP[0]) * k),
            int(BG_TOP[1] + (BG_BOT[1] - BG_TOP[1]) * k),
            int(BG_TOP[2] + (BG_BOT[2] - BG_TOP[2]) * k),
        ))
    return img


# ---------------------------------------------------------------- artwork ----
def art_station(d):
    d.rectangle([90, 1090, 990, 1112], fill=(58, 82, 88))          # platform edge
    d.rounded_rectangle([200, 900, 880, 1075], 26, fill=TERRA)      # train body
    d.rounded_rectangle([232, 936, 452, 1004], 10, fill=CREAM)
    d.rounded_rectangle([472, 936, 692, 1004], 10, fill=CREAM)
    d.rounded_rectangle([712, 936, 848, 1004], 10, fill=CREAM)
    for cx in (300, 500, 700):
        d.ellipse([cx, 1055, cx + 62, 1117], fill=DARK)
        d.ellipse([cx + 18, 1073, cx + 44, 1099], fill=(70, 72, 76))
    d.rectangle([870, 560, 908, 900], fill=(58, 82, 88))            # pole
    d.ellipse([760, 470, 1010, 560], fill=AMBER)                    # clock face
    d.line([885, 515, 885, 480], fill=BG_TOP, width=7)
    d.line([885, 515, 918, 528], fill=BG_TOP, width=7)
    for i, cx in enumerate((150, 250, 350)):                        # crowd dots
        r = 18 + i * 3
        d.ellipse([cx - r, 1140, cx + r, 1140 + 2 * r], fill=(64, 92, 98))


def art_board(d):
    d.rounded_rectangle([130, 700, 950, 1120], 26, fill=(20, 40, 46),
                        outline=(70, 100, 106), width=8)
    for y in (790, 890, 990):
        d.rectangle([210, y, 690, y + 26], fill=(54, 78, 84))
        d.rectangle([740, y, 870, y + 26], fill=(54, 78, 84))
    d.rectangle([210, 1070, 870, 1082], fill=(44, 66, 72))
    # cracked / dead screen
    d.line([420, 720, 540, 860], fill=TERRA, width=12)
    d.line([540, 860, 470, 1000], fill=TERRA, width=10)
    d.line([540, 860, 660, 940], fill=TERRA, width=8)
    # question marks
    qf = ImageFont.truetype(LAT_FONT_PATH, 92)
    d.text((845, 640), "?", font=qf, fill=AMBER)
    qf2 = ImageFont.truetype(LAT_FONT_PATH, 64)
    d.text((930, 690), "?", font=qf2, fill=MUTED)


def art_sad(d):
    cx, cy = W // 2, 950
    d.ellipse([cx - 88, cy - 250, cx + 88, cy - 74], fill=(74, 104, 110))
    d.rounded_rectangle([cx - 150, cy - 60, cx + 150, cy + 300], 100,
                        fill=(52, 78, 84))
    d.arc([cx - 52, cy - 200, cx + 52, cy - 110], 200, 340, fill=BG_TOP, width=9)
    d.ellipse([cx - 52, cy - 190, cx - 32, cy - 170], fill=BG_TOP)
    d.ellipse([cx + 32, cy - 190, cx + 52, cy - 170], fill=BG_TOP)
    for i in range(14):                                             # rain
        x = 60 + i * 72
        d.line([x, 320, x - 34, 560], fill=(60, 96, 104), width=6)
    for i, cx2 in enumerate((190, 300)):                            # puddle
        d.ellipse([cx2, 1290, cx2 + 200, 1340], fill=(46, 74, 80))


def art_phone(d):
    d.rounded_rectangle([350, 640, 730, 1300], 64, fill=DARK,
                        outline=(96, 128, 134), width=10)
    d.rounded_rectangle([392, 712, 688, 1214], 24, fill=(24, 50, 58))
    d.rounded_rectangle([428, 760, 652, 890], 22, fill=AMBER)       # alert card
    d.rounded_rectangle([452, 790, 628, 806], 8, fill=(120, 78, 30))
    d.rounded_rectangle([452, 826, 560, 840], 7, fill=(150, 100, 40))
    for i, y in enumerate((930, 1010, 1090)):                       # rows
        d.rounded_rectangle([428, y, 652, y + 44], 12, fill=(38, 68, 76))
        d.ellipse([440, y + 10, 464, y + 34], fill=GREEN)
    d.ellipse([560, 560, 640, 640], fill=TERRA)                     # badge
    d.ellipse([584, 584, 616, 616], fill=CREAM)
    d.line([700, 660, 700, 600], fill=(96, 128, 134), width=8)      # antenna
    d.arc([660, 566, 740, 646], 200, 340, fill=(96, 128, 134), width=7)


def art_calm(d):
    d.ellipse([740, 560, 950, 770], fill=AMBER)
    d.rectangle([0, 1210, W, 1300], fill=(58, 86, 92))
    d.rounded_rectangle([210, 1010, 830, 1190], 26, fill=GREEN)
    d.rounded_rectangle([250, 1046, 470, 1114], 10, fill=CREAM)
    d.rounded_rectangle([500, 1046, 720, 1114], 10, fill=CREAM)
    d.rounded_rectangle([740, 1046, 800, 1114], 10, fill=CREAM)
    for cx in (330, 540, 740):
        d.ellipse([cx, 1170, cx + 58, 1228], fill=DARK)
    d.line([300, 950, 300, 1010], fill=(58, 86, 92), width=8)
    d.ellipse([268, 880, 332, 944], fill=CREAM)                     # bud symbol
    d.line([300, 944, 300, 1010], fill=GREEN, width=8)
    for i, x in enumerate((880, 940)):                              # check marks
        d.line([x, 900, x + 22, 930], fill=GREEN, width=9)
        d.line([x + 22, 930, x + 62, 866], fill=GREEN, width=9)


ART = {"station": art_station, "board": art_board, "sad": art_sad,
       "phone": art_phone, "calm": art_calm}


def art_qr(img, qr):
    card = (W - 600) // 2
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([card - 34, 620, card + 634, 1314], 34, fill=CREAM)
    img.paste(qr.resize((540, 540)), (card + 20, 654))


def draw_caption(img, scene, idx, total):
    d = ImageDraw.Draw(img)

    ar_lines = wrap(d, scene["ar"], W - 190, True)
    en_lines = wrap(d, scene["en"], W - 210, False)

    # anchor block bottom at y=1520 (TikTok's caption bar + action rail
    # cover roughly the bottom fifth of a 1920px frame)
    y_en = 1524
    for line in reversed(en_lines[-2:]):
        draw_plain(d, y_en, line, MUTED)
        y_en -= 44
    y_ar = y_en - 30
    for line in reversed(ar_lines):
        draw_mixed(d, y_ar, line, CREAM, anchor_right=W - 95)
        y_ar -= 74

    # scene progress dots at top
    dot_y = 150
    gap = 34
    start = W // 2 - (total - 1) * gap // 2
    for i in range(total):
        c = AMBER if i == idx else (54, 82, 88)
        r = 7 if i == idx else 6
        d.ellipse([start + i * gap - r, dot_y - r, start + i * gap + r, dot_y + r],
                  fill=c)

    # thin brand bar
    d.rectangle([0, 0, W, 8], fill=AMBER)


def build_frame(scene, qr_img, idx, total, path):
    img = bg_card()
    d = ImageDraw.Draw(img)
    if scene["art"] == "qr":
        art_qr(img, qr_img)
    else:
        ART[scene["art"]](d)
    draw_caption(img, scene, idx, total)
    img.save(path)


def tts(text, path, voice=VOICE):
    lang = "ar" if voice.startswith("ar") else "en"
    try:
        import asyncio
        import edge_tts

        async def go():
            await edge_tts.Communicate(text, voice, rate="+4%").save(path)

        asyncio.run(go())
        if os.path.getsize(path) > 1200:
            return
    except Exception as e:
        print("edge-tts failed:", e)
    from gtts import gTTS
    gTTS(text=text, lang=lang).save(path)


def dur(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path], text=True)
    return float(out.strip())


def build_app(key, cfg):
    """Build one app's story video. Returns output path."""
    import qrcode

    outdir = os.path.join("out", key)
    os.makedirs(outdir, exist_ok=True)

    play = f"https://play.google.com/store/apps/details?id={cfg['package']}"
    qr_img = qrcode.make(play).convert("RGB")
    voice = cfg.get("voice", VOICE)
    scenes = cfg["scenes"]
    total = len(scenes)
    lang = cfg.get("lang", "ar")

    segs = []
    for i, scene in enumerate(scenes):
        png = os.path.join(outdir, f"f{i}.png")
        mp3 = os.path.join(outdir, f"s{i}.mp3")
        mp4 = os.path.join(outdir, f"seg{i}.mp4")
        build_frame(scene, qr_img, i, total, png)
        # voice the language the story is in; scene keeps both ar + en fields
        narr = scene.get(lang) or scene.get("ar") or scene.get("en") or ""
        tts(narr, mp3, voice)
        d = max(3.4, dur(mp3) + 0.7)
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", png, "-i", mp3,
             "-t", f"{d:.2f}", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "23", "-pix_fmt", "yuv420p", "-r", "25",
             "-c:a", "aac", "-b:a", "128k", "-ac", "2", "-shortest",
             "-vf", "scale=1080:1920,fade=t=in:st=0:d=0.28",
             mp4], check=True)
        segs.append(mp4)
        print(f"[{key}] scene {i} ok {round(d, 2)}s")

    lst = os.path.join(outdir, "list.txt")
    with open(lst, "w") as fh:
        for s in segs:
            fh.write(f"file '{os.path.basename(s)}'\n")
    outfile = os.path.join(outdir, f"{key}_story.mp4")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
         "-i", lst, "-c", "copy", "-movflags", "+faststart", outfile],
        check=True)
    print(f"DONE {outfile}", os.path.getsize(outfile),
          round(dur(outfile), 2), "s")
    return outfile


def main():
    import argparse
    import json

    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="stories.json")
    ap.add_argument("--app", default="all",
                    help="app key from stories.json, or 'all', or 'sample'")
    args = ap.parse_args()

    os.makedirs("out", exist_ok=True)

    if args.app == "sample":
        # legacy single-story mode (Winrah, defined inline above)
        import qrcode
        qr_img = qrcode.make(PLAY).convert("RGB")
        segs = []
        total = len(SCENES)
        for i, scene in enumerate(SCENES):
            png, mp3, mp4 = f"out/f{i}.png", f"out/s{i}.mp3", f"out/seg{i}.mp4"
            build_frame(scene, qr_img, i, total, png)
            tts(scene["ar"], mp3, VOICE)
            d = max(3.4, dur(mp3) + 0.7)
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", png,
                 "-i", mp3, "-t", f"{d:.2f}", "-c:v", "libx264",
                 "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
                 "-r", "25", "-c:a", "aac", "-b:a", "128k", "-ac", "2",
                 "-shortest", "-vf", "scale=1080:1920,fade=t=in:st=0:d=0.28",
                 mp4], check=True)
            segs.append(mp4)
            print("scene", i, "ok", round(d, 2), "s")
        with open("out/list.txt", "w") as fh:
            for s in segs:
                fh.write(f"file '{os.path.basename(s)}'\n")
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
             "-i", "out/list.txt", "-c", "copy", "-movflags", "+faststart",
             "out/story_sample.mp4"], check=True)
        print("DONE", os.path.getsize("out/story_sample.mp4"),
              round(dur("out/story_sample.mp4"), 2), "s")
        return

    with open(args.config, encoding="utf-8") as fh:
        stories = json.load(fh)

    keys = list(stories) if args.app == "all" else [args.app]
    for k in keys:
        if k not in stories:
            raise SystemExit(f"unknown app '{k}'; have {list(stories)}")
        build_app(k, stories[k])


if __name__ == "__main__":
    main()
