"""Self-check of the three graphics behind them (looks/behind.py) and of the label over a big number: where they stand, that they stay behind,
in the frame and out of each other's way, in both formats.  python setup/test_behind.py [16:9] [sheet.png]"""
import contextlib, io, json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "engine"))
WIDE = "16:9" in sys.argv; W, H = (1920, 1080) if WIDE else (1080, 1920); YELLOW = (255, 214, 0)
d = tempfile.mkdtemp(); w = os.path.join(d, "work"); os.makedirs(w); os.environ["FYEM_PROJECT"] = d
with open(os.path.join(d, "project.yaml"), "w", encoding="utf-8") as f: f.write(f"name: t\nformat: '{'16:9' if WIDE else '9:16'}'\nlanguage: ro\nstyle:\n  captions: {{accent_color: [255, 214, 0]}}\n  graphics: {{extras: [tall_title, side_number, passing_word]}}\n")
with open(os.path.join(w, "edl.json"), "w") as f: json.dump({"fps": 25, "N": 250, "END": 10.0, "segments": [{"P": 0.0, "P_end": 10.0, "S": 0.0, "T": 0.0}]}, f)
face = lambda x, y, s: [x, y, 300 * s, 400 * s, x + 75 * s, y + 150 * s, x + 225 * s, y + 150 * s, x + 150 * s, y + 230 * s, x + 90 * s, y + 310 * s, x + 210 * s, y + 310 * s, 0.9]
HEAD = (810, 330, 1.0) if WIDE else (390, 760, 1.0)
with open(os.path.join(w, "faces.json"), "w") as f: json.dump({"R1": [face(*HEAD)] * 250}, f)
os.chdir(w)
import numpy as np
import config, layout, timeline as TL, shots_lib as S, looks as L
from looks import behind, kit

bad = 0
def ok(what, good):
    global bad
    print(("ok    " if good else "FAIL  ") + what); bad += not good


def draw(name, *a, t1=5.0, **k):
    """the graphic between 1 s and t1 -> (what it printed, at(t) = [a picture for each part of it])"""
    TL.reset_windows(); S.POPS.clear(); S.FRONT.clear(); S.SOUNDS.clear(); out = io.StringIO()
    with contextlib.redirect_stdout(out): getattr(L, name)(1.0, t1, *a, **k)
    fs = [fn for _, _, fn in S.POPS]; return out.getvalue(), lambda t: [np.asarray(fn(TL.f(t))[0][0], np.float32) for fn in fs]


def box(p, least=60):
    """(left, top, right, bottom) of what is drawn"""
    ys, xs = np.where(p[..., 3] > least); return (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else None


def split(p):
    """the yellow part and the white part of a picture"""
    y = (p[..., 0] - p[..., 2] > 90) & (p[..., 3] > 120); q = (p[..., 2] > 190) & (p[..., 3] > 120); return [box(np.dstack([p[..., :3], np.where(m, 255, 0)])) for m in (y, q)]


CALLS = {"tall": ("țările calde", "astăzi despre"), "beside": ("6", "episodul"), "passing": ("obiceiul",)}; sheet = []
hx0, hx1 = HEAD[0], HEAD[0] + 300 * HEAD[2]
for name, a in CALLS.items():
    said, at = draw(name, *a); p = at(3.0)[0]; b = box(p); sheet.append(p)
    ok(f"{name}: drawn, behind them, with no sound and no camera move", b is not None and not S.FRONT and not S.SOUNDS and not TL.WIN["bg"])
    ok(f"{name}: nothing to point out for who chose it", "CHECK" not in said)
    ok(f"{name}: comes from nothing and leaves nothing", box(at(1.0)[0]) is None and box(at(4.96)[0], 90) is None)
    ok(f"{name}: in the frame while it stands", all((q := box(at(t)[0])) and q[0] > 20 and q[1] > 0.05 * H and q[2] < W - 20 for t in (1.9, 3.0, 4.4)))
    for keep, words in ((["broll"], "did not choose"), (None, "never asked")):
        old = config.S; config.S = lambda k, *q: keep if k == "graphics.extras" else old(k, *q)
        try: ok(f"{name}: pointed out for a creator who {words}", "LOOK CHECK" in draw(name, *a)[0] and words in draw(name, *a)[0])
        finally: config.S = old

ye, wh = split(draw("tall", *CALLS["tall"])[1](3.0)[0]); ok("the small line stands over the letters, never on them", ye and wh and wh[3] < ye[1])
ye, wh = split(draw("tall", "Încă o ȘANSĂ", "pagina următoare")[1](3.0)[0]); ok("also with a hat on the letters and a tail on the line", wh[3] < ye[1])
ok("a title with no small line", box(draw("tall", "Azi")[1](3.0)[0]) is not None)
b = box(draw("beside", "6", "episodul")[1](3.0)[0]); ok("the number is beside the head, not behind it", b[2] < hx0 or b[0] > hx1)
_, at = draw("passing", "obiceiul", t1=9.0); xs = [box(at(t)[0])[0] for t in np.arange(2.0, 8.5, 0.5)]; ok("the word drifts slowly, one way only", all(0 <= (b - a if WIDE else a - b) < 20 for a, b in zip(xs, xs[1:])) and 10 < abs(xs[0] - xs[-1]) < 100)
if WIDE: xs = box(draw("passing", "obiceiul")[1](3.0)[0]); ok("16:9: with the head near the top it stands beside them, large", (xs[2] < hx0 or xs[0] > hx1) and xs[2] - xs[0] > 350 and xs[3] - xs[1] > 80)
else: xl = [box(draw("passing", "azi", side=s)[1](1.25)[0])[0] for s in ("left", "right")]; ok("it can come from either side", xl[0] < xl[1])
if not WIDE:
    said, at = draw("beside", "10.000", "de pași"); ok("a number too wide for that place goes above, and it says so", "no room beside the head" in said and split(at(3.0)[0])[1][3] < split(at(3.0)[0])[0][1])
    ok("the side can be chosen", box(draw("beside", "6", "episodul", side="right")[1](3.0)[0])[0] > hx1 and box(draw("beside", "6", "episodul", side="left")[1](3.0)[0])[2] < hx0)
    for nm in ("tall", "passing"): draw(nm, *CALLS[nm]); ok(f"{nm}: the picture stays where it is when there is room enough", not TL.WIN["bg"])
for num, label in (("3x", "mai repede"), ("40%", "pagini")):
    _, at = draw("number", num, label, look="depth"); ps = sorted((box(p) for p in at(4.0)), key=lambda q: q[1]); ok(f"look depth: the label of {num} is over it, never under it", len(ps) == 2 and ps[0][3] < ps[1][1] + 2)

ls_ = ["LECȚIA", "ÎNTREAGĂ"]; ok("two lines never touch: the tail of Ț and the hat of Î have their place", kit.leading("display", ls_) > 1.24 and kit.leading("display", ["AZI", "AZI"]) == 1.04)

# the colour: theirs, when it can be read in their room
def tint(room, accent):
    old = kit.accent; kit._ink[:] = [room]; kit.accent = lambda: accent
    try: return behind.colour()
    finally: kit.accent = old; kit._ink.clear()
ok("their colour in a dark room, also a full red", tint(0.25, YELLOW) == YELLOW and tint(0.3, (210, 60, 40)) == (210, 60, 40))
ok("a dark blue in a dark room and a yellow in a white one become letters that can be read", max(tint(0.25, (40, 60, 120))) > 230 and max(tint(0.85, YELLOW)) < 40)

if sys.argv[-1].endswith(".png"):
    import cv2
    g = np.full((H, W, 3), 96, np.float32); cv2.ellipse(g, (int(HEAD[0] + 150), int(HEAD[1] + 170)), (165, 235), 0, 0, 360, (150, 170, 200), -1); cv2.ellipse(g, (int(HEAD[0] + 150), H + 60), (420, 470 if WIDE else 760), 0, 0, 360, (200, 200, 200), -1); m = (g != 96).any(2)
    rows = [np.where(m[..., None], g, g * (1 - p[..., 3:] / 255) + p[..., 2::-1] * (p[..., 3:] / 255)) for p in sheet]; cv2.imwrite(sys.argv[-1], cv2.resize(np.hstack(rows).astype(np.uint8), None, fx=0.4, fy=0.4, interpolation=cv2.INTER_AREA))
if not WIDE and not sys.argv[-1].endswith(".png"): print("--- 16:9"); bad += subprocess.run([sys.executable, os.path.abspath(__file__), "16:9"]).returncode != 0
print(f"\n{bad} FAILED" if bad else "\nall good"); sys.exit(1 if bad else 0)
