"""Half a screen of B-roll (X.half: backgrounds.half), its clips for the XML (export_half.py) and the accent words as printed ink (ink.py). Run: .venv/bin/python setup/test_half.py"""
import os, subprocess, sys, tempfile
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "engine")); bad = []


def ok(what, good): print(("ok    " if good else "FAIL  ") + what); bad.extend([] if good else [what])


with tempfile.TemporaryDirectory() as d:
    os.environ["FYEM_PROJECT"] = d; open(os.path.join(d, "project.yaml"), "w").write(f"name: t\nsource: x.mov\nassets: raw\noutput: out\nprofile: {os.path.join(ROOT, 'profiles', '_template')!r}\n"); os.makedirs(os.path.join(d, "work")); os.chdir(os.path.join(d, "work"))
    import backgrounds as B, config, ink
    W, H = config.W, config.H; src = os.path.join(d, "clip.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=red:s=360x320:r=25:d=0.4", "-f", "lavfi", "-i", "color=blue:s=360x320:r=25:d=0.4", "-filter_complex", "concat=n=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", src], check=True)
    ok("every frame of the clip is kept", len(B.clip(src)) == 20)
    w = dict(t0=2.0, t1=2.8, bg=src, half=True, paper=None, cut=H // 2); L = H // 2
    a, b, late = B.half(w, 50), B.half(w, 60), B.half(w, 90)
    ok("the clip begins with the window", a[L // 2, W // 2, 0] > 0.8 and a[L // 2, W // 2, 2] < 0.2)
    ok("its cut falls on the right frame", B.half(w, 59)[L // 2, W // 2, 0] > 0.8 and b[L // 2, W // 2, 2] > 0.8)
    ok("past its end it holds the last frame", late[L // 2, W // 2, 2] > 0.8)
    ok("it fills the half, corner to corner, and nothing below", a[2, 2, 0] > 0.8 and a[L - 3, W - 3, 0] > 0.8 and a[L + 2:].max() == 0)
    c = B.half(dict(w, paper="light_paper"), 50)
    ok("on paper: the clip in the middle, light paper around it", c[L // 2, W // 2, 0] > 0.8 and c[L // 2, W // 2, 1] < 0.2 and c[20, 20].min() > 0.6 and c[L - 20, W - 20].min() > 0.6)
    # the XML: speaker, paper, B-roll, head, one over the other, are the frame of the video (the same sum as compose.cam_layers)
    import types; sys.modules["timeline"] = types.SimpleNamespace(WIN={"bg": []}); import export_half as E      # the real timeline needs a whole project
    rng = np.random.default_rng(1); F = rng.random((H, W, 3), np.float32); Az = np.zeros((H, W, 1), np.float32); Az[L - 90:, 300:700] = 1; Az[L - 100:L - 90, 300:700] = 0.5
    for paper in (None, "light_paper"):
        v = dict(w, paper=paper); keep = 1 - E.edge(L) * (1 - Az); want = F * keep + B.half(v, 50) * (1 - keep)
        got = F
        if paper: got = E.over(got, (E.B.card(v)[0], E.edge(L)))
        got = E.over(E.over(got, E.picture(v, B.clip(src)[0])), E.head(v, F, Az)); d = np.abs(got - want).max(2)
        ok(f"the clips of the XML give the same frame ({paper or 'the whole half'})", d.mean() < 0.002 and d.max() < 0.02)
    hair = np.abs(got - want)[L - 3:L + 3, 320:680].max(); ok("no light line of the paper through the hair, where the half ends", hair < 0.01)
    # the XML: a film burn (full-screen footage) on the frames before a card, while a half screen is still there: above it, as in the MP4
    import json, runpy, xml.etree.ElementTree as ET
    os.makedirs("Media", exist_ok=True); m_ = config.MEDIA; os.makedirs(m_, exist_ok=True); part = lambda n: dict(file=n, frames=20)
    for n in ("a.mov", "broll/broll_01.mov", "audio/riser.wav", "audio/music.wav"): os.makedirs(os.path.dirname(os.path.join(m_, n)), exist_ok=True); open(os.path.join(m_, n), "wb").write(open(src, "rb").read())
    TLs = types.SimpleNamespace(RUNS=[dict(id="R1", layout="cam", f0=0, f1=20)], SEGS=[dict(P=0.0, P_end=0.8, S=0.0, line="L", part=0)], N=20, FPS=25, f=lambda t: int(round(t * 25)), ZOOMS=[], zoom=lambda k: 1.0, TRANS=[], BROLL=[(0.6, 0.72, src, 0.0)]); sys.modules["timeline"] = TLs; sys.modules["src"] = types.SimpleNamespace(SRC=src)
    half_ = dict(f0=0, f1=20, note="h", paper=None, speaker=[dict(part("a.mov"), f0=0, f1=20, start=0)], head=[dict(part("a.mov"), f0=0, f1=20, start=0)], picture=part("a.mov"), parts=[dict(f0=0, f1=20, name="p")])
    def tracks(half):
        with open("layers_manifest.json", "w") as fh: json.dump(dict(runs={"R1": dict(f0=0, f1=20)}, captions=[], voice=[], sfx=[], half=half, paper={}), fh)
        os.makedirs(os.path.join(m_, "graphics"), exist_ok=True); open(os.path.join(m_, "graphics", "R1_graphics.mov"), "wb").write(open(src, "rb").read())
        with open(os.devnull, "w") as quiet:
            import contextlib
            with contextlib.redirect_stdout(quiet): runpy.run_path(os.path.join(ROOT, "engine", "export_xml.py"))
        return [[c.findtext("name").split(" ")[0] for c in t.iter("clipitem")] for t in ET.parse(os.path.join(config.OUT, "t.xml")).getroot().find(".//video").findall("track")]
    ok("the film burn is above the half screen and under the graphics", (lambda t: t.index(["B-roll"]) > t.index(["HEAD,"]) and t.index(["B-roll"]) < t.index(["R1"]))(tracks([half_])))
    ok("without half screens it stays on V2", tracks([])[1] == ["B-roll"])
    wall = np.full((H, W, 3), 0.6, np.float32); keep = 1 - E.edge(L); row = (wall * keep + B.half(w, 50) * (1 - keep))[L - 3:L + 3, W // 2, 0]
    ok("no dark line under the footage: the soft edge goes from it straight to the picture below", row.min() > 0.59 and np.all(np.diff(row) <= 0.01))
    font = config.font("caption_accent"); size = (700, 200); make = lambda r, s: np.asarray(ink.word(size, (40, 30), "sunet", font, 96, (255, 214, 0), r, s))[..., 3].astype(float)
    flat, worn = make(2, 0), make(2, 0.6)
    ok("the same word always has the same surface", np.array_equal(worn, make(2, 0.6)))
    ok("worn ink keeps the word readable (60-95% of its ink)", 0.60 < worn.sum() / flat.sum() < 0.95)
    ok("rounder corners do not make it heavy (under 25% more ink)", 1.0 < flat.sum() / make(0, 0).sum() < 1.25)
    ok("the ink is only where the letters are", worn[flat == 0].max(initial=0) == 0)
    os.chdir(ROOT)
print("\n" + (f"{len(bad)} FAILED" if bad else "all good")); sys.exit(bool(bad))
