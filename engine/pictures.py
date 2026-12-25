"""What a creator chose about pictures ("Only if you like them", style graphics.extras), checked after the graphics:
  until_cut  footage stays on screen until the shot of them is cut, and every shot of it can be seen (1 s)
  names      a person or a company they name is shown: a real photo, a screenshot of the page about them, the logo
Nothing here for a creator who did not choose it. Plain functions on seconds, so they can be tested without a video."""
import re, unicodedata
FLASH, SEEN = 0.4, 1.0      # s: a shorter full-screen clip is a transition (a film burn), not footage; how long a shot of footage is up at least


def early(windows, cuts, fps=25):
    """[(t0, t1, cut)]: footage that ends before the shot of them does. windows = [(t0, t1)]; one right after another count as one"""
    rows = []
    for a, b in sorted((a, b) for a, b in windows if b - a >= FLASH):
        if rows and a - rows[-1][1] <= 1.5 / fps: rows[-1][1] = max(b, rows[-1][1])
        else: rows.append([a, b])
    out = []
    for a, b in rows:
        nxt = min((c for c in cuts if c >= b - 1.5 / fps), default=None)
        if nxt is not None and nxt - b > 1.5 / fps: out.append((a, b, nxt))
    return out


def short(shots, fps=25): return [(t0, t1, n) for t0, t1, n in shots if FLASH <= t1 - t0 < SEEN - 0.5 / fps]


def names(words, language=""):
    """[(second, "Ana Pop")]: words written with a capital in the middle of a sentence. A hint, not a list of people: the assistant decides. Not for
    German (every noun has a capital); three words at most (more is a title), and not a short word all in capitals (AI, AI-ului, TV)"""
    if str(language).startswith("de"): return []
    out, run, new = [], [], True
    for w in list(words) + [{"w": "", "s": 0}]:
        raw = w["w"]; x = raw.strip("\"'„”“«»()[],.;:!?…-–"); y = x.split("-")[0]; up = x[:1].isupper() and len(x) > 2 and not (y.isupper() and len(y) <= 4)
        if up and not new: run.append((w["s"], x))
        if run and (not up or new or re.search(r"[,.;:!?…]", raw)):
            if len(run) <= 3: out.append((run[0][0], " ".join(r[1] for r in run)))
            run = []
        if x or raw: new = bool(re.search(r"[.!?…:][\"'”“»)]*$", raw))
    seen, once = set(), []
    for t, n in out:
        k = unicodedata.normalize("NFD", n.lower())
        if k not in seen: seen.add(k); once.append((t, n))
    return once


def unseen(said, windows): return [(t, n) for t, n in said if not any(a - 0.3 <= t + 1.0 and b > t for a, b in windows)]


def check(extras, footage, shots, cuts, words, pictures, language="", fps=25):
    """the LOOK CHECK lines. footage, pictures = [(t0, t1)], shots = [(t0, t1, name)]"""
    extras = extras if isinstance(extras, (list, tuple)) else []; out = []
    if "until_cut" in extras:
        out += [f"the footage at {a:.1f}-{b:.1f} s ends {c - b:.1f} s before the shot of them does: they chose to keep it until the cut at {c:.2f} s" for a, b, c in early(footage, cuts, fps)]
        out += [f"{n} at {a:.1f} s is up for {b - a:.1f} s: at least {SEEN:.0f} s, or take it out" for a, b, n in short(shots, fps)]
    if "names" in extras:
        no = unseen(names(words, language), pictures)
        if no: out.append("named with nothing on screen: " + ", ".join(f"{n} ({t:.1f} s)" for t, n in no) + ": for a person or a company show a real photo, a screenshot of the page about them or the logo (what is not a name: leave it)")
    return out
