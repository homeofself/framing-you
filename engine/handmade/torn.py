"""Torn paper edges (docs/HANDMADE_LIBRARY.md §4, "torn window" and "cut card"), from seeded noise along each side.

    import handmade as H
    im = H.torn.photo(Image.open("assets/screenshot.png"), seed, id="screenshot")     # RGBA: the picture on torn paper, a white rim, a shadow
    im.save("assets/screenshot_torn.png")      # then S.PHOTOS["shot"] = ("screenshot_torn.png", None); S.shot(...) (an RGBA keeps its shape)
    scrap = H.torn.scrap(640, 220, seed, id="title", color=(240, 234, 222))           # a torn piece of paper, for a title or a word
    m = H.torn.mask(w, h, seed)                                                        # the torn shape alone (float 0..1)"""
import math
import numpy as np, cv2
from PIL import Image
from . import core, textures

RIM = (247, 244, 236)


def profile(n, r, depth=10.0, rough=1.0):
    """offsets (px, >= 0) along a torn side of n px: a slow wander, a ragged middle scale and a fine zig-zag"""
    slow = (core.smooth_noise(n, 180, r, 2) + 1) / 2; mid = (core.smooth_noise(n, 22, r, 2) + 1) / 2; zz = r.random(n).astype(np.float32)
    zz = cv2.GaussianBlur(zz.reshape(1, -1), (0, 0), 1.0).ravel()
    return depth * (0.45 * slow + 0.4 * mid * rough + 0.25 * zz * rough)


def mask(w, h, seed=0, id="torn", sides="ltrb", depth=10.0, rough=1.0, ss=2):
    """float mask (h x w) of a rectangle whose `sides` (l, t, r, b) are torn inwards by up to `depth` px"""
    r = core.rng(seed, "torn", id); W, H = w * ss, h * ss; d = depth * ss
    off = {s: (profile(H if s in "lr" else W, r, d, rough) if s in sides else np.zeros(H if s in "lr" else W, np.float32)) for s in "ltrb"}
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); yi, xi = yy.astype(int), xx.astype(int)
    m = (xx >= off["l"][yi]) & (xx <= W - 1 - off["r"][yi]) & (yy >= off["t"][xi]) & (yy <= H - 1 - off["b"][xi])
    return cv2.resize(m.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)


def _shadow(a, blur=10, op=0.45, dy=6):
    s = cv2.GaussianBlur(a, (0, 0), blur) * op; return np.roll(s, dy, 0)


def _rgba(rgb, a, s=None):
    """RGBA PIL image: colour rgb with alpha a, over a black shadow s"""
    s = np.zeros_like(a) if s is None else s; A = a + s * (1 - a)
    col = rgb * (a / np.maximum(A, 1e-4))[..., None]
    return Image.fromarray(np.concatenate([col, A[..., None] * 255], 2).clip(0, 255).astype(np.uint8), "RGBA")


def photo(img, seed=0, id="photo", rim=14, depth=12.0, rotate=None, shadow=True, max_side=None):
    """a picture on a torn piece of paper: the picture's own edge torn, a thin white paper rim with fibres around it (its edge torn too),
    rotated ±3° and with a soft shadow. Returns an RGBA PIL image with room for the shadow."""
    im = img.convert("RGB") if not isinstance(img, np.ndarray) else Image.fromarray(img[..., :3])
    if max_side and max(im.size) > max_side: im.thumbnail((max_side, max_side), Image.LANCZOS)
    w, h = im.size; r = core.rng(seed, "photo", id); pad = rim + int(depth) + 30
    W, H = w + 2 * pad, h + 2 * pad
    pic = np.zeros((H, W), np.float32); pic[pad:pad + h, pad:pad + w] = mask(w, h, seed, f"{id}:pic", "ltrb", depth * 0.6)
    paperm = np.zeros((H, W), np.float32); pw, ph = w + 2 * rim, h + 2 * rim
    paperm[pad - rim:pad - rim + ph, pad - rim:pad - rim + pw] = mask(pw, ph, seed, f"{id}:rim", "ltrb", depth, 1.3)
    fib = textures.paper("card", W, H, seed, RIM).astype(np.float32)
    rgb = fib.copy(); rgb[pad:pad + h, pad:pad + w] = np.asarray(im, np.float32) * pic[pad:pad + h, pad:pad + w, None] + fib[pad:pad + h, pad:pad + w] * (1 - pic[pad:pad + h, pad:pad + w, None])
    a = np.maximum(paperm, pic); res = _rgba(rgb, a, _shadow(a) if shadow else None)
    ang = rotate if rotate is not None else float(r.uniform(-3, 3))
    return res.rotate(ang, resample=Image.BICUBIC, expand=True) if abs(ang) > 0.01 else res


def scrap(w, h, seed=0, id="scrap", color=(240, 234, 222), kind="card", depth=9.0, sides="ltrb", shadow=True):
    """a torn piece of paper (RGBA PIL image), e.g. under a title or a single cut-out word"""
    pad = int(depth) + 24; W, H = w + 2 * pad, h + 2 * pad
    m = np.zeros((H, W), np.float32); m[pad:pad + h, pad:pad + w] = mask(w, h, seed, id, sides, depth, 1.2)
    rgb = textures.paper(kind, W, H, core.crc(f"{seed}|{id}"), color).astype(np.float32)
    return _rgba(rgb, m, _shadow(m, 8, 0.35, 5) if shadow else None)


def edge_line(n, seed=0, id="edge", depth=24.0):
    """one torn edge as offsets (px) along n px: the leading edge of the tear transition"""
    return profile(n, core.rng(seed, "edge", id), depth, 1.4)
