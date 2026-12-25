"""Backgrounds for the background layouts (X.background): a dark or light paper that moves a little (texture, a slow drifting
light, fine grain), or the creator's own video (any file, e.g. from <profile>/backgrounds/), looped and cover-fitted.
Deterministic: every frame k always gives the same picture."""
import os, subprocess, zlib
import numpy as np, cv2
import config

W, H = config.W, config.H
_cache = {}

def _paper(seed):
    r = np.random.default_rng(seed)
    fib = cv2.GaussianBlur(r.standard_normal((H // 2, W // 2)).astype(np.float32), (0, 0), 1.2)
    fib = cv2.resize(fib, (W, H), interpolation=cv2.INTER_LINEAR)
    cloud = cv2.resize(cv2.GaussianBlur(r.standard_normal((H // 16, W // 16)).astype(np.float32), (0, 0), 3), (W, H), interpolation=cv2.INTER_CUBIC)
    return fib, cloud

def _procedural(kind, k):
    key = ("p", kind)
    if key not in _cache:
        fib, cloud = _paper(11 if kind == "dark" else 12)
        base = np.array([17, 16, 15] if kind == "dark" else [234, 230, 222], np.float32) / 255
        tex = (fib * (0.018 if kind == "dark" else 0.022) + cloud * (0.03 if kind == "dark" else 0.025))[..., None]
        yy, xx = np.mgrid[0:H * 2, 0:W * 2].astype(np.float32)
        blob = np.exp(-(((xx - W) / (0.55 * W)) ** 2 + ((yy - H) / (0.45 * H)) ** 2))[..., None].astype(np.float32)   # a soft light, twice the frame
        _cache[key] = (base, tex, blob)
    base, tex, blob = _cache[key]
    t = k / config.FPS; ox = int(W / 2 + 0.22 * W * np.sin(t * 0.21)); oy = int(H / 2 + 0.18 * H * np.cos(t * 0.17))
    light = blob[oy:oy + H, ox:ox + W] * (np.array([0.05, 0.04, 0.03], np.float32) if kind == "dark" else np.array([0.03, 0.03, 0.035], np.float32))
    g = np.random.default_rng(1000 + k).standard_normal((H // 2, W // 2)).astype(np.float32)
    grain = cv2.resize(g, (W, H), interpolation=cv2.INTER_NEAREST)[..., None] * 0.012
    sign = 1 if kind == "dark" else -1
    return np.clip(base + tex + sign * light + grain, 0, 1)

def _video(path, k):
    key = ("v", path)
    if key not in _cache:
        cache = os.path.join("assets", f"bg_{zlib.crc32(path.encode()) % 10**8}_{W}x{H}.rgb")
        os.makedirs("assets", exist_ok=True)
        if not os.path.exists(cache):
            vf = f"fps={config.FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},format=rgb24"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-t", "30", "-vf", vf, "-f", "rawvideo", cache], check=True)
        _cache[key] = np.memmap(cache, np.uint8, "r").reshape(-1, H, W, 3)
    fr = _cache[key]; return fr[k % len(fr)].astype(np.float32) / 255

def clip(path):
    """a B-roll clip as frames in its own size (kept in assets/, so any frame can be read at once) -> array [frame, h, w, 3]"""
    key = ("c", path)
    if key not in _cache:
        import cv2 as cv
        cap = cv.VideoCapture(path); w, h = int(cap.get(cv.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv.CAP_PROP_FRAME_HEIGHT)); cap.release()
        cache = os.path.join("assets", f"half_{zlib.crc32((path + str(os.path.getmtime(path))).encode()) % 10**8}_{w}x{h}.rgb"); os.makedirs("assets", exist_ok=True)
        if not os.path.exists(cache):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", f"fps={config.FPS},format=rgb24", "-f", "rawvideo", cache + ".part"], check=True); os.replace(cache + ".part", cache)
        _cache[key] = np.memmap(cache, np.uint8, "r").reshape(-1, h, w, 3)
    return _cache[key]

def _cover(im, w, h):
    """im fitted over w x h, the middle kept"""
    k = max(w / im.shape[1], h / im.shape[0]); cw, ch = min(im.shape[1], int(round(w / k))), min(im.shape[0], int(round(h / k))); x, y = (im.shape[1] - cw) // 2, (im.shape[0] - ch) // 2
    return cv2.resize(np.ascontiguousarray(im[y:y + ch, x:x + cw]), (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255

def card(w):
    """the paper under a card of X.half -> (paper with the card's shadow, None, x0, y0, x1, y1, the card's rounded shape)"""
    L = int(w["cut"]); key = ("plate", w["paper"], L); x0, y0, x1, y1 = int(0.065 * W), int(0.095 * L), W - int(0.065 * W), L - int(0.065 * L)
    if key not in _cache:
        import library, look_surfaces
        P = library.background(w["paper"], 0, W, H) if library.has("backgrounds", w["paper"]) else look_surfaces.own("paper"); P = np.array(P, np.float32)
        m = np.zeros((H, W), np.uint8); r = 26; cv2.rectangle(m, (x0 + r, y0), (x1 - r, y1), 255, -1); cv2.rectangle(m, (x0, y0 + r), (x1, y1 - r), 255, -1)
        for cx in (x0 + r, x1 - r):
            for cy in (y0 + r, y1 - r): cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
        m = m.astype(np.float32) / 255; sh = np.roll(cv2.GaussianBlur(m, (0, 0), 16), 10, 0)[..., None]
        _cache[key] = (P * (1 - 0.38 * sh), m[y0:y1, x0:x1, None])
    return (_cache[key][0], None, x0, y0, x1, y1, _cache[key][1])

def half(w, k):
    """the upper half of X.half at frame k: the clip over the whole half, or as a card on a paper of the library (w["paper"])"""
    fr = clip(w["bg"]); im = fr[min(len(fr) - 1, max(0, k - int(round(w["t0"] * config.FPS))))]; L = int(w["cut"])
    if not w.get("paper"): out = np.zeros((H, W, 3), np.float32); out[:L] = _cover(im, W, L); out[L:L + 2] = out[L - 1]; return out      # its last row goes on under the soft edge (2 px), or black would mix in as a thin line
    P, _, x0, y0, x1, y1, m = card(w); out = P.copy(); out[y0:y1, x0:x1] = _cover(im, x1 - x0, y1 - y0) * m + out[y0:y1, x0:x1] * (1 - m); return out

def frame(spec, k):
    """spec: 'dark' | 'light' | a video path"""
    if spec in ("dark", "light"): return _procedural(spec, k)
    if not os.path.isabs(spec):                          # the creator's backgrounds folder first, then the video's assets
        p = os.path.join(config.profile_path(config.S("backgrounds.folder")), spec)
        spec = p if os.path.exists(p) else os.path.join(config.ASSETS, spec)
    return _video(spec, k)
