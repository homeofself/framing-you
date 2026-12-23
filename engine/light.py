"""A flash of light on a cut (looks.flash): for a few frames the new shot comes out of light, then it is gone. Drawn here, not a file, so it is the
same on every computer. It lies over the picture and the graphics, under the captions. Only on a change of section, and rarely.

  edge   light that comes in from one corner and leaves along a slanted line
  soft   round spots of light out of focus, drifting apart
  white  the whole frame, for a cut that has to be felt"""
import functools
import numpy as np, cv2
import config

W, H, FPS = config.W, config.H, config.FPS
KINDS = ("edge", "soft", "white")
FRAMES = {"edge": 7, "soft": 8, "white": 4}
FADE = {"edge": (1.0, 0.86, 0.62, 0.40, 0.22, 0.10, 0.03), "soft": (0.95, 0.88, 0.70, 0.50, 0.32, 0.18, 0.08, 0.03), "white": (0.92, 0.50, 0.20, 0.06)}
WARM, HOT = np.array((1.0, 0.86, 0.66), np.float32), np.array((1.0, 0.985, 0.95), np.float32)
Q = 4                                                       # light has no detail: drawn small, then enlarged


@functools.lru_cache(8)
def _grid():
    y, x = np.mgrid[0:H // Q, 0:W // Q].astype(np.float32); return x * Q / W, y * Q / H


def _edge(i, side):
    x, y = _grid(); x = x if side else 1 - x; d = 0.82 * x + 0.42 * y                  # 0 at the corner the light comes from
    reach = 1.05 - 0.13 * i; a = np.clip((reach - d) / 0.55, 0, 1) ** 1.4; streak = np.exp(-((d - reach + 0.16) / 0.10) ** 2) * 0.55
    return np.clip(a + streak * (i < 5), 0, 1), np.clip(a * 1.25, 0, 1)


def _soft(i, seed):
    r = np.random.default_rng(seed); a = np.zeros((H // Q, W // Q), np.float32)
    for _ in range(13):
        cx, cy, rad, v = r.uniform(-0.05, 1.05), r.uniform(-0.05, 1.05), r.uniform(0.07, 0.24), r.uniform(0.25, 0.75); k = 1 + 0.05 * i
        p = (int((0.5 + (cx - 0.5) * k) * W / Q), int((0.5 + (cy - 0.5) * k) * H / Q)); one = np.zeros_like(a); cv2.circle(one, p, int(rad * W / Q * (1 + 0.06 * i)), 1.0, -1, cv2.LINE_AA); a = 1 - (1 - a) * (1 - v * one)
    a = cv2.GaussianBlur(a, (0, 0), 7 + 1.5 * i); veil = 0.55 * max(0.0, 1 - i / 4); a = 1 - (1 - a) * (1 - veil); return a, a


def frame(kind, i, seed=1):
    """the light i frames after the cut -> (colour premultiplied, opacity) or None"""
    if not 0 <= i < FRAMES[kind]: return None
    f = FADE[kind][i]
    if kind == "white": a = np.full((H, W, 1), f, np.float32); return HOT * a, a
    a, hot = _edge(i, seed % 2) if kind == "edge" else _soft(i, seed)
    a, hot = (cv2.GaussianBlur(cv2.resize(v.astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), Q * 1.5) for v in (a, hot))
    a = np.clip(a, 0, 1)[..., None] * f; hot = np.clip(hot, 0, 1)[..., None]; return (WARM * (1 - hot) + HOT * hot) * a, a


def at(k, flashes):
    """the light over output frame k; flashes = TL.WIN["flash"] = [{t, kind, seed}]"""
    for w in flashes or ():
        i = k - int(round(w["t"] * FPS))
        if 0 <= i < FRAMES[w["kind"]]: return frame(w["kind"], i, int(w.get("seed", 1)))
    return None
