"""Self-check of the small moments (engine/looks/around.py, moving.py), the flash of light and the key word alone: they draw, they keep off the face,
their figures are right.  python setup/test_moments.py   (runs itself again for 16:9)"""
import contextlib, io, json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "engine")); WIDE = "--wide" in sys.argv
if not WIDE: other = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--wide"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
d = tempfile.mkdtemp(); w = os.path.join(d, "work"); os.makedirs(w); os.environ["FYEM_PROJECT"] = d
with open(os.path.join(d, "project.yaml"), "w", encoding="utf-8") as f: f.write(f"name: t\nformat: '{'16:9' if WIDE else '9:16'}'\nlanguage: ro\naccents: [curaj]\n")
with open(os.path.join(w, "edl.json"), "w") as f: json.dump({"fps": 25, "N": 500, "END": 20.0, "segments": [{"P": 0.0, "P_end": 8.0, "S": 0.0, "T": 0.0}, {"P": 8.0, "P_end": 20.0, "S": 8.0, "T": 8.0}]}, f)
x, y = (800, 380) if WIDE else (380, 760); box = [x, y, 320, 440, x + 80, y + 160, x + 240, y + 160, x + 160, y + 260, x + 90, y + 340, x + 230, y + 340, 0.9]
with open(os.path.join(w, "faces.json"), "w") as f: json.dump({r: [box] * 500 for r in ("R1", "R2")}, f)
os.chdir(w)
import numpy as np
import config, layers, light, storyboard as SB, timeline as TL, shots_lib as S, gx
import looks as L
from looks import around, kit, moving

def said(fn):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): r = fn()
    return r, out.getvalue()

# ---- figures: digits that turn, values in between, written the way the creator writes them
assert moving._reel("6", "7") == ["6", "7"] and moving._reel("9", "2") == ["9", "0", "1", "2"] and moving._reel("4", "4") == ["4"] and moving._reel(".", "3") == [".", "3"]
f, a, b = moving._between("10.000", "500"); assert (f(0), f(1), a, b) == ("10.000", "500", 10000, 500) and f(0.5) == "5.250"
f, a, b = moving._between("3,5%", "12%"); assert f(1) == "12%" and f(0) == "3,5%" and "," in f(0.5) and f(0.5).endswith("%")

# ---- every moment draws, stands still at the end, and keeps off the face
MO = {"tags": lambda: L.tags(1, 5, ["parola", ("aplicația", 2.0), ("SMS", 3.0, "x")]), "corners": lambda: L.corners(1, 5), "call": lambda: L.call(1, 5, "Banca", "te sună"), "send": lambda: L.send(1, 5, "photo", "disk", at=2.2),
      "fill": lambda: L.fill(1, 5, 0.75, "din spațiu"), "roll": lambda: L.roll(1, 5, 2026, 2027, at=2), "slider": lambda: L.slider(1, 5, "10.000", "500", "mașini", at=3), "ring": lambda: L.ring(1, 5, "același sistem", ["Ana", "Mihai", "Ioana", "Radu"]),
      "waves": lambda: L.waves(1, 5, "vocea ta", "copia ei", at=2.5), "network": lambda: L.network(1, 5, "1.200", "de oameni")}
assert set(MO) | {"flash"} == set(L.MOMENTS)
face = (int(box[0] - 0.2 * box[2]), int(box[1] - 0.5 * box[3]), int(box[0] + 1.2 * box[2]), int(box[1] + box[3]))
def drawn(t, which): return [np.asarray(fn(TL.f(t))[0][0])[..., 3] for t0, t1, fn in which if t0 <= t < t1]
for name, go in MO.items():
    TL.reset_windows(); S.POPS.clear(); S.FRONT.clear(); L.WINDOWS.clear(); go(); al = drawn(4.4, S.POPS + S.FRONT)
    assert al and max(a.max() for a in al) > 200, (name, "draws nothing"); assert L.WINDOWS and L.WINDOWS[0]["kind"] == name, name
    for a in drawn(4.4, S.FRONT): assert (a[face[1]:face[3], face[0]:face[2]] > 40).mean() < 0.005, (name, "in front of the face")
    if name in ("tags", "send", "fill", "call") and not WIDE:
        for a in al: ys = np.where((a > 60).any(1))[0]; assert ys[-1] < face[3], (name, "belongs above or beside the head", ys[-1])
    full = any(g["mode"] == "full" for g in TL.WIN["bg"]); assert full == (name in ("slider", "ring", "waves", "network")), (name, full)
    assert bool(full) == bool(L.WINDOWS[0]["full"]), name

# the middle of the ring never runs into the names, however long they are
from PIL import ImageFont
for names in (["planul", "caietul 6", "planul de luni", "lucruri bune"], ["inteligența artificială", "montajul", "subtitrări clare"], [f"numele {i}" for i in range(6)], ["un nume destul de lung"] * 5):
    its = [(q, 1.0) for q in names]; z = moving.Card(1, 5, "full", None); rx, ry = min(z.w / 2 - 20, 0.40 * z.w), min(z.h / 2 - 50, 0.46 * z.w); si = min([70 * kit.K] + [kit.fit("main", q, z.w * 0.42, 70 * kit.K, 46)[1] for q in names]) if hasattr(kit, "K") else 60
    fi = kit.font("main", si); pt = lambda q: (z.cx + rx * np.cos(q), z.cy + ry * np.sin(q))
    ang, at, ls, sc = max((moving._circle(z, "Un pas pe zi", its, si, fi, pt, u) for u in (0, np.pi / len(its))), key=lambda r: r[3]); fc = kit.font("accent", sc); half = max(fc.getlength(l) for l in ls) / 2; tall = (0.9 + 1.05 * (len(ls) - 1)) * sc / 2
    assert sc >= (44 if len(names[0]) < 22 or len(names) < 5 else 30) * (0.6 if WIDE else 1) and not any(abs(py - z.cy) < tall + 0.4 * si and abs(px - z.cx) < half + fi.getlength(q) / 2 for (px, py), q in zip(at, names)), (names, sc)

# five names that long leave the middle too small to read: it is not hidden, TEXT CHECK says it
import legible
TL.reset_windows(); S.POPS.clear(); S.FRONT.clear(); L.WINDOWS.clear(); legible.NOTES.clear(); L.ring(1, 5, "Un pas pe zi", ["un nume destul de lung"] * 5)
if not WIDE: assert any("pas" in str(n) for n in legible.NOTES) and "TEXT CHECK: every text can be read" not in said(lambda: legible.graphics({}, None))[1]

# ---- the light: a few frames, gone at the end, on the nearest cut, rare; the ones the creator left out are said
for k in light.KINDS:
    fr = [light.frame(k, i) for i in range(light.FRAMES[k])]; al = [float(f_[1].mean()) for f_ in fr]; assert al[0] > 0.3 and al[-1] < 0.1 and al == sorted(al, reverse=True), (k, al)
    assert light.frame(k, light.FRAMES[k]) is None and all((f_[0] <= f_[1] + 1e-3).all() for f_ in fr), k
TL.reset_windows(); L.FLASHES.clear(); L.flash(8.2); fl, t = said(layers.settle_light); assert fl[0]["t"] == 8.0 and "LIGHT" not in t and light.at(200, TL.WIN["flash"]) is not None and light.at(199, TL.WIN["flash"]) is None
assert [e["name"] for e in layers.light_sounds(fl, [])] == ["whoosh_4"] and layers.light_sounds(fl, [dict(t=8.05, name="whoosh_1")]) == []
L.flash(4.0); L.flash(9.0); _, t = said(layers.settle_light); assert "middle of a shot" in t and "too close" in t and "at most 2" in t, t
L.FLASHES.clear(); TL.reset_windows(); assert not said(layers.settle_light)[0] and "flash" not in TL.WIN
config.STYLE.setdefault("graphics", {})["moments"] = ["tags"]; assert "left this one out" in said(lambda: L.corners(1, 3))[1] and "left this one out" not in said(lambda: L.tags(1, 3, ["da"]))[1]; config.STYLE["graphics"]["moments"] = None

# ---- the storyboard of a video names them
sc = dict(t0=8.0, t1=11.0, frame=240, items=[dict(kind="moment", label="tags"), dict(kind="text", label="parola")])
sh = SB.shot(sc, {"bg": [], "flash": [{"t": 8.0, "kind": "edge"}]}); assert sh["kind"] == "you" and sh["moments"] == ["tags"] and sh["light"] is True, sh
sh = SB.shot(dict(sc, items=[dict(kind="moment", label="roll")] + sc["items"][1:]), {"bg": []}); assert sh["kind"] == "room" and "light" not in sh, sh

# ---- captions: the key word by itself, large, on the same line; the .srt keeps the phrase whole
import soundfile as sf
ws = "Nu ai nevoie de curaj azi ca să începi".split(); json.dump([dict(w=q, s=round(0.4 + 0.4 * i, 2), e=round(0.75 + 0.4 * i, 2), line=0) for i, q in enumerate(ws)], open("words_final.json", "w")); sf.write("voice_raw.wav", np.random.default_rng(1).uniform(-0.2, 0.2, 48000 * 20).astype(np.float32), 48000)
json.dump({"bg": [], "broll": []}, open("windows.json", "w"))
for mode in ("words", "phrase"):
    st = {"captions": {"key_word": "alone", "mode": mode, "break_by": "meaning", "max_chars": 24, "max_words": 5}, "output": {}}
    r = subprocess.run([sys.executable, os.path.join(ROOT, "engine", "captions.py")], env=dict(os.environ, FYEM_STYLE=json.dumps(st), PYTHONPATH=os.path.join(ROOT, "engine")), capture_output=True, text=True, encoding="utf-8"); assert r.returncode == 0, r.stderr[-900:]
    cs = json.load(open("captions.json", encoding="utf-8")); k = [c for c in cs if c["acc"] == "key"]; assert len(k) == 1 and k[0]["text"] == "curaj", [c["text"] for c in cs]
    rest = [c for c in cs if c["acc"] != "key"]; tall = lambda c: c["g1"] - c["g0"]; assert tall(k[0]) > 1.4 * max(map(tall, rest)), mode
    if not WIDE: assert abs((k[0]["y"] + k[0]["g0"]) - (rest[0]["y"] + rest[0]["g0"])) < 60, "it stands on the same line"
    srt = open(os.path.join(config.OUT, "t.srt"), encoding="utf-8").read(); assert " ".join(l for l in srt.splitlines() if l and not l[0].isdigit()) == " ".join(ws), srt
    if mode == "phrase": assert "de curaj" in srt or "curaj azi" in srt, srt
long = "responsabilităților"; json.dump([dict(json.loads(json.dumps(q)), w=long if q["w"] == "curaj" else q["w"]) for q in json.load(open("words_final.json", encoding="utf-8"))], open("words_final.json", "w"))
with open(os.path.join(d, "project.yaml"), encoding="utf-8") as f: y_ = f.read()
with open(os.path.join(d, "project.yaml"), "w", encoding="utf-8") as f: f.write(y_.replace("curaj", long))
r = subprocess.run([sys.executable, os.path.join(ROOT, "engine", "captions.py")], env=dict(os.environ, FYEM_STYLE=json.dumps({"captions": {"key_word": "alone", "key_scale": 2.4, "mode": "words", "size": 96}}), PYTHONPATH=os.path.join(ROOT, "engine")), capture_output=True, text=True, encoding="utf-8"); assert r.returncode == 0, r.stderr[-900:]
from PIL import Image
k = [c for c in json.load(open("captions.json", encoding="utf-8")) if c["acc"] == "key"][0]; b = Image.open(k["png"]).getbbox(); assert k["text"] == long and k["x"] + b[0] > 20 and k["x"] + b[2] < config.W - 20, "a long word stays inside the picture"
if not WIDE:
    out = other.communicate()[0]; assert other.returncode == 0, out[-1500:]
    print(f"moments OK: {len(MO)} moments and the light, 9:16 and 16:9")
