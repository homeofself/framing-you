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
    L.tall(T("first"), T("end"), "first steps", lead="today about")      # printed letters that rise from behind them      | only for who chose
    L.beside(T("episode"), T("end"), "6", "episode")                     # a large number beside the head                   | them (graphics.extras:
    L.passing(T("habit"), T("end"), "habit")                             # one word glides in and drifts behind them        | tall_title, side_number, passing_word)
    L.mark("circle", T("this"), T("end"), box=(300, 400, 780, 620))      # a mark of the library (arrow: tail=, head=)
    L.zoom(T("key"), 1.4)                                                # one push in (or out=True) of 1-2 s, held to the cut, with its sound
    every one takes look="paper" (another look for once) and place="auto|room|above|full"

    # around them while they talk, and graphics that move once (docs/LOOKS.md, "Moments"); with any look
    L.tags(T("key"), T("end"), [("parola", T("parola")), ("SMS", T("sms"), "x")])    # ticked as they are said; "x" = crossed out
    L.corners(T("never"), T("again", end=True))                          # thin corners close in around the face, for one strong line
    L.call(T("calls"), T("end"), "Banca", "te sună")                     # a call comes in, beside the face
    L.send(T("photos"), T("end"), "photo", "disk", at=T("drive"))        # icon, dots on their way, icon
    L.fill(T("full"), T("end"), 0.8, "din spațiu")                       # little squares fill up to a share they say
    L.roll(T("year"), T("end"), 2026, 2027, at=T("2027"))                # the number turns into the next one, behind the head (or place="full")
    L.slider(t0, t1, "10.000", "500", "mașini", at=T("500"))             # from one value to the other, with a slider
    L.ring(t0, t1, "același sistem", [("Ana", T("Ana")), ...])           # names on a circle, joined as they are said
    L.waves(t0, t1, "vocea ta", "copia ei", at=T("copia"))               # two voices; the first is their own recording
    L.network(t0, t1, "1.200", "de oameni")                              # dots spread and join while the number counts up
    L.flash(T("so"))                                                     # a flash of light, on the cut where a new part begins
    L.part(T("so"))                                                      # and its sound, only if they chose to hear the parts

place: room = in their room, above and behind the head · above = the picture moves down and the look's own surface opens above it (a close
shot: there is no room above the head) · full = the whole frame for a few seconds (rare: graphics.full_screen_max) · auto = room when there
is room, else above; in "cards" auto = full. split (cards) = half a screen: the surface above, the person below, cut in and out.
A picture or an illustration with no room above the head, in any look: L.photo(t0, t1, "x.jpg", look="cards", place="split") stands on one of the
backgrounds they approved (style graphics.extras has "illustrations")."""
import config
import light
import rhythm
import timeline as TL
from . import kit, depth, paper, lines, page, world, cards, around, moving, behind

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
    import gx
    m = look_of(look); gx.click(max(0.0, t0), label or "picture"); return _run("photo", t0, t1, look if hasattr(m, "photo") else "paper", place, file, label, **kw)
def ending(t0, t1, text, sub=None, look=None, place="auto", **kw): return _run("ending", t0, t1, look, place, _stars(text, look), sub, **kw)
def _stars(text, look): return text if look_of(look) is cards else str(text).replace("*", "")      # *key words*: only the cards set them apart


# ---- the cards' own scenes, with any look; bg = a background of engine/library.yaml, else the creator's own two in turn -----------------------
def _timed(items, t0, t1, n): return [(i, t0 + 0.4 + j * min(0.8, (t1 - t0) * 0.6 / max(1, len(items)))) if isinstance(i, str) else (i[0], max(t0, i[1])) for j, i in enumerate(items)][:n]
def headline(t0, t1, text, marks=(), source="", place="full", bg=None): return _run("headline", t0, t1, "cards", place, text, marks, source, bg=bg)
def hub(t0, t1, centre, items, place="full", bg=None): return _run("hub", t0, t1, "cards", place, centre, _timed(items, t0, t1, 6), bg=bg)
def versus(t0, t1, left, right, at=None, place="full", bg=None): return _run("compare", t0, t1, "cards", place, left, right, at, bg=bg)
def strike(t0, t1, text, at=None): WINDOWS.append(dict(t0=t0, t1=t1, kind="strike", full=False)); return cards.strike(t0, t1, text, at)
def mark(id, t0, t1, box=None, tail=None, head=None, **kw): return cards.mark(t0, t1, id, box, tail, head, **kw)


# ---- moments: around them (around.py), and what moves once (moving.py), with any look ----------------------------------------------------------
MOMENTS = ("tags", "corners", "call", "send", "fill", "roll", "slider", "ring", "waves", "network", "flash")      # style graphics.moments: the ones the creator keeps
FLASHES = []                    # settled on the cuts by layers.render


def _moment(kind, t0, t1, full=False):
    keep = config.S("graphics.moments", "")
    if isinstance(keep, (list, tuple)) and kind not in keep: print(f"  LOOK CHECK: {kind} at {t0:.1f} s: the creator left this one out (graphics.moments): take it out")
    t0 = max(0.0, t0); t1 = min(t1, TL.N / TL.FPS); WINDOWS.append(dict(t0=t0, t1=t1, kind=kind, full=full)); return t0, t1


def tags(t0, t1, items):
    """items = ["a", ("b", T("b")), ("c", T("c"), "x")]: up to 4 short words above the head, "x" = crossed out"""
    step = min(0.7, (t1 - t0) * 0.5 / max(1, len(items))); out = [(i, t0 + 0.05 + j * step, False) if isinstance(i, str) else (i[0], max(t0, i[1]), len(i) > 2 and bool(i[2])) for j, i in enumerate(items)][:4]
    return around.tags(*_moment("tags", t0, t1), out)
def corners(t0, t1): return around.corners(*_moment("corners", t0, t1))
def call(t0, t1, who, sub="", side="auto"): return around.call(*_moment("call", t0, t1), str(who), sub, side)
def send(t0, t1, a, b, at=None, labels=("", "")): return around.send(*_moment("send", t0, t1), a, b, at, labels)
def fill(t0, t1, share, label=""): return around.fill(*_moment("fill", t0, t1), float(share), label)
def roll(t0, t1, a, b, label="", at=None, place="room", bg=None): return moving.roll(*_moment("roll", t0, t1, place == "full"), a, b, label, at, place, bg)
def slider(t0, t1, a, b, label="", at=None, place="full", bg=None): return moving.slider(*_moment("slider", t0, t1, place == "full"), a, b, label, at, place, bg)
def ring(t0, t1, centre, items, place="full", bg=None): return moving.ring(*_moment("ring", t0, t1, place == "full"), centre, _timed(items, t0, t1, 6), place, bg)
def waves(t0, t1, a, b, at=None, place="full", bg=None): return moving.waves(*_moment("waves", t0, t1, place == "full"), a, b, at, place, bg)
def network(t0, t1, num, label="", place="full", bg=None): return moving.network(*_moment("network", t0, t1, place == "full"), num, label, place, bg)


def flash(t0, kind="auto"):
    """a flash of light on the cut nearest to t0 (light.py): kind = edge | soft | white; auto = edge and soft in turn. Only where a new part begins"""
    if kind == "auto": kind = ("edge", "soft")[len(FLASHES) % 2]
    if kind not in light.KINDS: raise ValueError(f"flash: {kind!r} is not one of {', '.join(light.KINDS)}")
    _moment("flash", t0, t0); WINDOWS.pop(); FLASHES.append(dict(t=round(float(t0), 3), kind=kind, seed=len(FLASHES) + 1))


def part(t0, note="a new part"):
    """a new part begins, on a cut: a whoosh with a low hit under it, for the creators who chose to hear it (sound.parts); silent for the others"""
    import gx
    gx.part(max(0.0, t0), note)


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
def _chosen(what, t0, t1, name):      # behind.py: only for who chose it (style graphics.extras)
    import extras as X
    t0 = max(0.0, t0); t1 = min(t1, TL.N / TL.FPS); X._approved(what, t0, name); WINDOWS.append(dict(t0=t0, t1=t1, kind=what, full=False)); return t0, t1
def tall(t0, t1, text, lead="", **kw): return behind.tall(*_chosen("tall_title", t0, t1, "a tall title"), text, lead, **kw)
def beside(t0, t1, num, label="", **kw): return behind.beside(*_chosen("side_number", t0, t1, "a number beside them"), num, label, **kw)
def passing(t0, t1, text, **kw): return behind.passing(*_chosen("passing_word", t0, t1, "a passing word"), text, **kw)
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
