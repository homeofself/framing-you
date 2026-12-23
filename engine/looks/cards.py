"""Cards: the video cuts from the person to a full-screen (or half-screen) card on a real surface (grid, paper, cardboard: library.py), shows
one idea, and cuts back. The words and shapes stand in the upper middle, the captions keep their own line (dark on a light surface).

  title / ending   a small lead-in and the key words large; *stars* mark the key words, a hand-drawn line goes under them
  points           a list, one line per phrase, each ticked as it is said
  number           counts up to the figure and circles it
  headline         a clipping whose marked words are highlighted as they are said
  hub              one word in the middle, what belongs to it around it, one line at a time
  compare          two things side by side: the first crossed out, the second circled
  photo            a picture taped on the surface
  mark             one arrow, circle, highlight, line, cross or tape of the library, anywhere (looks.mark)

One thing moves at a time: a card is cut in, its words come in once, the mark is drawn, and then it stands still."""
import re
import numpy as np, cv2
from PIL import Image
import config, layout, library
import timeline as TL
from handmade import motion as HM, torn
from . import depth, kit, stage

W, H, K = kit.W, kit.H, kit.K
AUTO = "full"                                        # looks._run: place="auto" means a full screen in this look
DARK, LIGHT = (24, 23, 22), (250, 248, 242)
_n = {"bg": 0, "whoosh": 0, "pop": 0}


# ---- sound: only what moves is heard --------------------------------------------------------------------------------------------
def items_heard(): return config.S("preferences.pop_density", "rare") != "none"            # they chose silence on words and drawings: only what moves the picture is heard
def snd(t, name, note, gain, align="start", item=True):
    import gx
    if config.S("sound.moves", True) and (items_heard() or not item): gx.snd(t, "lib", note, name=name, gain_db=gain, align=align)
def whoosh(t, note="card"): _n["whoosh"] += 1; snd(t, f"whoosh_{1 + (_n['whoosh'] - 1) % 3}", note, config.S("sound.whoosh_db", -15), "peak", item=False)
def pop(t, note="item"):
    _n["pop"] += 1; snd(t, f"pop_{1 + (_n['pop'] - 1) % 3}", note, config.S("sound.item_db", -17))
def pen(t, d, note="mark"):
    import gx
    if config.S("sound.moves", True) and items_heard(): gx.snd(t, "marker", note, d=round(max(0.12, d), 3))


# ---- the card -------------------------------------------------------------------------------------------------------------------
def caption_top():
    """where the caption line begins (the same rule as captions.py), so that a card never stands on it"""
    if not config.PORTRAIT: return H - config.S("captions.bottom_margin") - 110
    F = layout._faces(); b = np.array([x for r in F.values() for x in r], np.float32); eye, mouth = (b[:, 5] + b[:, 7]) / 2, (b[:, 11] + b[:, 13]) / 2
    return float(min(np.median(np.maximum(b[:, 1] + b[:, 3] + 12, mouth + 0.55 * (mouth - eye))) + config.S("captions.below_chin_faces") * np.median(b[:, 3]), config.S("captions.lowest_top")))


def on_light(a):
    """the accent for lines on a light surface: a bright yellow turns to amber instead of to mud; a pale one is only darkened"""
    import colorsys
    if max(a) - min(a) < 24: return kit.on_paper(a, 0.36)
    h, l, q = colorsys.rgb_to_hls(*(v / 255 for v in a)); h = h - 0.045 if 0.10 < h < 0.19 else h; c = tuple(int(255 * v) for v in colorsys.hls_to_rgb(h, l, q))
    while kit.lum(c) > 0.62 and l > 0.2: l -= 0.02; c = tuple(int(255 * v) for v in colorsys.hls_to_rgb(h, l, q))
    return c


class Card:
    def __init__(s, t0, t1, place, bg, need=420):
        s.t0, s.t1 = t0, t1; names = config.S("graphics.backgrounds", ["dark_grid", "light_grid"]) or ["dark_grid"]
        if bg is None: bg = names[_n["bg"] % len(names)]; _n["bg"] += 1
        s.bg = bg; tone = library.item("backgrounds", bg)["tone"]; s.light = tone == "light"; s.mode = "full"; M = int(84 * K)
        if place == "split" and config.PORTRAIT: s._split(need, M)
        if s.mode == "full":
            stage._bg(t0, t1, "full", "lib:" + bg, 0, H, light=s.light, ease=None); y1 = caption_top() - 70
            s.x0, s.x1, s.y0, s.y1 = M, W - M, max(kit.top() + 40, 0.14 * H) if config.PORTRAIT else 0.07 * H, y1
        s.ink = DARK if s.light else LIGHT; a = kit.accent(); s.raw = a; s.acc = on_light(a) if s.light else a if kit.lum(a) > 0.24 else tuple(int(v + (255 - v) * 0.45) for v in a)
        under = library.colour(bg); s.soft = tuple(int(i * 0.72 + b * 0.28) for i, b in zip(s.ink, under))
        if sum(abs(x - y) for x, y in zip(s.acc, under)) < 190: s.acc = s.ink          # an accent of the surface's own colour (amber on cardboard) can't be seen
        s.w, s.h, s.cx, s.cy = s.x1 - s.x0, s.y1 - s.y0, (s.x0 + s.x1) / 2, (s.y0 + s.y1) / 2
        whoosh(t0, "card in")

    def _split(s, need, M):
        """half a screen: the picture is cut lower (it never slides) and the surface fills the part above the head"""
        _, hair, _, chin, fx, fh = kit.speaker(s.t0, s.t1); drop = int(max(0, min(0.46 * H - hair, config.S("graphics.split_chin", 1360) - chin))); y0, y1 = kit.top(), hair + drop - 24
        if y1 - y0 < 330 or TL.bg_at(TL.f(s.t0 + 0.05)) is not None: print(f"  note: no room for half a screen at {s.t0:.1f} s (a close shot): the card is full screen"); return
        s.mode = "split"; stage._bg(s.t0, s.t1, "split", "lib:" + s.bg, drop, int(hair + drop + 0.30 * fh), light=s.light, edge="sheet", ease=None); s.x0, s.x1, s.y0, s.y1 = M, W - M, y0, y1

    def act(s, draw, name, words, **kw): return kit.act(s.t0, s.t1, draw, name=name, words=words, **kw)


def _np(im): return kit.premul(im) if isinstance(im, Image.Image) else im
def sprite(id, u, ink, w=None, h=None):
    """a mark of the library (or the editor's own) drawn up to u, w x h px (one of them: the shape is kept)"""
    im = library.mark_frame(id, u, ink)
    if im is None:
        if u <= 0: return None
        im = library.own_mark(library.item("marks", id)["kind"], u, ink)
    k = (w / im.shape[1] if w else h / im.shape[0]); size = (max(2, int(w or im.shape[1] * k)), max(2, int(h or im.shape[0] * k)))
    return cv2.resize(im, size, interpolation=cv2.INTER_AREA if size[0] < im.shape[1] else cv2.INTER_LINEAR)
def put_mark(c, id, u, ink, cx, cy, w=None, h=None, rot=0.0, alpha=1.0):
    im = sprite(id, u, ink, w, h)
    if im is not None: c.put(im, cx, cy, rot, 1, alpha)


def family(kind):
    """the mark the creator's choice of tool gives for a kind (style graphics.marks: marker | pen | chalk)"""
    f = config.S("graphics.marks", "marker") or "marker"
    return {"marker": {"arrow": "arrow", "circle": "circle", "line": "highlight_long", "cross": "cross", "highlight": "highlight"},
            "pen": {"arrow": "arrow_thin", "circle": "circle_pen", "line": "line", "cross": "cross", "highlight": "highlight_round"},
            "chalk": {"arrow": "arrow_block", "circle": "circle_chalk", "line": "line_simple", "cross": "cross", "highlight": "highlight_thick"}}[f][kind]


# ---- words ----------------------------------------------------------------------------------------------------------------------
def parts(text):
    """"One *clear idea*" -> ("One", "clear idea", ""); without stars the last word (the last two, when it is short) is the key"""
    m = re.search(r"\*(.+?)\*", str(text))
    if m: return text[:m.start()].strip(), m.group(1).strip(), text[m.end():].strip()
    w = str(text).split(); n = 1 if len(w) < 3 or len(w[-1]) > 4 else 2; return " ".join(w[:-n]), " ".join(w[-n:]), ""


def _line(txt, kind, size, ink): return kit.text(txt, kind, size, ink, pad=int(16 + size * 0.1))
def _in(c, im, x, y, t, a, d=0.36, dy=34, alpha=1.0):
    """a line of words comes up once and stays"""
    u = kit.ease((t - a) / d)
    if t >= a: c.put(im, x, y + (1 - u) * dy, 0, 1, kit.clamp((t - a) / (d * 0.7)) * alpha)


def _stack(card, rows, gap=0.16):
    """rows = [(sprite, size)] set under each other, centred on the card -> their y centres"""
    hs = [s * (1.0 + gap) for _, s in rows]; y = card.cy - sum(hs) / 2; out = []
    for h in hs: out.append(y + h / 2); y += h
    return out


def title(t0, t1, text, sub=None, place="auto", bg=None, mark=True):
    if place == "room": return depth.title(t0, t1, text.replace("*", ""), sub, "room")
    z = Card(t0, t1, place, bg); lead, key, tail = parts(text); big = min(250 * K, z.h * 0.42); lk, sk = kit.block("accent", key, z.w, big, 2 if len(key.split()) > 1 else 1, 80)
    rows, words, when = [], [], []
    sl = max(56 * K, min(0.42 * sk, 104 * K))
    if lead: ll, s_ = kit.block("main", lead, z.w, sl, 2, 52); rows += [(_line(x, "main", s_, z.ink), s_) for x in ll]; when += [t0 + 0.06] * len(ll); words.append((lead, s_, t0 + 0.4, None))
    k0 = len(rows); ta = t0 + (0.30 if lead else 0.06); rows += [(_line(x, "accent", sk, z.ink), sk) for x in lk]; when += [ta + 0.08 * i for i in range(len(lk))]; words.append((key, sk, ta + 0.4, None))
    if tail: ll, s_ = kit.block("main", tail, z.w, sl, 2, 52); rows += [(_line(x, "main", s_, z.ink), s_) for x in ll]; when += [ta + 0.25] * len(ll); words.append((tail, s_, ta + 0.5, None))
    if sub: f, s_ = kit.fit("ui", sub, z.w, 50 * K, 42); rows.append((_line(sub, "ui", s_, z.soft), s_ * 1.7)); when.append(ta + 0.45); words.append((sub, s_, ta + 0.8, None))
    ys = _stack(z, rows); last = k0 + len(lk) - 1; ww = kit.font("accent", sk).getlength(lk[-1]); m0, md = ta + 0.55, 0.34
    if mark: pen(m0, md, "line under the key words")
    def draw(c, t):
        if mark: put_mark(c, family("line"), kit.smooth((t - m0) / md), z.acc, z.cx, ys[last] + 0.44 * sk, w=min(z.w, ww * 1.04), h=max(16, 0.085 * sk))
        for (im, _), y, a in zip(rows, ys, when): _in(c, im, z.cx, y, t, a)
    return z.act(draw, "card: words", words)


def ending(t0, t1, text, sub=None, place="auto", bg=None): return title(t0, t1, text, sub, place, bg)


def points(t0, t1, items, place="auto", bg=None):
    if place == "room": return depth.points(t0, t1, items, "room")
    z = Card(t0, t1, place, bg, 480); n = len(items); step = min(220 * K, z.h / max(n, 2)); box = 0.42 * step; tx = box + 0.24 * step; s = min(kit.fit("main", x, z.w - tx, 0.60 * step, 44)[1] for x, _ in items)
    im = [_line(x, "main", s, z.ink) for x, _ in items]; f = kit.font("main", s); wide = tx + max(f.getlength(x) for x, _ in items); x0 = z.cx - wide / 2; ys = [z.cy + (i - (n - 1) / 2) * step for i in range(n)]
    def ticks(c, t):
        for (x, a), y in zip(items, ys):
            if t < a: continue
            u = kit.back(kit.clamp((t - a) / 0.26)); v = kit.smooth((t - a - 0.12) / 0.22); r = box / 2
            def shape(m, P):
                kit.path(m, P, [(x0 + r + r * np.cos(q), y + r * np.sin(q)) for q in np.linspace(-1.2, 5.2, 60)], u, 5 * K)
            c.put(*kit.vector((x0 - 12, y - r - 12, x0 + 2 * r + 12, y + r + 12), shape, z.ink))
            c.put(*kit.vector((x0 - 12, y - r - 30, x0 + 2 * r + 40, y + r + 12), lambda m, P: kit.path(m, P, [(x0 + 0.42 * r, y + 0.02 * r), (x0 + 0.88 * r, y + 0.48 * r), (x0 + 1.9 * r, y - 0.72 * r)], v, 10 * K), z.acc))
    def draw(c, t):
        ticks(c, t)
        for (x, a), i, y in zip(items, im, ys): _in(c, i, x0 + tx + f.getlength(x) / 2, y, t, a, 0.3, 0)
    for x, a in items: pop(a, x)
    return z.act(draw, "card: list", [(x, s, a + 0.3, None) for x, a in items])


def _count(num):
    """"1,200+" -> f(u): the same text with the figure counted up to u; other text stays as it is"""
    m = re.search(r"\d[\d.,\u00a0 ]*\d|\d", num)
    if not m: return lambda u: num
    raw = m.group(0); d = re.sub(r"\D", "", raw); dec = re.search(r"[.,](\d{1,2})$", raw); sep = next((c for c in raw if not c.isdigit()), "")
    if dec and len(re.sub(r"\d", "", raw)) == 1:                             # 3,5 · 99.9
        v, p = float(raw.replace(",", ".")), len(dec.group(1)); return lambda u: num[:m.start()] + f"{v * u:.{p}f}".replace(".", raw[-p - 1]) + num[m.end():]
    v = int(d); year = not sep and 1900 <= v <= 2100
    def f(u):
        x = int(round(v - (1 - u) * 12)) if year else int(round(v * u)); s = f"{x:,}".replace(",", sep) if sep else str(x)      # a year comes from the years just before it
        return num[:m.start()] + s + num[m.end():]
    return f


def number(t0, t1, num, label="", place="auto", bg=None, mark=True):
    if place == "room": return depth.number(t0, t1, num, label, "room")
    z = Card(t0, t1, place, bg); num = str(num); f, s = kit.fit("display", num, z.w * 0.82, min(420 * K, z.h * 0.52), 120); lab = kit.block("main", label, z.w, 92 * K, 2, 52) if label else ([], 0); at = _count(num)
    li = [_line(x, "main", lab[1], z.ink) for x in lab[0]]; lh = lab[1] * 1.12 * len(li); cap = 0.86 * s; tot = cap + (0.30 * s + lh if li else 0); yn = z.cy - tot / 2 + cap / 2; yl = yn + cap / 2 + 0.30 * s
    im = {}; d = 0.0 if at(0) == num else min(0.95, (t1 - t0) * 0.35); m0 = t0 + d + 0.18; nw = f.getlength(num)
    if mark: pen(m0, 0.42, "circle round the figure")
    if d: snd(t0 + 0.02, "typing", "the figure counts up", config.S("sound.item_db", -17) - 6)
    def draw(c, t):
        x = at(kit.ease((t - t0) / d) if d else 1.0)
        if x not in im: im[x] = _line(x, "display", s, z.ink)
        if mark: put_mark(c, family("circle"), kit.smooth((t - m0) / 0.42), z.acc, z.cx, yn, w=min(W - 60, nw * 1.22 + 110 * K), h=cap * 1.42)
        c.put(im[x], z.cx, yn - 0.02 * s, 0, 1, kit.clamp((t - t0) / 0.12))
        for i, l in enumerate(li): _in(c, l, z.cx, yl + (i + 0.5) * lab[1] * 1.12, t, t0 + 0.25)
    return z.act(draw, "card: number", [(num, s, t0 + d, None)] + ([(label, lab[1], t0 + 0.6, None)] if label else []))


def headline(t0, t1, text, marks=(), source="", place="auto", bg=None):
    """a clipping: *stars* mark the words the highlighter goes over; marks = the moment each of them is said (else one after another).
    place="room": the clipping hangs in their room, behind the head"""
    plain, spans, i = "", [], 0
    for j, p in enumerate(re.split(r"\*(.+?)\*", str(text))):
        if j % 2: spans.append((len(plain), len(plain) + len(p)))
        plain += p
    if place == "room": q = stage.zone(t0, t1, None, 300, "room"); z = None; zx, zy, zw, zh, tuck = q.cx, q.cy, q.w, q.h, q.tuck
    else: z = Card(t0, t1, place, bg); zx, zy, zw, zh, tuck = z.cx, z.cy, z.w, z.h, 0
    pw = min(zw, 900 * K); pad = 96 * K if z else 60 * K; hh = (zh if z else zh + 0.5 * tuck) - pad - 24 - (54 * K if source else 0); best = None
    for n in range(1, 5):                                                  # as many lines as give the biggest letters in the room there is
        l, z_ = kit.block("main", plain, pw - 110 * K, 128 * K, n, 40); z_ = min(z_, hh / (1.12 * len(l)))
        if best is None or z_ > best[1] * 1.06: best = (l, z_)
    ls, s = best; f = kit.font("main", s); lh = 1.12 * s; pw = max(f.getlength(l) for l in ls) + 110 * K; ph = int(lh * len(ls) + pad + (54 * K if source else 0))
    sheet = torn.scrap(int(pw), ph, HM.settings()["client"], "clip" + plain[:20], (246, 243, 235), "newsprint", 7.0); y0 = zy - ph / 2 if z else max(q.y0 + 6, q.y1 + 0.5 * tuck - ph); top = y0 + pad / 2; words = [_line(l, "main", s, DARK) for l in ls]
    runs, pos = [], 0                                                       # the highlighted stretches, line by line
    for li, l in enumerate(ls):
        for si, (a, b) in enumerate(spans):
            x, y = max(a, pos), min(b, pos + len(l))
            if y > x: runs.append((si, li, f.getlength(l[:x - pos]), f.getlength(l[x - pos:y - pos])))
        pos += len(l) + 1
    begin = lambda i: marks[i] if i < len(marks) else t0 + 0.55 + 0.5 * i
    jobs, at = [], {}
    for si, li, x, w_ in runs: a = max(begin(si), at.get(si, 0)); d = float(np.clip(w_ / 1500, 0.16, 0.42)); at[si] = a + d; jobs.append((a, d, li, x, w_)); pen(a, d, "highlighter")
    snd(t0, "paper", "clipping", config.S("sound.whoosh_db", -15) - 3)
    hl = kit.accent() if kit.lum(kit.accent()) > 0.35 else (255, 226, 64); cap = [_line(source, "ui", 40 * K, (110, 106, 100))] if source else []; X0 = zx - (pw - 110 * K) / 2; first, out = t0 + 0.02, 0.0 if z else 0.2
    def draw(c, t):
        g = kit.Canvas(); g.put(sheet, zx, y0 + ph / 2)
        for a, d, li, x, w_ in jobs: put_mark(g, "highlight", kit.smooth((t - a) / d), hl, X0 + x + w_ / 2, top + (li + 0.5) * lh + 0.03 * s, w=w_ + 0.24 * s, h=0.92 * s)
        for li, im in enumerate(words): g.put(im, X0 + f.getlength(ls[li]) / 2, top + (li + 0.5) * lh)
        for im in cap: g.put(im, X0 + kit.font("ui", 40 * K).getlength(source) / 2, top + len(ls) * lh + 32 * K)
        u = kit.ease((t - first) / 0.3); c.put(g.a, W / 2, H / 2 + (1 - u) * 46, -1.4, 1, kit.clamp((t - t0) / 0.14) * (kit.clamp((t1 - t) / out) if out else 1))
    box = None if z else (X0, top, X0 + pw - 110 * K, top + len(ls) * lh)
    return kit.act(t0, t1, draw, name="clipping", words=[(plain, s, t0 + 0.35, box)])


SPOTS = {1: [(0.5, 0.9)], 2: [(0.22, 0.08), (0.78, 0.92)], 3: [(0.22, 0.08), (0.80, 0.24), (0.5, 0.94)], 4: [(0.22, 0.08), (0.78, 0.16), (0.22, 0.86), (0.78, 0.94)], 5: [(0.24, 0.05), (0.78, 0.16), (0.20, 0.80), (0.80, 0.76), (0.5, 0.98)],
         6: [(0.24, 0.05), (0.78, 0.14), (0.14, 0.32), (0.86, 0.70), (0.22, 0.86), (0.74, 0.97)]}
def hub(t0, t1, centre, items, place="auto", bg=None):
    """one word in the middle and what belongs to it around it: a line goes out to each one as it is said (up to 6)"""
    z = Card(t0, t1, "full" if place != "split" else place, bg); items = items[:6]; f, s = kit.fit("accent", centre, z.w * 0.62, 250 * K, 80); si = min([96 * K] + [kit.fit("main", x, z.w * 0.46, 96 * K, 46)[1] for x, _ in items])
    fi = kit.font("main", si); P0 = []; ci = _line(centre, "accent", s, z.ink); im = [_line(x, "main", si, z.ink) for x, _ in items]; hw, hh = f.getlength(centre) / 2 + 36 * K, 0.50 * s
    for (x, _), (px, py) in zip(items, SPOTS[len(items)]): w2 = fi.getlength(x) / 2; P0.append((min(max(z.x0 + px * z.w, z.x0 + w2), z.x1 - w2), z.y0 + py * z.h))
    def ends(x, y):
        dx, dy = x - z.cx, y - z.cy; L = max(1.0, np.hypot(dx, dy)); k0 = min(hw / max(1e-3, abs(dx)), hh / max(1e-3, abs(dy))); k1 = 1 - 0.75 * si / L; return (z.cx + dx * k0, z.cy + dy * k0), (z.cx + dx * max(k0, k1), z.cy + dy * max(k0, k1) - np.sign(dy) * 4)
    def draw(c, t):
        _in(c, ci, z.cx, z.cy, t, t0 + 0.05)
        for (x, a), (px, py), i in zip(items, P0, im):
            if t < a: continue
            p, q = ends(px, py); u = kit.smooth((t - a) / 0.26); c.put(*kit.vector((min(p[0], q[0]) - 14, min(p[1], q[1]) - 14, max(p[0], q[0]) + 14, max(p[1], q[1]) + 14), lambda m, P: kit.path(m, P, [p, q], u, 7 * K), z.acc)); _in(c, i, px, py, t, a + 0.12, 0.26, 0)
    for x, a in items: pop(a, x)
    return z.act(draw, "card: hub", [(centre, s, t0 + 0.4, None)] + [(x, si, a + 0.35, None) for x, a in items])


def compare(t0, t1, left, right, at=None, place="auto", bg=None):
    """the first one crossed out, then the second one circled; at = the moment the second one is said"""
    z = Card(t0, t1, place, bg); at = at or t0 + (t1 - t0) * 0.45; hw = z.w * 0.5 - 30 * K; stacked = config.PORTRAIT and max(len(left), len(right)) > 9; w_ = z.w * 0.8 if stacked else hw * 0.86
    la, sa = kit.block("main", left, w_, 130 * K, 2, 52); lb, sb = kit.block("accent", right, w_, 150 * K, 2, 56); ca, cb = ((z.cx, z.y0 + z.h * 0.26), (z.cx, z.y0 + z.h * 0.74)) if stacked else ((z.x0 + hw / 2, z.cy), (z.x1 - hw / 2, z.cy))
    ia, ib = [_line(x, "main", sa, z.soft) for x in la], [_line(x, "accent", sb, z.ink) for x in lb]; wa, wb = max(kit.font("main", sa).getlength(x) for x in la), max(kit.font("accent", sb).getlength(x) for x in lb); x0_, md = min(t0 + 0.5, at - 0.35), 0.32
    pen(x0_, md, "crossed out"); pen(at + 0.3, 0.4, "circled")
    def draw(c, t):
        if t >= at: put_mark(c, family("circle"), kit.smooth((t - at - 0.3) / 0.4), z.acc, *cb, w=min(wb * 1.28 + 80 * K, W - 50 if stacked else hw + 50 * K), h=sb * 1.15 * len(ib) + 110 * K)
        for i, im in enumerate(ia): _in(c, im, ca[0], ca[1] + (i - (len(ia) - 1) / 2) * sa * 1.1, t, t0 + 0.05)
        for i, im in enumerate(ib): _in(c, im, cb[0], cb[1] + (i - (len(ib) - 1) / 2) * sb * 1.05, t, at)
        u = kit.smooth((t - x0_) / md); red = (214, 58, 44) if z.light else (255, 92, 74)
        if u > 0: c.put(*kit.vector((ca[0] - wa / 2 - 50, ca[1] - 70 * K, ca[0] + wa / 2 + 50, ca[1] + 70 * K), lambda m, P: kit.path(m, P, [(ca[0] - wa / 2 - 24, ca[1] + 16 * K), (ca[0], ca[1] - 4 * K), (ca[0] + wa / 2 + 24, ca[1] - 20 * K)], u, 13 * K), red))
    return z.act(draw, "card: compare", [(left, sa, t0 + 0.35, None), (right, sb, at + 0.35, None)])


def photo(t0, t1, file, label="", place="auto", bg=None):
    """a picture taped on the surface, with a word under it"""
    if place == "room":
        from . import LOOKS
        return LOOKS["paper"].photo(t0, t1, file, label, "room")
    from .paper import _picture
    z = Card(t0, t1, place, bg); im = _picture(file, False, int(z.w * 0.92)); k = min(1.0, (z.h - (130 * K if label else 20)) / im.height); im = im.resize((max(8, int(im.width * k)), max(8, int(im.height * k))), Image.LANCZOS)
    fr = Image.new("RGB", (im.width + int(36 * K), im.height + int(36 * K)), (250, 249, 245)); fr.paste(im.convert("RGB"), (int(18 * K), int(18 * K))); card = kit.shadow(fr.convert("RGBA"), 22, 0.38, 12); lab = _line(label, "accent", kit.fit("accent", label, z.w, 84 * K, 52)[1], z.ink) if label else None
    y = z.cy - (60 * K if label else 0); th, tw = 62 * K, 230 * K; tape = "tape" if not z.light else "tape_dark"; snd(t0 + 0.02, "paper", "picture", config.S("sound.whoosh_db", -15) - 3)
    def draw(c, t):
        u = kit.ease((t - t0) / 0.3); c.put(card, z.cx, y + (1 - u) * 50, -1.6, 1, kit.clamp((t - t0) / 0.12)); put_mark(c, tape, kit.smooth((t - t0 - 0.28) / 0.16), LIGHT, z.cx, y - fr.height / 2 + 4, w=tw, h=th, rot=-3)
        if lab: _in(c, lab, z.cx, y + fr.height / 2 + 78 * K, t, t0 + 0.4)
    return z.act(draw, "card: picture", [(label, 84 * K, t0 + 0.75, None)] if label else (), picture=True)


def strike(t0, t1, text, at=None, place="auto"):
    """a big word in their room (behind the head) that gets crossed out at the moment `at`"""
    at = at or t0 + 0.8; _, s, cap, _, base, z = depth._lay(t0, t1, text, "auto" if place == "full" else place, 380); r = depth.word(t0, t1, text, "auto" if place == "full" else place, 380, "crossed word"); w = min(W - 40, kit.font("display", s).getlength(str(text).upper()) + 60)
    pen(at, 0.3, "crossed out")
    def draw(c, t): put_mark(c, "highlight_long" if family("line") == "highlight_long" else "line_simple", kit.smooth((t - at) / 0.3), kit.accent(), W / 2 if config.PORTRAIT else z.face_x, base - cap / 2, w=w, h=max(22, 0.09 * s), rot=-3, alpha=kit.clamp((t1 - t) / 0.28))
    kit.act(t0, t1, draw, name="cross out"); return r


def mark(t0, t1, id, box=None, tail=None, head=None, ink="accent", d=0.45, front=False, rot=0.0, sound=True):
    """one mark of the library, drawn on at t0 and gone at t1. box = (x0, y0, x1, y1) round a word or a thing; an arrow: tail=(x, y),
    head=(x, y). ink = accent | white | black | (r, g, b)"""
    it = library.item("marks", id) if id in library.ids("marks") else library.item("marks", family(id)); col = {"accent": kit.accent(), "white": LIGHT, "black": DARK}.get(ink, ink) if isinstance(ink, str) else ink
    if sound: snd(t0, "paper", "tape", -20) if it["kind"] == "tape" else pen(t0, d, it["id"])
    if tail is not None:
        a, b = np.array(it.get("tail", (0.02, 0.97)), float), np.array(it.get("head", (0.98, 0.04)), float); im = library.mark_frame(it["id"], 1.0, col)
        if im is None: im, a, b = library.own_mark("arrow", 1.0, col), np.array((0.06, 0.92)), np.array((0.94, 0.08))
        sz = np.array((im.shape[1], im.shape[0]), float); v0, v1 = (b - a) * sz, np.array(head, float) - np.array(tail, float); k = float(np.hypot(*v1) / np.hypot(*v0)); rot = float(np.degrees(np.arctan2(v1[1], v1[0]) - np.arctan2(v0[1], v0[0])))
        q = np.radians(rot); m = ((a + b) / 2 - 0.5) * sz * k; cx, cy = (np.array(tail, float) + np.array(head, float)) / 2 - (m[0] * np.cos(q) - m[1] * np.sin(q), m[0] * np.sin(q) + m[1] * np.cos(q)); w, h = sz * k
    else: x0, y0, x1, y1 = box; cx, cy, w, h = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    def draw(c, t): put_mark(c, it["id"], kit.smooth((t - t0) / d), col, cx, cy, w, h, rot, kit.clamp((t1 - t) / 0.16))
    return kit.act(t0, t1, draw, front=front, name=f"mark: {it['id']}")
