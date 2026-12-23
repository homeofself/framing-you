"""Self-check of the library (engine/library.py), the pages of the look `cards`, the one camera move per shot with its sound, and the shot
tags of the storyboard. Run twice: with the files of library/, and without them (the editor's own versions).  python setup/test_library.py"""
import json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "engine"))
if "--bare" not in sys.argv: other = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--bare"], env=dict(os.environ, FYEM_LIBRARY="/nonexistent"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
d = tempfile.mkdtemp(); w = os.path.join(d, "work"); os.makedirs(w); os.environ["FYEM_PROJECT"] = d
with open(os.path.join(d, "project.yaml"), "w", encoding="utf-8") as f: f.write("name: t\nformat: '9:16'\nlanguage: ro\n")
with open(os.path.join(w, "edl.json"), "w") as f: json.dump({"fps": 25, "N": 500, "END": 20.0, "segments": [{"P": 0.0, "P_end": 8.0, "S": 0.0, "T": 0.0}, {"P": 8.0, "P_end": 20.0, "S": 8.0, "T": 8.0}]}, f)
box = [380, 700, 320, 440, 460, 860, 620, 860, 540, 960, 470, 1040, 610, 1040, 0.9]
with open(os.path.join(w, "faces.json"), "w") as f: json.dump({r: [box] * 500 for r in ("R1", "R2")}, f)
os.chdir(w)
import numpy as np
import library as LB, look_surfaces as SF, rhythm, storyboard as SB, timeline as TL, shots_lib as S, gx, config
import looks as L

# ---- the catalogue: plain ids, a label in both languages, and every id works with or without its file
for what in LB.SUB:
    ids = LB.ids(what); assert len(ids) == len(set(ids)) and all(i.isascii() and i == i.lower() and " " not in i for i in ids), what
    for i in LB.table()[what]: assert what != "backgrounds" or (i["label"]["ro"] and i["label"]["en"]), i
tone = {i["id"]: i["tone"] for i in LB.table()["backgrounds"]}; assert set(tone.values()) == {"dark", "light", "mid"}, set(tone.values())
for i in LB.ids("backgrounds"):
    f = SF.frame("lib:" + i, 10, {}); assert f.shape == (1920, 1080, 3) and 0 <= f.min() and f.max() <= 1.001, i
    assert tone[i] == "mid" or (np.asarray(f)[::8, ::8].mean() > 0.4) == LB.light(i), (i, "the ink on it is chosen by its tone")
for i in LB.ids("marks"):
    a, b = (np.asarray(m)[..., 3].sum() if m is not None else None for m in (LB.mark_frame(i, 0.3), LB.mark_frame(i, 1.0)))
    if b is not None: assert b > 50 and a < b, (i, "it draws itself on")
for k in LB.OWN: assert LB.own_mark(k, 0.3)[..., 3].sum() < LB.own_mark(k, 1.0)[..., 3].sum(), k
heard = [i for i in LB.ids("sounds") if LB.sound(i) is not None]
assert {"whoosh_1", "whoosh_2", "whoosh_3", "pop_1", "paper"} <= set(heard) and all(np.abs(LB.sound(i)).max() > 0.02 for i in heard), heard

# ---- the zoom sound is as long as the zoom, and as fast: quiet at both ends, full in the middle
for sec in (1.0, 1.4, 2.0):
    y = LB.zoom(sec); n = int(sec * LB.SR); assert y.shape == (n, 2) and np.abs(y).max() > 0.02 and np.abs(y[[0, -1]]).max() < 0.01, sec
    if LB.sound("zoom") is not None: continue                                   # the file is a row of ticks: the shape is measured on an even sound
    y = LB.zoom(sec, np.random.default_rng(1).standard_normal((LB.SR, 2)) * 0.2)
    r = lambda a, b: float(np.sqrt((y[int(a * n):int(b * n)] ** 2).mean())); assert r(0.35, 0.65) > 1.5 * max(r(0, 0.08), r(0.92, 1)) and r(0.35, 0.65) > 0, sec

# ---- the camera moves once until the next cut, and holds
rhythm.MOVES.clear(); L.zoom(1.0, 1.4); L.zoom(4.0, 1.2); L.zoom(9.0, 1.5); L.zoom(19.4, 1.4)
left = rhythm.settle([(0, 8), (8, 20)], [], []); assert [m["t0"] for m in rhythm.MOVES] == [1.0, 9.0] and len(left) == 2 and "already has" in left[0][1], (rhythm.MOVES, left)
z, _ = rhythm.plan([dict(m, move=True) for m in rhythm.MOVES], "none", [0, 8, 20], {}, end=20.0)
at = lambda t: next((s0 + (s1 - s0) * (t - a) / (b - a) for a, b, s0, s1 in z if a <= t < b), 1.0)
assert at(0.5) == 1.0 and abs(at(2.45) - 1.12) < 0.01 and at(5.0) == at(7.9) == at(2.45) and at(8.2) == 1.0 and at(1.7) > 1.02, z
rhythm.MOVES.clear()

# ---- every kind of page draws, half a screen and full; dark and light by turns
acts = [("title", ("O *idee clară*", "partea unu")), ("points", (["unu", "doi", "trei"],)), ("number", ("3x", "mai repede")), ("headline", ("Oamenii *citesc* înainte să asculte",)),
        ("hub", ("tu", ["poveste", "ritm"])), ("versus", ("mult", "clar")), ("ending", ("Începe *azi*",))]
for place in ("full", "split"):
    for kind, args in acts:
        TL.reset_windows(); S.POPS.clear(); S.FRONT.clear(); kw = {"look": "cards"} if kind in ("title", "points", "number", "ending") else {}
        getattr(L, kind)(1, 5, *args, place=place, **kw); bg = TL.WIN["bg"][0]; assert bg["mode"] == place and str(bg["bg"]).startswith("look:lib:"), (kind, bg)
        got = [fn(TL.f(4.2))[0][0] for t0, t1, fn in S.POPS + S.FRONT if t0 <= 4.2 < t1]; assert any(np.asarray(g)[..., 3].max() > 200 for g in got), (kind, place)
TL.reset_windows(); S.POPS.clear(); S.FRONT.clear(); L.WINDOWS.clear()
for i in range(3): L.title(1 + 6 * i, 3 + 6 * i, "O *idee*", look="cards", place="full")
assert [LB.light(b["bg"][9:]) for b in TL.WIN["bg"]] in ([False, True, False], [True, False, True]), TL.WIN["bg"]
full = lambda *ts: [dict(t0=a, t1=b, full=True) for a, b in ts]
assert not L.budget(full((5, 8), (20, 23)), 60, None, 1, 4, 0.25) and L.budget(full((5, 8), (8, 11), (11, 14)), 60, None, 1, 4, 0.25) and L.budget(full((0, 4), (10, 14), (20, 24), (30, 34), (40, 44)), 60, None, 1, 4, 0.25)

# ---- the storyboard names what kind of shot a scene is
win = {"bg": [dict(t0=2, t1=4, mode="full", bg="look:lib:dark_grid", note="x"), dict(t0=6, t1=8, mode="split", bg="look:lib:cardboard", note="x")], "broll": [[10, 12, "a.mp4", 0]]}
sc = lambda a, b, items=(): dict(t0=a, t1=b, frame=int((a + b) / 2 * 25), items=[dict(kind=k, label="") for k in items])
assert SB.shot(sc(2, 4), win)["kind"] == "full" and SB.shot(sc(2, 4), win)["background"]["id"] == "dark_grid" and SB.shot(sc(6, 8), win)["kind"] == "split"
assert SB.shot(sc(10, 12), win)["kind"] == "broll" and SB.shot(sc(0, 2), win) == {"kind": "you"} and SB.shot(sc(0, 2, ["text"]), win)["kind"] == "room"
s_ = SB.shot(sc(0, 2), win, [dict(t0=0.5, t1=1.9, out=False)], [dict(t=0.5, type="zoom"), dict(t=1.0, type="lib", name="whoosh_2"), dict(t=3, type="pop")]); assert s_["camera"] == "in" and s_["sounds"] == ["zoom", "whoosh"], s_
words = [{"w": "unu", "s": x, "e": x + 0.3} for x in np.arange(0, 14, 0.5)]; got = SB.plan(words, SB.items([], [], [], [], win), 14.0, 25, 350)
assert {2, 4, 6, 8} <= {s["t0"] for s in got} and " ".join(s["words"] for s in got).split() == ["unu"] * len(words), "a page is a scene of its own"

if "--bare" in sys.argv: print("bare OK"); sys.exit()
out = other.communicate()[0]; assert other.returncode == 0 and "bare OK" in out, out[-1500:]
n = {k: sum(LB.has(k, i) for i in LB.ids(k)) for k in LB.SUB}
print(f"library OK: {', '.join(f'{v} {k}' for k, v in n.items())} here, and everything works without them too")
