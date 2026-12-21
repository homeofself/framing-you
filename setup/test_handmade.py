"""Handmade check (engine/handmade/, the `handmade:` style block, engine/effects/): seeds, strength 0 = nothing changes, every
library kind renders, effects.yaml is valid.
Run: .venv/bin/python setup/test_handmade.py          (about a minute; needs ffmpeg)
     .venv/bin/python setup/test_handmade.py --hashes (prints the gx frame hashes of the fixed scene below)"""
import os, sys, json, subprocess, tempfile, shutil, zlib
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ENG = os.path.join(R, "engine"); sys.path.insert(0, ENG)
PY = sys.executable

# ---- a fake 4 s project (9:16, the template profile) so gx can be imported without footage -------------------------------
def fake_project(d, style=None):
    os.makedirs(os.path.join(d, "work"), exist_ok=True)
    y = {"name": "t", "profile": os.path.join(R, "profiles", "_template"), "format": "9:16", "language": "ro"}
    if style: y["style"] = style
    import yaml
    with open(os.path.join(d, "project.yaml"), "w", encoding="utf-8") as fh: yaml.safe_dump(y, fh, allow_unicode=True)
    with open(os.path.join(d, "work", "edl.json"), "w", encoding="utf-8") as fh:
        json.dump({"fps": 25, "N": 100, "END": 4.0, "segments": [{"P": 0.0, "P_end": 4.0, "S": 0.0}]}, fh)
    return d

# a fixed doodle scene drawn with the plain gx API (a still scene and a boil=1 scene, ink and accent, a line, text, an icon)
SCENE = r'''
import gx, hashlib, json, sys
sc = gx.scene(0.2, 2.5, "a")
gx._line(sc, [(200, 200), (400, 260), (600, 220), (800, 300)], 0.3, 0.6)
gx._text(sc, "Salut", (540, 380), 60, 0.5, 0.5, True)
gx._draw_icon(sc, "bulb", 300, 300, 120, 0.4, 0.6)
sc2 = gx.scene(2.6, 3.8, "b", boil=1)
gx._line(sc2, [(150, 250), (900, 250)], 2.7, 0.5, col=1)
gx._text(sc2, "boil", (540, 330), 50, 2.8, 0.4, True)
out = {}
for k in (5, 10, 14, 20, 40, 60, 66, 70, 71, 80, 90, 93):
    im = gx.frame_layer(k); out[k] = hashlib.sha256(im.tobytes()).hexdigest()[:16] if im is not None else None
print(json.dumps(out))
'''

def gx_hashes(style=None):
    d = fake_project(tempfile.mkdtemp(prefix="fyem_hm_"), style)
    env = dict(os.environ, FYEM_PROJECT=d, PYTHONPATH=ENG)
    r = subprocess.run([PY, "-c", SCENE], cwd=os.path.join(d, "work"), env=env, capture_output=True, text=True)
    shutil.rmtree(d, ignore_errors=True)
    if r.returncode: raise SystemExit(r.stderr[-2000:])
    return {int(k): v for k, v in json.loads(r.stdout.strip().splitlines()[-1]).items()}

# the same scene rendered by engine/gx.py BEFORE the handmade layer existed (commit cb1340e), with the template profile
BEFORE = {5: None, 10: "ddf292cc493be57f", 14: "02b864872352613b", 20: "dbe7d0f751df393c", 40: "a87273533d68ade4", 60: "a87273533d68ade4",
          66: "fb50450f75b84f0d", 70: "e97c884b818d4e17", 71: "b269a33075aeaaac", 80: "0f06f66dc533a166", 90: "89fb8855e1e4a396", 93: "0f06f66dc533a166"}

# cards and titles: layers.py's handmade path (motion.frame_rgba) must draw exactly what shots_lib.frame_rgba draws for an element the
# handmade layer does not apply to, and move the ones it applies to the same way on every run
CARDS = r'''
import json, hashlib, numpy as np
from PIL import Image
import timeline as TL, shots_lib as S, handmade.motion as HM
im = Image.fromarray(np.dstack([np.tile(np.linspace(0, 255, 300, dtype=np.uint8), (200, 1))] * 3 + [np.full((200, 300), 255, np.uint8)]), "RGBA")
def shot(name, x, y):
    def items(k): return [(im, x, y)]
    return items
def title(name):
    def items(k): return [(im.resize((200, 100)), 300 + k % 7, 900)]
    return items
a, b, c = shot("a", 200, 150), shot("b", 500, 400), title("t")
S.POPS += [(0.4, 3.0, a), (1.0, 3.5, b)]; S.FRONT += [(0.5, 2.0, c)]; S.ANIM[b] = "slide_blur"
h = lambda x: None if x is None else hashlib.sha256(x.tobytes()).hexdigest()[:16]
off = HM.settings({"strength": 2, "applies_to": []}); on = HM.settings({"strength": 2, "seed": 99})
res = {"same": [], "moved": [], "repeat": []}
for k in range(0, 100, 3):
    for front in (False, True):
        res["same"].append(h(S.frame_rgba(k, front=front)) == h(HM.frame_rgba(S, TL, k, front, off)))
        m1, m2 = h(HM.frame_rgba(S, TL, k, front, on)), h(HM.frame_rgba(S, TL, k, front, on))
        res["repeat"].append(m1 == m2); res["moved"].append(m1 != h(S.frame_rgba(k, front=front)))
print(json.dumps({k: [all(v), any(v)] for k, v in res.items()}))
'''

def run_in_project(code, style=None):
    d = fake_project(tempfile.mkdtemp(prefix="fyem_hm_"), style)
    with open(os.path.join(d, "work", "faces.json"), "w", encoding="utf-8") as fh: json.dump({"R1": [[400, 800, 300, 400]] * 100}, fh)
    env = dict(os.environ, FYEM_PROJECT=d, PYTHONPATH=ENG)
    r = subprocess.run([PY, "-c", code], cwd=os.path.join(d, "work"), env=env, capture_output=True, text=True)
    shutil.rmtree(d, ignore_errors=True)
    if r.returncode: raise SystemExit(r.stderr[-2000:])
    return json.loads(r.stdout.strip().splitlines()[-1])

if __name__ == "__main__" and "--hashes" in sys.argv:
    print(gx_hashes()); raise SystemExit

import numpy as np
from PIL import Image
import handmade as H
from handmade import core, motion, marks, textures, torn, tape, transitions, sounds, stroke

# ---- 1. seeds are deterministic -----------------------------------------------------------------------------------------
assert core.client_seed("profiles/me-test1") == zlib.crc32(b"me-test1") == core.client_seed("/x/y/me-test1/"), "the seed is crc32 of the profile name"
assert core.client_seed("profiles/me-test1", seed=42) == 42
assert core.element_seed("arrow", 1) == core.element_seed("arrow", 1) != core.element_seed("arrow", 2)
a1, a2 = marks.arrow((100, 300), (600, 120), seed=5, id="a"), marks.arrow((100, 300), (600, 120), seed=5, id="a")
assert all(np.array_equal(s["pts"], t["pts"]) for s, t in zip(a1["strokes"], a2["strokes"])), "same seed + id, same mark"
a3 = marks.arrow((100, 300), (600, 120), seed=6, id="a")
assert not np.array_equal(a1["strokes"][0]["pts"], a3["strokes"][0]["pts"]), "another creator draws another arrow"
assert 0.25 <= a1["strokes"][0]["d"] <= 0.9, "a stroke is drawn in 0.25-0.9 s"
assert np.array_equal(textures.paper("kraft", 120, 200, 3), textures.paper("kraft", 120, 200, 3))
assert not np.array_equal(textures.paper("kraft", 120, 200, 3), textures.paper("kraft", 120, 200, 4))
st = motion.settings({"strength": 2, "seed": 9})
assert motion.jitter("shot@1.000", 40, 25, st) == motion.jitter("shot@1.000", 40, 25, st) != motion.jitter("shot@1.000", 43, 25, st)
assert motion.jitter("shot@1.000", 40, 25, st) == motion.jitter("shot@1.000", 41, 25, st), "it holds for step_frames frames"
assert motion.jitter("x", 10, 0, motion.settings({"strength": 0})) == (0.0, 0.0, 0.0, 1.0)
assert [motion.held(k, st) for k in range(7)] == [0, 0, 0, 3, 3, 3, 6] and motion.variant(0, st) == 1 and motion.variant(3, st) == 2
assert all(motion.pen(i / 20, 3) <= motion.pen((i + 1) / 20, 3) for i in range(20)), "the pen never goes back"
print("seeds OK")

# ---- 2. strength 0 changes nothing ------------------------------------------------------------------------------------------
assert gx_hashes() == BEFORE, "with no handmade block, gx must draw exactly what it drew before the handmade layer"
assert gx_hashes({"handmade": {"strength": 0, "step_frames": 2}}) == BEFORE, "strength 0 is off"
hm = gx_hashes({"handmade": {"strength": 2}})
assert hm != BEFORE and hm == gx_hashes({"handmade": {"strength": 2}}), "strength 2 changes the doodles, the same way every run"
c = run_in_project(CARDS)
assert c["same"][0], "an element the handmade layer does not apply to is drawn exactly as shots_lib draws it"
assert c["moved"][1] and c["repeat"][0], "handmade cards and titles move, the same way on every run"
assert not motion.on("cards", motion.settings({})) and not motion.on("marks", motion.settings({"strength": 0}))
print("strength 0 OK")

# ---- 3. every library kind renders ------------------------------------------------------------------------------------------
T = tempfile.mkdtemp(prefix="fyem_hm_lib_")
def frames_of(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames,width,height,pix_fmt",
                        "-of", "json", p], capture_output=True, text=True); return json.loads(r.stdout)["streams"][0]
for k in textures.PAPER:
    for dark in (False, True): assert textures.paper(k, 90, 160, 1, dark=dark).shape == (160, 90, 3)
# grain: the mid-grey layer, Overlay blend, 15 % opacity
grey = np.full((160, 90, 3), 128, np.uint8); g = textures.grain(grey, 0, 1); assert g.std() > 1, "grain"
assert textures.GRAIN_OPACITY == 0.15
base = np.full((160, 90, 3), 204, np.uint8); x = 204 / 255; layer = textures.grain_layer(160, 90, 0, 1)
over = 1 - 2 * (1 - x) * (1 - layer) if x >= 0.5 else 2 * x * layer
assert np.abs(textures.grain(base, 0, 1)[..., 0].astype(float) - (x + (over - x) * 0.15) * 255).max() <= 1.0, "grain is Overlay at 15 %"
assert abs(float(textures.grain(base, 0, 1).mean()) - 204) < 2 and abs(float(layer.mean()) - 0.5) < 0.02, "grain does not change the tone"
assert textures.dust_layer(400, 300, 5, 1).max() > 0.1, "dust"
assert np.asarray(torn.photo(Image.new("RGB", (200, 140), (200, 60, 60)), 1)).shape[2] == 4
assert np.asarray(torn.scrap(200, 80, 1)).shape[2] == 4 and torn.mask(100, 60, 1).mean() < 1.0, "torn edges"
t = tape.strip(1); assert 180 <= t.size[0] - 12 <= 320 and 60 <= t.size[1] - 12 <= 80, "tape size"
assert tape.on(torn.photo(Image.new("RGB", (200, 140)), 1), 1).size[0] > 200
for name, fn in marks.KINDS.items():
    args = {"arrow": ((60, 200), (400, 80)), "circle": (240, 160, 120, 60), "underline": (40, 400, 200), "highlight": (40, 400, 160), "scribble": (40, 400, 160),
            "tick": (200, 160), "cross": (200, 160), "bracket": (60, 40, 280), "box": (60, 40, 380, 280), "burst": (220, 160)}[name]
    m = fn(*args, seed=3); s_, end = marks.strokes_of([m]); f = marks.frame(s_, int(end * 25) + 2, (480, 320))
    assert f[..., 3].max() > (90 if name == "highlight" else 200), f"mark {name} draws nothing"      # the highlighter is see-through
    assert marks.frame(s_, 0, (480, 320))[..., 3].sum() < f[..., 3].sum(), f"mark {name} does not draw on"
for tool in ("marker", "pen", "pencil"):
    s_, end = marks.strokes_of([marks.circle(240, 160, 100, seed=1)], tool); assert marks.frame(s_, 40, (480, 320))[..., 3].max() > 100, tool
for fs in (transitions.tear_frames((216, 384), 1), transitions.shutter_frames((216, 384), 1)):
    mid = len(fs) // 2; assert fs[mid][..., 3].min() > 250, "a transition covers the frame on its middle frame"
    assert fs[0][..., 3].mean() < 128 and fs[-1][..., 3].mean() < 128
files = {"paper": textures.paper_loop(os.path.join(T, "p.mp4"), "card", (216, 384), 1, 0.4), "grain": textures.grain_loop(os.path.join(T, "g.mp4"), (216, 384), 1, 0.4),
         "dust": textures.dust_loop(os.path.join(T, "d.mp4"), (216, 384), 1, 0.4), "tear": transitions.tear(os.path.join(T, "t.mov"), (216, 384), 1),
         "shutter": transitions.shutter(os.path.join(T, "s.mov"), (216, 384), 1), "marks": marks.clip(os.path.join(T, "m.mov"), [marks.tick(60, 60, 40, seed=1)], (120, 120), seconds=0.4)}
for k, p in files.items():
    info = frames_of(p); assert int(info["nb_read_frames"]) >= 6, (k, info)
    if p.endswith(".mov"): assert "a" in info["pix_fmt"].replace("yuv", ""), f"{k} must carry alpha ({info['pix_fmt']})"
for name in sounds.SOUNDS:
    x = sounds.make(name, 1); assert x.shape[1] == 2 and 0.05 < len(x) / sounds.SR < 3.5 and np.abs(x).max() > 0.3, name
    assert os.path.exists(os.path.join(R, "profiles", "_template", "sfx", "handmade", f"{name}_01.wav")), f"run setup/make_handmade_sounds.py ({name})"
shutil.rmtree(T, ignore_errors=True)
print("library OK")

# ---- 4. effects.yaml is valid ----------------------------------------------------------------------------------------------
import yaml, re
FX = os.path.join(ENG, "effects")
with open(os.path.join(FX, "effects.yaml"), encoding="utf-8") as fh: doc = yaml.safe_load(fh)
ids = [e["id"] for e in doc["effects"]]; assert 3 <= len(ids) <= 4 and len(set(ids)) == len(ids), ids
for e in doc["effects"]:
    assert set(e["label"]) == {"ro", "en"} and all(e["label"].values()), e["id"]
    html = open(os.path.join(FX, e["file"]), encoding="utf-8").read()
    decl = json.loads(re.search(r"data-composition-variables='([^']*)'", html).group(1).replace("&#39;", "'"))
    assert [v["id"] for v in decl] == [v["id"] for v in e["variables"]], f"{e['id']}: effects.yaml and the page declare other variables"
    assert {"background", "seed", "top"} <= {v["id"] for v in e["variables"]}
    for v in e["variables"]:
        assert v["type"] in ("string", "number") and "default" in v and v.get("label"), (e["id"], v)
        if v["type"] == "string" and v["id"] != "background":
            assert f'data-var-text="{v["id"]}"' in html or f'data-var-src="{v["id"]}"' in html or f'val("{v["id"]}"' in html, f"{e['id']}: variable {v['id']} is not used"
    assert 'data-var-src="background"' in html and 'data-width="1080" data-height="1920"' in html
    for k in ("preview", "example"): assert os.path.exists(os.path.normpath(os.path.join(FX, e[k]))), f"{e['id']}: missing {e[k]}"
print("effects OK")
print("handmade OK")
