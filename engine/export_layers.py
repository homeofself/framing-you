"""Media for the editable timeline (../Media). oameniicucopii layout (user, 20 Oct: all graphics on ONE deletable layer):
  split/<RID>_split.mov       ProRes 422 HQ        paper + camera card + head (split runs)
  graphics/<RID>_graphics.mov ProRes 4444 + alpha  EVERYTHING visual of the run: type, lines, the clock arc, background
                                                   blur, clone copies (parts behind him already cut out by his matte, on the
                                                   zoomed picture of full-cam runs)
  captions/NNN_<text>.mov     ProRes 4444 + alpha  one clip per caption
  audio/...                   voice segments, sfx clips (padded to land on the frame grid), riser, music
The full-cam footage itself is the original file on V1, with the zooms as Scale on its clips (export_xml.py)."""
import os, json, re, subprocess, unicodedata
import numpy as np, soundfile as sf
from timeline import RUNS, SEGS, N, FPS, src_frame
from src import read_frames, ranges_from_frames, W, H
from splitcomp import compose_split, refine_alpha
import compose as C
import config
MEDIA = config.MEDIA
for d in ("graphics", "captions", "audio", "broll", "shifted"): os.makedirs(os.path.join(MEDIA, d), exist_ok=True)
# insta: the B-roll as its own clip (25 fps ProRes, the frames compose.py uses) for V2 of the XML
from timeline import BROLL, f as _f
for n, (a, b, path, off) in enumerate(BROLL):
    out = f"{MEDIA}/broll/broll_{n + 1:02d}.mov"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", f"fps={FPS},scale={W}:{H}:flags=lanczos", "-an", "-c:v", "prores_ks", "-profile:v", "3",
                    "-pix_fmt", "yuv422p10le", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", out], check=True)
print("broll:", len(BROLL), "clip(s)", flush=True)
def enc(path, alpha):
    pix = ["-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le", "-alpha_bits", "16"] if alpha else ["-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le"]
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba64le" if alpha else "rgb48le", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", *pix, "-vendor", "apl0", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", path], stdin=subprocess.PIPE)
def u16(x): return (np.clip(x, 0, 1) * 65535 + 0.5).astype(np.uint16).tobytes()
manifest = {"runs": {}, "captions": [], "voice": [], "sfx": [], "shifted": []}
for r in RUNS:
    rid = r["id"]
    lit = any(r["f0"] <= _f(w["t"]) < r["f1"] for w in C.TL.WIN.get("flash", []))
    drawn = lit or os.path.isdir(f"gfx/{rid}") or os.path.isdir(f"gfx/{rid}_back") or os.path.isdir(f"gfx/{rid}_front")
    moved = lambda k: not (C.TL.bg_at(k) or {}).get("half") and (C.shift(k) > 0 or C.TL.bg_at(k) is not None)      # X.half has its own clips: export_half.py
    if not (drawn or any(moved(k) for k in range(r["f0"], r["f1"]))): continue          # nothing in this shot: no clip (the XML only lists runs in the manifest)
    A = np.load(f"matte/{rid}_alpha.npy", mmap_mode="r") if os.path.exists(f"matte/{rid}_alpha.npy") else None
    frames = [src_frame(k) for k in range(r["f0"], r["f1"])]
    gen = (fr for st, cnt in ranges_from_frames(frames) for fr in read_frames(st, cnt, r["layout"]))
    e = {"graphics": enc(f"{MEDIA}/graphics/{rid}_graphics.mov", True)} if drawn else {}
    if r["layout"] == "split": e["split"] = enc(f"{MEDIA}/split/{rid}_split.mov", False)
    sh = None                                                # fear: the moved-down picture (black above) as its own V2 clip
    def _close(k1):
        sh["p"].stdin.close(); sh["p"].wait(); manifest["shifted"].append(dict(file=os.path.relpath(sh["path"], MEDIA), f0=sh["f0"], f1=k1, page=(C.TL.bg_at(sh["f0"]) or {}).get("mode") == "full"))
    for k, F in zip(range(r["f0"], r["f1"]), gen):
        alpha = A[k - r["f0"]].astype(np.float32) / 255 if A is not None else C.ZERO_A
        foot, (gp, ga) = C.frame_layers(k, r, F, alpha)
        if "split" in e: e["split"].stdin.write(u16(foot))
        if moved(k):      # moved / background-layout footage as its own clip
            if sh is None:
                path = f"{MEDIA}/shifted/{rid}_{k:04d}.mov"; sh = dict(path=path, f0=k, p=enc(path, False))
            sh["p"].stdin.write(u16(foot))
        elif sh is not None: _close(k); sh = None
        if not drawn: continue
        rgb = np.where(ga > 1e-5, gp / np.maximum(ga, 1e-5), 0)
        e["graphics"].stdin.write(u16(np.concatenate([rgb, ga], 2)))
    if sh is not None: _close(r["f1"])
    for p in e.values(): p.stdin.close(); p.wait()
    if e: manifest["runs"][rid] = dict(layout=r["layout"], f0=r["f0"], f1=r["f1"], **{k: True for k in e})
    print(rid, sorted(e), flush=True)
if os.environ.get("GFX_ONLY"):          # redraw only the graphics: keep the captions / audio of the previous export (manifest)
    _old = json.load(open("layers_manifest.json")); _old["runs"] = manifest["runs"]
    json.dump(_old, open("layers_manifest.json", "w"), ensure_ascii=False, indent=1); print("graphics only"); raise SystemExit
for n, c in enumerate(C.CAPS):
    slug = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFD", c["text"].lower()).encode("ascii", "ignore").decode()).strip("-")
    path = f"{MEDIA}/captions/cap_{n + 1:03d}_{slug}.mov"; p = enc(path, True)
    for k in range(c["f0"], c["f1"]):
        cr, ca, _ = C.cap_layer(k); p.stdin.write(u16(np.concatenate([cr, ca], 2)))
    p.stdin.close(); p.wait()
    manifest["captions"].append(dict(file=os.path.relpath(path, MEDIA), f0=c["f0"], f1=c["f1"], text=c["text"], behind=False, run=c["run"]))
print(len(C.CAPS), "caption clips", flush=True)
SR = 48000
voice, _ = sf.read("../stems/voice.wav", dtype="float32")
for n, s in enumerate(SEGS):
    a = int(round(s["T"] * SR)); b = int(round(SEGS[n + 1]["T"] * SR)) if n + 1 < len(SEGS) else len(voice)
    fr0 = int(np.floor(s["T"] * FPS + 1e-9)); pad = a - int(round(fr0 / FPS * SR))
    seg = np.concatenate([np.zeros((pad, 2), np.float32), voice[a:b]])
    path = f"{MEDIA}/audio/voice_{n + 1:02d}.wav"; sf.write(path, seg, SR, subtype="PCM_24")
    manifest["voice"].append(dict(file=os.path.relpath(path, MEDIA), start=fr0, frames=int(len(seg) / SR * FPS), line=s["line"], part=s["part"]))
import sfx as S
for n, ev in enumerate(json.load(open("sfx_events.json"))):
    buf = np.zeros((S.N, 2)); ty = ev["type"]
    if ty == "pop": S.place(buf, S.POP2, ev["t"])
    elif ty == "broll":
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ev.get("off", 0)), "-t", str(ev["d"]), "-i", ev["file"], "-vn", "-ar", "48000", "-ac", "2", "-c:a", "pcm_f32le", "_broll.wav"], check=True)
        _x, _ = sf.read("_broll.wav", dtype="float64", always_2d=True); _fo = int(0.03 * 48000); _x[-_fo:] *= np.linspace(1, 0, _fo)[:, None]
        S.place(buf, _x * 10 ** (ev.get("gain_db", 0) / 20), ev["t"])
    elif ty == "click": S.place(buf, S.CLICK, ev["t"])
    elif ty == "marker": S.place(buf, S.marker(ev["d"]), ev["t"])
    elif ty == "handmade": S.place(buf, S.handmade_sound(ev), ev["t"])
    elif ty == "ticks":
        import numpy as _np
        rng = _np.random.default_rng(int(ev["t"] * 100)); tk = S.peak_to(S.CLICK.copy(), -20); tt = ev["t"]
        while tt < ev["t"] + ev["d"]:
            S.place(buf, tk * (0.7 + 0.3 * rng.random()), tt); tt += 0.07 + 0.06 * rng.random()
    elif ty == "ticktock":
        k = 0; tt = ev["t"]
        while tt < ev["t"] + ev["d"]:
            S.place(buf, S.TICK if k % 2 == 0 else S.TOCK, tt); k += 1; tt += 0.5
    elif ty == "whoosh": S.place(buf, S.peak_to(S.WHOOSH if ev.get("variant", 1) == 1 else S.WHOOSH2, -9), ev["t"], align_peak=True)
    elif ty == "zoom": S.place(buf, S.zoom_sound(ev["d"]), ev["t"])
    elif ty == "lib":
        x = S.library_sound(ev["name"], ev.get("hold"))
        if x is not None: S.place(buf, S.peak_to(x, float(ev.get("gain_db", -15))), ev["t"], align_peak=ev.get("align") == "peak")
    nz = np.where(np.abs(buf).max(1) > 1e-7)[0]
    if not len(nz): print("  (no audio for", ty, ev.get("note"), ")"); continue
    fr0 = int(np.floor(nz[0] / SR * FPS)); a = int(round(fr0 / FPS * SR)); b = nz[-1] + 1
    path = f"{MEDIA}/audio/sfx_{n + 1:02d}_{ty}.wav"; sf.write(path, buf[a:b].astype(np.float32), SR, subtype="PCM_24")
    manifest["sfx"].append(dict(file=os.path.relpath(path, MEDIA), start=fr0, frames=int((b - a) / SR * FPS), note=ev["note"], t=ev["t"]))
for st in ("riser", "music"):
    x, _ = sf.read(f"../stems/{st}.wav", dtype="float32"); sf.write(f"{MEDIA}/audio/{st}.wav", x, SR, subtype="PCM_24")
json.dump(manifest, open("layers_manifest.json", "w"), ensure_ascii=False, indent=1)
print("audio:", len(manifest["voice"]), "voice segments,", len(manifest["sfx"]), "sfx; manifest written")
