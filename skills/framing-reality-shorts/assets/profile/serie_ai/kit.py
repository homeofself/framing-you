"""The creator's own series „Părțile bune ale AI-ului”: what every episode does the same way, measured on their finished elefantii.mp4 (taste/rules.yaml).
A project's edit.py holds only the tables of that video:

    hook(t)                          a slow push in on them from 0 to t; then the first picture
    card(t0, t1, 4)                  3 frames of film burn with its whip, then the card of the series (episode 4), without captions
    show(t0, t1, [photo(..), shot(..)], paper=True, draw=[...])      half a screen above them: photos and b-roll shots, on light paper or full
    push(t0, t1, 1.15)               the slow push of the sentence after the card
    word(t0, t1, "PESTE 50%")        one big word behind the head
    next_episode(t0, t1, 5)          the approved side number
    fit(t0, t1, "marker_line", "..")  the sound of something written or underlined: very quiet, as long as its drawing

A half screen stays until the talking head itself is cut (show moves its end to the next join), and every picture is seen for at least a second (rules.yaml: broll-until-the-cut, one-second-each).
Photos click (three clicks in turn), also a b-roll shot that is only a photo (pic=True); moving b-roll is silent. Every picture settles into place in 9 frames, the next one pushes it out in 8; b-roll shots of one
source follow each other as cuts. The clips are made once and kept in <project>/raw/pictures/ until something in the table changes."""
import glob, hashlib, json, os, re, subprocess, sys, unicodedata
import numpy as np, cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); PROFILE = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(PROFILE)); FPS = 25
PROJECT = os.environ.get("FYEM_PROJECT") or os.getcwd(); OUT = os.path.join(PROJECT, "raw", "pictures"); os.makedirs(OUT, exist_ok=True)
CLIPS_ONLY = "--clips" in sys.argv                 # only make the clips (before the cut is approved, with the times of the rough cut)
FULL, CARD = (1080, 960), (940, 808)
YELLOW = (255, 214, 0); ANTON = os.path.join(PROFILE, "elements", "assets", "fonts", "Anton-Regular.ttf")
BROLL = os.path.join(os.path.dirname(ROOT), "de editat", "SaveInta.com_")          # only episodes 1-9; a new video keeps its b-roll in <project>/broll/
B = {"B1": "AQM3R-s9WWq2", "B2": "AQMEGO1NBMDK", "B4": "AQNMonJUauBz", "B8": "AQOwJOxbrlD4", "B9": "AQPAoCBn4pLA"}
SPARE = 2.0
_w, _wc = os.path.join(PROJECT, "work", "words_final.json"), os.path.join(PROJECT, "work", "cut", "words_cut.json")
if os.path.exists(_wc) and (not os.path.exists(_w) or os.path.getmtime(_w) < os.path.getmtime(_wc)): _w = _wc            # a new cut that was not transcribed yet: the words of the cut itself
_W = json.load(open(_w, encoding="utf-8")); W = []
for _x in (_W if isinstance(_W, list) else _W["words"]):                # a corrected pair („Vezi tu,”) is one entry of the transcript: each word gets its share
    _p = _x["w"].split() or [""]; _n = sum(len(q) for q in _p) or 1; _s = _x["s"]
    for q in _p: _e = _s + (_x["e"] - _x["s"]) * len(q) / _n; W.append(dict(w=q, s=round(_s, 3), e=round(_e, 3))); _s = _e
JOINS = [0.0]; _c = os.path.join(PROJECT, "work", "cut", "cuts.json")
if os.path.exists(_c):
    for _k in json.load(open(_c, encoding="utf-8"))["keep"]: JOINS.append(round(JOINS[-1] + _k["t1"] - _k["t0"], 2))
else: JOINS += [round(_k["P_end"], 2) for _k in json.load(open(os.path.join(PROJECT, "work", "edl.json"), encoding="utf-8"))["segments"]]      # a video that came already cut
END = JOINS[-1]


def key(w): return re.sub(r"[^a-z0-9%]", "", "".join(c for c in unicodedata.normalize("NFD", w.lower()) if not unicodedata.combining(c)))
def T(word, n=1, after=0.0, end=False):
    """when a word is said (its beginning, or its end)"""
    hit = [w for w in W if key(w["w"]) == key(word) and w["s"] >= after]
    if len(hit) < n and CLIPS_ONLY: print(f"  («{word}» is not in the words of the rough cut; its moment comes with the transcript)"); return END
    if len(hit) < n: raise SystemExit(f"«{word}» (n={n}) is not said after {after:.1f} s: {[w['w'] for w in W if w['s'] >= after][:14]}")
    return hit[n - 1]["e" if end else "s"]
def J(t):
    """the cut of the rough cut nearest to t"""
    c = min(JOINS, key=lambda c: abs(c - t))
    if abs(c - t) > 0.6: raise SystemExit(f"no cut near {t:.2f} s (nearest {c:.2f})")
    return c
def start(t): """the cut before t: where the sentence that is being said begins"""; return max(c for c in JOINS if c <= t + 0.12)
def stop(t): """the cut after t: where the sentence that is being said ends"""; return min(c for c in JOINS if c > t + 0.12)
f = lambda t: int(round(t * FPS))
_k = os.path.join(PROJECT, "work", "captions.json"); CAPS = json.load(open(_k, encoding="utf-8")) if os.path.exists(_k) else []      # from the run before: where each pair of words begins
STARTS = sorted({min(c["f0"], f(c["s"])) / FPS for c in CAPS} | {c / FPS for c in map(f, JOINS)}) if CAPS else [w["s"] for w in W]
HAIR = 0.002                                       # every edge lies this much before its frame: the engine then rounds and compares it the same way
def edge(t):
    """where a half screen comes in or goes: on its cut, or on the beginning of the caption next to it (one that lies over the edge would drop lower)"""
    if min(abs(t - c) for c in JOINS) > 2.5 / FPS:
        s = min(STARTS, key=lambda s: abs(s - t))
        if abs(s - t) <= (0.3 if CAPS else 0.13): t = s
    return f(t) / FPS - HAIR if f(t) else 0.0


def until_cut(t):
    """a half screen never goes a moment before the cut of the talking head: its end moves to the next join (the film burn of the card begins 3 frames before one)"""
    if min(abs(t - c) for c in JOINS) <= 0.14: return t
    return min(c for c in JOINS if c > t)


# ---- the items of a half screen ---------------------------------------------------------------------------------------------------------------------
def photo(file, crop=(0.5, 0.5, 1.0), at=None, name=None, tint=(1, 1, 1)):
    """a photo of <project>/photos: crop = (centre x, centre y, zoom); at = when it comes in (None: with the clip)"""
    p = sorted(glob.glob(os.path.join(PROJECT, "photos", file)))[0]; return dict(kind="photo", path=p, crop=crop, at=at, name=name or os.path.basename(p)[3:-4], tint=tint)
def still(src, t, box=None, at=None, name=None):
    """a single frame of the b-roll as a photo (it clicks like one)"""
    if src not in B:                                # a new file, of any size: the frame is saved once and is a photo from then on
        im = os.path.join(OUT, f"still_{os.path.splitext(os.path.basename(src))[0][:40]}_{t:.2f}.png")
        if not os.path.exists(im): subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", _source(src), "-frames:v", "1", im], check=True)
        if box: x, y, w, h = box; Image.open(im).convert("RGB").crop((x, y, x + w, y + h)).save(im)
        return dict(kind="photo", path=im, crop=(0.5, 0.5, 1.0), at=at, name=name or os.path.basename(src), tint=(1, 1, 1))
    return dict(kind="still", src=src, t=t, box=box, at=at, name=name or f"captură {src}", tint=(1, 1, 1))
def shot(src, a, b, box=None, at=None, name=None, pic=False):
    """a shot of the b-roll from second a to b of the source, box = (x, y, w, h) in its pixels: only the part without the talking man and his captions.
    Every frame of the source is one frame here (24 or 30 per second played at 25), so nothing stutters.
    No box: the whole frame, filled (for B, the part above their talking man).
    pic = the shot only pans over a photo (nothing in it moves by itself): it clicks like one"""
    if box is None and src in B: box = (0, 0, 720, 624)
    return dict(kind="shot", src=src, a=a, b=b, box=box, at=at, name=name or src, **({"pic": True} if pic else {}))
def surface(name="dark_grain", at=None, label="fundal"):
    """a background of the library as an empty page to draw on"""
    return dict(kind="surface", lib=name, at=at, name=label)


def _cover(im, size, box=None, tint=(1, 1, 1)):
    if box: x, y, w, h = box; im = im[y:y + h, x:x + w]
    h, w = im.shape[:2]; s = max(size[0] / w, size[1] / h); cw, ch = int(round(size[0] / s)), int(round(size[1] / s)); x, y = (w - cw) // 2, (h - ch) // 2
    r = cv2.resize(np.ascontiguousarray(im[y:y + ch, x:x + cw]), size, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LANCZOS4).astype(np.float32)
    if s > 1.3: r = r + 0.35 * (r - cv2.GaussianBlur(r, (0, 0), 1.6))                        # the small sources come up a little soft
    return np.clip(r * np.array(tint, np.float32), 0, 255)
def _photo(it, size):
    im = np.asarray(Image.open(it["path"]).convert("RGB")); h, w = im.shape[:2]; cx, cy, z = it["crop"]; s = max(size[0] / w, size[1] / h) * z; cw, ch = size[0] / s, size[1] / s
    x, y = min(max(0, cx * w - cw / 2), w - cw), min(max(0, cy * h - ch / 2), h - ch); return _cover(im, size, (int(round(x)), int(round(y)), int(cw), int(ch)), it["tint"])
def _source(name):
    """the file of a b-roll shot: a path, the beginning of a file name in <project>/broll/, or one of B (the clips of episodes 1-9)"""
    if os.path.isfile(name): return name
    e = glob.escape(PROJECT); hit = sorted(x for d in ("broll", "raw/broll") for x in glob.glob(f"{e}/{d}/{glob.escape(name)}*") if x.lower().endswith((".mp4", ".mov", ".m4v", ".webm")))
    if not hit and name in B: hit = glob.glob(BROLL + B[name] + "*.mp4")
    if not hit: raise SystemExit(f"no b-roll called {name!r}: put the file in {os.path.join(PROJECT, 'broll')}" + (" (this clip of episodes 1-9 was in Desktop/de editat, a folder that is gone)" if name in B else ""))
    return hit[0]
def _size(name):
    """the frame of a b-roll file as it is seen (a phone clip is often stored turned by 90 degrees)"""
    x = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_side_data=rotation", "-of", "json", _source(name)], capture_output=True, text=True).stdout)["streams"][0]
    turn = next((abs(int(q["rotation"])) for q in x.get("side_data_list", []) if "rotation" in q), 0); return (x["height"], x["width"]) if turn % 180 == 90 else (x["width"], x["height"])
def _rate(name):
    a, b = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", _source(name)], capture_output=True, text=True).stdout.strip().split("/"); return float(a) / float(b)
def _frames(it, n):
    r = _rate(it["src"]); have = int((it["b"] - it["a"]) * r)
    if have < n: raise SystemExit(f"{it['name']}: the shot has {have} frames ({have / FPS:.2f} s), {n} are needed ({n / FPS:.2f} s)")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{it['a']:.3f}", "-i", _source(it["src"]), "-frames:v", str(n), "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    w, h = _size(it["src"]); x = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3); assert len(x) >= n, (it["name"], len(x), n); return x
def _surface(it, size):
    v = os.path.join(ROOT, "library", "backgrounds", it["lib"] + ".mp4"); raw = subprocess.run(["ffmpeg", "-v", "error", "-i", v, "-frames:v", "1", "-vf", f"scale={size[0]}:{size[1]}:force_original_aspect_ratio=increase,crop={size[0]}:{size[1]}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(size[1], size[0], 3).astype(np.float32)


# ---- how they come in: one small move, then they stand still ------------------------------------------------------------------------------------------
def out3(u): u = min(1.0, max(0.0, u)); return 1 - (1 - u) ** 3
def _settle(im, i):
    u = out3((i + 1) / 9)
    if u >= 1: return im
    h, w = im.shape[:2]; s = 1 + 0.09 * (1 - u); M = np.array([[s, 0, (1 - s) * w / 2], [0, s, (1 - s) * h / 2]], np.float32)
    return np.clip(cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * (1 + 0.22 * (1 - u)), 0, 255)
def _push(a, b, i, n=8):
    w = a.shape[1]; at = lambda j: int(round(w * out3(j / n))); x = at(i + 1); both = np.concatenate([a, b], 1); fr = both[:, x:x + w]; k = max(1, (x - at(i)) // 3)
    return cv2.blur(fr, (k, 1)) if k > 1 else fr


# ---- what is drawn on a picture, in their yellow with worn ink ------------------------------------------------------------------------------------------
def _ink():
    p = os.path.join(ROOT, "engine")
    if p not in sys.path: sys.path.append(p)
    import ink; return ink
def _paint(im, mask, shade=0.45, col=YELLOW):
    m = mask[..., None]; sh = cv2.GaussianBlur(mask, (0, 0), 14)[..., None]; im = im * (1 - shade * sh); return im * (1 - m) + np.array(col, np.float32) * m
def _down(m, d): return m if d <= 0 else np.concatenate([np.zeros_like(m[:d]), m[:-d]])      # what leaves at the bottom does not come back at the top
CAPTION_TOP = 730                                   # the captions lie over the picture from here down: a number stays above
def number(text, at, xy=(46, 60), px=210, to=None, col=YELLOW):
    """a figure they say, coming up in 9 frames; it stays to the end of the clip (or to `to`)"""
    def make(size):
        if xy[1] + px + (76 if size == CARD else 0) > CAPTION_TOP: raise SystemExit(f"the number {text} would lie under the captions: y at most {CAPTION_TOP - px - (76 if size == CARD else 0)}")
        m = np.asarray(_ink().word(size, xy, text, ANTON, px, col, 3 * px / 190, 0.6), np.float32)[..., 3] / 255
        def draw(fr, t):
            v = out3((t - at) / 0.36); return fr if v <= 0 or (to and t >= to) else _paint(fr, _down(m, int(round(34 * (1 - v)))) * min(1.0, v * 1.4), 0.3, col)
        draw.moves = [(at, at + 0.36)] + ([(to, to)] if to else []); return draw
    make.sig = ("number", text, round(at, 3), xy, px, to, col); return make
def big(text, at, to=None, col=YELLOW):
    """one idea in big letters, in the middle of a dark page (surface): for the shots with no room above the head"""
    from PIL import ImageFont
    text = text.upper(); px = 330
    while px > 90 and ImageFont.truetype(ANTON, px).getlength(text) > FULL[0] - 140: px -= 5
    x0, y0, x1, y1 = ImageFont.truetype(ANTON, px).getbbox(text)
    return number(text, at, (int((FULL[0] - x1 - x0) / 2), int(420 - (y0 + y1) / 2)), px, to, col)
def _line(size, pts, w):
    m = np.zeros((size[1] * 2, size[0] * 2), np.uint8); cv2.polylines(m, [np.round(np.float32(pts) * 2 * 16).astype(np.int32)], False, 255, w * 2, cv2.LINE_AA, 4)
    a = cv2.resize(m, size, interpolation=cv2.INTER_AREA).astype(np.float32) / 255; return a * (1 - (1 - _ink().wear(size[0], size[1], 0.6, 5, 1.1)) * 0.9)
def wave(at, dur, x0, x1, y, amp=110, turns=6, w=12, stop=None):
    """a sound (or a signal) that travels from x0 to x1; stop = when it is crossed out"""
    def make(size):
        xs = np.linspace(x0, x1, 600); u = (xs - x0) / (x1 - x0); env = np.sin(np.pi * u) ** 0.8 * (0.62 + 0.38 * np.sin(2 * np.pi * 2.3 * u + 1)); m = _line(size, np.stack([xs, y + amp * env * np.sin(2 * np.pi * turns * u)], 1), w)
        cross = None
        if stop: r = 58; cx = min(x1 + 92, size[0] - 84); cross = np.maximum(_line(size, [(cx - r, y - r), (cx + r, y + r)], w + 6), _line(size, [(cx + r, y - r), (cx - r, y + r)], w + 6))
        def draw(fr, t):
            v = (t - at) / dur
            if v > 0: v = min(1, v); edge = np.clip((x0 - 20 + (x1 - x0 + 50) * v - np.arange(size[0])) / 14, 0, 1).astype(np.float32); fr = _paint(fr, m * edge[None])
            if cross is not None and t > stop: fr = _paint(fr, cross * min(1.0, (t - stop) / 0.16))
            return fr
        draw.moves = [(at, at + dur)] + ([(stop, stop + 0.16)] if stop else []); return draw
    make.sig = ("wave", round(at, 3), dur, x0, x1, y, amp, turns, w, stop); return make
def ring(at, cx, cy, rx, ry, w=11, dur=0.5, to=None):
    """a circle drawn by hand around something; to = when the picture under it leaves"""
    def make(size):
        th = np.linspace(-2.2, -2.2 + 2 * np.pi * 1.06, 260); k = 1 + 0.035 * np.linspace(-1, 1, 260); full = np.stack([cx + rx * k * np.cos(th), cy + ry * k * np.sin(th)], 1); steps = 12; ms = [_line(size, full[:max(2, int(260 * (i + 1) / steps))], w) for i in range(steps)]
        def draw(fr, t):
            v = (t - at) / dur; return fr if v <= 0 or (to and t >= to - 0.01) else _paint(fr, ms[min(steps - 1, int(out3(v) * steps))])
        draw.moves = [(at, at + dur)] + ([(to, to)] if to else []); return draw
    make.sig = ("ring", round(at, 3), cx, cy, rx, ry, w, dur, to); return make


# ---- the clip of a half screen ----------------------------------------------------------------------------------------------------------------------------
def _writer(out, size, alpha=False):
    c = ["-c:v", "qtrle", "-pix_fmt", "argb"] if alpha else ["-c:v", "libx264", "-crf", "12", "-preset", "fast", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709"]
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba" if alpha else "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(FPS), "-i", "-", "-an", *c, out], stdin=subprocess.PIPE)
def _make(name, size, t0, t1, items, draws):
    f0 = f(t0); n = f(t1) - f0 + 2; at = [0 if i == 0 else f(it["at"]) - f0 for i, it in enumerate(items)]
    assert at == sorted(at) and at[-1] < n, (name, at, n)
    moving = any(it["kind"] == "shot" for it in items); extra = 0 if moving else int(SPARE * FPS); total = n + extra; src = []
    for i, it in enumerate(items):
        m = (at[i + 1] if i + 1 < len(items) else n) - at[i] + (8 if i + 1 < len(items) and not _cut(it, items[i + 1]) else 0)
        if it["kind"] == "shot": fr = _frames(it, min(m, int((it["b"] - it["a"]) * _rate(it["src"]))) if m - 8 <= int((it["b"] - it["a"]) * _rate(it["src"])) else m); src.append(lambda j, fr=fr, it=it: _cover(fr[min(len(fr) - 1, j)], size, it["box"]))
        elif it["kind"] == "photo": im = _photo(it, size); src.append(lambda j, im=im: im)
        elif it["kind"] == "surface": im = _surface(it, size); src.append(lambda j, im=im: im)
        else:
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{it['t']:.3f}", "-i", _source(it["src"]), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
            im = _cover(np.frombuffer(raw, np.uint8).reshape(1280, 720, 3), size, it["box"]); src.append(lambda j, im=im: im)
    ds = [d(size) for d in draws]
    drawn = lambda i: any(f(a) - f0 - 1 <= i <= f(b) - f0 + 1 for d in ds for a, b in d.moves)                      # a drawing changes on this frame
    still = lambda i, j: items[j]["kind"] != "shot" and i - at[j] > 9                                            # the picture under it does not
    pb = cb = None; p = _writer(os.path.join(OUT, name + ".mp4"), size); c = _writer(os.path.join(OUT, name + "_clean.mp4"), size)
    for i in range(total):
        j = max(k for k, a in enumerate(at) if a <= i); same = still(i, j)
        if same and cb is not None and (i >= n or not drawn(i)):
            c.stdin.write(cb)
            if i < n: p.stdin.write(pb)
            continue
        fr = src[j](i - at[j])
        if j == 0: fr = _settle(fr, i)
        elif not _cut(items[j - 1], items[j]) and i - at[j] < 8: fr = _push(src[j - 1](i - at[j - 1]), fr, i - at[j])
        cb = np.clip(fr, 0, 255).round().astype(np.uint8).tobytes(); c.stdin.write(cb)
        if i < n:
            for d in ds: fr = d(fr, (f0 + i) / FPS)
            pb = np.clip(fr, 0, 255).round().astype(np.uint8).tobytes(); p.stdin.write(pb)
    for q in (p, c): q.stdin.close(); assert q.wait() == 0
    if ds:                                       # the drawing by itself, for the XML
        q = _writer(os.path.join(OUT, name + "_drawing.mov"), size, True); lo, hi = np.zeros((size[1], size[0], 3), np.float32), np.full((size[1], size[0], 3), 255, np.float32)
        db = None
        for i in range(total):
            if db is not None and (i >= n or not drawn(i)): q.stdin.write(db); continue
            a, b = lo, hi
            for d in ds: a, b = d(a, (f0 + min(i, n - 1)) / FPS), d(b, (f0 + min(i, n - 1)) / FPS)
            al = 1 - (b - a).mean(2, keepdims=True) / 255; db = np.clip(np.concatenate([a / np.maximum(al, 1e-3), al * 255], 2), 0, 255).round().astype(np.uint8).tobytes(); q.stdin.write(db)
        q.stdin.close(); assert q.wait() == 0
def _cut(a, b): return a["kind"] == b["kind"] == "shot"


_take, _n = [0], [0]
def show(t0, t1, items, paper=False, draw=(), note=None, then=False):
    """half a screen above them from t0 to t1 (to the next cut; then=True: another one takes over right at t1)"""
    if not items: return
    t0, t1 = edge(t0), edge(t1 if then else until_cut(t1))
    if PLAN and t0 < PLAN[-1]["t1"] - 0.01: raise SystemExit(f"the half screen at {t0:.2f} s begins before the one before it ends ({PLAN[-1]['t1']:.2f} s)")
    if PLAN and PLAN[-1]["then"] and abs(t0 - PLAN[-1]["t1"]) > 0.05: raise SystemExit(f"nothing takes over from the half screen that ends at {PLAN[-1]['t1']:.2f} s")
    ats = [t0] + [it["at"] for it in items[1:]] + [t1]
    for it, a, b in zip(items, ats, ats[1:]):
        if b - a < 0.98: raise SystemExit(f"{it['name']}: only {b - a:.2f} s on screen, at least 1 s is needed")
    size = CARD if paper else FULL; _n[0] += 1; name = f"p{_n[0]:02d}"; draws = list(draw) if isinstance(draw, (list, tuple)) else [draw]
    sig = hashlib.md5(json.dumps([size, f(t0), f(t1), [{k: (f(v) if k == "at" and v is not None else [os.path.basename(v), os.path.getsize(v)] if k == "path" else v) for k, v in it.items() if k not in ("name", "pic")} for it in items], [d.sig for d in draws], open(__file__, encoding="utf-8").read().split("# ---- the clip of a half screen")[1].split("_take, _n")[0]], default=str).encode()).hexdigest()
    mark = os.path.join(OUT, name + ".sig")
    if not (os.path.exists(mark) and open(mark).read() == sig and os.path.exists(os.path.join(OUT, name + ".mp4"))): _make(name, size, t0, t1, items, draws); open(mark, "w").write(sig)
    label = note or " + ".join(it["name"] for it in items); print(f"  {name} {t0:6.2f} -> {t1:6.2f}  {'paper' if paper else 'half '}  {label}", flush=True)
    PLAN.append(dict(name=name, t0=t0, t1=t1, label=label, then=then, items=[dict(t0=a, t1=b, layout="card_on_paper" if paper else "half_screen", what=it["name"],
                     kind={"photo": "photo", "still": "photo", "surface": "dark_page"}.get(it["kind"], "photo_pan" if it.get("pic") else "broll")) for it, a, b in zip(items, ats, ats[1:])]))
    if CLIPS_ONLY: return
    import extras as X, gx
    starts = [t0 if i == 0 else it["at"] for i, it in enumerate(items)]
    X.half(t0, t1, os.path.join(OUT, name + ".mp4"), paper="light_paper" if paper else None, note=label, parts=[(s, it["name"]) for s, it in zip(starts, items)],
           clean=os.path.join(OUT, name + "_clean.mp4"), drawing=os.path.join(OUT, name + "_drawing.mov") if draws else None)
    for s, it in zip(starts, items):
        if it["kind"] in ("photo", "still") or it.get("pic"): gx.snd(s, "handmade", f"click: {it['name']}", name="click", take=_take[0] % 3 + 1, gain_db=0.0); _take[0] += 1
PLAN = []


# ---- the moments ------------------------------------------------------------------------------------------------------------------------------------------
_ends = {}
def push(t0, t1, to=1.10):
    """a slow push in on them that ends where the picture changes (a cut, or a half screen coming in)"""
    if CLIPS_ONLY: return
    import rhythm
    if not _ends:
        save = rhythm.save
        def saved(busy=(), path=rhythm.FILE):
            for m in rhythm.MOVES:
                if m["t0"] in _ends: m["shot"][1] = _ends[m["t0"]]
            return save(busy, path)
        rhythm.save = saved
    t0, t1 = edge(t0), edge(t1)                        # it ends on the very frame the picture comes in
    n = f(t1) - f(t0); n = min(60, n // 12 * 12) or n           # the engine moves in 12 steps: whole frames each, or the picture jumps back between two of them
    a, b = round(f(t0) / FPS - HAIR, 3), round(f(t1) / FPS, 3); _ends[a] = b; rhythm.move(a, n / FPS, to, note="slow push in")
def hook(t1, to=1.10): push(0.0, t1, to)
BURN = 3 / FPS
def card(t0, t1, episode, burn=True):
    """the card of the series, from the cut before „Bine ai venit” to the cut after the episode number; burn=False: a straight cut, only the whip is heard"""
    if CLIPS_ONLY: return
    import extras as X, gx, timeline as TL
    if burn: X.broll_full(t0 - BURN, t0, os.path.join(HERE, "film_burn.mp4"))
    gx.snd(t0 - BURN, "handmade", "film burn: whip", name="card_whip", gain_db=2.0)
    X.card(t0, t1, "elements/card_serie.html", {"of": "ale AI-ului", "episode": f"episodul {episode}"}, surface="lib:light_paper_warm", vignette=0.62, name="series card", note=f"cardul seriei, episodul {episode}", sound=False)
    TL.WIN.setdefault("nocap", []).append([round(t0 - (BURN if burn else 0), 3), round(t1, 3)])
def word(t0, t1, text, **kw):
    if CLIPS_ONLY: return
    import looks as L; L.word(t0, t1, text, name=text.lower(), **kw)
def light(t, kind="auto"):
    if CLIPS_ONLY: return
    import looks as L; L.flash(t, kind)
def next_episode(t0, t1, n):
    """their approved „Side number”, up to t1"""
    if CLIPS_ONLY: return
    import config, extras as X, hf, legible
    m = hf.render(os.path.join(config.PROFILE_DIR, "elements/numar_lateral.html"), {"label": "episodul", "number": str(n)}, "elements"); t1 = min(t1, t0 + m["dur"])
    X.alpha_clip(t0, t1, m["mov"], "next episode", m["x"], m["y"], note=f"episodul {n}", pop=False); legible.note("next episode", 999, t0, t0 + 99, tuple(m["solid"]))


PEN, KEYS, _voice = 28, 36, {}                     # LU under the voice: what is written, underlined, crossed out, circled, or put down with handwriting on it; the keyboard (its clicks are sharper)
def fit(t0, t1, name, note, take=1, peak=None, under=None, best=False, library_=False):
    """a sound exactly as long as the movement it goes with (t0-t1), with soft ends: fit(t, t + 0.3, "marker_line", "underlined"). Writing is barely heard (rule quiet-writing): `under` LU below
    the voice. Any other effect: peak = dB against the voice's typical peak. best: the fullest part of the recording (a slide, a whoosh), else from its beginning (a pen that touches the paper);
    library_: a sound of engine/library.yaml ("typing", "whoosh_4"), else one of sfx/handmade"""
    if CLIPS_ONLY: return
    import config, gx, library, pyloudnorm, soundfile as sf
    SR = 48000; M = pyloudnorm.Meter(SR); d = t1 - t0; n = int(round(d * SR)); under = under if under is not None else KEYS if name == "typing" else PEN
    if not _voice:
        v, _ = sf.read(os.path.join(PROJECT, "stems", "voice.wav"), dtype="float64"); w = np.abs(v).max(1); w = w[:len(w) // 480 * 480].reshape(-1, 480).max(1); _voice.update(lufs=M.integrated_loudness(v), peak=float(np.percentile(w[w > 10 ** (-30 / 20)], 95)))      # the same typical peak as engine/sfx.py
    if library_: x = library.sound(name)
    else: fn = f"handmade/{name}_{take:02d}.wav"; q = config.sfx_path(fn); x = sf.read(q if os.path.exists(q) else os.path.join(ROOT, "profiles", "_template", "sfx", fn), dtype="float64", always_2d=True)[0]
    if x is None: return                                                                                             # a sound of the library that is not on this computer
    x = np.repeat(x, 2, 1) if x.shape[1] == 1 else x; a = 0
    if best and len(x) > n: e = np.cumsum(np.r_[0, (x ** 2).sum(1)]); a = int(np.argmax(e[n:] - e[:-n]))
    x = x[a:a + n].copy(); n = len(x); i, o = int((0.03 if a else 0.004) * SR), int(min(0.08, 0.35 * d) * SR); x[:i] *= np.linspace(0, 1, i)[:, None]; x[-o:] *= (np.cos(np.linspace(0, np.pi / 2, o)) ** 2)[:, None]
    if peak is not None: x *= _voice["peak"] * 10 ** (peak / 20) / np.abs(x).max()
    else:
        k = np.pad(x, ((9600, 9600), (0, 0)))
        for f_ in M._filters.values(): k = f_.apply_filter(k)
        e = np.cumsum(np.r_[0, (k ** 2).sum(1)]); x *= 10 ** ((_voice["lufs"] - under - (-0.691 + 10 * np.log10((e[9600:] - e[:-9600]).max() / 9600))) / 20)      # the loudest 200 ms, as the ear weighs it
    D = os.path.join(PROJECT, "raw", "sounds"); os.makedirs(D, exist_ok=True); out = os.path.join(D, f"{name}_{hashlib.md5(x.tobytes()).hexdigest()[:8]}.wav"); sf.write(out, x.astype(np.float32), SR, subtype="FLOAT")
    gx.snd(t0, "broll", note, name=name, file=out, d=round(n / SR, 4), drawn=round(d, 4), gain_db=0.0, **({} if peak is not None else {"under": under}))                                   # "broll" = the engine plays a file as it is, at the level it has


def finish():
    if CLIPS_ONLY:                                # one sheet to look at: every clip at its end
        ims = []
        for p in PLAN:
            c = cv2.VideoCapture(os.path.join(OUT, p["name"] + ".mp4")); n = int(c.get(7)); fr = []
            for q in (0.12, 0.5, 0.95): c.set(1, int(n * q)); ok, x = c.read(); fr.append(cv2.resize(x, (300, 262)))
            r = np.hstack(fr); cv2.putText(r, f"{p['name']} {p['t0']:.2f}-{p['t1']:.2f}", (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 255, 255), 2); ims.append(r)
        while len(ims) % 2: ims.append(np.zeros_like(ims[0]))
        cv2.imwrite(os.path.join(OUT, "sheet.jpg"), np.vstack([np.hstack(ims[i:i + 2]) for i in range(0, len(ims), 2)]), [cv2.IMWRITE_JPEG_QUALITY, 88]); return
    with open(os.path.join(PROJECT, "work", "pictures.json"), "w", encoding="utf-8") as fh: json.dump([i for p in PLAN for i in p["items"]], fh, ensure_ascii=False, indent=1)   # for the check of the timeline
    import layers; layers.render()
