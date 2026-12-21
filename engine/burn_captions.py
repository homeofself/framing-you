"""Captions only: the creator's video exactly as it is (no zoom, grade, graphics, music or loudness change) with the caption
PNGs from captions.py on top, the original audio copied untouched -> OUT/<name>_captions.mp4 (the SRT is already in OUT).
usage: burn_captions.py [--preview k1,k2,...]   (--preview writes preview/<k>.jpg frames instead of the video)"""
import os, sys, json, subprocess
import numpy as np, cv2
import config
import timeline as TL
from src import read_frames, SRC, W, H
from compose_io import to_yuv420

CAPS = json.load(open("captions.json"))
# shots with no face (a screen recording, an app interface): busy pictures, so the caption gets a wider, darker soft shadow
# (part of the caption graphic; the footage itself is never darkened or blurred)
FACELESS = set(json.load(open("faceless.json"))) if os.path.exists("faceless.json") else set()
_cache = {}
def _halo(rgb, a):
    pad = 40; A = np.pad(a[..., 0], pad); C = np.pad(rgb, ((pad, pad), (pad, pad), (0, 0)))
    s = cv2.GaussianBlur(cv2.dilate(A, np.ones((9, 9), np.uint8)), (0, 0), 14) * 0.75
    out_a = a_tot = A + s * (1 - A)
    out_rgb = C * (A / np.maximum(a_tot, 1e-6))[..., None]                 # text over a black halo
    return out_rgb, out_a[..., None], pad
def cap(k):
    for c in CAPS:
        if c["f0"] <= k < c["f1"]:
            if c["png"] not in _cache:
                _cache.clear(); im = cv2.imread(c["png"], cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
                rgb, a, pad = im[..., 2::-1].copy(), im[..., 3:4].copy(), 0
                if c.get("run") in FACELESS: rgb, a, pad = _halo(rgb, a)
                _cache[c["png"]] = (rgb, a, pad)
            rgb, a, pad = _cache[c["png"]]
            if k == c["f0"]: a = a * (0.35 if c.get("acc") == "big" else 0.6)     # the same soft first frame as in the edits
            return rgb, a, c["x"] - pad, c["y"] - pad
    return None
def over(F, k):
    q = cap(k)
    if q:
        rgb, a, x0, y0 = q; h, w = a.shape[:2]
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        reg = F[ys:ye, xs:xe]; aa = a[ys - y0:ye - y0, xs - x0:xe - x0]
        F[ys:ye, xs:xe] = rgb[ys - y0:ye - y0, xs - x0:xe - x0] * aa + reg * (1 - aa)
    return F

if "--preview" in sys.argv:
    os.makedirs("preview", exist_ok=True)
    for k in map(int, sys.argv[sys.argv.index("--preview") + 1].split(",")):
        F = over(next(iter(read_frames(k, 1, "cam"))).copy(), k)
        cv2.imwrite(f"preview/{k:05d}.jpg", (np.clip(F, 0, 1)[..., ::-1] * 255).astype(np.uint8))
    sys.exit()

os.makedirs(config.OUT, exist_ok=True)
dst = os.path.join(config.OUT, f"{config.NAME}_captions.mp4")
tag = ["-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", str(config.FPS), *tag,
       "-i", "-", "-i", SRC, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high",
       "-pix_fmt", "yuv420p", *tag, "-c:a", "copy", "-movflags", "+faststart", "-t", f"{TL.END:.3f}", dst]
enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for k, F in enumerate(read_frames(0, TL.N, "cam")):
    enc.stdin.write(to_yuv420(np.clip(over(F, k), 0, 1), seed=k * 2 + 1))
enc.stdin.close(); enc.wait(); print("captions burnt:", dst, TL.N, "frames")
