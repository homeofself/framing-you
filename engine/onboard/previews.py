"""Previews on the client's own clip.

  prepare   when a clip comes in (./fyem materials, or A3 of the v3 page) the engine gets it ready once, in the background: audio -> transcribe -> align -> cuts -> edl
            -> faces, in a hidden project at <profile>/test/.prep/<clip>/ (about a minute for a 30 s clip), and picks two windows:
            the 5 s with the most speech (+ one longer word to show as the accent) for the light previews, and 10-15 s that start and
            end on a pause for the full previews.
  light     "Vezi pe clipul meu" (v3 cards C1 C2 C3 C4 C15): the option on top of the client's answers so far (compile.compile_all, so it
            is exactly what the finished style.yaml would hold), tried through FYEM_STYLE on that project (footage + captions, no
            pictures, no cutout) -> <profile>/test/.previews/<hash>.mp4, small, no sound.
  photos    onboarding v4 (the board and the eye test): the page shows photos, never videos. Single frames of the same window, drawn by the same
            code a video takes (graphics --stills + captions + compose --stills) -> .previews/<key>_<i>.jpg, seconds each.
  full      the creator's own graphics (./fyem elements): the 10-15 s window becomes its own project in .prep/<clip>/full/
            (cut from the conformed clip, prepared with the same steps) and its cutout (mattes) is computed ONCE; every variant is then
            `cli.py run --from graphics --to master` with the variant's style in FYEM_STYLE and a generated edit.py with its one graphic
            (graphics + captions + cutout + pops + the client's own music), composed and muxed -> .previews/<hash>.mp4 (540x960, sound).
            When only captions or sound differ from the variant before, the graphics frames are reused (no graphics step).

One worker thread does everything, one job at a time and in order (the clip, its window, the storyboard, then the pairs), so the machine
is never overloaded. The same preview is never rendered twice."""
import contextlib, os, sys, re, json, copy, hashlib, shutil, subprocess, threading, queue, time
import yaml

HERE = os.path.dirname(os.path.abspath(__file__)); ENGINE = os.path.dirname(HERE); ROOT = os.path.dirname(ENGINE)
def _rev():
    h = hashlib.sha1(); e = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); d = os.path.join(e, "looks")
    for p in [os.path.abspath(__file__)] + [os.path.join(e, x) for x in ("look_surfaces.py", "library.py", "library.yaml", "light.py", "captions.py", "extras.py", "onboard/standin.py")] + [os.path.join(d, x) for x in sorted(os.listdir(d)) if x.endswith(".py")]:
        with open(p, "rb") as f: h.update(f.read())
    return h.hexdigest()[:8]


REV = _rev()     # a new version of this file or of the looks renders the cached full previews again
sys.path.insert(0, HERE)
import compile as CP
import steps as ST

PREVIEW_STEPS = ("C1", "C2", "C3", "C4", "C15")
VIDEO = (".mp4", ".mov", ".m4v", ".mkv", ".webm")
WINDOW = 5.0            # seconds shown by a light preview
FULL = (10.0, 15.0)     # a full preview window: at least / at most
SHORT = 7.0             # an eye-test pair shows this much of the window, around its graphic
PREP_A, PREP_B = "audio,transcribe", "align,cuts,edl,faces"
MATTES = "matte-inputs,matte,refine"


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_side_data=rotation", "-of", "default=nw=1", path],
                       capture_output=True, text=True).stdout
    kv = dict(l.split("=", 1) for l in r.splitlines() if "=" in l); w, h = int(kv["width"]), int(kv["height"])
    return (h, w) if kv.get("rotation", "0").lstrip("-") in ("90", "270") else (w, h)


_FMT = {}


def fmt_of(path):
    """9:16 or 16:9, asked from ffprobe once per file (the page asks for the previews every few seconds)"""
    st = os.stat(path); k = (path, st.st_size, st.st_mtime_ns)
    if k not in _FMT: w, h = probe(path); _FMT[k] = "9:16" if h > w else "16:9"
    return _FMT[k]


def _jload(path):
    with open(path, encoding="utf-8") as f: return json.load(f)


def _jsave(path, data):
    with open(path, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False)


def _ysave(path, data):
    with open(path, "w", encoding="utf-8") as f: yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)


def pick_window(words, end, length=WINDOW):
    """the `length`-second stretch with the most spoken words (not in the first half second) + the longest word in it, to show as the accent.
    -> (t0, t1, accent word or None); words = [{w, s, e}]"""
    if not words: return 0.0, min(length, end), None
    best = (-1, 0.0)
    for w in words:
        t0 = max(0.0, w["s"] - 0.15)
        if t0 + length > end + 1e-6: t0 = max(0.0, end - length)
        n = sum(1 for x in words if x["s"] >= t0 and x["e"] <= t0 + length)
        if n > best[0]: best = (n, t0)
    t0 = best[1]; t1 = min(end, t0 + length)
    return round(t0, 2), round(t1, 2), accent_in(words, t0, t1)


def accent_in(words, t0, t1):
    inside = [x for x in words if x["s"] >= t0 + 0.4 and x["e"] <= t1 - 0.4]
    clean = lambda s: re.sub(r"[^\w-]+", "", s, flags=re.UNICODE).lower()
    cand = sorted((clean(x["w"]) for x in inside if len(clean(x["w"])) >= 6), key=len, reverse=True)
    return cand[0] if cand else None


def pick_full_window(words, end, lo=FULL[0], hi=FULL[1]):
    """10-15 s for the full previews: starts on a word after a pause (or the first word), ends on a word before a pause (or the last word),
    with the most words in it -> (t0, t1)"""
    if not words: return 0.0, round(min(end, hi), 2)
    n = len(words); gap_before = lambda i: i == 0 or words[i]["s"] - words[i - 1]["e"] >= 0.25
    gap_after = lambda j: j == n - 1 or words[j + 1]["s"] - words[j]["e"] >= 0.25
    best = None
    for i in range(n):
        if not gap_before(i): continue
        for j in range(i, n):
            d = words[j]["e"] - words[i]["s"]
            if d > hi - 0.6: break
            if d >= lo - 0.6 and gap_after(j):
                sc = (j - i + 1, -i)
                if not best or sc > best[0]: best = (sc, i, j)
    if not best:                                            # no pause-to-pause stretch: the first 12 s of speech
        t0 = max(0.0, words[0]["s"] - 0.25); return round(t0, 2), round(min(end, t0 + 12.0), 2)
    _, i, j = best
    return round(max(0.0, words[i]["s"] - 0.25), 2), round(min(end, words[j]["e"] + 0.35), 2)


def speech_pace(words, end):
    """how the creator speaks in the clip they uploaded: words per minute while speaking, pauses -> dict (goes into brief.yaml `measured`)"""
    if len(words) < 5: return None
    talk = words[-1]["e"] - words[0]["s"]; gaps = [b["s"] - a["e"] for a, b in zip(words, words[1:])]
    long_ = [g for g in gaps if g > 0.6]
    wpm = 60 * len(words) / max(talk, 1e-6)
    return {"words": len(words), "seconds": round(talk, 1), "words_per_minute": round(wpm), "pace": "calm" if wpm < 130 else "fast" if wpm > 175 else "normal",
            "pauses_over_0_6s": len(long_), "pause_share": round(sum(g for g in gaps if g > 0.25) / max(talk, 1e-6), 3)}


# ---- the aligner needs letters: a word written with digits or signs only ("23.08", "6,", "&") gets a spoken form in project.yaml
DIGITS = {"ro": "zero unu doi trei patru cinci șase șapte opt nouă".split(), "en": "zero one two three four five six seven eight nine".split()}
SIGNS = {"ro": {".": "punct", ",": "virgulă", "%": "la sută", "&": "și", "+": "plus", "€": "euro", "$": "dolari", ":": "și", "/": "pe", "-": "minus", "#": "diez"},
         "en": {".": "point", ",": "comma", "%": "percent", "&": "and", "+": "plus", "€": "euro", "$": "dollars", ":": "and", "/": "per", "-": "minus", "#": "hash"}}


def spell(word, lang="ro"):
    lang = lang if lang in DIGITS else "en"; out = []
    for ch in word:
        if ch.isdigit(): out.append(DIGITS[lang][int(ch)])
        elif ch in SIGNS[lang]: out.append(SIGNS[lang][ch])
    return " ".join(out) or ("a" if lang == "ro" else "uh")


def spoken_fixes(tx, lang="ro"):
    """{key: spoken form} for every transcript word without a letter (the key the aligner looks up: lower case, trailing punctuation off)"""
    out = {}
    for s in tx.get("segments", []):
        for w in s.get("text", "").split():
            if re.search(r"[^\W\d_]", w, flags=re.UNICODE): continue
            k = re.sub(r"[.,;:?!\"]+$", "", w.lower()).strip()
            if k and k not in out: out[k] = spell(k, lang)
    return out


def style_for(step, option, fmt, answers, profile_dir):
    """the style the finished onboarding would hold if `option` were chosen at `step` (for this format) -> (style dict, warnings)"""
    a = copy.deepcopy(answers or {})
    scope = fmt if (ST.BY_ID[step].get("per_format")) else "all"
    cur = dict((a.get(step) or {}).get(scope) or {}); cur["pick"] = option; a.setdefault(step, {})[scope] = cur
    if step == "C1": (a.get("C2") or {}).pop("all", None)          # the family decides the font, not an earlier exact-font pick
    style, _brief, warn = CP.compile_all(profile_dir, a, taste=False)
    style.pop("preferences", None)
    return style, warn


# ---- the edit.py of a full preview: one graphic (or none), timed on the words of the window
def _py(x): return repr(x)          # a Python literal (None, not JSON's null); non-ASCII stays as it is in a UTF-8 file


def edit_py(graphic, words, end, key_zoom="none", pop=True, photo=None):
    """photo = {"focus": graphic | accent}: also write which single frame shows it (stills.json, a pair of the eye test)"""
    g = graphic if isinstance(graphic, dict) else {"kind": "none"}; k = g.get("kind", "none")
    acc = accent_in(words, 0, end) or (max((w["w"] for w in words), key=len) if words else "")
    first = " ".join(w["w"] for w in words[:4]).strip(" ,.") if words else ""
    L = ['"""a preview (written by engine/onboard/previews.py): the creator\'s own clip with its graphics"""',
         "import json", "import timeline as TL, shots_lib as S, extras as X, gx, layout, rhythm, looks", "from gx import T",
         "END = TL.N / TL.FPS", "def at(word, default):",
         "    try: return T(word) if word else default", "    except KeyError: return default"]
    if k == "board": L += _board_lines(g.get("scenes") or [], words, acc, first, key_zoom, pop)
    else:
        L += [f"T0 = min(END - 1.5, at({_py(g.get('at'))}, END / 3))", "T1 = min(END - 0.3, T0 + 3.6)", "LIM = END - 0.3"]
        L += _graphic_lines(g, words, acc, first)
        if k != "none" and pop: L.append("gx.snd(T0, 'pop', 'preview graphic')")
        if key_zoom != "none":       # one key idea, away from the graphic (layers.render drops it where a graphic is on screen)
            L += ["_a, _b = (T1 + 0.4, min(END - 0.2, T1 + 3.2)) if END - T1 > 1.8 else (0.3, max(0.4, T0 - 0.4))" if k != "none" else "_a, _b = 0.4, min(END - 0.2, 3.4)",
                  "if _b - _a > 1.0: rhythm.idea(_a, _b, 'preview idea')"]
        if photo:
            L += [f"_k = at({_py(acc)}, T0 + 1.9) + 0.25" if photo.get("focus") == "accent" else "_k = min(T1 - 0.4, T0 + 2.2)",
                  "with open('stills.json', 'w', encoding='utf-8') as fh: json.dump([min(TL.N - 1, max(0, int(_k * TL.FPS)))], fh)"]
    L += ["", 'if __name__ == "__main__":', "    import layers; layers.render()", ""]
    return "\n".join(L)


def short_start(short, graphic, win):
    """where an eye-test video starts. Both sides of a pair show the same moment, the one where they differ: short = {"at": the word of the graphic
    (on either side), "focus": graphic | accent | zoom}; True = around this graphic"""
    s = short if isinstance(short, dict) else {"at": (graphic or {}).get("at"), "focus": "graphic"}; end = win["end"]
    said = lambda w: next((x["s"] for x in win["words"] if w and x["w"].lower().strip(" .,!?:;…") == str(w).lower().strip(" .,!?:;…")), None)
    g = said(s.get("at")); g = min(end - 1.5, end / 3 if g is None else g)                                # T0 of edit_py
    t = {"accent": (said(win.get("accent")) or g) - 3.0, "zoom": (g + 2.0) if end - g > 5.4 else 0.0}.get(s.get("focus"), g - 1.2)
    return min(max(0.0, t), max(0.0, end - SHORT))


def _board_lines(scenes, words, acc, first, key_zoom, pop):
    """four scenes, each starting on its word, in order and far enough apart to be read; stills.json = one frame per scene"""
    n = len(scenes); ats = [sc.get("at") for sc in scenes]
    L = [f"_S = []; _g = min(2.6, (END - 0.6) / {n})", f"for _i, _w in enumerate({_py(ats)}):",
         f"    _t = at(_w, END * _i / {n})",
         f"    _t = max(_t, _S[-1] + _g) if _S else min(max(0.0, _t), END / {n})",
         f"    _S.append(max(0.0, min(_t, END - _g * ({n} - _i))))", "_stills = []"]
    zoom_at = None               # with a zooming movement one scene shows the zoom alone (the engine never zooms under a graphic)
    if key_zoom != "none": zoom_at = next((i for i, sc in enumerate(scenes) if not sc.get("draw")), 1 if n > 1 else 0)
    for i, sc in enumerate(scenes):
        draws = [] if i == zoom_at else sc.get("draw") or []
        L += [f"# {sc.get('role')}", f"T0 = _S[{i}] + 0.05", f"LIM = _S[{i + 1}] - 0.35" if i + 1 < n else "LIM = END - 0.3",
              "T1 = min(LIM, T0 + 3.6)"]
        for g in draws:
            own = dict(g, at=None, said_at=g.get("said_at") or sc.get("at"))
            L += _graphic_lines(own, words, acc, first)
        if draws and pop: L.append("gx.snd(T0, 'pop', 'preview graphic')")
        slow = any(g.get("kind") in ("flow", "icon_list", "search", "look", "moment") for g in draws); lit = any(g.get("do") == "flash" for g in draws)
        if any(g.get("kind") == "moment" and g.get("do") != "flash" for g in draws): L.append("_stills.append(int((T1 - 0.45) * TL.FPS))")      # a moment builds up: its photo is the finished picture
        elif lit: L.append("_stills.append(int(round(T0 * TL.FPS)) + 1)")                                     # light lasts a few frames: the photo is one of them
        else: L.append(f"_stills.append(int(min(T1 - 0.4, T0 + max((T1 - T0) * 0.6, {1.9 if slow else 1.2})) * TL.FPS))")       # drawn, not yet leaving
        if i == zoom_at: L += ["_a, _b = T0 + 0.3, min(T0 + 3.0, LIM)", "if _b - _a > 1.0: rhythm.idea(_a, _b, 'preview idea')"]
    L += ["_stills = [min(TL.N - 1, max(0, k)) for k in _stills]",
          "with open('stills.json', 'w', encoding='utf-8') as fh: json.dump(_stills, fh)"]
    return L


def _graphic_lines(g, words, acc, first):
    """one graphic between T0 and T1 (LIM = the latest it may stay up)"""
    k = g.get("kind", "none"); L = []
    number = str(g.get("text") or next((w["w"].strip(".,") for w in words if re.fullmatch(r"\d+[.,]?\d*%?[.,]?", w["w"])), ""))
    if k == "bigstat" and not number: k = "banner"      # never a made-up figure: with no number in the clip, the key word goes big
    if k in ("banner", "title"):          # a line of text above the head: where the head really is in this stretch (a close shot leaves little room)
        txt = str(g.get("text") or (acc if k == "banner" else first or acc) or "…"); size = min(120 if k == "banner" else 90, int(1700 / max(6, len(txt))))
        L += ["_top = layout.speaker_box(T0, T1)[1]",
              f"_y = lambda s: max(230 + s * 2 // 5, min(285, int(_top) - s // 2 - 20))"]
        if k == "banner":
            L.append(f"gx.banner(T0, T1, {_py(txt)}, size={size}, y=_y({size}), it=True, underline=True, name='preview banner')")
        else:
            L += ["if _top >= 400:",
                  f"    X.title(T0, T1, {_py(txt)}, sub={_py(g.get('sub'))}, where='above', name='preview title')",
                  "else:",
                  f"    gx.banner(T0, T1, {_py(txt)}, size={size}, y=_y({size}), name='preview title')"]
    elif k == "bigstat":
        num = re.sub(r"[^\d]", "", number); cnt = int(num) if num and int(num) < 10**7 and number.strip(".,").isdigit() else None
        L.append(f"gx.bigstat(T0, T1, {_py(number)}, {_py(str(g.get('label') or acc))}, count_to={cnt}, name='preview stat')")
    elif k in ("flow", "icon_list"):
        items = g.get("items") or [{"icon": "bulb", "label": acc or "idee"}, {"icon": "gear", "label": (words[len(words) // 2]["w"].strip(".,") if words else "pas")}]
        L.append("_t = T0; _items = []")
        for i, it in enumerate(items[:4]):
            L.append(f"_t = max(_t + (0.0 if not _items else 0.45), at({_py(it.get('at'))}, T0 + {0.55 * i}))")
            L.append(f"_items.append(({_py(it.get('icon', 'star'))}, {_py(str(it.get('label') or ''))}, min(_t, END - 1.0, LIM - 0.6)))")
        L.append("T1 = min(END - 0.3, LIM, _items[-1][2] + 2.4)")
        L.append("gx.flow(T1, _items, 'preview flow')" if k == "flow" else "gx.icon_list(T1, _items, None, 'preview list')")
    elif k == "search":
        L.append(f"X.searchbar(T0, T1, {_py(str(g.get('text') or first or acc))}, name='preview search')")
    elif k == "element" and g.get("card"):      # their card for a series: the whole screen, as long as the page is, or 4 s
        d = min(4.0, float(g.get("dur") or 3.0)); own = "".join(f", {x}={_py(g[x])}" for x in ("surface", "light", "vignette", "caption_base") if g.get(x) is not None)
        L.append(f"T0 = min(T0, max(0.0, END - {d} - 0.3)); X.card(T0, T0 + {d}, {_py(g['file'])}, {_py(g.get('variables') or {})}{own}, note='preview graphic')")
    elif k == "extra":                # what comes only if they like it (board.py, extras): the place of it on their clip, with a drawn landscape instead of their own footage
        pic = "__import__('os').path.abspath('../standin%s')"
        if g.get("do") == "series": L += ["import library", f"looks.title(T0, T1, {_py(g.get('text'))}, {_py(g.get('sub'))}, look='cards', place='full', bg=next((b for b in library.theirs() if library.light(b)), None))"]
        elif g.get("do") == "broll": L += ["T1 = min(T1, T0 + 1.5)", f"X.half(T0, T1, {pic % '.mp4'})"]
        elif g.get("do") == "names": L.append(f"looks.photo(T0, T1, {pic % '_face.jpg'}, {_py(g.get('name') or 'Ana Pop')}, look='paper')")
        elif g.get("do") == "tall_title": L.append(f"looks.tall(T0, T1, {_py(g.get('text'))}, {_py(g.get('sub') or '')})")
        elif g.get("do") == "side_number": L.append(f"looks.beside(T0, T1, {_py(g.get('text'))}, {_py(g.get('sub') or '')})")
        elif g.get("do") == "passing_word": L.append(f"looks.passing(T0, T1, {_py(str(g.get('text') or acc or first or '…').strip(' .,!?:;'))})")
        elif g.get("do") == "illustrations": L.append(f"looks.photo(T0, T1, {pic % '.jpg'}, look='cards', place='split')")
    elif k == "element":              # one of the client's own designed graphics (elements.py)
        L.append(f"X.element(min(T0, max(0.0, END - 4.0)), {_py(g['file'])}, {_py(g.get('variables') or {})}, front={bool(g.get('front'))}, note='preview graphic')")
    elif k == "look":                 # one of the looks (engine/looks): in their room, or above the moved-down picture
        lk = f"look={_py(g.get('look'))}" + (f", place={_py(g['place'])}" if g.get("place") else ""); txt = str(g.get("text") or acc or "…")
        if g.get("do") == "points": L.append(f"looks.points(T0, T1, {_py([str(x) for x in g.get('items') or [acc or '…']][:3])}, {lk})")
        elif g.get("do") == "headline": L.append(f"looks.headline(T0, T1, {_py(_sentence(words, g.get('text'), g.get('said_at') or g.get('at'), acc))}, [T0 + 0.5], place={_py(g.get('place') or 'full')})")
        elif g.get("do") == "number": L.append(f"looks.number(T0, T1, {_py(txt)}, {_py(str(g.get('label') or ''))}, {lk})")
        else: L.append(f"looks.{'ending' if g.get('do') == 'ending' else 'title'}(T0, T1, {_py(txt)}, {_py(g.get('sub'))}, {lk})")
    elif k == "moment":               # a small moment (looks.MOMENTS) with their words; the figures are counted here: words said, frames in the clip
        do, it = g.get("do"), [str(x) for x in g.get("items") or []]; mid = "T0 + (T1 - T0) * 0.4"
        if do == "tags": L.append(f"looks.tags(T0, T1, {_py(it)})")
        elif do == "call": L.append(f"looks.call(T0, T1, {_py(g.get('text'))}, {_py(g.get('sub') or '')})")
        elif do == "send": L.append(f"looks.send(T0, T1, {_py(it[0])}, {_py(it[1])}, at={mid})")
        elif do == "fill": L.append(f"looks.fill(T0, T1, {float(g.get('share', 0.7))})")
        elif do == "roll": L.append(f"looks.roll(T0, T1, {_py(it[0])}, {_py(it[1])}, at={mid})")
        elif do == "slider": L.append(f"looks.slider(T0, T1, '0', {_py(str(len(words)))}, {_py(g.get('label') or '')}, at={mid})")
        elif do == "ring": L.append(f"looks.ring(T0, T1, {_py(g.get('text'))}, {_py(it)})")
        elif do == "waves": L.append(f"looks.waves(T0, T1, {_py(it[0])}, {_py(it[1])}, at={mid})")
        elif do == "network": L.append(f"looks.network(T0, T1, str(TL.N), {_py(g.get('label') or '')})")
        elif do == "flash": L.append("looks.flash(T0, 'edge')")
        else: L.append(f"looks.{do}(T0, T1)")
    elif k == "layout":
        L.append(f"X.background(T0, min(END - 0.2, LIM, T0 + 4.5), mode={_py(g.get('mode', 'split'))}, bg={_py(g.get('bg', 'dark'))}, note='preview layout')")
        L.append("T1 = min(END - 0.2, LIM, T0 + 4.5)")
    return L


def _sentence(words, text, at, acc, most=9):
    """what they say around a word, as a clipping: up to `most` words of that sentence, the accent word (or the longest one) *marked*"""
    said = [w["w"] for w in words]; nm = lambda w: str(w).lower().strip(" .,!?:;…„”\""); ends = lambda w: w[-1:] in ".?!"
    if not text:
        i = next((k for k, w in enumerate(said) if at and nm(w) == nm(str(at).split()[0])), 0)
        while i > 0 and not ends(said[i - 1]) and i > 0 and len(said[:i]) > 0 and said[i][:1].islower(): i -= 1
        j = next((k + 1 for k in range(i, len(said)) if ends(said[k])), len(said)); text = " ".join(said[i:min(j, i + most)]).strip(" ,;:") or acc or "…"
    if "*" in text: return text
    ws = text.split(); k = next((n for n, w in enumerate(ws) if nm(w) == nm(acc)), max(range(len(ws)), key=lambda n: len(nm(ws[n])))); ws[k] = f"*{ws[k]}*"; return " ".join(ws)


GFX_INDEPENDENT = ("captions", "sound", "music", "master", "preferences", "transcribe", "name", "handle", "language", "languages", "content_formats", "output")


@contextlib.contextmanager
def _one_at_a_time(path, stale=45):
    """the page and `./fyem elements` use the same prepared window: one render at a time. The lock is touched while its owner lives, so the
    one left by a page that was closed in the middle of a render is taken over after `stale` seconds"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    while True:
        try: os.close(os.open(path, os.O_CREAT | os.O_EXCL)); break
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(path) > stale: os.remove(path); continue
            except OSError: continue
            time.sleep(1)
    over = threading.Event()
    def alive():
        while not over.wait(10):
            try: os.utime(path)
            except OSError: pass
    threading.Thread(target=alive, daemon=True).start()
    try: yield
    finally:
        over.set()
        try: os.remove(path)
        except OSError: pass


ACCENT_AT = 2           # which of the eight photos of them shows the caption with the accent word (the photo of a caption style)


def _on_captions(work, drawn, accent=""):
    """photos of them talking are taken in the middle of a caption, so that every photo also shows the captions (drawn: the ones with a graphic stay where it stands)"""
    nm = lambda t: [w.strip(" .,!?:;…„”\"").lower() for w in str(t).split()]
    f = os.path.join(work, "stills.json"); ks = _jload(f); caps = [c for c in _jload(os.path.join(work, "captions.json")) if c["f1"] - c["f0"] >= 6]; used = set()
    star = next((c for c in caps if accent and accent.lower() in nm(c["text"]) and len(c["text"].split()) > 1), None) or next((c for c in caps if accent and accent.lower() in nm(c["text"])), None)
    if star and not any(drawn) and len(ks) > ACCENT_AT: ks[ACCENT_AT] = (star["f0"] + star["f1"]) // 2; used.add(ks[ACCENT_AT])
    for i, k in enumerate(ks):
        if drawn[i] or not caps or k in used: continue
        free = [c for c in caps if (c["f0"] + c["f1"]) // 2 not in used] or caps; c = min(free, key=lambda c: abs((c["f0"] + c["f1"]) // 2 - k)); ks[i] = (c["f0"] + c["f1"]) // 2; used.add(ks[i])
    _jsave(f, ks)


def _on_accent(work, accent):
    """the photo of a pair about the captions: the middle of the longest caption in which the highlighted word really is highlighted"""
    f = os.path.join(work, "stills.json"); mark = lambda c: nm_(accent) in [nm_(w) for w in c["text"].split()]
    caps = [c for c in _jload(os.path.join(work, "captions.json")) if accent and c["f1"] - c["f0"] >= 6 and mark(c)]
    if caps: c = max(caps, key=lambda c: len(c["text"].split())); _jsave(f, [(c["f0"] + c["f1"]) // 2])


def nm_(w): return str(w).strip(" .,!?:;…„”\"").lower()


def same_photo(a, b):
    """True when nobody could tell two photos of a pair apart (less than 1 pixel in 5000 really differs)"""
    from PIL import Image, ImageChops
    with Image.open(a) as x, Image.open(b) as y:
        if x.size != y.size: return False
        d = ImageChops.difference(x.convert("L"), y.convert("L")).histogram()
    return sum(d[25:]) < sum(d) / 5000


def _accent_of(fd, win):
    with open(os.path.join(fd, "project.yaml"), encoding="utf-8") as f: marked = (yaml.safe_load(f) or {}).get("accents") or []
    return str(marked[0] if marked else win.get("accent") or "").strip(" .,!?:;")


def _compose(work, env, a, b, out, least=20):
    """the frames a:b as one silent clip, drawn in a few pieces at the same time (each frame depends only on its own number)"""
    n = max(1, min(4, (os.cpu_count() or 2) // 2, (b - a) // least)); cuts = [a + (b - a) * i // n for i in range(n + 1)]
    parts = [out[:-4] + f".{i}.mp4" for i in range(n)]
    jobs = [subprocess.Popen([sys.executable, os.path.join(ENGINE, "compose.py"), "--frames", f"{x}:{y}", "--clip", p], cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace") for x, y, p in zip(cuts, cuts[1:], parts)]
    said = [j.communicate()[0] for j in jobs]
    for j, t in zip(jobs, said):
        if j.returncode: raise RuntimeError("compose.py failed:\n" + t[-600:])
    if n == 1: os.replace(parts[0], out); return
    lst = out[:-4] + ".txt"
    with open(lst, "w", encoding="utf-8") as f: f.writelines(f"file '{os.path.basename(p)}'\n" for p in parts)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
    for p in parts + [lst]: os.remove(p)


def _first_part(path, d, most=100, keep=90):
    """a long clip: its first 90 s are enough for the pace, the words and the preview window (copied, not converted; the original stays as it is)"""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
    try: long_ = float(r.stdout.strip()) > most
    except ValueError: long_ = False
    if not long_: return path
    ext = os.path.splitext(path)[1].lower(); out, tmp = os.path.join(d, "first" + ext), os.path.join(d, "first.part" + ext)
    if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(path): return out
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-t", str(keep), "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy", tmp], capture_output=True, text=True)
    if r.returncode: return path
    os.replace(tmp, out); return out


class Previews:
    def __init__(self, profile, answers_fn, work=True):
        self.profile = profile; self.answers = answers_fn
        self.test = os.path.join(profile, "test"); self.prep_dir = os.path.join(self.test, ".prep"); self.out = os.path.join(self.test, ".previews")
        self.q = queue.Queue(); self.idle = []; self.ahead = set(); self.lock = threading.Lock(); self.prep = {}; self.window = {}; self.jobs = {}; self.full = {}; self.n = 0
        self.working = work; self.full_wanted = False; self._base = (None, None)       # full_wanted: onboarding v4 (the window + its cutout)
        if work: threading.Thread(target=self._worker, daemon=True).start()

    # ------------------------------------------------------------ clips
    def clips(self):
        if not os.path.isdir(self.test): return []
        return sorted(f for f in os.listdir(self.test) if f.lower().endswith(VIDEO) and not f.startswith("."))

    def state(self):
        out = []
        for c in self.clips():
            p = os.path.join(self.test, c)
            try: f = fmt_of(p)
            except Exception: continue
            st = self.prep.get(c) or {"state": "ready" if os.path.exists(os.path.join(self._proj(c), "prep.json")) else "none"}
            wn = self.window.get(c) or {"state": "ready" if os.path.exists(os.path.join(self._proj(c), "full", "window.json")) else "none"}
            out.append({"name": c, "fmt": f, **st, "window": wn})
        return {"steps": list(PREVIEW_STEPS), "clips": out}

    def _proj(self, clip): return os.path.join(self.prep_dir, re.sub(r"[^\w.-]+", "_", clip))

    def ensure_prep(self):
        """start the preparation of every uploaded clip that is not ready yet (and of its full-preview window)"""
        for c in self.clips():
            if os.path.exists(os.path.join(self._proj(c), "prep.json")):
                self.prep.setdefault(c, {"state": "ready"})
                if self.full_wanted: self.ensure_window(c)
                continue
            if (self.prep.get(c) or {}).get("state") in ("queued", "running"): continue
            self.prep[c] = {"state": "queued"}; self.q.put(("prep", c))

    def ensure_window(self, clip):
        if os.path.exists(os.path.join(self._proj(clip), "full", "window.json")): self.window.setdefault(clip, {"state": "ready"}); return
        if (self.window.get(clip) or {}).get("state") in ("queued", "running", "error"): return
        self.window[clip] = {"state": "queued"}; self.q.put(("window", clip))

    def clip_for(self, fmt=None):
        want = fmt or ((self.answers().get("A2") or "9:16").replace("both", "9:16"))
        c = next((c for c in self.state()["clips"] if c["fmt"] == want), None) or next(iter(self.state()["clips"]), None)
        return c

    # ------------------------------------------------------------ requests
    def request(self, step, option, fmt):
        if step not in PREVIEW_STEPS: return {"error": "this step has no preview on your clip"}
        fmt = fmt if fmt in ("9:16", "16:9") else None
        want = fmt or ((self.answers().get("A2") or "9:16").replace("both", "9:16"))
        clip = next((c for c in self.state()["clips"] if c["fmt"] == want), None)
        if not clip: return {"error": f"no {want} clip uploaded"}
        self.ensure_prep()
        with self.lock:
            self.n += 1; jid = str(self.n); self.jobs[jid] = {"state": "queued"}
        self.q.put(("render", jid, clip["name"], step, option, want)); return {"job": jid}

    def job(self, jid): return self.jobs.get(jid) or {"state": "error", "error": "unknown job"}

    def full_request(self, overrides, graphic=None, short=False, fmt=None, idle=False):
        """a full preview of a style (overrides on top of the answers so far) with one graphic -> {"key", "state", "url"?}; idempotent"""
        c = self.clip_for(fmt)
        if not c: return {"state": "error", "error": "no clip uploaded"}
        style = _merge(self.base_style(), overrides or {})
        spec = {"rev": REV, "clip": c["name"], "size": os.path.getsize(os.path.join(self.test, c["name"])), "style": style, "graphic": graphic or {"kind": "none"}, "short": short or False,
                "music": sorted(os.listdir(os.path.join(self.profile, "music"))) if os.path.isdir(os.path.join(self.profile, "music")) else []}
        key = hashlib.sha1(json.dumps(spec, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
        dst = os.path.join(self.out, key + ".mp4")
        if os.path.exists(dst): self.full[key] = {"state": "done", "url": f"/preview/{key}.mp4"}
        with self.lock:
            cur = self.full.get(key)
            if not cur:
                self.full[key] = {"state": "queued"}; self.ensure_prep(); self._put(("full", key, spec), idle)
        if not idle: self.first(key)
        return {"key": key, **self.full[key]}

    def full_state(self, key): return self.full.get(key) or {"state": "none"}

    def board_request(self, overrides, scenes=None, fmt=None, idle=False, pair=None):
        """photos of a style: one per scene, or pair = {"graphic", "focus"}: the one moment that shows it -> {"key", "state", "stills"?: [url]};
        idempotent, seconds once the window is ready"""
        c = self.clip_for(fmt)
        if not c: return {"state": "error", "error": "no clip uploaded"}
        style = _merge(self.base_style(), overrides or {}); style = _merge(style, {"rhythm": {"key_zoom": "none"}})      # movement can't show in a still
        spec = {"rev": REV, "clip": c["name"], "size": os.path.getsize(os.path.join(self.test, c["name"])), "style": style, "scenes": scenes, "pair": pair, **({"fixes": self.fixes()} if self.fixes() else {})}
        key = "b" + hashlib.sha1(json.dumps(spec, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:15]
        n = 1 if pair else len(scenes); urls = [f"/preview/{key}_{i}.jpg" for i in range(n)]
        if all(os.path.exists(os.path.join(self.out, f"{key}_{i}.jpg")) for i in range(n)): self.full[key] = {"state": "done", "stills": urls}
        with self.lock:
            cur = self.full.get(key)
            if not cur:
                self.full[key] = {"state": "queued"}; self.ensure_prep(); self._put(("board", key, spec), idle)
        if not idle: self.first(key)
        return {"key": key, **self.full[key]}

    def looks_same(self, x):
        """both photos of a pair are drawn and show no visible difference on this clip -> the pair is not asked"""
        fs = [os.path.join(self.out, os.path.basename(j["stills"][0])) for j in (x or {}).values() if (j or {}).get("state") == "done" and j.get("stills")]
        return len(fs) == 2 and all(map(os.path.exists, fs)) and same_photo(*fs)

    def spoken(self):
        """the language they speak in the clip: the words drawn in a photo are in it, whatever the language of the page"""
        c = self.clip_for(); f = os.path.join(self._proj(c["name"]), "prep.json") if c else ""
        return "en" if f and os.path.exists(f) and _jload(f).get("language") == "en" else "ro" if f and os.path.exists(f) else "en" if self.answers().get("A1") == "en" else "ro"

    def fixes(self):
        """{misheard: right} from taste/storyboard.yaml (`fixes: [[heard, right]]`): the assistant reads the transcript, so the photos spell it right"""
        try:
            with open(os.path.join(self.profile, "taste", "storyboard.yaml"), encoding="utf-8") as f: return {str(a): str(b) for a, b in (yaml.safe_load(f) or {}).get("fixes") or []}
        except (OSError, ValueError, TypeError, yaml.YAMLError): return {}

    def _respell(self, fd):
        fx = self.fixes()
        for p in (os.path.join(fd, "window.json"), os.path.join(fd, "work", "words_final.json")) if fx else ():
            d = _jload(p); ws = d["words"] if isinstance(d, dict) else d; n = 0
            for w in ws:
                m = re.fullmatch(r"(\W*)(.*?)(\W*)", w["w"], flags=re.S)
                if m and m[2] in fx: w["w"] = m[1] + fx[m[2]] + m[3]; n += 1
            if n: _jsave(p, d)

    def _do_board(self, key, spec):
        self.full[key] = {"state": "running"}
        d = self._proj(spec["clip"]); fd = os.path.join(d, "full"); work = os.path.join(fd, "work")
        with _one_at_a_time(os.path.join(d, ".rendering")):
            if not os.path.exists(os.path.join(fd, "window.json")): self._do_window(spec["clip"])
            self._respell(fd); win = _jload(os.path.join(fd, "window.json")); style = spec["style"]
            with open(os.path.join(fd, "edit.py"), "w", encoding="utf-8") as f: f.write(edit_py(spec["pair"].get("graphic"), win["words"], win["end"], "none", False, spec["pair"]) if spec.get("pair") else edit_py({"kind": "board", "scenes": spec["scenes"]}, win["words"], win["end"], "none", False))
            if os.path.exists(os.path.join(work, ".gfx_key")): os.remove(os.path.join(work, ".gfx_key"))   # only single frames get drawn now
            if any(x.get("kind") == "extra" for s in spec.get("scenes") or [] for x in s.get("draw") or []):
                import standin
                standin.files(fd)
            env = dict(os.environ, FYEM_PROJECT=fd, PYTHONPATH=ENGINE + os.pathsep + os.environ.get("PYTHONPATH", ""), FYEM_STYLE=json.dumps(style, ensure_ascii=False))
            self._run(fd, None, style, "graphics", "captions", env={"FYEM_STILLS": "1"})
            if (spec.get("pair") or {}).get("focus") == "accent": _on_accent(work, _accent_of(fd, win))
            if not spec.get("pair"): _on_captions(work, [bool(s.get("draw")) for s in spec["scenes"]], _accent_of(fd, win))
            shutil.rmtree(os.path.join(work, "stills"), ignore_errors=True)
            r = subprocess.run([sys.executable, os.path.join(ENGINE, "compose.py"), "--stills"], cwd=work, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode: raise RuntimeError("compose.py failed:\n" + (r.stdout + r.stderr)[-600:])
            os.makedirs(self.out, exist_ok=True); frames = _jload(os.path.join(work, "stills.json"))
            for i, k in enumerate(frames):
                sc = "scale='if(gt(ih,iw),540,960)':'if(gt(ih,iw),960,540)':flags=lanczos"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(work, "stills", f"{k:04d}.jpg"), "-vf", sc, "-q:v", "4", os.path.join(self.out, f"{key}_{i}.jpg")], check=True)
        self.full[key] = {"state": "done", "stills": [f"/preview/{key}_{i}.jpg" for i in range(len(frames))]}

    def base_style(self):
        """the style of the answers so far without the taste (compile.compile_all), cached while the answers don't change"""
        a = self.answers(); k = json.dumps(a, sort_keys=True, ensure_ascii=False) + str(sorted(os.listdir(os.path.join(self.profile, "fonts"))) if os.path.isdir(os.path.join(self.profile, "fonts")) else "")
        if self._base[0] != k: self._base = (k, CP.compile_all(self.profile, a, taste=False)[0])
        return copy.deepcopy(self._base[1])

    # ------------------------------------------------------------ worker
    def drain(self):
        """do everything that is queued, here and now (elements.py: no page, no thread)"""
        while not self.q.empty(): self._worker(once=True)

    def checks(self):
        """what the last full preview said about the head and the text"""
        c = self.clip_for(); out = []
        for n in ("graphics",):
            p = os.path.join(self._proj(c["name"]), "full", "work", "logs", n + ".log")
            if os.path.exists(p):
                with open(p, encoding="utf-8", errors="replace") as f: out += [l.strip() for l in f if l.startswith(("HEAD CHECK", "TEXT CHECK"))]
        return out

    def _put(self, item, idle):
        """idle: rendered when nothing else waits: the looks and the texts, then the eye test of the recommended look ("ahead"), in the order asked"""
        if not idle: self.q.put(item); return
        rank = lambda x, how: 1 if how == "ahead" else 0 if x[0] == "board" else 2
        r = rank(item, idle); self.ahead.add(item[1]) if r == 1 else None
        i = next((n for n, x in enumerate(self.idle) if rank(x, "ahead" if x[1] in self.ahead else True) > r), len(self.idle)); self.idle.insert(i, item)

    def forget_ahead(self):
        """they chose: what was waiting only as a guess (asked again if it is still needed)"""
        with self.lock:
            for x in [x for x in self.idle if x[1] in self.ahead]: self.idle.remove(x); self.full.pop(x[1], None)

    def only(self, keys):
        """they tapped another option: the photos of the choices in between are not waited for (they are drawn later, when nothing else is)"""
        with self.lock:
            left = []
            while True:
                try: left.append(self.q.get_nowait())
                except queue.Empty: break
            for x in left:
                if x[0] == "board" and x[1] not in keys and not x[2].get("pair"): self.idle.append(x)
                else: self.q.put(x)

    def first(self, key):
        """somebody is waiting for this one now: out of the idle list, into the queue"""
        with self.lock:
            it = next((x for x in self.idle if x[1] == key), None)
            if it: self.idle.remove(it)
        if it: self.q.put(it)

    def _next(self):
        while True:
            try: return self.q.get(timeout=1.0 if self.idle else 5.0)
            except queue.Empty:
                with self.lock:
                    if self.idle: return self.idle.pop(0)

    def _worker(self, once=False):
        while True:
            item = self._next()
            try:
                if item[0] == "prep": self._do_prep(item[1])
                elif item[0] == "window": self._do_window(item[1])
                elif item[0] == "full": self._do_full(item[1], item[2])
                elif item[0] == "board": self._do_board(item[1], item[2])
                else: self._do_render(*item[1:])
            except Exception as e:                      # a failed job says why, the worker lives on
                msg = str(e)[-600:]
                if item[0] == "prep": self.prep[item[1]] = {"state": "error", "error": msg}
                elif item[0] == "window": self.window[item[1]] = {"state": "error", "error": msg}
                elif item[0] in ("full", "board"): self.full[item[1]] = {"state": "error", "error": msg}
                else: self.jobs[item[1]] = {"state": "error", "error": msg}
            if once: return

    def _run(self, project, steps, style=None, frm=None, to=None, env=None):
        env = dict(os.environ, FYEM_STYLE=json.dumps(style or {"transcribe": {"force_language": True}}, ensure_ascii=False), **(env or {}))
        args = ["--from", frm, "--to", to] if frm else ["--only", steps]
        r = subprocess.run([sys.executable, os.path.join(ENGINE, "cli.py"), "run", project] + args, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode: raise RuntimeError(f"{steps or frm + '..' + to} failed:\n" + (r.stdout + r.stderr)[-700:])

    def _prepare(self, d, lang, detect=False):
        """audio + transcribe, the spoken forms for words without letters, then align .. faces (cli.py run, as for any project) -> the language;
        detect: Whisper says which language the clip is in, and the rest follows it"""
        self._run(d, PREP_A, {"transcribe": {"force_language": False}} if detect else None)
        tx = os.path.join(d, "work", "tx_clean.json"); heard = (_jload(tx).get("language") if detect and os.path.exists(tx) else None) or lang
        if heard != lang and os.path.exists(os.path.join(ENGINE, "lang", f"{heard}.yaml")):
            lang = heard
            with open(os.path.join(d, "project.yaml"), encoding="utf-8") as f: y = yaml.safe_load(f) or {}
            y["language"] = lang; _ysave(os.path.join(d, "project.yaml"), y); self._run(d, PREP_A)
        if os.path.exists(tx):
            fx = spoken_fixes(_jload(tx), lang)
            if fx:
                with open(os.path.join(d, "project.yaml"), encoding="utf-8") as f: y = yaml.safe_load(f) or {}
                y["spoken"] = {**fx, **(y.get("spoken") or {})}; _ysave(os.path.join(d, "project.yaml"), y)
        self._run(d, PREP_B); return lang

    def _do_prep(self, clip):
        self.prep[clip] = {"state": "running"}
        d = self._proj(clip); os.makedirs(os.path.join(d, "work"), exist_ok=True)
        with _one_at_a_time(os.path.join(d, ".preparing")):          # ./fyem materials starts this in the background, the page or ./fyem strategy may ask too
            if not os.path.exists(os.path.join(d, "prep.json")): self._prep_clip(clip, d)
        self.prep[clip] = {"state": "ready"}
        if self.full_wanted: self.ensure_window(clip)

    def _prep_clip(self, clip, d):
        import conform                              # a phone clip (4K, 30 fps, 4:5 ...) -> a 25 fps copy in the hidden project
        src = conform.conform(_first_part(os.path.join(self.test, clip), d), d)
        said = (self.answers().get("A5") or {}).get("language"); lang = said if said in ("ro", "en") else self.answers().get("A1") or "ro"
        yml = {"name": "preview", "source": src, "assets": self.test, "output": os.path.join(d, "out"), "profile": self.profile, "language": lang,
               "accents": [], "faces": {"fix_local": False, "fix_global": True}}
        if os.path.exists(os.path.join(d, "project.yaml")):
            with open(os.path.join(d, "project.yaml"), encoding="utf-8") as f: yml["spoken"] = (yaml.safe_load(f) or {}).get("spoken") or {}
        _ysave(os.path.join(d, "project.yaml"), yml)
        lang = self._prepare(d, lang, detect=said not in ("ro", "en"))
        words = _jload(os.path.join(d, "work", "words_final.json")); end = _jload(os.path.join(d, "work", "edl.json"))["END"]
        t0, t1, acc = pick_window(words, end)
        if acc:
            with open(os.path.join(d, "project.yaml"), encoding="utf-8") as f: yml = yaml.safe_load(f)
            yml["accents"] = [acc]; _ysave(os.path.join(d, "project.yaml"), yml)
        f0, f1 = pick_full_window(words, end)
        _jsave(os.path.join(d, "prep.json"), {"t0": t0, "t1": t1, "accent": acc, "fps": 25, "fmt": fmt_of(src), "language": lang, "pace": speech_pace(words, end),
                                              "transcript": " ".join(w["w"] for w in words), "full": {"t0": f0, "t1": f1}})

    def _do_window(self, clip):
        """the full-preview window as its own project: cut, prepared, and its cutout computed once for every variant"""
        d = self._proj(clip)
        if not os.path.exists(os.path.join(d, "prep.json")): self._do_prep(clip)
        if os.path.exists(os.path.join(d, "full", "window.json")): self.window[clip] = {"state": "ready"}; return
        self.window[clip] = {"state": "running"}
        with _one_at_a_time(os.path.join(d, ".windowing")):          # not the lock of the transcript: whoever waits for the words has them already
            if not os.path.exists(os.path.join(d, "full", "window.json")): self._make_window(d)
        self.window[clip] = {"state": "ready"}

    def _make_window(self, d):
        prep = _jload(os.path.join(d, "prep.json")); win = prep.get("full")
        if not win:
            words = _jload(os.path.join(d, "work", "words_final.json")); win = dict(zip(("t0", "t1"), pick_full_window(words, _jload(os.path.join(d, "work", "edl.json"))["END"])))
            prep["full"] = win; _jsave(os.path.join(d, "prep.json"), prep)
        with open(os.path.join(d, "project.yaml"), encoding="utf-8") as f: py = yaml.safe_load(f)
        fd = os.path.join(d, "full"); os.makedirs(os.path.join(fd, "work"), exist_ok=True)
        src = os.path.join(fd, "window.mov")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{win['t0']:.3f}", "-i", py["source"], "-t", f"{win['t1'] - win['t0']:.3f}", "-map", "0:v:0", "-map", "0:a:0?",
                        "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", "25", "-c:a", "pcm_s24le", src], check=True)
        _ysave(os.path.join(fd, "project.yaml"), {"name": "window", "source": src, "assets": self.test, "output": os.path.join(fd, "out"), "profile": self.profile,
                                                   "language": py.get("language", "ro"), "accents": py.get("accents") or [], "spoken": py.get("spoken") or {},
                                                   "faces": {"fix_local": False, "fix_global": True}})
        self._prepare(fd, py.get("language", "ro"))
        env = dict(os.environ, FYEM_PROJECT=fd, PYTHONPATH=ENGINE + os.pathsep + os.environ.get("PYTHONPATH", ""))
        r = subprocess.run([sys.executable, "-c", "import timeline as TL; open('matte_runs.txt', 'w', encoding='utf-8').write(' '.join(r['id'] for r in TL.RUNS))"],
                           cwd=os.path.join(fd, "work"), env=env, capture_output=True, text=True)
        if r.returncode: raise RuntimeError("listing the shots failed:\n" + r.stderr[-400:])
        self._run(fd, MATTES)                       # every shot of the window gets its cutout, once
        words = _jload(os.path.join(fd, "work", "words_final.json")); end = _jload(os.path.join(fd, "work", "edl.json"))["END"]
        _jsave(os.path.join(fd, "window.json"), {"t0": win["t0"], "t1": win["t1"], "end": end, "accent": accent_in(words, 0, end), "words": words})

    def window_info(self, clip=None):
        c = clip or (self.clip_for() or {}).get("name")
        p = os.path.join(self._proj(c), "full", "window.json") if c else None
        return _jload(p) if p and os.path.exists(p) else None

    def _do_full(self, key, spec):
        dst = os.path.join(self.out, key + ".mp4")
        if os.path.exists(dst): self.full[key] = {"state": "done", "url": f"/preview/{key}.mp4"}; return
        self.full[key] = {"state": "running"}
        with _one_at_a_time(os.path.join(self._proj(spec["clip"]), ".rendering")): self._render_full(key, spec, dst)

    def _render_full(self, key, spec, dst):
        clip = spec["clip"]; d = self._proj(clip); fd = os.path.join(d, "full")
        if not os.path.exists(os.path.join(fd, "window.json")): self._do_window(clip)
        win = _jload(os.path.join(fd, "window.json")); style = spec["style"]; work = os.path.join(fd, "work")
        pop = ((style.get("preferences") or {}).get("pop_density") or "rare") != "none"
        code = edit_py(spec["graphic"], win["words"], win["end"], (style.get("rhythm") or {}).get("key_zoom", "none"), pop)
        with open(os.path.join(fd, "edit.py"), "w", encoding="utf-8") as f: f.write(code)
        gkey = hashlib.sha1((code + json.dumps({k: v for k, v in style.items() if k not in GFX_INDEPENDENT}, sort_keys=True)).encode()).hexdigest()
        gk = os.path.join(work, ".gfx_key"); same = os.path.exists(gk) and open(gk, encoding="utf-8").read() == gkey
        if os.path.exists(gk): os.remove(gk)
        self._run(fd, None, style, "captions" if same else "graphics", "master")
        with open(gk, "w", encoding="utf-8") as f: f.write(gkey)
        a, b = 0, int(round(win["end"] * 25))
        if spec.get("short"):                       # an eye-test pair: SHORT seconds
            with open(os.path.join(fd, "project.yaml"), encoding="utf-8") as f: marked = (yaml.safe_load(f) or {}).get("accents") or []
            t = short_start(spec["short"], spec["graphic"], dict(win, accent=marked[0] if marked else win.get("accent"))); a, b = int(round(t * 25)), min(b, int(round((t + SHORT) * 25)))
        env = dict(os.environ, FYEM_PROJECT=fd, PYTHONPATH=ENGINE + os.pathsep + os.environ.get("PYTHONPATH", ""), FYEM_STYLE=json.dumps(style, ensure_ascii=False), FYEM_FAST_CLIP="1")
        big = os.path.join(fd, "variant.mp4")
        _compose(work, env, a, b, big)
        os.makedirs(self.out, exist_ok=True); w, h = probe(big); sc = "540:960" if h > w else "960:540"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", big, "-ss", f"{a / 25:.3f}", "-t", f"{(b - a) / 25:.3f}", "-i", os.path.join(work, "master.wav"),
                        "-map", "0:v", "-map", "1:a", "-vf", f"scale={sc}:flags=lanczos", "-c:v", "libx264", "-crf", "24", "-preset", "fast", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", dst + ".part.mp4"], check=True)
        os.replace(dst + ".part.mp4", dst)
        self.full[key] = {"state": "done", "url": f"/preview/{key}.mp4"}

    def _do_render(self, jid, clip, step, option, fmt):
        self.jobs[jid] = {"state": "running"}
        d = self._proj(clip)
        if not os.path.exists(os.path.join(d, "prep.json")): self._do_prep(clip)
        prep = _jload(os.path.join(d, "prep.json"))
        style, warn = style_for(step, option, fmt, self.answers(), self.profile)
        t0, t1 = prep["t0"], prep["t1"]; mode = (style.get("rhythm") or {}).get("key_zoom", "none")
        ideas = [] if mode == "none" else ([{"t0": t0 + 1.2, "t1": t0 + 3.4}] if mode == "punch_in" else [{"t0": t0 + 0.3, "t1": t1 - 0.3}])
        key = hashlib.sha1(json.dumps([clip, os.path.getsize(os.path.join(self.test, clip)), style, ideas, t0, t1], sort_keys=True).encode()).hexdigest()[:16]
        dst = os.path.join(self.out, key + ".mp4")
        if not os.path.exists(dst):
            os.makedirs(self.out, exist_ok=True); work = os.path.join(d, "work"); big = os.path.join(d, "clip.mp4")
            _jsave(os.path.join(work, "windows.json"), {"bg": [], "broll": []}); _jsave(os.path.join(work, "key_ideas.json"), ideas)
            env = dict(os.environ, FYEM_PROJECT=d, PYTHONPATH=ENGINE, FYEM_STYLE=json.dumps(style))
            a, b = round(t0 * 25), round(t1 * 25)
            for cmd in (["captions.py"], ["compose.py", "--frames", f"{a}:{b}", "--clip", big]):
                r = subprocess.run([sys.executable, os.path.join(ENGINE, cmd[0])] + cmd[1:], cwd=work, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
                if r.returncode: raise RuntimeError(f"{cmd[0]} failed:\n" + (r.stdout + r.stderr)[-500:])
            w, h = probe(big); sc = "432:768" if h > w else "768:432"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", big, "-an", "-vf", f"scale={sc}:flags=lanczos", "-c:v", "libx264", "-crf", "29", "-preset", "fast",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst + ".part.mp4"], check=True)
            os.replace(dst + ".part.mp4", dst)
        self.jobs[jid] = {"state": "done", "url": f"/preview/{key}.mp4", "warnings": warn}


def _merge(a, b):
    out = copy.deepcopy(a or {})
    for k, v in (b or {}).items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def prepare(profile, window=True):
    """everything the page needs from the clips, here and now: transcript, faces and (window) the cutout; -> [errors]. Safe to run twice"""
    import taste as TS
    if ENGINE not in sys.path: sys.path.insert(1, ENGINE)
    pv = Previews(profile, lambda: TS.answers_of(profile), work=False); pv.full_wanted = window; pv.ensure_prep(); pv.drain()
    return [f"{c}: {x['error']}" for part in (pv.prep, pv.window) for c, x in part.items() if x.get("state") == "error"]


if __name__ == "__main__" and "--prepare" in sys.argv:       # started in the background by ./fyem materials, while the creator looks for screenshots
    print("\n".join(prepare(os.path.abspath(sys.argv[1])))); raise SystemExit

if __name__ == "__main__":       # maintainer check: python engine/onboard/previews.py <profile> [direction id] -> renders that direction's full preview
    import taste
    prof = os.path.abspath(sys.argv[1]); did = sys.argv[2] if len(sys.argv) > 2 else None
    sys.path.insert(0, ENGINE)
    pv = Previews(prof, lambda: taste.answers_of(prof), work=False)
    for c in pv.clips():
        if not os.path.exists(os.path.join(pv._proj(c), "prep.json")): print("preparing", c, flush=True); pv._do_prep(c)
        if not os.path.exists(os.path.join(pv._proj(c), "full", "window.json")): print("window + mattes", c, flush=True); t = time.time(); pv._do_window(c); print(f"  {time.time() - t:.0f} s")
    d = taste.directions(prof) or taste.draft_directions(prof)
    for x in d["directions"]:
        if did and x["id"] != did: continue
        st, g = taste.direction_spec(d, x["id"]); r = pv.full_request(st, g); t = time.time()
        if r["state"] != "done":
            item = pv.q.get(); pv._do_full(item[1], item[2])
        print(x["id"], pv.full[r["key"]], f"{time.time() - t:.0f} s", os.path.join(pv.out, r["key"] + ".mp4"), flush=True)
