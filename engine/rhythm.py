"""Rhythm: a subtle zoom on the key ideas of a video (style key `rhythm.key_zoom`, onboarding step C15). No transitions.

  none         no zoom at all (the default, and the Framing Reality profile)
  push_in      a slow push-in over the whole idea (+3 % by default), held to the next cut: the camera moves once in a shot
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
MOVES = []          # camera moves asked for one by one (looks.zoom): 1-2 s, then held to the cut
FILE = "key_ideas.json"
MODES = ("none", "push_in", "punch_in", "push_return")
DEFAULTS = {"push_in": 0.03, "punch_in": 0.08, "push_return": 0.06, "snap": 0.3, "min_len": 0.6, "min_gap": 1.5, "punch_max": 5.0, "ease_back": 0.3}


def idea(t0, t1, note=""):
    """mark a key idea: from t0 to t1 seconds (a spoken phrase)"""
    IDEAS.append({"t0": round(float(t0), 3), "t1": round(float(t1), 3), "note": note})


def move(t0, d, to, out=False, note=""):
    """one camera move: from 1.0 to `to` over d seconds from t0 (out: from `to` back to 1.0), whatever rhythm.key_zoom says"""
    MOVES.append({"t0": round(float(t0), 3), "t1": round(float(t0) + float(d), 3), "to": round(float(to), 4), "out": bool(out), "note": note})


def settle(shots, busy=(), room=()):
    """hold every move to the end of its shot, one in a shot; -> [(move, why)] for the ones left out. busy = [(t0, t1)] with something
    drawn or a card on screen: nobody sees two things move; room = graphics behind the head: none while the head is held nearer"""
    keep, dropped = [], []
    for m in sorted(MOVES, key=lambda m: m["t0"]):
        a, b = next(((a, b) for a, b in shots if a - 0.02 <= m["t0"] < b - 0.02), (None, None))
        if a is None or m["t1"] > b + 0.05: dropped.append((m, "it does not end before the next cut")); continue
        if any(a - 0.02 <= k["t0"] < b - 0.02 for k in keep): dropped.append((m, "this shot already has its camera move")); continue
        if any(m["t0"] < y - 0.02 and x + 0.02 < m["t1"] for x, y in busy): dropped.append((m, "a graphic is on screen")); continue
        if any((x < b and m["t1"] < y) if not m["out"] else (x < m["t1"] and a < y) for x, y in room): dropped.append((m, "a graphic stands behind the head in the same shot")); continue
        keep.append(dict(m, shot=[round(a, 3), round(b, 3)]))
    MOVES[:] = keep; return dropped


def save(busy=(), path=FILE):
    """write the ideas that do not collide with a picture or doodle; returns the dropped ones as (idea, reason)"""
    keep, dropped = [], []
    for i in sorted(IDEAS, key=lambda x: x["t0"]):
        hit = next((b for b in busy if i["t0"] < b[1] and b[0] < i["t1"]), None)
        (dropped.append((i, "a picture or doodle is on screen")) if hit else keep.append(i))
    keep = [i for i in keep if not any(m["shot"][0] < i["t1"] and i["t0"] < m["shot"][1] for m in MOVES)]      # the shot has its one move
    json.dump(keep + [dict(m, move=True) for m in MOVES], open(path, "w"), ensure_ascii=False, indent=0)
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


def scale(zooms, k, fps):
    """the scale of the footage at frame k (1.0 = none). A piece owns the frames from the one its start rounds to up to the one its end rounds
    to, as the cuts do: pieces that join in time join in frames. (Its start compared with the exact time and its end with the rounded frame
    left a frame between two pieces to nobody, and the picture jumped back to 100 % for that frame.)"""
    f = lambda x: int(round(x * fps))
    for a, b, s0, s1 in zooms:
        if f(a) <= k < f(b): return s0 + (s1 - s0) * min(1.0, max(0.0, (k / fps - a) / max(b - a, 1e-6)))
    return 1.0


def plan(ideas, mode, cuts=(), cfg=None, end=None):
    """-> (ZOOMS, dropped): ZOOMS as [(t0, t1, scale0, scale1)], dropped as [(idea, reason)]; end = the length of the video (a push holds to it)"""
    c = dict(DEFAULTS); c.update({k: v for k, v in (cfg or {}).items() if k in DEFAULTS})
    held = []
    for m in [i for i in ideas if i.get("move")]:
        a, b = m["shot"]; s0, s1 = (m["to"], 1.0) if m["out"] else (1.0, m["to"])
        if m["out"] and m["t0"] - a > 0.02: held.append((a, m["t0"], s0, s0))
        held += _ease(m["t0"], m["t1"], s0, s1, 12)
        if not m["out"]: held.append((m["t1"], b, s1, s1))
    ideas = [i for i in ideas if not i.get("move")]
    if mode in (None, "none", False): return sorted(held), []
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
            top = 1 + c["push_in"]; cut = min([x for x in list(cuts) + [end] if x is not None and x > t1 - 0.01], default=None); zooms.append((t0, t1, 1.0, top))
            if not on_cut and cut is not None:                                  # held to the cut: no second move back
                if cut - t1 > 0.01: zooms.append((t1, cut, top, top)); t1 = cut - c["min_gap"]
            elif not on_cut: zooms += _ease(t1, t1 + c["ease_back"], top, 1.0, 4); t1 += c["ease_back"]       # no cut to hide the reset: ease back
        elif mode == "punch_in":
            zooms.append((t0, t1, 1 + c["punch_in"], 1 + c["punch_in"]))          # a hard step on the cut, nothing in between
        else:
            top = 1 + c["push_return"]; mid = (t0 + t1) / 2
            zooms += _ease(t0, mid, 1.0, top, 6) + _ease(mid, t1, top, 1.0, 6)
        last_end = t1
    return sorted(held + zooms), dropped
