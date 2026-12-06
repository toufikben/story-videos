"""
AI story video — Winrah only (single sample). Runs on GitHub Actions, no local rendering.
  * 5 scene images from Pollinations.ai (free, no signup)
  * real Arabic voice from Google Translate TTS (free, no signup)
  * ffmpeg slow zoom + Arabic captions shaped with HarfBuzz
  * final card: real QR generated with qrcode (never AI-generated)
Output: ai_out/winrah_ai_story.mp4
"""
import os
import subprocess
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw

import story_sample as base

W, H = 1080, 1920
IMG_W, IMG_H = 720, 1280
OUT = "ai_out"
PLAY = "https://play.google.com/store/apps/details?id=dz.winrah.trainradar"

SCENES = [
    dict(art="crowded",
         ar="سبعة صباحاً. محطة مزدحمة، والقطار تأخر.",
         en="7 AM. A crowded station. The train is late.",
         prompt=("Photorealistic cinematic photo of a crowded train station platform in "
                 "Algeria at 7am, a bearded man in his thirties wearing a dark jacket "
                 "stands in the foreground looking up, commuters waiting behind him, "
                 "warm morning light through the glass roof, documentary style, "
                 "shallow depth of field, vertical 9:16 composition, no text, no logos")),
    dict(art="board",
         ar="لوحة المحطة مطفية. ما نعرفش وين راه القطار.",
         en="The station board is dead. No idea where the train is.",
         prompt=("Photorealistic cinematic close-up of a dark unreadable train departure "
                 "board at a station, confused commuters looking up, moody blue light, "
                 "documentary photography, vertical 9:16 composition, no text, no logos")),
    dict(art="sad",
         ar="طلع القطار وسبقني بثانية. ضاع يوم كامل.",
         en="It left one second early. A whole day gone.",
         prompt=("Photorealistic cinematic scene of a lone young man standing on an empty "
                 "train platform watching a red train pull away in the distance, overcast "
                 "sky, melancholic mood, documentary photography, vertical 9:16 composition, "
                 "no text, no logos")),
    dict(art="phone",
         ar="صاحبي نصحني بتطبيق يعطي المواعيد الحقيقية وينبّه قبل المحطة.",
         en="A friend gave me an app with real times and stop alerts.",
         prompt=("Photorealistic cinematic close-up of hands holding a smartphone at a train "
                 "station, screen glowing with a simple schedule app, warm evening light, "
                 "sharp phone, blurred platform behind, documentary style, vertical 9:16 "
                 "composition, no readable text, no logos")),
    dict(art="calm",
         ar="توا نعرف متى نخرج، ونوصل في وقته. بلا ضغط.",
         en="Now I know when to leave and I arrive on time. No stress.",
         prompt=("Photorealistic cinematic photo of a calm man sitting by a train window, "
                 "morning sunlight streaming in, relaxed relieved expression, soft warm "
                 "tones, documentary photography, vertical 9:16 composition, no text, no logos")),
]


def fetch_image(prompt, path, seed):
    url = ("https://image.pollinations.ai/prompt/"
           + urllib.parse.quote(prompt)
           + f"?width={IMG_W}&height={IMG_H}&nologo=true&seed={seed}&model=flux"
           + "&referrer=story-videos")
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=150) as resp:
                data = resp.read()
            if len(data) > 5000:
                with open(path, "wb") as fh:
                    fh.write(data)
                print("image ok", os.path.basename(path), len(data))
                return
        except Exception as e:
            print("image retry", attempt, e)
            time.sleep(4 * (attempt + 1))
    raise RuntimeError("image failed: " + path)


def google_tts(text, path):
    """Real Google voice, free, no signup. Google Translate TTS endpoint."""
    url = ("https://translate.google.com/translate_tts?ie=UTF-8"
           "&client=tw-ob&tl=ar&q=" + urllib.parse.quote(text))
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = resp.read()
            if len(data) > 2000:
                with open(path, "wb") as fh:
                    fh.write(data)
                print("voice ok", os.path.basename(path), len(data))
                return
        except Exception as e:
            print("voice retry", attempt, e)
            time.sleep(3 * (attempt + 1))
    import asyncio
    import edge_tts

    async def go():
        await edge_tts.Communicate(text, "ar-DZ-AminaNeural").save(path)

    asyncio.run(go())
    print("voice fallback: edge-tts")


def dur(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path], text=True)
    return float(out.strip())


def make_qr_card(path):
    import qrcode
    qr = qrcode.make(PLAY).convert("RGB")
    img = Image.new("RGB", (W, H), (14, 30, 36))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=(int(14 + 8 * k), int(30 + 18 * k), int(36 + 16 * k)))
    d.rounded_rectangle([210, 480, 870, 1150], 34, fill=(245, 240, 230))
    img.paste(qr.resize((540, 540)), (240, 510))
    base.draw_caption(img, dict(ar="وين راه تران - مجاني على Android، الجزائر فقط.",
                                en="Winrah - free on Android, Algeria only."),
                      5, 6)
    img.save(path)


def make_segment(image, audio, seconds, out):
    subprocess.run([
        "ffmpeg", "-v", "error", "-y",
        "-loop", "1", "-framerate", "25", "-i", image,
        "-i", audio,
        "-filter_complex",
        "[0:v]scale=1180:2098,crop=1060:1882,"
        "zoompan=z='min(zoom+0.00045,1.075)':d=1:s=1080x1920:fps=25,"
        "fade=t=in:st=0:d=0.35[v]",
        "-map", "[v]", "-map", "1:a",
        "-t", f"{seconds:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-ac", "2",
        out,
    ], check=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    segs = []
    for i, scene in enumerate(SCENES):
        raw = os.path.join(OUT, f"raw{i}.jpg")
        frame = os.path.join(OUT, f"frame{i}.png")
        voice = os.path.join(OUT, f"voice{i}.mp3")
        seg = os.path.join(OUT, f"seg{i}.mp4")

        asset = os.path.join("assets", f"scene{i}.jpg")
        if os.path.exists(asset) and os.path.getsize(asset) > 5000:
            import shutil
            shutil.copyfile(asset, raw)
            print("image bundled", asset)
        else:
            fetch_image(scene["prompt"], raw, seed=100 + i)
        im = Image.open(raw).convert("RGB")
        im = im.crop((0, 0, im.width, int(im.height * 0.955)))  # drop watermark
        im.save(frame)

        google_tts(scene["ar"], voice)
        length = max(5.0, dur(voice) + 0.6)
        make_segment(frame, voice, length, seg)
        segs.append(seg)
        print(f"scene {i}: {length:.1f}s")

    qr_png = os.path.join(OUT, "qr_card.png")
    qr_voice = os.path.join(OUT, "voice_qr.mp3")
    qr_seg = os.path.join(OUT, "seg_qr.mp4")
    make_qr_card(qr_png)
    google_tts("وين راه تران - مجاني على Android، الجزائر فقط.", qr_voice)
    qr_len = max(5.0, dur(qr_voice) + 0.6)
    make_segment(qr_png, qr_voice, qr_len, qr_seg)
    segs.append(qr_seg)
    print(f"qr card: {qr_len:.1f}s")

    lst = os.path.join(OUT, "list.txt")
    with open(lst, "w") as fh:
        for s in segs:
            fh.write(f"file '{os.path.basename(s)}'\n")
    final = os.path.join(OUT, "winrah_ai_story.mp4")
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
        "-i", lst, "-c", "copy", "-movflags", "+faststart", final,
    ], check=True)
    print("DONE", final, os.path.getsize(final), round(dur(final), 2), "s")


if __name__ == "__main__":
    main()
