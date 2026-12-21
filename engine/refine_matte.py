"""Matte refinement. The u2net matte can also take dark ceilings next to the hair, headrests or furniture beside the
head. Above the shoulder line the matte is limited to a head shape built from the face box (YuNet, every frame, smoothed
over time); outside it, only skin regions that reach down to the shoulder line survive (raised hands and arms stay).
In a very close shot the head shape reaches the top of the frame and can keep a piece of what hangs behind the hair;
matte_plate.py takes that out again (style key matte.background_check).
Output: matte/<RID>_alpha.npy (uint8, frames x 1920 x 1080)."""
import json, numpy as np, cv2
from matte_read import read_alpha, read_rgb
from scipy.ndimage import median_filter, gaussian_filter1d
from timeline import RUNS as _ALL
import os as _os
_ONLY = _os.environ.get('RUNS_ONLY', '').split()
RUNS = [r for r in _ALL if not _ONLY or r['id'] in _ONLY]
import config
import matte_plate
H, W = config.H, config.W
F = json.load(open("faces.json"))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def smooth_boxes(boxes):
    b = np.array([bx[:4] for bx in boxes], np.float32)
    b = median_filter(b, size=(5, 1), mode="nearest")
    return gaussian_filter1d(b, 1.2, axis=0, mode="nearest")

def _ell(cx, cy, a, b, feather):
    d = np.sqrt(((xx - cx) / a) ** 2 + ((yy - cy) / b) ** 2)
    return np.clip((1 - d) * min(a, b) / feather + 0.5, 0, 1)

def head_mask(x, y, w, h, feather=16.0):
    """cranium (wide, up to the hair top) + face/jaw (narrower) + neck column; everything below the shoulder line"""
    cx = x + w / 2
    cran = _ell(cx, y + 0.28 * h, 0.68 * w, 0.82 * h, feather)
    jaw = _ell(cx, y + 0.60 * h, 0.57 * w, 0.62 * h, feather)
    ys = y + 1.12 * h
    neck = np.clip((0.40 * w - np.abs(xx - cx)) / feather + 0.5, 0, 1) * (yy > y + 0.85 * h)
    below = np.clip((yy - ys) / 40.0, 0, 1)
    return np.maximum.reduce([cran, jaw, neck, below]), below

def skin(rgb):
    ycc = cv2.cvtColor((np.clip(rgb, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2YCrCb)
    Y, Cr, Cb = ycc[..., 0], ycc[..., 1], ycc[..., 2]
    return ((Cr > 135) & (Cr < 180) & (Cb > 80) & (Cb < 130) & (Y > 50))

for r in RUNS:
    rid = r["id"]; boxes = smooth_boxes(F[rid]); n = len(F[rid])
    out = np.lib.format.open_memmap(f"matte/{rid}_alpha.npy", "w+", np.uint8, (n, H, W)); k = 0
    for a, rgb in zip(read_alpha(f"matte/{rid}_alpha.mov"), read_rgb(f"matte/{rid}_in.mov")):
        x, y, w, h = boxes[k]
        hm, below = head_mask(x, y, w, h)
        outside = (a > 0.3) & (hm < 0.98)
        ys = y + 1.12 * h
        keep = np.zeros((H, W), np.float32)
        if outside.any():
            sk = (skin(rgb) & outside).astype(np.uint8)
            sk = cv2.morphologyEx(sk, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            nl, lab, st, _ = cv2.connectedComponentsWithStats(sk, 8)
            big = np.zeros_like(sk)
            for i in range(1, nl):
                bottom = st[i, cv2.CC_STAT_TOP] + st[i, cv2.CC_STAT_HEIGHT]
                if st[i, cv2.CC_STAT_AREA] > 900 and bottom >= ys - 10: big[lab == i] = 1   # hands/arms reach the shoulder line
            keep = cv2.GaussianBlur(cv2.dilate(big, np.ones((15, 15), np.uint8)).astype(np.float32), (0, 0), 4)
        m = np.maximum(hm, keep)
        out[k] = np.clip(a * m * 255 + 0.5, 0, 255).astype(np.uint8)
        k += 1
    out.flush(); print(rid, k, "frames refined", flush=True)

matte_plate.run([r["id"] for r in RUNS], [r["id"] for r in _ALL], {r["id"]: smooth_boxes(F[r["id"]]) for r in _ALL},
                on=str(config.S("matte.background_check", "auto")).lower() not in ("off", "false"))
