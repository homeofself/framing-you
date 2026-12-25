"""Depth: words that stand in their room, behind them. Nothing on screen but the person and one word at a time."""
import math
import numpy as np
from PIL import Image
import config
import timeline as TL
from . import kit, stage
from .kit import K, W, H

LEAD = 78                      # px, a small line that stands above a big word
OVER = 0.30                    # how much of the letters' height goes behind the head: more, and the word can't be read


def gap(lead, px):
    """from the baseline of the small line (px high) to the top of the big letters under it: more when it has a tail (p, g, ț)"""
    return px * (0.40 if set(str(lead)) & set("gjpqyțşșţç,;") else 0.20) + 4


def _lay(t0, t1, text, place, size=430, lines=2, above=0, least=200):
    """above = px kept free over the letters (a small line there); least = letters smaller than this break on two lines"""
    text = str(text).upper().strip(); one = kit.fit("display", text, W - 130, size)[1]; n = 1 if one >= least or " " not in text else lines
    ls, s = kit.block("display", text, (W - 130) if config.PORTRAIT else 0.62 * W, size * (1 if config.PORTRAIT else 0.8), n)
    lf = 1.24 if any(c in "ÎÂĂÁÉÍÓÚÀÈÖÜÄŐŰŞ" for l in ls[1:] for c in l) else 1.04; lf = kit.leading("display", ls, lf)      # room for the accents of the line below
    cap = 0.86 * s; line = lf * s; need = cap + (len(ls) - 1) * line - OVER * cap
    z = stage.zone(t0, t1, None, int(need + above + 20), place)
    if not config.PORTRAIT: z = stage.Zone(0, kit.top(), W, max(z.hair, kit.top() + 60), "room", z.hair, z.face_x, z.chin, z.face_h)
    z.y0 += above
    fit = lambda n: (z.hair - z.y0) / (0.86 * (1 - OVER) + (n - 1) * lf)      # the largest letters whose last line is hidden by OVER at most
    if config.PORTRAIT and z.hair - z.y0 < need:                                                     # not enough room for them: smaller, or on one line, whichever is bigger
        s2 = min(s, fit(len(ls))); s1 = min(one, fit(1))
        if len(ls) > 1 and s1 >= 0.92 * s2: ls, s = [text], s1
        else: s = s2
        cap = 0.86 * s; line = lf * s
    base = max(z.y0 + cap + (len(ls) - 1) * line, z.hair + OVER * cap)              # the last baseline: behind the hair by OVER
    return ls, s, cap, line, base, z


def word(t0, t1, text, place="auto", size=430, name="big word", lead=None):
    """a huge word rises from behind their body and stays behind the head; lead = (when, a small line that stands above it)"""
    if not config.PORTRAIT and " " in str(text).strip():
        if lead: _lead(lead[0], t1, lead[1], stage.zone(lead[0], t1, None, 200, "room"), 0.40)
        return _around(t0, t1, str(text).upper().strip(), name)
    ls, s, cap, line, base, z = _lay(lead[0] if lead else t0, t1, text, place, size, above=int(gap(lead[1], LEAD * K) + LEAD * K) if lead else 0); ink = kit.room_ink(); n = len(ls)
    spr = [kit.shadow(kit.text(l, "display", s, ink), 26, 0.22, 10) for l in ls]
    ys = [base - (n - 1 - i) * line - cap / 2 for i in range(n)]; x = W / 2 if config.PORTRAIT else z.face_x
    if lead: _lead(lead[0], t1, lead[1], z, base=ys[0] - cap / 2 - kit.hat("display", s, ls[0]) - gap(lead[1], LEAD * K) - min(20, 7 * (t1 - t0)))      # over the word, never under it
    def draw(c, t):
        o = kit.smooth((t1 - t) / 0.28)
        for i, im in enumerate(spr):
            u = kit.clamp((t - t0 - 0.07 * i) / 0.62); e = kit.back(u, 0.9)
            c.put(im, x, ys[i] + (1 - e) * (cap * 1.15 + 60) - 7 * (t - t0), 0, 1 + 0.012 * (t - t0), o * kit.clamp(u * 4), 9 * (1 - o))
    w = max(kit.font("display", s).getlength(l) for l in ls)
    return kit.act(t0, t1, draw, name=name, words=[(" ".join(ls), s, t0 + 0.4, (x - w / 2, max(z.y0, ys[0] - cap / 2), x + w / 2, base))])


def _around(t0, t1, text, name):
    """16:9: the head is in the middle of the line, so the line parts around it: half on each side, both behind the shoulders"""
    z = _lay(t0, t1, text, "room")[-1]; ink = kit.room_ink(); ws = text.split(); f = kit.font("display", 100)
    cut = min(range(1, len(ws)), key=lambda i: abs(f.getlength(" ".join(ws[:i])) - f.getlength(" ".join(ws[i:])))); sides = [" ".join(ws[:cut]), " ".join(ws[cut:])]
    half = 0.62 * z.face_h; M = 70; room = [z.face_x - half - M, W - M - z.face_x - half]; s = min([300] + [100 * r / f.getlength(x) for x, r in zip(sides, room)]); f = kit.font("display", s); cap = 0.86 * s
    y = max(kit.top() + 0.62 * cap, min(z.hair + 0.5 * z.face_h, z.chin - cap / 2)); im = [kit.shadow(kit.text(x, "display", s, ink), 26, 0.22, 10) for x in sides]; xs = [z.face_x - half - f.getlength(sides[0]) / 2, z.face_x + half + f.getlength(sides[1]) / 2]
    def draw(c, t):
        o = kit.smooth((t1 - t) / 0.28)
        for i in (0, 1):
            u = kit.clamp((t - t0 - 0.14 * i) / 0.62); e = kit.back(u, 0.8); c.put(im[i], xs[i] + (1 - e) * (300 if i == 0 else -300), y, 0, 1, o * kit.clamp(u * 3), 9 * (1 - o))      # out from behind the shoulders
    return kit.act(t0, t1, draw, name=name, words=[(x, s, t0 + 0.4 + 0.14 * i, (xs[i] - f.getlength(x) / 2, y - cap / 2, xs[i] + f.getlength(x) / 2, y + cap / 2)) for i, x in enumerate(sides)])


def letters(t0, t1, text, place="auto", size=430, name="letters", in_d=0.055):
    """a word that drops in behind them letter by letter, then stays"""
    if not config.PORTRAIT and " " in str(text).strip(): return word(t0, t1, text, place, size, name)
    ls, s, cap, line, base, z = _lay(t0, t1, text, place, size); ink = kit.room_ink(); f = kit.font("display", s); n = len(ls); L = []; j = 0
    x = W / 2 if config.PORTRAIT else z.face_x
    for i, l in enumerate(ls):
        cx = x - f.getlength(l) / 2
        for ch in l:
            a = f.getlength(ch)
            if ch != " ": L.append((kit.shadow(kit.text(ch, "display", s, ink), 24, 0.2, 9), cx + a / 2, base - (n - 1 - i) * line - cap / 2, t0 + j * in_d, (-1) ** j)); j += 1
            cx += a
    def draw(c, t):
        o = kit.smooth((t1 - t) / 0.28)
        for im, lx, ly, ta, sg in L:
            u = kit.clamp((t - ta) / 0.42)
            if u > 0: e = kit.back(u, 1.5); c.put(im, lx, ly - (1 - e) * 210, sg * 9 * (1 - e), 1, o * kit.clamp(u * 3), 9 * (1 - o))
    w = max(f.getlength(l) for l in ls)
    return kit.act(t0, t1, draw, name=name, words=[(" ".join(ls), s, t0 + j * in_d + 0.2, (x - w / 2, max(z.y0, base - cap - (n - 1) * line), x + w / 2, base))])


def kinetic(t0, t1, top, key, place="auto", front=True, name="kinetic"):
    """the lead-in, small, behind the top of the head; then the words that matter, large and in front, under the chin (never on it).
    The captions make way for them. front=False: the big words go behind the head too"""
    tk = t0 + min(0.9, 0.35 * (t1 - t0)) if top else t0
    if not front: word(tk, t1, key, place, 360, name, lead=(t0, top) if top else None); return t1
    z = stage.zone(t0, t1, None, 170, place, lowest=1390)
    if top: _lead(t0, t1, top, z)
    acc = kit.accent(); acc = acc if kit.lum(acc) > 0.25 else (255, 255, 255); y0 = z.chin + max(kit.CHIN_GAP + 12, 0.10 * z.face_h)
    low = min(H - 250, 1650) if config.PORTRAIT else H - 40; wide = 0.80 * W if config.PORTRAIT else 0.5 * W
    ls, s = max((_try(key, wide, n, low - y0) for n in (1, 2)), key=lambda q: q[1]); s = max(s, 60 * K); cap = 0.86 * s; line = 1.08 * s
    spr = [kit.shadow(kit.text(l, "display", s, acc), 12, 0.65, 5) for l in ls]; x = W / 2 if config.PORTRAIT else z.face_x
    f = kit.font("display", s); high = f.getbbox("H")[1] - min(f.getbbox(ch)[1] for ch in ls[0]); y0 += max(0, high)      # the hat of an Î stays clear of the chin too
    mid = (f.getbbox("H")[1] + f.getbbox("H")[3]) / 2 - sum(f.getmetrics()) / 2; cap = f.getbbox("H")[3] - f.getbbox("H")[1]
    def draw(c, t):
        o = kit.smooth((t1 - t) / 0.2)
        for i, im in enumerate(spr):
            u = kit.clamp((t - tk - 0.10 * i) / 0.26)
            if u > 0: c.put(im, x, y0 + cap / 2 - mid + i * line, 0, 1.0 + 0.16 * (1 - kit.ease(u)), o * kit.clamp(u * 2.2), 14 * (1 - kit.ease(u)))
    w = max(kit.font("display", s).getlength(l) for l in ls); TL.WIN.setdefault("nocap", []).append([round(tk - 0.1, 3), round(t1, 3)])
    return kit.act(tk, t1, draw, front=True, name=name, words=[(" ".join(ls), int(s), tk + 0.2, (x - w / 2, y0, x + w / 2, y0 + cap + (len(ls) - 1) * line))])


def _try(key, wide, n, high):
    ls, s = kit.block("display", str(key).upper(), wide, 190 * K, n); return ls, min(s, high / (1.08 * len(ls)))


def _lead(t0, t1, text, z, up=0.0, base=None):
    """a small italic line just above (and a little behind) the hair, word by word; base = its baseline, over a big word: one line then"""
    ls, s = kit.block("accent", text, z.w * 0.86, 96 * K, 2, 50 * K) if base is None else kit.block("accent", text, z.w * 0.86, LEAD * K, 1, 44); ink = kit.room_ink(); f = kit.font("accent", s); L = []; j = 0; x = W / 2 if config.PORTRAIT else z.face_x
    if base is None: base = max(z.y0 + s * len(ls), z.hair - 8 - up * 500 * K)
    for i, l in enumerate(ls):
        cx = x - f.getlength(l) / 2
        for w in l.split(): L.append((kit.shadow(kit.text(w, "accent", s, ink), 10, 0.25, 3), cx + f.getlength(w) / 2, base - (len(ls) - 1 - i) * s * 1.0 - s * 0.36, t0 + 0.13 * j)); j += 1; cx += f.getlength(w + " ")
    def draw(c, t):
        o = kit.smooth((t1 - t) / 0.28)
        for im, lx, ly, ta in L:
            u = kit.ease((t - ta) / 0.3)
            if u > 0: c.put(im, lx, ly + 16 * (1 - u), 0, 1, o * u, 10 * (1 - u) + 8 * (1 - o))
    kit.act(t0, t1, draw, name="lead-in", words=[(text, s, t0 + 0.13 * j, (z.x0, base - s * (1 + (len(ls) - 1)), z.x1, base))])


def push(t0, t1, person=None, room=None, blur=5.0, back=False, name="slow push"):
    """a slow push towards them: they come nearer faster than their room, which goes a little soft. No graphics; best on a sentence that matters.
    back=True: it eases back at the end (use it when no cut follows)"""
    person = person or 1 + config.S("graphics.push", 0.10); room = room or 1 + (person - 1) * 0.3; _, _, _, chin, fx, fh = kit.speaker(t0, t1)
    TL.WIN.setdefault("push", []).append(dict(t0=round(t0, 3), t1=round(t1, 3), person=person, room=room, blur=blur, x=round(fx, 1), y=round(min(chin, H), 1), back=bool(back)))
    print(f"  {name:12s} {t0:6.2f} -> {t1:6.2f}  x{person:.2f}, the room x{room:.2f}"); return t1


# ---- the look's own scenes ----------------------------------------------------------------------------------------------------
def title(t0, t1, text, sub=None, place="auto"): return word(t0, t1, text, _p(place))
def points(t0, t1, items, place="auto"):
    """one word at a time behind the head, each on its own moment"""
    for (x, a), b in zip(items, [i[1] for i in items[1:]] + [t1]): letters(a, b, x, _p(place), 380)
    return t1
def number(t0, t1, num, label="", place="auto"): return kinetic(t0, t1, label, num, _p(place), front=False)
def ending(t0, t1, text, sub=None, place="auto"):
    w = str(text).split(); n = (len(w) - 1) // 2 if sub is None and len(w) > 3 else 0
    return kinetic(t0, t1, sub or " ".join(w[:n]), " ".join(w[n:]), _p(place))
def _p(place): return "auto" if place == "full" else place            # a word behind nobody is not depth: this look has no full screen
