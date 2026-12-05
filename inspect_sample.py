import json, os, subprocess, sys

SRC = r"C:\Users\Administrator\AppData\Local\Temp\opencode\story_sample.mp4"
OUT = r"C:\Users\Administrator\Documents\Default Project\promo\story-videos\frames"
os.makedirs(OUT, exist_ok=True)

def probe(p):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,nb_frames",
        "-show_entries", "format=duration,size,bit_rate",
        "-of", "json", p], text=True)
    return json.loads(out)

def audio(p):
    try:
        out = subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "a:0",
            "-show_entries", "stream=codec_name,channels,sample_rate",
            "-of", "json", p], text=True)
        return json.loads(out)
    except Exception as e:
        return {"error": str(e)}

info = probe(SRC)
au = audio(SRC)
dur = float(info["format"]["duration"])

# 4 evenly spaced frames, small size (fast)
times = [0.6, dur * 0.3, dur * 0.62, dur - 0.6]
shots = []
for i, t in enumerate(times):
    png = os.path.join(OUT, f"story_{i:02d}.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", SRC,
                    "-frames:v", "1", "-vf", "scale=540:-1", png], check=True)
    shots.append(png)

report = {
    "src": SRC,
    "size_mb": round(os.path.getsize(SRC) / 1048576, 2),
    "duration_s": round(dur, 2),
    "video": info["streams"][0],
    "audio": au,
    "frames": shots,
}
with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as fh:
    json.dump(report, fh, indent=2, ensure_ascii=False)
print(json.dumps(report, indent=2, ensure_ascii=True))
