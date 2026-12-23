"""Half a screen of B-roll (X.half: backgrounds.half) and the accent words as printed ink (ink.py). Run: .venv/bin/python setup/test_half.py"""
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
    font = config.font("caption_accent"); size = (700, 200); make = lambda r, s: np.asarray(ink.word(size, (40, 30), "sunet", font, 96, (255, 214, 0), r, s))[..., 3].astype(float)
    flat, worn = make(2, 0), make(2, 0.6)
    ok("the same word always has the same surface", np.array_equal(worn, make(2, 0.6)))
    ok("worn ink keeps the word readable (60-95% of its ink)", 0.60 < worn.sum() / flat.sum() < 0.95)
    ok("rounder corners do not make it heavy (under 25% more ink)", 1.0 < flat.sum() / make(0, 0).sum() < 1.25)
    ok("the ink is only where the letters are", worn[flat == 0].max(initial=0) == 0)
    os.chdir(ROOT)
print("\n" + (f"{len(bad)} FAILED" if bad else "all good")); sys.exit(bool(bad))
