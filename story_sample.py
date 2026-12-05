"""
Story video generator (runs on GitHub Actions, NOT locally).
Story: a commuter's bad day -> using Winrah indirectly -> calm result.
Scenes are drawn with PIL (illustration cards), voiced with edge-tts (Arabic),
merged with ffmpeg. Output: out/story_sample.mp4 (1080x1920).
"""
import os, subprocess, json, math

from PIL import Image, ImageDraw, ImageFont, ImageFilter
import arabic_reshaper
from bidi.algorithm import get_display

W, H = 1080, 1920
BG = (18, 38, 44)
AMBER = (235, 158, 63)
TERRA = (196, 98, 60)
CREAM = (245, 240, 230)
MUTED = (148, 178, 186)
PLAY = "https://play.google.com/store/apps/details?id=dz.winrah.trainradar"

SCENES = [
    dict(art="station", ar="سبعة صباحاً. محطة مزدحمة، والقطار تأخر.",
         en="7 AM. A crowded station. The train is late."),
    dict(art="board", ar="اللوحة مطفية… ما نعرفش أين القطار.",
         en="The board is off. No idea where the train is."),
    dict(art="sad", ar="طلع القطار وسبقني بثانية. رجع يوم كامل ضاع.",
         en="It left a second early. A whole day lost."),
    dict(art="phone", ar="صاحبي نصحني بتطبيق يعطيني المواعيد وينبّهني قبل المحطة.",
         en="A friend suggested an app with real times and stop alerts."),
    dict(art="calm", ar="الحين نعرف متى نخرج، ونوصل في وقت. بلا ضغط.",
         en="Now I know when to leave and arrive on time. No stress."),
    dict(art="qr", ar="وين راه تران — مجاني على Android، الجزائر فقط.",
         en="Winrah - free on Android, Algeria only."),
]


def find_fonts():
    ar = None
    try:
        out = subprocess.check_output(["fc-list", ":lang=ar", "file"], text=True)
        for line in out.splitlines():
            p = line.split(":")[0].strip()
            if p.endswith((".ttf", ".otf")) and "Bold" not in p:
                ar = p
                break
    except Exception:
        pass
    ar = ar or "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    latin = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    if not os.path.exists(latin):
        latin = ar
    return ar, latin


AR_FONT, LAT_FONT = find_fonts()


def shape(s):
    return get_display(arabic_reshaper.reshape(s))


def bg_card():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        c = (int(18 + 10 * k), int(38 + 14 * k), int(44 + 12 * k))
        d.line([(0, y), (W, y)], fill=c)
    return img


def art_station(d):
    d.rectangle([120, 1150, 960, 1170], fill=MUTED)              # platform
    d.rounded_rectangle([220, 950, 860, 1120], 24, fill=TERRA)   # train body
    d.rectangle([260, 990, 460, 1060], fill=CREAM)               # windows
    d.rectangle([500, 990, 700, 1060], fill=CREAM)
    d.rectangle([740, 990, 820, 1060], fill=CREAM)
    for cx in (330, 520, 720):
        d.ellipse([cx, 1100, cx + 60, 1160], fill=(30, 30, 34))
    d.rectangle([820, 500, 860, 950], fill=MUTED)                # pole
    d.ellipse([740, 420, 940, 500], fill=AMBER)                  # clock
    d.line([840, 460, 840, 430], fill=BG, width=6)
    d.line([840, 460, 870, 460], fill=BG, width=6)


def art_board(d):
    d.rounded_rectangle([160, 780, 920, 1180], 24, outline=MUTED, width=8)
    for i, y in enumerate((860, 960, 1060)):
        d.line([240, y, 700, y], fill=(60, 86, 92), width=14)
        d.line([760, y, 840, y], fill=(60, 86, 92), width=14)
    d.line([300, 700, 540, 840], fill=TERRA, width=18)
    d.line([540, 840, 780, 700], fill=TERRA, width=18)


def art_sad(d):
    cx, cy = W // 2, 980
    d.ellipse([cx - 90, cy - 220, cx + 90, cy - 40], fill=MUTED)        # head
    d.rounded_rectangle([cx - 150, cy - 20, cx + 150, cy + 320], 90, fill=(70, 96, 102))  # body
    d.arc([cx - 60, cy - 140, cx + 60, cy - 60], 200, 340, fill=BG, width=8)  # frown
    for i in range(10):                                                # rain
        x = 140 + i * 90
        d.line([x, 420, x - 30, 620], fill=(70, 110, 120), width=6)


def art_phone(d):
    d.rounded_rectangle([360, 700, 720, 1340], 60, outline=CREAM, width=10)
    d.rounded_rectangle([400, 760, 680, 1200], 20, fill=(22, 46, 54))
    d.rounded_rectangle([450, 830, 630, 930], 20, fill=AMBER)      # app card
    d.ellipse([505, 848, 575, 912], fill=BG)
    d.rectangle([530, 862, 550, 898], fill=AMBER)
    d.ellipse([515, 890, 535, 906], fill=AMBER)
    d.ellipse([545, 890, 565, 906], fill=AMBER)
    d.ellipse([640, 620, 700, 680], fill=AMBER)                    # alert dot
    d.arc([560, 1240, 720, 1330], 180, 300, fill=MUTED, width=8)


def art_calm(d):
    d.ellipse([700, 520, 900, 720], fill=AMBER)                    # sun
    d.rectangle([0, 1200, W, 1290], fill=MUTED)                    # ground
    d.rounded_rectangle([260, 1020, 760, 1180], 24, fill=(70, 140, 120))  # train
    d.rectangle([300, 1050, 460, 1110], fill=CREAM)
    d.rectangle([500, 1050, 660, 1110], fill=CREAM)
    for cx in (360, 520, 660):
        d.ellipse([cx, 1160, cx + 50, 1210], fill=(30, 30, 34))


def art_qr(d, qr_img):
    card = (W - 620) // 2
    d.rounded_rectangle([card - 30, 760, card + 650, 1400], 30, fill=CREAM)
    qr_img = qr_img.resize((560, 560))
    d._image.paste(qr_img, (card + 20, 800))


def draw_texts(d, scene):
    ar_f = ImageFont.truetype(AR_FONT, 58)
    en_f = ImageFont.truetype(LAT_FONT, 36)
    ar = shape(scene["ar"])
    # wrap arabic by measuring
    words = ar.split(" ")
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=ar_f) <= W - 200:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    y = 1700
    for line in reversed(lines):
        d.text((W // 2, y), line, font=ar_f, fill=CREAM, anchor="mm")
        y -= 72
    # english subtitle
    en_words = scene["en"].split(" ")
    en_lines, cur = [], ""
    for w in en_words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=en_f) <= W - 220:
            cur = test
        else:
            en_lines.append(cur)
            cur = w
    en_lines.append(cur)
    yy = 1780
    for line in en_lines[:2]:
        d.text((W // 2, yy), line, font=en_f, fill=MUTED, anchor="mm")
        yy += 46


def build_frame(scene, qr_img, path):
    img = bg_card()
    d = ImageDraw.Draw(img)
    {"station": art_station, "board": art_board, "sad": art_sad,
     "phone": art_phone, "calm": art_calm}.get(scene["art"], lambda dd: None)(d)
    if scene["art"] == "qr":
        art_qr(d, qr_img)
    draw_texts(d, scene)
    img.save(path)


def tts(text, path):
    try:
        import edge_tts, asyncio
        async def go():
            await edge_tts.Communicate(text, "ar-DZ-AminaNeural").save(path)
        asyncio.run(go())
        if os.path.getsize(path) > 1000:
            return
    except Exception as e:
        print("edge-tts failed:", e)
    from gtts import gTTS
    gTTS(text=text, lang="ar").save(path)


def dur(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "default=noprint_wrappers=1:nokey=1", path], text=True)
    return float(out.strip())


def main():
    os.makedirs("out", exist_ok=True)
    import qrcode
    qr_img = qrcode.make(PLAY).convert("RGB")
    segs = []
    for i, scene in enumerate(SCENES):
        png = f"out/f{i}.png"
        mp3 = f"out/s{i}.mp3"
        mp4 = f"out/seg{i}.mp4"
        build_frame(scene, qr_img, png)
        tts(scene["ar"], mp3)
        d = max(3.2, dur(mp3) + 0.6)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", png, "-i", mp3,
                        "-t", f"{d:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest",
                        "-vf", "scale=1080:1920", mp4], check=True)
        segs.append(mp4)
    with open("out/list.txt", "w") as fh:
        for s in segs:
            fh.write(f"file '{os.path.basename(s)}'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                    "-i", "out/list.txt", "-c", "copy", "out/story_sample.mp4"], check=True)
    print("DONE", os.path.getsize("out/story_sample.mp4"))


if __name__ == "__main__":
    main()
