"""Rhythm: a subtle zoom on the key ideas of a video (style key `rhythm.key_zoom`, onboarding step C15). No transitions.

  none         no zoom at all (the default, and the Framing Reality profile)
  push_in      a slow push-in over the whole idea (+3 % by default), back to 100 % on the next cut
  punch_in     a short punch-in (+8 %) that lands on the cut of the idea and holds to its end
  push_return  a push-in to +6 % over the first half of the idea and back down over the second half

The assistant marks the key ideas in edit.py, from the transcript (a handful per video, not every sentence):

    import rhythm
    rhythm.idea(T("procesul"), T("niciodată", end=True), "the process is the product")

layers.render() saves them to work/key_ideas.json (an idea that overlaps a picture or a doodle is dropped: a zoom moves the head
under the cards, and the head is never covered). timeline.py turns them into ZOOMS = [(t0, t1, scale0, scale1), ...] with plan();
compose.py, captions.py and export_xml.py already follow ZOOMS (footage, cutout, caption line and the XML Scale keys).

This module needs no project: plan() takes the ideas, the mode, the shot cuts and the settings as arguments."""
import json, math

IDEAS = []          # filled by the project's edit.py through idea()
FILE = "key_ideas.json"
MODES = ("none", "push_in", "punch_in", "push_return")
DEFAULTS = {"push_in": 0.03, "punch_in": 0.08, "push_return": 0.06, "snap": 0.3, "min_len": 0.6, "min_gap": 1.5, "punch_max": 5.0, "ease_back": 0.3}


def idea(t0, t1, note=""):
    """mark a key idea: from t0 to t1 seconds (a spoken phrase)"""
    IDEAS.append({"t0": round(float(t0), 3), "t1": round(float(t1), 3), "note": note})


def save(busy=(), path=FILE):
    """write the ideas that do not collide with a picture or doodle; returns the dropped ones as (idea, reason)"""
    keep, dropped = [], []
    for i in sorted(IDEAS, key=lambda x: x["t0"]):
        hit = next((b for b in busy if i["t0"] < b[1] and b[0] < i["t1"]), None)
        (dropped.append((i, "a picture or doodle is on screen")) if hit else keep.append(i))
    json.dump(keep, open(path, "w"), ensure_ascii=False, indent=0)
    return dropped


def load(path=FILE):
    try: return json.load(open(path))
    except FileNotFoundError: return []


def _snap(t, cuts, tol):
    c = min(cuts, key=lambda c: abs(c - t), default=None)
    return c if c is not None and abs(c - t) <= tol else t


def _ease(a, b, s0, s1, n=8):
    """a smoothstep from s0 to s1 over [a, b] as n linear pieces (ZOOMS is piecewise linear)"""
    out = []
    for j in range(n):
        u0, u1 = j / n, (j + 1) / n; e = lambda u: u * u * (3 - 2 * u)
        out.append((round(a + (b - a) * u0, 4), round(a + (b - a) * u1, 4), round(s0 + (s1 - s0) * e(u0), 5), round(s0 + (s1 - s0) * e(u1), 5)))
    return out


def plan(ideas, mode, cuts=(), cfg=None):
    """-> (ZOOMS, dropped): ZOOMS as [(t0, t1, scale0, scale1)], dropped as [(idea, reason)]"""
    c = dict(DEFAULTS); c.update({k: v for k, v in (cfg or {}).items() if k in DEFAULTS})
    if mode in (None, "none", False): return [], []
    if mode not in MODES: raise ValueError(f"rhythm.key_zoom: {mode!r} is not one of {MODES}")
    zooms, dropped, last_end = [], [], -1e9
    for i in sorted(ideas, key=lambda x: x["t0"]):
        t0, t1 = float(i["t0"]), float(i["t1"])
        if mode == "punch_in": t0 = _snap(t0, cuts, c["snap"])          # the punch lands on the cut
        on_cut = any(abs(t1 - x) <= c["snap"] for x in cuts)
        t1 = _snap(t1, cuts, c["snap"])
        if mode == "punch_in" and t1 - t0 > c["punch_max"]: t1 = t0 + c["punch_max"]; on_cut = False
        if t1 - t0 < c["min_len"]: dropped.append((i, f"shorter than {c['min_len']} s")); continue
        if t0 - last_end < c["min_gap"]: dropped.append((i, f"less than {c['min_gap']} s after the previous zoom")); continue
        if mode == "push_in":
            top = 1 + c["push_in"]; zooms.append((t0, t1, 1.0, top))
            if not on_cut: zooms += _ease(t1, t1 + c["ease_back"], top, 1.0, 4); t1 += c["ease_back"]       # no cut to hide the reset: ease back
        elif mode == "punch_in":
            zooms.append((t0, t1, 1 + c["punch_in"], 1 + c["punch_in"]))          # a hard step on the cut, nothing in between
        else:
            top = 1 + c["push_return"]; mid = (t0 + t1) / 2
            zooms += _ease(t0, mid, 1.0, top, 6) + _ease(mid, t1, top, 1.0, 6)
        last_end = t1
    return zooms, dropped
