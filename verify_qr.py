# -*- coding: utf-8 -*-
"""Decode the QR on the last card of each story video and compare to the
expected Play URL. Runs on the finished MP4s (single ffmpeg frame extraction
per video + cv2 decode)."""
import json
import os
import subprocess

import cv2

SRC = r"C:\Users\Administrator\AppData\Local\Temp\opencode\stories"
FRAMES = r"C:\Users\Administrator\Documents\Default Project\promo\story-videos\frames\stories"

EXPECT = {
    "winrah": "dz.winrah.trainradar",
    "phonefortress": "com.toufikbendjeddah.phonefortress",
    "pulse": "com.nabd.journal",
    "privatediary": "com.app.imanotediary",
    "trailmark": "dev.toufik.trailmark",
    "companion": "com.toufikben.ledger",
}

def dur(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path], text=True)
    return float(out.strip())

results = {}
for key, pkg in EXPECT.items():
    mp4 = os.path.join(SRC, f"{key}_story.mp4")
    if not os.path.exists(mp4):
        results[key] = {"error": "missing mp4"}
        continue
    d = dur(mp4)
    png = os.path.join(FRAMES, f"{key}_qr.png")
    # last card: the QR card is the final scene; sample at duration - 1.5s
    t = max(0.5, d - 1.5)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}",
                    "-i", mp4, "-frames:v", "1", "-vf", "scale=540:-1",
                    png], check=True)
    img = cv2.imread(png)
    val, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
    ok = pkg in (val or "")
    results[key] = {
        "duration_s": round(d, 2),
        "qr": val or None,
        "expected": pkg,
        "match": ok,
    }
    print(f"{key}: {'OK ' if ok else 'FAIL'} qr={val} dur={round(d,2)}s")

with open(os.path.join(FRAMES, "qr_report.json"), "w", encoding="utf-8") as fh:
    json.dump(results, fh, indent=2, ensure_ascii=False)
