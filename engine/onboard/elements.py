"""The client's own graphics, from the screenshots (or videos) they like: `./fyem elements --profile profiles/<name>`.

The assistant designs 3-5 original elements after the creator clicks Finish, hand-off 2 (docs/ELEMENTS.md) and lists them in <profile>/proposal/proposal.json. This
renders each one on the client's own clip, in their chosen style, with their captions and their cutout, by the same path a video takes
(X.element), into proposal/<name>.mp4 + a still <name>.jpg for the assistant to look at. The page (step V14) then shows them: the client
keeps, changes or drops each one."""
import json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); ENGINE = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, ENGINE) if p not in sys.path]
N = (3, 6)
DECISIONS = (None, "", "ok", "change", "drop")
CARD = ("surface", "light", "vignette", "caption_base")      # how a card stands on the screen (X.card)


def pfile(p): return os.path.join(p, "proposal", "proposal.json")


def load(p):
    if not os.path.exists(pfile(p)): return {"items": []}
    with open(pfile(p), encoding="utf-8") as f: return json.load(f)


def save(p, d):
    os.makedirs(os.path.dirname(pfile(p)), exist_ok=True)
    with open(pfile(p), "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)


def items(d): return [x for x in (d.get("items") or []) if isinstance(x, dict) and not x.get("step")]
def name_of(x): return re.sub(r"[^\w-]+", "_", os.path.splitext(os.path.basename(str(x.get("element") or "element")))[0])


def _path(p, x):
    f = os.path.normpath(str(x.get("element") or ""))
    return None if not f or os.path.isabs(f) or f.split(os.sep)[0] != "elements" else os.path.join(p, f)


def _rev(p, x):
    """changes when the page, its words or its place change: then the preview is old and the client is asked again"""
    import hashlib
    with open(_path(p, x), "rb") as f: return hashlib.sha1(f.read() + json.dumps([x.get("variables"), x.get("front"), x.get("at")] + ([x.get(k) for k in ("card",) + CARD] if x.get("card") else []), sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:14]


def agreed(d): return bool(d.get("agreed")) or any(x.get("rev") or x.get("decision") for x in items(d))      # they said yes to the list (or saw them drawn already)


def plan(p, lang):
    """what to say before their graphics are drawn: the list, in plain words -> (text, problems)"""
    xs = items(load(p)); bad = [f"proposal.json element {name_of(x)}: needs `{k}`" + (" (one sentence a beginner understands: what it looks like and when it appears)" if k == "what" else "") for x in xs for k in ("label", "what") if not str(x.get(k) or "").strip()]
    if not xs: bad = [f"no elements in {pfile(p)} yet: list what you want to draw (label, what), then ask"]
    ro = lang == "ro"; rows = "\n".join(f"• {x.get('label')}: {x.get('what')}" for x in xs)
    return (("Urmează să-ți desenez grafica ta: câteva elemente doar pentru tine, inspirate din ce ți-a plăcut, nu copiate. M-am gândit la acestea:\n\n" if ro else
             "Next I draw your own graphics: a few elements only for you, inspired by what you liked, never copied. This is what I have in mind:\n\n") + rows +
            ("\n\nLe desenez și le încerc pe clipul tău. Durează 10–30 de minute, timp în care poți începe primul videoclip. La final le vezi pe o pagină și păstrezi doar ce îți place.\n\nPot să le desenez? Spune-mi dacă vrei să scot sau să schimb ceva." if ro else
             "\n\nI draw them and try them on your clip. It takes 10–30 minutes, and you can start your first video meanwhile. At the end you see them on a page and keep only what you like.\n\nMay I draw them? Tell me if you want something removed or changed.")), bad


def _hf():
    """engine/hf.py without a project (only its checks are used here)"""
    import importlib.util, types
    if "config" in sys.modules: import hf; return hf
    sys.modules["config"] = types.ModuleType("config")
    try:
        sp = importlib.util.spec_from_file_location("hf_checks", os.path.join(ENGINE, "hf.py")); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
    finally: del sys.modules["config"]


def wants_card(p):
    """they said yes to a card over the whole screen (board.yaml, extras: series): it is always designed for them, and they approve it too"""
    import board as BD
    return "series" in (BD.extras(p) or [])


def validate(p, d, sources):
    """problems of the elements in proposal.json; sources = evidence ids of the screenshots and videos they may come from"""
    if str(d.get("skip") or "").strip(): return []                    # written by the assistant when nothing can be rendered on this computer
    xs, bad, hf = items(d), [], _hf()
    cards = [x for x in xs if x.get("card")]; own = len(xs) - len(cards); low = (1 if d.get("agreed") else N[0]) if sources else 0      # they may have taken some off the list
    if not low <= own <= N[1]: bad.append(f"proposal.json: {own} original elements (items without a step), want {low}-{N[1]}")
    if wants_card(p) and len(cards) != 1: bad.append(f"proposal.json: they said yes to a card over the whole screen: design one for them, `card: true` (docs/ELEMENTS.md, \"The card of a series\"), now {len(cards)}")
    if cards and not wants_card(p): bad.append("proposal.json: a full-screen card (`card: true`), but they did not say yes to one: take it out")
    names = [name_of(x) for x in xs]
    for x, n in zip(xs, names):
        w = f"proposal.json element {n}"; f = _path(p, x)
        if names.count(n) > 1: bad.append(f"{w}: two elements have the same file name")
        for k in ("label", "why") if x.get("card") and not x.get("from") else ("label", "why", "changed"):
            if not str(x.get(k) or "").strip(): bad.append(f"{w}: needs `{k}`" + (" (what is different from the screenshot: shapes, type, motion, words)" if k == "changed" else ""))
        fr = x.get("from") if isinstance(x.get("from"), list) else []
        if not (fr or x.get("card")) or [i for i in fr if i not in sources]: bad.append(f"{w}: `from` must list the screenshots or videos it is inspired by ({', '.join(sorted(sources)[:8])}…)")
        if x.get("decision") not in DECISIONS: bad.append(f"{w}: decision is the client's (ok / change / drop)")
        if not f: bad.append(f"{w}: `element` must be a path inside elements/ (elements/<name>.html)"); continue
        pr = hf.problems(f); bad += [f"{w}: {y}" for y in pr]
        if pr: continue
        if set(x.get("variables") or {}) - set(hf.info(f)["vars"]): bad.append(f"{w}: `variables` names something the page does not have")
        if x.get("decision") != "drop" and (x.get("rev") != _rev(p, x) or not os.path.exists(os.path.join(p, "proposal", str(x.get("preview") or "-")))):
            bad.append(f"{w}: its preview is missing or old: run ./fyem elements --profile {p}")
    return bad


def make(p):
    """render what is new or changed; returns the number of failures"""
    import previews as PV, taste as TS, compile as CP
    d = load(p); xs = items(d); hf = _hf(); fails = 0
    if not xs: print(f"no elements in {pfile(p)}: `./fyem strategy --profile {p}` says what to write (docs/ELEMENTS.md)"); return 1
    a = TS.answers_of(p); pv = PV.Previews(p, lambda: a, work=False)
    if not pv.clip_for(): print("no clip uploaded: the previews need the client's own clip (step A3)"); return 1
    ds = TS.directions(p) or {}; st = TS.style_overrides(p)[0] if TS.has_results(p) else {}
    for x in xs:
        n = name_of(x); f = _path(p, x); bad = hf.problems(f) if f else [f"{n}: `element` must be elements/<name>.html"]
        if bad: print(f"{n}: not rendered\n  " + "\n  ".join(bad)); fails += 1; continue
        rev = _rev(p, x); mp4 = os.path.join(p, "proposal", n + ".mp4")
        if x.get("rev") == rev and os.path.exists(mp4): print(f"{n}: up to date"); continue
        print(f"{n}: rendering on the client's clip", flush=True)
        g = {"kind": "element", "file": os.path.relpath(f, p).replace(os.sep, "/"), "variables": x.get("variables") or {}, "front": bool(x.get("front")), "at": x.get("at"), "rev": rev}
        if x.get("card"): g.update(card=True, dur=hf.info(f)["dur"], **{k_: x[k_] for k_ in CARD if x.get(k_) is not None})
        r = pv.full_request(st, g, short=True); pv.drain(); r = pv.full_state(r["key"]) if r.get("key") else r
        if r.get("state") != "done": print(f"  failed: {r.get('error')}"); fails += 1; continue
        os.makedirs(os.path.dirname(mp4), exist_ok=True); shutil.copy(os.path.join(pv.out, os.path.basename(r["url"])), mp4)
        jpg = mp4[:-4] + ".jpg"      # three moments side by side: coming in, on screen, going out
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1.4", "-i", mp4, "-vf", "fps=1/1.2,scale=540:-2,tile=3x1", "-frames:v", "1", jpg], check=True)
        if x.get("decision"): x.setdefault("history", []).append({"decision": x["decision"], "note": x.get("note", "")})
        x.update(preview=n + ".mp4", rev=rev, decision=None, note=""); save(p, d)      # a new version: the client decides again
        print(f"  {mp4}\n  look at it: {jpg}")
        for l in pv.checks(): print("  " + l)
    return fails


def cli(profile, only_plan=False, yes=False):
    import taste as TS
    d = load(profile)
    if only_plan or not (yes or agreed(d)):
        text, bad = plan(profile, TS.lang_of(profile, TS.answers_of(profile)))
        if bad: print("\n".join(bad)); return 1
        print(f"SAY THIS TO THE PERSON, then wait for their yes:\n\n{text}\n\nNOTHING IS DRAWN YET. They took something off or changed it: change the list. They want none: {{\"items\": [], \"skip\": \"they don't want any\"}}.\nThey said yes: design the pages, then  ./fyem elements --yes --profile {profile}"); return 3
    if yes and not d.get("agreed"): d["agreed"] = True; save(profile, d)
    return 1 if make(profile) else 0
