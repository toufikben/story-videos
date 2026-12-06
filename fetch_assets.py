# -*- coding: utf-8 -*-
"""Fetch the 5 Winrah scene images locally (HTTP download only) into assets/."""
import os
import time

from ai_story import SCENES, fetch_image

os.makedirs("assets", exist_ok=True)
for i, scene in enumerate(SCENES):
    dst = os.path.join("assets", f"scene{i}.jpg")
    if os.path.exists(dst) and os.path.getsize(dst) > 5000:
        print("skip", dst)
        continue
    for attempt in range(8):
        try:
            fetch_image(scene["prompt"], dst, seed=300 + i)
            break
        except RuntimeError:
            print(f"outer retry {attempt} for scene{i}; waiting 45s")
            time.sleep(45)
    print("got", dst, os.path.getsize(dst))
    time.sleep(20)
print("ALL_DONE")
