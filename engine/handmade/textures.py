"""Paper, grain and dust (docs/HANDMADE_LIBRARY.md §2-3), from seeded noise. Frames for code, seamless loops for videos.

    import handmade as H
    img = H.textures.paper("kraft", 1080, 1920, seed)                    # uint8 RGB
    H.textures.paper_loop("paper.mp4", "card", "9:16", seed)             # 25 s seamless loop: a background (X.background(bg=...))
    H.textures.grain_loop("grain.mp4", "9:16", seed)                     # mid-grey grain for an "overlay" blend (another editor)
    H.textures.dust_loop("dust.mp4", "9:16", seed)                       # light dust and hairs on black, for a "screen" blend
    out = H.textures.grain(img, k, seed); out = H.textures.dust(out, k, seed)     # the same, applied to a frame in code

Paper kinds: card, kraft, newsprint, wall; dark=True for the dark version; `base` overrides the colour (e.g. the creator's palette)."""
import math
import numpy as np, cv2
from . import core

FPS = core.FPS
PAPER = {"card": ((238, 232, 220), (40, 38, 36)), "kraft": ((196, 160, 118), (78, 60, 42)),
         "newsprint": ((226, 223, 212), (52, 52, 50)), "wall": ((216, 210, 200), (46, 46, 50))}


def paper(kind="card", w=1080, h=1920, seed=0, base=None, dark=False, fold=False):
    """a sheet of paper: noise at three scales (fibres ~2 px, blotches ~40 px, tone ~300 px), 200-600 faint fibres, a 6 % vignette,
    optionally a fold line (a soft highlight next to a soft shadow)"""
    r = core.rng(seed, "paper", kind, int(dark)); col = np.array(base or PAPER[kind][1 if dark else 0], np.float32)
    lum = 1.0 + 0.030 * (core.noise2d(h, w, 2, r) - 0.5) * 2 + 0.018 * (core.noise2d(h, w, 40, r) - 0.5) * 2 + 0.030 * (core.noise2d(h, w, 300, r) - 0.5) * 2
    if kind == "wall":                                               # a painted wall: long roller streaks
        st = cv2.resize(r.random((8, max(2, w // 40))).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC); lum += 0.03 * (st - 0.5)
    if kind == "newsprint":                                          # fine grey specks
        lum -= 0.10 * (r.random((h, w)) > 0.9985)
    fib = np.zeros((h, w), np.float32); n = int(r.integers(200, 601) * (w * h) / (1080 * 1920))
    for _ in range(n * (2 if kind == "kraft" else 1)):
        x, y = r.uniform(0, w), r.uniform(0, h); L = r.uniform(8, 40); a = r.uniform(0, math.pi); c = r.uniform(-1, 1) * 0.6
        pts = [(x + L * t * math.cos(a) + c * L * t * t * math.sin(a), y + L * t * math.sin(a) - c * L * t * t * math.cos(a)) for t in np.linspace(-0.5, 0.5, 6)]
        cv2.polylines(fib, [np.round(np.array(pts) * 16).astype(np.int32).reshape(-1, 1, 2)], False, float(r.choice([-1, 1]) * r.uniform(0.03, 0.08)), 1, cv2.LINE_AA, 4)
    lum += fib
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); d = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)) / math.sqrt(2)
    lum *= 1 - 0.06 * d ** 2
    if fold:
        a = r.uniform(-0.3, 0.3); c0 = r.uniform(0.35, 0.65) * h; dist = (yy - c0) * math.cos(a) - (xx - w / 2) * math.sin(a)
        lum += 0.05 * np.exp(-((dist + 6) / 5) ** 2) - 0.07 * np.exp(-((dist - 7) / 8) ** 2)
    return np.clip(col[None, None, :] * lum[..., None], 0, 255).astype(np.uint8)


def grain_field(h, w, k, seed, cycle=12):
    """per-frame grain, 1-2 px, about -1..1; seeded by the frame number (a cycle of `cycle` drawings keeps loops small)"""
    r = core.rng(seed, "grain", int(k % cycle)); g = r.normal(0, 1, (h // 2 + 1, w // 2 + 1)).astype(np.float32)
    return np.clip(cv2.resize(g, (w + 2, h + 2), interpolation=cv2.INTER_LINEAR)[:h, :w] * 0.7, -2.5, 2.5)


# grain is always a mid-grey layer put over the picture with the Overlay blend mode at 15 % opacity (the owner's rule, 21 Dec 2026)
GRAIN_OPACITY = 0.15
GRAIN_CONTRAST = 0.28                        # how far the layer itself swings from mid-grey, so it still reads at 15 %


def grain_layer(h, w, k, seed=0, cycle=12):
    """the grain layer of frame k: float grey (h x w) around 0.5 (0.5 changes nothing under Overlay)"""
    return np.clip(0.5 + grain_field(h, w, k, seed, cycle) * GRAIN_CONTRAST, 0, 1)


def grain(img, k, seed=0, opacity=GRAIN_OPACITY, cycle=12):
    """grain on an RGB frame: Overlay blend of the grain layer at `opacity` (15 %)"""
    g = grain_layer(img.shape[0], img.shape[1], k, seed, cycle)[..., None]; x = img.astype(np.float32) / 255
    over = np.where(x < 0.5, 2 * x * g, 1 - 2 * (1 - x) * (1 - g))
    return np.clip((x + (over - x) * opacity) * 255 + 0.5, 0, 255).astype(np.uint8)


def dust_layer(h, w, k, seed=0, loop=None, density=1.0):
    """float alpha (h x w) of dust at frame k: 2-6 specks per frame living 1-3 frames, a thin curved hair every 3-6 s.
    loop = the loop length in frames (births wrap around, so the loop is seamless)"""
    a = np.zeros((h, w), np.float32); sc = w / 1080
    for b in range(k - 2, k + 1):                                    # specks born in the last 3 frames that are still alive
        bb = b % loop if loop else b; r = core.rng(seed, "dust", int(bb))
        for _ in range(int(r.integers(2, 7) * density)):
            life = int(r.integers(1, 4)); x, y = r.uniform(0, w), r.uniform(0, h); rad = r.uniform(0.8, 2.6) * sc; op = r.uniform(0.25, 0.7)
            if b + life > k: cv2.circle(a, (int(x * 16), int(y * 16)), max(1, int(rad * 16)), float(op), -1, cv2.LINE_AA, 4)
    period = 112; slot = (k % loop if loop else k) // period                     # one hair per 4.5 s, at a seeded moment in its slot
    r = core.rng(seed, "hair", int(slot)); at = slot * period + int(r.integers(0, period - 4))
    if at <= (k % loop if loop else k) < at + int(r.integers(2, 5)):
        x, y = r.uniform(0.1, 0.9) * w, r.uniform(0.1, 0.9) * h; L = r.uniform(60, 180) * sc; a0 = r.uniform(0, math.pi); c = r.uniform(-1.5, 1.5)
        pts = [(x + L * t * math.cos(a0 + c * t), y + L * t * math.sin(a0 + c * t)) for t in np.linspace(0, 1, 24)]
        cv2.polylines(a, [np.round(np.array(pts) * 16).astype(np.int32).reshape(-1, 1, 2)], False, float(r.uniform(0.35, 0.6)), max(1, int(sc)), cv2.LINE_AA, 4)
    return cv2.GaussianBlur(a, (0, 0), 0.6)


def dust(img, k, seed=0, light=True, loop=None):
    """dust on an RGB frame: light specks (screen) on dark footage, dark specks (multiply) on light footage"""
    a = dust_layer(img.shape[0], img.shape[1], k, seed, loop)[..., None]; x = img.astype(np.float32)
    out = x + (255 - x) * a * 0.8 if light else x * (1 - a * 0.7)
    return np.clip(out, 0, 255).astype(np.uint8)


def _size(fmt): return core.SIZES[fmt] if isinstance(fmt, str) else tuple(fmt)


def paper_loop(path, kind="card", fmt="9:16", seed=0, seconds=25.0, dark=False, base=None, step=3, fold=False):
    """a seamless loop of paper that feels filmed, not printed: a slow light flicker (±1.5 % exposure) and grain (Overlay, 15 %), both
    moving on held frames (a new drawing every `step` frames)"""
    w, h = _size(fmt); n = int(round(seconds * FPS)); p = paper(kind, w, h, seed, base, dark, fold).astype(np.float32)
    r = core.rng(seed, "flicker"); ph = r.uniform(0, 2 * math.pi, 3); wr = core.Writer(path, w, h, "cycle", crf=21)
    for k in range(n):
        kh = k - k % step; u = kh / n
        ex = 1 + 0.015 * (0.6 * math.sin(2 * math.pi * 3 * u + ph[0]) + 0.3 * math.sin(2 * math.pi * 7 * u + ph[1]) + 0.1 * math.sin(2 * math.pi * 13 * u + ph[2]))
        wr.write(grain(np.clip(p * ex, 0, 255).astype(np.uint8), kh // step, seed, cycle=5))
    return wr.close()


def grain_loop(path, fmt="9:16", seed=0, seconds=25.0):
    """the grain layer as a video, for an editor: put it over the footage with blend mode Overlay at 15 % opacity.
    12 drawings cycling, so the file stays small"""
    w, h = _size(fmt); n = int(round(seconds * FPS)); wr = core.Writer(path, w, h, "cycle", crf=24)
    for k in range(n):
        v = (grain_layer(h, w, k, seed) * 255 + 0.5).astype(np.uint8); wr.write(np.repeat(v[..., None], 3, 2))
    return wr.close()


def dust_loop(path, fmt="9:16", seed=0, seconds=25.0, light=True):
    """dust and hairs: light on black (screen blend) or dark on white (multiply), seamless over `seconds`"""
    w, h = _size(fmt); n = int(round(seconds * FPS)); wr = core.Writer(path, w, h, "mp4", crf=24)
    for k in range(n):
        a = dust_layer(h, w, k, seed, n)[..., None]
        wr.write(np.repeat((a * 255 if light else 255 - a * 200), 3, 2).clip(0, 255))
    return wr.close()
