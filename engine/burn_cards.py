"""Pictures (+ captions): the creator's video exactly as it is (no zoom, grade, music or loudness change) with the cards from edit.py
placed behind him (gfx/<RID>_back, cut by his refined matte) and in front (gfx/<RID>_front), and, if captions.json exists, the captions
from captions.py under his chin. Frames without a card or caption are the source frames re-encoded untouched. Audio: the original
track + the sound effects stem (a pop on each picture), nothing else.
-> OUT/<source name>_editat.mp4 (pictures + captions) and OUT/<source name>_editat_fara-captions.mp4 (pictures only)
usage: burn_cards.py [--preview k1,k2,...]  (writes preview/card_<k>.jpg instead)"""
import os, sys, json, subprocess
import numpy as np, cv2
import config
import timeline as TL
from src import read_frames, SRC, W, H
from splitcomp import refine_alpha
from compose_io import to_yuv420

CAPS = json.load(open("captions.json")) if os.path.exists("captions.json") else []


def png16(path):
    """RGBA (8/16-bit) PNG -> (rgb, alpha) float32, or None"""
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None: return None
    im = im.astype(np.float32) / (65535.0 if im.dtype == np.uint16 else 255.0)
    if im.shape[2] == 3: return im[..., ::-1], None
    return im[..., 2::-1].copy(), im[..., 3:4].copy()


_a = {}
def _alpha(rid, i, F):
    if rid not in _a:
        _a.clear(); p = f"matte/{rid}_alpha.npy"; _a[rid] = np.load(p, mmap_mode="r") if os.path.exists(p) else None
    M = _a[rid]
    if M is None: return np.zeros((H, W, 1), np.float32)
    al = M[i].astype(np.float32) / 255
    al = refine_alpha(al, F) if al.any() else al
    return np.clip(al, 0, 1)[..., None]


def layers(k, r, F):
    """footage frame -> frame with the pictures behind him and in front"""
    i = k - r["f0"]; rid = r["id"]
    d_back, d_front = f"gfx/{rid}_back", (f"gfx/{rid}_front" if os.path.isdir(f"gfx/{rid}_front") else f"gfx/{rid}")
    back = png16(f"{d_back}/{i + 1:04d}.png") if os.path.isdir(d_back) else None
    front = png16(f"{d_front}/{i + 1:04d}.png") if os.path.isdir(d_front) else None
    has_b = back is not None and back[1] is not None and back[1].any(); has_f = front is not None and front[1] is not None and front[1].any()
    if not has_b and not has_f: return F
    out = F
    if has_b:
        A = _alpha(rid, i, F)
        out = back[0] * back[1] * (1 - A) + out * (1 - back[1] * (1 - A))       # behind his cutout
    if has_f: out = front[0] * front[1] + out * (1 - front[1])
    return out


_cache = {}
def caption_over(F, k):
    for c in CAPS:
        if c["f0"] <= k < c["f1"]:
            if c["png"] not in _cache:
                _cache.clear(); im = cv2.imread(c["png"], cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
                _cache[c["png"]] = (im[..., 2::-1].copy(), im[..., 3:4].copy())
            rgb, a = _cache[c["png"]]
            if k == c["f0"]: a = a * (0.35 if c.get("acc") == "big" else 0.6)        # the same soft first frame as in the other edits
            x0, y0 = c["x"], c["y"]; h, w = a.shape[:2]
            xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
            reg = F[ys:ye, xs:xe]; aa = a[ys - y0:ye - y0, xs - x0:xe - x0]
            F = F.copy(); F[ys:ye, xs:xe] = rgb[ys - y0:ye - y0, xs - x0:xe - x0] * aa + reg * (1 - aa)
            break
    return F


if "--preview" in sys.argv:
    os.makedirs("preview", exist_ok=True)
    for k in map(int, sys.argv[sys.argv.index("--preview") + 1].split(",")):
        r = TL.run_at(k); F = next(iter(read_frames(k, 1, "cam")))
        out = caption_over(np.clip(layers(k, r, F), 0, 1), k)
        cv2.imwrite(f"preview/card_{k:05d}.jpg", (np.clip(out, 0, 1)[..., ::-1] * 255).astype(np.uint8))
    sys.exit()

os.makedirs(config.OUT, exist_ok=True)
stem = os.path.splitext(os.path.basename(SRC))[0]
tag = ["-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
sfx = os.path.join(os.path.dirname(os.getcwd()), "stems", "sfx.wav")


def encoder(dst):
    audio = ["-i", sfx, "-filter_complex", "[1:a][2:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.97[a]", "-map", "0:v", "-map", "[a]",
             "-c:a", "aac", "-b:a", "320k"] if os.path.exists(sfx) else ["-map", "0:v", "-map", "1:a?", "-c:a", "copy"]
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", str(config.FPS), *tag,
           "-i", "-", "-i", SRC, *audio, "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high",
           "-pix_fmt", "yuv420p", *tag, "-movflags", "+faststart", "-t", f"{TL.END:.3f}", dst]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


dst_pic = os.path.join(config.OUT, f"{stem}_editat_fara-captions.mp4"); dst_cap = os.path.join(config.OUT, f"{stem}_editat.mp4")
e_pic = encoder(dst_pic if CAPS else dst_cap); e_cap = encoder(dst_cap) if CAPS else None
for r in TL.RUNS:
    for k, F in zip(range(r["f0"], r["f1"]), read_frames(r["f0"], r["f1"] - r["f0"], "cam")):
        base = np.clip(layers(k, r, F), 0, 1).astype(np.float32)
        e_pic.stdin.write(to_yuv420(base, seed=k * 2 + 1))
        if e_cap: e_cap.stdin.write(to_yuv420(np.clip(caption_over(base, k), 0, 1), seed=k * 2 + 1))
for e in (e_pic, e_cap):
    if e: e.stdin.close(); e.wait()
print("burnt:", dst_cap, "+", dst_pic if CAPS else "(no captions)", TL.N, "frames")
