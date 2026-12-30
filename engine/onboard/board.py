"""The onboarding storyboard (docs/ONBOARDING.md, step V8): their next video as eight photos of their own clip, in order (four scenes: them, then
the idea on screen), and the options of every category (board.yaml): the look, its backgrounds and marks, captions, colour, how much graphics,
the camera, sound, and the small moments they keep. The page shows photos, never videos. The AI writes <profile>/taste/storyboard.yaml (the four scenes and what it recommends);
the page adds `choice`. The choice is what goes into style.yaml and what the eye test stays inside.

  scenes:     [{role: hook|point|example|ending, at: "a word said in the preview window", title: "≤4 words", points: ["…"], number: "3x"}]
  recommend:  {graphics: cards, surface: grid, text: serif, colour: brand, amount: few, marks: marker, motion: push, sound: moves,
               tone: both, moments: [tags, corners, ...],      (moments: the ones to keep; without it: all of them)
               extras: [illustrations]}                        (only a hint on the page: nothing of it is chosen until they choose)
  why:        {text: "one line, in their language", ...}
  fixes:      [[iutub, YouTube]]                          (optional: a word of the window the transcript misheard, and how it is written)
  choice:     (the page)"""
import os, re
import yaml
import taste as TS

HERE = os.path.dirname(os.path.abspath(__file__))
ROLES = ("hook", "point", "example", "ending")
ICONS = ("bulb", "gear", "star")


_table = {}


def table():
    """board.yaml, read once while it does not change (the page asks for a dozen options at a time); don't change what it returns"""
    f = os.path.join(HERE, "board.yaml"); k = os.path.getmtime(f)
    if k not in _table:
        _table.clear()
        with open(f, encoding="utf-8") as fh: _table[k] = yaml.safe_load(fh)
    return _table[k]


def categories(): return table()["categories"]


LATER = {"amount", "surface", "tone", "marks", "sound", "moments", "extras"}      # categories added after the first profiles were made: a storyboard without them stays valid
UNSEEN = {"motion", "sound", "moments", "extras", "tone"}       # the eye test does not depend on them: a change here keeps its answers


def _multi(cid): return any(c["id"] == cid and c.get("multi") for c in categories())
def _opt_in(cid): return any(c["id"] == cid and c.get("opt_in") for c in categories())      # nothing of it is chosen until they choose
def extras(p): v = (chosen(p) or {}).get("extras"); return v if isinstance(v, list) else None      # what they said yes to; None: never asked


def valid(cid, v):
    """v is an answer of this category: one option, or a list of them where several can be chosen"""
    known = ids()[cid]; return isinstance(v, list) and all(x in known for x in v) if _multi(cid) else isinstance(v, str) and v in known


def named(cid, v, lang="ro"):
    """an answer in words, for their document"""
    if not isinstance(v, list): return TS._t((option(cid, v) or {}).get("label"), lang)
    if len(v) == len(ids()[cid]) and not _opt_in(cid): return "toate" if lang == "ro" else "all of them"
    return ", ".join(TS._t((option(cid, x) or {}).get("label"), lang) for x in v) or ("niciunul" if lang == "ro" else "none")


def valid_choice(x):
    """a whole choice, as the page sends it"""
    return isinstance(x, dict) and set(x) == set(ids()) and all(valid(k, v) for k, v in x.items())


def offered(cat): return [o for o in cat["options"] if not o.get("retired")]


def looks(): return [o["id"] for c in categories() if c["id"] == "graphics" for o in offered(c)]


def ids(): return {c["id"]: [o["id"] for o in c["options"]] for c in categories()}


def option(cat, oid):
    for c in categories():
        if c["id"] == cat:
            for o in c["options"]:
                if o["id"] == oid: return o
    return None


def path(p): return TS.tfile(p, "storyboard.yaml")


def load(p):
    d = TS.load(path(p))
    return d if isinstance(d, dict) else None


def validate(d, p=None):
    bad = []; known = ids()
    sc = (d or {}).get("scenes")
    if not isinstance(sc, list) or [s.get("role") if isinstance(s, dict) else None for s in sc] != list(ROLES):
        return [f"storyboard.yaml: `scenes:` must be exactly four, in this order: {', '.join(ROLES)}"]
    for s in sc:
        w = f"storyboard.yaml {s['role']}"
        if not str(s.get("at") or "").strip(): bad.append(f"{w}: needs `at` (a word they say in the preview window)")
        title = str(s.get("title") or "").strip()
        if not title: bad.append(f"{w}: needs `title` (up to 4 words, their words)")
        elif len(title.split()) > 5 or len(title) > 34: bad.append(f"{w}: title is too long to read on a phone (up to 4 words)")
        pts = s.get("points")
        if not isinstance(pts, list) or not 2 <= len(pts) <= 3 or not all(str(x).strip() and len(str(x)) <= 22 for x in pts): bad.append(f"{w}: needs `points`: 2-3 short labels (schemes and lists join them)")
    fx = d.get("fixes") or []
    if not isinstance(fx, list) or not all(isinstance(x, list) and len(x) == 2 and all(str(y).strip() and " " not in str(y).strip() for y in x) for x in fx): bad.append("storyboard.yaml fixes: a list of [heard, right], one word each")
    rec = d.get("recommend") or {}
    for cat, opts in known.items():
        if not valid(cat, rec.get(cat)) and not (cat in LATER and cat not in rec):
            bad.append(f"storyboard.yaml recommend.{cat}: one of {', '.join(o['id'] for o in next(c for c in categories() if c['id'] == cat)['options'] if not o.get('retired'))}")
    ch = d.get("choice")
    if ch:
        for cat, opts in known.items():
            if not valid(cat, ch.get(cat)) and not (cat in LATER and cat not in ch): bad.append(f"storyboard.yaml choice.{cat}: not an option")
    return bad


def ready(p):
    d = load(p); return bool(d) and not validate(d, p)


def chosen(p):
    d = load(p); return (d.get("choice") if d and not validate(d, p) else None)


def recommended(p, a=None):
    """what the matching recipes would recommend (the AI's starting point)"""
    a = TS.answers_of(p) if a is None else a; c = TS.context(p, a); t = table()
    ranked = sorted(enumerate(TS.recipes()), key=lambda ir: (-TS.recipe_score(ir[1], c), ir[0]))
    if not ranked or TS.recipe_score(ranked[0][1], c) <= 0: return dict(t["default"])          # nothing speaks for one of them
    for _, r in ranked:
        if r["id"] in t["by_recipe"]: return dict(t["by_recipe"][r["id"]])
    return dict(t["default"])


def full(x, ch=False):
    """a choice (or a recommendation) with the categories it was made without"""
    d = {**{k: table()["default"][k] for k in LATER if not _multi(k)}, "moments": list(table()["all_moments"]), "extras": []}
    return {**d, **({"amount": "more", "sound": "moves"} if ch else {}), **(x or {})}      # ch: what was there before there was a choice


def draft(p, a=None):
    """a filled skeleton for the AI to make theirs: the words come from the clip's preview window"""
    words = []
    for it in TS.index(p, False).get("items", []):
        if it["kind"] != "clip": continue
        win = it.get("window") or {}
        words = [w["w"].strip(" .,!?:;") for w in TS.clip_words(p, it["name"]) if w["s"] >= win.get("t0", 0) - 0.01 and w["e"] <= win.get("t1", 1e9) + 0.01]
        break
    pick = lambda i: words[min(len(words) - 1, i)] if words else "cuvânt"
    n = len(words)
    scenes = [{"role": r, "at": pick(int(n * f)), "title": pick(int(n * f)), "points": [pick(int(n * f) + 1), pick(int(n * f) + 2)]} for r, f in zip(ROLES, (0.0, 0.3, 0.55, 0.8))]
    return {"scenes": scenes, "recommend": {**recommended(p, a), "moments": list(table()["all_moments"]), "extras": []}, "why": {k: "…" for k in ids()}}


def draft_pairs(p, a=None):
    """six questions the screenshots rarely answer, for the AI to make theirs: accent, graphics, half or full screen (or an underline), size, how
    many words at once, the word that matters. Only what a photo can show: the camera and the sounds are chosen on the look page"""
    a = TS.answers_of(p) if a is None else a; ro = TS.lang_of(p, a) == "ro"; L = lambda r, e: r if ro else e
    words = []
    for it in TS.index(p, False).get("items", []):
        if it["kind"] == "clip":
            win = it.get("window") or {}; words = [w["w"] for w in TS.clip_words(p, it["name"]) if w["s"] >= win.get("t0", 0) - 0.01 and w["e"] <= win.get("t1", 1e9) + 0.01]; break
    sent = words[:9] or L("aici vine o propoziție din clip", "here goes a sentence from the clip").split()
    end = next((i + 1 for i, w in enumerate(sent) if i >= 2 and w[-1:] in ".?!"), len(sent)); sent = sent[:end]
    big, small = (64, 50) if a.get("A2") == "16:9" else (96, 74); q = L("Care e mai mult tu?", "Which one is more you?")
    ab = lambda i, axis, la, sa, lb, sb, why, ga=None: {"id": f"P{i:02d}", "axis": axis, "question": q, "a": {"label": la, **({"style": sa} if sa else {}), **({"graphic": ga} if ga else {})},
                                                       "b": {"label": lb, **({"style": sb} if sb else {})}, "predict": "a", "because": why}
    d = load(p) or {}; rec = full(d.get("choice") or d.get("recommend") or recommended(p, a)); hook = next(iter(d.get("scenes") or []), {})
    card = lambda place: {"kind": "look", "look": "cards", "do": "title", "place": place, "text": hook.get("title") or " ".join(words[:3]) or "…", "at": hook.get("at")}
    third = (dict(ab(3, "layout", L("jumătate de ecran, cu tine", "half a screen, with you"), None, L("ecran plin", "full screen"), None, "…", card("split")), b={"label": L("ecran plin", "full screen"), "graphic": card("full")})
             if rec["graphics"] == "cards" else ab(3, "marks", L("doar italic", "only italic"), {"captions": {"accent_style": "italic"}}, L("subliniat de mână", "underlined by hand"), {"captions": {"accent_style": "marker_underline"}}, "…"))
    return {"pairs": [
        ab(1, "emphasis", L("cuvântul în culoare", "the word in colour"), {"captions": {"accent_style": "color"}}, L("cuvântul evidențiat", "the word highlighted"), {"captions": {"accent_style": "highlight"}}, "…"),
        ab(2, "density", L("doar tu", "only you"), None, L("cu grafică", "with a graphic"), None, "…", "none"),
        third,
        ab(4, "length", L("toată fraza", "the whole phrase"), {"captions": {"max_words": 5, "max_chars": 26}}, L("două cuvinte", "two words"), {"captions": {"max_words": 2, "max_chars": 16}}, "…"),
        ab(5, "size", L("litere mari", "big letters"), {"captions": {"size": big}}, L("litere mai mici", "smaller letters"), {"captions": {"size": small}}, "…"),
        {"id": "P06", "kind": "word", "axis": "words", "question": L("Ce cuvânt contează aici?", "Which word matters here?"), "sentence": " ".join(sent), "predict": max(sent, key=len).strip(" .,!?:;„”\"")}]}


def option_style(cat, oid, p, a):
    """style.yaml overrides of one option for this profile"""
    import compile as CP
    o = option(cat, oid) or {}; st = {}
    if o.get("picks"):
        base = CP.compile_all(p, a, taste=False)[0]
        st = TS._diff(base, CP.compile_all(p, TS.apply_picks(a, o["picks"]), taste=False)[0])
    st = TS.merge(st, o.get("style") or {})
    if "colour" in o: st = TS.merge(st, TS.colour_style(o["colour"], p, a))
    return st


def style_of(p, choice, a=None):
    a = TS.answers_of(p) if a is None else a; st = {}
    for c in categories():
        if not c.get("multi"): st = TS.merge(st, option_style(c["id"], (choice or {}).get(c["id"]), p, a))
    kept = (choice or {}).get("moments")
    if isinstance(kept, list) and set(kept) != set(table()["all_moments"]): st = TS.merge(st, {"graphics": {"moments": [m for m in table()["all_moments"] if m in kept]}})      # all of them: nothing to write, new ones join later
    yes = (choice or {}).get("extras")
    if isinstance(yes, list):                                    # what they said yes to: plain style values, and the names of the pages a video may use
        for o in yes: st = TS.merge(st, option_style("extras", o, p, a))
        st = TS.merge(st, {"graphics": {"extras": [o for o in ids()["extras"] if o in yes and not (option("extras", o) or {}).get("style")]}})
    fam, amount = option("graphics", (choice or {}).get("graphics")) or {}, option("amount", (choice or {}).get("amount")) or {}
    st = TS.merge(st, {"preferences": {"graphics_family": (choice or {}).get("graphics")}})
    if fam.get("look"): st = TS.merge(st, {"graphics": {"look": fam["look"]}})
    if "amount" in amount: st = TS.merge(st, {"graphics": {"amount": amount["amount"]}})
    return st


def _graphic(kind, s):
    """one graphic of a scene of the retired families, in the vocabulary previews.py draws"""
    title, pts, num = str(s.get("title") or ""), [str(x) for x in s.get("points") or []], str(s.get("number") or "").strip()
    if kind == "banner": return {"kind": "banner", "text": title}
    if kind == "points": return {"kind": "banner", "text": title}
    if kind == "number": return {"kind": "bigstat", "text": num, "label": pts[0] if pts else title} if num else {"kind": "banner", "text": pts[0] if pts else title}
    if kind == "title": return {"kind": "title", "text": title, "sub": pts[0] if pts else None}
    if kind == "search": return {"kind": "search", "text": title}
    if kind == "layout": return {"kind": "layout", "mode": "split", "bg": "dark"}
    return {"kind": kind, "items": [{"icon": ICONS[i % len(ICONS)], "label": x} for i, x in enumerate(pts or [title])]}      # flow, icon_list


def _stars(title):
    """the last words of a title are the key ones (the cards set *them* larger, in italic)"""
    w = title.split(); n = (len(w) + 1) // 2 if len(w) > 2 else len(w); return " ".join(w[:-n] + ["*" + " ".join(w[-n:]) + "*"]) if w else title


def _look(o, s):
    """what a look draws in a scene: the opening is a title, the idea its points, the example a number (only one they say) or, on cards, a clipping
    with their own sentence, then the ending"""
    title, pts, num = str(s.get("title") or ""), [str(x) for x in s.get("points") or []], str(s.get("number") or "").strip()
    g = {"kind": "look", "look": o["look"]}; cards = o["look"] == "cards"; place = (o.get("places") or {}).get(s["role"])
    if place: g["place"] = place
    if cards: title = _stars(title)
    if s["role"] == "point": return dict(g, do="points", items=pts or [title])
    if s["role"] == "example" and num: return dict(g, do="number", text=num, label=pts[0] if pts else title)
    if s["role"] == "example" and cards: return dict(g, do="headline", said_at=s.get("at"))      # the sentence they say there, with a highlighter
    return dict(g, do="ending" if s["role"] == "ending" else "title", text=title)


def graphics(d, family, amount=None):
    """[{at, role, title, draw: [graphics]}] for the four scenes in one graphics family; amount: which scenes hold one (None: all of them)"""
    o = option("graphics", family) or option("graphics", "depth"); am = option("amount", amount); on = am["scenes"] if am else ROLES
    if o.get("look"): return [{"role": s["role"], "at": s["at"], "title": s.get("title"), "draw": [_look(o, s)] if s["role"] in on else []} for s in d["scenes"]]
    fam = {r: v for r, v in o["scenes"].items() if r in on}
    return [{"role": s["role"], "at": s["at"], "title": s.get("title"), "draw": [_graphic(k, s) for k in fam.get(s["role"]) or []]} for s in d["scenes"]]


T_ = {"ro": {"call": ("Un client", "te sună acum"), "slider": "cuvinte spuse în clip", "waves": ("vocea ta", "copia ei"), "network": "cadre în clipul tău"},
      "en": {"call": ("A client", "is calling you"), "slider": "words said in the clip", "waves": ("your voice", "its copy"), "network": "frames in your clip"}}


def moment(m, d, lang="ro"):
    """a small moment as previews.py draws it, with their own words; the figures are true ones (this year, their clip), never made up"""
    import datetime
    w = T_.get(lang, T_["ro"]); pts = []
    for s in d["scenes"]:
        for x in [str(q) for q in s.get("points") or []]:
            if x not in pts: pts.append(x)
    say = lambda x: set(re.findall(r"\w+", x.lower())); short = sorted(pts, key=len); pts = [x for x in pts if not any(say(y) <= say(x) for y in short if y != x and len(y) <= len(x))]      # "planul de luni" says nothing new next to "planul"
    g = {"kind": "moment", "do": m}
    if m == "tags": return dict(g, items=(sorted(pts, key=len)[:2] or [str(d["scenes"][0]["title"])]))
    if m == "call": return dict(g, text=w["call"][0], sub=w["call"][1])
    if m == "send": return dict(g, items=["photo", "disk"])
    if m == "fill": return dict(g, share=0.7)
    if m == "roll": y = datetime.date.today().year; return dict(g, items=[str(y), str(y + 1)])
    if m == "slider": return dict(g, label=w["slider"])                    # counted by previews.py
    if m == "ring":
        top = str(d["scenes"][0]["title"]); u = [x for x in pts if x != top]
        for s in d["scenes"][1:]:                                    # a circle needs three names: their titles fill it up
            if len(u) < 3 and s["title"] and str(s["title"]).lower() not in [x.lower() for x in u + [top]]: u.append(str(s["title"]))
        return dict(g, text=top, items=(u + [w["waves"][0], w["call"][0]])[:max(3, min(4, len(u)))])
    if m == "waves": return dict(g, items=list(w["waves"]))
    if m == "network": return dict(g, label=w["network"])
    return g


def moment_scenes(d, lang="ro", batch=4):
    """the photos of the small moments: [[(id, scene for previews.board_request)]], a few in each job so that the first ones are there soon"""
    al = [(m, {"role": m, "at": None, "title": None, "draw": [moment(m, d, lang)]}) for m in table()["all_moments"]]; return [al[i:i + batch] for i in range(0, len(al), batch)]


X_ = {"ro": {"": ("numele *seriei tale*", "episodul 1"), "tall_title": ("videoului tău", "titlul"), "side_number": ("1", "episodul"), "passing_word": (None, None)},
      "en": {"": ("the name of *your series*", "episode 1"), "tall_title": ("your video", "the title of"), "side_number": ("1", "episode"), "passing_word": (None, None)}}      # None: the word they stress in their clip
def extra_scenes(p, lang="ro", batch=4):
    """the photos of what comes only if they like it: [[(id, scene for previews.board_request)]], a few in each job; the captions ones are photos of them talking (server.option_photos)"""
    x = X_.get(lang, X_["ro"]); t = lambda i: x.get(i, x[""])
    al = [(o["id"], {"role": o["id"], "at": None, "title": None, "draw": [{"kind": "extra", "do": o["id"], "text": t(o["id"])[0], "sub": t(o["id"])[1]}]}) for o in _extras(p) if extra_photo(o) == "scene"]
    return [al[i:i + batch] for i in range(0, len(al), batch)]


def extra_photo(o):
    """how the page shows an option of `extras`: scene = a photo of their clip with it | near = their captions, from nearer | until, two, waves (board.yaml)"""
    return o.get("photo") or ("near" if (o.get("style") or {}).get("captions") else "scene")


def _music(p): d = os.path.join(p, "music"); return os.path.isdir(d) and any(x.lower().endswith((".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg")) for x in os.listdir(d))
def _extras(p): return [o for c in categories() if c["id"] == "extras" for o in offered(c) if not (o.get("portrait") and TS.answers_of(p).get("A2") == "16:9") and not (o.get("needs") == "music" and not _music(p))]


NEAR = ("tags", "corners", "send", "call", "fill")      # what stands around them while they talk, for the photos of the board
def near(choice):
    """{role: moment}: which photos of them talking also show a small moment they kept: one with a few graphics, two with more"""
    kept = [m for m in NEAR if m in (choice.get("moments") if isinstance(choice.get("moments"), list) else table()["all_moments"])]; n = {"few": 1, "more": 2}.get(choice.get("amount"), 0)
    return dict(zip(("example", "point")[:n], kept))


def frames(choice):
    """the eight photos of the board, in order: for each scene them, then the idea on screen (or them again, when this scene holds no graphic)
    -> [{role, kind: you | around | room | split | full | graphic, draw: the scene's graphic is on it, moment?: a small one is}]"""
    o = option("graphics", choice.get("graphics")) or option("graphics", "depth"); on = (option("amount", choice.get("amount")) or {"scenes": ROLES})["scenes"]; out = []
    small = near(choice)
    for r in ROLES: out += [{"role": r, "kind": "around", "draw": False, "moment": small[r]} if r in small else {"role": r, "kind": "you", "draw": False}, {"role": r, "kind": (o.get("places") or {}).get(r) or ("room" if o.get("look") == "depth" else "graphic"), "draw": True} if r in on else {"role": r, "kind": "you", "draw": False}]
    return out


def choose(p, choice):
    d = load(p)
    if not d or validate(d, p): raise ValueError("the storyboard is not ready")
    if not valid_choice(choice): raise ValueError("pick one option in each category")
    f = TS.tfile(p, "choices.yaml")
    seen = lambda x: {k: v for k, v in full(x, True).items() if k not in UNSEEN}
    if d.get("choice") and seen(d["choice"]) != seen(choice) and os.path.exists(f): os.remove(f)      # the eye test was taken inside the other look
    d["choice"] = dict(choice)
    TS.save(path(p), d, HEAD)
    return d


HEAD = "# hand-off 1 (AI): the four scenes of the client's storyboard and the recommended looks. The page adds `choice`.\n"


def public(p, lang="ro"):
    """the board as the page draws it"""
    d = load(p)
    bad = validate(d, p) if d else ["storyboard.yaml is not written yet"]
    if bad: return {"ready": False, "problems": bad}
    why = d.get("why") or {}; ch = d.get("choice"); rec = full(d["recommend"]); kept = {(k, v) for k, v in (ch or {}).items() if isinstance(v, str)}        # what is no longer offered stays for whoever chose it
    hint = {c["id"]: rec[c["id"]] for c in categories() if c.get("opt_in")}; rec.update({k: [] for k in hint}); shown = {o["id"] for o in _extras(p)}      # recommended is not chosen: they say yes themselves
    for k, v in rec.items():
        if isinstance(v, str) and (option(k, v) or {}).get("retired") and (k, v) not in kept: rec[k] = table()["default"][k]
    return {"ready": True, "choice": full(ch, True) if ch else None, "recommend": rec, "hint": hint,
            "scenes": [{"role": s["role"], "title": s["title"], "at": s["at"]} for s in d["scenes"]],
            "categories": [{"id": c["id"], "label": TS._t(c["label"], lang), "what": TS._t(c.get("what"), lang), "why": TS._t(why.get(c["id"]), lang), "show": c.get("show") or "swatch", "only": c.get("only"), "any": c.get("any"), "opt_in": bool(c.get("opt_in")), "more": bool(c.get("more")), "multi": bool(c.get("multi")), "help": TS._t(c.get("help"), lang),
                            "options": [{"id": o["id"], "label": TS._t(o["label"], lang), "note": TS._t(o.get("note"), lang), "swatch": _swatch(o, p), **_shown(c, o)} for o in c["options"]
                                        if (o.get("colour") != "images" or TS.image_accent(p)) and (c["id"] != "extras" or o["id"] in shown) and (not o.get("retired") or (c["id"], o["id"]) in kept)]} for c in categories()]}


def _shown(c, o):
    """what the page needs to show an option without rendering anything"""
    if c.get("show") == "backgrounds": return {"photos": [f"/library/backgrounds/{b}.jpg" for b in o["style"]["graphics"]["backgrounds"]]}
    if c.get("show") == "tone": return {"tones": o["tones"]}
    if c.get("show") == "extras": return {"photo": extra_photo(o), "near": extra_photo(o) == "near"}      # about the letters: their photo is shown from nearer
    if c.get("show") == "marks": return {"photos": [f"/library/marks/{o['id']}.jpg"]}
    if c.get("show") == "camera": return {"zoom": o.get("zoom") or [1.0]}
    if c.get("show") == "amount": return {"holds": [f["draw"] for f in frames({"graphics": "depth", "amount": o["id"]})]}
    if c.get("show") == "sound": return {"hear": [f"/library/sounds/{x}.wav" for x in o.get("hear") or []]}
    return {}


def _swatch(o, p):
    col = o.get("colour")
    if col is None: return None
    if isinstance(col, dict): return col.get("accent")
    if col == "mono": return "#ffffff"
    if col == "images": return TS.image_accent(p)
    return (TS.answers_of(p).get("A5") or {}).get("color_accent") or "#ffd600"
