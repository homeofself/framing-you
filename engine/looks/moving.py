"""Graphics that move once and then stand still, each for one kind of sentence. They stand on a page of the library like the cards (cards.py);
the rolling number also stands in the room, behind the head.

  roll      a year or a number turns into the next one, digit by digit
  slider    a number goes from one value to another, and a slider goes with it
  ring      names on a circle, joined as they are said, with what holds them together in the middle
  waves     two voices: the first is drawn from their own recording, the second answers it in the accent colour
  network   dots spread out from the middle and join, while the number counts up"""
import re
import numpy as np, cv2
import config
from . import depth, kit
from .cards import Card, _count, _in, _line, pop, snd

W, H, K = kit.W, kit.H, kit.K


# ---- a number that turns into the next one ------------------------------------------------------------------------------------------
def _reel(a, b):
    """the digits a column passes: 6 -> 7 is one step, 9 -> 2 goes 9 0 1 2; anything but a digit is swapped in one step"""
    if a == b: return [a]
    if not (a.isdigit() and b.isdigit()): return [a, b]
    x, y = int(a), int(b); return [str((x + i) % 10) for i in range((y - x) % 10 + 1)]


def roll(t0, t1, a, b, label="", at=None, place="room", bg=None):
    """at = when the new one is said"""
    a, b = str(a), str(b); n = max(len(a), len(b)); a, b = a.rjust(n), b.rjust(n); at = max(t0 + 0.25, (at - 0.12) if at else t0 + 0.7); big = a.replace(" ", "") if len(a.replace(" ", "")) > len(b.replace(" ", "")) else b.replace(" ", "")
    if place in ("full", "split"):
        z = Card(t0, t1, place, bg); size = min(kit.fit("display", big, z.w * 0.92, 470 * K, 100)[1], z.h * (0.62 if label else 0.9)); ink, acc = z.ink, z.acc; cap = 0.86 * size; yc = z.cy - (0.36 * size if label else 0); xc = z.cx; shade = None
    else:
        _, size, cap, _, base, q = depth._lay(t0, t1, big, "room" if place == "auto" else place, 430); ink = kit.room_ink(); acc = kit.accent(); yc = base - cap / 2; xc = W / 2 if config.PORTRAIT else q.face_x; z = None; shade = (0, 0, 0)
    f = kit.font("display", size); adv = [max(f.getlength(x) if x != " " else 0, f.getlength(y) if y != " " else 0) if x != y else f.getlength(x) for x, y in zip(a, b)]; tot = sum(adv); xs = [xc - tot / 2 + sum(adv[:i]) + adv[i] / 2 for i in range(n)]
    reels = [_reel(x, y) for x, y in zip(a, b)]; cell = int(1.22 * cap); spr = {}
    def glyph(ch, hot):
        if (ch, hot) not in spr:
            im = np.zeros((cell, int(max(adv) + 60), 4), np.float32)
            if ch != " ":
                g = kit.premul(kit.text(ch, "display", size, acc if hot else ink)); r = np.where(kit.premul(kit.text("0", "display", size, ink))[..., 3].max(1) > 0.4)[0]; mid = (r[0] + r[-1]) / 2; y = int(round(cell / 2 - mid)); x = (im.shape[1] - g.shape[1]) // 2
                sy0, sx0 = max(0, -y), max(0, -x); h_, w_ = min(g.shape[0] - sy0, cell - max(0, y)), min(g.shape[1] - sx0, im.shape[1] - max(0, x)); im[max(0, y):max(0, y) + h_, max(0, x):max(0, x) + w_] = g[sy0:sy0 + h_, sx0:sx0 + w_]
            spr[ch, hot] = im
        return spr[ch, hot]
    soft = np.clip(np.minimum(np.arange(cell), np.arange(cell)[::-1]) / (0.08 * cell), 0, 1).astype(np.float32)[:, None, None]
    def draw(c, t):
        o = kit.clamp((t - t0) / 0.14) * (1.0 if z else kit.smooth((t1 - t) / 0.26)); g = kit.Canvas(); rise = (1 - kit.ease((t - t0) / 0.45)) * (0.9 * cap if not z else 30)
        for i, r in enumerate(reels):
            last = len(r) - 1; d = 0.34 + 0.07 * min(last, 6); u = kit.ease((t - at - 0.05 * (n - 1 - i)) / d) * last if last else 0.0
            if u <= 0: g.put(glyph(r[0], False), xs[i], yc)
            elif u == last: g.put(glyph(r[-1], True), xs[i], yc)
            else:
                k = int(np.clip(np.floor(u), 0, last)); v = u - k; out = np.zeros_like(glyph("0", False))
                for j in (k - 1, k, k + 1):
                    if not 0 <= j <= last: continue
                    dy = (j - u) * cell; out += cv2.warpAffine(glyph(r[j], j == last), np.float32([[1, 0, 0], [0, 1, dy]]), (out.shape[1], cell), flags=cv2.INTER_LINEAR)
                g.put(np.clip(out, 0, 1) * soft, xs[i], yc)
        if shade is not None: d_ = g.a.copy(); d_[..., :3] = 0; c.put(cv2.GaussianBlur(d_, (0, 0), 18), (W - 1) / 2, (H - 1) / 2 + 10 + rise, 0, 1, 0.24 * o)
        c.put(g.a, (W - 1) / 2, (H - 1) / 2 + rise, 0, 1, o)
        if lab is not None: _in(c, lab, xc, ly, t, t0 + 0.2)
    lab = None
    if label and z: ls = kit.fit("main", label, z.w, 88 * K, 50)[1]; lab = _line(label, "main", ls, ink); ly = yc + 0.5 * cap + 0.75 * ls + 20 * K
    snd(at, "typing", "the number rolls", config.S("sound.item_db", -17) - 5)
    box = (xc - tot / 2, yc - cap / 2, xc + tot / 2, yc + cap / 2)
    return kit.act(t0, t1, draw, name="rolling number", words=[(b.strip(), size, at + 0.5, box)] + ([(label, ls, t0 + 0.5, None)] if lab is not None else []))


# ---- from one value to another -------------------------------------------------------------------------------------------------------
def _between(a, b):
    """"10,000" and "500" -> f(u): the figures between them, written like the longer of the two"""
    d = lambda s: re.sub(r"[^\d]", "", s); dec = lambda s: re.search(r"[.,](\d{1,2})$", s.strip()) and len(re.findall(r"[.,]", s)) == 1
    ma, mb = re.search(r"\d[\d.,\u00a0 ]*\d|\d", a), re.search(r"\d[\d.,\u00a0 ]*\d|\d", b)
    if not ma or not mb: return (lambda u: a if u < 0.5 else b), 0.0, 1.0
    ra, rb = ma.group(0), mb.group(0); frac = dec(ra) or dec(rb); p = max([len(re.split(r"[.,]", x)[-1]) for x in (ra, rb) if dec(x)] or [0]); num = lambda s: float(s.replace(",", ".")) if dec(s) else float(d(s))
    va, vb = num(ra), num(rb); sep = next((c for x in (ra, rb) if not dec(x) for c in x if not c.isdigit()), ""); mark = next((c for x in (ra, rb) if dec(x) for c in x if not c.isdigit()), ",")
    def f(u):
        if u <= 0: return a
        if u >= 1: return b
        v = va + (vb - va) * u; s = f"{v:.{p}f}".replace(".", mark) if frac else f"{int(round(v)):,}".replace(",", sep); return b[:mb.start()] + s + b[mb.end():]
    return f, va, vb


def slider(t0, t1, a, b, label="", at=None, place="full", bg=None):
    """at = when the second value is said: the number lands on it"""
    z = Card(t0, t1, place, bg); a, b = str(a), str(b); f, va, vb = _between(a, b); d = 0.85; land = min(max(at or t0 + 1.7, t0 + 1.1), t1 - 0.5); s0 = land - d; big = max((a, b), key=lambda x: kit.font("display", 100).getlength(x)); size = min(kit.fit("display", big, z.w * 0.9, 400 * K, 110)[1], z.h * 0.5)
    ls = kit.fit("accent", label, z.w, 100 * K, 52)[1] if label else 0; cap = 0.86 * size; gap = 74 * K; tot = cap + gap + 44 * K + (1.35 * ls if label else 0); yn = z.cy - tot / 2 + cap / 2; yt = yn + cap / 2 + gap; x0, x1 = z.cx - 0.40 * z.w, z.cx + 0.40 * z.w; top_ = max(abs(va), abs(vb), 1e-6); pa, pb = (0.06 + 0.88 * abs(v) / top_ for v in (va, vb))
    lab = _line(label, "accent", ls, z.ink) if label else None; im = {}; snd(s0, "typing", "the slider moves", config.S("sound.item_db", -17) - 6); pop(land, "it lands")
    def draw(c, t):
        u = kit.smooth((t - s0) / d); x = f(u)
        if x not in im: im[x] = _line(x, "display", size, z.ink)
        c.put(im[x], z.cx, yn, 0, 1, kit.clamp((t - t0) / 0.12)); g = kit.ease((t - t0 - 0.05) / 0.35); kx = x0 + (x1 - x0) * (pa + (pb - pa) * u)
        box = (x0 - 50, yt - 46 * K, x1 + 50, yt + 46 * K); c.put(*kit.vector(box, lambda m, P: kit.path(m, P, [(x0, yt), (x1, yt)], g, 9 * K), z.soft), alpha=0.45)
        if g > 0.6: c.put(*kit.vector(box, lambda m, P: kit.path(m, P, [(x0, yt), (kx, yt)], 1.0, 14 * K), z.acc)); q = 30 * K * kit.back((t - t0 - 0.25) / 0.25); c.put(*kit.vector(box, lambda m, P: kit.dot(m, P, kx, yt, max(0.5, q)), z.ink)); c.put(*kit.vector(box, lambda m, P: kit.dot(m, P, kx, yt, max(0.5, q * 0.56)), z.acc))
        if lab is not None: _in(c, lab, z.cx, yt + 44 * K + 0.72 * ls, t, t0 + 0.3)
    return z.act(draw, "slider", [(b, size, land, None)] + ([(label, ls, t0 + 0.6, None)] if label else []))


# ---- names on a circle -----------------------------------------------------------------------------------------------------------------
def _circle(z, centre, items, si, fi, pt, turn):
    """the names on the circle and the middle as big as it fits between them -> (angles, places, lines of the middle, their size)"""
    n = len(items); ang = [-np.pi / 2 + 2 * np.pi * i / n + turn for i in range(n)]; at = []; room = (pt(0)[0] - z.cx) * 1.24
    for q, (x, _) in zip(ang, items): w = fi.getlength(x) / 2; px, py = pt(q); at.append((min(max(px, z.x0 + w), z.x1 - w), py))
    for _ in range(4):
        ls, sc = kit.block("accent", centre, room, 150 * K, 2, 30); tall = (0.9 + 1.05 * (len(ls) - 1)) * sc / 2
        free = min([room] + [2 * (abs(px - z.cx) - fi.getlength(x) / 2 - 34 * K) for (px, py), (x, _) in zip(at, items) if abs(py - z.cy) < tall + 0.6 * si])
        if free >= room - 1: break
        room = max(60, free)
    return ang, at, ls, sc


def ring(t0, t1, centre, items, place="full", bg=None):
    """items = [(name, when it is said)], 3-6 of them"""
    z = Card(t0, t1, "full" if place != "split" else place, bg); n = len(items); si = min([78 * K] + [kit.fit("main", x, z.w * 0.42, 78 * K, 46)[1] for x, _ in items]); fi = kit.font("main", si); wide = max(fi.getlength(x) for x, _ in items); rx, ry = min(z.w / 2 - 20, 0.40 * z.w), min(z.h / 2 - 0.7 * si, 0.46 * z.w)
    pt = lambda q: (z.cx + rx * np.cos(q), z.cy + ry * np.sin(q))
    ang, at, ls, sc = max((_circle(z, centre, items, si, fi, pt, turn) for turn in (0, np.pi / n)), key=lambda r: r[3]); mid = [_line(x, "accent", sc, z.ink) for x in ls]; im = [_line(x, "main", si, z.ink) for x, _ in items]; pad = 20 * K
    free = lambda x, y: all(abs(x - px) > fi.getlength(items[j][0]) / 2 + pad or abs(y - py) > 0.60 * si + pad * 0.5 for j, (px, py) in enumerate(at))
    arcs = []                                                  # from each name to the next: only where the line does not cross a name
    for i in range(n):
        q0, q1 = ang[i], ang[i] + 2 * np.pi / n; run, best = [], []
        for q in np.linspace(q0, q1, 90):
            if free(*pt(q)): run.append(pt(q))
            else: best = max(best, run, key=len); run = []
        arcs.append(max(best, run, key=len))
    end = items[-1][1] + 0.35
    for x, a in items: pop(a, x)
    def draw(c, t):
        def lines(m, P):
            for i in range(n):
                s = items[i + 1][1] - 0.10 if i < n - 1 else end; u = kit.smooth((t - s) / 0.34)
                if u > 0 and len(arcs[i]) > 1: kit.path(m, P, arcs[i], u, 7 * K)
        c.put(*kit.vector((z.cx - rx - 20, z.cy - ry - 20, z.cx + rx + 20, z.cy + ry + 20), lines, z.acc))
        for (x, a), (px, py), i in zip(items, at, im): _in(c, i, px, py, t, a, 0.28, 16)
        for j, i in enumerate(mid): _in(c, i, z.cx, z.cy + (j - (len(mid) - 1) / 2) * sc * 1.05, t, t0 + 0.05)
    return z.act(draw, "ring", [(centre, sc, t0 + 0.4, None)] + [(x, si, a + 0.3, None) for x, a in items])


# ---- two voices ------------------------------------------------------------------------------------------------------------------------
def _voice(t0, t1, n):
    """how loud they really are between t0 and t1, in n steps (0..1); without a recording: an even murmur"""
    try:
        import os, soundfile as sf
        y, sr = sf.read(os.path.join(config.WORK, "voice_raw.wav"), dtype="float32", always_2d=True); y = np.abs(y[int(t0 * sr):int(t1 * sr)]).mean(1); e = np.array([float(np.sqrt((q ** 2).mean())) if len(q) else 0.0 for q in np.array_split(y, n)])
        if e.max() > 1e-4: return np.clip(e / np.percentile(e, 96), 0.05, 1) ** 0.8
    except (OSError, RuntimeError, ValueError): pass
    r = np.random.default_rng(4); return np.clip(0.35 + 0.3 * np.sin(np.arange(n) * 0.7) + r.uniform(-0.2, 0.3, n), 0.08, 1)


def waves(t0, t1, a, b, at=None, place="full", bg=None):
    """at = when the second one is said"""
    z = Card(t0, t1, "full" if place != "split" else place, bg); at = min(max(at or t0 + (t1 - t0) * 0.42, t0 + 0.6), t1 - 0.6); n = 44; e = _voice(max(0.0, t0 - 0.6), max(0.0, t0 - 0.6) + 3.2, n); e = np.maximum(e, 0.06); s = min(kit.fit("main", a, z.w, 84 * K, 52)[1], kit.fit("accent", b, z.w, 96 * K, 52)[1]); wide = 0.88 * z.w; st = wide / n; amp = min(0.17 * z.h, 150 * K)
    rows = [(z.cy - 0.24 * z.h, _line(a, "main", s, z.ink), z.ink, t0 + 0.08), (z.cy + 0.27 * z.h, _line(b, "accent", int(s * 1.12), z.ink), z.acc, at)]; x0 = z.cx - wide / 2 + st / 2; pop(at, b); snd(t0 + 0.05, "typing", "a voice is drawn", config.S("sound.item_db", -17) - 8)
    def draw(c, t):
        for y, lab, ink, s0 in rows:
            if t < s0: continue
            def bars(m, P):
                for i in range(n):
                    q = kit.back((t - s0 - 0.016 * i) / 0.22)
                    if q <= 0: continue
                    live = 1 + 0.10 * np.sin(9 * (t - s0) + i * 0.9) * kit.clamp((s0 + 1.3 - t) / 0.5); h = amp * e[i] * q * live; kit.path(m, P, [(x0 + i * st, y - h), (x0 + i * st, y + h)], 1.0, st * 0.46)
            c.put(*kit.vector((z.cx - wide / 2 - 12, y - amp * 1.2, z.cx + wide / 2 + 12, y + amp * 1.2), bars, ink)); _in(c, lab, z.cx, y - amp - 0.72 * s, t, s0 + 0.05, 0.28, 14)
    return z.act(draw, "two voices", [(a, s, t0 + 0.4, None), (b, s, at + 0.4, None)])


# ---- dots that join ----------------------------------------------------------------------------------------------------------------------
def network(t0, t1, num, label="", place="full", bg=None, dots=64):
    z = Card(t0, t1, "full" if place != "split" else place, bg); num = str(num); size = min(kit.fit("display", num, z.w * 0.52, 300 * K, 100)[1], z.h * 0.4); ls = kit.fit("main", label, z.w * 0.6, 76 * K, 48)[1] if label else 0; cap = 0.86 * size; tot = cap + (1.5 * ls if label else 0); yn = z.cy - tot / 2 + cap / 2; f = kit.font("display", size)
    hw, hh = max(f.getlength(num), kit.font("main", ls).getlength(label) if label else 0) / 2 + 46 * K, tot / 2 + 40 * K; r = np.random.default_rng(11); pts = []
    for i in range(4000):                                     # spread evenly, none under the words
        x, y = r.uniform(z.x0 - 20, z.x1 + 20), r.uniform(z.y0, z.y1)
        if abs(x - z.cx) < hw and abs(y - z.cy) < hh: continue
        if all((x - a) ** 2 + (y - b) ** 2 > (0.092 * z.w) ** 2 for a, b in pts): pts.append((x, y))
        if len(pts) >= dots: break
    p = np.array(pts, np.float32); far = np.hypot(p[:, 0] - z.cx, p[:, 1] - z.cy); far = far / far.max(); D = np.hypot(p[:, None, 0] - p[None, :, 0], p[:, None, 1] - p[None, :, 1]); hot = r.random(len(p)) < 0.22; links = set()
    for i in range(len(p)):
        for j in np.argsort(D[i])[1:3]:
            a, b = p[i], p[j]; cross = any(abs(a[0] + (b[0] - a[0]) * q - z.cx) < hw - 10 and abs(a[1] + (b[1] - a[1]) * q - z.cy) < hh - 10 for q in (0.25, 0.5, 0.75))
            if not cross: links.add((min(i, int(j)), max(i, int(j))))
    links = sorted(links, key=lambda l: far[l[0]] + far[l[1]]); at = _count(num); d = min(0.9, 0.35 * (t1 - t0)); im = {}; lab = _line(label, "main", ls, z.ink) if label else None; box = (z.x0 - 40, z.y0 - 20, z.x1 + 40, z.y1 + 20); snd(t0 + 0.05, "typing", "dots spread and are counted", config.S("sound.item_db", -17) - 6)
    def draw(c, t):
        go = [kit.ease((t - t0 - 0.02 - 0.22 * q) / 0.55) for q in far]; q_ = np.stack([z.cx + (p[:, 0] - z.cx) * go, z.cy + (p[:, 1] - z.cy) * go], 1)
        def lines(m, P):
            for i, (a, b) in enumerate(links): kit.path(m, P, [tuple(q_[a]), tuple(q_[b])], kit.smooth((t - t0 - 0.70 - 0.6 * i / len(links)) / 0.28), 4 * K)
        c.put(*kit.vector(box, lines, z.acc), alpha=0.85)
        for which, ink in ((~hot, z.ink), (hot, z.acc)):
            c.put(*kit.vector(box, lambda m, P: [kit.dot(m, P, q_[i][0], q_[i][1], (8 if which is not hot else 11) * K * kit.clamp(go[i] * 3)) for i in np.where(which)[0] if go[i] > 0.02], ink))
        x = at(kit.ease((t - t0) / d))
        if x not in im: im[x] = _line(x, "display", size, z.ink)
        c.put(im[x], z.cx, yn - 0.02 * size, 0, 1, kit.clamp((t - t0 - 0.28) / 0.16))
        if lab is not None: _in(c, lab, z.cx, yn + cap / 2 + 0.85 * ls, t, t0 + 0.35)
    return z.act(draw, "dots that join", [(num, size, t0 + d, None)] + ([(label, ls, t0 + 0.7, None)] if label else []))
