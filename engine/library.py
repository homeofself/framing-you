"""The library: backgrounds, hand-drawn marks and sounds (engine/library.yaml names them, library/ holds the files).

  ./fyem library                     what is there, and how much space it takes
  ./fyem library --add <folder>      make it from a kit folder: backgrounds (video), graphics (video with transparency), sounds. The kit
                                     is only read; small copies are written (4K backgrounds become 5 s at 1920x1080, a mark keeps the
                                     frames in which it is drawn, long recordings keep their fullest stretch)

Every id of the catalogue always works: without its file the editor draws or plays its own (`own`). Nothing here needs a project."""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2, yaml

ENGINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ENGINE)
SUB = {"backgrounds": "backgrounds", "marks": "graphics", "sounds": "sounds"}
EXT = {"backgrounds": ".mp4", "marks": ".mp4", "sounds": ".flac"}
SECONDS, FPS, SR = 5.0, 25, 48000
_t = {}


def folder(): return os.environ.get("FYEM_LIBRARY") or os.path.join(ROOT, "library")
def table():
    if "t" not in _t:
        with open(os.path.join(ENGINE, "library.yaml"), encoding="utf-8") as fh: _t["t"] = yaml.safe_load(fh)
    return _t["t"]
def ids(what): return [i["id"] for i in table()[what]]
def item(what, id):
    for i in table()[what]:
        if i["id"] == id: return i
    raise ValueError(f"no {what} {id!r} in the library: one of {', '.join(ids(what))}")
def path(what, id): return os.path.join(folder(), SUB[what], id + EXT[what])
def has(what, id): item(what, id); return os.path.isfile(path(what, id))
def light(id): return item("backgrounds", id)["tone"] == "light"
def theirs():
    """the backgrounds the creator approved, to be taken in turn: style graphics.backgrounds, only the dark or only the light ones when they said so (graphics.tone)"""
    import config
    bs = config.S("graphics.backgrounds", None) or ["dark_grid", "light_grid"]; tone = config.S("graphics.tone", "both")
    return [b for b in bs if tone not in ("dark", "light") or item("backgrounds", b)["tone"] == tone] or bs


# ---- reading ---------------------------------------------------------------------------------------------------------------
_open = {}
def background(id, i, w, h):
    """frame i of a background, w x h (float rgb): the 16:9 file turned on its side for 9:16, so that it fills the frame at full
    sharpness; None when the file is not here"""
    p = path("backgrounds", id)
    if not os.path.isfile(p): return None
    s = _open.get("bg")
    if not s or s["p"] != p:
        if s: s["cap"].release()
        cap = cv2.VideoCapture(p); s = _open["bg"] = dict(p=p, cap=cap, n=max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT))), at=0, last=None)
    i %= s["n"]
    if s["last"] is None or s["last"][0] != i:
        if s["at"] != i: s["cap"].set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, f = s["cap"].read(); s["at"] = i + 1
        if not ok:
            if s["last"] is None: return None
            f = s["last"][1]
        s["last"] = (i, f)
    f = s["last"][1]
    if h > w: f = cv2.rotate(f, cv2.ROTATE_90_CLOCKWISE)
    k = max(w / f.shape[1], h / f.shape[0])
    if abs(k - 1) > 1e-3 or f.shape[:2] != (h, w):
        f = cv2.resize(f, (max(w, round(f.shape[1] * k)), max(h, round(f.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
        y, x = (f.shape[0] - h) // 2, (f.shape[1] - w) // 2; f = f[y:y + h, x:x + w]
    return f[..., ::-1].astype(np.float32) / 255


_marks = {}
def mark(id):
    """(alpha [n, h, w] 0..1, colour [n, h, w, 3] or None for a one-colour mark), first frame almost empty, last one complete; None: not here"""
    if id not in _marks:
        p = path("marks", id); out = None
        if os.path.isfile(p):
            own = not item("marks", id)["ink"]; cap = cv2.VideoCapture(p); A, C = [], []
            while True:
                ok, f = cap.read()
                if not ok: break
                if own: h = f.shape[0] // 2; C.append(f[:h, :, ::-1]); A.append(f[h:, :, 1])
                else: A.append(f[..., 1])
            cap.release()
            lim = lambda a: np.clip((a.astype(np.float32) - 6) / 243, 0, 1)            # the codec's noise around black and white
            if A: out = (lim(np.stack(A)), np.stack(C).astype(np.float32) / 255 if own else None)
        _marks[id] = out
    return _marks[id]


def mark_frame(id, u, ink=(255, 255, 255)):
    """the mark drawn up to u (0..1) as a premultiplied float rgba sprite, in `ink` when it is a one-colour mark; None: not here or nothing yet"""
    m = mark(id)
    if m is None or u <= 0: return None
    A, C = m; j = min(len(A) - 1, int(round(min(1.0, u) * (len(A) - 1)))); a = A[j][..., None]
    rgb = C[j] if C is not None else np.broadcast_to(np.array(ink[:3], np.float32) / 255, (*a.shape[:2], 3))
    return np.concatenate([rgb * a, a], 2)


_mean = {}
def colour(id):
    """the mean colour of a background (r, g, b), to choose inks that can be read on it"""
    if id not in _mean: _mean[id] = tuple(float(v) for v in np.asarray(photo("backgrounds", id, 54, 96)).reshape(-1, 3).mean(0))
    return _mean[id]


def size():
    """bytes on this computer"""
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(folder()) for f in fs)


def photo(what, id, w=360, h=640, ink=(250, 247, 240)):
    """a still of an item for the onboarding page (PIL image)"""
    from PIL import Image
    if what == "backgrounds":
        import look_surfaces
        f = background(id, 20, 1080, 1920) if h > w else background(id, 20, 1920, 1080)
        if f is None: f = look_surfaces.own(item(what, id)["own"], 1080 if h > w else 1920, 1920 if h > w else 1080)
        return Image.fromarray((np.clip(f, 0, 1) * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS)
    s = mark_frame(id, 1.0, ink); bg = np.full((h, w, 3), 0.11, np.float32)
    if s is None: s = own_mark(item("marks", id)["kind"], 1.0, ink)
    k = min(0.8 * w / s.shape[1], 0.7 * h / s.shape[0]); s = cv2.resize(s, (max(2, int(s.shape[1] * k)), max(2, int(s.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR)
    y, x = (h - s.shape[0]) // 2, (w - s.shape[1]) // 2; d = bg[y:y + s.shape[0], x:x + s.shape[1]]; d *= 1 - s[..., 3:]; d += s[..., :3]
    return Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8))


def sheet(marks, bg, w=540, h=360, ink=(250, 247, 240)):
    """a few marks next to each other on a background, as one photo (the page's choice of marks)"""
    from PIL import Image
    im = np.asarray(photo("backgrounds", bg, w, h), np.float32) / 255; n = len(marks); cw = w / n
    for i, id in enumerate(marks):
        s = mark_frame(id, 1.0, ink); s = own_mark(item("marks", id)["kind"], 1.0, ink) if s is None else s
        k = min(0.8 * cw / s.shape[1], 0.62 * h / s.shape[0]); s = cv2.resize(s, (max(2, int(s.shape[1] * k)), max(2, int(s.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR)
        y, x = (h - s.shape[0]) // 2, int(cw * (i + 0.5) - s.shape[1] / 2); d = im[y:y + s.shape[0], x:x + s.shape[1]]; d *= 1 - s[..., 3:]; d += s[..., :3]
    return Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8))


def sound(name):
    """a sound as float samples (n, 2) at 48 kHz: the file, or the handmade stand-in when it is not here (None: it stays silent)"""
    import soundfile as sf
    p = path("sounds", name)
    if os.path.exists(p): return sf.read(p, dtype="float64", always_2d=True)[0]
    own = item("sounds", name).get("own")
    if not own: return None
    from handmade import sounds
    x = np.asarray(sounds.make(own, 0, 1), "float64"); x = x.reshape(len(x), -1); return np.repeat(x, 2, 1) if x.shape[1] == 1 else x


def zoom(d, other=None):
    """the zoom sound for a camera move of d seconds: its lens ticks go round as fast as the picture grows (slow, quick, slow: compose eases the
    same way), so the sound starts, peaks and stops with the move instead of being cut to length; other: a sound to use when the file is not here"""
    src = sound("zoom"); src = other if src is None else src
    if src is None:                                          # soft lens ticks
        n = int(0.4 * SR); src = np.zeros((n, 2)); r = np.random.default_rng(4)
        for i in range(5): j = int((0.02 + 0.08 * i) * SR); m = int(0.012 * SR); src[j:j + m] += 0.4 * (r.standard_normal(m) * np.exp(-np.arange(m) / (0.002 * SR)))[:, None]
    n = int(d * SR); u = np.arange(n) / max(1, n); v = 6 * u * (1 - u) / 1.5                       # the speed of the eased move, 0..1
    at = np.cumsum(0.45 + 0.75 * v); L = len(src); i = at.astype(int); fr = (at - i)[:, None]      # reading speed 0.45-1.2: slower ticks at both ends
    y = src[i % L] * (1 - fr) + src[(i + 1) % L] * fr; return y * (np.minimum(1, v * 1.6) ** 0.6)[:, None]


# ---- the editor's own marks, for a computer without the files ------------------------------------------------------------------
_own = {}
OWN = {"arrow": (560, 360), "circle": (640, 340), "highlight": (760, 90), "line": (900, 40), "cross": (300, 300), "tape": (420, 130), "spot": (400, 400)}
def own_mark(kind, u, ink=(255, 255, 255)):
    """the same kinds of mark drawn by the editor (engine/handmade), as a premultiplied sprite drawn up to u"""
    from handmade import marks as M
    w, h = OWN[kind]
    if kind in ("tape", "spot", "highlight"):                # flat shapes: wiped on from the left, or grown
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); r = np.random.default_rng(5)
        if kind == "spot": a = np.clip(min(w, h) / 2 * min(1, u) - np.hypot(xx - w / 2, yy - h / 2), 0, 1)
        else:
            rag = cv2.GaussianBlur(r.standard_normal((h, 1)).astype(np.float32), (1, 9), 0)[:, 0] * 14; a = (np.clip(xx - 14 - rag[:, None], 0, 1) * np.clip((w - 28) * min(1, u) + 14 + rag[::-1, None] - xx, 0, 1))
            a = a * np.clip(yy - 5 - 3 * np.sin(xx / 61), 0, 1) * np.clip(h - 6 - 3 * np.sin(xx / 47 + 1) - yy, 0, 1) * (0.92 if kind == "tape" else 0.9)
        col = (236, 230, 214) if kind == "tape" else ink; a = a[..., None].astype(np.float32); return np.concatenate([np.array(col[:3], np.float32) / 255 * a, a], 2)
    if kind not in _own:
        p = 30
        m = {"arrow": [M.arrow((p, h - p), (w - p, p), 3, "lib")], "circle": [M.circle(w / 2, h / 2, w / 2 - 40, h / 2 - 40, 3, "lib")],
             "line": [M.underline(p, w - p, h / 2, 3, "lib")], "cross": [M.cross(w / 2, h / 2, 200, 3, "lib")]}[kind]
        _own[kind] = M.strokes_of(m, "marker", width=10)
    st, end = _own[kind]; im = np.asarray(M.frame(st, int(round(min(1, u) * end * FPS)) + (3 if u >= 1 else 0), (w, h), tuple(ink[:3]), False), np.float32) / 255
    im = im.copy(); im[..., :3] *= im[..., 3:]; return im


# ---- making it from a kit folder ------------------------------------------------------------------------------------------------
def _key(name): return re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", os.path.splitext(name)[0])).strip().lower()


def _ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True, stdin=subprocess.DEVNULL)


def _add_background(src, dst, it):
    _ff("-ss", str(it.get("from", 0)), "-t", str(SECONDS + 1.5), "-i", src, "-an", "-map_metadata", "-1", "-vf", f"setpts=round(N/{FPS}/TB),scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080",
        "-r", str(FPS), "-frames:v", str(int(SECONDS * FPS)), "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-maxrate", "9M", "-bufsize", "18M", "-g", "25", "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst)


def _add_mark(src, dst, it):
    a, b = it["draw"]; n = b + 3; W = 1600
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", src], capture_output=True, text=True, check=True).stdout.strip().strip(",").split(",")
    H = int(round(W * int(r[1]) / int(r[0]) / 2)) * 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-frames:v", str(n), "-vf", f"scale={W}:{H}:flags=lanczos,format=rgba", "-f", "rawvideo", "-"], capture_output=True, check=True, stdin=subprocess.DEVNULL).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 4)[max(0, a - 1):]; al = f[..., 3]
    if al.max() < 20: raise ValueError(f"{os.path.basename(src)} has no transparency")
    ys, xs = np.where(al.max(0) > 12); y0, y1, x0, x1 = max(0, ys.min() - 6), min(H, ys.max() + 7), max(0, xs.min() - 6), min(W, xs.max() + 7)
    y1 -= (y1 - y0) % 2; x1 -= (x1 - x0) % 2; f = f[:, y0:y1, x0:x1]; al = f[..., 3:]
    if it["ink"]: out = np.repeat(al, 3, 3)
    else:
        m = f[-1][al[-1][..., 0] > 200][:, :3]; mean = m.mean(0) if len(m) else np.array([128, 128, 128])
        out = np.concatenate([np.where(al > 24, f[..., :3], mean.astype(np.uint8)), np.repeat(al, 3, 3)], 1)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{out.shape[2]}x{out.shape[1]}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst], stdin=subprocess.PIPE)
    p.stdin.write(out.tobytes()); p.stdin.close()
    if p.wait(): raise RuntimeError(f"ffmpeg could not write {dst}")


def _add_sound(src, dst, it):
    import soundfile as sf
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-ar", str(SR), "-ac", "2", "-f", "f32le", "-"], capture_output=True, check=True, stdin=subprocess.DEVNULL).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).copy(); m = np.abs(x).max(1); pk = float(m.max()) or 1.0
    if it.get("take") and len(x) > it["take"] * SR:                    # the fullest stretch of a long recording
        n = int(it["take"] * SR); c = np.cumsum(np.r_[0, x.mean(1).astype(np.float64) ** 2]); s = int(np.argmax(c[n:] - c[:-n])); x = x[s:s + n]; m = m[s:s + n]
    on = np.where(m > pk * 0.004)[0]; x = x[max(0, on[0] - int(0.004 * SR)):on[-1] + int(0.03 * SR)] / pk * 0.89          # no silence before it: a sound starts when it is placed
    if it["id"] != "zoom":
        k = min(len(x) // 4, int((0.12 if it.get("take") else 0.01) * SR)); x[-k:] *= np.linspace(1, 0, k)[:, None]
        if it.get("take"): k = int(0.01 * SR); x[:k] *= np.linspace(0, 1, k)[:, None]
    sf.write(dst, x, SR, subtype="PCM_16")


def add(src, only=None):
    """a kit folder -> library/ ; returns (made, missing, failed)"""
    files = {}
    for d, _, fs in os.walk(src):
        for f in sorted(fs):
            if not f.startswith("."): files.setdefault(_key(f), os.path.join(d, f))
    jobs, missing = [], []
    for what in SUB:
        os.makedirs(os.path.join(folder(), SUB[what]), exist_ok=True)
        for it in table()[what]:
            if only and it["id"] not in only: continue
            f = files.get(_key(it["file"] + ".x")); (jobs.append((what, it, f)) if f else missing.append(f"{what}: {it['file']}"))
    made, failed = [], []
    def one(j):
        what, it, f = j; dst = path(what, it["id"]); part = dst[:-len(EXT[what])] + ".part" + EXT[what]
        try:
            {"backgrounds": lambda: _add_background(f, part, it), "marks": lambda: _add_mark(f, part, it), "sounds": lambda: _add_sound(f, part, it)}[what]()
            os.replace(part, dst); made.append(it["id"])
        except Exception as e:
            failed.append(f"{it['file']}: {str(e)[:160]}")
            if os.path.exists(part): os.remove(part)
    with ThreadPoolExecutor(max(2, min(6, (os.cpu_count() or 4) // 2))) as ex: list(ex.map(one, jobs))
    return made, missing, failed


def main(add_from=None):
    if add_from:
        if not os.path.isdir(add_from): print(f"no such folder: {add_from}"); return 1
        print("making small copies of the kit (a few minutes; the kit itself is not changed) ...", flush=True)
        made, missing, failed = add(add_from); print(f"{len(made)} items added")
        if missing: print(f"not in that folder ({len(missing)}): " + ", ".join(missing[:12]) + (" ..." if len(missing) > 12 else ""))
        for f in failed: print("FAILED", f)
    for what in SUB:
        n = sum(has(what, i) for i in ids(what)); print(f"  {what:12s} {n} of {len(ids(what))} files here" + ("" if n == len(ids(what)) else "; the editor draws the rest itself" if what != "sounds" else "; its own sounds stand in for the rest"))
    print(f"  space        {size() / 1e6:.0f} MB in {folder()}")
    return 0
