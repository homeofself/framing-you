"""The looks (docs/LOOKS.md): seven ways to put an idea on screen around a person who is talking. The person is the video: everything is drawn
behind and above their head, their room stays visible, and a full screen is the exception; in the look "cards" it is the rule, for a few
seconds at a time and never more than the share the creator chose.

    import looks as L                                                    # in edit.py; the look = style graphics.look
    L.title(T("idea"), T("end"), "One clear idea", sub="chapter one")
    L.points(T("first"), T("end"), [("plan", T("first")), ("film", T("second"))])
    L.number(T("three"), T("end"), "3x", "faster")
    L.photo(T("moon"), T("end"), "moon.jpg", "the Moon, 1969")           # ./fyem photos finds free ones, with their credits
    L.ending(T("follow"), T("end"), "Start today")
    L.word / L.letters / L.kinetic / L.push                              # the depth effects, with any look
    L.headline(T("news"), T("end"), "AI *changes* how you film", [T("changes")])      # cards, with any look: a clipping with a highlighter
    L.hub / L.versus / L.strike                                          # a word and what belongs to it · one against the other · crossed out
    L.mark("circle", T("this"), T("end"), box=(300, 400, 780, 620))      # a mark of the library (arrow: tail=, head=)
    L.zoom(T("key"), 1.4)                                                # one push in (or out=True) of 1-2 s, held to the cut, with its sound
    every one takes look="paper" (another look for once) and place="auto|room|above|full"

place: room = in their room, above and behind the head · above = the picture moves down and the look's own surface opens above it (a close
shot: there is no room above the head) · full = the whole frame for a few seconds (rare: graphics.full_screen_max) · auto = room when there
is room, else above; in "cards" auto = full. split (cards) = half a screen: the surface above, the person below, cut in and out."""
import config
import rhythm
import timeline as TL
from . import kit, depth, paper, lines, page, world, cards

LOOKS = {"cards": cards, "depth": depth, "paper": paper.Paper(), "scrapbook": paper.Scrapbook(), "lines": lines, "page": page, "world": world}
KINDS = ("title", "points", "number", "photo", "ending")
WINDOWS = []                    # what was put on screen, for the budget check


def look_of(look=None):
    n = look or config.S("graphics.look", "") or "depth"
    if n not in LOOKS: raise ValueError(f"unknown look {n!r}: one of {', '.join(LOOKS)}")
    return LOOKS[n]


def _run(kind, t0, t1, look, place, *a, **kw):
    t0 = max(0.0, t0); t1 = min(t1, TL.N / TL.FPS); m = look_of(look); fn = getattr(m, kind, None)
    if place == "auto": place = getattr(m, "AUTO", "auto")
    if m is not cards: kw.pop("bg", None)                      # only the cards stand on a background of the library
    if fn is None: raise ValueError(f"the look {look or config.S('graphics.look', '')!r} has no {kind}")
    if t1 - t0 < 1.0: print(f"  LOOK CHECK: {kind} at {t0:.1f} s is only {t1 - t0:.1f} s long: give it at least 1.5 s")
    WINDOWS.append(dict(t0=t0, t1=t1, kind=kind, full=place == "full")); return fn(t0, t1, *a, place=place, **kw)


def title(t0, t1, text, sub=None, look=None, place="auto", **kw): return _run("title", t0, t1, look, place, _stars(text, look), sub, **kw)
def points(t0, t1, items, look=None, place="auto", **kw):
    """items = ["a", "b"] (one after another) or [("a", T("a")), ("b", T("b"))] (each on its word); up to 4"""
    items = [(i, t0 + 0.15 + j * min(0.8, (t1 - t0) * 0.5 / max(1, len(items)))) if isinstance(i, str) else (i[0], max(t0, i[1])) for j, i in enumerate(items)][:4]
    return _run("points", t0, t1, look, place, items, **kw)
def number(t0, t1, num, label="", look=None, place="auto", **kw): return _run("number", t0, t1, look, place, str(num), label, **kw)
def photo(t0, t1, file, label="", look=None, place="auto", **kw):
    m = look_of(look); return _run("photo", t0, t1, look if hasattr(m, "photo") else "paper", place, file, label, **kw)
def ending(t0, t1, text, sub=None, look=None, place="auto", **kw): return _run("ending", t0, t1, look, place, _stars(text, look), sub, **kw)
def _stars(text, look): return text if look_of(look) is cards else str(text).replace("*", "")      # *key words*: only the cards set them apart


# ---- the cards' own scenes, with any look; bg = a background of engine/library.yaml, else the creator's own two in turn -----------------------
def _timed(items, t0, t1, n): return [(i, t0 + 0.4 + j * min(0.8, (t1 - t0) * 0.6 / max(1, len(items)))) if isinstance(i, str) else (i[0], max(t0, i[1])) for j, i in enumerate(items)][:n]
def headline(t0, t1, text, marks=(), source="", place="full", bg=None): return _run("headline", t0, t1, "cards", place, text, marks, source, bg=bg)
def hub(t0, t1, centre, items, place="full", bg=None): return _run("hub", t0, t1, "cards", place, centre, _timed(items, t0, t1, 5), bg=bg)
def versus(t0, t1, left, right, at=None, place="full", bg=None): return _run("compare", t0, t1, "cards", place, left, right, at, bg=bg)
def strike(t0, t1, text, at=None): WINDOWS.append(dict(t0=t0, t1=t1, kind="strike", full=False)); return cards.strike(t0, t1, text, at)
def mark(id, t0, t1, box=None, tail=None, head=None, **kw): return cards.mark(t0, t1, id, box, tail, head, **kw)


def zoom(t0, d=1.4, to=None, out=False, note="zoom"):
    """the camera moves once: a push in (or out) of 1-2 s, then it holds to the next cut. One in a shot; heard with the zoom sound, stretched
    to the move. to = how near (1.12 = 12 %); out=True starts near and moves away, so put it at the beginning of the shot"""
    if not 1.0 <= d <= 2.0: print(f"  CAMERA CHECK: the zoom at {t0:.1f} s takes {d:.1f} s: 1-2 s is what the eye and the sound follow"); d = min(2.0, max(1.0, d))
    if config.S("camera.move", "push") == "none": print(f"  note: they chose a still picture: keep the zoom at {t0:.1f} s only if that line really needs it")
    rhythm.move(t0, d, to or 1 + float(config.S("camera.push", 0.12)), out, note)


def word(t0, t1, text, **kw): WINDOWS.append(dict(t0=t0, t1=t1, kind="word", full=False)); return depth.word(t0, t1, text, **kw)
def letters(t0, t1, text, **kw): WINDOWS.append(dict(t0=t0, t1=t1, kind="word", full=False)); return depth.letters(t0, t1, text, **kw)
def kinetic(t0, t1, top, key, **kw): WINDOWS.append(dict(t0=t0, t1=t1, kind="kinetic", full=False)); return depth.kinetic(t0, t1, top, key, **kw)
def push(t0, t1, **kw): return depth.push(t0, t1, **kw)
def compare(t0, t1, left, right, **kw): WINDOWS.append(dict(t0=t0, t1=t1, kind="compare", full=False)); return page.compare(t0, t1, left, right, **kw)
def bubble(t0, t1, text, **kw): WINDOWS.append(dict(t0=t0, t1=t1, kind="bubble", full=False)); return page.bubble(t0, t1, text, **kw)
def note(t0, t1, title_, items, **kw): WINDOWS.append(dict(t0=t0, t1=t1, kind="note", full=False)); return page.note(t0, t1, title_, items, **kw)


# ---- the amount: the person is the video ------------------------------------------------------------------------------------
def budget(windows, end, amount, full_max, full_len, full_share=None, full_row=2):
    """[problems]: windows = [{t0, t1, full}] on a video of `end` seconds; amount = the share of the video that may hold graphics (None: free).
    full_share: the look is made of full screens (cards): their share of the video is checked, not their number, and how many come in a row"""
    if end <= 0: return []
    out = []; cover, last = 0.0, 0.0
    for w in sorted(windows, key=lambda w: w["t0"]): cover += max(0.0, w["t1"] - max(last, w["t0"])); last = max(last, w["t1"])
    share = cover / end; full = [w for w in windows if w.get("full")]
    if amount is not None and share > amount + max(0.04, 1.5 / end):
        out.append(f"graphics are on screen {share:.0%} of the time, the creator chose about {amount:.0%}: keep the strongest ideas, let the rest be just them talking")
    if full_share is not None:
        s = sum(w["t1"] - w["t0"] for w in full) / end; row, longest, prev = 0, 0, None
        for w in sorted(full, key=lambda w: w["t0"]): row = row + 1 if prev is not None and w["t0"] - prev < 0.5 else 1; longest = max(longest, row); prev = w["t1"]
        if s > full_share + max(0.04, 1.5 / end): out.append(f"full screens fill {s:.0%} of the video, at most about {full_share:.0%}: the person has to stay the video")
        if longest > full_row: out.append(f"{longest} full screens in a row, at most {full_row}: go back to the person in between")
        for w in full:
            if w["t1"] - w["t0"] < 1.4: out.append(f"the full screen at {w['t0']:.1f} s lasts {w['t1'] - w['t0']:.1f} s: too short to be read, give it 2-4 s")
    elif len(full) > full_max: out.append(f"{len(full)} full-screen moments, at most {full_max} in a video: keep the one a picture explains better than they do")
    for w in full:
        if w["t1"] - w["t0"] > full_len + 0.05: out.append(f"the full screen at {w['t0']:.1f} s lasts {w['t1'] - w['t0']:.1f} s, at most {full_len:.0f} s: people came to see the person")
    return out
