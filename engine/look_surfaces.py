"""The surfaces the looks are drawn on: above the speaker (the picture moves down, the surface ends just behind their head) or, rarely,
over the whole frame. X.background / compose.py ask for them as bg="look:<name>"; "look:lib:<id>" = a background of the library
(library.py), or the editor's own version of it (own) on a computer without the file. Every frame k always gives the same picture."""
import numpy as np, cv2
import config

W, H, FPS = config.W, config.H, config.FPS
LIGHT = {"paper", "archive", "white", "dawn"}              # dark captions over these when they fill the frame
HORIZON = 0.62                                              # of the frame height, when the drawn world fills it
_c = {}


def names(): return ("room", "paper", "archive", "black", "white", "dawn")


def _seed():
    from handmade import motion
    return motion.settings()["client"]


def _sheet(kind, base, fold=False):
    from handmade import textures
    return textures.paper(kind, W, H, _seed(), base, False, fold).astype(np.float32) / 255


def _lines(im, step, ink, alpha, angle=0.0, bold=0):
    """a printed grid: thin lines every `step` px, a stronger one every `bold` lines"""
    h, w = im.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); a = np.radians(angle); u, v = xx * np.cos(a) + yy * np.sin(a), yy * np.cos(a) - xx * np.sin(a); g = np.zeros((h, w), np.float32)
    for c in (u, v):
        d = np.abs((c + step / 2) % step - step / 2); g = np.maximum(g, np.clip(1.5 - d, 0, 1))
        if bold: d = np.abs((c + step * bold / 2) % (step * bold) - step * bold / 2); g = np.maximum(g, 1.6 * np.clip(2.2 - d, 0, 1))
    g = cv2.GaussianBlur(g, (0, 0), 0.7)[..., None] * alpha; return im * (1 - np.clip(g, 0, 1)) + np.array(ink, np.float32) / 255 * np.clip(g, 0, 1)


def _folds(base, seed, amount):
    """a crumpled sheet: flat facets that catch the light differently, with soft creases between them"""
    r = np.random.default_rng(seed); h, w = H // 4, W // 4; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); f = np.zeros((h, w), np.float32)
    warp = lambda: cv2.resize(r.standard_normal((14, 9)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * 0.045 * w
    xx, yy = xx + warp(), yy + warp()
    for n in (14, 60, 150):
        p = r.uniform(-0.1, 1.1, (n, 2)) * (w, h); t = r.uniform(-1, 1, (n, 2)); o = r.uniform(-0.4, 0.4, n); d = np.stack([np.hypot(xx - x, yy - y) for x, y in p]); i = np.argmin(d, 0)
        f += (t[i, 0] * (xx - p[i, 0]) + t[i, 1] * (yy - p[i, 1])) / (0.6 * w) + o[i]
    f = cv2.resize(cv2.GaussianBlur(f, (0, 0), 1.6), (W, H), interpolation=cv2.INTER_CUBIC); return base * (1 + amount * np.clip(f, -1.4, 1.4))[..., None]


def own(name, w=W, h=H):
    """the editor's own version of a library background, w x h (float rgb); it needs no file"""
    if ("own", name) not in _c:
        def sheet(kind, base):
            from handmade import textures
            return textures.paper(kind, W, H, 11, base).astype(np.float32) / 255
        dark, white = (15, 15, 16), (238, 236, 230)
        _c["own", name] = np.clip({"grid_dark": lambda: _lines(sheet("card", dark), 60, (214, 210, 200), 0.16), "grid_light": lambda: _lines(sheet("card", white), 60, (120, 130, 140), 0.30),
                           "folds_dark": lambda: _folds(sheet("card", (30, 30, 31)), 5, 0.45), "folds_light": lambda: _folds(sheet("card", (232, 231, 228)), 5, 0.07),
                           "blueprint": lambda: _lines(sheet("card", (34, 86, 112)), 54, (190, 220, 228), 0.42, 12, 5), "mat": lambda: _lines(sheet("card", (22, 82, 66)), 54, (150, 205, 160), 0.42, 12, 5),
                           "cardboard": lambda: sheet("kraft", (214, 156, 100)), "black": lambda: sheet("card", (12, 12, 12)), "paper": lambda: sheet("card", (234, 231, 224))}[name](), 0, 1).astype(np.float32)
    f = _c["own", name]; return f if (h, w) == (H, W) else cv2.resize(f if (h > w) == (H > W) else cv2.rotate(f, cv2.ROTATE_90_CLOCKWISE), (w, h), interpolation=cv2.INTER_AREA)


def dawn_sky(h=H):
    """a warm sky: pale at the top, amber near the horizon (column of rgb)"""
    y = np.linspace(0, 1, h)[:, None]; a, b, c = (np.array(x, np.float32) / 255 for x in ((246, 232, 205), (240, 201, 146), (224, 150, 92)))
    return np.where(y < 0.6, a + (b - a) * (y / 0.6), b + (c - b) * ((y - 0.6) / 0.4)).astype(np.float32)


def _make(name, w):
    if name == "paper": return _sheet("card", (237, 230, 214), True)
    if name == "archive":                                    # an old album page: browner towards the edges, a few stains
        p = _sheet("card", (222, 201, 164)); r = np.random.default_rng(_seed() + 5); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.hypot((xx - W / 2) / (0.62 * W), (yy - H / 2) / (0.62 * H)); p = p * (1 - 0.20 * np.clip(d - 0.45, 0, 1) ** 1.5)[..., None]
        for _ in range(4):
            cx, cy, rr = r.uniform(0, W), r.uniform(0, H), r.uniform(60, 190); q = np.hypot(xx - cx, yy - cy) / rr
            p = p * (1 - (0.035 * np.exp(-((q - 1) / 0.05) ** 2) + 0.02 * (q < 1)))[..., None]
        return p
    if name == "black":
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); g = np.exp(-(((xx - W / 2) / (0.7 * W)) ** 2 + ((yy - 0.25 * H) / (0.4 * H)) ** 2))
        return np.repeat((0.022 + 0.022 * g)[..., None], 3, 2)
    if name == "white":
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]; return np.repeat(np.repeat(0.985 - 0.035 * yy, W, 1), 3, 2)
    sky_h = int(w.get("horizon") or HORIZON * H); out = np.zeros((H, W, 3), np.float32); out[:] = np.array((58, 38, 27), np.float32) / 255
    out[:sky_h + 40] = dawn_sky(sky_h + 40)[:, None, :]      # `dawn`: the sun stands behind the speaker's head, or on the horizon
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); cx, cy, R = w.get("sun_x", W * 0.66), w.get("sun_y", sky_h - 150), w.get("sun_r", 120)
    d = np.hypot(xx - cx, yy - cy); glow = np.exp(-((d / (R * 3.2)) ** 2))[..., None]; sky = (yy < sky_h + 40)[..., None]
    out = np.where(sky, out + (1 - out) * glow * 0.55 * np.array((1, 0.86, 0.6), np.float32), out); disc = np.clip(R - d + 0.5, 0, 1)[..., None] * sky
    out = out * (1 - disc) + np.array((255, 246, 222), np.float32) / 255 * disc
    hill = sky_h + 26 * np.sin((xx[0] / W + 0.12) * np.pi) * -1 + 10; m = np.clip(yy - hill[None, :] + 0.5, 0, 1)[..., None]
    earth = np.array((70, 45, 31), np.float32) / 255 * (1 - 0.35 * np.clip((yy - sky_h) / (0.4 * H), 0, 1))[..., None]
    out = out * (1 - m) + earth * m; r = np.random.default_rng(_seed() + 9); u8 = (np.clip(out, 0, 1) * 255).astype(np.uint8)
    for _ in range(1500 * W // 1080):                        # grass: short strokes, thicker and longer nearer to us
        x = r.uniform(0, W); y = hill[int(x)] + r.uniform(0, 1) ** 1.6 * (H - sky_h); L = 7 + 26 * (y - sky_h) / max(1, H - sky_h); c = r.choice([(96, 64, 42), (45, 29, 21), (120, 82, 50)])
        cv2.line(u8, (int(x), int(y)), (int(x + r.uniform(-0.3, 0.3) * L), int(y - L)), tuple(int(v) for v in c), 1 + int(L > 22), cv2.LINE_AA)
    return u8.astype(np.float32) / 255


def frame(name, k, w):
    """the surface at frame k, with darker edges that close in during the first second when the window asks for them (w["vignette"], X.card)"""
    b = _frame(name, k, w); v = float(w.get("vignette") or 0)
    if v <= 0: return b
    tone = ("tone", name, round(w.get("t0", 0) * FPS))
    if tone not in _c: _c[tone] = _frame(name, tone[2], w)[::8, ::8].mean((0, 1))
    b = b * (_c[tone] / np.maximum(b[::8, ::8].mean((0, 1)), 1e-3)).astype(np.float32)      # filmed paper changes its tint from frame to frame: here only its texture moves
    if "vignette" not in _c:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); d = np.hypot((xx - W / 2) / (0.62 * W), (yy - 0.47 * H) / (0.60 * H)); _c["vignette"] = np.clip(d - 0.5, 0, 1)[..., None] ** 1.4
    u = min(1.0, max(0.0, (k - round(w.get("t0", 0) * FPS)) / (1.2 * FPS))); u = u * u * (3 - 2 * u); return np.clip(b * 1.08 * (1 - v * (0.45 + 0.55 * u) * _c["vignette"]), 0, 1)


def _frame(name, k, w):
    """the surface at frame k (float rgb), with a little life: light flicker and grain on held frames for paper, none on white"""
    if name.startswith("lib:"):
        import library
        f = library.background(name[4:], max(0, k - int(round(w.get("t0", 0) * FPS))), W, H)
        if f is not None: return f
        b = own(library.item("backgrounds", name[4:])["own"]); h = k // 3; g = cv2.resize(np.random.default_rng(7000 + h).standard_normal((H // 2, W // 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        return np.clip(b * (1 + 0.006 * np.sin(h * 1.7)) + g * 0.010, 0, 1)
    key = (name, w.get("horizon"), w.get("sun_x"), w.get("sun_y"))
    if key not in _c:
        if len(_c) > 3: _c.clear()
        _c[key] = _make(name, w).astype(np.float32)
    b = _c[key]
    if name == "white": return b
    h = k // 3; r = np.random.default_rng(7000 + h); g = cv2.resize(r.standard_normal((H // 2, W // 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    return np.clip(b * (1 + 0.006 * np.sin(h * 1.7)) + g * (0.010 if name == "black" else 0.012), 0, 1)


def edge(w, cut):
    """how much of the surface is there, per pixel (H x W x 1): torn along the bottom for paper, a straight sheet for the page, melting into the room for the others"""
    cut = int(cut); kind = w.get("edge", "fade")
    if cut <= 0: return np.zeros((H, 1, 1), np.float32)
    if cut >= H: return np.ones((H, 1, 1), np.float32)
    if kind == "torn":
        if "tear" not in _c:
            from handmade import torn
            _c["tear"] = np.asarray(torn.edge_line(W, _seed(), "look", 26.0), np.float32)
        return np.clip(cut - _c["tear"][None, :] - np.arange(H, dtype=np.float32)[:, None] + 0.5, 0, 1)[..., None]
    n = 2 if kind == "sheet" else int(w.get("fade", 150)); y = np.arange(H, dtype=np.float32)[:, None, None]; u = np.clip((cut + n * 0.5 - y) / n, 0, 1); return u * u * (3 - 2 * u)


def room(F, Az, sh):
    """their own room continued upwards: the wall mirrored over the empty rows, softer and softer towards the top (the speaker left out)"""
    n = min(sh, H - sh); a = F[sh:sh + n][::-1]; m = np.where(Az[sh:sh + n][::-1] < 0.1, 1.0, 0.0).astype(np.float32).reshape(n, W, 1)
    if n < sh: a = np.concatenate([np.repeat(a[:1], sh - n, 0), a]); m = np.concatenate([np.repeat(m[:1], sh - n, 0), m])
    def soft(sg):                                    # at a quarter of the size: the blur hides it, and it is quick
        q = lambda x: cv2.GaussianBlur(cv2.copyMakeBorder(cv2.resize(x, (W // 4, max(2, sh // 4)), interpolation=cv2.INTER_AREA), 40, 40, 0, 0, cv2.BORDER_REPLICATE), (0, 0), sg / 4)[40:-40]
        p, w = q(a * m), q(m[..., 0]); return cv2.resize(p / np.maximum(w, 0.02)[..., None], (W, sh), interpolation=cv2.INTER_LINEAR), np.clip(w, 0, 1)
    near, far = soft(10)[0], soft(56)[0]; u = np.linspace(1, 0, sh, dtype=np.float32)[:, None, None]; k = np.clip(u * 2.2, 0, 1); k = k * k * (3 - 2 * k)
    r = np.random.default_rng(3).standard_normal((sh, W, 1)).astype(np.float32) * 0.006; out = F.copy(); up = near * (1 - k) + far * k
    e = np.clip(u * sh / 90, 0, 1); e = e * e * (3 - 2 * e); out[:sh] = (a * (1 - e) + up * e if n == sh else up) * (1 - 0.06 * u) + r; return np.clip(out, 0, 1)

