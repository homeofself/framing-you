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

def frame(spec, k):
    """spec: 'dark' | 'light' | a video path"""
    if spec in ("dark", "light"): return _procedural(spec, k)
    if not os.path.isabs(spec):                          # the creator's backgrounds folder first, then the video's assets
        p = os.path.join(config.profile_path(config.S("backgrounds.folder")), spec)
        spec = p if os.path.exists(p) else os.path.join(config.ASSETS, spec)
    return _video(spec, k)
