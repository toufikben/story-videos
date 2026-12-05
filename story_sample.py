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


def _shape_fallback(s):
    if not arabic_reshaper:
        return s
    return get_display(arabic_reshaper.reshape(s))


def measure(draw, text, font, rtl):
    if rtl and HAS_RAQM:
        return draw.textlength(text, font=font, direction="rtl", language="ar")
    if rtl:
        return draw.textlength(_shape_fallback(text), font=font)
    return draw.textlength(text, font=font)


def draw_line(draw, xy, text, font, fill, rtl):
    if rtl and HAS_RAQM:
        draw.text(xy, text, font=font, fill=fill, anchor="mm",
                  direction="rtl", language="ar")
    elif rtl:
        draw.text(xy, _shape_fallback(text), font=font, fill=fill, anchor="mm")
    else:
        draw.text(xy, text, font=font, fill=fill, anchor="mm")


def wrap(draw, text, font, maxw, rtl):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if measure(draw, test, font, rtl) <= maxw or not cur:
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


def art_qr(d, img, qr):
    card = (W - 620) // 2
    d.rounded_rectangle([card - 34, 690, card + 654, 1384], 34, fill=CREAM)
    d.paste_image = None
    img.paste(qr.resize((560, 560)), (card + 22, 724))


def draw_caption(img, scene, idx, total):
    d = ImageDraw.Draw(img)
    ar_f = ImageFont.truetype(AR_FONT_PATH, 60)
    en_f = ImageFont.truetype(LAT_FONT_PATH, 34)

    ar_lines = wrap(d, scene["ar"], ar_f, W - 190, True)
    en_lines = wrap(d, scene["en"], en_f, W - 210, False)

    # anchor block bottom at y=1630 (above TikTok UI), grow upwards
    y_en = 1618
    for line in reversed(en_lines[-2:]):
        draw_line(d, (W // 2, y_en), line, en_f, MUTED, False)
        y_en -= 46
    y_ar = y_en - 26
    for line in reversed(ar_lines):
        draw_line(d, (W // 2, y_ar), line, ar_f, CREAM, True)
        y_ar -= 76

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
        art_qr(d, img, qr_img)
    else:
        ART[scene["art"]](d)
    draw_caption(img, scene, idx, total)
    img.save(path)


def tts(text, path):
    try:
        import asyncio
        import edge_tts

        async def go():
            await edge_tts.Communicate(text, VOICE, rate="+4%").save(path)

        asyncio.run(go())
        if os.path.getsize(path) > 1200:
            return
    except Exception as e:
        print("edge-tts failed:", e)
    from gtts import gTTS
    gTTS(text=text, lang="ar").save(path)


def dur(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path], text=True)
    return float(out.strip())


def main():
    os.makedirs("out", exist_ok=True)
    import qrcode
    qr_img = qrcode.make(PLAY).convert("RGB")

    segs = []
    total = len(SCENES)
    for i, scene in enumerate(SCENES):
        png = f"out/f{i}.png"
        mp3 = f"out/s{i}.mp3"
        mp4 = f"out/seg{i}.mp4"
        build_frame(scene, qr_img, i, total, png)
        tts(scene["ar"], mp3)
        d = max(3.4, dur(mp3) + 0.7)
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", png, "-i", mp3,
             "-t", f"{d:.2f}", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "23", "-pix_fmt", "yuv420p", "-r", "25",
             "-c:a", "aac", "-b:a", "128k", "-ac", "2", "-shortest",
             "-vf", "scale=1080:1920,fade=t=in:st=0:d=0.28",
             mp4], check=True)
        segs.append(mp4)
        print("scene", i, "ok", round(d, 2), "s")

    with open("out/list.txt", "w") as fh:
        for s in segs:
            fh.write(f"file '{os.path.basename(s)}'\n")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
         "-i", "out/list.txt", "-c", "copy",
         "-movflags", "+faststart", "out/story_sample.mp4"], check=True)
    print("DONE", os.path.getsize("out/story_sample.mp4"),
          round(dur("out/story_sample.mp4"), 2), "s")


if __name__ == "__main__":
    main()
