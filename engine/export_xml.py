"""<name>.xml: FCP7 XML (xmeml v5) for Premiere Pro (File > Import) and DaVinci Resolve (File > Import > Timeline).
Sequence 1080x1920, 25 fps (despreviralitate; layout as in oameniicucopii, user 20 Oct: all graphics on one deletable layer).
V1 original camera clips, the zooms as Basic Motion Scale (constant for punch-ins, keyframed for slow pushes; clips are
split where a zoom starts or ends; each zoom-transition frame is its own clip, the transition's motion blur is only in the
MP4) | V2 his picture moved down under the top photos, black above (fear) | V3 GRAPHICS: everything visual per run (type,
lines, background blur, clones) | V4 captions. With half screens (X.half, export_half.py) four tracks come between V2 and the graphics:
the paper | the B-roll and photos, a clip each | what is drawn on them | the top of the head, in front; full-screen B-roll (a film burn before a card) is
then above them, as in the MP4, else on V2. A1 voice | A2 original camera audio (disabled) | A3 SFX | A4 riser | A5 music."""
import os, json, urllib.parse, subprocess
from xml.sax.saxutils import escape
from timeline import RUNS, SEGS, N, FPS, f, ZOOMS, zoom, TRANS, BROLL
from src import SRC as _SRC
M = json.load(open("layers_manifest.json"))
import config
NAME = config.NAME
MEDIA = config.MEDIA; SRC = os.path.abspath(_SRC)
RATE = "<rate><timebase>25</timebase><ntsc>FALSE</ntsc></rate>"
_files = {}; _id = [0]; _dur = {}
def nid(p): _id[0] += 1; return f"{p}-{_id[0]}"
def frames_of(path):
    if path not in _dur:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
        _dur[path] = int(round(float(r.stdout.strip()) * FPS))
    return _dur[path]
def file_el(path, kind, w=config.W, h=config.H):
    if path in _files: return f'<file id="{_files[path]}"/>'
    fid = nid("file"); _files[path] = fid
    media = ""
    if kind in ("av", "v"):
        media += f"<video><samplecharacteristics>{RATE}<width>{w}</width><height>{h}</height><anamorphic>FALSE</anamorphic><pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance></samplecharacteristics></video>"
    if kind in ("av", "a"):
        media += "<audio><samplecharacteristics><depth>24</depth><samplerate>48000</samplerate></samplecharacteristics><channelcount>2</channelcount></audio>"
    return (f'<file id="{fid}"><name>{escape(os.path.basename(path))}</name><pathurl>file://{urllib.parse.quote(path)}</pathurl>{RATE}'
            f"<duration>{frames_of(path)}</duration><timecode>{RATE}<string>00:00:00:00</string><frame>0</frame><displayformat>NDF</displayformat></timecode><media>{media}</media></file>")
def motion(scale, keys=None):
    """scale in percent; keys = [(frame relative to the clip start, percent), ...] for a keyframed slow push"""
    if keys:
        kf = "".join(f"<keyframe><when>{w}</when><value>{v:.3f}</value></keyframe>" for w, v in keys)
        sc = f'<parameter><parameterid>scale</parameterid><name>Scale</name><valuemin>0</valuemin><valuemax>1000</valuemax><value>{keys[0][1]:.3f}</value>{kf}</parameter>'
    else:
        sc = f'<parameter><parameterid>scale</parameterid><name>Scale</name><valuemin>0</valuemin><valuemax>1000</valuemax><value>{scale:.3f}</value></parameter>'
    return ('<filter><effect><name>Basic Motion</name><effectid>basic</effectid><effectcategory>motion</effectcategory><effecttype>motion</effecttype><mediatype>video</mediatype>'
            + sc + '<parameter><parameterid>center</parameterid><name>Center</name><value><horiz>0</horiz><vert>0</vert></value></parameter></effect></filter>')
def level():
    return ('<filter><effect><name>Audio Levels</name><effectid>audiolevels</effectid><effectcategory>audiolevels</effectcategory><effecttype>audiolevels</effecttype><mediatype>audio</mediatype>'
            '<parameter><parameterid>level</parameterid><name>Level</name><valuemin>0</valuemin><valuemax>3.98109</valuemax><value>1</value></parameter></effect></filter>')
def clip(name, path, kind, start, end, src_in, audio=False, scale=None, keys=None):
    body = (f'<clipitem id="{nid("clipitem")}"><name>{escape(name)}</name><enabled>TRUE</enabled><duration>{frames_of(path)}</duration>{RATE}'
            f"<start>{start}</start><end>{end}</end><in>{src_in}</in><out>{src_in + end - start}</out>{file_el(path, kind)}")
    body += ("<sourcetrack><mediatype>audio</mediatype><trackindex>1</trackindex></sourcetrack>" + level()) if audio else (motion(scale, keys) if (scale or keys) else "")
    return body + "</clipitem>"
def track(items, enabled=True, audio=False):
    return f'<track><enabled>{"TRUE" if enabled else "FALSE"}</enabled><locked>FALSE</locked>{"".join(items)}{"<outputchannelindex>1</outputchannelindex>" if audio else ""}</track>'
mp = lambda rel: os.path.join(MEDIA, rel)
V = {i: [] for i in (1, 2, "paper", "picture", "drawing", "head", "full", 3, 4)}; A = {i: [] for i in range(1, 6)}
cuts = sorted({f(a) for a, b, _, _ in ZOOMS} | {f(b) for a, b, _, _ in ZOOMS}
              | {f(c) + d for c in TRANS for d in range(-3, 5)})   # every zoom-transition frame is its own clip (constant Scale)
for s in SEGS:
    p0, p1 = f(s["P"]), f(s["P_end"]); sin = int(round(s["S"] * FPS))
    A[2].append(clip(f"{NAME} {s['line']}.{s['part']} (original audio)", SRC, "av", p0, p1, sin, audio=True))
    pts = [p0] + [c for c in cuts if p0 < c < p1] + [p1]
    for q0, q1 in zip(pts, pts[1:]):                       # split at zoom starts/ends, Scale per piece
        z0, z1 = zoom(q0), zoom(q1 - 1)
        if abs(z1 - z0) < 1e-6: keys = None
        else: keys = [(0, z0 * 100), (q1 - 1 - q0, z1 * 100)]
        V[1].append(clip(f"{NAME} {s['line']}.{s['part']}" + (f" zoom {z0 * 100:.0f}%" if z0 > 1.0001 or keys else ""), SRC, "av", q0, q1, sin + q0 - p0, scale=z0 * 100, keys=keys))
for rid, info in M["runs"].items():
    f0, f1 = info["f0"], info["f1"]
    pass
    V[3].append(clip(f"{rid} GRAPHICS", mp(f"graphics/{rid}_graphics.mov"), "v", f0, f1, 0))
for c in M["captions"]: V[4].append(clip(c["text"], mp(c["file"]), "v", c["f0"], c["f1"], 0))
for sc in M.get("shifted", []):   # fear (user 28 Oct): his picture moved down under the top photos, black above (rendered)
    V[2].append(clip(("PAGE" if sc.get("page") else "moved down") + f" · {os.path.basename(sc['file'])}", mp(sc["file"]), "v", sc["f0"], sc["f1"], 0))
for h in M.get("half", []):       # X.half: every part of a half screen is a clip of its own
    for key, what in (("speaker", "SPEAKER, moved down"), ("head", "HEAD, in front")):
        for c in h[key]: V[2 if key == "speaker" else "head"].append(clip(f"{what} · {h['note']}", mp(c["file"]), "v", c["f0"], c["f1"], c["start"]))
    if h.get("paper"): V["paper"].append(clip(f"PAPER · {h['note']}", mp(M["paper"][h["paper"]]["file"]), "v", h["f0"], h["f1"], 0))
    for p in h["parts"]: V["picture"].append(clip(f"B-ROLL · {p['name']}", mp(h["picture"]["file"]), "v", p["f0"], p["f1"], p["f0"] - h["f0"]))
    if h.get("drawing"): V["drawing"].append(clip(f"DRAWING · {h['note']}", mp(h["drawing"]["file"]), "v", h["f0"], h["f1"], 0))
V[2].sort(key=lambda x: int(x.split("<start>")[1].split("<")[0]))
for n, (a_, b_, path_, off_) in enumerate(BROLL):   # insta: the full-screen B-roll on V2 (hard cut in and out); on V2 with half screens it would lie under them
    V["full" if M.get("half") or M.get("shifted") else 2].append(clip(f"B-roll {n + 1}", mp(f"broll/broll_{n + 1:02d}.mov"), "v", f(a_), f(b_), int(round(off_ * FPS))))
for v in M["voice"]: A[1].append(clip(os.path.basename(v["file"]), mp(v["file"]), "a", v["start"], v["start"] + v["frames"], 0, audio=True))
lanes = [(3, 0)]                                    # two sounds at the same time: the second one on a track of its own, right under the first
for s in sorted(M["sfx"], key=lambda s: s["start"]):
    n = next((n for n, (_, end) in enumerate(lanes) if end <= s["start"]), len(lanes))
    if n == len(lanes): lanes.append((f"sfx {n + 1}", 0)); A[lanes[n][0]] = []
    lanes[n] = (lanes[n][0], s["start"] + s["frames"]); A[lanes[n][0]].append(clip(os.path.basename(s["file"]), mp(s["file"]), "a", s["start"], s["start"] + s["frames"], 0, audio=True))
AT = [1, 2] + [k for k, _ in lanes] + [4, 5]
for i, st in ((4, "riser"), (5, "music")): A[i].append(clip(f"{st}.wav", mp(f"audio/{st}.wav"), "a", 0, N, 0, audio=True))
markers = [f"<marker><name>{r['id']} · {r['layout']}</name><comment>scene start</comment><in>{r['f0']}</in><out>-1</out></marker>" for r in RUNS]
markers += [f"<marker><name>SFX</name><comment>{escape(s['note'])}</comment><in>{int(round(s['t'] * FPS))}</in><out>-1</out></marker>" for s in M["sfx"]]
xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n<xmeml version="5">'
       f'<sequence id="sequence-1"><name>{NAME}</name><duration>{N}</duration>{RATE}<timecode>{RATE}<string>00:00:00:00</string><frame>0</frame><displayformat>NDF</displayformat></timecode>'
       f"<media><video><format><samplecharacteristics>{RATE}<width>{config.W}</width><height>{config.H}</height><anamorphic>FALSE</anamorphic><pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance><colordepth>24</colordepth></samplecharacteristics></format>"
       + "".join(track(V[i]) for i in V if V[i] or isinstance(i, int)) + "</video><audio><numOutputChannels>2</numOutputChannels><format><samplecharacteristics><depth>24</depth><samplerate>48000</samplerate></samplecharacteristics></format>"
       + "".join(track(A[i], enabled=(i != 2), audio=True) for i in AT) + "</audio></media>" + "".join(markers) + "</sequence></xmeml>\n")
os.makedirs(config.OUT, exist_ok=True)
open(os.path.join(config.OUT, f"{NAME}.xml"), "w", encoding="utf-8").write(xml)   # next to the rendered files
import xml.dom.minidom as md; md.parseString(xml.encode())
if os.path.exists("loudness.json"):                 # the MP4 is lifted to its loudness as a whole, the parts are not
    trim = json.load(open("loudness.json"))["trim"]
    if abs(trim) > 1: print(f"XML: its sound is {abs(trim):.0f} dB {'quieter' if trim > 0 else 'louder'} than the MP4's: whoever exports from it turns on Loudness Normalization, {config.S('master.lufs'):.0f} LUFS (Premiere: Export > Effects)")
if config.S("output.deeper", False): print("XML: its clips do not have the deeper picture of the MP4 (output.deeper): add a QuickTime gamma correction when exporting from it")
print(f"{NAME}.xml written:", sum(len(v) for v in V.values()), "video clips,", sum(len(a) for a in A.values()), "audio clips,", len(_files), "media files,", len(markers), "markers")
