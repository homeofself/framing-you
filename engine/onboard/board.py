"""The onboarding storyboard (docs/ONBOARDING.md, step V8): one short board made from the client's own clip, four scenes, and the options of
five categories (board.yaml): text, graphics (the looks), how much graphics, motion, colour. The AI writes <profile>/taste/storyboard.yaml (the four scenes and what it recommends); the page adds
`choice`. The choice is what goes into style.yaml and what the eye test stays inside.

  scenes:     [{role: hook|point|example|ending, at: "a word said in the preview window", title: "≤4 words", points: ["…"], number: "3x"}]
  recommend:  {text: serif, graphics: paper, amount: few, motion: calm, colour: brand}
  why:        {text: "one line, in their language", ...}
  choice:     (the page)"""
import os
import yaml
import taste as TS

HERE = os.path.dirname(os.path.abspath(__file__))
ROLES = ("hook", "point", "example", "ending")
ICONS = ("bulb", "gear", "star")


def table():
    with open(os.path.join(HERE, "board.yaml"), encoding="utf-8") as f: return yaml.safe_load(f)


def categories(): return table()["categories"]


LATER = {"amount"}               # categories added after the first profiles were made: a storyboard without them stays valid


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
    rec = d.get("recommend") or {}
    for cat, opts in known.items():
        if rec.get(cat) not in opts and not (cat in LATER and cat not in rec):
            bad.append(f"storyboard.yaml recommend.{cat}: one of {', '.join(o['id'] for o in next(c for c in categories() if c['id'] == cat)['options'] if not o.get('retired'))}")
    ch = d.get("choice")
    if ch:
        for cat, opts in known.items():
            if ch.get(cat) not in opts and not (cat in LATER and cat not in ch): bad.append(f"storyboard.yaml choice.{cat}: not an option")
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
    return {"scenes": scenes, "recommend": recommended(p, a), "why": {k: "…" for k in ids()}}


def draft_pairs(p, a=None):
    """six questions the screenshots rarely answer, for the AI to make theirs: accent, graphics, movement, sound, size, the word that matters"""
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
    return {"pairs": [
        ab(1, "emphasis", L("cuvântul în culoare", "the word in colour"), {"captions": {"accent_style": "color"}}, L("cuvântul evidențiat", "the word highlighted"), {"captions": {"accent_style": "highlight"}}, "…"),
        ab(2, "density", L("doar tu", "only you"), None, L("cu grafică", "with a graphic"), None, "…", "none"),
        ab(3, "motion", L("camera stă", "the picture stays still"), {"rhythm": {"key_zoom": "none"}}, L("se apropie încet", "it moves in slowly"), {"rhythm": {"key_zoom": "push_in"}}, "…"),
        ab(4, "sound", L("liniște", "silence"), {"preferences": {"pop_density": "none"}}, L("cu un pop", "with a pop"), {"preferences": {"pop_density": "rare"}}, "…"),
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
    for c in categories(): st = TS.merge(st, option_style(c["id"], (choice or {}).get(c["id"]), p, a))
    fam, amount = option("graphics", (choice or {}).get("graphics")) or {}, option("amount", (choice or {}).get("amount")) or {}
    st = TS.merge(st, {"preferences": {"graphics_family": (choice or {}).get("graphics")}})
    if fam.get("look"): st = TS.merge(st, {"graphics": {"look": fam["look"]}})
    if "amount" in amount: st = TS.merge(st, {"graphics": {"amount": amount["amount"]}})
    return st


def _graphic(kind, s):
    """one graphic of a scene, in the vocabulary previews.py draws"""
    title, pts, num = str(s.get("title") or ""), [str(x) for x in s.get("points") or []], str(s.get("number") or "").strip()
    if kind == "banner": return {"kind": "banner", "text": title}
    if kind == "points": return {"kind": "banner", "text": title}
    if kind == "number": return {"kind": "bigstat", "text": num, "label": pts[0] if pts else title} if num else {"kind": "banner", "text": pts[0] if pts else title}
    if kind == "title": return {"kind": "title", "text": title, "sub": pts[0] if pts else None}
    if kind == "search": return {"kind": "search", "text": title}
    if kind == "layout": return {"kind": "layout", "mode": "split", "bg": "dark"}
    return {"kind": kind, "items": [{"icon": ICONS[i % len(ICONS)], "label": x} for i, x in enumerate(pts or [title])]}      # flow, icon_list


def _look(look, s):
    """what a look draws in a scene: the opening is a title, the idea its points, the example a number (only one they say), then the ending"""
    title, pts, num = str(s.get("title") or ""), [str(x) for x in s.get("points") or []], str(s.get("number") or "").strip()
    g = {"kind": "look", "look": look}
    if s["role"] == "point": return dict(g, do="points", items=pts or [title])
    if s["role"] == "example" and num: return dict(g, do="number", text=num, label=pts[0] if pts else title)
    return dict(g, do="ending" if s["role"] == "ending" else "title", text=title)


def graphics(d, family, amount=None):
    """[{at, role, title, draw: [graphics]}] for the four scenes in one graphics family; amount: which scenes hold one (None: all of them)"""
    o = option("graphics", family) or option("graphics", "depth"); am = option("amount", amount); on = am["scenes"] if am else ROLES
    if o.get("look"): return [{"role": s["role"], "at": s["at"], "title": s.get("title"), "draw": [_look(o["look"], s)] if s["role"] in on else []} for s in d["scenes"]]
    fam = {r: v for r, v in o["scenes"].items() if r in on}
    return [{"role": s["role"], "at": s["at"], "title": s.get("title"), "draw": [_graphic(k, s) for k in fam.get(s["role"]) or []]} for s in d["scenes"]]


def choose(p, choice):
    d = load(p)
    if not d or validate(d, p): raise ValueError("the storyboard is not ready")
    known = ids()
    if not isinstance(choice, dict) or set(choice) != set(known) or any(choice[k] not in known[k] for k in known): raise ValueError("pick one option in each category")
    f = TS.tfile(p, "choices.yaml")
    if d.get("choice") and d["choice"] != dict(choice) and os.path.exists(f): os.remove(f)      # the eye test was taken inside the other look
    d["choice"] = dict(choice)
    TS.save(path(p), d, HEAD)
    return d


HEAD = "# hand-off 1 (AI): the four scenes of the client's storyboard and the recommended looks. The page adds `choice`.\n"


def public(p, lang="ro"):
    """the board as the page draws it"""
    d = load(p)
    bad = validate(d, p) if d else ["storyboard.yaml is not written yet"]
    if bad: return {"ready": False, "problems": bad}
    why = d.get("why") or {}; full = lambda x: {**{k: table()["default"][k] for k in LATER}, **x}; ch = d.get("choice"); rec = full(d["recommend"])
    kept = {(ch or {}).get("graphics")}                    # a look that is no longer offered stays for whoever chose it
    if option("graphics", rec["graphics"]).get("retired") and rec["graphics"] not in kept: rec["graphics"] = table()["default"]["graphics"]
    return {"ready": True, "choice": dict({"amount": "more"}, **ch) if ch else None, "recommend": rec,
            "scenes": [{"role": s["role"], "title": s["title"], "at": s["at"]} for s in d["scenes"]],
            "categories": [{"id": c["id"], "label": TS._t(c["label"], lang), "why": TS._t(why.get(c["id"]), lang),
                            "options": [{"id": o["id"], "label": TS._t(o["label"], lang), "note": TS._t(o.get("note"), lang),
                                         "swatch": _swatch(o, p)} for o in c["options"]
                                        if (o.get("colour") != "images" or TS.image_accent(p)) and (not o.get("retired") or o["id"] in kept)]} for c in categories()]}


def _swatch(o, p):
    col = o.get("colour")
    if col is None: return None
    if isinstance(col, dict): return col.get("accent")
    if col == "mono": return "#ffffff"
    if col == "images": return TS.image_accent(p)
    return (TS.answers_of(p).get("A5") or {}).get("color_accent") or "#ffd600"
