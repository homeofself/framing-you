"""Self-check of the looks that needs no video: the graphics budget, licences of public photographs, line breaking, surfaces.  python setup/test_looks.py"""
import json, os, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "engine"))
d = tempfile.mkdtemp(); w = os.path.join(d, "work"); os.makedirs(w); os.environ["FYEM_PROJECT"] = d
with open(os.path.join(d, "project.yaml"), "w", encoding="utf-8") as f: f.write("name: t\nformat: '9:16'\nlanguage: ro\n")
with open(os.path.join(w, "edl.json"), "w") as f: json.dump({"fps": 25, "N": 250, "END": 10.0, "segments": [{"P": 0.0, "P_end": 10.0, "S": 0.0, "T": 0.0}]}, f)
box = [380, 700, 320, 440, 460, 860, 620, 860, 540, 960, 470, 1040, 610, 1040, 0.9]
with open(os.path.join(w, "faces.json"), "w") as f: json.dump({"R1": [box] * 250}, f)
os.chdir(w)
import numpy as np
import photos, look_surfaces as BD, timeline as TL, shots_lib as S, config
import looks as L
from looks import kit, stage

# what the creator chose is respected
assert not L.budget([dict(t0=0, t1=2)], 10, 0.2, 1, 4)
assert any("20%" in p for p in L.budget([dict(t0=0, t1=5)], 10, 0.2, 1, 4))
assert L.budget([dict(t0=1, t1=2)], 60, 0, 1, 4) == [] and L.budget([dict(t0=1, t1=8)], 60, 0, 1, 4)
assert len(L.budget([dict(t0=0, t1=2, full=True), dict(t0=4, t1=9.5, full=True)], 100, None, 1, 4)) == 2
assert not L.budget([dict(t0=0, t1=9)], 10, None, 1, 4)

# photographs: only licences that let a creator use them
for ok in ("Public domain", "CC0", "CC BY 4.0", "cc-by-2.0", "PD-USGov", "https://creativecommons.org/publicdomain/zero/1.0/"): assert photos.allowed(ok), ok
for no in ("CC BY-SA 4.0", "CC BY-NC 2.0", "CC BY-ND 3.0", "", None, "Fair use", "All rights reserved", "GFDL"): assert not photos.allowed(no), no

# titles break in lines of about the same length, and fit
ls, s = kit.block("main", "Unde vezi ce îți dorești cu adevărat?", 900, 118, 2); assert len(ls) == 2 and max(kit.font("main", s).getlength(l) for l in ls) <= 905, (ls, s)
assert kit.block("display", "AZI", 900, 300, 2)[0] == ["AZI"]

# a head far below the top: the room is enough and nothing moves; a close one: the picture goes down and the surface covers what is empty
z = stage.zone(1, 3, "paper", 250, "auto"); assert z.mode == "room" and not TL.WIN["bg"], z
z = stage.zone(4, 6, "paper", 430, "auto"); b = TL.WIN["bg"][0]; assert z.mode == "above" and b["cut"] > b["dy"] > 40 and TL.shift(125) == b["dy"] and 0 <= TL.shift(101) < b["dy"], (z, b)
assert z.chin <= config.S("graphics.lowest_chin") + 1
z = stage.zone(7, 9, "paper", 430, "full", light=True); assert TL.WIN["bg"][1]["mode"] == "full"
for n in BD.names():
    if n == "room": continue
    f = BD.frame(n, 10, {}); assert f.shape == (1920, 1080, 3) and 0 <= f.min() and f.max() <= 1.001 and np.array_equal(f, BD.frame(n, 10, {})), n
for e in ("torn", "sheet", "fade"): m = BD.edge({"edge": e}, 600); assert m[:480].min() > 0.98 and m[760:].max() < 0.02, e

# every look has every kind of scene, draws something, and stays out of the way of the face
n = 0
for name in L.LOOKS:
    for kind, args in (("title", ("O idee clară", "partea unu")), ("points", (["unu", "doi", "trei"],)), ("number", ("3x", "mai repede")), ("ending", ("Începe azi",))):
        TL.reset_windows(); S.POPS.clear(); S.FRONT.clear(); getattr(L, kind)(1, 5, *args, look=name); got = [fn(TL.f(4.2))[0][0] for t0, t1, fn in S.POPS + S.FRONT if t0 <= 4.2 < t1]
        assert any(np.asarray(g)[..., 3].max() > 200 for g in got), (name, kind); n += 1
        for t0, t1, fn in S.FRONT: a = np.asarray(fn(TL.f(4.2))[0][0])[..., 3]; ys = np.where(a.max(1) > 40)[0]; assert not len(ys) or ys[0] >= kit.speaker(t0, t1)[3] + kit.CHIN_GAP - 12, (name, kind, "touches the chin")
print(f"looks OK: {len(L.LOOKS)} looks, {n} scenes drawn")
