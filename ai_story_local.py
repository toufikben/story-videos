# -*- coding: utf-8 -*-
"""Build ONE AI story video (Winrah) from cloud-generated assets.

Cloud (free, no signup):
  - images: Pollinations.ai
  - voice: Google Translate TTS (real Arabic voice)
Local: only fast assembly (PIL text overlay + ffmpeg concat). No rendering from scratch.
"""
import os
import subprocess
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw

import story_sample as base
from ai_story import SCENES, PLAY, fetch_image, google_tts, dur

OUT = r"C:\Users\Administrator\AppData\Local\Temp\opencode\ai_build"
os.makedirs(OUT, exist_ok=True)


def make_qr_card(path):
    import qrcode
    qr = qrcode.make(PLAY).convert("RGB")
    img = Image.new("RGB", (base.W, base.H), (14, 30, 36))
    d = ImageDraw.Draw(img)
    for y in range(base.H):
        k = y / base.H
        d.line([(0, y), (base.W, y)], fill=(int(14 + 8 * k), int(30 + 18 * k), int(36 + 16 * k)))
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
        "-vf", "scale=1080:1920,fade=t=in:st=0:d=0.3",
        "-t", f"{seconds:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-ac", "2",
        "-shortest", out,
    ], check=True)


def main():
    segs = []
    for i, scene in enumerate(SCENES):
        raw = os.path.join(OUT, f"raw{i}.jpg")
        frame = os.path.join(OUT, f"frame{i}.png")
        voice = os.path.join(OUT, f"voice{i}.mp3")
        seg = os.path.join(OUT, f"seg{i}.mp4")

        if not os.path.exists(raw) or os.path.getsize(raw) < 5000:
            fetch_image(scene["prompt"], raw, seed=200 + i)
        im = Image.open(raw).convert("RGB")
        im = im.crop((0, 0, im.width, int(im.height * 0.955)))
        # caption overlay
        d = ImageDraw.Draw(im)
        # upscale to 1080x1920 before captioning so text stays sharp
        im = im.resize((base.W, base.H))
        base.draw_caption(im, scene, i, len(SCENES) + 1)
        im.save(frame)

        if not os.path.exists(voice) or os.path.getsize(voice) < 2000:
            google_tts(scene["ar"], voice)
        length = max(5.0, dur(voice) + 0.6)
        make_segment(frame, voice, length, seg)
        segs.append(seg)
        print(f"scene {i}: {length:.1f}s")

    qr_png = os.path.join(OUT, "qr_card.png")
    qr_voice = os.path.join(OUT, "voice_qr.mp3")
    qr_seg = os.path.join(OUT, "seg_qr.mp4")
    make_qr_card(qr_png)
    if not os.path.exists(qr_voice) or os.path.getsize(qr_voice) < 2000:
        google_tts("وين راه تران - مجاني على Android، الجزائر فقط.", qr_voice)
    qr_len = max(5.0, dur(qr_voice) + 0.6)
    make_segment(qr_png, qr_voice, qr_len, qr_seg)
    segs.append(qr_seg)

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
