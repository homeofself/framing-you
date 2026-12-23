"""Doodle-boil graphics engine for the P videos (user 31 Oct: he liked the doodle boil of aivsnoai, 'dar stroke-ul era mai subțire').
White marker lines drawn on progressively (pen speed), then each finished stroke 'boils' at 12 fps (3 hand-redrawn variants), a
~1 px soft edge that blurs in and out with the scene, dry-marker streaks, hand-lettered italic labels. Everything goes on the layer
BEHIND him (gfx/<RID>_back; compose cuts it with his matte), so nothing ever covers the face and lines pass behind his head.
API (unchanged from the previous engine): T, flow, banner, bigstat, grid, chart, trace, rise_to, curve, auto_curves, outro,
pro_scene, viral_scene, render_all; pops.py files describe scenes by spoken words only."""
import os, math, json, re, shutil, unicodedata, zlib
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import CubicSpline
import timeline as TL
import config
import handmade.motion as HM                                  # the handmade motion layer (style handmade:), off unless strength > 0
W, H = config.W, config.H
import config
INK = np.array(config.S("doodles.ink"), np.float32)          # the marker colour (baseline: a warm white)
YINK = np.array(config.S("doodles.accent"), np.float32)      # the accent marker, for a few accents only
STROKE_W = float(config.S("doodles.stroke_width"))           # baseline: thin (3 px) and still, only the drawing motion
def nm(w):
    w = unicodedata.normalize("NFD", w.lower()); return re.sub(r"[^a-z0-9]", "", "".join(c for c in w if not unicodedata.combining(c)))
_words = None
def T(word, n=1, after=0.0, end=False):
    """start (or end) of the n-th occurrence of a spoken word at or after `after` seconds"""
    global _words
    if _words is None: _words = json.load(open("words_final.json"))
    k = 0
    for w in _words:
        if w["s"] >= after - 1e-6 and nm(w["w"]) == nm(word):
            k += 1
            if k == n: return w["e"] if end else w["s"]
    raise KeyError((word, n, after))

# ---- stroke primitives (from the aivsnoai doodle toolkit) -----------------------------------------------------------------
def _catmull(pts, n=8):
    P = [pts[0]] + list(pts) + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = map(np.array, (P[i - 1], P[i], P[i + 1], P[i + 2]))
        for t in np.linspace(0, 1, n, endpoint=False): out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(P[-2])); return np.array(out, np.float32)
def _dense(pts, step=6):
    pts = np.array(pts, np.float32); out = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        k = max(2, int(np.hypot(*(b - a)) / step)); out += [a + (b - a) * q for q in np.linspace(0, 1, k)[1:]]
    return np.array(out, np.float32)
def _jitter(pts, seed, amt):
    r = np.random.default_rng(seed); a = np.array(pts, np.float32); j = np.cumsum(r.normal(0, amt, a.shape).astype(np.float32), 0)
    j -= np.linspace(0, 1, len(a))[:, None] * j[-1]; k = max(1, len(a) // 6)
    if len(a) > 3: j = cv2.GaussianBlur(j.reshape(-1, 1, 2), (1, 2 * k + 1), 0).reshape(-1, 2) * 0.6
    return a + j
def spline(pts, n=260):
    p = np.array(pts, float); sd = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, sd[-1], n)
    return np.stack([CubicSpline(sd, p[:, 0])(t), CubicSpline(sd, p[:, 1])(t)], 1)
_tex = {}
def _texture(v):
    if v not in _tex:
        r = np.random.default_rng(100 + v); n = r.random((H // 3, W // 3)).astype(np.float32); n = cv2.resize(n, (W, H), interpolation=cv2.INTER_NEAREST)
        _tex[v] = np.clip(1 - 0.5 * cv2.GaussianBlur((n > 0.86).astype(np.float32), (0, 0), sigmaX=4, sigmaY=0.8), 0, 1)
    return _tex[v]

SC, SCENES, SND, FLOWED = [], [], [], set()     # SC: dict(t_in, t_out, strokes)
def snd(t, kind, note, **kw): SND.append(dict(t=round(t, 3), type=kind, note=note, **kw))
_clicks = [0]
def click(t, note="picture"):
    """a soft click as a picture comes in, only when the creator chose to hear pictures (style sound.pictures). Three takes in turn: their own
    (sfx/handmade/click_01..03.wav in their profile), else the editor's"""
    if not config.S("sound.pictures", False): return
    _clicks[0] += 1; snd(t, "handmade", f"click: {note}", name="click", take=1 + (_clicks[0] - 1) % 3, gain_db=config.S("sound.picture_db", -20) - config.S("sound.handmade_db", -16))
def part(t, note="a new part"):
    """a new part of the video begins (on the cut): a whoosh whose loudest moment is on it, with a low hit under it, only when the creator chose to hear
    the parts (style sound.parts)"""
    if not config.S("sound.parts", False): return
    snd(t, "lib", f"whoosh: {note}", name="whoosh_1", gain_db=config.S("sound.part_db", -15), align="peak"); snd(t, "lib", f"low hit: {note}", name="hit_1", gain_db=config.S("sound.part_db", -15) - 1, align="start", hold=1.1)
def _xf(t_in, t_out):
    """16:9: scenes are drawn in the 9:16 band coordinates (x 0-1080, centre y 280) and mapped into the biggest free area
    around the speaker (layout.place): (scale, dx, dy). 9:16: None (drawn as they are)."""
    if config.PORTRAIT: return None
    import layout
    x, y, bw, bh = layout.place(t_in, t_out, 900, 330, max_w=1250, max_h=460)   # the band is ~900 x 330
    s = max(bw / 900.0, config.S("doodles.min_scale_16x9"))   # never tiny: with little room they tuck behind the speaker (cutout in front)
    cx = x + bw / 2; half = 450 * s; cx = min(max(cx, config.S("photos.side_margin") + half), config.W - config.S("photos.side_margin") - half)
    return (s, cx - 540 * s, y + bh / 2 - 280 * s)
def _scene(t_in, t_out, boil=0, top=False): SC.append(dict(t_in=t_in, t_out=t_out, strokes=[], boil=boil, top=top, xf=_xf(t_in, t_out))); return len(SC) - 1
def scene(t0, t1, name, boil=0, top=False):
    if SCENES and t0 < SCENES[-1][1] - 1e-6: print(f"  WARNING overlap: {name} starts {t0:.2f} before {SCENES[-1][2]} ends {SCENES[-1][1]:.2f}")
    SCENES.append((t0, t1, name)); print(f"  {name:30s} {t0:6.2f} -> {t1:6.2f}"); return _scene(t0, t1, boil, top)
def _line(sc, pts, t0, d, w=STROKE_W, j=2.0, smooth=True, dash=False, col=0):
    pts = np.asarray(pts, np.float32); xf = SC[sc].get("xf")
    if HM.on("marks"): j = j * HM.wobble()                     # handmade: a livelier boil with the strength
    if xf: pts = pts * np.float32(xf[0]) + np.array([xf[1], xf[2]], np.float32); w = max(2.0, w * xf[0]); j = j * xf[0]
    dense = _catmull(pts) if smooth and len(pts) > 2 else _dense(pts)
    v = [dense] + [_jitter(dense, 1000 * len(SC[sc]["strokes"]) + i, j) for i in range(3)]
    SC[sc]["strokes"].append(dict(kind="line", v=v, t0=t0, d=max(d, 0.05), w=w, dash=dash, col=col))
def _text(sc, txt, at, size, t0, d, italic=True, align="c", num=None, col=0):
    xf = SC[sc].get("xf")
    if xf: at = (at[0] * xf[0] + xf[1], at[1] * xf[0] + xf[2]); size = max(14, int(round(size * xf[0])))
    SC[sc]["strokes"].append(dict(kind="text", txt=txt, at=at, size=size, italic=italic, align=align, t0=t0, d=max(d, 0.05), num=num, col=col))
_fc, _tp = {}, {}
def _font(sz, it):
    if (sz, it) not in _fc: _fc[(sz, it)] = ImageFont.truetype(config.font("doodle_italic" if it else "doodle_regular"), sz)
    return _fc[(sz, it)]
def _patch(txt, sz, it, var):
    key = (txt, sz, it, var)
    if key not in _tp:
        f = _font(sz, it); asc, desc = f.getmetrics(); w = int(f.getlength(txt)) + 24; h = asc + desc + 20
        r = np.random.default_rng(zlib.crc32(f"{txt}|{var}".encode()))   # stable seed (Python's hash() changes every run)
        jx, jy = (r.normal(0, 1.3, 2) if var >= 0 else (0, 0))
        im = Image.new("L", (w, h), 0); ImageDraw.Draw(im).text((12 + jx, 8 + jy), txt, font=f, fill=255)
        if var >= 0: im = im.rotate(float(r.normal(0, 0.5)), resample=Image.BICUBIC)
        _tp[key] = np.asarray(im)
    return _tp[key]
def _ptext(canvas, s, t, var):
    u = min(1.0, (t - s["t0"]) / s["d"]); txt = s["txt"] if s["num"] is None else s["num"](t - s["t0"])
    p = _patch(txt, s["size"], s["italic"], var); h, w = p.shape; wv = max(1, int(w * u)); x0 = int(s["at"][0] - (w / 2 if s["align"] == "c" else 12)); y0 = int(s["at"][1] - h / 2)
    xs, ys = max(0, x0), max(0, y0); xe, ye = min(W, x0 + wv), min(H, y0 + h)
    if xe > xs and ye > ys: canvas[ys:ye, xs:xe] = np.maximum(canvas[ys:ye, xs:xe], p[ys - y0:ye - y0, xs - x0:xe - x0])

def _ease(x): x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3
def frame_layer(k, top=False):
    """still doodles (v fixed); a scene made with boil=1 is redrawn by hand ~6 times a second (gentle doodle boil, 4 Nov)"""
    t = k / TL.FPS; A = None; Y = None
    hm = HM.on("marks")                                         # handmade: every scene boils every step_frames, drawn on held frames
    if hm: t = HM.held(k) / TL.FPS
    for sc in SC:
        if not (sc["t_in"] <= t < sc["t_out"] + 0.45) or bool(sc.get("top")) != top: continue
        boil = sc.get("boil") or hm
        v = HM.variant(k) if hm else (1 + (k // 4) % 3 if sc.get("boil") else 1)
        cvs = [np.zeros((H, W), np.uint8), None]; any_ = False
        for s in sc["strokes"]:
            if t < s["t0"]: continue
            any_ = True; u = (t - s["t0"]) / s["d"]; c = s.get("col", 0)
            if hm: u = HM.pen(u, int(s["t0"] * 1000))
            if cvs[c] is None: cvs[c] = np.zeros((H, W), np.uint8)
            cv = cvs[c]
            if s["kind"] == "text": _ptext(cv, s, t, (v - 1) if boil else 0); continue
            pts = s["v"][v]; m = max(2, int(len(pts) * min(u, 1.0))); q = np.round(pts[:m] * 16).astype(np.int32)
            if s["dash"]:
                for i in range(0, m - 1, 11): cv2.polylines(cv, [q[i:min(m, i + 6)].reshape(-1, 1, 2)], False, 255, int(round(s["w"])), cv2.LINE_AA, 4)
            else: cv2.polylines(cv, [q.reshape(-1, 1, 2)], False, 255, int(round(s["w"])), cv2.LINE_AA, 4)
        if not any_: continue
        uin = _ease((t - sc["t_in"]) / 0.45); uout = _ease((sc["t_out"] + 0.4 - t) / 0.4); u = min(uin, uout)
        for c, cv in enumerate(cvs):
            if cv is None: continue
            a = cv.astype(np.float32) / 255 * _texture(v); sg = 0.9 + 15 * (1 - u); a = cv2.GaussianBlur(a, (0, 0), sg) * (0.5 + 0.5 * u) * min(1.0, u * 1.6)
            A = a if A is None else 1 - (1 - A) * (1 - a)
            if c == 1: Y = a if Y is None else np.maximum(Y, a)
    if A is None: return None
    sh = np.roll(cv2.GaussianBlur(A, (0, 0), 3.2), (3, 2), (0, 1)) * 0.45                          # a soft dark halo keeps the white readable
    al = A + sh * (1 - A); ink = INK[None, None, :] if Y is None else INK[None, None, :] + (YINK - INK)[None, None, :] * np.clip(Y / np.maximum(A, 1e-4), 0, 1)[..., None]
    rgb = ink * (A / np.maximum(al, 1e-4))[..., None]
    return Image.fromarray(np.clip(np.concatenate([rgb, al[..., None] * 255], 2), 0, 255).astype(np.uint8), "RGBA")

# ---- hand-drawn icons (24 x 24 grid) ---------------------------------------------------------------------------------------
def _C(cx, cy, r, a0=-100, a1=265, ry=None, n=26):
    a = np.radians(np.linspace(a0, a1, n)); return [(cx + r * math.cos(x), cy + (ry or r) * math.sin(x)) for x in a]
def _R(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0 + 0.4)]
def _rot(pts, ang, c=(12, 12)):
    a = math.radians(ang); return [(c[0] + (x - c[0]) * math.cos(a) - (y - c[1]) * math.sin(a), c[1] + (x - c[0]) * math.sin(a) + (y - c[1]) * math.cos(a)) for x, y in pts]
def _icon(name, text=None):
    """list of (points, smooth) strokes, in the order they are drawn, plus ('T', text, x, y, size) lettering"""
    S, Pl = True, False
    if name == "cart": return [([(2, 4), (5, 4), (8, 16), (19, 16), (21, 8), (6, 8)], Pl), (_C(10, 20, 1.5), S), (_C(17, 20, 1.5), S)]
    if name == "kg": return [([(7, 7), (17, 7), (21, 21), (3, 21), (7, 7)], Pl), (_C(12, 4.2, 2.2), S), ("T", "kg", 12, 15, 6.5)]
    if name == "freezer": return [([(3, 9), (3, 21), (21, 21), (21, 9)], Pl), ([(2, 9), (22, 9)], Pl)] + [(_R(5.2 + i * 5.2, 14.6, 9.6 + i * 5.2, 19.2), Pl) for i in range(3)]
    if name == "snow":
        out = []
        for a in (0, 60, 120):
            c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); out.append(([(12 - 10.5 * c, 12 - 10.5 * s_), (12 + 10.5 * c, 12 + 10.5 * s_)], Pl))
            for sg in (-1, 1): bx, by = 12 + sg * 7 * c, 12 + sg * 7 * s_; out.append(([(bx - 2.4 * s_, by + 2.4 * c), (bx + 2.4 * s_, by - 2.4 * c)], Pl))
        return out
    if name == "calendar": return [(_R(3, 5, 21, 21), Pl), ([(3, 10), (21, 10)], Pl), ([(8, 3), (8, 7)], Pl), ([(16, 3), (16, 7)], Pl)] + ([("T", text, 12, 15.8, 8)] if text else [])
    if name == "camera": return [(_R(2, 7, 16.5, 19), Pl), ([(16.5, 11.2), (22, 8), (22, 18), (16.5, 14.8)], Pl)]
    if name == "scissors": return [(_C(5.2, 7.2, 2.5), S), (_C(5.2, 16.8, 2.5), S), ([(7, 8.6), (21, 17.6)], Pl), ([(7, 15.4), (21, 6.4)], Pl)]
    if name == "upload": return [([(12, 16), (12, 4)], Pl), ([(7, 9), (12, 4), (17, 9)], Pl), ([(4, 15), (4, 20), (20, 20), (20, 15)], Pl)]
    if name == "chat": return [([(3, 4), (21, 4), (21, 16), (13, 16), (8, 21), (8, 16), (3, 16), (3, 4.4)], Pl), ([(7.5, 9), (16.5, 9)], Pl), ([(7.5, 12), (12.5, 12)], Pl)]
    if name == "heart": return [([(12 + 0.56 * 16 * math.sin(t) ** 3, 11.2 - 0.56 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, 2 * math.pi, 40)], S)]
    if name == "clock": return [(_C(12, 12, 9.5), S), ([(12, 6.5), (12, 12), (16, 14.5)], Pl)]
    if name == "face": return [(_C(12, 12, 9.8), S), ([(8.4, 9.4), (8.7, 10.8)], Pl), ([(15.2, 9.4), (15.5, 10.8)], Pl), ([(7.6, 17), (9.6, 15), (11.6, 17), (13.6, 15), (15.6, 17)], Pl)]
    if name == "briefcase": return [(_R(3, 8, 21, 20), Pl), ([(9, 8), (9, 5), (15, 5), (15, 8)], Pl), ([(3, 13.2), (21, 13.2)], Pl)]
    if name == "people": return [(_C(8.6, 8, 3.4), S), ([(2, 21), (3, 16), (8.6, 13.8), (14, 16), (15.2, 21)], S), (_C(17, 9.4, 2.6), S), ([(13, 21), (14, 17), (17, 15.4), (20.5, 17), (21.5, 21)], S)]
    if name == "globe": return [(_C(12, 12, 9.5), S), (_C(12, 12, 4.6, ry=9.5), S), ([(2.5, 12), (21.5, 12)], Pl), ([(4.6, 7.2), (19.4, 7.2)], Pl), ([(4.6, 16.8), (19.4, 16.8)], Pl)]
    if name == "drop": return [([(12, 2.5), (9, 8), (6.2, 13), (7, 17.5), (12, 20.5), (17, 17.5), (17.8, 13), (15, 8), (12, 2.6)], S)]
    if name == "star": return [([(12 + (10.4 if i % 2 == 0 else 4.4) * math.cos(math.radians(-90 + 36 * i)), 12.8 + (10.4 if i % 2 == 0 else 4.4) * math.sin(math.radians(-90 + 36 * i))) for i in range(11)], Pl)]
    if name == "eye_off": return [([(2, 12), (7, 7.2), (12, 5.8), (17, 7.2), (22, 12), (17, 16.8), (12, 18.2), (7, 16.8), (2, 12.2)], S), (_C(12, 12, 2.8), S), ([(4, 20.5), (20, 3.5)], Pl)]
    if name == "trend_up": return [([(3, 17), (9, 11), (13, 15), (21, 6)], Pl), ([(15, 6), (21, 6), (21, 12)], Pl)]
    if name == "trend_down": return [([(3, 6), (9, 12), (13, 8), (21, 18)], Pl), ([(15, 18), (21, 18), (21, 12)], Pl)]
    if name in ("loop", "no_loop"): return [(_C(12, 12, 8.2, 40, 330), S), ([(17.6, 3.6), (19, 8.4), (14.2, 9.4)], Pl)] + ([([(4, 20.5), (20, 3.5)], Pl)] if name == "no_loop" else [])
    if name == "pen": return [([(4, 20), (5, 15), (16, 4), (20, 8), (9, 19), (4, 20)], Pl), ([(14, 6), (18, 10)], Pl)]
    if name == "battery": return [(_R(2, 7.5, 19, 16.5), Pl), ([(19, 10.5), (21, 10.5), (21, 13.5), (19, 13.5)], Pl), ([(4.2, 10), (6.8, 14)], Pl), ([(4.2, 14), (6.8, 10)], Pl)]
    if name == "brain": return [(_C(8, 12, 5, ry=7), S), (_C(16, 12, 5, ry=7), S), ([(12, 5.4), (12, 18.6)], Pl)]
    if name == "bulb": return [(_C(12, 10, 6.6), S), ([(9.6, 17.4), (14.4, 17.4)], Pl), ([(10.2, 20.4), (13.8, 20.4)], Pl), ([(10.5, 14.5), (12, 11), (13.5, 14.5)], Pl)]
    if name == "dumbbell": return [([(6.5, 12), (17.5, 12)], Pl), ([(4, 8), (4, 16)], Pl), ([(7, 6), (7, 18)], Pl), ([(17, 6), (17, 18)], Pl), ([(20, 8), (20, 16)], Pl)]
    if name == "doc": return [(_R(5, 3, 19, 21), Pl), ([(8, 9), (16, 9)], Pl), ([(8, 13), (16, 13)], Pl), ([(8, 17), (13, 17)], Pl)]
    if name == "letters": return [("T", "Aa", 12, 11, 15), ([(4, 20.5), (20, 20.5)], Pl)]
    if name == "stack": return [(_R(4, 15, 20, 21), Pl), (_R(6, 9.5, 18, 15.5), Pl), (_R(8, 4, 16, 10), Pl)]
    if name == "gear": return [(_C(12, 12, 5.6), S), (_C(12, 12, 2.2), S)] + [([(12 + 7.6 * math.cos(math.radians(a)), 12 + 7.6 * math.sin(math.radians(a))), (12 + 10.2 * math.cos(math.radians(a)), 12 + 10.2 * math.sin(math.radians(a)))], Pl) for a in range(0, 360, 45)]
    if name == "link": return [(_rot(_R(2, 8.6, 14, 15.4), 45), Pl), (_rot(_R(10, 8.6, 22, 15.4), 45), Pl)]
    if name == "turn_left": return [([(16, 21), (16, 12), (14.5, 8.8), (11, 8)], S), ([(13.6, 4.6), (9.6, 8), (13.6, 11.4)], Pl)]
    if name == "car": return [([(2, 16), (2.5, 12.5), (6, 11), (8.5, 7.5), (15.5, 7.5), (18.5, 11), (21.5, 12), (22, 16), (2, 16)], Pl), (_C(7, 17, 2.1), S), (_C(17, 17, 2.1), S), ([(9.5, 8.2), (9, 11)], Pl)]
    if name == "power": return [(_C(12, 13, 8, -55, 235), S), ([(12, 2.5), (12, 12)], Pl)]
    if name == "steps": return [([(2, 21), (7, 21), (7, 16), (12, 16), (12, 11), (17, 11), (17, 6), (22, 6)], Pl)]
    if name == "coin": return [(_C(12, 12, 9.5), S), ("T", "€", 12, 12.8, 11)]
    if name == "check": return [([(4, 12.5), (9.5, 18), (20, 6.5)], Pl)]
    if name == "gift": return [(_R(4, 10, 20, 21), Pl), (_R(3, 7, 21, 10), Pl), ([(12, 7), (12, 21)], Pl), ([(12, 7), (8, 3.5), (6.5, 5.5), (12, 7)], S), ([(12, 7), (16, 3.5), (17.5, 5.5), (12, 7)], S)]
    if name == "pillow": return [([(3, 6), (8, 7.2), (16, 7.2), (21, 6), (19.8, 12), (21, 18), (16, 16.8), (8, 16.8), (3, 18), (4.2, 12), (3, 6)], S)]
    if name == "truck": return [(_R(2, 7, 14, 16), Pl), ([(14, 10), (18, 10), (21, 13), (21, 16), (14, 16)], Pl), (_C(6.5, 17.5, 1.8), S), (_C(17, 17.5, 1.8), S)]
    if name == "plane": return [([(2, 11), (22, 3), (15, 21), (11, 13), (2, 11)], Pl), ([(11, 13), (22, 3)], Pl)]
    if name == "tag": return [([(3, 3), (11, 3), (21, 13), (13, 21), (3, 11), (3, 3)], Pl), (_C(7.5, 7.5, 1.6), S)]
    if name == "bubble": return [([(5, 17.5), (3.2, 21.5), (9, 18.6)], S), (_C(12, 11, 10, -235, 115, ry=7.6, n=34), S)]
    if name == "cross": return [([(4, 4), (20, 20)], Pl), ([(20, 4), (4, 20)], Pl)]
    if name == "photo": return [(_R(3, 4, 21, 20), Pl), ([(3, 17), (9, 10.5), (13, 15), (16, 12), (21, 17)], Pl), (_C(16.2, 8.4, 1.7), S)]
    if name == "disk": return [([(4, 5), (20, 5), (22, 14), (22, 20), (2, 20), (2, 14), (4, 5)], Pl), ([(2, 14), (22, 14)], Pl), ([(5.5, 17), (12, 17)], Pl), (_C(18.2, 17, 0.7), S)]
    if name == "cloud": return [([(6.5, 19), (3.4, 18), (2.2, 15), (3.6, 12), (6.6, 11.2), (8, 7.4), (12, 5.6), (16, 7.2), (17.4, 10.6), (20.8, 11.8), (22, 15), (20.4, 18.2), (17.4, 19), (6.5, 19)], S)]
    if name == "phone": return [([(8, 2.5), (16, 2.5), (17.5, 4), (17.5, 20), (16, 21.5), (8, 21.5), (6.5, 20), (6.5, 4), (8, 2.5)], Pl), ([(10.6, 18.8), (13.4, 18.8)], Pl)]
    if name == "lock": return [(_R(5, 11, 19, 21), Pl), ([(8, 11), (8, 7.4), (9.6, 4.6), (12, 3.6), (14.4, 4.6), (16, 7.4), (16, 11)], S), ([(12, 15), (12, 17.6)], Pl)]
    if name == "mail": return [(_R(2.5, 5, 21.5, 19), Pl), ([(2.5, 6), (12, 13), (21.5, 6)], Pl)]
    raise KeyError(name)
def _draw_icon(sc, name, cx, cy, size, t0, d, text=None, col=0):
    k = size / 24; items = _icon(name, text); tot = sum(1 for _ in items); i = 0
    for it in items:
        ts = t0 + d * i / tot; dd_ = d / tot * 1.3; i += 1
        if it[0] == "T": _text(sc, it[1], (cx + (it[2] - 12) * k, cy + (it[3] - 12) * k), int(it[4] * k), ts, dd_, True, col=col); SC[sc]["strokes"][-1]["icon"] = True; continue
        pts, sm = it; _line(sc, [(cx + (x - 12) * k, cy + (y - 12) * k) for x, y in pts], ts, dd_, STROKE_W, 0.7, sm, col=col)
def _squiggle(sc, cx, cy, wd, t0, d):
    n = 42; xs = np.linspace(cx - wd / 2, cx + wd / 2, n); _line(sc, [(x, cy + 6 * math.sin(i * 1.5)) for i, x in enumerate(xs)], t0, d, STROKE_W, 0.4, True)
def _plus(sc, x, y, r, t0):
    _line(sc, [(x - r, y + 1), (x + r, y - 1)], t0, 0.12, STROKE_W, 0.3, False); _line(sc, [(x + 1, y - r), (x - 1, y + r)], t0 + 0.1, 0.12, STROKE_W, 0.3, False)
def stairs(t0, t1, name="scări", left=(("calendar", "30"), "un obicei"), lo="bază", hi="nivel"):
    """a hand-drawn staircase with an arrow (lo -> hi), a node on the left, as in the doodles he liked"""
    sc = scene(t0, t1, name); FLOWED.add(name); node(sc, left[0], left[1], t0, 215, 300, 150, 230)
    pts = [(540, 365), (620, 365), (620, 315), (700, 315), (700, 265), (780, 265), (780, 215), (850, 215)]; _line(sc, pts, t0 + 0.8, 1.0, STROKE_W, 0.6, False)
    ar = [(850, 215), (900, 205), (945, 170)]; _line(sc, ar, t0 + 1.8, 0.35, STROKE_W, 0.6, True); _arrowhead(sc, ar[-1], np.array(ar[-1]) - np.array(ar[-2]), t0 + 2.1, 26)
    _text(sc, lo, (585, 412), 50, t0 + 1.0, 0.5, True); _text(sc, hi, (830, 142), 50, t0 + 2.0, 0.5, True)
    for i, (px, py) in enumerate([(410, 215), (940, 280)]): _plus(sc, px, py, 15, t0 + 2.3 + 0.12 * i)
def _arrowhead(sc, end, tang, t0, size=30, d=0.18):
    a = math.atan2(tang[1], tang[0])
    for sg in (-1, 1): b = a + math.pi + sg * math.radians(28); _line(sc, [end, (end[0] + size * math.cos(b), end[1] + size * math.sin(b))], t0, d, STROKE_W, 0.3, False)

# ---- scene builders (same API as before) -------------------------------------------------------------------------------------
def _fit(label, maxw):
    for sz in range(52, 33, -2):
        if _font(sz, True).getlength(label) <= maxw: return [label], sz
    ws = label.split(" ")
    for cut in range(1, len(ws)):
        l1, l2 = " ".join(ws[:cut]), " ".join(ws[cut:])
        if max(_font(36, True).getlength(l1), _font(36, True).getlength(l2)) <= maxw: return [l1, l2], 36
    return [label], 34
def node(sc, ic, label, ta, cx, cy, size=116, maxw=200):
    nmi, txt = ic if isinstance(ic, tuple) else (ic, None); _draw_icon(sc, nmi, cx, cy, size, ta, 0.75, txt)
    lines, sz = _fit(label, maxw) if label else ([], 46); y = cy + size / 2 + 30
    for l in lines: _text(sc, l, (cx, y), sz, ta + 0.2, 0.5, True); y += sz * 0.95
XS = {1: [540], 2: [330, 750], 3: [235, 540, 845], 4: [190, 420, 660, 890]}
def flow(t1, nodes, name="flow", pop=False):
    """nodes = [(icon, label, t_spoken), ...] hand-drawn in a row in the free band ABOVE his head (user 31 Oct: use that room first,
    draw behind him only when there is none); a curved arrow goes from each node to the next, arriving when the next is spoken"""
    n = len(nodes); sc = scene(nodes[0][2], t1, name); FLOWED.add(name); xs = XS[n]; sp = 230 if n > 1 else 560
    sz_ = {1: 140, 2: 140, 3: 130, 4: 120}[n]
    for i, (ic, label, ta) in enumerate(nodes): node(sc, ic, label, ta, xs[i], 240, sz_, sp - 30)
    if n == 1: _squiggle(sc, 540, 240 + 70 + 30 + 34, min(360, 26 * len(nodes[0][1])), nodes[0][2] + 0.7, 0.5)
    for i in range(n - 1):
        tA, tB = nodes[i][2], nodes[i + 1][2]; dur = max(0.45, min(1.0, (tB - tA) * 0.9)); td = max(tA + 0.5, tB - dur - 0.2)
        A, B = (xs[i] + sz_ // 2 + 12, 232), (xs[i + 1] - sz_ // 2 - 18, 232); seg = spline([A, ((A[0] + B[0]) / 2, 188), B], 60)
        _line(sc, seg[::3], td, max(0.35, tB - td - 0.18), STROKE_W, 1.0, True); _arrowhead(sc, tuple(seg[-1]), seg[-1] - seg[-5], tB - 0.18, 24)
    if pop: snd(nodes[0][2], "pop", name)
def icon_list(t1, items, counter=None, name="listă"):
    """thin line icons with serif labels stacked on the left of the band (each appears on its word), and an optional counter on
    the right, e.g. a heart with "+12" (user 5 Nov reference: client / prieten / heart +12)"""
    sc = scene(items[0][2], t1, name); FLOWED.add(name)
    y0 = 270 - 40 * (len(items) - 1)
    for j, (ic, label, ta) in enumerate(items):
        y = y0 + j * 82; _draw_icon(sc, ic, 170, y, 56, ta, 0.4); _text(sc, label, (222, y + 2), 52, ta + 0.1, 0.45, False, "l")
    if counter:
        ic, txt, tc = counter; _draw_icon(sc, ic, 880, 225, 96, tc, 0.5); _text(sc, txt, (880, 318), 54, tc + 0.25, 0.35, False, "c")
def banner(t0, t1, txt, size=120, y=285, it=False, col=None, underline=False, name="banner"):
    sc = scene(t0, t1, name); _text(sc, txt, (540, y), size, t0, 0.7, it)
    if underline: _squiggle(sc, 540, y + size * 0.62, _font(size, it).getlength(txt) * 0.8, t0 + 0.45, 0.7)
    if "Framing" in name:
        for i, (px, py) in enumerate([(230, 205), (860, 215), (170, 345), (905, 350)]): _plus(sc, px, py, 17, t0 + 0.6 + 0.12 * i)
    if "Framing" in name: snd(t0, "pop", f"{name}: {txt}")
def bigstat(t0, t1, text, label, count_to=None, dur=1.1, size=112, name="stat"):
    sc = scene(t0, t1, name); FLOWED.add(name)
    num = None if count_to is None else (lambda lt: f"{int(round(count_to * (1 - (1 - min(1.0, lt / dur)) ** 3))):,}".replace(",", "."))
    _text(sc, text, (540, 270), size, t0, 0.35, False, "c", num); _text(sc, label, (540, 270 + size * 0.62 + 18), 46, t0 + 0.2, 0.5, True)
    snd(t0, "pop", f"{name}: {text}")
    if count_to: snd(t0 + 0.05, "ticks", f"{name}: counting", d=round(dur * 0.8, 2))
def grid(t0, t1, label, cols=10, rows=3, step=0.04, name="grid"):
    """cols x rows hand-drawn video frames; each one is ticked off with a stroke as it fills"""
    sc = scene(t0, t1, name); cw, ch, g = 70, 44, 12; w = cols * (cw + g) - g; x0 = 540 - w / 2; y0 = 252
    _text(sc, label, (540, 222), 50, t0, 0.8, True)
    for i in range(cols * rows):
        r, q = divmod(i, cols); x, y = x0 + q * (cw + g), y0 + r * (ch + g - 2); ts = t0 + 0.2 + i * step
        _line(sc, _R(x, y, x + cw, y + ch), ts, 0.14, 2.8, 0.4, False); _line(sc, [(x + 14, y + ch - 10), (x + cw - 14, y + 10)], ts + 0.1, 0.1, 2.6, 0.4, False)
    FLOWED.add(name); snd(t0, "pop", f"{name}: {label}"); snd(t0 + 0.2, "ticks", f"{name}: filling", d=round(cols * rows * step * 0.9, 2))
def chart(t0, t1, t_lin, t_pers, name="chart"):
    """axes, a dashed straight 'liniar' line and a wavy 'personalizat' curve, as in the first version he liked"""
    sc = scene(t0, t1, name); x0, y0 = 290, 350
    _line(sc, [(x0, y0 - 128), (x0, y0), (x0 + 300, y0)], t0, 0.6, 3.2, 0.6, False)
    _line(sc, [(x0 + 12, y0 - 10), (x0 + 288, y0 - 108)], t_lin, 0.8, 2.6, 0.6, False, True)
    pts = [(x0 + 14 + 270 * (i / 40), y0 - 10 - 95 * (i / 40) ** 1.15 + 14 * math.sin((i / 40) * 5.2 * math.pi) * (1 - (i / 40) * 0.3)) for i in range(41)]
    _line(sc, pts, t_pers, 1.1, 4.0, 0.8, True)
    _text(sc, "liniar", (x0 + 322, y0 - 92), 46, t_lin + 0.1, 0.4, True, "l"); _text(sc, "personalizat", (x0 + 322, y0 - 38), 46, t_pers + 0.1, 0.6, True, "l")
    FLOWED.add(name); snd(t_pers, "pop", f"{name}: personalizat")
def trace(td, dur, t_end, xy, echo=True, plain=False, name="", carry=None):
    """a hand-drawn line behind him: drawn on from td over dur s, kept until t_end, then blurred out; echo = number of parallel lines"""
    sc = _scene(td, t_end); xy = np.asarray(xy, float); n = 0 if not echo else (1 if echo is True else int(echo)); sub = xy[::4] if len(xy) > 60 else xy
    _line(sc, sub, td, dur, 3.4 if plain else STROKE_W, 2.6, True, plain)
    for j, off in enumerate([46, -46, 92, -92][:n]): _line(sc, sub + [0, off], td + 0.07 * (j + 1), dur, 3.2, 2.6, True)
def _path(kind, flip, dy):
    KINDS = {"wave": [(-80, 1030), (170, 700), (430, 960), (700, 560), (960, 820), (1160, 640)], "rise": [(-80, 1500), (200, 1360), (470, 1060), (700, 720), (930, 520), (1160, 400)],
             "fall": [(-80, 430), (220, 560), (470, 820), (720, 1100), (950, 1320), (1160, 1560)], "swirl": [(-80, 1180), (250, 900), (420, 560), (640, 520), (840, 760), (1160, 1000)]}
    if kind in KINDS: xy = spline(KINDS[kind])
    else:
        cx, cy, rx, ry, tilt = {"orbit": (540, 800, 470, 170, -12), "loop": (540, 820, 400, 560, 8)}[kind]; a = np.radians(np.linspace(-200, 130, 200)); tl = math.radians(tilt)
        x, y = rx * np.cos(a), ry * np.sin(a); xy = np.stack([cx + x * math.cos(tl) - y * math.sin(tl), cy + x * math.sin(tl) + y * math.cos(tl)], 1)
    if flip: xy[:, 0] = W - xy[:, 0]
    xy[:, 1] += dy; return xy
def curve(t0, t1, kind, flip=False, dy=0, name=""): trace(t0, 1.3, t1 + 0.25, _path(kind, flip, dy), True, False, name or kind)
_AUTO = ["wave", "rise", "orbit", "fall", "swirl", "loop"]
_KW = [("liniar", "rise"), ("viral", "rise"), ("ciclul", "loop"), ("constant", "loop"), ("Framing", "orbit"), ("clienți", "wave"), ("link", "wave")]
def auto_curves(min_len=1.3):
    return                                    # user 31 Oct: no decorative lines behind him; the band above his head comes first
    n = 0
    for t0, t1, name in SCENES:
        if name in FLOWED or t1 - t0 < min_len: continue
        kind = next((k for kw, k in _KW if kw in name), _AUTO[n % len(_AUTO)]); curve(t0, t1, kind, flip=bool(n % 2), dy=(n % 3 - 1) * 70, name=name); n += 1
    print(f"  {n} decorative curves behind him")
def rise_to(td, dur, t_end, end=(540, 372), name="rise"):
    return
    xy = spline([(-80, 1500), (170, 1260), (320, 900), (430, 560), end]); trace(td, dur, t_end, xy, True, False, name)

def outro(t_start):
    """"Începând de astăzi, am lansat Framing You ..." (the same closing text in every P video), all times from the spoken words"""
    a = t_start
    banner(T("Framing", after=a), T("8", after=a) - 0.06, "Framing You", 118, 280, False, None, True, "outro: Framing You")
    flow(T("strângi", after=a) - 0.06, [(("calendar", "8"), "8 săptămâni", T("8", after=a)), ("camera", "frica de cameră", T("camerei", after=a))], "outro: 8 săptămâni")
    flow(T("scripturi", after=a) - 0.06, [("bulb", "idei", T("idei", after=a)), ("chat", "fără blocaje", T("bâșbâi", after=a))], "outro: idei")
    flow(T("postezi", after=a) - 0.06, [("doc", "scripturi", T("scripturi", after=a)), ("camera", "filmare", T("filmezi", after=a)),
                                        ("scissors", "editare", T("editezi", after=a)), ("gear", "setup", T("setup-ul", after=a))], "outro: pașii")
    flow(T("link-ul", after=a) - 0.06, [("upload", "postare automată", T("postezi", after=a))], "outro: postare")
    flow(T("rămâi", after=a) - 0.06, [("link", "link în descriere", T("link-ul", after=a))], "outro: link")
    flow(TL.END - 0.15, [("star", "cel mai bun expert", T("expert", after=a)), ("eye_off", "necunoscut", T("nimeni", after=a))], "outro: expert", pop=True)
def pro_scene(a, t1):
    flow(t1, [("eye_off", "nu apari", T("apari", after=a)), ("star", "cel mai bun", T("bun", n=2, after=a)),
              ("camera", "altcineva", T("altcineva", after=a)), ("people", "cei cunoscuți", T("cunosc", after=a))], "profesionist")
def viral_scene(a, t1):
    flow(t1, [("trend_down", "prost", T("prost", after=a)), ("trend_up", "10–20 % viral", T("10-20%", after=a))], "viral")

def _runs_with_back(): return [r["id"] for r in TL.RUNS if any(s["t_in"] < r["f1"] / TL.FPS and s["t_out"] + 0.45 > r["f0"] / TL.FPS for s in SC)]
def render_all():
    json.dump(sorted(SND, key=lambda e: e["t"]), open("sfx_events.json", "w"), ensure_ascii=False, indent=0)
    if "--dry" in os.sys.argv:
        open("matte_runs.txt", "w").write(" ".join(_runs_with_back())); print(len(SCENES), "scenes,", len(SND), "sounds; strokes behind him in", len(_runs_with_back()), "shots"); return
    blank = Image.new("RGBA", (W, H), (0, 0, 0, 0)); runs = _runs_with_back()
    for r in TL.RUNS:
        for d in (f"gfx/{r['id']}", f"gfx/{r['id']}_back"): shutil.rmtree(d, ignore_errors=True)
        if r["id"] not in runs: continue
        os.makedirs(f"gfx/{r['id']}_back")
        for i, k in enumerate(range(r["f0"], r["f1"])): (frame_layer(k) or blank).save(f"gfx/{r['id']}_back/{i + 1:04d}.png", compress_level=1)
        print(r["id"], "frames", r["f1"] - r["f0"], flush=True)
    print(len(SCENES), "scenes,", sum(1 for e in SND if e["type"] == "pop"), "pops,", sum(1 for e in SND if e["type"] == "ticks"), "tick streams")
