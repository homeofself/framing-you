"""Onboarding check: the example answers compile to a style.yaml/brief.yaml whose engine keys all exist in defaults.yaml,
and the steps and the page agree (every step has a renderer). Then onboarding v4 (the taste, engine/onboard/taste.py): the schemas,
and the whole flow through the page's API on a copy of profiles/me-test1 (session 1, the hand-off files written here as the AI would,
the mirror, the directions, the eye test with its predictions and score, the constitution document). Nothing is rendered: the previews
are only queued (setup/test_onboard.py --render renders one direction on the test clip, see docs/ONBOARDING.md).
Run: .venv/bin/python setup/test_onboard.py"""
import json, os, sys, tempfile, shutil, yaml
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, "engine", "onboard"))
import steps as ST, compile as CP
a = json.load(open(os.path.join(R, "setup", "fixtures", "onboarding_example.json")))["answers"]
d = tempfile.mkdtemp(); shutil.copytree(os.path.join(R, "profiles", "_template", "fonts"), os.path.join(d, "fonts"))
style, brief, warn = CP.write(d, a)
assert warn == ["C16: the built-in music moods were removed: 'calm' becomes 'none' (music is only the client's own tracks, in music/)"], warn   # the fixture predates 21 Dec 2026
assert style["preferences"]["music_choice"] == "none" and "charts" not in style["preferences"] and "custom" not in style["preferences"]
assert style["content_formats"] == ["9:16", "16:9"] and style["formats"]["16:9"]["captions"]["max_words"] == 4
assert style["captions"]["accent_style"] == "highlight" and style["photos"]["enter"] == "fade_blur"
assert brief["persona"]["who"] and brief["tone"]["visual"] == -2
types = {s["type"] for s in ST.STEPS + ST.V4_STEPS}; js = open(os.path.join(R, "engine", "onboard", "web", "app.js"), encoding="utf-8").read()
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
GAPS = set()      # every step option has its example (the 16:9 photo examples of C5: gallery/make_examples.py c5)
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
# ---- v3 cards changed on 21 Dec 2026: no maps or charts (C12), C13 only from engine/effects/effects.yaml, C16 music = none | own, C7 = what the engine renders
assert "C12" not in ST.BY_ID and [o_["id"] for o_ in next(g for g in ST.BY_ID["C16"]["groups"] if g["id"] == "music")["options"]] == ["none", "own"]
ex_src = open(os.path.join(R, "engine", "extras.py"), encoding="utf-8").read()
for o_ in ST.BY_ID["C7"]["options"]:
    assert o_.get("engine"), o_["id"]
    fn = o_["engine"].split("(")[0].split(".")[-1]; assert f"def {fn}(" in ex_src, o_["engine"]
    mode = (o_["engine"].split('mode="')[1].split('"')[0]) if 'mode="' in o_["engine"] else None
    assert mode is None or f'mode == "{mode}"' in ex_src or mode == "green", mode            # green = the else branch: the background behind the whole speaker
fxd = tempfile.mkdtemp(); fxf = os.path.join(fxd, "effects.yaml")
yaml.safe_dump({"effects": [{"id": "paper", "label": {"ro": "Hârtie", "en": "Paper"}, "preview": "paper.mp4"}, {"id": "grain", "label": "Grain"}, {"label": "no id"}]}, open(fxf, "w", encoding="utf-8"))
assert [x["id"] for x in ST.effect_options(fxf)] == ["paper", "grain"] and ST.effect_options(os.path.join(fxd, "none.yaml")) == []; shutil.rmtree(fxd)
if not os.path.exists(ST.EFFECTS): assert "C13" not in [s_["id"] for s_ in SV.steps_for_page(3)["steps"]]      # nothing to offer: C13 hidden
mr = open(os.path.join(R, "engine", "matching_rules.yaml"), encoding="utf-8").read().split("\nrules:")[1].split("\naxes:")[0]
assert "C12" not in mr and "C13" not in mr and "C16.music" not in mr

# ================================================================ onboarding v4 (engine/onboard/taste.py)
import taste as TS, previews as PV, urllib.request, http.server, threading
from PIL import Image, ImageDraw
assert TS.validate_recipes() == [], TS.validate_recipes()
v4ids = [s_["id"] for s_ in ST.V4_STEPS]; assert len(v4ids) == len(set(v4ids)) and [s_["id"] for s_ in ST.steps_v4()] == ["V5", "V8", "V10", "V12"] and [s_["id"] for s_ in ST.steps_v4(True)] == ["V14"]
assert [s_["session"] for s_ in ST.V4_STEPS] == [x["id"] for x in ST.SESSIONS + ST.OWN_GRAPHICS]
assert {f_["step"] for f_ in ST.V4_BY_ID["V5"]["asks"]} == {"A2", "A5"}, "the page asks only about the video, never about their business"
for f_ in ST.V4_BY_ID["V5"]["asks"]: assert f_["step"] in ST.BY_ID and (f_["kind"] in ("line", "color") or f_["options"]), f_
# previews: words without letters get a spoken form; the full window is 10-15 s on pauses; the generated edit.py compiles for every graphic
assert PV.spoken_fixes({"segments": [{"text": "Pe 23.08 am & 7 oameni."}]}, "ro") == {"23.08": "doi trei punct zero opt", "&": "și", "7": "șapte"}
wd = [{"w": f"w{i}", "s": i * 0.4 + (1.0 if i >= 20 else 0), "e": i * 0.4 + 0.3 + (1.0 if i >= 20 else 0)} for i in range(60)]
f0, f1 = PV.pick_full_window(wd, 26.0); assert 9.4 <= f1 - f0 <= 15.0, (f0, f1)
room = 600.0
def run_edit(code):
    """run a generated edit.py against stand-ins for the engine modules (a name like null would fail here, not only at render time)"""
    import types, unittest.mock as um
    def T(word, *a, **k):
        if word.startswith("w"): return 1.0
        raise KeyError(word)
    mods = {"timeline": types.SimpleNamespace(N=300, FPS=25), "shots_lib": um.MagicMock(), "extras": um.MagicMock(), "gx": types.SimpleNamespace(T=T, banner=um.MagicMock(), bigstat=um.MagicMock(),
            flow=um.MagicMock(), icon_list=um.MagicMock(), snd=um.MagicMock()), "rhythm": um.MagicMock(), "layers": um.MagicMock(), "layout": types.SimpleNamespace(speaker_box=lambda a_, b_: (0.0, room, 1080.0))}
    with um.patch.dict(sys.modules, mods): exec(compile(code, "edit.py", "exec"), {"__name__": "edit_under_test"})
nn = [{"w": "fără", "s": 0.5, "e": 0.8}, {"w": "cifre", "s": 0.8, "e": 1.2}]
assert "X.element(" in PV.edit_py({"kind": "element", "file": "elements/a.html", "variables": {"title": "ă"}, "front": True}, nn, 12.0)
assert "gx.bigstat" not in PV.edit_py({"kind": "bigstat"}, nn, 12.0) and "gx.banner" in PV.edit_py({"kind": "bigstat"}, nn, 12.0)     # no invented number
assert "gx.bigstat(T0, T1, '40%'" in PV.edit_py({"kind": "bigstat"}, nn + [{"w": "40%.", "s": 1.2, "e": 1.6}], 12.0)
for g_ in [None, {"kind": "banner", "text": "Ok"}, {"kind": "title", "at": "w3"}, {"kind": "bigstat", "text": "30%", "label": "x"}, {"kind": "flow"},
           {"kind": "icon_list", "items": [{"icon": "heart", "label": "a"}]}, {"kind": "search", "text": "q"}, {"kind": "layout", "mode": "green"}]:
    for room in (200.0, 600.0): run_edit(PV.edit_py(g_, wd[:30], 12.0, "push_in"))     # a close shot and one with room above the head

# ---- a copy of profiles/me-test1 (its clip hard-linked, never copied or changed); without it, a 2 s clip made here
SRC = os.environ.get("FYEM_TEST_PROFILE") or os.path.join(R, "profiles", "me-test1")
if not os.path.isdir(SRC): SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(R))), "profiles", "me-test1") if ".claude" in R else SRC    # a worktree: the main checkout's profiles
work = tempfile.mkdtemp(); P = os.path.join(work, "me-test1")
if os.path.isdir(SRC):
    shutil.copytree(SRC, P, ignore=shutil.ignore_patterns("test", "taste", "proposal", "style.yaml", "brief.yaml", "strategy.*", "identitatea-mea-video.md", "my-video-identity.md"))
    os.makedirs(os.path.join(P, "test"))
    for c_ in [x for x in os.listdir(os.path.join(SRC, "test")) if x.lower().endswith((".mov", ".mp4"))][:1]:
        try: os.link(os.path.join(SRC, "test", c_), os.path.join(P, "test", c_))
        except OSError: c_ = None
else:
    shutil.copytree(os.path.join(R, "profiles", "_template"), P); os.makedirs(os.path.join(P, "test")); c_ = None
if not os.listdir(os.path.join(P, "test")):
    import subprocess; subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=1080x1920:r=25:d=2", "-f", "lavfi", "-i", "sine=d=2", "-shortest", os.path.join(P, "test", "clip.mp4")], check=True)
CLIP = sorted(os.listdir(os.path.join(P, "test")))[0]
with open(os.path.join(P, "onboarding.json"), "w", encoding="utf-8") as f_: json.dump({"answers": {"A1": "ro", "A2": "9:16", "A5": {"name": "Test", "language": "ro", "color_text": "#ffffff", "color_accent": "#ffd600"}}, "current": "A1"}, f_)

# ---- the server, with previews that only queue (no worker, nothing renders)
st_ = SV.State(P); pv_ = PV.Previews(P, lambda: st_.data["answers"], work=False); rf_ = RFS.Refs(P); rv_ = RFS.Refs(P, "viral")
FIN = {}
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), SV.make_handler(st_, lambda t_, w_, v_=3: FIN.update(text=t_, warn=w_, v=v_), pv_, rf_, rv_))
threading.Thread(target=srv.serve_forever, daemon=True).start(); BASE = f"http://127.0.0.1:{srv.server_address[1]}"
def call(path, body=None, method=None, raw=None, ok=True):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    rq = urllib.request.Request(BASE + path, data=data, method=method or ("POST" if data is not None else "GET"), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(rq) as r_: out = r_.read(); ctype = r_.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        assert not ok, (path, e.code, e.read()[:300]); return json.loads(e.read() or b"{}") if False else e.code
    return json.loads(out) if "json" in ctype else out.decode("utf-8") if ctype.startswith("text") else out
def up(kind, name, data): return call(f"/api/upload?kind={kind}&name={urllib.request.quote(name)}", raw=data)
def img(col, busy=False, size=(400, 300)):
    im = Image.new("RGB", size, col); dr = ImageDraw.Draw(im)
    if busy:
        for i in range(0, size[0], 12): dr.line([(i, 0), (size[0] - i, size[1])], fill=(255 - col[0], 255 - col[1], 255 - col[2]), width=3)
    else: dr.rectangle([size[0] // 3, size[1] // 3, size[0] // 2, size[1] // 2], fill=(232, 161, 90))
    b_ = io.BytesIO(); im.save(b_, "PNG"); return b_.getvalue()
import io
assert "<html" in call("/") and "<html" in call("/v3")
s4 = call("/api/steps"); s3 = call("/api/steps?v=3")
assert s4["version"] == 4 and [x["id"] for x in s4["sessions"]] == ["S1", "S2", "S3", "S4"] and s3["version"] == 3 and "phases" in s3
assert call("/api/taste/start", {})["stage"]["id"] == "files" and TS.is_v4(P)
_s, _b, _w = CP.compile_all(P, st_.data["answers"]); assert "taste" not in _b and _b["style_priority"].startswith("brand_book_first") or "references_first" in _b["style_priority"]   # an empty taste/ changes nothing
# ---- their files: the clip, screenshots of videos they like (texts and other images still work for older profiles)
assert STG.check(P) and "files are not in" in STG.check(P)[0]
for i, col in enumerate([(10, 10, 10), (245, 240, 230), (20, 20, 40)]): up("screenshot", f"captura{i}.png", img(col, size=(270, 480)))
assert up("writing", "oferta.md", "# Oferta\nUn program de **6 săptămâni**.".encode("utf-8"))["ok"]
import zipfile as ZF; bz = io.BytesIO()
with ZF.ZipFile(bz, "w") as z_: z_.writestr("word/document.xml", '<w:document><w:body><w:p><w:r><w:t>Scrisoare către clienți</w:t></w:r></w:p><w:p><w:r><w:t>Mulțumesc &amp; pe curând</w:t></w:r></w:p></w:body></w:document>')
assert up("writing", "scrisoare.docx", bz.getvalue())["ok"]
assert call("/api/upload?kind=writing&name=x.exe", raw=b"MZ", ok=False) == 400 and call("/api/upload?kind=love&name=x.txt", raw=b"x", ok=False) == 400
up("love", "calm.png", img((30, 28, 26))); up("dislike", "aglomerat.png", img((255, 0, 200), busy=True))
up("screenshot", "extra.png", img((90, 90, 90))); call("/api/upload?kind=screenshot&name=extra.png", method="DELETE", raw=b"")
ev = call("/api/taste/evidence"); evids = {x["id"]: x for x in ev["items"]}
assert {"W01", "W02", "L01", "D01", "S01", "S03", "C01"} <= set(evids) and "S04" not in evids, sorted(evids)
assert ev["missing"] == [] and set(ev["sheets"]) == {"screenshots", "images"}, ev["missing"]
assert evids["S01"]["measures"]["palette"] and evids["D01"]["measures"]["busy"] > evids["L01"]["measures"]["busy"]
w_docx = next(x for x in ev["items"] if x["name"] == "scrisoare.docx"); assert "Mulțumesc & pe curând" in w_docx["excerpt"]
up("screenshot", "nou.png", img((60, 60, 60))); assert next(x["id"] for x in call("/api/taste/evidence")["items"] if x["name"] == "nou.png") == "S05"     # S04 is never reused
for k in ("love", "dislike"): call(f"/api/upload?kind={k}&name={'calm' if k == 'love' else 'aglomerat'}.png", method="DELETE", raw=b"")
# ---- hand-off 1, before the page opens: the storyboard and the pairs; nothing about their business
assert TS.stage(P)["id"] == "handoff1" and not call("/api/taste/board")["ready"] and call("/api/finish", {"v": 4}, ok=False) == 400
b1 = STG.bundle(P); assert "# TASTE (onboarding v4)" in b1 and "HAND-OFF 1" in b1 and "S01" in b1 and "screenshots_sheet.jpg" in b1 and "   Draft (make the words" in b1 and "axis: emphasis" in b1
for x in ("strategy.md", "positioning", "hypotheses", "STRATEGY.md", "strategist"): assert x not in b1, x
assert any("missing: taste/storyboard.yaml" in x for x in STG.check(P)) and any("missing: taste/pairs.yaml" in x for x in STG.check(P))
DR = TS.draft_directions(P)                                                       # profiles from before the storyboard keep their three directions
assert len(DR["directions"]) == 3 and TS.validate_directions(DR, P) == [], TS.validate_directions(DR, P)
import board as BD
assert {c_["id"]: len(BD.offered(c_)) for c_ in BD.categories()} == {"graphics": 7, "surface": 6, "text": 7, "colour": 6, "amount": 3, "moments": 11, "marks": 3, "motion": 3, "sound": 4, "extras": 12, "tone": 3}
same = {"directions": [dict(DR["directions"][0], id=k) for k in ("D1", "D2", "D3")]}
assert any("differ on 0 axes" in x for x in TS.validate_directions(same, P))
bogus = json.loads(json.dumps(DR)); bogus["directions"][0]["style"]["type"] = {"fonts": {"caption_regular": "Nope.ttf"}, "captions": {"wobble": 3}}; bogus["directions"][1]["graphic"] = {"kind": "map"}
bb = TS.validate_directions(bogus, P); assert any("Nope.ttf" in x for x in bb) and any("captions.wobble" in x for x in bb) and any("graphic.kind" in x for x in bb), bb
BDD = BD.draft(P); assert BD.validate(BDD, P) == [], BD.validate(BDD, P)
assert any("four" in x for x in BD.validate(dict(BDD, scenes=BDD["scenes"][:3]), P)) and any("recommend.motion" in x for x in BD.validate(dict(BDD, recommend=dict(BDD["recommend"], motion="x")), P))
# every option of every category compiles to keys the engine knows, and every graphics family draws known graphics
for c_ in BD.categories():
    for o_ in c_["options"]:
        st__ = BD.option_style(c_["id"], o_["id"], P, TS.answers_of(P))
        assert TS._style_problems({k: v for k, v in st__.items() if k != "preferences"}, P, o_["id"]) == [], (o_["id"], TS._style_problems(st__, P, o_["id"]))
assert len({json.dumps(BD.option_style("text", o_, P, TS.answers_of(P)), sort_keys=True) for o_ in BD.ids()["text"]}) == 7, "two text looks are the same"
assert len({json.dumps(BD.option_style("motion", o_["id"], P, TS.answers_of(P)), sort_keys=True) for c_ in BD.categories() if c_["id"] == "motion" for o_ in BD.offered(c_)}) == 3, "two movements are the same"
import previews as PV2
for fam in BD.ids()["graphics"]:
    g_ = BD.graphics(BDD, fam); assert [x["role"] for x in g_] == list(BD.ROLES) and all(x["kind"] in TS.GRAPHICS for s__ in g_ for x in s__["draw"])
    compile(PV2.edit_py({"kind": "board", "scenes": g_}, [{"w": "unu", "s": 0.2, "e": 0.6}], 12.0, "punch_in"), fam, "exec")
assert [len(x["draw"]) for x in BD.graphics(BDD, "paper", "none")] == [0] * 4 and [len(x["draw"]) for x in BD.graphics(BDD, "paper", "few")] == [1, 1, 0, 0] and [len(x["draw"]) for x in BD.graphics(BDD, "cards", "more")] == [1, 1, 1, 0]
assert [x["draw"][0]["place"] for x in BD.graphics(BDD, "cards", "more") if x["draw"]] == ["split", "full", "full"], "half a screen first, then full ones"
fr_ = BD.frames(dict(BDD["recommend"], graphics="cards", amount="more")); assert len(fr_) == 8 and [bool(f_["draw"]) for f_ in fr_] == [False, True] * 3 + [False] * 2, "their video, them first: eight photos"
assert BD.style_of(P, dict(BDD["recommend"], graphics="world", amount="few"), TS.answers_of(P))["graphics"].items() >= {"look": "world", "amount": 0.2}.items()
old_ = {k: v for k, v in dict(BDD["recommend"], graphics="drawn", motion="calm").items() if k not in BD.LATER}; assert BD.validate(dict(BDD, recommend=old_, choice=old_), P) == [], "a choice made before the looks stays valid"
# the small moments: several can be kept; all of them write nothing, fewer go into graphics.moments; every one has a photo of their clip
import re as _re
MO = BD.ids()["moments"]; assert MO == BD.table()["all_moments"] == BDD["recommend"]["moments"] and BD.valid("moments", MO[:2]) and BD.valid("moments", []) and not BD.valid("moments", ["nope"]) and not BD.valid("moments", "tags") and not BD.valid("text", ["serif"])
with open(os.path.join(R, "engine", "looks", "__init__.py"), encoding="utf-8") as fh: assert MO == _re.findall(r'"(\w+)"', _re.search(r"^MOMENTS = \((.*?)\)", fh.read(), _re.M).group(1)), "the board and the looks know the same moments"
with open(os.path.join(R, "engine", "review", "web", "app.js"), encoding="utf-8") as fh: rv_ = fh.read(); assert all(rv_.count(f" {m}: \"") >= 2 for m in MO if m != "flash"), "a moment has no name on the storyboard page"
both_ = dict(BDD["recommend"], graphics="cards", amount="more"); assert "moments" not in BD.style_of(P, both_)["graphics"] and BD.style_of(P, dict(both_, moments=["roll", "tags"]))["graphics"]["moments"] == ["tags", "roll"] and BD.style_of(P, dict(both_, moments=[]))["graphics"]["moments"] == []
sm = lambda **k: {f_["role"]: f_["moment"] for f_ in BD.frames(dict(both_, **k)) if f_.get("moment")}
assert sm() == {"example": "tags", "point": "corners"} and sm(amount="few", moments=["call"]) == {"example": "call"} and sm(amount="none") == {} and sm(moments=[]) == {}
for lg in ("ro", "en"):
    ms = BD.moment_scenes(BDD, lg); assert [m for b_ in ms for m, _ in b_] == MO and all(len(b_) <= 4 for b_ in ms)
    for b_ in ms: compile(PV2.edit_py({"kind": "board", "scenes": [s_ for _, s_ in b_]}, [{"w": "unu", "s": 0.2, "e": 0.6}], 12.0), "moments", "exec")
# what comes only if they like it: nothing is chosen before they choose, whatever the AI recommends, and nothing of it is a default of the editor
XT = BD.ids()["extras"]; assert BDD["recommend"]["extras"] == [] and all("extras" not in r_ for r_ in list(BD.table()["by_recipe"].values()) + [BD.table()["default"]])
yes_ = lambda *x_: BD.style_of(P, dict(BDD["recommend"], extras=list(x_))); no_ = yes_()
assert no_["graphics"]["extras"] == [] and "break_at_marks" not in no_["captions"] and "accent_wear" not in no_["captions"] and yes_("worn", "series", "broll")["graphics"]["extras"] == ["series", "broll"]
assert yes_("two_words")["captions"]["max_words"] == 2 and yes_("two_words")["captions"]["break_at_marks"] is True and yes_("worn")["captions"]["accent_round"] == 2 and "extras" not in BD.style_of(P, old_).get("graphics", {})
with open(os.path.join(R, "engine", "defaults.yaml"), encoding="utf-8") as fh: df_ = yaml.safe_load(fh)
assert df_["graphics"]["extras"] is None and df_["graphics"]["tone"] == "both" and not df_["sound"]["pictures"] and not df_["sound"]["parts"] and not df_["captions"].get("break_at_marks") and not df_["captions"].get("accent_wear")
assert df_["music"]["steady"] is None and df_["output"]["deeper"] is False and "deeper" not in no_.get("output", {}) and "steady" not in no_.get("music", {}), "never a default"
assert yes_("until_cut", "names", "deeper", "steady_music")["graphics"]["extras"] == ["until_cut", "names"] and yes_("deeper")["output"] == {"deeper": True} and yes_("steady_music")["music"] == {"steady": True}
assert {o_["id"]: BD.extra_photo(o_) for o_ in BD._extras(P)} == {"series": "scene", "broll": "scene", "until_cut": "until", "illustrations": "scene", "names": "scene", "tall_title": "scene", "side_number": "scene", "passing_word": "scene", "two_words": "near", "worn": "near", "deeper": "two"}, "music only with a track of theirs"
os.makedirs(os.path.join(P, "music"), exist_ok=True); open(os.path.join(P, "music", "a.mp3"), "w").close(); assert BD.extra_photo(BD._extras(P)[-1]) == "waves" and len(BD._extras(P)) == 12; os.remove(os.path.join(P, "music", "a.mp3"))
assert BD.full({"text": "serif"}, True)["sound"] == "moves" and BD.full({"text": "serif"}, True)["extras"] == [], "who chose before keeps the sounds of before"
assert not next(c_ for c_ in BD.categories() if c_["id"] == "sound").get("more") and BD.named("extras", XT, "en").count(",") == 11 and BD.named("extras", [], "ro") == "niciunul"
for lg in ("ro", "en"): xb_ = BD.extra_scenes(P, lg); assert [i_ for b_ in xb_ for i_, _ in b_] == ["series", "broll", "illustrations", "names", "tall_title", "side_number", "passing_word"] and all(len(b_) <= 4 for b_ in xb_); code_ = "\n".join(PV2.edit_py({"kind": "board", "scenes": [s_ for _, s_ in b_]}, [{"w": "unu", "s": 0.2, "e": 0.6}], 12.0, "none", False) for b_ in xb_); compile(code_, "extras", "exec"); assert all(x_ in code_ for x_ in ("looks.tall(", "looks.beside(", "looks.passing(T0, T1, '")) and "X.half(" in code_ and "place='split'" in code_ and "standin_face.jpg" in code_
two = lambda **k: BD.moment(k.pop("m"), dict(BDD, scenes=[dict(s_, points=["planul de luni", "planul", "caietul"]) for s_ in BDD["scenes"]]))
assert two(m="tags")["items"] == ["planul", "caietul"] and len(two(m="ring")["items"]) >= 3 and "planul de luni" not in two(m="ring")["items"], "the same words twice"
assert BD.validate(dict(BDD, fixes=[["iutub", "YouTube"]]), P) == [] and any("fixes" in x for x in BD.validate(dict(BDD, fixes=["iutub"]), P))
assert BD.named("moments", MO, "en") == "all of them" and BD.named("moments", ["tags"], "ro") == "Cuvinte bifate" and BD.named("text", "keyword", "en") == "One big word"
kw = BD.option_style("text", "keyword", P, TS.answers_of(P)); assert kw["captions"]["key_word"] == "alone" and kw["fonts"]["caption_accent"] == "InstrumentSerif-Italic.ttf"
TS.save(BD.path(P), BDD)
assert any("missing: taste/pairs.yaml" in x for x in STG.check(P)) and TS.stage(P)["id"] == "handoff1"
PR = BD.draft_pairs(P); assert TS.validate_pairs(PR, P) == [] and len(PR["pairs"]) == 6, TS.validate_pairs(PR, P)
assert any("predict must be a or b" in x for x in TS.validate_pairs({"pairs": [dict(PR["pairs"][0], predict=None)] + PR["pairs"][1:]}, P))
assert any("want 4-8" in x for x in TS.validate_pairs({"pairs": [dict(x, id=f"{x['id']}{k}") for k in "abc" for x in PR["pairs"]]}, P)), "a long test is refused"
PR["pairs"][5].update(sentence="Nu ai nevoie de curaj azi", predict="curaj")
PR["pairs"].append({"id": "P07", "axis": "emphasis", "question": "?", "a": {"label": "x", "graphic": {"kind": "look", "do": "title", "text": "Azi"}}, "b": {"label": "y"}, "predict": "b", "because": "S03"})
TS.save(TS.tfile(P, "pairs.yaml"), PR); assert STG.check(P) == [] and TS.stage(P)["id"] == "look", (STG.check(P), TS.stage(P))
assert not call("/api/taste/eye")["ready"]
# ---- the page: a few details, the look (previews queued), the eye test
call("/api/answer", {"id": "A2", "value": "9:16", "current": "V5", "v": 4}); assert st_.data["current4"] == "V5" and st_.data["current"] != "V5"
assert call("/taste/../onboarding.json", ok=False) in (403, 404)
bv = call("/api/taste/board"); assert bv["ready"] and len(bv["categories"]) == 11 and bv["choice"] is None and bv["preview"]["state"] == "queued" and len(bv["preview"]["frames"]) == 8, bv
njob = lambda kind: sum(1 for q_ in list(pv_.q.queue) if q_[0] == kind)      # the clip's own preparation is queued too (not run here)
nfull = lambda: njob("full")
n0 = njob("board"); assert n0 in (1, 2, 3) and nfull() == 0 and call("/api/taste/board") and njob("board") == n0            # asking again queues nothing new
PICK = dict(bv["recommend"], text="hand", colour="fresh")
ex_ = next(c_ for c_ in bv["categories"] if c_["id"] == "extras"); assert ex_["opt_in"] and ex_["multi"] and [o_["id"] for o_ in ex_["options"]] == XT[:-1] and bv["recommend"]["extras"] == [] and next(c_ for c_ in bv["categories"] if c_["id"] == "surface")["any"]["extras"]
TS.save(BD.path(P), dict(BDD, recommend=dict(BDD["recommend"], extras=["illustrations"]))); hb_ = call("/api/taste/board"); assert hb_["recommend"]["extras"] == [] and hb_["hint"] == {"extras": ["illustrations"]}, "recommended is not chosen"
TS.save(BD.path(P), BDD)
keys_ = lambda j_: [x_["key"] for x_ in (j_["you"], j_["drawn"], j_["near"]) if x_ and x_.get("key")]
assert keys_(call("/api/taste/board/preview", {"pick": PICK})) != keys_(bv["preview"]) and njob("board") <= 3 and any(x_[1] in keys_(bv["preview"]) for x_ in pv_.idle), "the photos of a choice in between wait"
assert keys_(call("/api/taste/board/preview", {"pick": dict(PICK, motion="punchy", sound="none")})) == keys_(call("/api/taste/board/preview", {"pick": PICK})), "a photo does not show the camera or the sound"
assert keys_(call("/api/taste/board/preview", {"pick": dict(PICK, moments=["roll"])})) == keys_(call("/api/taste/board/preview", {"pick": PICK}))[:2], "a moment they take out leaves the photos"
call("/api/taste/board/preview", {"pick": PICK})
assert call("/api/taste/board/play", {"pick": PICK}, ok=False) == 404 and nfull() == 0, "photos only"
assert call("/api/taste/board/choose", {"pick": dict(PICK, text="nope")}, ok=False) == 400 and call("/api/taste/board/choose", {"pick": {"text": "hand"}}, ok=False) == 400 and call("/api/taste/board/choose", {"pick": dict(PICK, moments=["nope"])}, ok=False) == 400
# the eye test of the recommended look is drawn ahead, before the demos; what they keep is found again, what they change is dropped
op_ = call("/api/taste/board/looks"); ah = [x for x in pv_.idle if x[1] in pv_.ahead]; assert len(ah) >= 8 and set(op_["graphics"]) == set(BD.looks()) and len(op_["text"]) == 7 and list(op_["moments"]) == MO and sorted(op_["extras"]) == sorted(["series", "broll", "illustrations", "names", "tall_title", "side_number", "passing_word", "two_words", "worn"]) and nfull() == 0
assert call("/api/taste/board/choose", {"pick": PICK})["stage"]["id"] == "eyetest" and BD.chosen(P) == PICK
assert "nothing to write now" in STG.bundle(P) and "storyboard choice" in STG.bundle(P)
e_ = call("/api/taste/eye"); raw = json.dumps(e_)                                 # no prediction reaches the page before the pick
assert e_["ready"] and e_["current"] == "P01" and "predict" not in raw and "because" not in raw and "S03" not in raw
assert e_["pairs"][0]["preview"]["a"]["state"] == "queued" and e_["pairs"][5]["kind"] == "word" and e_["pairs"][5]["words"][4] == "curaj"
spec_ = TS.chosen_spec(P); sd = TS.pair_sides(P, PR["pairs"][1], spec_); assert sd["a"][1] == {"kind": "none"} and sd["b"][1]["kind"] == "look"
assert TS.pair_sides(P, PR["pairs"][6], spec_)["a"][1]["look"] == PICK["graphics"], "a graphic without a look takes the one they chose"
assert TS.pair_sides(P, {"a": {"graphic": {"kind": "look", "look": "world", "do": "title", "text": "x"}}, "b": {}}, spec_) is None or PICK["graphics"] == "world", "a pair about another look is not asked"
assert TS.pair_sides(P, PR["pairs"][1], (spec_[0], {"kind": "none"})) is None and TS.pair_sides(P, dict(PR["pairs"][0], b=PR["pairs"][0]["a"]), spec_) is None      # nothing to choose between
M_ = lambda i: TS.pair_moment(TS.pair_sides(P, PR["pairs"][i], spec_)); assert [M_(i)["focus"] for i in range(5)] == ["accent", "graphic", "graphic", "accent", "accent"]
assert TS.pair_sides(P, {"a": {"label": "x", "style": {"rhythm": {"key_zoom": "push_in"}}}, "b": {"label": "y", "style": {"rhythm": {"key_zoom": "none"}}}}, spec_) is None, "two photos can't show a camera move"
for n_, px_ in (("eq0", 0), ("eq1", 0), ("eq2", 60)): im_ = Image.new("RGB", (540, 960), (90, 80, 70)); ImageDraw.Draw(im_).rectangle([200, 600, 200 + px_, 630], fill=(255, 214, 0) if px_ else (90, 80, 70)); im_.save(os.path.join(d, n_ + ".jpg"))
assert PV.same_photo(os.path.join(d, "eq0.jpg"), os.path.join(d, "eq1.jpg")) and not PV.same_photo(os.path.join(d, "eq0.jpg"), os.path.join(d, "eq2.jpg")), "a pair nobody can tell apart is not asked"
W_ = {"end": 14.0, "accent": "trebuie", "words": [{"w": "Mâine,", "s": 6.0}, {"w": "trebuie", "s": 9.7}]}                       # both sides start at the same moment, and it holds the difference
assert PV.short_start({"at": "mâine", "focus": "graphic"}, None, W_) == 4.8 and round(PV.short_start({"at": "mâine", "focus": "accent"}, None, W_), 1) == 6.7 and PV.short_start({"at": "mâine", "focus": "zoom"}, None, W_) == 7.0
picks = {"P01": "b", "P06": "azi"}; seen = []
while True:
    e_ = call("/api/taste/eye")
    if e_["done"]: break
    pid = e_["current"]; seen.append(pid)
    r_ = call("/api/taste/pick", {"id": pid, "pick": picks.get(pid, "a"), "seconds": 1.5})
ch = TS.load(TS.tfile(P, "choices.yaml")); sk = {x["pair"] for x in ch.get("skipped") or []}; got = {x["pair"]: x for x in ch["picks"]}
assert call("/api/taste/pick", {"id": "P01", "pick": "a"}, ok=False) == 400       # already picked
assert got["P01"]["hit"] is False and got["P01"]["seconds"] == 1.5 and got["P02"]["hit"] is True and got["P06"]["hit"] is False and not (sk & set(seen))
assert TS.settled_axes([{"axis": "x", "hit": True}] * 3) == {"x"}
n_hit = sum(1 for x in ch["picks"] if x["hit"]); assert ch["done"] and ch["score"]["text"]["ro"] == f"Am prezis {n_hit} din cele {len(ch['picks'])} alegeri ale tale.", ch["score"]
assert e_["score"]["hits"] == n_hit and TS.stage(P)["id"] == "finish"
# another look afterwards: the test was taken inside the old one, so it starts again; the same look keeps it
keep_ = open(TS.tfile(P, "choices.yaml"), encoding="utf-8").read(); BD.choose(P, PICK); assert TS.stage(P)["id"] == "finish"
BD.choose(P, dict(PICK, colour="warm")); assert TS.stage(P)["id"] == "eyetest"; BD.choose(P, PICK); open(TS.tfile(P, "choices.yaml"), "w", encoding="utf-8").write(keep_)
# ---- Finish: style.yaml = the defaults + their look + the eye-test picks; the business is not in the files at all
fz = call("/api/finish", {"v": 4}); assert fz["ok"] and FIN["v"] == 4 and st_.data["current4"] == "V12" and st_.data["done"]
sy = yaml.safe_load(open(os.path.join(P, "style.yaml"), encoding="utf-8")); by = yaml.safe_load(open(os.path.join(P, "brief.yaml"), encoding="utf-8"))
assert sy["captions"]["accent_style"] == "highlight" and by["taste"]["storyboard"] == PICK and sy["preferences"]["graphics_family"] == PICK["graphics"] and by["style_priority"].startswith("taste_first")
assert sy["handle"] != "yourhandle" or not sy.get("name") or sy["name"] == "Your Brand", "a placeholder could show in a video"
for k in ("business", "mission", "persona", "platforms", "tone", "cta", "strategy", "understood"): assert k not in by, k
for x in ("strategist", "poziționare", "afacere"): assert x not in fz["document"], x
assert TS.stage(P)["id"] == "handoff2" and "HAND-OFF 2" in STG.bundle(P) and "MISS" in STG.bundle(P) and [x["id"] for x in call("/api/steps")["steps"]] == ["V5", "V8", "V10", "V12"]
# ---- the review page's reactions (taste/log.yaml) reach the assistant; a `review:` reaction can confirm a rule
assert "Reactions on finished videos" not in STG.bundle(P)
TS.save(TS.tfile(P, "log.yaml"), [{"date": "2026-12-21", "project": "pilot", "t": 4.2, "reaction": "too much", "note": "prea mare", "on_screen": [{"kind": "graphic", "label": "banner"}], "status": "candidate"},
                                 {"date": "2026-12-20", "project": "pilot", "t": 9.0, "reaction": "keep this", "note": "", "on_screen": [], "status": "applied"}])
b3 = STG.bundle(P); assert "Reactions on finished videos" in b3 and "prea mare" in b3 and "banner" in b3 and "at 9.0 s" not in b3
# ---- hand-off 2, after Finish: the rules; a confirmed rule's plain values go into style.yaml, a testing one's do not
RU = {"signature": [{"text": "Pauza dinaintea ideii rămâne goală", "evidence": ["storyboard:motion"]}, {"text": "Un singur accent pe frază"}],
      "never": [{"text": "Culori neon", "evidence": ["eye_test:P02"]}, "Tranziții care se rotesc"],
      "rules": [{"id": "keep-pauses", "when": "o pauză de 0,6-1,5 s înainte de fraza-cheie", "do": "o păstrezi, fără grafic", "because": "P01", "status": "confirmed", "evidence": ["storyboard:text", "eye_test:P01"], "style": {"captions": {"size": 84}}},
                {"id": "warm-accent", "when": "accentul", "do": "culoare caldă", "because": "S01-S03", "status": "inferred", "evidence": ["image:S02"]},
                {"id": "try-zoom", "when": "ideea-cheie", "do": "push-in", "because": "de testat", "status": "testing", "evidence": ["clip:C01@0:14"], "style": {"rhythm": {"key_zoom": "punch_in"}}}],
      "look": "Întuneric cald, mult spațiu gol.", "sound": "Aproape liniște; un pop moale."}
badr = TS.validate_rules({**RU, "rules": [dict(RU["rules"][0], evidence=["image:S01"])] + RU["rules"][1:], "signature": RU["signature"][:1]}, P)
assert any("confirmed needs" in x for x in badr) and any("signature moves" in x for x in badr), badr
TS.save(TS.tfile(P, "rules.yaml"), RU); assert TS.validate_rules(RU, P) == []
# ---- hand-off 2, part 2: the graphics designed from the screenshots; the client keeps, changes or drops each one (nothing is rendered here)
import elements as EL
assert TS.stage(P)["id"] == "handoff2" and "do not copy" in STG.bundle(P) and "S01" in STG.bundle(P) and any("original elements" in x for x in STG.check(P))
import re
page = re.search(r"```html\n(.*?)```", open(os.path.join(R, "docs", "ELEMENTS.md"), encoding="utf-8").read(), re.S).group(1)      # the skeleton of the guide keeps its own contract
os.makedirs(os.path.join(P, "elements"), exist_ok=True); els = []
for i in range(3):
    open(os.path.join(P, "elements", f"e{i}.html"), "w", encoding="utf-8").write(page)
    els.append({"step": None, "label": f"Element {i}", "element": f"elements/e{i}.html", "from": ["S01"], "why": "o idee pe rând", "changed": "altă formă, alt font", "variables": {"title": "da"}, "front": i == 2})
EL.save(P, {"items": [dict(els[0], changed="", **{"from": ["S99"]}), dict(els[1], element="../x.html"), dict(els[2], variables={"nope": 1})]})
# they hear what will be drawn, in plain words, and nothing is drawn before their yes
import contextlib, io
def el(*a_):
    b_ = io.StringIO()
    with contextlib.redirect_stdout(b_): return EL.cli(P, *a_), b_.getvalue()
keep_ = EL.load(P); r_ = el(True); assert r_[0] == 1 and "needs `what`" in r_[1], r_
EL.save(P, {"items": [{"step": None, "label": f"Bilet {i}", "what": "o hârtie mică deasupra capului"} for i in range(3)]})
for a_ in ((True,), ()): r_ = el(*a_); assert r_[0] == 3 and "• Bilet 2: o hârtie mică" in r_[1] and "NOTHING IS DRAWN YET" in r_[1] and not EL.agreed(EL.load(P)), r_
assert not any("want 1-" in x for x in EL.validate(P, {"items": []}, {"S01"})) and any("want 1-" in x for x in EL.validate(P, {"agreed": True, "items": []}, {"S01"}))      # they may take some off the list
EL.save(P, keep_)
be = TS.element_problems(P); assert all(any(k in x for x in be) for k in ("needs `changed`", "`from` must list", "inside elements/", "does not have")), be
EL.save(P, {"items": els}); assert all("./fyem elements" in x for x in STG.check(P)) and len(STG.check(P)) == 3, STG.check(P)
def rendered(only=range(3)):                                                      # what `./fyem elements` leaves behind
    d_ = EL.load(P)
    for i in only: d_["items"][i].update(preview=f"e{i}.mp4", rev=EL._rev(P, d_["items"][i]), decision=None); open(os.path.join(P, "proposal", f"e{i}.mp4"), "wb").write(b"x")
    EL.save(P, d_)
rendered(); assert STG.check(P) == [] and TS.stage(P)["id"] == "elements", STG.check(P)
# a card over the whole screen: only for who said yes, then exactly one, designed for them; it needs no screenshot, but it needs their yes too
SB_ = BD.load(P); TS.save(BD.path(P), dict(SB_, choice=dict(SB_["choice"], extras=["series"]))); assert EL.wants_card(P) and any("card over the whole screen" in x for x in TS.element_problems(P)) and "card_serie.html" in STG.bundle(P)
open(os.path.join(P, "elements", "card.html"), "w", encoding="utf-8").write(page); keep_p = EL.load(P); cd_ = {"step": None, "card": True, "label": "Cardul", "element": "elements/card.html", "from": [], "why": "serif și culoarea lor", "variables": {"title": "seria"}, "surface": "lib:light_paper"}
cd_.update(rev=EL._rev(P, cd_), preview="card.mp4", decision=None); open(os.path.join(P, "proposal", "card.mp4"), "wb").write(b"x"); EL.save(P, dict(keep_p, items=keep_p["items"] + [cd_])); assert TS.element_problems(P) == [] and EL.validate(P, {"items": [cd_]}, set()) == [], TS.element_problems(P)
assert EL._rev(P, dict(cd_, surface="lib:dark_grid")) != cd_["rev"] and "X.card(" in PV2.edit_py({"kind": "element", "card": True, "file": "elements/card.html", "dur": 3.2, "surface": "lib:light_paper", "variables": {}}, [{"w": "unu", "s": 0.2, "e": 0.6}], 12.0)
TS.save(BD.path(P), SB_); assert any("did not say yes" in x for x in TS.element_problems(P)); EL.save(P, keep_p); assert STG.check(P) == []
assert [x["id"] for x in call("/api/steps")["steps"]] == ["V14"] and call("/api/finish", {"v": 4}, ok=False) == 400      # the page now shows only these
assert call("/api/proposal", {"i": 0, "decision": "poate"}, ok=False) == 400
call("/api/proposal", {"i": 0, "decision": "ok"}); call("/api/proposal", {"i": 1, "decision": "change", "note": "mai mare"}); assert TS.stage(P)["id"] == "redo" and "mai mare" in STG.bundle(P) and STG.check(P)
open(os.path.join(P, "elements", "e1.html"), "a", encoding="utf-8").write("<!-- v2 -->"); rendered([1]); assert TS.stage(P)["id"] == "elements"       # a new version: asked again
call("/api/proposal", {"i": 1, "decision": "ok"}); call("/api/proposal", {"i": 2, "decision": "drop"})
assert TS.stage(P)["id"] == "done" and STG.check(P) == [], STG.check(P)
EL.save(P, dict(EL.load(P), skip="")); d_ = EL.load(P); EL.save(P, {"items": [], "skip": "HyperFrames nu pornește"}); assert TS.stage(P)["id"] == "done"; EL.save(P, d_)
rr = call("/api/taste/rules"); assert rr["ready"] and "Semnătura" in rr["markdown"] and "keep-pauses" in rr["markdown"] and "Am prezis" in rr["markdown"]
# ---- "Save my choices": the confirmed / inferred rules and the kept graphics are compiled; `./fyem strategy --check` does the same for new rules
fz = call("/api/finish", {"v": 4}); assert fz["ok"] and st_.data["done"]
sy = yaml.safe_load(open(os.path.join(P, "style.yaml"), encoding="utf-8")); by = yaml.safe_load(open(os.path.join(P, "brief.yaml"), encoding="utf-8"))
assert [c_["file"] for c_ in sy["preferences"]["custom_elements"]] == ["elements/e0.html", "elements/e1.html"] and sy["preferences"]["custom_elements"][0]["variables"] == {"title": "da"}
spec, _g = TS.chosen_spec(P)
assert sy["captions"]["size"] == 84 and sy["rhythm"]["key_zoom"] != "punch_in" and sy["captions"]["accent_style"] == "highlight"
if "fonts" in (spec or {}) and spec["fonts"].get("caption_regular"): assert sy["fonts"]["caption_regular"] == spec["fonts"]["caption_regular"]
assert by["taste"]["storyboard"] == PICK and sy["preferences"]["graphics_family"] == PICK["graphics"] and sy["captions"]["accent_style"] and by["taste"]["eye_test"]["hits"] == n_hit and by["style_priority"].startswith("taste_first")
assert CP.check_keys(sy) == [], CP.check_keys(sy)
docf = os.path.join(P, "identitatea-mea-video.md"); doc4 = open(docf, encoding="utf-8").read()
for k_ in ("## Constituția gustului meu", "### Semnătura", "**keep-pauses** (confirmată)", "### Niciodată", "Culori neon", "### Cum arată", "### Cum sună", "Am prezis",
           "## Ce am arătat", "Pentru asistentul tău AI"):
    assert k_ in doc4, k_
assert fz["document"] == doc4 and DOC.build(P, "en").count("## My taste constitution") == 1
zb = DOC.zip_bytes(P, "ro"); zn = ZF.ZipFile(io.BytesIO(zb)).namelist(); assert "taste/rules.yaml" in zn and "evidence/screenshots_sheet.jpg" in zn and any(n_.startswith("evidence/screenshots/") for n_ in zn), zn
assert TS.stage(P)["id"] == "done" and not STG._apply(P)
RU["rules"][0]["style"] = {"captions": {"size": 88}}; TS.save(TS.tfile(P, "rules.yaml"), RU); os.utime(TS.tfile(P, "rules.yaml"), (2e9, 2e9))
assert STG.cli(P, True) == 0 and yaml.safe_load(open(os.path.join(P, "style.yaml"), encoding="utf-8"))["captions"]["size"] == 88 and os.path.exists(os.path.join(P, "style.previous.yaml"))
# ---- a profile finished with the longer onboarding stays finished: its mirror is still read, nothing new is asked
TS.save(TS.tfile(P, "hypotheses.yaml"), {"statements": [{"id": "H01", "text": "Faci pauze", "answer": "true"}]}); EL.save(P, {"items": []})
TS.save(TS.tfile(P, "pairs.yaml"), {"direction": "storyboard", "pairs": [dict(PR["pairs"][0], id=f"P{i:02d}") for i in range(1, 17)]})
assert TS.stage(P)["id"] == "done" and STG.check(P) == [] and "Faci pauze" in STG.bundle(P) and "Faci pauze" in DOC.build(P, "ro")
srv.shutdown(); shutil.rmtree(work)
print("onboarding OK:", len(ids), "v3 steps,", len(v4ids), "v4 steps,", len(types), "types; v4 walk-through:", len(seen), "pairs asked,", len(sk), "skipped, score", ch["score"]["text"]["en"]); shutil.rmtree(d)

