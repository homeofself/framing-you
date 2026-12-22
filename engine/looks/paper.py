"""Paper: torn strips, tape, marker and photographs, laid behind and above the head on held frames (12.5 drawings a second, like cut-outs moved
by hand). Two families: Paper (editorial: the creator's own type on torn strips) and Scrapbook (an album page: letters cut from magazines,
typewritten labels, index cards on a thread)."""
import math, re
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageOps
import config
import timeline as TL
from handmade import torn, tape, marks, stroke, core, motion
from . import kit, stage
from .kit import K, W, H

CREAM, WHITE, INK = (243, 237, 223), (251, 249, 243), (34, 30, 27)


def _seed(): return motion.settings()["client"]
def _r(*a): return core.rng(_seed(), "looks", *a)


def _cut(im, id, color=CREAM, px=34, py=16, tear=9.0, sides="ltrb"):
    """letters on their own torn strip of paper"""
    w, h = im.size; s = torn.scrap(w + 2 * px, h + 2 * py, _seed(), id, color, "card", tear * K, sides); o = Image.new("RGBA", s.size, (0, 0, 0, 0))
    o.alpha_composite(im, ((s.width - w) // 2, (s.height - h) // 2)); return Image.alpha_composite(s, o)


def _line(txt, size, id, color=CREAM, ink=INK, kind="main", mark=None):
    """one strip: the words, the last one on a swipe of highlighter when mark = its colour"""
    f = kit.font(kind, size); asc, desc = f.getmetrics(); tw = int(f.getlength(txt)); im = Image.new("RGBA", (tw + 20, asc + desc), (0, 0, 0, 0))
    a, b = f.getbbox(txt)[1], f.getbbox(txt)[3]
    if mark:
        last = txt.split()[-1]; x0 = f.getlength(txt[:len(txt) - len(last)]) + 10; x1 = x0 + f.getlength(last)
        st, _ = marks.strokes_of([marks.highlight(x0 - 8, x1 + 8, (a + b) / 2 + size * 0.06, h=int(size * 0.72), seed=_seed(), id=id)], None, _seed())
        im.alpha_composite(Image.fromarray(stroke.render(st, 99, im.size, mark), "RGBA"))
    ImageDraw.Draw(im).text((10, 0), txt, font=f, fill=ink + (255,)); return _cut(im.crop((0, max(0, a - 6), im.width, min(im.height, b + 8))), id, color)


def _label(txt, size, id, dark=True):
    """a typewritten label: a straight strip, only its ends torn"""
    t = kit.text(txt, "type_bold", size, WHITE if dark else INK, pad=2); return _cut(t, id, (36, 33, 31) if dark else WHITE, 18, 8, 5, "lr")


def _drop(c, im, x, y, t, ta, tb, rot, r, d=0.24, big=1.0):
    """laid down by a hand: comes from a little above, larger, turned a little more; lifted off at the end"""
    u = kit.ease((t - ta) / d); o = kit.clamp((tb - t) / 0.16)
    if t < ta or o <= 0: return
    c.put(im, x + (1 - u) * r[0] * 30, y - (1 - u) * 46 - (1 - o) * 60, rot + (1 - u) * r[1] * 7 + (1 - o) * 3 * r[1], big * (1 + 0.13 * (1 - u)), kit.clamp(u * 3) * o)


def _marker(marks_, t0, ink):
    """the strokes drawn by hand over a graphic -> draw(canvas, t)"""
    st, end = marks.strokes_of(marks_, None, _seed()); full = {}
    def f(c, t, o=1.0):
        k = int(round((t - t0) * 12.5))
        if k < 0: return
        k = min(k, int(end * 12.5) + 2)
        if k not in full:
            full[k] = kit.premul(Image.fromarray(stroke.render(st, k / 12.5, (W, H), ink), "RGBA"))
        c.put(full[k], W / 2 - 0.5, H / 2 - 0.5, 0, 1, o)
    return f


def _picture(file, engrave=False, max_side=640):
    """a photograph from the video's assets (or credited public photos); engrave: printed in warm black, like an old book"""
    import os, shots_lib as S
    p = file if os.path.isabs(file) else S.A + file; im = ImageOps.exif_transpose(Image.open(p)).convert("RGB"); im.thumbnail((max_side, max_side), Image.LANCZOS)
    if not engrave: return im
    g = np.asarray(ImageOps.autocontrast(im.convert("L"), 1), np.float32) / 255; h, w = g.shape; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    q = 0.5 + 0.5 * np.sin((yy + 5 * np.sin(xx / 60) + 9 * g) * 2 * np.pi / 4.2); m = np.clip((g + 0.12 - 0.62 * q) * 4.5 + 0.35, 0, 1) * 0.55 + g * 0.45
    a, b = np.array(INK, np.float32), np.array((238, 230, 212), np.float32); return Image.fromarray((a + (b - a) * m[..., None]).astype(np.uint8))


class Paper:
    surface, light = "paper", True

    def _zone(self, t0, t1, need, place): return stage.zone(t0, t1, self.surface, need, place, self.light, "torn")

    def _stack(self, ims, z, gap, room=None):
        """where a stack of strips goes: centred in the free box, the last one a little behind the hair when it is tight -> [y centre]"""
        hs = [i.height * 0.80 for i in ims]; tot = sum(hs) + gap * (len(ims) - 1); top = z.y0 + 6
        y = max(top, min((z.y0 + z.y1 - tot) / 2, z.y1 + z.tuck * 0.35 - tot)) if z.mode != "full" else z.cy - tot / 2
        out = []
        for h in hs: out.append(y + h / 2); y += h + gap
        return out

    def title(self, t0, t1, text, sub=None, place="auto"):
        z = self._zone(t0, t1, 300, place); r = _r("title", text); big = 150 if z.mode == "full" else 118
        ls, s = kit.block("main", text, min(z.w - 130, 900 * K), big * K, 2); acc = kit.accent(); hl = acc if kit.lum(acc) > 0.35 and max(acc) - min(acc) > 40 else (255, 214, 79)
        ims = [_line(l, s, f"t{i}:{text}", WHITE, mark=hl if i == len(ls) - 1 else None) for i, l in enumerate(ls)]
        if sub: ims = [_label(sub.upper(), 40 * K, f"s:{text}")] + ims
        ys = self._stack(ims, z, -6 * K); n = len(ims); rots = [float(r.uniform(-2.2, 2.2)) for _ in ims]; dx = [float(r.uniform(-34, 34)) * K for _ in ims]; rr = [(float(r.uniform(-1, 1)), float(r.choice([-1, 1]))) for _ in ims]
        tp = tape.strip(_seed(), "t" + text, int(190 * K), int(56 * K))
        def draw(c, t):
            for i, im in enumerate(ims): _drop(c, im, z.cx + dx[i], ys[i], t, t0 + 0.12 * i, t1, rots[i], rr[i])
            j = 1 if sub else 0; _drop(c, tp, z.cx + dx[j] + ims[j].width * 0.44, ys[j] - ims[j].height * 0.40, t, t0 + 0.12 * n + 0.12, t1, 28 + rots[j], (0, 1), 0.16)
        w = max(i.width for i in ims); return kit.act(t0, t1, draw, step=2, name="paper title", words=[(text, s, t0 + 0.12 * n + 0.1, (z.cx - w / 2 + 40, z.y0, z.cx + w / 2 - 40, ys[-1] + ims[-1].height * 0.3))])

    def points(self, t0, t1, items, place="auto"):
        n = len(items); need = min(400, 110 * n * K + 40); z = self._zone(t0, t1, need, place); r = _r("points", items[0][0])
        size = min((104 if z.mode == "full" else 84) * K, (z.h + z.tuck * 0.35) / n / 1.45); acc = kit.on_paper(kit.accent())
        strips = lambda: [_line(x, kit.fit("main", x, z.w - 220 * K, size)[1], f"p{i}:{x}", CREAM if i % 2 == 0 else WHITE) for i, (x, _) in enumerate(items)]
        ims = strips()
        while z.mode != "full" and size > 46 * K and sum(im.height * 0.80 for im in ims) + 4 * K * (n - 1) > z.h - 6 + z.tuck * 0.1: size *= 0.94; ims = strips()      # a list is read whole: none behind the head
        ys = self._stack(ims, z, 4 * K); rots = [float(r.uniform(-2, 2)) for _ in ims]; side = [(-1) ** i * 46 * K for i in range(n)]; rr = [(float(-1 if i % 2 else 1), 1.0) for i in range(n)]; ticks = []
        for i, im in enumerate(ims):
            x = z.cx + side[i] - im.width / 2 - 14 * K; ticks.append(_marker([marks.tick(max(z.x0 + 34 * K, x), ys[i], int(62 * K), _seed(), f"k{i}")], items[i][1] + 0.26, acc))
        def draw(c, t):
            o = kit.clamp((t1 - t) / 0.16)
            for i, im in enumerate(ims):
                _drop(c, im, z.cx + side[i], ys[i], t, items[i][1], t1, rots[i], rr[i]); ticks[i](c, t, o)
        return kit.act(t0, t1, draw, step=2, name="paper points", words=[(x, size, a + 0.24, (z.cx + side[i] - ims[i].width / 2 + 40, ys[i] - 30, z.cx + side[i] + ims[i].width / 2 - 40, ys[i] + 30)) for i, (x, a) in enumerate(items)])

    def number(self, t0, t1, num, label="", place="auto"):
        z = self._zone(t0, t1, 330, place); acc = kit.accent(); paperc = acc if 0.12 < kit.lum(acc) < 0.85 and max(acc) - min(acc) > 40 else (201, 74, 50); ink = kit.ink_on(paperc)
        s = kit.fit("display", num, z.w * 0.6, (300 if z.mode == "full" else 210) * K)[1]; im = kit.text(num, "display", s, ink, pad=4); bb = im.getbbox(); big = _cut(im.crop(bb), "n" + num, paperc, 40, 26, 12)
        lab = _line(label, kit.fit("main", label, z.w * 0.8, 70 * K)[1], "nl" + num) if label else None; ims = [big] + ([lab] if lab else []); ys = self._stack(ims, z, -26 * K)
        def draw(c, t):
            _drop(c, big, z.cx - 20 * K, ys[0], t, t0, t1, -2.4, (-1, -1), 0.28)
            if lab: _drop(c, lab, z.cx + 46 * K, ys[1], t, t0 + 0.32, t1, 1.6, (1, 1))
        return kit.act(t0, t1, draw, step=2, name="paper number", words=[(f"{num} {label}".strip(), 60 * K, t0 + 0.55, (z.cx - big.width / 2, z.y0, z.cx + big.width / 2, ys[-1] + 30))])

    def photo(self, t0, t1, file, label="", place="auto", engrave=False):
        z = self._zone(t0, t1, 430, place); side = int(min(z.w * (0.95 if z.mode == "full" else 0.66), 1100 * K)); im = _picture(file, engrave, side); k = min(1.0, (z.h + z.tuck * 0.6 - 20) / im.height) if z.mode != "full" else 1
        im = im.resize((max(8, int(im.width * k)), max(8, int(im.height * k))), Image.LANCZOS); card = torn.photo(im, _seed(), "ph" + str(file), rotate=0)
        lab = _label(label, 40 * K, "pl" + label) if label else None; y = z.cy if z.mode == "full" else max(z.y0 + card.height * 0.5 - 30, z.y1 + z.tuck * 0.6 - card.height / 2 + 30); r = _r("photo", str(file)); rot = float(r.uniform(-3, 3))
        tp = tape.strip(_seed(), "p" + str(file), int(170 * K), int(54 * K))
        def draw(c, t):
            _drop(c, card, z.cx, y, t, t0, t1, rot, (1, 1), 0.28); _drop(c, tp, z.cx - card.width * 0.32, y - card.height * 0.40, t, t0 + 0.2, t1, -32, (0, 1), 0.16)
            if lab: _drop(c, lab, z.cx + card.width * 0.16, y - card.height * 0.38, t, t0 + 0.34, t1, rot - 2, (1, -1), 0.2)
        return kit.act(t0, t1, draw, step=2, name="photo", picture=True, words=[(label, 40 * K, t0 + 0.55, None)] if label else ())

    def ending(self, t0, t1, text, sub=None, place="auto"): return self.title(t0, t1, text, sub, place)


TILES = (((196, 62, 46), WHITE), ((226, 171, 58), INK), ((44, 74, 104), WHITE), ((38, 35, 33), (242, 233, 213)), ((240, 232, 214), INK), ((74, 122, 111), WHITE), ((240, 232, 214), (188, 58, 40)))


class Scrapbook(Paper):
    surface = "archive"

    def _tiles(self, text, width, size):
        """every letter cut from another magazine -> (rows of [(sprite, width)], size); set again smaller until the widest row fits"""
        ls, s = kit.block("display", text.upper(), width * 0.72, size, 2)
        if len(ls) == 1 and len(text) > 11 and " " in text: ls = kit.wrap("display", text.upper(), max(kit.font("display", 100).getlength(text.upper()) * 0.62, max(kit.font("display", 100).getlength(w) for w in text.upper().split())), 100)[:3]; s = size
        for _ in range(4):
            rows = self._rows(text, ls, s); wide = max(sum(w for _, w in row) for row in rows)
            if wide <= width - 50 * K: break
            s *= (width - 60 * K) / wide
        return rows, s

    def _rows(self, text, ls, s):
        r = _r("tiles", text); rows = []; last = -1
        for l in ls:
            row = []
            for ch in l:
                if ch == " ": row.append((None, 0.30 * s)); continue
                q = int(r.integers(0, len(TILES))); q = (q + 1) % len(TILES) if q == last else q; last = q; bg, ink = TILES[q]; kind = ("display", "main", "type_bold")[int(r.choice(3, p=[0.6, 0.2, 0.2]))]
                f = kit.font(kind, s * (1.0 if kind == "display" else 1.12)); bb = f.getbbox(ch); w, h = bb[2] - bb[0], bb[3] - bb[1]; ph = max(h + 0.24 * s, 1.0 * s); pw = w + 0.24 * s
                im = Image.new("RGBA", (int(pw), int(ph)), (0, 0, 0, 0)); ImageDraw.Draw(im).text(((pw - w) / 2 - bb[0], (ph - h) / 2 - bb[1]), ch, font=f, fill=ink + (255,))
                row.append((_cut(im, f"{ch}{len(row)}{text}", bg, 0, 0, 4), pw + 0.05 * s))
            rows.append(row)
        return rows

    def title(self, t0, t1, text, sub=None, place="auto"):
        z = self._zone(t0, t1, 330, place); r = _r("st", text); rows, s = self._tiles(text, z.w, (150 if z.mode == "full" else 118) * K); L = []; j = 0; lh = 1.34 * s
        lab = _label(sub, 42 * K, "sl" + text, False) if sub else None; tot = lh * len(rows) + (62 * K if lab else 0); y = z.y0 + 10 if z.mode != "full" else z.cy - tot / 2; y = max(y, min((z.y0 + z.y1 - tot) / 2, z.y1 + z.tuck * 0.35 - tot)) if z.mode != "full" else y
        ly = y + 26 * K; y += (62 * K if lab else 0)
        for i, row in enumerate(rows):
            wide = sum(w for _, w in row); x = z.cx - wide / 2 + (-1) ** i * 24 * K
            for im, w in row:
                if im is not None: L.append((im, x + w / 2, y + lh * (i + 0.5) + float(r.uniform(-7, 7)) * K, float(r.uniform(-5, 5)), t0 + 0.045 * j, (float(r.uniform(-1, 1)), float(r.choice([-1, 1]))))); j += 1
                x += w
        def draw(c, t):
            for im, lx, ly_, rot, ta, rr in L: _drop(c, im, lx, ly_, t, ta, t1, rot, rr, 0.18)
            if lab: _drop(c, lab, z.cx - 60 * K, ly, t, t0 + 0.045 * j + 0.1, t1, -1.6, (1, 1))
        return kit.act(t0, t1, draw, step=2, name="cut letters", words=[(text, s, t0 + 0.045 * j + 0.15, (min(a[1] for a in L) - s / 2, y, max(a[1] for a in L) + s / 2, y + lh * len(rows)))])

    def points(self, t0, t1, items, place="auto"):
        """index cards hung on a thread"""
        n = len(items); z = self._zone(t0, t1, 330, place); r = _r("cards", items[0][0]); cols = n if config.PORTRAIT or n < 3 else 1; pitch = z.w / n; cw = min(400 * K, pitch * 0.94); ims = []
        tight = lambda k: min(kit.fit(k, w, cw - 48 * K, 62 * K, 20 * K)[1] for x, _ in items for w in x.split()); tf = "type_bold" if tight("type_bold") >= 42 * K else "main"; s = tight(tf); ch = 230 * K
        for i, (x, _) in enumerate(items):
            ls = kit.wrap(tf, x, cw - 40 * K, s)[:3]; ch = max(ch, (70 * K + len(ls) * s * 1.06 + 34 * K))
        for i, (x, _) in enumerate(items):
            im = Image.new("RGBA", (int(cw), int(ch)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); ls = kit.wrap(tf, x, cw - 40 * K, s)[:3]; f = kit.font("type", 40 * K); d.text((20 * K, 12 * K), f"{i + 1}", font=kit.font("type_bold", 44 * K), fill=(188, 58, 40, 255))
            d.line((16 * K, 64 * K, cw - 16 * K, 64 * K), fill=(170, 150, 120, 255), width=max(1, int(2 * K)))
            for q, l in enumerate(ls): d.text((20 * K, 76 * K + q * s * 1.06), l, font=kit.font(tf, s), fill=INK + (255,))
            ims.append(_cut(im, f"c{i}{x}", CREAM if i % 2 else WHITE, 0, 0, 5))
        yt = z.y0 + 34 * K if z.mode != "full" else z.cy - ch * 0.8; pts = [(z.x0 - 90, yt - 10)] + [(z.x0 + z.w * q / 8, yt + 16 * math.sin(math.pi * q / 8)) for q in range(9)] + [(z.x1 + 90, yt - 14)]
        th = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(th).line([tuple(p) for p in stroke.catmull(pts)], fill=(150, 58, 44, 255), width=max(2, int(4 * K)), joint="curve"); th = kit.shadow(th, 3, 0.35, 4, 0)
        pin = Image.new("RGBA", (int(26 * K) * 3, int(74 * K) * 3), (0, 0, 0, 0)); ImageDraw.Draw(pin).rounded_rectangle((3, 3, pin.width - 4, pin.height - 4), 9, fill=(196, 150, 96, 255), outline=(120, 84, 48, 255), width=5); ImageDraw.Draw(pin).line((3, pin.height * 0.42, pin.width - 3, pin.height * 0.42), fill=(110, 76, 44, 255), width=6)
        pin = kit.shadow(pin.resize((int(26 * K), int(74 * K)), Image.LANCZOS), 4, 0.4, 3); xs = [z.x0 + pitch * (i + 0.5) for i in range(n)]; rots = [float(r.uniform(-3, 3)) for _ in ims]
        def draw(c, t):
            o = kit.clamp((t1 - t) / 0.16); c.put(th, W / 2 - 0.5, H / 2 - 0.5, 0, 1, o * kit.clamp((t - t0) / 0.12))
            for i, im in enumerate(ims):
                ta = items[i][1]; sw = 5 * math.exp(-max(0, t - ta) * 2.6) * math.cos((t - ta) * 9); _drop(c, im, xs[i] - math.sin(math.radians(rots[i] + sw)) * ch / 2, yt + 22 * K + ch / 2, t, ta, t1, rots[i] + sw, (0, 1)); _drop(c, pin, xs[i], yt + 18 * K, t, ta + 0.06, t1, rots[i], (0, 1), 0.12)
        return kit.act(t0, t1, draw, step=2, name="index cards", words=[(x, s, a + 0.25, (xs[i] - cw / 2 + 20, yt + 80 * K, xs[i] + cw / 2 - 20, yt + ch)) for i, (x, a) in enumerate(items)])

    def number(self, t0, t1, num, label="", place="auto"):
        z = self._zone(t0, t1, 330, place); s = kit.fit("type_bold", num, 520 * K, (270 if z.mode == "full" else 210) * K)[1]; nt = kit.text(num, "type_bold", s, INK, pad=6); nt = nt.crop(nt.getbbox()); lw = int(kit.font("type_bold", 52 * K).getlength(label)) if label else 0; ls = kit.wrap("type_bold", label, 620 * K, 52 * K)[:2] if label else []
        lw = max([kit.font("type_bold", 52 * K).getlength(l) for l in ls] + [0]); cw = int(max(nt.width + 150 * K, lw + 90 * K)); ch = int(nt.height + 110 * K + len(ls) * 56 * K); im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); im.alpha_composite(nt, ((cw - nt.width) // 2, int(50 * K))); d = ImageDraw.Draw(im)
        for q, l in enumerate(ls): d.text((cw / 2, nt.height + 96 * K + q * 56 * K), l, font=kit.font("type_bold", 52 * K), fill=INK + (255,), anchor="mt")
        card = _cut(im, "sn" + num, WHITE, 0, 0, 7); y = z.cy if z.mode == "full" else max(z.y0 + ch / 2, min(z.cy, z.y1 + z.tuck * 0.35 - ch / 2)); ny = y - ch / 2 + 50 * K + nt.height / 2
        ring = _marker([marks.circle(z.cx, ny, nt.width / 2 + 46 * K, nt.height / 2 + 34 * K, _seed(), "ring" + num)], t0 + 0.45, (196, 52, 40))
        def draw(c, t): _drop(c, card, z.cx, y, t, t0, t1, -1.4, (1, 1), 0.26); ring(c, t, kit.clamp((t1 - t) / 0.12))
        return kit.act(t0, t1, draw, step=2, name="index number", words=[(f"{num} {label}".strip(), 52 * K, t0 + 0.4, (z.cx - cw / 2, y - ch / 2 + 40 * K, z.cx + cw / 2, y + ch / 2 - 30))])

    def photo(self, t0, t1, file, label="", place="auto"): return super().photo(t0, t1, file, label, place, engrave=True)
