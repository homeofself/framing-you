"""Around them, while they talk (with any look): small things that belong to one sentence. The room stays, the picture never moves for them.

  tags      short words above the head, each ticked (or crossed out) as it is said
  corners   thin corners that close in around the face, for the one line that has to land
  call      somebody calls: a small card beside the face, or above the head when the shot is close
  send      a thing that travels: icon, dots on their way, icon
  fill      little squares that fill up: how much of something is used, done, left

What stands above the head is behind it; corners and the call card are in front and keep off the face."""
import functools
import numpy as np
from PIL import Image, ImageDraw
import config, layout
import timeline as TL
from . import kit, stage
from .cards import DARK, LIGHT, caption_top, pen, pop, put_mark, snd

W, H, K = kit.W, kit.H, kit.K
PILL = (24, 23, 22)


def _room(t0, t1, need, what):
    """the free band above their head (16:9: beside them, wherever it is widest); a close shot has none: said, never made by moving the picture"""
    z = stage.zone(t0, t1, None, 0, "room"); low = z.y1 + (min(z.tuck, 0.10 * z.face_h) if config.PORTRAIT else 0)
    if low - z.y0 < need: print(f"  LOOK CHECK: {what} at {t0:.1f} s: only {max(0, low - z.y0):.0f} px above the head (a close shot): use L.corners there, a page, or one of their backgrounds (place=\"split\") if they approved illustrations")
    return z, max(low, z.y0 + need)


def _leave(t, t1, d=0.18): return kit.clamp((t1 - t) / d)


def _pill(w, h, r=None, fill=PILL, alpha=0.86, edge=60):
    """a dark rounded shape with a hairline edge: read in a light room and in a dark one"""
    s = 3; r = h / 2 if r is None else r; im = Image.new("RGBA", (int(w * s), int(h * s)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((s, s, im.width - 1 - s, im.height - 1 - s), int(r * s), fill=tuple(fill) + (int(255 * alpha),), outline=(255, 255, 255, edge), width=int(1.6 * s))
    return kit.shadow(im.resize((int(w), int(h)), Image.LANCZOS), 16, 0.34, 7)


# ---- short words, ticked or crossed out ---------------------------------------------------------------------------------------------
def tags(t0, t1, items):
    """items = [(text, when it is said, crossed out?)], up to 4"""
    z, low = _room(t0, t1, 104 * K, "the tags"); s = 56 * K; ph = 92 * K; gap = 16 * K; f = kit.font("ui_bold", s); tick = 44 * K; most = z.w
    wide = [f.getlength(x) + 2 * 34 * K + (0 if off else tick + 14 * K) for x, _, off in items]; k = min(1.0, most / max(wide)); rows, cur = [], []
    for i, w in enumerate(wide):
        if cur and sum(wide[j] for j in cur) + gap * len(cur) + w > most: rows.append(cur); cur = []
        cur.append(i)
    rows.append(cur); one = most / (sum(wide) + gap * (len(wide) - 1))
    if len(rows) > 1 and one >= 0.78: rows, k = [list(range(len(wide)))], min(k, one)                # a little smaller, but side by side
    tot = len(rows) * ph + (len(rows) - 1) * gap; k = min(k, (low - z.y0) / tot)
    if k < 1: s, ph, gap, tick = s * k, ph * k, gap * k, tick * k; f = kit.font("ui_bold", s); wide = [w * k for w in wide]; tot *= k
    y = max(z.y0 + ph / 2, (z.y0 + low - tot) / 2 + ph / 2); spots = {}
    for r in rows:
        x = z.cx - (sum(wide[j] for j in r) + gap * (len(r) - 1)) / 2
        for j in r: spots[j] = (x + wide[j] / 2, y); x += wide[j] + gap
        y += ph + gap
    acc = kit.accent() if kit.lum(kit.accent()) > 0.2 else LIGHT; pills = [_pill(w, ph) for w in wide]; txt = [kit.text(x, "ui_bold", s, LIGHT) for x, _, _ in items]; faint = [kit.text(x, "ui_bold", s, (176, 172, 166)) for x, _, _ in items]
    for x, a, off in items: pop(a, x); pen(a + 0.28, 0.24, "crossed out") if off else None
    def draw(c, t):
        o = _leave(t, t1)
        for j, (x, a, off) in enumerate(items):
            if t < a: continue
            u = kit.back(kit.clamp((t - a) / 0.26)); al = kit.clamp((t - a) / 0.10) * o; cx, cy = spots[j]; v = kit.smooth((t - a - (0.28 if off else 0.14)) / 0.24); sc = 0.86 + 0.14 * u
            c.put(pills[j], cx, cy, 0, sc, al); tx = cx if off else cx + (tick + 14 * K * k) / 2
            c.put(faint[j] if off and v > 0.5 else txt[j], tx, cy, 0, sc, al)
            if off: put_mark(c, "line_simple", v, acc, cx, cy, w=wide[j] * 0.92, h=max(10, 0.20 * ph), rot=-3, alpha=o)
            elif v > 0:
                x0 = cx - wide[j] / 2 + 32 * K * k; q = tick; c.put(*kit.vector((x0 - 12, cy - q, x0 + q + 14, cy + q), lambda m, P: kit.path(m, P, [(x0 + 0.04 * q, cy + 0.02 * q), (x0 + 0.36 * q, cy + 0.34 * q), (x0 + 0.98 * q, cy - 0.40 * q)], v, 8 * K * k), acc), alpha=o)
    return kit.act(t0, t1, draw, name="tags", words=[(x, s, a + 0.2, (spots[j][0] - wide[j] / 2, spots[j][1] - ph / 2, spots[j][0] + wide[j] / 2, spots[j][1] + ph / 2)) for j, (x, a, _) in enumerate(items)])


# ---- corners around the face --------------------------------------------------------------------------------------------------------
def _faces(t0, t1):
    """their face, frame by frame, without the small shakes -> f(k) = (centre x, top of the hair, face width, chin)"""
    a, b = max(0, TL.f(t0)), min(TL.N, TL.f(t1) + 1); raw = np.array([layout.face_at(k)[:4] for k in range(a, b)], np.float32); sh = np.array([TL.shift(k) for k in range(a, b)], np.float32); n = min(11, len(raw) // 2 * 2 - 1)
    if n >= 3: p = np.pad(raw, ((n // 2, n // 2), (0, 0)), "edge"); raw = np.stack([np.convolve(p[:, i], np.ones(n) / n, "valid") for i in range(4)], 1)
    def at(k):
        i = min(len(raw) - 1, max(0, k - a)); x, y, w, h = raw[i]; return x + w / 2, y - 0.62 * h + sh[i], w, y + h + 12 + sh[i]
    return at


def corners(t0, t1):
    at = _faces(t0, t1); acc = kit.accent(); low = caption_top() - 18 if config.PORTRAIT else H - 60; up = kit.top() + 8; ink = acc if kit.lum(acc) > 0.2 else LIGHT; lw = 7 * K
    pop(t0, "corners")
    def draw(c, t):
        cx, y0, w, chin = at(TL.f(t)); u = kit.ease((t - t0) / 0.22); g = 1.16 - 0.16 * u; hw = 0.98 * w; y0 = max(up, y0); y1 = min(low, chin + kit.CHIN_GAP + 30 * K); my, hh = (y0 + y1) / 2, (y1 - y0) / 2
        x0, x1, ya, yb = max(26, cx - hw * g), min(W - 26, cx + hw * g), max(up - 60, my - hh * g), min(low + 40, my + hh * g); L = 0.27 * w; r = 0.07 * w
        def shape(m, P):
            for sx, x in ((1, x0), (-1, x1)):
                for sy, y in ((1, ya), (-1, yb)):
                    arc = [(x + sx * r * (1 - np.sin(q)), y + sy * r * (1 - np.cos(q))) for q in np.linspace(np.pi / 2, 0, 9)]
                    kit.path(m, P, [(x, y + sy * L)] + arc + [(x + sx * L, y)], 1.0, lw)
        sp, a, b = kit.vector((x0 - 10, ya - 10, x1 + 10, yb + 10), shape, ink); dark = sp.copy(); dark[..., :3] = 0
        o = kit.clamp((t - t0) / 0.10) * _leave(t, t1, 0.12); c.put(dark, a, b + 3, 0, 1, 0.35 * o, 5); c.put(sp, a, b, 0, 1, o)
    return kit.act(t0, t1, draw, front=True, name="corners")


# ---- somebody calls -----------------------------------------------------------------------------------------------------------------
@functools.lru_cache(8)
def _receiver(size, down):
    """a phone receiver in white; down = hanging up"""
    s = 4; n = int(size * s); im = Image.new("L", (n, n), 0); d = ImageDraw.Draw(im); w = int(0.20 * n)
    d.arc((0.16 * n, 0.20 * n, 0.84 * n, 0.88 * n), 205, 335, fill=255, width=w); d.rounded_rectangle((0.08 * n, 0.40 * n, 0.32 * n, 0.64 * n), 0.07 * n, fill=255); d.rounded_rectangle((0.68 * n, 0.40 * n, 0.92 * n, 0.64 * n), 0.07 * n, fill=255)
    im = im.rotate(0 if down else 45 + 90, Image.BICUBIC).resize((int(size), int(size)), Image.LANCZOS); out = Image.new("RGBA", im.size, (255, 255, 255, 0)); out.putalpha(im); return out


def call(t0, t1, who, sub="", side="auto"):
    """side: left | right | above | auto (beside the face when there is room for it, else above the head)"""
    x0, hair, x1, chin, fx, fh = kit.speaker(t0, t1); fb = np.array([layout.face_at(k)[:4] for k in range(TL.f(t0), max(TL.f(t0) + 1, min(TL.N, TL.f(t1))), 3)], np.float32)
    fl, fr = float((fb[:, 0] - 0.24 * fb[:, 2]).min()), float((fb[:, 0] + 1.24 * fb[:, 2]).max()); left, right = fl - 44, W - 44 - fr; need = 300 * K
    if side == "auto": side = "above" if max(left, right) < need else "left" if left >= right else "right"
    beside = side in ("left", "right"); av = 84 * K; p = 26 * K; b = 74 * K; s1, s2 = 50 * K, 40 * K; init = (str(who).strip() or "?")[0].upper()
    if beside:
        w = min(420 * K, (left if side == "left" else right)); tw = w - 2 * p - av - 16 * K; s1 = kit.fit("ui_bold", who, tw, s1, 40)[1]; h = p * 2 + av + 22 * K + b
        cx = fl - 14 - w / 2 if side == "left" else fr + 14 + w / 2; cy = min(chin - 0.10 * fh, caption_top() - 24 - h / 2 if config.PORTRAIT else H)
        cx = max(30 + w / 2, min(W - 30 - w / 2, cx))
    else:
        z, low = _room(t0, t1, 128 * K, "the call"); w = min(z.w, 800 * K); h = min(150 * K, low - z.y0); tw = w - 2 * p - av - 16 * K - 2 * b - 40 * K; s1 = kit.fit("ui_bold", who, tw, s1, 40)[1]; cx, cy = z.cx, max(z.y0 + h / 2, (z.y0 + low) / 2)
    acc = kit.accent(); im = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0)); card = _pill(w, h, 34 * K, PILL, 0.92, 70)
    spots = [(w - p - b * 1.5 - 20 * K, h / 2), (w - p - b / 2, h / 2)] if not beside else [(w * 0.30, h - p - b / 2), (w * 0.70, h - p - b / 2)]; ay = h / 2 if not beside else p + av / 2
    n1 = kit.text(who, "ui_bold", s1, LIGHT, pad=0); n2 = kit.text(sub, "ui", kit.fit("ui", sub, tw, s2, 30)[1], (188, 184, 178), pad=0) if sub else None; ini = kit.text(init, "ui_bold", 46 * K, kit.ink_on(acc), pad=0)
    im.paste(n1, (int(p + av + 16 * K), int(ay - (n1.height if n2 else n1.height / 2) + (6 * K if n2 else 0))), n1)
    if n2: im.paste(n2, (int(p + av + 16 * K), int(ay + 2 * K)), n2)
    X0, Y0 = cx - w / 2, cy - h / 2; snd(t0, "notify_1", "a call", config.S("sound.item_db", -17) - 3)
    def disc(c, x, y, r, col, o): c.put(*kit.vector((X0 + x - r - 3, Y0 + y - r - 3, X0 + x + r + 3, Y0 + y + r + 3), lambda m, P: kit.dot(m, P, X0 + x, Y0 + y, r), col), alpha=o)
    def draw(c, t):
        u = kit.ease((t - t0) / 0.28); o = kit.clamp((t - t0) / 0.12) * _leave(t, t1); g = kit.Canvas(); ring = (t - t0 - 0.2) % 1.6
        g.put(card, cx, cy); g.put(im, cx, cy); disc(g, p + av / 2, ay, av / 2, acc, 1.0); g.put(ini, X0 + p + av / 2, Y0 + ay)
        for j, (x, y) in enumerate(spots): disc(g, x, y, b / 2, (222, 66, 56) if j == 0 else (52, 178, 92), 1.0); g.put(_receiver(round(b * 0.62), j == 0), X0 + x, Y0 + y, 6 * np.sin(ring * 42) if j and 0 <= ring < 0.45 else 0)
        dx = (1 - u) * (-60 if side == "left" else 60 if side == "right" else 0); dy = 0 if beside else -(1 - u) * 50; c.put(g.a, (W - 1) / 2 + dx, (H - 1) / 2 + dy, 0, 1, o)
    return kit.act(t0, t1, draw, front=beside, name="call", words=[(who, s1, t0 + 0.3, (X0, Y0, X0 + w, Y0 + h))])


# ---- a thing that travels, and little squares ----------------------------------------------------------------------------------------
def _icon(name):
    import gx
    return [[(float(x), float(y)) for x, y in it[0]] for it in gx._icon(name) if it[0] != "T"]


def send(t0, t1, a, b, at=None, labels=("", "")):
    """a, b = icons of the editor (gx: photo, doc, camera, disk, cloud, phone, people, globe ...); at = when the second one is said"""
    z, low = _room(t0, t1, 120 * K, "the icons"); lab = any(labels); sl = 44 * K; room = low - z.y0; ic = min(172 * K, room - (sl * 1.35 if lab else 0)); at = at or t0 + min(1.2, (t1 - t0) * 0.45); x0, x1 = z.cx - 0.36 * z.w, z.cx + 0.36 * z.w; cy = (z.y0 + low) / 2 - (sl * 0.62 if lab else 0)
    ink = kit.room_ink(); acc = kit.accent(); halo = DARK if sum(ink) > 380 else LIGHT; pics = [_icon(a), _icon(b)]; tx = [kit.shadow(kit.text(x, "main", sl, ink), 10, 0.35, 3) if x else None for x in labels]; pop(t0, a); pop(at, b)
    def icon(c, strokes, cx, t, s, o):
        n = len(strokes); k = ic / 24
        def shape(m, P):
            for i, q in enumerate(strokes): kit.path(m, P, [(cx + (x - 12) * k, cy + (y - 12) * k) for x, y in q], kit.smooth((t - s - 0.4 * i / n) / (0.7 / n)), 6.5 * K)
        sp, x, y = kit.vector((cx - ic * 0.62, cy - ic * 0.62, cx + ic * 0.62, cy + ic * 0.62), shape, ink); d = sp.copy(); d[..., :3] = d[..., 3:4] * (np.array(halo, np.float32) / 255); c.put(d, x, y + 2, 0, 1, 0.35 * o, 6); c.put(sp, x, y, 0, 1, o)
    def draw(c, t):
        o = _leave(t, t1); icon(c, pics[0], x0, t, t0, o)
        if t >= at: icon(c, pics[1], x1, t, at, o)
        a_, b_ = x0 + ic * 0.72, x1 - ic * 0.72; n = 7
        def dots(m, P):
            for i in range(n):                                                       # they leave one after another and keep coming
                q = (t - t0 - 0.45) / 1.15 - i / n
                if q <= 0: continue
                q %= 1.0; e = kit.smooth(q); kit.dot(m, P, a_ + (b_ - a_) * e, cy - 18 * K * np.sin(np.pi * e), (4 + 6 * np.sin(np.pi * q)) * K)
        c.put(*kit.vector((a_ - 20, cy - 50 * K, b_ + 20, cy + 30 * K), dots, acc), alpha=o)
        for im, x, s in zip(tx, (x0, x1), (t0 + 0.2, at + 0.2)):
            if im is not None: c.put(im, x, cy + ic * 0.5 + sl * 0.80, 0, 1, kit.clamp((t - s) / 0.2) * o)
    return kit.act(t0, t1, draw, name="icons", words=[(x, sl, s, (cx - 200, cy + ic * 0.5, cx + 200, low)) for x, cx, s in zip(labels, (x0, x1), (t0 + 0.4, at + 0.4)) if x])


def fill(t0, t1, share, label="", d=1.1):
    """share = 0..1 of the squares; the last ones come in the accent colour"""
    z, low = _room(t0, t1, 120 * K, "the squares"); rows, cols = 3, 12; sl = 52 * K if label else 0; room = z.y1 - z.y0 - sl * 1.4; g = 0.24; cell = min(room / (rows + (rows - 1) * g), z.w * 0.86 / (cols + (cols - 1) * g), 62 * K); st = cell * (1 + g)
    wide, tall = st * cols - cell * g, st * rows - cell * g; x0 = z.cx - wide / 2; y0 = max(z.y0, (z.y0 + z.y1) / 2 - (tall + sl * 1.4) / 2); n = int(round(kit.clamp(share) * rows * cols)); hot = max(1, round(0.12 * n)) if n else 0; ink = kit.room_ink(); acc = kit.accent(); dark = DARK if sum(ink) > 380 else LIGHT
    order = [(c_, r) for c_ in range(cols) for r in range(rows)]; lab = kit.shadow(kit.text(label, "main", kit.fit("main", label, wide * 0.5, sl, 40)[1], ink), 10, 0.35, 3) if label else None; snd(t0 + 0.15, "typing", "squares fill up", config.S("sound.item_db", -17) - 6)
    def boxes(m, P, which, grow):
        for i in which:
            q = grow(i)
            if q <= 0: continue
            cx, cy = x0 + order[i][0] * st + cell / 2, y0 + order[i][1] * st + cell / 2; h = cell / 2 * q; a, b = P(cx - h, cy - h), P(cx + h, cy + h); m[a[1] // 16:b[1] // 16, a[0] // 16:b[0] // 16] = 255
    def draw(c, t):
        o = _leave(t, t1); box = (x0 - 6, y0 - 6, x0 + wide + 6, y0 + tall + 6); every = range(rows * cols); up = kit.clamp((t - t0) / 0.2)
        grow = lambda i: kit.ease((t - t0 - 0.15 - d * i / max(1, n)) / 0.16)
        sp, x, y = kit.vector(box, lambda m, P: boxes(m, P, every, lambda i: 1.0), dark); c.put(sp, x, y, 0, 1, 0.34 * up * o)
        c.put(*kit.vector(box, lambda m, P: boxes(m, P, range(n - hot), grow), ink), alpha=0.94 * o)
        if hot: c.put(*kit.vector(box, lambda m, P: boxes(m, P, range(n - hot, n), grow), acc), alpha=o)
        if lab is not None: c.put(lab, x0 + lab.width / 2 - 36, y0 + tall + sl * 0.80, 0, 1, kit.clamp((t - t0 - 0.25) / 0.2) * o)
    return kit.act(t0, t1, draw, name="squares", words=[(label, sl, t0 + 0.5, (x0, y0, x0 + wide, y0 + tall + sl * 1.3))] if label else ())
