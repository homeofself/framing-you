"""Shared timeline (9:16, already cut by the creator): EDL = the creator's shots; runs = the shots (all full frame).
Zooms / zoom transitions / full-screen B-roll / background blur / clones are supported but off unless a project sets them."""
import json, os
import numpy as np, soundfile as sf
import config
HERE = config.WORK
W, H = config.W, config.H
_WP = os.path.join(HERE, "windows.json")
WIN = json.load(open(_WP, encoding="utf-8")) if os.path.exists(_WP) else {"bg": [], "broll": []}      # as the last run of edit.py left it
EDL = json.load(open(os.path.join(HERE, "edl.json")))
FPS = EDL["fps"]; N = EDL["N"]; END = EDL["END"]; SEGS = EDL["segments"]

def f(t):
    return int(round(t * FPS))

RUNS = [(f"R{i + 1}", "cam", g["P"], g["P_end"]) for i, g in enumerate(SEGS)]   # the runs are the user's shots
RUNS = [dict(id=r[0], layout=r[1], start=r[2], end=r[3], f0=f(r[2]), f1=f(r[3])) for r in RUNS]
assert RUNS[0]["f0"] == 0 and RUNS[-1]["f1"] == N
for a, b in zip(RUNS, RUNS[1:]):
    assert a["f1"] == b["f0"], (a, b)          # one layout only: the runs are the user's shots
SEG_STARTS = {f(s["P"]) for s in SEGS}
MID_TAKE = set()
assert all(r["f0"] in SEG_STARTS or r["id"] in MID_TAKE for r in RUNS), "runs change on picture cuts"

def seg_at(k):
    for s in SEGS:
        if f(s["P"]) <= k < f(s["P_end"]):
            return s
    raise ValueError(k)

def src_frame(k):
    s = seg_at(k)
    return int(round(s["S"] * FPS)) + (k - f(s["P"]))

def run_at(k):
    for r in RUNS:
        if r["f0"] <= k < r["f1"]:
            return r
    raise ValueError(k)

def words():
    """final-voice word timings; vowel-initial starts snapped back to the real onset (aligner places them late)"""
    W = json.load(open(os.path.join(HERE, "words_final.json")))
    y, sr = sf.read(os.path.join(HERE, "voice_raw.wav"), dtype="float32")
    n = int(0.01 * sr); m = len(y) // n
    R = 20 * np.log10(np.sqrt(np.mean(y[:m * n].reshape(m, n) ** 2, 1)) + 1e-12)
    for i, w in enumerate(W):
        lo = max(W[i - 1]["e"] if i else 0.0, w["s"] - 0.4)
        j = int(w["s"] / 0.01); d = None
        for q in range(j - 1, int(lo / 0.01) - 1, -1):
            if R[q] < -35:
                d = q; break
        w["s0"] = w["s"]
        # the aligner can also start a word inside the pause before it (L3 "prieten, | îți va", 200 ms): skip a quiet
        # stretch of >= 120 ms that lies inside the word
        run = 0
        for q in range(j, int(w["e"] / 0.01)):
            if R[q] < -35:
                run += 1
            else:
                if run >= 12:
                    w["s"] = round(q * 0.01, 3); d = None
                run = 0
        if w["s"] != w["s0"]:
            continue
        if d is not None:
            w["s"] = round(min(w["s"], (d + 1) * 0.01), 3)
    return W

if __name__ == "__main__":
    for r in RUNS:
        print(r["id"], r["layout"], r["start"], r["end"], round(r["end"] - r["start"], 2), "frames", r["f0"], r["f1"],
              "src", src_frame(r["f0"]) / FPS, "->", src_frame(r["f1"] - 1) / FPS)

# Key-idea zooms (style rhythm.key_zoom, ideas marked in edit.py through rhythm.idea(), see rhythm.py). The Framing Reality profile has
# key_zoom none (user 28 Oct: "nu mai pune tranziții de zoom in rapide. Lasă cut-urile așa cum le-am făcut eu") -> no zooms at all.
import rhythm
ZOOMS, ZOOMS_DROPPED = rhythm.plan(rhythm.load(os.path.join(HERE, rhythm.FILE)), config.S("rhythm.key_zoom"), [s["P"] for s in SEGS], config.S("rhythm"), SEGS[-1]["P_end"] if SEGS else None)
# zoom transitions at the turns of the argument: the outgoing shot rushes in over its last 3 frames, the incoming one lands
# from that zoom over 4 frames (radial motion blur in compose.py, a whoosh in sfx.py)
TRANS = []   # user 28 Oct: no fast zoom-in transitions
T_OUT, T_IN = [1.07, 1.17, 1.32], [1.30, 1.14, 1.05, 1.015]
def _base_zoom(k):
    t = k / FPS
    for a, b, s0, s1 in ZOOMS:
        if a <= t < b + 1e-9 and k < f(b):
            return s0 + (s1 - s0) * (t - a) / max(b - a, 1e-6)
    return 1.0
def trans_at(k):
    """(scale multiplier, blur strength 0..1) of a zoom transition at frame k"""
    for c in TRANS:
        kc = f(c)
        if kc - 3 <= k < kc: m = T_OUT[k - (kc - 3)]; return m, (m - 1) / 0.32
        if kc <= k < kc + 4: m = T_IN[k - kc]; return m, (m - 1) / 0.32
    return 1.0, 0.0
def zoom(k):
    """footage scale at output frame k (1.0 = none): the shot's zoom times the transition ramp"""
    return _base_zoom(k) * trans_at(k)[0]
# full-screen B-roll (the user's asset), hard cut in and out: (start, end, file, offset in the clip)
BROLL = [tuple(b) for b in WIN.get("broll", [])]
def reset_windows():
    """for a run of edit.py (shots_lib calls it): no background / B-roll windows but the ones this run declares. The later
    steps don't call it, they read windows.json as the last run wrote it."""
    WIN.update(bg=[], broll=[]); BROLL.clear()
    for k_ in ("push", "nocap", "flash"): WIN.pop(k_, None)
def broll_at(k):
    t = k / FPS
    for a, b, path, off in BROLL:
        if f(a) <= k < f(b): return path, off + (t - a)
    return None

# Background blur behind the speaker while text is on screen in full-cam runs (start, end, sigma px; 0.4 s ramp in, the run
# ends on a cut). Mask-normalised so the speaker's colours don't bleed into the blurred room.
BG_BLUR = []   # user 26 Oct: never blur (or darken) the footage; blur only on graphic elements
BG_DIM = 0.0         # always 0: the user never wants the background darkened (24 Oct), blur only
def bg_blur(k):
    t = k / FPS
    for a, b, sg in BG_BLUR:
        if a <= t < b: return min(1.0, (t - a) / 0.4), sg
    return 0.0, 0.0

# "am senzația că trebuie să te clonezi": two copies of him slide out to the sides, behind him (from the same matte)
CLONES = (0.0, 0.0, 0.0)          # no clone effect in this video
def clone_state(k):
    """(opacity, x offset px) of the clone copies at frame k"""
    t = k / FPS; a, b, d = CLONES
    if not a <= t < b: return 0.0, 0.0
    u = min(1.0, (t - a) / 0.55); e = 1 - (1 - u) ** 3
    return 0.62 * e, d * e

# Screenshot layout (user 28 Oct): the photos sit at the top, behind him; where his head would hide their text, his picture
# moves down (one value per block of consecutive photos) and the frame above it is black. shift.json is written by
# layout.py from his matte: [[t0, t1, px], ...].
_SH = json.load(open(os.path.join(HERE, "shift.json"))) if os.path.exists(os.path.join(HERE, "shift.json")) else []
# Background layouts (X.background) and full-screen B-roll (X.broll_full), from windows.json: {"bg": [{t0, t1, mode, bg, dy, cut}],
# "broll": [[t0, t1, path, offset]]}. mode: split (picture moved down by dy, background above `cut`, head cut out in front),
# top (background above `cut`, no move), green (background behind the whole speaker).
def bg_at(k):
    for w in WIN.get("bg", []):
        if f(w["t0"]) <= k < f(w["t1"]): return w
    return None
def shift(k):
    """how far (px) the speaker's picture is moved down at output frame k"""
    for a, b, px in _SH:
        if f(a) <= k < f(b): return int(px)
    w = bg_at(k)
    return int(round(w.get("dy", 0) * bg_ramp(w, k))) if w else 0
def bg_ramp(w, k):
    """0..1: how far a background layout with `ease` (s) has come in (or gone out) at frame k; without it, always there"""
    e = w.get("ease")
    if not e: return 1
    a, b = f(w["t0"]), f(w["t1"]); u = min(1.0, max(0.0, min((k - a) / (e * FPS), (b - 1 - k) / (e * FPS)))); return u * u * (3 - 2 * u)
def push_at(k):
    """the slow push at frame k (looks.push): (person scale, room scale, room blur px, pivot x, pivot y) or None"""
    for w in WIN.get("push", []):
        a, b = f(w["t0"]), f(w["t1"])
        if a <= k < b:
            u = (k - a) / max(1, b - a); o = min(1.0, (b - k) / (0.3 * FPS)) if w.get("back") else 1.0; u = u * u * (3 - 2 * u) * o * o * (3 - 2 * o)
            return 1 + (w["person"] - 1) * u, 1 + (w["room"] - 1) * u, w["blur"] * u, w["x"], w["y"]
    return None
