"""Thin lines: white hairlines on black that melts into their room. Few words, one drawing, slow and even. Nothing blinks."""
import math
import numpy as np, cv2
import config
from . import kit, stage
from .kit import K, W, H

INK, DIM = (244, 242, 236), (150, 148, 142)


def _zone(t0, t1, need, place): return stage.zone(t0, t1, "black", need, place, False, "fade", 260)


def _shade(z):
    """in the room (no black surface): a soft darkness behind the lines, so white hairlines can be read on a light wall"""
    if z.mode != "room": return None
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32) * 4; a = np.exp(-(((xx - z.cx) / (0.62 * z.w)) ** 2 + ((yy - z.cy) / (0.75 * max(200, z.h))) ** 2) ** 1.5) * 0.74
    s = np.zeros((H, W, 4), np.float32); s[..., 3] = cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR); return s


def _base(c, sh, t, t0, t1):
    o = kit.smooth((t1 - t) / 0.35)
    if sh is not None: c.put(sh, (W - 1) / 2, (H - 1) / 2, 0, 1, o * kit.smooth((t - t0) / 0.4))
    return o


def _words(text, size, width, x, y, t0, ink=INK, step=0.12):
    """a line of the creator's own type, word by word out of nothing -> draw(c, t, o)"""
    ls, s = kit.block("main", text, width, size, 2, 44 * K); f = kit.font("main", s); L = []; j = 0
    for i, l in enumerate(ls):
        cx = x - f.getlength(l) / 2
        for w in l.split(): L.append((kit.text(w, "main", s, ink), cx + f.getlength(w) / 2, y + (i - (len(ls) - 1) / 2) * s * 1.06, t0 + step * j)); j += 1; cx += f.getlength(w + " ")
    def draw(c, t, o=1.0):
        for im, lx, ly, ta in L:
            u = kit.ease((t - ta) / 0.55)
            if u > 0: c.put(im, lx, ly, 0, 1, u * o, 7 * (1 - u))
    w = max(f.getlength(l) for l in ls); return draw, s, len(ls) * s * 1.06, t0 + step * j + 0.3, (x - w / 2, y - len(ls) * s * 0.5, x + w / 2, y + len(ls) * s * 0.5)


def title(t0, t1, text, sub=None, place="auto"):
    """the words, and a tree of hairlines that grows up from behind the head"""
    z = _zone(t0, t1, 400, place); sh = _shade(z); high = 118 * K if len(text) < 13 else 100 * K; ty = z.y0 + (66 if not sub else 100) * K
    d, s, th, done, box = _words(text, high, z.w * 0.92, z.cx, ty, t0 + 0.1); ty = z.y0 + th / 2 + (56 * K if sub else 0) + 4; d, s, th, done, box = _words(text, high, z.w * 0.92, z.cx, ty, t0 + 0.1)
    lab = kit.text(sub.lower(), "ui", 40 * K, DIM, 0.06) if sub else None; x = z.face_x if config.PORTRAIT and z.mode != "full" else z.cx; by = z.y1 + 0.30 * z.face_h if z.mode != "full" else z.y1; up = by - (ty + th / 2 + 26 * K)
    segs = kit.tree(x, by, up, 1.25, 11, 8); box2 = (0, max(0, ty + th / 2), W, min(H, by + 4))
    bold = 1.7 if z.mode == "room" else 1.0                      # over their own room, not over black: a hairline would be lost
    def lines(m, P, g):
        for pts, w, a, b, lv in segs:
            u = kit.clamp((g - a) / max(1e-3, b - a))
            if u > 0: kit.path(m, P, pts, u, max(1.1, 3.4 * w) * K * bold, v=int(255 * max(0.45 * bold, w ** 0.25)))
    def draw(c, t):
        o = _base(c, sh, t, t0, t1); im, x_, y_ = kit.vector(box2, lambda m, P: lines(m, P, kit.smooth((t - t0 - 0.1) / min(2.2, 0.7 * (t1 - t0)))), INK); c.put(im, x_, y_, 0, 1, 0.9 * o); d(c, t, o)
        if lab: c.put(lab, z.cx, z.y0 + 24 * K, 0, 1, o * kit.ease((t - t0) / 0.5))
    return kit.act(t0, t1, draw, name="line tree", words=[(text, s, done, box)])


def points(t0, t1, items, place="auto"):
    """steps that rise one by one; a small ball climbs them, each step named when it lands"""
    n = len(items); z = _zone(t0, t1, 430, place); sh = _shade(z); bw = z.w / n; base = z.y1 + 0.30 * z.face_h if z.mode != "full" else z.y1
    s = min(min(kit.fit("main", x, bw * 1.0 - 14, 68 * K, 38 * K)[1] for x, _ in items), 68 * K); s = max(s, 42 * K); low, high = z.y0 + z.h * 0.86, z.y0 + s * 1.5 + 34 * K; R = 15 * K
    tops = [low + (high - low) * (i / max(1, n - 1)) for i in range(n)]; xs = [z.x0 + bw * (i + 0.5) for i in range(n)]
    labs = []
    for i, (x, a) in enumerate(items):
        ls = kit.wrap("main", x, bw * 1.04, s)[:2]; labs.append([(kit.text(l, "main", s, INK), xs[i], tops[i] - R * 2 - 26 * K - (len(ls) - 1 - q) * s * 1.02 - s * 0.35) for q, l in enumerate(ls)])
    def ball(t):
        i = max([q for q, (_, a) in enumerate(items) if t >= a - 0.30] or [0]); a = items[i][1]
        if i == 0: return xs[0], tops[0] - R - 5 - 240 * K * (1 - kit.clamp((t - a + 0.30) / 0.30) ** 2)
        u = kit.clamp((t - a + 0.30) / 0.30); return xs[i - 1] + (xs[i] - xs[i - 1]) * u, (tops[i - 1] + (tops[i] - tops[i - 1]) * u) - R - 5 - math.sin(math.pi * u) * 78 * K
    def lines(m, P, t):
        for i, (_, a) in enumerate(items):
            u = kit.ease((t - a + 0.42) / 0.5)
            if u <= 0: continue
            y = base + (tops[i] - base) * u; g = 12 * K; kit.path(m, P, [(xs[i] - bw / 2 + g, base), (xs[i] - bw / 2 + g, y), (xs[i] + bw / 2 - g, y), (xs[i] + bw / 2 - g, base)], 1, 2.4 * K)
        if t >= items[0][1] - 0.30: kit.dot(m, P, *ball(t), R)
    hb = int(min(H, base)) - int(z.y0 - 20); foot = np.clip((hb - np.arange(hb, dtype=np.float32)) / (150 * K), 0, 1)[:, None, None]      # the steps come out of the dark
    def draw(c, t):
        o = _base(c, sh, t, t0, t1); im, x_, y_ = kit.vector((0, z.y0 - 20, W, min(H, base)), lambda m, P: lines(m, P, t), INK); im = im * foot[:len(im)]; c.put(im, x_, y_, 0, 1, o)
        for (_, a), ls in zip(items, labs):
            u = kit.ease((t - a) / 0.4)
            for l, lx, ly in ls: c.put(l, lx, ly + 10 * (1 - u), 0, 1, o * u, 5 * (1 - u))
    return kit.act(t0, t1, draw, name="steps", words=[(x, s, a + 0.2, (max(z.x0, xs[i] - kit.font("main", s).getlength(x) / 2), labs[i][0][2] - s * 0.5, min(z.x1, xs[i] + kit.font("main", s).getlength(x) / 2), tops[i])) for i, (x, a) in enumerate(items)])


def number(t0, t1, num, label="", place="auto"):
    """a ring of hairline marks closes while the number stands in it"""
    z = _zone(t0, t1, 430, place); sh = _shade(z); s, ls = 56 * K, kit.wrap("main", label, z.w * 0.8, 56 * K)[:2] if label else []; lab = [kit.text(l, "main", s, INK) for l in ls]
    R = min((z.h - len(ls) * s * 1.08 - 10) / 2, 210 * K); cy = z.y0 + R + 4 if z.mode != "full" else z.cy - s; ns = kit.fit("main", num, R * 1.35, R * 1.0)[1]; im = kit.text(num, "main", ns, INK); n = 72
    def lines(m, P, u):
        for i in range(int(n * u + 1e-6)):
            a = -math.pi / 2 + 2 * math.pi * i / n; r0 = R * (0.86 if i % 6 else 0.80); kit.path(m, P, [(z.cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (z.cx + R * math.cos(a), cy + R * math.sin(a))], 1, 2.4 * K)
    def draw(c, t):
        o = _base(c, sh, t, t0, t1); v, x_, y_ = kit.vector((z.cx - R - 6, cy - R - 6, z.cx + R + 6, cy + R + 6), lambda m, P: lines(m, P, kit.smooth((t - t0 - 0.05) / 1.1)), INK); c.put(v, x_, y_, 0, 1, o)
        u = kit.ease((t - t0 - 0.15) / 0.5); c.put(im, z.cx, cy, 0, 1, o * u, 8 * (1 - u))
        for i, l in enumerate(lab): u = kit.ease((t - t0 - 0.5 - 0.1 * i) / 0.45); c.put(l, z.cx, cy + R + s * (0.72 + 1.0 * i), 0, 1, o * u, 5 * (1 - u))
    return kit.act(t0, t1, draw, name="ring", words=[(f"{num} {label}".strip(), s, t0 + 0.8, (z.cx - R, cy - R, z.cx + R, cy + R + s))])


def ending(t0, t1, text, sub=None, place="auto"):
    """the words over one long line that is drawn from side to side"""
    z = _zone(t0, t1, 260, place); sh = _shade(z); y = z.cy if z.mode == "full" else min(z.cy, z.y1 - 90 * K); d, s, th, done, box = _words(text, 130 * K, z.w * 0.94, z.cx, y, t0 + 0.1); ly = y + th / 2 + 34 * K
    def draw(c, t):
        o = _base(c, sh, t, t0, t1); u = kit.smooth((t - t0) / 1.2); im, x_, y_ = kit.vector((0, ly - 20, W, ly + 20), lambda m, P: (kit.path(m, P, [(0, ly), (W, ly)], u, 2.4 * K), kit.dot(m, P, W * u, ly, 9 * K)), INK); c.put(im, x_, y_, 0, 1, o); d(c, t, o)
    return kit.act(t0, t1, draw, name="line", words=[(text, s, done, box)])
