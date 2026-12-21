"""Where the graphics go.

9:16: photos, clips and doodles use the band above the head (shots_lib / gx coordinates as they are).

16:9 (native landscape: the speaker can be anywhere, centred, on a third, close or wide): for the time a graphic is on
screen, the speaker's head-and-shoulders extent is measured on their cutout (matte) or, before the matte exists, estimated
from the face boxes. Three free areas are then possible:
  left of the speaker · right of the speaker · above the head (when there is headroom),
each inside the frame margin (photos.side_margin) and above the subtitle zone. The element (with its own aspect ratio) goes in
the area where it can be the biggest, centred there. When no area is big enough (a tight close-up filling the frame), it
goes on the roomier side and may tuck behind the head; the cutout keeps the speaker in front."""
import json, os
import numpy as np
import config
import timeline as TL

_F = None
def _faces():
    global _F
    if _F is None: _F = json.load(open("faces.json"))
    return _F

def face_at(k):
    k = min(max(k, 0), TL.N - 1); r = TL.run_at(k); return _faces()[r["id"]][k - r["f0"]]

_M = {}
def _matte(rid):
    if rid not in _M:
        p = f"matte/{rid}_alpha.npy"; _M[rid] = np.load(p, mmap_mode="r") if os.path.exists(p) else None
    return _M[rid]

def speaker_box(t0, t1):
    """(x0, y0, x1) of the speaker's head and shoulders between t0 and t1 (5th/95th percentiles over the frames)"""
    xs0, ys0, xs1 = [], [], []
    reach = config.S("photos.side_gap")
    for k in range(TL.f(t0), max(TL.f(t0) + 1, TL.f(t1)), 3):
        k = min(k, TL.N - 1); r = TL.run_at(k); fx, fy, fw, fh = face_at(k)[:4]; A = _matte(r["id"]); sy = TL.shift(k)
        if A is not None:                             # the cutout, from the top of the head down to the shoulders
            rows = slice(max(0, int(fy - 0.6 * fh)), min(config.H, int(fy + 1.9 * fh)))
            cols = np.where((A[k - r["f0"], rows] > 128).sum(0) >= 4)[0]
            top = np.where((A[k - r["f0"], :int(fy + fh)] > 128).sum(1) >= 4)[0]
            if len(cols):
                xs0.append(cols[0]); xs1.append(cols[-1]); ys0.append((top[0] if len(top) else fy - 0.35 * fh) + sy); continue
        xs0.append(fx - reach * fw); xs1.append(fx + (1 + reach) * fw); ys0.append(fy - 0.35 * fh + sy)
    return float(np.percentile(xs0, 5)), float(np.percentile(ys0, 5)), float(np.percentile(xs1, 95))

def areas(t0, t1):
    """the free areas [(name, x0, y0, x1, y1)] between t0 and t1"""
    M = config.S("photos.side_margin"); gap = 30
    bottom = config.H - config.S("captions.bottom_margin") - 110        # keep the subtitle line free
    px0, py0, px1 = speaker_box(t0, t1)
    return [("left", M, M, px0 - gap, bottom), ("right", px1 + gap, M, config.W - M, bottom), ("top", M, M, config.W - M, py0 - gap)]

def place(t0, t1, w, h, max_w=None, max_h=None):
    """the box (x, y, bw, bh) for an element of w x h (its aspect is kept) between t0 and t1: as big as the free area allows,
    capped at max_w / max_h, centred in that area"""
    max_w = max_w or config.S("photos.max_width"); max_h = max_h or config.S("photos.max_height"); a = w / h
    best = None
    for name, x0, y0, x1, y1 in areas(t0, t1):
        aw, ah = x1 - x0, y1 - y0
        if aw < 60 or ah < 60: continue
        bw = min(aw, ah * a, max_w, max_h * a); bh = bw / a
        if best is None or bw * bh > best[0]: best = (bw * bh, name, x0, y0, x1, y1, bw, bh)
    if best is None or best[6] < min(0.22 * config.W, max_w):   # a tight shot: the roomier side, tucking behind the head
        px0, _, px1 = speaker_box(t0, t1); M = config.S("photos.side_margin")
        left = px0 > config.W - px1; cx = (M + (px0 + px1) / 2) / 2 if left else ((px0 + px1) / 2 + config.W - M) / 2
        bw = min(max_w, max_h * a, 0.4 * config.W); bh = bw / a
        return int(cx - bw / 2), int(config.S("photos.center_y") - bh / 2), int(bw), int(bh)
    _, name, x0, y0, x1, y1, bw, bh = best
    return int((x0 + x1) / 2 - bw / 2), int((y0 + y1) / 2 - bh / 2), int(bw), int(bh)

def centre_in(t0, t1, w, h, max_w=None, max_h=None):
    """top-left corner for an element already sized w x h, centred in the box place() gives an element of that aspect"""
    x, y, bw, bh = place(t0, t1, w, h, max_w, max_h)
    return int(x + (bw - w) / 2), int(y + (bh - h) / 2)
