"""Matching: the creator's answers in phase B -> "recommended for you" in every step of phase C, plus the one-sentence summary
of what the engine understood (the screen at the end of phase B).

The rules are a table you can edit: engine/matching_rules.yaml. This file only reads them and adds up the weights.

    from matching import recommend
    r = recommend(answers)          # answers = onboarding.json["answers"]
    r["rec"]["C1"]["all"]           # [{"id": "serif", "why": {"ro": ..., "en": ...}, "score": 3}]
    r["rec"]["C3"]["9:16"]          # per-format steps are keyed by format
    r["rec"]["C16"]["density"]      # steps of type "groups" are keyed by group
    r["sentence"]                   # {"ro": "...", "en": "..."} or empty strings when B is still empty
    r["brand"]                      # steps whose look comes from the brand book instead

Every id used in the rules is checked against engine/onboard/steps.py by `validate()` (setup/test_onboard.py runs it)."""
import os, re, sys, unicodedata
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_FILE = os.path.join(HERE, "matching_rules.yaml")
TONE = ("energy", "mood", "visual", "price", "role")
OPS = {"<=": lambda a, b: a <= b, ">=": lambda a, b: a >= b, "<": lambda a, b: a < b, ">": lambda a, b: a > b, "==": lambda a, b: a == b}


def load_rules(path=RULES_FILE):
    return yaml.safe_load(open(path, encoding="utf-8"))


def _steps():
    sys.path.insert(0, os.path.join(HERE, "onboard"))
    try:
        import steps
        return steps
    finally:
        sys.path.pop(0)


def _plain(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn")


def _cmp(value, expr):
    m = re.fullmatch(r"\s*(<=|>=|<|>|==)\s*(-?\d+)\s*", str(expr))
    if not m: raise ValueError(f"bad tone condition: {expr!r}")
    return OPS[m.group(1)](value, int(m.group(2)))


def formats_of(a):
    return {"9:16": ["9:16"], "16:9": ["16:9"], "both": ["9:16", "16:9"]}.get(a.get("A2"), ["9:16"])


def _ctx(a):
    b3, b7, b1 = a.get("B3") or {}, a.get("B7") or {}, a.get("B1") or {}
    return {"tone": {k: int((a.get("B6") or {}).get(k, 0)) for k in TONE}, "length": b7.get("length"), "pace": b7.get("pace"), "density": b7.get("density"),
            "content": set(a.get("B5") or []), "platforms": set(a.get("B4") or []), "domain": b1.get("domain"), "formats": formats_of(a),
            "persona": _plain(" ".join(str(b3.get(k, "")) for k in ("who", "problem", "desire")))}


def holds(when, c):
    """do all the conditions of a rule hold for these answers?"""
    for k, v in (when or {}).items():
        if k == "tone":
            if not all(_cmp(c["tone"][t], e) for t, e in v.items()): return False
        elif k in ("length", "pace", "density"):
            if c[k] not in v: return False
        elif k == "content_any":
            if not c["content"] & set(v): return False
        elif k == "platform_any":
            if not c["platforms"] & set(v): return False
        elif k == "domain_any":
            if c["domain"] not in v: return False
        elif k == "persona_any":
            if not any(_plain(w) in c["persona"] for w in v): return False
        elif k == "format_any":
            if not set(c["formats"]) & set(v): return False
        else:
            raise ValueError(f"unknown condition: {k}")
    return True


def _scope(key, step, fmts):
    """'C3@9:16' -> ('C3', ['9:16']); 'C16.density' -> ('C16', ['density']); 'C5' -> ('C5', all chosen formats or ['all'])"""
    if "@" in key:
        sid, f = key.split("@"); return sid, [f] if f in fmts else []
    if "." in key:
        sid, g = key.split("."); return sid, [g]
    return key, (fmts if step.get("per_format") else ["all"])


def recommend(answers, rules=None, steps=None):
    rules = rules or load_rules(); steps = steps or _steps(); by_id = steps.BY_ID
    c = _ctx(answers); fmts = c["formats"]
    score = {}      # (step, scope, option) -> [total weight, strongest rule weight, why of the strongest rule, rule id]
    fired = []
    def add(key, opt, rule, kind):
        sid, scopes = _scope(key, by_id.get(key.split("@")[0].split(".")[0], {}), fmts)
        for sc in scopes:
            e = score.setdefault((sid, sc, opt), [0.0, -1.0, None, None]); w = float(rule.get("weight", 1)); e[0] += w
            if w > e[1]: e[1], e[2], e[3] = w, rule.get("why"), rule["id"]
    for r in rules["rules"]:
        if not holds(r.get("when"), c): continue
        fired.append(r["id"])
        for key, opt in (r.get("pick") or {}).items(): add(key, opt, r, "pick")
        for key, opts in (r.get("vote") or {}).items():
            for opt in opts: add(key, opt, r, "vote")
    brand = answers.get("A4") or {}; has_brand = bool(brand.get("files") or (brand.get("link") or "").strip())
    skip = set(rules.get("brand_priority") or []) if has_brand else set()
    rec = {}
    by_slot = {}
    for (sid, sc, opt), (tot, _, why, rid) in score.items():
        if sid in skip: continue
        by_slot.setdefault((sid, sc), []).append({"id": opt, "why": why, "score": tot, "rule": rid})
    vmin = float(rules.get("vote_min_weight", 1)); vmax = int(rules.get("vote_max", 3))
    for (sid, sc), items in by_slot.items():
        st = by_id[sid]; order = _order(st, sc)
        items.sort(key=lambda x: (-x["score"], order.get(x["id"], 99)))
        if st["type"] == "cards" and st.get("vote"): items = [x for x in items if x["score"] >= vmin][:vmax]
        else: items = items[:1]
        if items: rec.setdefault(sid, {})[sc] = items
    return {"rec": rec, "brand": sorted(skip), "fired": fired, "sentence": sentence(answers, rec)}


def _order(st, scope):
    opts = (st.get("options_by_format") or {}).get(scope) or st.get("options") or []
    if st["type"] == "groups": opts = next((g["options"] for g in st["groups"] if g["id"] == scope), [])
    return {o["id"]: i for i, o in enumerate(opts)}


# ---------------------------------------------------------------- the summary sentence
TONE_WORDS = {"energy": (("calm", "calm"), ("energic", "energetic")), "mood": (("serios", "serious"), ("jucăuș", "playful")),
              "visual": (("minimalist", "minimal"), ("bogat vizual", "visually rich")), "price": (("premium", "premium"), ("accesibil", "accessible")),
              "role": (("ca expert", "like an expert"), ("prietenos", "friendly"))}
LENGTH = {"s30": ("sub 30 s", "under 30 s"), "s60": ("30–60 s", "30–60 s"), "m3": ("1–3 min", "1–3 min"), "long": ("long form", "long form")}
DENSITY = {"key": ("vizualuri doar pe ideile-cheie", "visuals only on key ideas"), "every": ("un vizual la fiecare idee", "a visual on every idea"),
           "always": ("vizualuri aproape continuu", "visuals almost constantly")}
PLATFORM = {"instagram": "Instagram", "tiktok": "TikTok", "shorts": "YouTube Shorts", "youtube": "YouTube", "linkedin": "LinkedIn", "facebook": "Facebook"}
FAMILY = {"serif": ("serif", "serif"), "sans": ("sans-serif", "sans-serif"), "mono": ("monospațiat", "monospace"), "hand": ("scris de mână", "handwritten")}
LOOK = {"visual": {-1: ("curat", "clean"), -2: ("curat", "clean"), 1: ("bogat", "rich"), 2: ("bogat", "rich")}}


def sentence(a, rec=None):
    """'You speak calmly, like an expert, to busy entrepreneurs, on Instagram, in 30–60 s videos -> a clean, serif style, visuals only on key ideas.'"""
    c = _ctx(a); out = {}
    for li, lang in enumerate(("ro", "en")):
        tone = []
        for k in TONE:
            v = c["tone"][k]
            if v <= -1: tone.append(TONE_WORDS[k][0][li])
            elif v >= 1: tone.append(TONE_WORDS[k][1][li])
        who = ((a.get("B3") or {}).get("who") or "").strip().rstrip(".").split(",")[0].strip()      # 'Antreprenori la început, 28-40 ani' -> 'antreprenori la început'
        who = (who[:70].rsplit(" ", 1)[0] + "…") if len(who) > 70 else who
        plats = [PLATFORM[p] for p in (a.get("B4") or []) if p in PLATFORM]
        left = []
        if tone: left.append(("Vorbești " if lang == "ro" else "You come across as ") + ", ".join(tone))
        if who: left.append(("cu " if lang == "ro" else "talking to ") + who[0].lower() + who[1:])
        if plats: left.append(("pe " if lang == "ro" else "on ") + ", ".join(plats))
        if c["length"] in LENGTH: left.append(("în clipuri de " if lang == "ro" else "in videos of ") + LENGTH[c["length"]][li])
        look = []
        fam = ((rec or {}).get("C1") or {}).get("all")
        v = c["tone"]["visual"]
        if v: look.append(LOOK["visual"][v][li])
        if fam and fam[0]["id"] in FAMILY: look.append(FAMILY[fam[0]["id"]][li])
        if c["density"] in DENSITY: look.append(DENSITY[c["density"]][li])
        if not left: out[lang] = ""; continue
        right = ""
        if look:
            right = (" → stil " if lang == "ro" else " → a style that is ") + ", ".join(look)
        out[lang] = ", ".join(left) + right + "."
    return out


# ---------------------------------------------------------------- the check
def validate(rules=None, steps=None):
    """every step, option and group named in the rules exists; returns a list of problems (empty = fine)"""
    rules = rules or load_rules(); steps = steps or _steps(); by_id = steps.BY_ID; bad = []
    def options(sid, scope):
        st = by_id.get(sid)
        if not st: return None
        if st["type"] == "groups":
            g = next((g for g in st["groups"] if g["id"] == scope), None); return [o["id"] for o in g["options"]] if g else None
        if scope and scope in (st.get("options_by_format") or {}): return [o["id"] for o in st["options_by_format"][scope]]
        if st.get("options"): return [o["id"] for o in st["options"]]
        return [o["id"] for opts in (st.get("options_by_format") or {}).values() for o in opts]
    ids = [r["id"] for r in rules["rules"]]
    if len(ids) != len(set(ids)): bad.append("duplicate rule ids")
    for sid in rules.get("brand_priority") or []:
        if sid not in by_id: bad.append(f"brand_priority: no step {sid}")
    for r in rules["rules"]:
        if not (r.get("why") or {}).get("ro") or not (r.get("why") or {}).get("en"): bad.append(f"{r['id']}: why needs ro and en")
        try: holds(r.get("when"), _ctx({}))
        except Exception as e: bad.append(f"{r['id']}: {e}")
        for kind in ("pick", "vote"):
            for key, val in (r.get(kind) or {}).items():
                sid, scope = (key.split("@") + [None])[:2] if "@" in key else ((key.split(".") + [None])[:2] if "." in key else (key, None))
                opts = options(sid, scope)
                if opts is None: bad.append(f"{r['id']}: unknown step/group {key}"); continue
                if kind == "vote" and not by_id[sid].get("vote"): bad.append(f"{r['id']}: {sid} is not a da/poate/nu step (use pick)")
                if kind == "pick" and by_id[sid].get("vote"): bad.append(f"{r['id']}: {sid} is a da/poate/nu step (use vote)")
                for o in (val if kind == "vote" else [val]):
                    if o not in opts: bad.append(f"{r['id']}: {key} has no option {o}")
    return bad


if __name__ == "__main__":
    import json
    f = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), "setup", "fixtures", "onboarding_example.json")
    for p in validate(): print("PROBLEM:", p)
    r = recommend(json.load(open(f, encoding="utf-8"))["answers"])
    print(r["sentence"]["ro"]); print("fired:", ", ".join(r["fired"]))
    for sid, d in r["rec"].items():
        for sc, items in d.items(): print(f"{sid}/{sc}:", ", ".join(f"{i['id']}({i['score']:g})" for i in items))
