"""Photos, screenshots and B-roll clips as cards (style: photos.* in the profile): the creator's photos as cards (rounded corners, thin
border, soft shadow) that cut in on the spoken word with a pop and no transition (raw style, user 27 Oct), plus a
hand-drawn yellow marker underline drawn on the card in sync with a word, with a light boil (marks in the photo's pixels).
User 28 Oct (second note): no black band, his picture stays where it is; the photos use only the space above his head.
A photo with text is as big as fits there (its last text line stays above the top of his head in >= 94 % of its frames,
measured on his matte); a picture that doesn't fit (the thumbnail) goes behind his head, his cutout in front
(gfx/<RID>_back, cut by his matte in compose)."""
import os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import timeline as TL
import config
import layout
TL.reset_windows()          # only edit.py runs import this module: each one declares its backgrounds / B-roll afresh
W, H = config.W, config.H
import config
A = config.ASSETS
PHOTOS = {}   # name -> (file, crop box or None); filled by the project's edit.py (S.PHOTOS["name"] = ("file.jpg", None))
TEXT_END = {}                     # filled per photo below: pictures, not text, the lower ~30 % may tuck behind his hair
YEL = config.col("marker.color")
VIS = config.S("photos.visible_above_hair")          # share of a picture that must stay above the head
FACES = json.load(open("faces.json"))
TOP = config.S("photos.top")   # card top: as high as the frame allows, to fit the photos above the head
CARDS = []             # geometry of every card, for layout.py: name, t0, t1, x0, x1, top, bottom, text_bottom (frame px)

def text_bottom(im):
    """last row of the photo that still holds text or picture (bright pixels), in photo px"""
    g = np.asarray(im.convert("L")).astype(int); rows = np.where((g > 170).sum(1) >= 3)[0]
    return int(rows[-1]) + 1 if len(rows) else im.height

def photo(name):
    from PIL import ImageOps
    fn, box = PHOTOS[name]; im = ImageOps.exif_transpose(Image.open(A + fn))               # phone photos are stored rotated (EXIF)
    if max(im.size) > 2400: im.thumbnail((2400, 2400), Image.LANCZOS)
    im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
    if name not in TEXT_END: TEXT_END[name] = int((box[1] if box else 0) + VIS * ((box[3] - box[1]) if box else im.height))   # the rest may tuck behind the hair (cutout in front)
    return im.crop(box) if box else im
def card(im, max_w, max_h, radius=config.S("photos.corner_radius")):
    s = min(max_w / im.width, max_h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    if im.mode == "RGBA": return im, s                                  # a cut-out (the road sign): its own shape, no card
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius, fill=255)
    out = im.convert("RGBA"); out.putalpha(m)
    ImageDraw.Draw(out).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius, outline=config.col("photos.border_color"), width=config.S("photos.border_width"))
    return out, s
def with_shadow(el, blur=config.S("photos.shadow_blur"), op=config.S("photos.shadow_opacity"), dy=config.S("photos.shadow_dy"), pad=40):
    w, h = el.size; c = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", c.size, (0, 0, 0, 0)); a = el.split()[3].point(lambda v: int(v * op))
    sh.paste((0, 0, 0, 255), (pad, pad + dy), a); sh = sh.filter(ImageFilter.GaussianBlur(blur))
    c.alpha_composite(sh); c.alpha_composite(el, (pad, pad)); return c, pad

# ---- marker strokes (paths in photo px; drawn on in d seconds from t, then they stay and boil at 12.5 fps) -------------
def circle_path(cx, cy, rx, ry, n=90):
    """a hand-drawn loop: a little more than one turn, the radius drifting so the end overshoots the start"""
    pts = []
    for i in range(n + 1):
        u = i / n; a = math.radians(-150 + 395 * u)
        r = 1 + 0.10 * u - 0.04 * math.sin(3 * a)
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a) * (1 - 0.06 * u)))
    return pts
def underline_path(x0, x1, y, n=40):
    return [(x0 + (x1 - x0) * i / n, y - 3 * i / n + 1.6 * math.sin(i / n * 7.5)) for i in range(n + 1)]
SS = 3
def marks_layer(size, scale, marks, t):
    """RGBA (card size) with the marker strokes at time t; marks = [(path, t0, dur, width_px)]"""
    w, h = size; im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im); any_ = False
    tick = int(t * 12.5)                                       # boil: the jitter changes every 2 frames
    for j, (path, t0, dur, lw) in enumerate(marks):
        if t < t0: continue
        u = min(1.0, (t - t0) / dur); u = 1 - (1 - u) ** 2; n = max(2, int(round(len(path) * u)))
        rng = np.random.default_rng(1000 * j + tick % 3)
        pts = [((x + rng.normal(0, 0.9)) * scale * SS, (y + rng.normal(0, 0.9)) * scale * SS) for x, y in path[:n]]
        d.line(pts, fill=YEL + (245,), width=int(lw * SS), joint="curve")
        for p in (pts[0], pts[-1]):
            r = lw * SS / 2; d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=YEL + (245,))
        any_ = True
    if not any_: return None
    return im.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))

# ---- the visuals --------------------------------------------------------------------------------------------------------
POPS, SOUNDS = [], []
FRONT = []             # (t0, t1, items) drawn IN FRONT of the speaker (lower thirds, notifications): gfx/<RID>_front
_m = {}
def _matte(rid):
    if rid not in _m:
        p = f"matte/{rid}_alpha.npy"; _m.clear(); _m[rid] = np.load(p, mmap_mode="r") if os.path.exists(p) else None
    return _m[rid]
def head_top(k, x0, x1):
    """top row of his cutout inside x0..x1 at output frame k (matte; face-box estimate where there is none)"""
    r = TL.run_at(k); i = k - r["f0"]; A = _matte(r["id"])
    if A is not None:
        rows = np.where((A[i, :int(H * 0.573), x0:x1] > 128).sum(1) >= 6)[0]
        if len(rows): return int(rows[0]) + TL.shift(k)
    b = FACES[r["id"]][i]; return int(b[1] - 0.29 * b[3]) + TL.shift(k)
def fit_width(im, t0, t1, tb, max_w=config.S("photos.max_width"), min_w=config.S("photos.min_width")):
    """the widest card (20 px steps) whose last text line stays above the top of his head in >= 94 % of the frames"""
    ks = list(range(TL.f(t0), TL.f(t1), 2))
    for w in range(max_w, min_w - 1, -20):
        x0 = 540 - w // 2; ty = TOP + tb * w / im.width
        if np.mean([head_top(k, x0 + 20, x0 + w - 20) < ty + 4 for k in ks]) <= config.S("photos.head_overlap_frames"): return w
    return min_w
def shot(t0, t1, name, behind_w=None, marks=(), note=None, left=None):
    """one photo at the top from t0 to t1 (cut in/out, a pop at t0): above his head at the biggest size that fits, or, with
    behind_w, at that width behind his head (cutout). marks = [(kind, args, t, dur)] in the ORIGINAL photo's px"""
    im = photo(name); box = PHOTOS[name][1] or (0, 0, 0, 0)
    tb = TEXT_END.get(name, text_bottom(im) + box[1]) - box[1]
    if left:                                     # beside the head, on the left (x0, y-centre, max w); the right edge may tuck behind the hair
        if im.mode == "RGBA": im = im.crop(im.split()[3].point(lambda v: 255 if v > 8 else 0).getbbox())
        lx, cy, w = left; el, s = card(im, w, w); top = cy - el.size[1] // 2; x0 = lx
    elif not config.PORTRAIT and not behind_w:   # 16:9: in the biggest free area around the speaker (layout.place)
        _, _, bw, bh = layout.place(t0, t1, im.width, im.height); el, s = card(im, bw, bh)
        x0, top = layout.centre_in(t0, t1, *el.size)
    else:
        w = behind_w or fit_width(im, t0, t1, tb)
        el, s = card(im, w, 2000); top = TOP; x0 = 540 - el.size[0] // 2
    CARDS.append(dict(name=name, t0=t0, t1=t1, x0=x0, x1=x0 + el.size[0], top=top, bottom=top + el.size[1],
                      text_bottom=top + int(round(tb * s)), behind=bool(behind_w)))
    def _crop(kind, a):      # photo px -> cropped photo px (underline: x0, x1, y; circle: cx, cy, rx, ry)
        return (a[0] - box[0], a[1] - box[0], a[2] - box[1]) if kind == "line" else (a[0] - box[0], a[1] - box[1], a[2], a[3])
    marks = [(kind, _crop(kind, args), t, dur) for kind, args, t, dur in marks]
    mk = []
    for kind, args, t, dur in marks:
        mk.append(((circle_path if kind == "circle" else underline_path)(*args), t, dur, 7 / s))
        SOUNDS.append(dict(t=t, type="marker", d=dur, note=f"marker on {name}"))
    def items(k, el=el, s=s, top=top, mk=mk, x0=x0):
        e = el
        if mk:
            m = marks_layer(el.size, s, mk, k / TL.FPS)
            if m is not None:
                e = el.copy(); e.alpha_composite(Image.composite(m, Image.new("RGBA", m.size, (0, 0, 0, 0)), el.split()[3]))
        c, pad = with_shadow(e); return [(c, x0 - pad, top - pad)]
    POPS.append((t0, t1, items)); SOUNDS.append(dict(t=t0, type="pop", note=note or name))
    print(f"  {name:8s} {t0:6.2f} -> {t1:6.2f}  card {el.size[0]}x{el.size[1]} at y {top}-{top + el.size[1]} (text to {CARDS[-1]['text_bottom']})" + ("  BEHIND his head" if behind_w else ""))

def clip_shot(t0, t1, fn, name, note=None, crop=None, start=0.0, left=None):
    """a video (B-roll) as a card above his head, playing (muted) while he speaks: same placement rule as a photo, a pop at t0"""
    import subprocess
    import io
    one = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-i", A + fn, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, check=True).stdout
    w0, h0 = Image.open(io.BytesIO(one)).size                    # the decoded size (rotation / padding included), not the stream header
    sar = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=sample_aspect_ratio", "-of", "csv=p=0", A + fn], capture_output=True, text=True).stdout.strip()
    if ":" in sar and sar not in ("1:1", "0:1"):                 # anamorphic file (the gym clip: 1728x1080 stored, 9:16 shown): undo the squeeze
        a_, b_ = map(int, sar.split(":")); w0 = int(round(w0 * a_ / b_ / 2)) * 2
    cr = f",crop={crop[2] - crop[0]}:{crop[3] - crop[1]}:{crop[0]}:{crop[1]}" if crop else ""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(t1 - t0 + 0.2), "-i", A + fn, "-vf", f"fps=25,scale={w0}:{h0}{cr},format=rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    if crop: w0, h0 = crop[2] - crop[0], crop[3] - crop[1]
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h0, w0, 3); first = Image.fromarray(fr[0])
    if left:                     # user 4 Nov: a vertical clip beside his head, on the left (x0, y-centre, width)
        lx, cy, w = left; cards = [card(Image.fromarray(f), w, 2000)[0] for f in fr]; top = cy - cards[0].height // 2; x0 = lx
    elif not config.PORTRAIT:                    # 16:9: in the biggest free area around the speaker (layout.place)
        _, _, mw, mh = layout.place(t0, t1, w0, h0)
        cards = [card(Image.fromarray(f), mw, mh)[0] for f in fr]; x0, top = layout.centre_in(t0, t1, *cards[0].size)
    else:
        w = fit_width(first, t0, t1, int(h0 * VIS)); top = TOP
        cards = [card(Image.fromarray(f), w, 2000)[0] for f in fr]; x0 = 540 - cards[0].width // 2
    CARDS.append(dict(name=name, t0=t0, t1=t1, x0=x0, x1=x0 + cards[0].width, top=top, bottom=top + cards[0].height, text_bottom=top + int(cards[0].height * VIS), behind=False))
    def items(k, cards=cards):
        c, pad = with_shadow(cards[min(len(cards) - 1, int((k / TL.FPS - t0) * 25))]); return [(c, x0 - pad, top - pad)]
    POPS.append((t0, t1, items)); SOUNDS.append(dict(t=t0, type="pop", note=note or name))
    print(f"  {name:8s} {t0:6.2f} -> {t1:6.2f}  video card {cards[0].width}x{cards[0].height} at x {x0} y {top} ({len(cards)} frames, muted)")

ANIM = {}           # items function -> entrance / exit kind (photos.enter in the style; "pop" = cut in and out, the baseline)
def set_anim(kind):
    """give the last added picture its own entrance / exit: pop, slide_blur, fade_blur, scale_blur"""
    lst = POPS if POPS else FRONT; ANIM[lst[-1][2]] = kind
def _animate(el, x, y, u, kind):
    """u: 0 hidden .. 1 settled (eased)"""
    e = 1 - (1 - min(max(u, 0.0), 1.0)) ** 3; r = 16 * (1 - e); dx = dy = 0
    if kind == "slide_blur": dy = int(90 * (1 - e))
    if kind == "scale_blur":
        s = 0.86 + 0.14 * e; w, h = el.size; nw, nh = max(1, int(w * s)), max(1, int(h * s)); el = el.resize((nw, nh), Image.LANCZOS); dx, dy = (w - nw) // 2, (h - nh) // 2
    if r > 0.4: el = el.filter(ImageFilter.GaussianBlur(r))
    if e < 0.999: el = el.copy(); el.putalpha(el.split()[3].point(lambda v: int(v * e)))
    return el, x + dx, y + dy
def frame_rgba(k, front=False):
    im = None
    for t0, t1, fn in (FRONT if front else POPS):
        if TL.f(t0) <= k < TL.f(t1):
            if im is None: im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            kind = ANIM.get(fn, config.S("photos.enter", "pop")); t = k / TL.FPS
            u = min((t - t0) / 0.35, (t1 - t) / 0.3) if kind != "pop" else 1.0
            for el, x, y in fn(k):
                if u < 1.0: el, x, y = _animate(el, x, y, u, kind)
                im.alpha_composite(el, (int(x), int(y)))
    return im
def render_all():
    import shutil
    for r in TL.RUNS:
        shutil.rmtree(f"gfx/{r['id']}", ignore_errors=True)
        d = f"gfx/{r['id']}_back"                 # behind him: compose cuts it with his (shifted) matte
        shutil.rmtree(d, ignore_errors=True)
        if not any(TL.f(t0) < r["f1"] and TL.f(t1) > r["f0"] for t0, t1, _ in POPS): continue
        os.makedirs(d); blank = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for i, k in enumerate(range(r["f0"], r["f1"])):
            (frame_rgba(k) or blank).save(f"{d}/{i + 1:04d}.png", compress_level=1)
        print(r["id"], "visual frames", r["f1"] - r["f0"], flush=True)
    json.dump(sorted(SOUNDS, key=lambda s: s["t"]), open("pops.json", "w"), ensure_ascii=False, indent=0)
    json.dump(CARDS, open("cards.json", "w"), indent=0)
    print(len(POPS), "visuals,", sum(1 for s in SOUNDS if s["type"] == "pop"), "pops,", sum(1 for s in SOUNDS if s["type"] == "marker"), "marker strokes")

def T(line, word, n=1):
    """start of the n-th occurrence of a display word in a line (words_final.json)"""
    import re, unicodedata
    def nm(w): w = unicodedata.normalize("NFD", w.lower()); return re.sub(r"[^a-z0-9%-]", "", "".join(c for c in w if not unicodedata.combining(c)))
    k = 0
    for w in json.load(open("words_final.json")):
        if w["line"] == line and nm(w["w"]) == nm(word):
            k += 1
            if k == n: return w["s"]
    raise KeyError((line, word))
def TE(line, word, n=1):
    import re, unicodedata
    def nm(w): w = unicodedata.normalize("NFD", w.lower()); return re.sub(r"[^a-z0-9%-]", "", "".join(c for c in w if not unicodedata.combining(c)))
    k = 0
    for w in json.load(open("words_final.json")):
        if w["line"] == line and nm(w["w"]) == nm(word):
            k += 1
            if k == n: return w["e"]
    raise KeyError((line, word))
