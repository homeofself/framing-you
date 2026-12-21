"""Paper-tear and shutter transitions (docs/HANDMADE_LIBRARY.md §6), as transparent clips laid over a cut: the clip covers the frame
fully on its middle frame, so the cut happens under it. Most cuts need no transition; the creator's cuts are never moved for one.

    import handmade as H
    H.transitions.tear("tear.mov", "9:16", seed)          # 8 frames: a sheet of paper sweeps across, torn edge first, with a white rim
    H.transitions.shutter("shutter.mov", "9:16", seed)    # 10 frames: 4 bars close and open, on held frames
    # in edit.py: X.alpha_clip(cut - 4 / 25, cut + 4 / 25, path, "tear", 0, 0, pop=False, front=True)
    # (front=True: the transition passes over the speaker too; the head check reports those frames, which is expected)"""
import numpy as np, cv2
from . import core, textures, torn

RIM = np.array(torn.RIM, np.float32)


# Default: a simple cut. Recommend simple cuts; a tear or a shutter only when the creator asks, or for a real change of subject.
def tear_frames(fmt="9:16", seed=0, frames=8, kind="card", dark=False, base=None, direction="right"):
    """RGBA frames: a torn-edged sheet enters from one side, covers the frame on the middle frame, and leaves on the other side"""
    w, h = core.SIZES[fmt] if isinstance(fmt, str) else fmt; frames = max(6, min(10, int(frames)))
    sheet = textures.paper(kind, w, h, seed, base, dark).astype(np.float32)
    lead = torn.edge_line(h, seed, "lead", 44 * w / 1080); trail = torn.edge_line(h, seed, "trail", 44 * w / 1080); px = w / 1080
    xx = np.arange(w, dtype=np.float32)[None, :]; mid = frames // 2; span = w + 120 * w / 1080; out = []
    for i in range(frames):
        if i <= mid: front_x, back_x = (i / mid) * span - 60 * px, -1e9                       # coming in: the leading edge sweeps across
        else: front_x, back_x = 1e9, ((i - mid) / (frames - mid)) * span - 60 * px            # going out: the trailing edge sweeps across
        fx = front_x - lead[:, None]; bx = back_x + trail[:, None]
        a = np.clip(fx - xx + 0.5, 0, 1) * np.clip(xx - bx + 0.5, 0, 1)
        rim = (np.clip(fx + 7 * w / 1080 - xx, 0, 1) - np.clip(fx - xx, 0, 1)) + (np.clip(xx - bx + 7 * w / 1080, 0, 1) - np.clip(xx - bx, 0, 1))
        rim = np.clip(rim, 0, 1) * (1 - a); paper_a = np.clip(a + rim, 0, 1)
        sh = (np.clip((fx + 7 * px + 16 * px - xx) / (16 * px), 0, 1) * np.clip(xx - bx + 0.5, 0, 1) + np.clip((xx - bx + 7 * px + 16 * px) / (16 * px), 0, 1) * np.clip(fx - xx + 0.5, 0, 1))
        sh = np.clip(sh, 0, 1) * 0.28 * (1 - paper_a)                                  # a soft shadow just beyond the torn rim
        al = paper_a + sh
        rgb = (sheet * a[..., None] + RIM * rim[..., None]) / np.maximum(al, 1e-4)[..., None]
        fr = np.concatenate([rgb, al[..., None] * 255], 2).clip(0, 255).astype(np.uint8)
        out.append(fr[:, ::-1] if direction == "left" else fr)
    return out


def shutter_frames(fmt="9:16", seed=0, frames=10, bars=4, color=(24, 22, 20), step=2):
    """RGBA frames: `bars` horizontal bars close from alternate sides, hold one frame closed, and open, moving on held frames"""
    w, h = core.SIZES[fmt] if isinstance(fmt, str) else fmt; frames = max(8, min(12, int(frames))); bars = max(2, min(6, int(bars)))
    r = core.rng(seed, "shutter"); bh = h / bars; delay = r.uniform(0, 0.25, bars); mid = frames // 2; out = []
    for i in range(frames):
        ih = i - i % step if i != mid else i                                   # held frames, but always shut on the middle frame
        u = 1.0 if ih == mid else (ih / mid if ih < mid else 1 - (ih - mid) / (frames - mid))
        a = np.zeros((h, w), np.float32)
        for b in range(bars):
            ub = float(np.clip((u - delay[b] * (1 - u)) * 1.0, 0, 1)) if ih != mid else 1.0
            x = int(round(ub * w)); y0, y1 = int(round(b * bh)), int(round((b + 1) * bh))
            if b % 2 == 0: a[y0:y1, :x] = 1
            else: a[y0:y1, w - x:] = 1
        fr = np.zeros((h, w, 4), np.uint8); fr[..., :3] = color; fr[..., 3] = (a * 255).astype(np.uint8); out.append(fr)
    return out


def _write(path, frs):
    h, w = frs[0].shape[:2]; wr = core.Writer(path, w, h, "alpha")
    for f in frs: wr.write(f)
    return wr.close()


def tear(path, fmt="9:16", seed=0, frames=8, **kw): return _write(path, tear_frames(fmt, seed, frames, **kw))
def shutter(path, fmt="9:16", seed=0, frames=10, **kw): return _write(path, shutter_frames(fmt, seed, frames, **kw))
