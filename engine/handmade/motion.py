"""The handmade motion layer (docs/PLAN_V4.md §8): graphics move on held frames, with a small seeded jitter, while the footage stays at
full frame rate. Style block (absent = off, so a profile without it renders exactly as before):

    handmade:
      strength: 0          # 0 off · 1 barely · 2 clear · 3 strong (scales the jitter and the boil)
      step_frames: 3       # graphics hold each position this many frames (3 at 25 fps ≈ 8 drawings a second)
      jitter: {pos_px: 3, rot_deg: 2, scale_pct: 1.5}   # the amounts at strength 2; strength 1 halves them, 3 is 1.5x
      applies_to: [titles, marks, cards]
      seed: null           # null = crc32 of the profile name

The engine calls this module from two hooks, both off unless strength > 0:
  - gx.py (marks: doodles, library marks, hand lettering): every scene boils every `step_frames` frames, its wobble scaled by the
    strength, the draw-on and the fades advance on held frames, at an uneven pen speed;
  - layers.py (titles = X.title, cards = photos, B-roll cards, mockups): each element jumps to a new seeded position / tilt / scale
    every `step_frames` frames, sits slightly off-axis, and is placed with a 2-step overshoot. A title's own fade also advances on held
    frames; the picture inside a B-roll card keeps playing at full rate.
Jitter is seeded per element (crc32 of its id, see element_id), so a re-render gives the same frames."""
import math
import numpy as np
from PIL import Image
from . import core

DEFAULTS = {"strength": 0, "step_frames": 3, "jitter": {"pos_px": 3.0, "rot_deg": 2.0, "scale_pct": 1.5},
            "applies_to": ["titles", "marks", "cards"], "seed": None}
KINDS = ("titles", "marks", "cards")
_ST = None


def settings(block=None):
    """the handmade settings: `block` (a dict, e.g. from a test) or the project's style (config.S('handmade')) over the defaults"""
    global _ST
    from_project = block is None
    if from_project and _ST is not None: return _ST
    prof = None
    if from_project:
        try:
            import config
            block = config.S("handmade", {}) or {}; prof = config.PROFILE_DIR
        except Exception: block = {}
    st = dict(DEFAULTS); st.update({k: v for k, v in block.items() if k != "jitter"})
    st["jitter"] = dict(DEFAULTS["jitter"], **(block.get("jitter") or {}))
    st["strength"] = max(0, min(3, int(st.get("strength") or 0))); st["step_frames"] = max(1, int(st.get("step_frames") or 3))
    st["client"] = core.client_seed(prof, st.get("seed"))
    if from_project: _ST = st
    return st


def reset():
    global _ST; _ST = None


def on(kind, st=None):
    st = st or settings(); return st["strength"] > 0 and kind in st["applies_to"]


def amount(st=None):
    """how much of the configured jitter is used: strength / 2 (0.5, 1, 1.5)"""
    return (st or settings())["strength"] / 2.0


def wobble(st=None):
    """the multiplier of a gx stroke's boil wobble: strength 1 = the old boil=1 look, 2 = 1.5x, 3 = 2x"""
    return 0.5 + 0.5 * (st or settings())["strength"]


def held(k, st=None):
    """the frame whose drawing is shown at frame k (graphics change only every step_frames frames)"""
    s = (st or settings())["step_frames"]; return k - k % s


def variant(k, st=None):
    """the boil drawing (1..3) shown at frame k"""
    return 1 + (k // (st or settings())["step_frames"]) % 3


def pen(u, seed=0):
    """draw-on progress at an uneven pen speed: slow start, fast middle, slow end, plus a little seeded noise (never a perfect ease)"""
    u = min(1.0, max(0.0, u))
    if u in (0.0, 1.0): return u
    base = 0.72 * (u * u * (3 - 2 * u)) + 0.28 * u
    ph = (seed % 997) / 997 * 2 * math.pi
    return min(1.0, max(0.0, base + 0.035 * math.sin(2 * math.pi * 2.3 * u + ph) * u * (1 - u) * 4))


def element_id(fn, t0):
    """a stable id for a card / title: the building block's name and its start time (from the spoken words)"""
    return f"{fn.__qualname__.split('.')[0]}@{float(t0):.3f}"


def element_kind(fn):
    return "titles" if fn.__qualname__.split(".")[0] == "title" else "cards"


def jitter(eid, k, k0, st=None):
    """(dx, dy, rot_deg, scale) of element `eid` at frame k (it appeared at frame k0): a fixed off-axis tilt, a new seeded offset every
    step, and a placement overshoot on the first two steps"""
    st = st or settings(); a = amount(st); j = st["jitter"]; s = st["step_frames"]
    if a <= 0: return 0.0, 0.0, 0.0, 1.0
    es = core.element_seed(eid, st["client"]); step = max(0, (k - k0) // s)
    r0 = core.rng(es, "base"); tilt = float(r0.uniform(-1, 1)) * j["rot_deg"] * a * 0.6
    r = core.rng(es, int(step)); u = r.uniform(-1, 1, 4)
    dx, dy = float(u[0]) * j["pos_px"] * a, float(u[1]) * j["pos_px"] * a
    rot = tilt + float(u[2]) * j["rot_deg"] * a * 0.4
    sc = 1.0 + float(u[3]) * j["scale_pct"] / 100.0 * a * 0.5
    if step < 2:                                       # placed, not animated in: overshoot 2-4 % scale and 1-3° on step 0, settling on step 1
        o = r0.uniform(0.02, 0.04) * (1.0 if step == 0 else 0.35); ro = r0.uniform(1.0, 3.0) * r0.choice([-1, 1]) * (1.0 if step == 0 else 0.35)
        sc += float(o) * min(1.0, a); rot += float(ro) * min(1.0, a)
    return dx, dy, rot, sc


def transform(el, x, y, dx, dy, rot, sc):
    """an RGBA element rotated / scaled about its centre and moved: (image, x, y)"""
    w, h = el.size; cx, cy = x + w / 2 + dx, y + h / 2 + dy
    if abs(sc - 1.0) > 1e-4: el = el.resize((max(1, round(w * sc)), max(1, round(h * sc))), Image.BICUBIC)
    if abs(rot) > 1e-3: el = el.rotate(rot, resample=Image.BICUBIC, expand=True)
    return el, cx - el.size[0] / 2, cy - el.size[1] / 2


def paste(im, el, x, y):
    """alpha_composite that accepts an element partly outside the frame"""
    x, y = int(round(x)), int(round(y)); sx, sy = max(0, -x), max(0, -y)
    w, h = min(el.size[0] - sx, im.size[0] - x - sx), min(el.size[1] - sy, im.size[1] - y - sy)
    if w <= 0 or h <= 0: return
    im.alpha_composite(el, (x + sx, y + sy), (sx, sy, sx + w, sy + h))


def frame_rgba(S, TL, k, front=False, st=None):
    """shots_lib.frame_rgba with the handmade motion on titles and cards (layers.py calls this only when it is on)"""
    import config
    st = st or settings(); im = None
    for t0, t1, fn in (S.FRONT if front else S.POPS):
        k0 = TL.f(t0)
        if not (k0 <= k < TL.f(t1)): continue
        if im is None: im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
        kind = element_kind(fn); hm = on(kind, st)
        kk = max(k0, held(k, st)) if hm and kind == "titles" else k            # a title's own animation moves on held frames
        ka = max(k0, held(k, st)) if hm else k                                 # so do the entrances / exits of every handmade element
        anim = S.ANIM.get(fn, config.S("photos.enter", "pop")); t = ka / TL.FPS
        u = min((t - t0) / 0.35, (t1 - t) / 0.3) if anim != "pop" else 1.0
        for el, x, y in fn(kk):
            if u < 1.0: el, x, y = S._animate(el, x, y, u, anim)
            if hm: el, x, y = transform(el, x, y, *jitter(element_id(fn, t0), k, k0, st))
            paste(im, el, x, y)
    return im
