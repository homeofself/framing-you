"""Hand-drawn marks (docs/HANDMADE_LIBRARY.md §1): each one is a few strokes whose shape, wobble and timing come from the creator's seed
and the mark's id. A mark is drawn on at pen speed in 0.25-0.9 s (longer marks take longer), then it holds or boils.

Making a mark (coordinates in frame px; 9:16 doodles use the band above the head, y ~120-420):

    m = H.marks.arrow((260, 380), (760, 240))       # also: circle, underline, highlight, scribble, tick, cross, bracket, box, burst

In a video's edit.py (drawn by gx, behind the speaker, boiling with the handmade motion when it is on):

    import handmade as H
    H.marks.put(T("this"), T("next"), H.marks.arrow((260, 380), (760, 240)), name="arrow")
    sc = gx.scene(T("a"), T("b"), "scene"); H.marks.draw(sc, H.marks.circle(540, 260, 180, 70), T("word"), col=1)   # into a gx scene

As a standalone transparent clip (another editor, a HyperFrames composition):

    H.marks.clip("arrow.mov", [H.marks.arrow((60, 200), (560, 80))], size=(640, 300), tool="marker", seconds=2.0)

Every function takes `seed` (the creator's seed, core.client_seed) and `id` (any text; the same id gives the same drawing)."""
import math
import numpy as np
from . import core, stroke, motion

FPS = core.FPS


def _t(len_px):
    """pen time of a stroke: 0.25-0.9 s, longer strokes take longer"""
    return float(np.clip(0.25 + len_px / 1500.0, 0.25, 0.9))


def _mark(kind, parts, tool, r):
    """parts: [(centre line, start offset s, speed factor)] -> a mark; each stroke gets its pen-speed points and its duration"""
    out, total = [], 0.0
    for pts, t0, sp in parts:
        L = stroke.length(pts); d = _t(L) * sp; sd = int(r.integers(1 << 30))
        out.append(dict(pts=stroke.pen_speed(pts, sd), t=float(t0), d=d, seed=sd, len=L)); total = max(total, t0 + d)
    allp = np.concatenate([s["pts"] for s in out]); box = (*allp.min(0), *allp.max(0))
    return dict(kind=kind, strokes=out, tool=tool, dur=total, box=tuple(float(v) for v in box))


def _seq(lines, r, gap=(0.04, 0.10)):
    """strokes one after another, with a short pen lift between them"""
    t, parts = 0.0, []
    for pts, sp in lines:
        parts.append((pts, t, sp)); t += _t(stroke.length(pts)) * sp + float(r.uniform(*gap))
    return parts


def _R(seed, id, kind, args):
    return core.rng(int(seed), id if id is not None else f"{kind}:{','.join(f'{a:.0f}' if isinstance(a, (int, float)) else str(a) for a in args)}")


def arrow(p0, p1, seed=0, id=None, style="curved", tool="marker"):
    """a curved shaft (one bend, 10-30 % off the straight line), the pen lifts 2 frames, then a head of two short strokes at 25-40°.
    style: curved | straight (a slight bend) | loop (one loop in the shaft)"""
    r = _R(seed, id, "arrow", (*p0, *p1, style)); a, b = np.array(p0, float), np.array(p1, float); L = float(np.hypot(*(b - a)))
    n = np.array([-(b - a)[1], (b - a)[0]]) / max(L, 1e-6); side = r.choice([-1, 1])
    bend = (r.uniform(0.03, 0.07) if style == "straight" else r.uniform(0.10, 0.30)) * L * side
    c = (a + b) / 2 + n * bend + (b - a) * r.uniform(-0.12, 0.12)
    tt = np.linspace(0, 1, 60)[:, None]; shaft = (1 - tt) ** 2 * a + 2 * (1 - tt) * tt * c + tt ** 2 * b
    if style == "loop":                                         # a small loop near the middle of the shaft
        i = 28; m = shaft[i]; rad = max(18.0, L * 0.07); tan = shaft[i + 1] - shaft[i - 1]; ang = math.atan2(tan[1], tan[0])
        loop = [m + rad * np.array([math.cos(ang - math.pi / 2 * side + s * side), math.sin(ang - math.pi / 2 * side + s * side)]) + rad * np.array([math.cos(ang + math.pi / 2 * side), math.sin(ang + math.pi / 2 * side)])
                for s in np.linspace(0, 2 * math.pi, 22)]
        shaft = np.concatenate([shaft[:i], np.array(loop), shaft[i:]])
    shaft = stroke.catmull(shaft[::3].tolist() + [shaft[-1].tolist()], 6) if style != "loop" else shaft
    tan = shaft[-1] - shaft[-4]; ang = math.atan2(tan[1], tan[0]); hl = float(np.clip(L * r.uniform(0.12, 0.18), 22, 64))
    wings = []
    for sg in (-1, 1):
        aa = ang + math.pi + sg * math.radians(r.uniform(25, 40)); hl_ = hl * r.uniform(0.85, 1.1)
        w_ = shaft[-1] + hl_ * np.array([math.cos(aa), math.sin(aa)]); mid = (shaft[-1] + w_) / 2 + r.normal(0, 1.2, 2)
        wings.append([shaft[-1].tolist(), mid.tolist(), w_.tolist()])
    ts = _t(stroke.length(shaft)); lift = 2 / FPS
    parts = [(shaft, 0.0, 1.0), (wings[0], ts + lift, 0.55), (wings[1], ts + lift + 0.55 * _t(hl) + 0.03, 0.4)]   # the second faster
    return _mark("arrow", parts, tool, r)


def circle(cx, cy, rx, ry=None, seed=0, id=None, tool="marker"):
    """an ellipse traced 1.15-1.35 turns, so the ends overshoot and don't meet; tilted -8° to +8°; the radius wobbles"""
    ry = ry or rx; r = _R(seed, id, "circle", (cx, cy, rx, ry)); turns = r.uniform(1.15, 1.35); tilt = math.radians(r.uniform(-8, 8))
    n = 120; a0 = r.uniform(0, 2 * math.pi); a = a0 + np.linspace(0, 2 * math.pi * turns, n) * r.choice([-1, 1])
    wob = 1 + 0.045 * core.smooth_noise(n, 30, r, 2) + np.linspace(0, r.uniform(0.04, 0.09), n)     # drifts outward: the ends miss
    x, y = rx * wob * np.cos(a), ry * wob * np.sin(a)
    pts = np.stack([cx + x * math.cos(tilt) - y * math.sin(tilt), cy + x * math.sin(tilt) + y * math.cos(tilt)], 1)
    return _mark("circle", [(pts, 0.0, 1.0)], tool, r)


def underline(x0, x1, y, seed=0, id=None, style="single", tool="marker"):
    """one stroke rising 1-3°; style double (a shorter second stroke) or wavy (3-5 waves of uneven height)"""
    r = _R(seed, id, "underline", (x0, x1, y, style)); L = x1 - x0; rise = math.tan(math.radians(r.uniform(1, 3))) * L
    n = 40; xs = np.linspace(x0, x1, n) + r.normal(0, 0.6, n); ys = y - np.linspace(0, rise, n)
    if style == "wavy":
        waves = r.integers(3, 6); amp = r.uniform(6, 11) * (1 + 0.35 * core.smooth_noise(n, 8, r, 1))
        ys = ys + amp * np.sin(np.linspace(0, 2 * math.pi * waves, n) + r.uniform(0, 1))
    lines = [(np.stack([xs, ys], 1), 1.0)]
    if style == "double":
        a_, b_ = x0 + L * r.uniform(0.08, 0.2), x1 - L * r.uniform(0.1, 0.3); g = r.uniform(12, 18)
        lines.append((np.stack([np.linspace(a_, b_, n), y + g - np.linspace(0, rise * 0.8, n)], 1), 0.7))
    return _mark("underline", _seq(lines, r), tool, r)


def highlight(x0, x1, y, h=56, seed=0, id=None, passes=None):
    """one highlighter pass behind a word (y = its centre), sometimes a second pass slightly offset"""
    r = _R(seed, id, "highlight", (x0, x1, y)); passes = passes or (2 if r.random() < 0.35 else 1)
    lines = []
    for i in range(passes):
        dy = 0 if i == 0 else r.uniform(-0.25, 0.25) * h; e = r.uniform(-8, 12)
        lines.append((np.stack([np.linspace(x0 - 6 + e, x1 + 6 - e, 20), y + dy + np.linspace(0, r.uniform(-4, 4), 20)], 1), 0.8))
    m = _mark("highlight", _seq(lines, r, (0.02, 0.05)), "highlighter", r)
    for s in m["strokes"]: s["w"] = float(h)
    return m


def scribble(x0, x1, y, h=50, seed=0, id=None, tool="marker"):
    """a zigzag of 5-9 turns over a word"""
    r = _R(seed, id, "scribble", (x0, x1, y)); n = int(r.integers(5, 10)) * 2
    xs = np.linspace(x0, x1, n) + r.normal(0, (x1 - x0) / n * 0.25, n); ys = y + np.array([(-1) ** i for i in range(n)]) * h / 2 * r.uniform(0.75, 1.05, n)
    return _mark("scribble", [(stroke.catmull(np.stack([xs, ys], 1).tolist(), 5), 0.0, 1.1)], tool, r)


def tick(cx, cy, size=60, seed=0, id=None, tool="marker"):
    """two strokes, the second faster"""
    r = _R(seed, id, "tick", (cx, cy, size)); s = size
    a = (cx - 0.45 * s, cy + r.uniform(-0.05, 0.05) * s); b = (cx - 0.1 * s, cy + 0.38 * s); c = (cx + 0.55 * s, cy - 0.5 * s + r.uniform(-0.1, 0.1) * s)
    return _mark("tick", _seq([([a, b], 0.8), ([b, c], 0.45)], r, (0.0, 0.02)), tool, r)


def cross(cx, cy, size=60, seed=0, id=None, tool="marker"):
    """two strokes, the second faster"""
    r = _R(seed, id, "cross", (cx, cy, size)); s = size / 2; j = lambda: r.uniform(-0.12, 0.12) * s
    return _mark("cross", _seq([([(cx - s + j(), cy - s + j()), (cx + s + j(), cy + s + j())], 0.7), ([(cx + s + j(), cy - s + j()), (cx - s + j(), cy + s + j())], 0.45)], r), tool, r)


def box(x0, y0, x1, y1, seed=0, id=None, tool="marker"):
    """4 strokes whose corners overshoot"""
    r = _R(seed, id, "box", (x0, y0, x1, y1)); o = lambda: r.uniform(6, 16)
    lines = [([(x0 - o(), y0), (x1 + o(), y0 + r.uniform(-4, 4))], 0.6), ([(x1, y0 - o()), (x1 + r.uniform(-4, 4), y1 + o())], 0.55),
             ([(x1 + o(), y1), (x0 - o(), y1 + r.uniform(-4, 4))], 0.6), ([(x0, y1 + o()), (x0 + r.uniform(-4, 4), y0 - o())], 0.5)]
    return _mark("box", _seq(lines, r, (0.01, 0.04)), tool, r)


def bracket(x, y0, y1, side="left", seed=0, id=None, tool="marker"):
    """one stroke: a bracket whose ends overshoot (side left = '[' opening right)"""
    r = _R(seed, id, "bracket", (x, y0, y1, side)); d = (1 if side == "left" else -1) * r.uniform(16, 26)
    pts = [(x + d + r.uniform(0, 6), y0 - r.uniform(0, 8)), (x, y0 + r.uniform(4, 10)), (x + r.uniform(-3, 3), (y0 + y1) / 2), (x, y1 - r.uniform(4, 10)), (x + d + r.uniform(0, 6), y1 + r.uniform(0, 8))]
    return _mark("bracket", [(stroke.catmull(pts, 8), 0.0, 1.0)], tool, r)


def burst(cx, cy, radius=60, seed=0, id=None, tool="marker"):
    """5-7 short strokes around a point"""
    r = _R(seed, id, "burst", (cx, cy, radius)); n = int(r.integers(5, 8)); a0 = r.uniform(0, 2 * math.pi); lines = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n + r.uniform(-0.2, 0.2); r0, r1 = radius * r.uniform(0.55, 0.7), radius * r.uniform(0.95, 1.25)
        lines.append(([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))], 0.35))
    return _mark("burst", _seq(lines, r, (0.0, 0.03)), tool, r)


KINDS = {"arrow": arrow, "circle": circle, "underline": underline, "highlight": highlight, "scribble": scribble, "tick": tick,
         "cross": cross, "bracket": bracket, "box": box, "burst": burst}
WIDTH = {"marker": 9.0, "pen": 4.0, "pencil": 5.0}             # widths when gx draws a library mark (gx has no highlighter: marker)


# ---- in a video: gx draws the strokes (behind the speaker, cut by the cutout, boiling with the handmade motion) ----------------
def draw(sc, mark, t0, tool=None, col=0, width=None, wobble=0.8, sound=True):
    """add a mark to a gx scene (sc = gx.scene(...)), starting at t0 seconds; col=1 uses the accent ink. The marker or pen is heard
    while it draws (sound=False: silent). Returns its end time."""
    import gx
    tool = tool or (mark["tool"] if mark["tool"] in WIDTH else "marker"); w = width or WIDTH[tool]
    for s in mark["strokes"]: gx._line(sc, s["pts"], t0 + s["t"], s["d"], w, wobble, False, col=col)
    if sound:
        name = "marker_line" if tool == "marker" else "pen_line"
        gx.snd(t0, "handmade", f"{mark.get('kind', 'mark')} drawn", name=name)
    return t0 + mark["dur"]


def put(t0, t1, *marks, name="mark", tool=None, col=0, boil=0, gap=0.1, sound=True):
    """a gx scene from t0 to t1 holding the marks, drawn one after another; returns the scene index"""
    import gx
    sc = gx.scene(t0, t1, name, boil=boil); t = t0
    for m in marks: t = draw(sc, m, t, tool, col, sound=sound) + gap
    return sc


# ---- standalone: frames and alpha clips ---------------------------------------------------------------------------------
def strokes_of(marks, tool=None, seed=0, start=0.0, gap=0.1, amt=1.0, offset=(0, 0), width=None):
    """the stroke list stroke.render() wants (marks drawn one after another from `start`)"""
    out, t = [], start
    for m in marks:
        for s in m["strokes"]:
            p = s["pts"] - np.array(offset, np.float32)
            tl = m["tool"] if m["tool"] == "highlighter" else (tool or m["tool"])              # a highlight stays a highlighter
            out.append(dict(v=stroke.variants(p, s["seed"] ^ seed, amt), t0=t + s["t"], d=s["d"], tool=tl, w=width or s.get("w"), seed=s["seed"]))
        t += m["dur"] + gap
    return out, t


def frame(strokes, k, size, ink=(248, 240, 226), boil=True, step=3):
    """RGBA frame k (fps 25): drawn on held frames, then boiling every `step` frames (boil=False: it holds still)"""
    kh = k - k % step; v = 1 + (k // step) % 3 if boil else 1
    return stroke.render(strokes, kh / FPS, size, ink, v)


def clip(path, marks, size, tool=None, ink=(248, 240, 226), seconds=None, boil=True, step=3, seed=0):
    """a transparent ProRes 4444 clip of the marks (drawn on, then holding or boiling) -> path"""
    st, end = strokes_of(marks, tool, seed)
    n = int(round((seconds or end + 0.8) * FPS)); wr = core.Writer(path, size[0], size[1], "alpha")
    for k in range(n): wr.write(frame(st, k, size, ink, boil, step))
    return wr.close()
