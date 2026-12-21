"""The shared stroke (docs/HANDMADE_LIBRARY.md, "The shared stroke"): a centre line plus a tool, drawn without a project.

It is the method of engine/gx.py (a Catmull-Rom centre line, a cumulative seeded wobble, three boil variants, drawn on progressively),
extended with the four tools. In a video, marks.draw() hands the same centre lines to gx (gx._line), so they are drawn, boiled and
cut out behind the speaker like every doodle; this renderer makes the standalone files (alpha clips, the sheet, the effects).

| tool        | width at 1080 px | character                                                                     |
| marker      | 12               | 92 % opaque, ink pools where it starts and stops, dry gaps near a long end      |
| pen         | 4                | pressure: thin, thick, thin                                                     |
| pencil      | 5                | lighter, broken up by paper grain                                               |
| highlighter | 60               | chisel tip, 45 % opaque, darker where a second pass overlaps                    |"""
import math
import numpy as np, cv2
from . import core

TOOLS = {"marker": dict(w=12.0, a=0.92), "pen": dict(w=4.0, a=1.0), "pencil": dict(w=5.0, a=0.62), "highlighter": dict(w=60.0, a=0.45)}
SS = 2                                                          # supersampling of the standalone renderer


def catmull(pts, n=8):
    """a smooth centre line through the points (the same spline gx uses)"""
    P = [pts[0]] + list(pts) + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = map(np.array, (P[i - 1], P[i], P[i + 1], P[i + 2]))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(P[-2])); return np.array(out, np.float32)


def resample(pts, step=3.0):
    """points every `step` px along the line"""
    p = np.asarray(pts, np.float32); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    if d[-1] < 1e-6: return p[:1].repeat(2, 0)
    s = np.linspace(0, d[-1], max(2, int(d[-1] / step) + 1))
    return np.stack([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], 1).astype(np.float32)


def length(pts):
    p = np.asarray(pts, np.float32); return float(np.hypot(*np.diff(p, axis=0).T).sum()) if len(p) > 1 else 0.0


def wobble(pts, r, amt):
    """a low-frequency hand wobble across the line (as gx._jitter): cumulative seeded noise, pinned at both ends, smoothed"""
    a = np.array(pts, np.float32); j = np.cumsum(r.normal(0, amt, a.shape).astype(np.float32), 0)
    j -= np.linspace(0, 1, len(a))[:, None] * j[-1]; k = max(1, len(a) // 6)
    if len(a) > 3: j = cv2.GaussianBlur(j.reshape(-1, 1, 2), (1, 2 * k + 1), 0).reshape(-1, 2) * 0.6
    return a + j


def pen_speed(pts, seed, n=None):
    """the same line resampled so that a constant number of points per frame moves at pen speed: slow start, fast middle, slow end"""
    from .motion import pen
    p = resample(pts, 1.0); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = n or max(12, int(len(p) / 2.5))
    s = np.array([pen(i / (n - 1), seed) for i in range(n)]) * d[-1]
    return np.stack([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], 1).astype(np.float32)


def variants(pts, seed, amt=1.0):
    """[the line, 3 boil drawings]: the line is drawn with drawing 1 when it holds, cycling 1-2-3 when it boils"""
    r = core.rng(seed, "boil")
    return [np.asarray(pts, np.float32)] + [wobble(pts, core.rng(seed, i), amt * (0.8 + 0.4 * r.random())) for i in range(3)]


_TEX = {}
def _texture(h, w, seed):
    if (h, w, seed) not in _TEX:
        if len(_TEX) > 8: _TEX.clear()
        r = core.rng(seed, "grain"); n = r.random((h, w)).astype(np.float32)
        _TEX[(h, w, seed)] = np.clip(1 - 0.55 * cv2.GaussianBlur((n > 0.8).astype(np.float32), (0, 0), sigmaX=1.6, sigmaY=0.6), 0, 1)
    return _TEX[(h, w, seed)]


def draw(mask, pts, u, tool="marker", width=None, seed=0):
    """draw the first u (0..1) of a stroke into `mask` (float32 alpha, already SS times the frame size); pts in frame px"""
    T = TOOLS[tool]; w = (width or T["w"]) * SS; p = np.asarray(pts, np.float32) * SS
    m = max(2, int(round(len(p) * min(1.0, max(0.0, u)))))
    if u <= 0: return mask
    q = np.round(p[:m] * 16).astype(np.int32); lay = np.zeros_like(mask)
    if tool == "pen":                                           # pressure: thin, thick, thin along the whole stroke
        n = len(p)
        for i in range(m - 1):
            s = i / max(1, n - 1); wi = max(1, int(round(w * (0.45 + 0.75 * math.sin(math.pi * s)))))
            cv2.line(lay, tuple(q[i]), tuple(q[i + 1]), 1.0, wi, cv2.LINE_AA, 4)
    elif tool == "highlighter":                                 # a chisel tip: a slanted flat nib swept along the line
        nib = np.array([math.cos(math.radians(60)), math.sin(math.radians(60))]) * w / 2
        for i in range(m - 1):
            a, b = p[i], p[i + 1]
            poly = np.array([a - nib, a + nib, b + nib, b - nib]); cv2.fillConvexPoly(lay, np.round(poly * 16).astype(np.int32), 1.0, cv2.LINE_AA, 4)
    else:
        cv2.polylines(lay, [q.reshape(-1, 1, 2)], False, 1.0, max(1, int(round(w))), cv2.LINE_AA, 4)
        if tool == "marker":                                    # ink pools at the start and where the pen stops
            for e in ([0] + ([m - 1] if u >= 1 else [])):
                cv2.circle(lay, tuple(q[e]), int(w * 0.55 * 16), 1.0, -1, cv2.LINE_AA, 4)
    if tool in ("marker", "pencil"):
        tex = _texture(*mask.shape, seed)
        if tool == "pencil": lay *= 0.55 + 0.45 * tex
        elif length(p) / SS > 260:                              # dry gaps near the end of a long marker stroke
            k = max(1, int(len(p) * 0.75)); ys, xs = q[k:m, 1] // 16, q[k:m, 0] // 16
            if len(xs):
                dry = np.ones_like(mask); x0, x1, y0, y1 = xs.min() - int(w), xs.max() + int(w), ys.min() - int(w), ys.max() + int(w)
                y0, x0 = max(0, y0), max(0, x0); dry[y0:y1, x0:x1] = 0.55 + 0.45 * tex[y0:y1, x0:x1]; lay *= dry
    lay *= T["a"]
    return 1 - (1 - mask) * (1 - lay)                           # a second pass over the same place is darker


def render(strokes, t, size, ink=(248, 240, 226), boil_variant=1, blur=0.6):
    """RGBA uint8 (size = (w, h)) of a list of strokes at time t; a stroke = dict(v=[line, 3 drawings], t0, d, tool, w, seed)"""
    W, H = size; mask = np.zeros((H * SS, W * SS), np.float32); any_ = False
    for s in strokes:
        if t < s["t0"]: continue
        any_ = True; mask = draw(mask, s["v"][boil_variant], (t - s["t0"]) / s["d"], s.get("tool", "marker"), s.get("w"), s.get("seed", 0))
    if not any_: return np.zeros((H, W, 4), np.uint8)
    a = cv2.resize(mask, (W, H), interpolation=cv2.INTER_AREA)
    if blur: a = cv2.GaussianBlur(a, (0, 0), blur)
    out = np.zeros((H, W, 4), np.float32); out[..., :3] = np.array(ink, np.float32); out[..., 3] = np.clip(a, 0, 1) * 255
    return out.astype(np.uint8)
