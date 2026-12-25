"""What every look is drawn with: fonts, sprites moved without pixel steps, where there is room around the speaker, and how light their room is."""
import math, os, re
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import config, layout, legible, onscreen
import timeline as TL
import shots_lib as S

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = config.W, config.H, config.FPS
K = 1.0 if config.PORTRAIT else 0.86                 # 16:9: the same drawings, a little smaller
CHIN_GAP = 26                                        # nothing in front of the speaker comes nearer to the chin (the captions' own rule)
_f = {}


# ---- type -----------------------------------------------------------------------------------------------------------------
def _path(kind):
    """display: heavy and narrow · type: typewriter · type_bold · main / accent: the creator's own caption fonts · ui / ui_bold: their plain font"""
    own = {"display": "Anton-Regular.ttf", "type": "CourierPrime-Regular.ttf", "type_bold": "CourierPrime-Bold.ttf"}
    if kind == "display" and config.S("graphics.display_font", "") : return os.path.join(config.font_dir(), config.S("graphics.display_font"))
    if kind in own: return os.path.join(HERE, "fonts", own[kind])
    if kind in ("ui", "ui_bold"): return config.font_dir() + config.S("fonts.ui").format(weight="Medium" if kind == "ui" else "Bold")
    return config.font({"main": "caption_regular", "accent": "caption_accent"}[kind])


def font(kind, size):
    size = max(4, int(round(size)))
    if (kind, size) not in _f: _f[kind, size] = ImageFont.truetype(_path(kind), size)
    return _f[kind, size]


def fit(kind, text, width, size, least=12):
    """the font at `size`, or smaller until `text` is at most `width` wide -> (font, size)"""
    w = font(kind, size).getlength(text); s = size if w <= width else max(least, size * width / w)
    return font(kind, s), int(s)


def hat(kind, size, text):
    """how far the accents of a text (Ă, Î, É) rise above its capitals, px"""
    f = font(kind, size); return max(0, f.getbbox("H")[1] - min([f.getbbox(c)[1] for c in str(text) if c.strip()] or [999]))


def leading(kind, lines, least=1.04):
    """from line to line, as a share of the size: enough for the tails (Ț, Ș) of one line and the accents (Ă, Î) of the next"""
    f = font(kind, 200); h = f.getbbox("H"); tail = lambda l: max([0] + [f.getbbox(c)[3] - h[3] for c in l if c.strip()])
    return max([least] + [(h[3] - h[1] + tail(a) + hat(kind, 200, b)) / 200 + 0.06 for a, b in zip(lines, lines[1:])])


def wrap(kind, text, width, size):
    f = font(kind, size); out, cur = [], ""
    for w in str(text).split():
        nx = (cur + " " + w).strip()
        if cur and f.getlength(nx) > width: out.append(cur); cur = w
        else: cur = nx
    return out + ([cur] if cur else [])


def block(kind, text, width, size, lines=2, least=44):
    """a text broken on at most `lines` lines, as big as fits -> (lines, size); lines of about the same length"""
    words = str(text).split(); best = None
    for n in range(1, min(lines, len(words)) + 1):
        lo = max(font(kind, 100).getlength(w) for w in words); hi = font(kind, 100).getlength(" ".join(words))
        for _ in range(18):                                  # the narrowest column that still needs only n lines
            mid = (lo + hi) / 2
            if len(wrap(kind, text, mid, 100)) <= n: hi = mid
            else: lo = mid
        ls = wrap(kind, text, hi + 0.5, 100); wide = max(font(kind, 100).getlength(l) for l in ls)
        s = min(size, 100 * width / wide)
        if best is None or s > best[1] * 1.18: best = (ls, s)
    return best[0], int(max(min(least, size), best[1]))


def text(txt, kind, size, fill, track=0.0, pad=12, stroke=0, stroke_fill=None):
    """the letters as an RGBA sprite, cut close (sprite.info["base"] = the baseline row, so lines can be set on one line)"""
    f = font(kind, size); sp = track * size; adv = [f.getlength(c) for c in txt] if track else [f.getlength(txt)]
    asc, desc = f.getmetrics(); w = int(sum(adv) + sp * max(0, len(txt) - 1)) + 2 * pad; h = asc + desc + 2 * pad
    im = Image.new("RGBA", (max(1, w), h), tuple(fill[:3]) + (0,)); d = ImageDraw.Draw(im); x = pad
    for c, a in zip(txt if track else [txt], adv):
        d.text((x, pad), c, font=f, fill=tuple(fill[:3]) + (255,), stroke_width=stroke, stroke_fill=stroke_fill); x += a + sp
    im.info["base"] = pad + asc
    return im


# ---- colour ---------------------------------------------------------------------------------------------------------------
def accent():
    try: return tuple(int(v) for v in config.S("captions.accent_color")[:3])
    except (KeyError, TypeError): return (232, 90, 60)


def lum(c): return (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) / 255


def ink_on(c, dark=(22, 21, 20), light=(250, 248, 242)): return dark if lum(c) > 0.45 else light


def on_paper(c, most=0.42):
    """an accent colour that can be read on light paper: darkened only as much as needed (a white accent becomes brick red)"""
    if max(c) - min(c) < 24 and lum(c) > 0.6: return (188, 58, 40)
    k = min(1.0, most / max(lum(c), 0.01)); return tuple(int(v * k) for v in c)


# ---- movement -------------------------------------------------------------------------------------------------------------
def clamp(x): return min(1.0, max(0.0, x))
def ease(x): return 1 - (1 - clamp(x)) ** 3
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x, c=1.3): x = clamp(x); return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# ---- sprites --------------------------------------------------------------------------------------------------------------
class Canvas:
    """one transparent frame; put() draws a sprite centred on (cx, cy) at any angle, size and opacity, between the pixels"""
    def __init__(self): self.a = np.zeros((H, W, 4), np.float32)

    def put(self, im, cx, cy, rot=0.0, scale=1.0, alpha=1.0, blur=0.0):
        if alpha <= 0.003 or scale <= 0.003: return
        s = im if isinstance(im, np.ndarray) else premul(im); h, w = s.shape[:2]
        if blur > 0.4:
            p = int(blur * 3); s = cv2.GaussianBlur(cv2.copyMakeBorder(s, p, p, p, p, cv2.BORDER_CONSTANT), (0, 0), blur); h, w = s.shape[:2]
        c, n = math.cos(math.radians(rot)) * scale, math.sin(math.radians(rot)) * scale
        bw, bh = abs(w * c) + abs(h * n), abs(w * n) + abs(h * c)
        x0, y0 = max(0, int(cx - bw / 2) - 1), max(0, int(cy - bh / 2) - 1); x1, y1 = min(W, int(cx + bw / 2) + 2), min(H, int(cy + bh / 2) + 2)
        if x1 <= x0 or y1 <= y0: return
        M = np.float32([[c, -n, cx - x0 - c * (w - 1) / 2 + n * (h - 1) / 2], [n, c, cy - y0 - n * (w - 1) / 2 - c * (h - 1) / 2]])
        o = cv2.warpAffine(s, M, (x1 - x0, y1 - y0), flags=cv2.INTER_AREA if scale < 0.5 else cv2.INTER_LINEAR) * alpha
        d = self.a[y0:y1, x0:x1]; d *= 1 - o[..., 3:4]; d += o

    def image(self):
        a = self.a[..., 3:4]; out = np.zeros((H, W, 4), np.uint8)
        out[..., :3] = np.clip(self.a[..., :3] / np.maximum(a, 1e-4), 0, 1) * 255 + 0.5; out[..., 3] = np.clip(a[..., 0], 0, 1) * 255 + 0.5
        return Image.fromarray(out, "RGBA")


def vector(box, draw, ink, ss=2):
    """lines drawn between the pixels: draw(mask, P) on a mask ss times larger than box (x0, y0, x1, y1), P = frame point -> cv2 point
    (use shift=4) -> (sprite, cx, cy) for Canvas.put"""
    x0, y0, x1, y1 = (int(v) for v in box); m = np.zeros(((y1 - y0) * ss, (x1 - x0) * ss), np.uint8)
    draw(m, lambda x, y: (int(round((x - x0) * ss * 16)), int(round((y - y0) * ss * 16))))
    a = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
    return np.concatenate([a * (np.array(ink[:3], np.float32) / 255), a], 2), (x0 + x1 - 1) / 2, (y0 + y1 - 1) / 2


def path(m, P, pts, u, w, ss=2, v=255):
    """the first u (0..1) of a line through pts, w px wide"""
    if u <= 0: return None
    p = np.asarray(pts, np.float32); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; L = d[-1] * min(1.0, u); n = int(np.searchsorted(d, L)); q = [tuple(x) for x in p[:max(1, n)]]
    end = (float(np.interp(L, d, p[:, 0])), float(np.interp(L, d, p[:, 1]))); q.append(end)
    cv2.polylines(m, [np.array([P(*x) for x in q], np.int32).reshape(-1, 1, 2)], False, v, max(1, int(round(w * ss))), cv2.LINE_AA, 4); return end


def dot(m, P, x, y, r, ss=2, v=255): cv2.circle(m, P(x, y), int(round(r * ss * 16)), v, -1, cv2.LINE_AA, 4)


def tree(x, y, h, spread=1.0, seed=3, depth=7, lean=0.0):
    """a tree growing up from (x, y), about h px high -> [(points, width 0..1, start 0..1, end 0..1, level)]; the same for the same seed"""
    r = np.random.default_rng(seed); out = []
    def grow(x, y, a, L, lv, t):
        if lv > depth or L < 5: return
        b = a + r.uniform(-0.10, 0.10); mx, my = x + math.cos(a) * L * 0.5, y + math.sin(a) * L * 0.5; ex, ey = mx + math.cos(b) * L * 0.5, my + math.sin(b) * L * 0.5; t2 = t + 0.30 * (0.80 ** lv)
        out.append(([(x, y), (mx, my), (ex, ey)], 0.72 ** lv, t, t2, lv))
        for sg in (-1, 1): grow(ex, ey, b + sg * r.uniform(0.24, 0.46) * spread, L * r.uniform(0.70, 0.84), lv + 1, t2)
    grow(x, y, -math.pi / 2 + lean, h * 0.27, 0, 0.0); m = max(o[3] for o in out); top_ = min(p[1] for o in out for p in o[0]); k = h / max(1, y - top_)
    return [([(x + (px - x) * k, y + (py - y) * k) for px, py in pts], w, a / m, b / m, lv) for pts, w, a, b, lv in out]


_pm = {}
def premul(im):
    if id(im) not in _pm:
        if len(_pm) > 400: _pm.clear()
        a = np.asarray(im.convert("RGBA"), np.float32) / 255; a = a.copy(); a[..., :3] *= a[..., 3:4]; _pm[id(im)] = (a, im)
    return _pm[id(im)][0]


def shadow(im, blur=14, op=0.4, dy=8, pad=None):
    """the sprite over its own soft shadow"""
    pad = pad if pad is not None else int(blur * 2.4 + dy); w, h = im.size; out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    a = Image.new("L", out.size, 0); a.paste(im.split()[3].point(lambda v: int(v * op)), (pad, pad + dy)); out.putalpha(a.filter(ImageFilter.GaussianBlur(blur)))
    out.alpha_composite(im, (pad, pad)); return out


def ride(k):
    """what is on a surface comes and goes with it: how far (px) the sheet above the person is still pulled up at frame k (0: in place)"""
    w = TL.bg_at(k)
    if not w or w["mode"] == "full" or not str(w.get("bg", "")).startswith("look:") or w["bg"] == "look:room": return 0
    return int(round(w["cut"] * (1 - TL.bg_ramp(w, k))))


def act(t0, t1, draw, front=False, step=1, name="look", words=(), pop=False, picture=False):
    """register draw(canvas, t) between t0 and t1. step=2: every drawing is held 2 frames (paper). words = what can be read:
    [(text, px, t complete, box or None)]: checked for size, time and place, and a caption is not said twice next to it"""
    k0 = TL.f(t0)
    def items(k):
        c = Canvas(); draw(c, (k0 + (k - k0) // step * step) / FPS); im = c.image(); up = 0 if front else ride(k)
        if up: moved = Image.new("RGBA", im.size, (0, 0, 0, 0)); moved.paste(im, (0, -up)); im = moved
        return [(im, 0, 0)]
    items.__qualname__ = f"look {name}"
    (S.FRONT if front else S.POPS).append((t0, t1, items)); S.ANIM[items] = "pop"
    for w in words:
        legible.note(w[0], int(w[1]), w[2], t1 - 0.2, w[3] if len(w) > 3 else None); onscreen.EXTRA.append(dict(t0=round(w[2] - 0.3, 3), t1=round(t1, 3), text=w[0]))
    if pop: S.SOUNDS.append(dict(t=t0, type="pop", note=name))
    if picture: S.CARDS.append(dict(name=name, t0=t0, t1=t1, x0=0, x1=W, top=200, bottom=H // 2, text_bottom=H // 2, behind=not front))
    print(f"  {name:12s} {t0:6.2f} -> {t1:6.2f}  " + " · ".join(str(w[0]) for w in words)[:80])
    return t1


# ---- where there is room ---------------------------------------------------------------------------------------------------
def speaker(t0, t1):
    """(left, top of the hair, right, chin, face box centre x, face height) between t0 and t1, where the picture is at that moment"""
    ks = range(TL.f(t0), max(TL.f(t0) + 1, min(TL.N, TL.f(t1))), 3); fb = np.array([layout.face_at(k) for k in ks], np.float32); mid = TL.f((t0 + t1) / 2)
    x0, y0, x1 = layout.speaker_box(t0, t1); eye, mouth = (fb[:, 5] + fb[:, 7]) / 2, (fb[:, 11] + fb[:, 13]) / 2; sh = TL.shift(min(TL.N - 1, mid))
    chin = float(np.percentile(np.maximum(fb[:, 1] + fb[:, 3] + 12, mouth + 0.55 * (mouth - eye)), 90)) + sh
    if layout._matte(TL.run_at(min(TL.N - 1, mid))["id"]) is None: y0 = float(np.percentile(fb[:, 1] - 0.5 * fb[:, 3], 20)) + sh      # no cutout yet: from the face
    return x0, y0, x1, chin, float(np.median(fb[:, 0] + fb[:, 2] / 2)), float(np.median(fb[:, 3]))


def top(): return config.S("legibility.top") if config.PORTRAIT else int(0.06 * H)


def head_room(t0, t1): return speaker(t0, t1)[1] - top()


_ink = []
def room_ink(dark=(20, 19, 18), light=(250, 247, 240)):
    """black or white letters for this video: one answer for all of it, from how light the room is behind the speaker"""
    if not _ink: _ink.append(float(np.median([lum(room_colour(t, t + 0.2)) for t in np.linspace(0.05, 0.95, 5) * TL.N / FPS])))
    return dark if _ink[0] > 0.56 else light


_cap = {}
def room_colour(t0, t1, y0=0, y1=None):
    """the mean colour of the room (the middle rows of the footage, left and right of the speaker) -> (r, g, b)"""
    import src
    y1 = int(y1 or H * 0.35); y0 = int(max(0, min(y0, y1 - 20))); key = (round(t0, 1), y0, y1)
    if key not in _cap:
        if not src.SRC: return (128, 128, 128)
        cap = cv2.VideoCapture(src.SRC); cap.set(cv2.CAP_PROP_POS_FRAMES, TL.src_frame(min(TL.N - 1, TL.f((t0 + t1) / 2)))); ok, fr = cap.read(); cap.release()
        if not ok: return (128, 128, 128)
        x0, _, x1 = layout.speaker_box(t0, t1); m = np.ones(fr.shape[1], bool); m[int(max(0, x0)):int(max(0, x1))] = False
        a = fr[y0:y1][:, m] if m.sum() > 60 else fr[y0:max(y0 + 20, y1 // 3)]
        _cap[key] = tuple(float(v) for v in np.median(a.reshape(-1, 3), 0)[::-1])
    return _cap[key]
