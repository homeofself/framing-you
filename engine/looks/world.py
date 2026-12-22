"""The drawn world: a warm horizon behind them, the sun around their head, a small ship that crosses it, a tree that grows an idea on each branch."""
import math
import numpy as np, cv2
import config
from . import kit, stage
from .kit import K, W, H

EARTH, INK = (52, 34, 24), (58, 38, 27)


def _zone(t0, t1, need, place, sun=True):
    if place == "full" or not config.PORTRAIT and place != "room": return stage.zone(t0, t1, "dawn", need, "full" if place == "full" else place, True) if place == "full" else stage.zone(t0, t1, None, need, place)
    return stage.zone(t0, t1, "dawn", need, place, False, "fade", 150, horizon=lambda h, x, f: int(h + 0.36 * f), sun_x=lambda h, x, f: int(x), sun_y=lambda h, x, f: int(h + 0.20 * f), sun_r=lambda h, x, f: int(0.62 * f) if sun else 1)


def _ink(z): return INK if z.mode != "room" else kit.room_ink(INK, (252, 244, 228))
def _hill(z): return z.hair + 0.36 * z.face_h if z.mode == "above" else 0.62 * H if z.mode == "full" else z.y1 + 0.2 * z.face_h


def _ship(z, t0, t1, ink):
    """a small sailing ship, a silhouette on the horizon: it goes from one side to the other, slowly, behind them"""
    y = _hill(z) - 4 * K; s = 1.25 * K if z.mode != "full" else 1.9 * K; a, b = (0.08 * W, 0.34 * W) if z.face_x > 0.45 * W else (0.66 * W, 0.90 * W)
    if z.mode == "full": a, b = 0.12 * W, 0.62 * W
    def draw(c, t, o):
        u = kit.clamp((t - t0) / max(0.1, t1 - t0)); x = a + (b - a) * u; bob = 2.2 * math.sin(t * 2.1) * K; r = 1.6 * math.sin(t * 1.7)
        def ship(m, P):
            q = lambda dx, dy: P(x + (dx * math.cos(math.radians(r)) - dy * math.sin(math.radians(r))) * s, y + bob + (dy + dx * math.sin(math.radians(r))) * s); poly = lambda pts: cv2.fillPoly(m, [np.array([q(*p) for p in pts], np.int32)], 255, cv2.LINE_AA, 4)
            poly([(-46, -14), (52, -16), (40, 2), (30, 8), (-28, 8), (-40, 0)]); poly([(-4, -18), (-4, -98), (40, -26), (38, -20)]); poly([(-10, -20), (-10, -86), (-40, -26), (-38, -20)]); poly([(-8, -104), (-6, -104), (-5, -14), (-9, -14)]); poly([(-6, -104), (12, -98), (-6, -92)])
        im, ix, iy = kit.vector((max(0, x - 90 * s), y - 120 * s, min(W, x + 90 * s), y + 16 * s), ship, ink); c.put(im, ix, iy, 0, 1, o * kit.smooth((t - t0) / 0.4))
        def wake(m, P):
            for j in range(3): kit.path(m, P, [(x - (60 + 30 * j) * s, y + (10 + 6 * j) * s), (x + (54 + 16 * j) * s, y + (10 + 6 * j) * s)], 1, 1.8 * K, v=150 - 40 * j)
        im, ix, iy = kit.vector((0, y, W, y + 34 * s), wake, ink); c.put(im, ix, iy, 0, 1, 0.55 * o * kit.smooth((t - t0) / 0.4))
    return draw


def title(t0, t1, text, sub=None, place="auto"):
    from .lines import _words
    z = _zone(t0, t1, 300, place); ink = _ink(z); w = min(z.w * 0.92, 900 * K); probe = _words(text, 124 * K, w, z.cx, 0, t0, ink); th = probe[2]; extra = 60 * K if sub else 0; y = max(z.y0 + extra + th / 2, min(z.cy + extra / 2, z.y1 - th / 2 - 14)) if z.mode != "full" else 0.28 * H
    d, s, th, done, box = _words(text, 124 * K, w, z.cx, y, t0 + 0.1, ink); lab = kit.text(sub, "accent", 54 * K, ink) if sub else None; ship = _ship(z, t0, t1, EARTH if z.mode != "room" else ink)
    def draw(c, t):
        o = kit.smooth((t1 - t) / 0.3); ship(c, t, o); d(c, t, o)
        if lab: c.put(lab, z.cx, y - th / 2 - 34 * K, 0, 1, o * kit.ease((t - t0) / 0.5))
    return kit.act(t0, t1, draw, name="horizon", words=[(text, s, done, box)])


def ending(t0, t1, text, sub=None, place="auto"): return title(t0, t1, text, sub, place)


def points(t0, t1, items, place="auto"):
    """a tree grows from behind them; every branch carries one idea"""
    n = len(items); z = _zone(t0, t1, 430, place, False); ink = _ink(z); x = z.face_x if config.PORTRAIT and z.mode != "full" else z.cx; x = min(max(x, z.x0 + 0.36 * z.w), z.x1 - 0.36 * z.w); by = _hill(z) + 6; rows = math.ceil(n / 2); s = 74 * K; q_ = min(1.0, max(0.55, (z.hair - z.y0) / (190 + 116 * (rows - 1)) / K)) if z.mode != "full" and config.PORTRAIT else 1.0; V = K * q_; top = z.y0 + 40 * V; s = max(48 * K, s * q_); br, L = [], []      # V: the branches closer together when there is little room, so no idea grows behind the head
    for i, (tx, a) in enumerate(items):
        sg = -1 if i % 2 == 0 else 1; free = (x - z.x0) if sg < 0 else (z.x1 - x); fs = min(s, kit.fit("main", tx, free - 80 * K, s, 42 * K)[1]); w = kit.font("main", fs).getlength(tx); q = (i // 2) if n > 2 else 0; ly = top + 40 * V + (rows - 1 - q) * 116 * V + (34 * V if sg > 0 else 0); ex = x + sg * min(free - 6, w + 76 * K); sy = ly + 120 * V
        br.append(([(x + sg * 3, sy), (x + sg * 34 * K, ly + 28 * K + 34 * V), (x + sg * 90 * K, ly + 34 * K + 6 * V), (ex, ly + 34 * K)], a)); L.append((kit.text(tx, "main", fs, ink), (x + sg * 56 * K + ex) / 2, ly - 4 * K, a, fs, ex))
    by = min(by, top + rows * 116 * K + 330 * K) if z.mode == "room" else by; first = items[0][1]; r = np.random.default_rng(4); tops = kit.tree(x, top + 116 * V, (128 if n < 3 else 104) * V, 1.0 if n > 2 else 1.5, 6, 4)
    def lines(m, P, t):
        g = kit.smooth((t - t0) / max(0.5, first - t0 + 0.35)); y1 = by + (top + 112 * V - by) * g
        for j in range(24):                                     # the trunk: wide at the ground, thin at the top
            a, b = j / 24, (j + 1) / 24
            if a < g: kit.path(m, P, [(x + 5 * math.sin(a * 5) * K, by + (top + 112 * V - by) * a), (x + 5 * math.sin(min(b, g) * 5) * K, by + (top + 112 * V - by) * min(b, g))], 1, (17 - 11 * a) * K)
        for pts, a in br: kit.path(m, P, [tuple(p) for p in _curve(pts)], kit.smooth((t - a + 0.28) / 0.5), 5.0 * K)
        for pts, w, a, b, lv in tops: kit.path(m, P, pts, kit.clamp((kit.clamp((t - first - 0.1) / 1.2) - a) / max(1e-3, b - a)), max(1.4, 4.6 * w) * K)
    leaf = [(px, py, a + 0.25 + 0.05 * j, r.uniform(7, 11) * K, r.uniform(0, 360)) for pts, a in br for j, (px, py) in enumerate(_curve(pts)[4::3])]; green = (104, 112, 58) if z.mode != "room" else kit.accent()
    def foliage(m, P, t):
        for lx, ly, a, q, ang in leaf:
            u = kit.back((t - a) / 0.3)
            if t > a and q * u > 1: cv2.ellipse(m, P(lx, ly - 5 * K), (int(q * u * 32), int(q * u * 17)), ang % 60 - 30, 0, 360, 255, -1, cv2.LINE_AA, 4)
    def draw(c, t):
        o = kit.smooth((t1 - t) / 0.3); box = (0, z.y0 - 30, W, min(H, by + 8))
        for f, col in ((lines, EARTH if z.mode != "room" else ink), (foliage, green)): im, ix, iy = kit.vector(box, lambda m, P: f(m, P, t), col); c.put(im, ix, iy, 0, 1, o)
        for im, lx, ly, a, fs, ex in L: u = kit.ease((t - a) / 0.4); c.put(im, lx, ly + 8 * (1 - u), 0, 1, o * u, 5 * (1 - u))
    return kit.act(t0, t1, draw, step=2, name="growing tree", words=[(items[i][0], l[4], l[3] + 0.25, (l[1] - l[0].width / 2 + 12, l[2] - l[4] / 2, l[1] + l[0].width / 2 - 12, l[2] + l[4] / 2)) for i, l in enumerate(L)])


def _curve(pts):
    from handmade.stroke import catmull
    return [tuple(float(v) for v in p) for p in catmull([np.array(p, np.float32) for p in pts])]


def number(t0, t1, num, label="", place="auto"):
    """the number stands in the sky, the ship passes under it"""
    z = _zone(t0, t1, 330, place); ink = _ink(z); s = kit.fit("main", num, z.w * 0.8, (330 if z.mode == "full" else 240) * K)[1]; im = kit.text(num, "main", s, ink); ls = kit.wrap("accent", label, z.w * 0.8, 62 * K)[:2] if label else []; lab = [kit.text(l, "accent", 62 * K, ink) for l in ls]; tot = s * 0.86 + len(ls) * 62 * K; y = max(z.y0 - 10, min(z.cy - tot / 2, z.y1 - tot)) if z.mode != "full" else 0.17 * H; ship = _ship(z, t0, t1, EARTH if z.mode != "room" else ink)
    def draw(c, t):
        o = kit.smooth((t1 - t) / 0.3); ship(c, t, o); u = kit.ease((t - t0 - 0.05) / 0.6); c.put(im, z.cx, y + s * 0.45 + 14 * (1 - u), 0, 1, o * u, 9 * (1 - u))
        for i, l in enumerate(lab): u = kit.ease((t - t0 - 0.35 - 0.1 * i) / 0.45); c.put(l, z.cx, y + s * 0.86 + 62 * K * (i + 0.45), 0, 1, o * u, 5 * (1 - u))
    w = kit.font("main", s).getlength(num); return kit.act(t0, t1, draw, name="number in the sky", words=[(f"{num} {label}".strip(), 62 * K, t0 + 0.7, (z.cx - w / 2, y + 10, z.cx + w / 2, y + tot))])
