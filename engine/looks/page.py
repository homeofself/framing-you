"""A clean page: white, large plain letters with one phrase in the creator's italic, notes, a message, progress lists. Smooth, short movements."""
import math
import numpy as np, cv2
from PIL import Image, ImageDraw
import config
import timeline as TL
from . import kit, stage
from .kit import K, W, H

INK, GREY, LINE, WHITE = (20, 20, 22), (98, 98, 104), (222, 222, 226), (255, 255, 255)


def _zone(t0, t1, need, place): return stage.zone(t0, t1, "white", need, place, True, "sheet")
def _acc(): a = kit.accent(); return (0, 113, 227) if max(a) - min(a) < 24 else a
def _col(z): return INK if z.mode != "room" else kit.room_ink(INK, WHITE)


def rounded(w, h, r, fill, line=None, ss=3):
    im = Image.new("RGBA", (int(w * ss), int(h * ss)), (0, 0, 0, 0)); ImageDraw.Draw(im).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r * ss, fill=tuple(fill) + ((255,) if len(fill) == 3 else ()), outline=line, width=2 * ss if line else 0)
    return im.resize((int(w), int(h)), Image.LANCZOS)


def _in(c, im, x, y, t, ta, tb, dy=26, d=0.42, scale=0.0):
    u, o = kit.ease((t - ta) / d), kit.smooth((tb - t) / 0.25)
    if t >= ta: c.put(im, x, y + dy * (1 - u) - 12 * (1 - o), 0, 1 - scale * (1 - u), u * o, 6 * (1 - u) + 5 * (1 - o))


def title(t0, t1, text, sub=None, place="auto"):
    """a label in a pill, the title in heavy plain letters, its second half in the italic"""
    z = _zone(t0, t1, 330, place); ink = _col(z); w = str(text).split(); n = max(1, len(w) // 2) if len(w) > 1 else 0; a, b = " ".join(w[:len(w) - n]), " ".join(w[len(w) - n:]) if n else ""
    if not n: a, b = "", text
    big = (118 if z.mode == "full" else 104) * K; rows = [(l, "ui_bold") for l in (kit.block("ui_bold", a, z.w * 0.92, big, 2)[0] if a else [])] + ([(b, "accent")] if b else [])
    s = min([big] + [kit.fit(k, l, z.w * 0.94, big * (1.0 if k == "ui_bold" else 1.18))[1] / (1.0 if k == "ui_bold" else 1.18) for l, k in rows]); ims = [kit.text(l, k, s * (1.0 if k == "ui_bold" else 1.18), ink, -0.02 if k == "ui_bold" else 0) for l, k in rows]
    if z.mode == "room": ims = [kit.shadow(i, 16, 0.35, 4) for i in ims]
    lh = s * 1.10; pill = None
    if sub:
        t_ = kit.text(sub, "ui_bold", 40 * K, WHITE, pad=2); p = rounded(t_.width + 52 * K, t_.height + 22 * K, (t_.height + 22 * K) / 2, INK if z.mode != "room" else (28, 28, 30)); p.alpha_composite(t_, ((p.width - t_.width) // 2, (p.height - t_.height) // 2)); pill = p
    tot = len(ims) * lh + (92 * K if pill else 0); y = max(z.y0, min(z.cy - tot / 2, z.y1 - tot)) if z.mode != "full" else z.cy - tot / 2; ty = y + (92 * K if pill else 0)
    def draw(c, t):
        if pill: _in(c, pill, z.cx, y + 32 * K, t, t0, t1, 14)
        for i, im in enumerate(ims): _in(c, im, z.cx, ty + lh * (i + 0.5), t, t0 + 0.12 + 0.13 * i, t1)
    m = max(i.width for i in ims); return kit.act(t0, t1, draw, name="page title", words=[(text, s, t0 + 0.4, (z.cx - m / 2 + 12, y, z.cx + m / 2 - 12, ty + lh * len(ims)))])


def _rows(items, width, s, ink, bar_ink, line, cross=False):
    """rows of a progress list: words, a bar that fills, a tick -> draw(c, x0, y0, t, o), height"""
    rh = s * 1.95; ims = [kit.text(x, "ui_bold", kit.fit("ui_bold", x, width - s * 1.2, s)[1], ink, pad=4) for x, _ in items]; bh = max(10, int(14 * K)); bg = rounded(width, bh, bh / 2, line)
    full = rounded(width, bh, bh / 2, bar_ink); fa = kit.premul(full); r = s * 0.40; disc = rounded(2 * r, 2 * r, r, bar_ink); d = ImageDraw.Draw(disc); q_ = kit.ink_on(bar_ink) + (255,)
    if cross: [d.line([(r * 0.64, r * a), (r * 1.36, r * b)], fill=q_, width=max(3, int(r * 0.22))) for a, b in ((0.64, 1.36), (1.36, 0.64))]
    else: d.line([(r * 0.58, r * 1.04), (r * 0.90, r * 1.36), (r * 1.46, r * 0.70)], fill=kit.ink_on(bar_ink) + (255,), width=max(3, int(r * 0.24)), joint="curve")
    def draw(c, x0, y0, t, o=1.0):
        for i, (_, a) in enumerate(items):
            y = y0 + rh * i; u = kit.ease((t - a) / 0.35)
            if t < a: continue
            c.put(ims[i], x0 + ims[i].width / 2 - 4, y + s * 0.52 + 12 * (1 - u), 0, 1, u * o); c.put(bg, x0 + width / 2, y + s * 1.36, 0, 1, u * o); f = kit.smooth((t - a - 0.12) / 0.75); q = int(fa.shape[1] * f)
            if q > bh: p = fa[:, :q]; c.put(p, x0 + q / 2, y + s * 1.36, 0, 1, u * o)
            k = kit.back((t - a - 0.80) / 0.28, 1.8) if t > a + 0.80 else 0
            c.put(disc, x0 + width - r, y + s * 0.60, 0, k, o)
    return draw, rh * len(items)


def points(t0, t1, items, place="auto"):
    n = len(items); z = _zone(t0, t1, min(430, n * 132 * K + 20), place); s = min(66 * K, (z.h - 6) / (1.95 * n)) if z.mode != "full" else 78 * K; s = max(s, 44 * K); wide = min(z.w * 0.86, 820 * K); card = None; w_ = wide
    if z.mode == "room": w_ = wide - 88 * K
    d, h = _rows(items, w_, s, INK, _acc(), LINE); y = max(z.y0, min(z.cy - h / 2, z.y1 - h + 20)) if z.mode != "full" else z.cy - h / 2
    if z.mode == "room": card = kit.shadow(rounded(wide, h + 64 * K, 34 * K, (252, 252, 253)), 30, 0.30, 14); y = max(z.y0 + 34 * K, min(z.cy - h / 2, z.y1 + z.tuck * 0.3 - h - 30 * K))
    def draw(c, t):
        o = kit.smooth((t1 - t) / 0.25)
        if card: _in(c, card, z.cx, y + h / 2, t, t0, t1, 30, 0.4, 0.04)
        d(c, z.cx - w_ / 2, y, t, o)
    return kit.act(t0, t1, draw, name="progress list", words=[(x, s, a + 0.25, (z.cx - w_ / 2, y + 1.95 * s * i, z.cx + w_ / 2, y + 1.95 * s * i + s)) for i, (x, a) in enumerate(items)])


def number(t0, t1, num, label="", place="auto"):
    """a number that counts up to its value (only the value they said), with its label"""
    import re
    z = _zone(t0, t1, 330, place); ink = _col(z); m = re.fullmatch(r"(\D*)(\d{1,7})(\D*)", num); s = kit.fit("ui_bold", num, z.w * 0.86, (330 if z.mode == "full" else 250) * K)[1]; ls = kit.wrap("ui", label, z.w * 0.84, 58 * K)[:2] if label else []; cache = {}
    lab = [kit.text(l, "ui", 58 * K, GREY if z.mode != "room" else ink) for l in ls]; tot = s * 0.95 + len(ls) * 66 * K; y = max(z.y0 - 10, min(z.cy - tot / 2, z.y1 - tot)) if z.mode != "full" else z.cy - tot / 2
    def at(t):
        v = num if not m else m[1] + str(int(round(int(m[2]) * kit.ease((t - t0 - 0.1) / 0.95)))) + m[3]
        if v not in cache: im = kit.text(v, "ui_bold", s, ink, -0.03); cache[v] = kit.shadow(im, 18, 0.3, 5) if z.mode == "room" else im
        return cache[v]
    def draw(c, t):
        _in(c, at(t), z.cx, y + s * 0.48, t, t0, t1, 22)
        for i, l in enumerate(lab): _in(c, l, z.cx, y + s * 0.95 + 66 * K * (i + 0.5), t, t0 + 0.35 + 0.08 * i, t1, 14)
    w = kit.font("ui_bold", s).getlength(num); return kit.act(t0, t1, draw, name="page number", words=[(f"{num} {label}".strip(), 58 * K, t0 + 0.7, (z.cx - w / 2, y + s * 0.1, z.cx + w / 2, y + tot))])


def photo(t0, t1, file, label="", place="auto"):
    from .paper import _picture
    z = _zone(t0, t1, 430, place); im = _picture(file, False, int(z.w)); lh = 74 * K if label else 0; hi = (z.h + z.tuck * 0.4 - lh - 10) if z.mode != "full" else 900; k = min(z.w * 0.86 / im.width, hi / im.height); im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS).convert("RGBA")
    m = rounded(im.width, im.height, 30 * K, WHITE).split()[3]; im.putalpha(m); el = kit.shadow(im, 26, 0.28, 12); y = z.y0 + lh + im.height / 2 if z.mode != "full" else z.cy; lab = kit.text(label, "ui_bold", 46 * K, _col(z)) if label else None
    def draw(c, t):
        _in(c, el, z.cx, y, t, t0, t1, 34, 0.45, 0.05)
        if lab: _in(c, lab, z.cx, y - im.height / 2 - lh * 0.55, t, t0 + 0.15, t1, 12)
    return kit.act(t0, t1, draw, name="page photo", picture=True, words=[(label, 46 * K, t0 + 0.5, None)] if label else ())


def bubble(t0, t1, text, sub=None, place="auto"):
    """a message being written: three dots, then the words"""
    z = _zone(t0, t1, 260, place); s = 70 * K; ls, s = kit.block("ui", text, z.w * 0.74, 84 * K, 2, 46 * K); a = _acc(); ink = kit.ink_on(a); f = kit.font("ui", s); tw = max(f.getlength(l) for l in ls); w, h = tw + 96 * K, len(ls) * s * 1.22 + 60 * K; ss = 3; r = min(h / 2, 60 * K)
    im = Image.new("RGBA", (int((w + 30 * K) * ss), int((h + 26 * K) * ss)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((0, 0, w * ss, h * ss), r * ss, fill=a + (255,)); d.polygon([((w - r * 1.1) * ss, (h - 4) * ss), ((w - 8 * K) * ss, (h - r) * ss), ((w + 16 * K) * ss, (h + 16 * K) * ss)], fill=a + (255,)); im = im.resize((int(w + 30 * K), int(h + 26 * K)), Image.LANCZOS); empty = kit.shadow(im, 20, 0.24, 9)
    full = im.copy(); d = ImageDraw.Draw(full)
    for i, l in enumerate(ls): d.text((48 * K, 30 * K + s * 1.22 * (i + 0.5)), l, font=f, fill=ink + (255,), anchor="lm")
    full = kit.shadow(full, 20, 0.24, 9); y = max(z.y0 + h / 2 + 10, min(z.cy, z.y1 - h / 2 - 16)) if z.mode != "full" else z.cy; tw_ = min(0.8, 0.25 * (t1 - t0)); lab = kit.text(sub, "ui_bold", 42 * K, GREY if z.mode != "room" else _col(z)) if sub else None; dot = rounded(20 * K, 20 * K, 10 * K, ink)
    def draw(c, t):
        u, o = kit.back((t - t0) / 0.36, 1.2), kit.smooth((t1 - t) / 0.25); typing = t < t0 + tw_
        c.put(empty if typing else full, z.cx + 8 * K, y + 18 * (1 - u), 0, 0.72 + 0.28 * u, o * kit.clamp((t - t0) / 0.12))
        if typing:
            for i in range(3): c.put(dot, z.cx + (i - 1) * 34 * K, y - 4 * K - 9 * K * max(0, math.sin((t - t0) * 9 - i * 0.9)), 0, 1, o * kit.clamp((t - t0 - 0.1) / 0.15))
        if lab: _in(c, lab, z.cx, y - h / 2 - 40 * K, t, t0 + 0.1, t1, 10)
    return kit.act(t0, t1, draw, name="message", words=[(text, s, t0 + tw_ + 0.05, (z.cx - w / 2, y - h / 2, z.cx + w / 2, y + h / 2))])


def note(t0, t1, title_, items, place="auto"):
    """a sheet of notes: a title and its lines, each ticked on its moment"""
    n = len(items); items = [(i, t0 + 0.3 + j * min(0.7, 0.5 * (t1 - t0) / n)) if isinstance(i, str) else i for j, i in enumerate(items)]; h_ = (96 + n * 84) * K; z = _zone(t0, t1, h_ + 40, place); w = min(z.w * 0.82, 780 * K); s = 56 * K; card = Image.new("RGBA", (int(w), int(h_ + 36 * K)), (0, 0, 0, 0)); card.alpha_composite(rounded(w, h_ + 36 * K, 30 * K, (255, 253, 246))); d = ImageDraw.Draw(card)
    d.text((40 * K, 58 * K), title_, font=kit.fit("ui_bold", title_, w - 80 * K, 58 * K)[0], fill=INK + (255,), anchor="lm")
    for i in range(n): d.line((40 * K, (110 + 84 * (i + 1)) * K, w - 40 * K, (110 + 84 * (i + 1)) * K), fill=(233, 228, 214, 255), width=2)
    card = kit.shadow(card, 28, 0.26, 12); a = (240, 180, 20); ims = [kit.text(x, "ui", kit.fit("ui", x, w - 170 * K, s)[1], INK, pad=4) for x, _ in items]; r = 22 * K; disc = rounded(2 * r, 2 * r, r, a); ImageDraw.Draw(disc).line([(r * 0.55, r * 1.04), (r * 0.9, r * 1.38), (r * 1.48, r * 0.66)], fill=(255, 255, 255, 255), width=max(3, int(5 * K)), joint="curve"); ring = rounded(2 * r, 2 * r, r, (255, 255, 255, 0), (200, 196, 184, 255))
    y = max(z.y0 + h_ / 2 + 18, min(z.cy, z.y1 + z.tuck * 0.3 - h_ / 2)) if z.mode != "full" else z.cy; x0, y0 = z.cx - w / 2, y - (h_ + 36 * K) / 2
    def draw(c, t):
        _in(c, card, z.cx, y, t, t0, t1, 40, 0.4, 0.04); o = kit.smooth((t1 - t) / 0.25)
        for i, (_, ta) in enumerate(items):
            yy = y0 + (152 + 84 * i) * K; u = kit.ease((t - ta) / 0.3); c.put(ring, x0 + 62 * K, yy, 0, 1, o * u); c.put(ims[i], x0 + 108 * K + ims[i].width / 2, yy + 8 * (1 - u), 0, 1, o * u); c.put(disc, x0 + 62 * K, yy, 0, kit.back((t - ta - 0.35) / 0.25, 1.8) if t > ta + 0.35 else 0, o)
    return kit.act(t0, t1, draw, name="notes", words=[(title_, 56 * K, t0 + 0.4, None)] + [(x, s, a + 0.25, None) for x, a in items])


def ending(t0, t1, text, sub=None, place="auto"): return bubble(t0, t1, text, sub, place)


def compare(t0, t1, left, right, place="auto"):
    """two progress lists. 16:9: one on each side of the speaker, in their room; 9:16: side by side above them. left / right = (title, [items])"""
    def items(side, off): return [(i, t0 + 0.45 + off + 0.42 * j) if isinstance(i, str) else i for j, i in enumerate(side[1])]
    L, R = items(left, 0), items(right, 0.2)
    if config.PORTRAIT:
        z = _zone(t0, t1, 430, place); ink = _col(z); w = z.w * 0.46; xs = (z.x0, z.x1 - w); s = max(42 * K, min(54 * K, (z.h - 80) / (1.95 * max(len(L), len(R))))); y = z.y0 + 84 * K
    else:
        x0, y0, x1, *_ = kit.speaker(t0, t1); M = 70; w = min(460, max(260, min(x0 - M - 40, W - M - x1 - 40))); xs = (max(M, (x0 - w) / 2), min(W - M - w, (x1 + W - w) / 2)); s = 46; h = 1.95 * s * max(len(L), len(R)); y = max(150, 0.46 * H - h / 2); ink = kit.room_ink(INK, WHITE)
        z = None
    room = z is None or z.mode == "room"; line = (LINE if not room else tuple(int(v * 0.35 + 90) for v in ink)); d1, h1 = _rows(L, w, s, ink, _acc(), line); d2, h2 = _rows(R, w, s, ink, (150, 150, 156), line, True); ts = 46 * K if config.PORTRAIT else 38; heads = [kit.text(t_, "ui_bold", kit.fit("ui_bold", t_, w, ts)[1], ink, 0.02, pad=4) for t_ in (left[0].upper(), right[0].upper())]
    dark = None
    if room:
        a = np.zeros((H, W, 4), np.float32); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        for x in xs: a[..., 3] = np.maximum(a[..., 3], np.exp(-(((xx - x - w / 2) / (0.75 * w)) ** 2 + ((yy - y - max(h1, h2) / 2) / (0.85 * max(h1, h2) + 60)) ** 2) ** 2) * (0.42 if kit.lum(ink) > 0.5 else 0.0))
        dark = a
    def draw(c, t):
        o = kit.smooth((t1 - t) / 0.25)
        if dark is not None: c.put(dark, (W - 1) / 2, (H - 1) / 2, 0, 1, o * kit.smooth((t - t0) / 0.3))
        for x, hd, d, off in ((xs[0], heads[0], d1, 0), (xs[1], heads[1], d2, 0.15)): _in(c, hd, x + hd.width / 2 - 4, y - ts * (0.95 if config.PORTRAIT else 1.35), t, t0 + off, t1, 12); d(c, x, y, t, o)
    return kit.act(t0, t1, draw, name="two lists", words=[(left[0], ts, t0 + 0.3, None), (right[0], ts, t0 + 0.45, None)] + [(x, s, a + 0.25, None) for x, a in L + R])
