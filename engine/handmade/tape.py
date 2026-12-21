"""Tape (docs/HANDMADE_LIBRARY.md §5): a strip of 180-320 x 60-80 px, 55-75 % opaque, tinted, with torn zig-zag ends from noise, faint
wrinkles along its length and a 2 px shadow. It is slapped on (2 frames with a small overshoot, a tape sound).

    import handmade as H
    t = H.tape.strip(seed, id="t1", tint="beige")                  # RGBA PIL image
    im = H.tape.on(H.torn.photo(pic, seed), seed, corners=("tl", "tr"))   # tape over two corners of a picture (RGBA, padded)"""
import math
import numpy as np, cv2
from PIL import Image
from . import core

TINTS = {"beige": (232, 220, 190), "white": (246, 244, 238), "grey": (205, 205, 200)}


def strip(seed=0, id="tape", length=None, width=None, tint="beige", opacity=None):
    r = core.rng(seed, "tape", id); L = int(length or r.integers(180, 321)); Wd = int(width or r.integers(60, 81))
    col = np.array(TINTS.get(tint, tint) if isinstance(tint, str) else tint, np.float32); op = float(opacity or r.uniform(0.55, 0.75))
    pad = 6; W, H = L + 2 * pad, Wd + 2 * pad; a = np.zeros((H, W), np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ends = [core.smooth_noise(Wd, 4, r, 1) * 0.5 + (np.arange(Wd) % 2) * 0.0 for _ in range(2)]
    zz = [np.abs(((np.arange(Wd) + r.uniform(0, 8)) % 8) - 4) * r.uniform(1.0, 1.8) + 3 * e for e in ends]   # the zig-zag of a torn end
    yi = np.clip(yy.astype(int) - pad, 0, Wd - 1)
    inside = (yy >= pad) & (yy < pad + Wd) & (xx >= pad + zz[0][yi]) & (xx <= pad + L - 1 - zz[1][yi])
    a[inside] = 1.0
    a = cv2.GaussianBlur(a, (0, 0), 0.6)
    wr = 1 + 0.06 * core.smooth_noise(H, 6, r, 2)[:, None] + 0.035 * np.sin(xx / r.uniform(18, 40) + yy / 90)    # wrinkles along it
    rgb = np.clip(col[None, None] * wr[..., None] * (1 + 0.03 * (core.noise2d(H, W, 3, r)[..., None] - 0.5)), 0, 255)
    sh = np.roll(cv2.GaussianBlur(a, (0, 0), 1.5), 2, 0) * 0.25
    al = a * op; tot = al + sh * (1 - al)
    out = np.concatenate([rgb * (al / np.maximum(tot, 1e-4))[..., None], tot[..., None] * 255], 2)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def on(pic, seed=0, corners=("tl", "tr"), id="tape", tint="beige"):
    """tape over the corners of a picture (RGBA PIL image): returns a larger RGBA with the tape on top"""
    r = core.rng(seed, "tape-on", id); w, h = pic.size; pad = 110; out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    out.alpha_composite(pic, (pad, pad))
    pos = {"tl": (0.0, 0.0, -1), "tr": (1.0, 0.0, 1), "bl": (0.0, 1.0, 1), "br": (1.0, 1.0, -1), "t": (0.5, 0.0, 0), "b": (0.5, 1.0, 0)}
    for i, c in enumerate(corners):
        fx, fy, sg = pos[c]; t = strip(seed, f"{id}:{c}", length=int(r.integers(170, 240)), tint=tint)
        ang = (sg * r.uniform(32, 48) if sg else r.uniform(-6, 6)); t = t.rotate(ang, resample=Image.BICUBIC, expand=True)
        cx = pad + fx * w + (r.uniform(-14, 14) if sg else r.uniform(-60, 60)); cy = pad + fy * h + r.uniform(-8, 8)
        out.alpha_composite(t, (int(cx - t.size[0] / 2), int(cy - t.size[1] / 2)))
    return out.crop(out.getbbox())
