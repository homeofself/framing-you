"""Onboarding check: the example answers compile to a style.yaml/brief.yaml whose engine keys all exist in defaults.yaml,
and the steps and the page agree (every step has a renderer). Run: .venv/bin/python setup/test_onboard.py"""
import json, os, sys, tempfile, shutil, yaml
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, "engine", "onboard"))
import steps as ST, compile as CP
a = json.load(open(os.path.join(R, "setup", "fixtures", "onboarding_example.json")))["answers"]
d = tempfile.mkdtemp(); shutil.copytree(os.path.join(R, "profiles", "_template", "fonts"), os.path.join(d, "fonts"))
style, brief, warn = CP.write(d, a)
assert not warn, warn
assert style["content_formats"] == ["9:16", "16:9"] and style["formats"]["16:9"]["captions"]["max_words"] == 4
assert style["captions"]["accent_style"] == "highlight" and style["photos"]["enter"] == "fade_blur"
assert brief["persona"]["who"] and brief["tone"]["visual"] == -2
types = {s["type"] for s in ST.STEPS}; js = open(os.path.join(R, "engine", "onboard", "web", "app.js")).read()
for t in types: assert t in js, f"no renderer for step type {t}"
ids = [s["id"] for s in ST.STEPS]; assert len(ids) == len(set(ids))
# ---- matching (engine/matching.py + matching_rules.yaml)
sys.path.insert(0, os.path.join(R, "engine")); import matching as MT
assert not MT.validate(), MT.validate()
r = MT.recommend(a)["rec"]; top = lambda sid, sc="all": r[sid][sc][0]["id"]
assert top("C1") == "serif" and top("C4") == "italic" and top("C15") == "push_in" and top("C16", "density") == "rare" and top("C3", "9:16") == "serif_words"
loud = {"A2": "9:16", "B6": {"energy": 2, "mood": 2, "visual": 1, "price": 1, "role": 1}, "B7": {"length": "s30", "pace": "fast", "density": "always"}}
rl = MT.recommend(loud); assert rl["rec"]["C1"]["all"][0]["id"] == "sans" and rl["rec"]["C4"]["all"][0]["id"] == "highlight" and rl["rec"]["C15"]["all"][0]["id"] == "punch_in"
assert len(rl["rec"]["C9"]["all"]) <= 3 and rl["sentence"]["ro"].startswith("Vorbești energic")
nb = MT.recommend({**loud, "A4": {"files": ["brand.pdf"]}}); assert "C1" not in nb["rec"] and "C4" not in nb["rec"] and nb["brand"] == ["C1", "C2", "C4"]
assert MT.recommend({})["rec"] == {} and MT.recommend({})["sentence"]["ro"] == ""
assert brief["understood"].startswith("Vorbești")
# ---- example videos (engine/onboard/examples, made by gallery/make_examples.py)
import server as SV
GAPS = {("C5", "16:9", "photo_above"), ("C5", "16:9", "photo_beside"), ("C5", "16:9", "broll_card"), ("C5", "16:9", "round_clip"), ("C5", "16:9", "broll_full")}      # known gap: no 16:9 photo examples yet
assert set(SV.missing_examples()) == GAPS, f"example videos changed: {sorted(set(SV.missing_examples()))}"
# every marker accent offered at C4 is drawn by captions.py (MARKERS)
cap_src = open(os.path.join(R, "engine", "captions.py"), encoding="utf-8").read()
for o_ in ST.BY_ID["C4"]["options"]:
    if o_["id"].startswith("marker_"): assert f'"{o_["id"]}"' in cap_src, o_["id"]
# ---- reference videos (engine/onboard/refs.py): link parsing; the C8 interface kit exists
import refs as RFS
assert RFS.parse_links("https://a.com/x\n nu e link \nhttps://youtu.be/y, https://b.ro") == ["https://a.com/x", "https://youtu.be/y", "https://b.ro"]
for f in ("glass_notification", "glass_search", "glass_widget", "ios_alert", "material_card", "google_card"):
    assert os.path.exists(os.path.join(R, "engine", "ui", f + ".html")), f
# ---- the strategy bundle (engine/onboard/strategy.py): every answer with its question; the check wants strategy.yaml
import strategy as STG
d2 = tempfile.mkdtemp(); shutil.copy(os.path.join(R, "setup", "fixtures", "onboarding_example.json"), os.path.join(d2, "onboarding.json"))
bun = STG.bundle(d2); assert "B2 · Misiunea" in bun and "fără frică" in bun and "## Output" in bun
assert "Vreau ca oamenii" in bun and STG.check(d2)[0].startswith("missing"), STG.check(d2)
yaml.safe_dump({k: (["x"] * 8 if k == "hooks" else [1, 2, 3] if k == "pillars" else {"a": 1}) for k in STG.SHAPE}, open(os.path.join(d2, "strategy.yaml"), "w")); open(os.path.join(d2, "strategy.md"), "w").write("x")
assert STG.check(d2) == [], STG.check(d2); shutil.rmtree(d2)
# ---- the document (engine/onboard/document.py) and the style path / proposal
import document as DOC
d3 = tempfile.mkdtemp(); shutil.copy(os.path.join(R, "setup", "fixtures", "onboarding_example.json"), os.path.join(d3, "onboarding.json"))
doc = DOC.build(d3, "ro"); assert "Pentru asistentul tău AI" in doc and "Coaching / consultanță" in doc and "mai degrabă calm (-1)" in doc and "Highlight (casetă)" in doc, doc[:400]
assert DOC.build(d3, "en").startswith("# My video identity") and len(DOC.zip_bytes(d3, "ro")) > 500
os.makedirs(os.path.join(d3, "proposal")); json.dump({"items": [{"step": "C6", "scope": "all", "pick": "slide_blur", "decision": "ok"}, {"step": "C15", "scope": "all", "pick": "punch_in", "decision": "change"},
    {"step": None, "label": "Card stat", "element": "elements/stat.html", "decision": "ok"}]}, open(os.path.join(d3, "proposal", "proposal.json"), "w"))
st3, _b3, _w3 = CP.compile_all(d3, a); assert st3["photos"]["enter"] == "slide_blur" and st3["rhythm"]["key_zoom"] != "punch_in" and st3["preferences"]["custom_elements"][0]["name"] == "Card stat"
assert all(s_.get("only_path") == "examples" for s_ in ST.STEPS if s_["id"] in [f"C{i}" for i in range(1, 16)]) and ST.BY_ID["C17"]["only_path"] == "refs"
shutil.rmtree(d3)
print("onboarding OK:", len(ids), "steps,", len(types), "types"); shutil.rmtree(d)
