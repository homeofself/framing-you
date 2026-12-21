"""Per run: the exact canvas frames used later (cam: full frame; split: the split canvas) -> ProRes 422 HQ, the matte
input. Everything that needs the speaker's cutout uses these same pixels with the alpha from the same frame."""
import subprocess, os, numpy as np
from timeline import RUNS as _ALL
import os as _os
_ONLY = _os.environ.get('RUNS_ONLY', '').split()
RUNS = [r for r in _ALL if not _ONLY or r['id'] in _ONLY]
from timeline import src_frame
from src import read_frames, ranges_from_frames, W, H
os.makedirs("matte", exist_ok=True)
for r in RUNS:
    frames = [src_frame(k) for k in range(r["f0"], r["f1"])]
    out = f"matte/{r['id']}_in.mov"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{W}x{H}", "-r", "25", "-i", "-",
        "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-colorspace", "bt709", out], stdin=subprocess.PIPE)
    n = 0
    for st, cnt in ranges_from_frames(frames):
        for fr in read_frames(st, cnt, r["layout"]):
            enc.stdin.write((np.clip(fr, 0, 1) * 65535 + 0.5).astype(np.uint16).tobytes()); n += 1
    enc.stdin.close(); enc.wait()
    print(r["id"], r["layout"], n, "frames ->", out, flush=True)
