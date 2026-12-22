"""The TEXT CHECK warnings (engine/legible.py). Run: .venv/bin/python setup/test_legible.py"""
import contextlib, io, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, "engine"))
import tempfile, yaml
D = tempfile.mkdtemp(); os.makedirs(os.path.join(D, "work"))
yaml.safe_dump({"name": "t", "source": "x.mp4", "profile": os.path.join(R, "profiles", "_template"), "language": "ro"}, open(os.path.join(D, "project.yaml"), "w"))
os.environ["FYEM_PROJECT"] = D; os.chdir(os.path.join(D, "work"))
import legible as L

def t(text="o idee clară", size=60, t0=1.0, t1=4.0, box=(300, 260, 700, 320)): return dict(text=text, size=size, t0=t0, t1=t1, box=box)
P, WIDE = (1080, 1920), (1920, 1080)
assert L.find([t()], *P) == {} and L.find([t(box=None)], *P) == {}
assert list(L.find([t(size=34)], *P)) == ["small"] and L.find([t(size=34, box=(300, 260, 700, 320))], *WIDE) == {}
assert list(L.find([t(t1=1.5)], *P)) == ["fast"] and L.find([t("da", t1=2.0)], *P) == {}            # a short word needs less time
for box in ((300, 90, 700, 150), (20, 260, 700, 320), (300, 260, 1050, 320), (700, 1000, 950, 1060)): assert list(L.find([t(box=box)], *P)) == ["hidden"], box
assert L.find([t(box=(300, 1300, 800, 1360))], *P) == {}
from PIL import ImageFont
import config
font = lambda s, it: ImageFont.truetype(config.font("doodle_italic" if it else "doodle_regular"), s)
st = lambda **k: dict(dict(kind="text", txt="limită", at=(540, 285), size=100, italic=True, align="c", t0=1.0, d=0.5), **k)
x = L.scene_texts([dict(t_out=4.0, strokes=[st(), st(txt="30", size=12, icon=True), dict(kind="line")])], font)
assert len(x) == 1 and x[0]["t0"] == 1.5 and 200 < x[0]["box"][1] < 285 < x[0]["box"][3] and abs(sum(x[0]["box"][::2]) / 2 - 540) < 1, x
out = io.StringIO()
with contextlib.redirect_stdout(out):
    assert L.graphics([dict(t_out=1.6, strokes=[st(at=(540, 120), size=36)])], font).keys() == {"small", "fast", "hidden"}
    assert L.captions([dict(f0=i * 6, f1=i * 6 + 6) for i in range(20)], 25) == 20 and L.captions([dict(f0=0, f1=30)], 25) == 0
assert out.getvalue().count("TEXT CHECK:") == 4 and os.path.exists("text_check.json")
print("legible OK")
