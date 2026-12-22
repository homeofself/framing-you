"""The looks (docs/LOOKS.md): six ways to put an idea on screen around a person who is talking. The person is the video: everything is drawn
behind and above their head, their room stays visible, and a full screen is the exception.

    import looks as L                                                    # in edit.py; the look = style graphics.look
    L.title(T("idea"), T("end"), "One clear idea", sub="chapter one")
    L.points(T("first"), T("end"), [("plan", T("first")), ("film", T("second"))])
    L.number(T("three"), T("end"), "3x", "faster")
    L.photo(T("moon"), T("end"), "moon.jpg", "the Moon, 1969")           # ./fyem photos finds free ones, with their credits
    L.ending(T("follow"), T("end"), "Start today")
    L.word / L.letters / L.kinetic / L.push                              # the depth effects, with any look
    every one takes look="paper" (another look for once) and place="auto|room|above|full"

place: room = in their room, above and behind the head · above = the picture moves down and the look's own surface opens above it (a close
shot: there is no room above the head) · full = the whole frame for a few seconds (rare: graphics.full_screen_max) · auto = room when there
is room, else above."""
import config
import timeline as TL
from . import kit, depth, paper, lines, page, world

LOOKS = {"depth": depth, "paper": paper.Paper(), "scrapbook": paper.Scrapbook(), "lines": lines, "page": page, "world": world}
KINDS = ("title", "points", "number", "photo", "ending")
WINDOWS = []                    # what was put on screen, for the budget check


def look_of(look=None):
    n = look or config.S("graphics.look", "") or "depth"
    if n not in LOOKS: raise ValueError(f"unknown look {n!r}: one of {', '.join(LOOKS)}")
    return LOOKS[n]


def _run(kind, t0, t1, look, place, *a, **kw):
    t0 = max(0.0, t0); t1 = min(t1, TL.N / TL.FPS); m = look_of(look); fn = getattr(m, kind, None)
    if fn is None: raise ValueError(f"the look {look or config.S('graphics.look', '')!r} has no {kind}")
    if t1 - t0 < 1.0: print(f"  LOOK CHECK: {kind} at {t0:.1f} s is only {t1 - t0:.1f} s long: give it at least 1.5 s")
    WINDOWS.append(dict(t0=t0, t1=t1, kind=kind, full=place == "full")); return fn(t0, t1, *a, place=place, **kw)


def title(t0, t1, text, sub=None, look=None, place="auto"): return _run("title", t0, t1, look, place, text, sub)
def points(t0, t1, items, look=None, place="auto"):
    """items = ["a", "b"] (one after another) or [("a", T("a")), ("b", T("b"))] (each on its word); up to 4"""
    items = [(i, t0 + 0.15 + j * min(0.8, (t1 - t0) * 0.5 / max(1, len(items)))) if isinstance(i, str) else (i[0], max(t0, i[1])) for j, i in enumerate(items)][:4]
    return _run("points", t0, t1, look, place, items)
def number(t0, t1, num, label="", look=None, place="auto"): return _run("number", t0, t1, look, place, str(num), label)
def photo(t0, t1, file, label="", look=None, place="auto"):
    m = look_of(look); return _run("photo", t0, t1, look if hasattr(m, "photo") else "paper", place, file, label)
def ending(t0, t1, text, sub=None, look=None, place="auto"): return _run("ending", t0, t1, look, place, text, sub)


def word(t0, t1, text, **kw): WINDOWS.append(dict(t0=t0, t1=t1, kind="word", full=False)); return depth.word(t0, t1, text, **kw)
def letters(t0, t1, text, **kw): WINDOWS.append(dict(t0=t0, t1=t1, kind="word", full=False)); return depth.letters(t0, t1, text, **kw)
def kinetic(t0, t1, top, key, **kw): WINDOWS.append(dict(t0=t0, t1=t1, kind="kinetic", full=False)); return depth.kinetic(t0, t1, top, key, **kw)
def push(t0, t1, **kw): return depth.push(t0, t1, **kw)
def compare(t0, t1, left, right, **kw): WINDOWS.append(dict(t0=t0, t1=t1, kind="compare", full=False)); return page.compare(t0, t1, left, right, **kw)
def bubble(t0, t1, text, **kw): WINDOWS.append(dict(t0=t0, t1=t1, kind="bubble", full=False)); return page.bubble(t0, t1, text, **kw)
def note(t0, t1, title_, items, **kw): WINDOWS.append(dict(t0=t0, t1=t1, kind="note", full=False)); return page.note(t0, t1, title_, items, **kw)


# ---- the amount: the person is the video ------------------------------------------------------------------------------------
def budget(windows, end, amount, full_max, full_len):
    """[problems]: windows = [{t0, t1, full}] on a video of `end` seconds; amount = the share of the video that may hold graphics (None: free)"""
    if end <= 0: return []
    out = []; cover, last = 0.0, 0.0
    for w in sorted(windows, key=lambda w: w["t0"]): cover += max(0.0, w["t1"] - max(last, w["t0"])); last = max(last, w["t1"])
    share = cover / end; full = [w for w in windows if w.get("full")]
    if amount is not None and share > amount + max(0.04, 1.5 / end):
        out.append(f"graphics are on screen {share:.0%} of the time, the creator chose about {amount:.0%}: keep the strongest ideas, let the rest be just them talking")
    if len(full) > full_max: out.append(f"{len(full)} full-screen moments, at most {full_max} in a video: keep the one a picture explains better than they do")
    for w in full:
        if w["t1"] - w["t0"] > full_len + 0.05: out.append(f"the full screen at {w['t0']:.1f} s lasts {w['t1'] - w['t0']:.1f} s, at most {full_len:.0f} s: people came to see the person")
    return out
