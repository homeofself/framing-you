"""Final assembly (no cover frame). insta (raw edit, user 27 Oct): the footage with the zooms of timeline.ZOOMS, the zoom
transitions (scale ramp + a radial motion blur over 7 frames, timeline.TRANS), the full-screen B-roll (timeline.BROLL) and
the raw visuals (gfx/<RID>, pops.py) on top; subtitles above the head. No matte is needed (nothing behind the speaker).
Per run:
cam   : footage, zoomed (timeline.ZOOMS) -> ONE graphics layer on top: background blur behind the speaker, clone copies,
        type behind him (all occluded by his cutout, same zoom) + type in front -> captions (always in front)
split : paper sheet (dark) -> rounded camera card + matted head -> information graphic (over the hair) -> captions
16-bit float pipeline -> BT.709 limited-range Y'CbCr 4:2:0 with TPDF dither -> libx264 (both files from one pass).
usage: compose.py [--frames a:b] [--preview]"""
import sys, os, json
import timeline as TL
import numpy as np, cv2
from timeline import RUNS, N, FPS, END, src_frame, zoom, bg_blur, clone_state, BG_DIM, trans_at, broll_at, shift
from src import read_frames, ranges_from_frames, W, H
from splitcomp import compose_split, refine_alpha
from compose_io import to_yuv420, encoder
import config, light
NAME = config.NAME
FINALS = config.OUT   # the MP4s (with and without captions) and the XML go to the project's output folder
os.makedirs(FINALS, exist_ok=True)
CAPS = json.load(open("captions.json")); FACES = json.load(open("faces.json"))
BGTAG = {r["id"]: "dark" for r in RUNS if r["layout"] == "split"}      # white graphics + white captions -> dark paper
BGINFO = {t: json.load(open(f"bg_{t}/info.json")) for t in set(BGTAG.values())}

ZERO_A = np.zeros((H, W), np.float32)
_br = {}
def broll_frame(path, t):
    """the B-roll frame at t seconds into its clip, resampled to 25 fps and fitted to the canvas (16-bit -> float)"""
    if path not in _br:
        import subprocess
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={FPS},scale={W}:{H}:flags=lanczos,format=rgb48le", "-f", "rawvideo", "-"],
                             capture_output=True, check=True).stdout
        _br.clear(); _br[path] = np.frombuffer(raw, np.uint16).reshape(-1, H, W, 3)
    fr = _br[path]; return fr[min(len(fr) - 1, int(round(t * FPS)))].astype(np.float32) / 65535

def radial_blur(img, strength, s):
    """zoom-transition motion blur: the frame averaged over a short range of scales about the frame centre"""
    if strength <= 0.01: return img
    n = 7; acc = np.zeros_like(img)
    for j in range(n):
        acc += zoom_img(img, 1 + 0.045 * strength * (j - (n - 1) / 2) / ((n - 1) / 2), cv2.INTER_LINEAR)
    return acc / n

def png16(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None: return None
    im = im.astype(np.float32) / (65535.0 if im.dtype == np.uint16 else 255.0)
    if im.shape[2] == 3: return im[..., ::-1], None
    return im[..., 2::-1].copy(), im[..., 3:4].copy()

def over(dst, layer):
    if layer is None: return dst
    rgb, a = layer
    return rgb * a + dst * (1 - a)

_bg = {}
def bg_sheet(tag, t):
    i = int(t / BGINFO[tag]["hold_s"]) % BGINFO[tag]["n"]
    if (tag, i) not in _bg:
        _bg.clear(); _bg[(tag, i)] = png16(f"bg_{tag}/{i:02d}.png")[0]
    return _bg[(tag, i)]

KEY_IN = [(0.25, 14), (0.55, 9), (0.78, 5), (0.92, 3), (0.98, 1), (1, 0)]      # opacity, px below its place
_cap = {}
def cap_layer(k):
    """(rgb, a, chunk) of the caption at frame k, placed on the canvas, with a short entrance"""
    for c in CAPS:
        if c["f0"] <= k < c["f1"]:
            if c["png"] not in _cap:
                _cap.clear()
                im = cv2.imread(c["png"], cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
                _cap[c["png"]] = (im[..., 2::-1].copy(), im[..., 3:4].copy())
            rgb, a = _cap[c["png"]]; age = k - c["f0"]
            if c["acc"] == "big" and age < 4:
                sig = [9, 5, 2.5, 0][age]
                if sig: rgb = cv2.GaussianBlur(rgb, (0, 0), sig); a = cv2.GaussianBlur(a, (0, 0), sig)[..., None]
                a = a * [0.35, 0.65, 0.9, 1][age]
            elif c["acc"] == "key" and age < 6 and not c.get("cont"): a = a * KEY_IN[age][0]      # the key word alone comes up in 6 frames
            elif age == 0:
                a = a * 0.6
            cr, ca = np.zeros((H, W, 3), np.float32), np.zeros((H, W, 1), np.float32)
            x0, y0 = c["x"], c["y"] + (KEY_IN[age][1] if c["acc"] == "key" and age < 6 and not c.get("cont") else 0); h, w = a.shape[:2]
            xs, ys = max(0, x0), max(0, y0); xe, ye = min(W, x0 + w), min(H, y0 + h)
            cr[ys:ye, xs:xe] = rgb[ys - y0:ye - y0, xs - x0:xe - x0]; ca[ys:ye, xs:xe] = a[ys - y0:ye - y0, xs - x0:xe - x0]
            return cr, ca, c
    return None

def head_region(rid, i, alpha):
    x, y, w, h = FACES[rid][i][:4]
    m = alpha.copy(); m[int(y + 1.12 * h):] = 0
    return m

_behind = {}
def cap_behind(c, rid, i, alpha, ca):
    """decided once per chunk: always in front for full-cam captions (they sit below the chin), behind only if a caption
    is explicitly marked layer 'back'"""
    key = c["png"]
    if key not in _behind:
        # Full-cam captions are placed clear of the chin (captions.py chin rule), so none of them touches the head any
        # more and every one sits in front. The old "touches the head -> behind it" test used the head region down to
        # the shoulder line, which on close leans reaches the neck and T-shirt and cut the tops of the letters (user, 20 Oct).
        _behind[key] = c["layer"] == "back"
    return _behind[key]

def zoom_img(img, s, interp=cv2.INTER_CUBIC):
    """scale about the frame centre (the same transform the XML puts on the source clips)"""
    if abs(s - 1) < 1e-6: return img
    M = np.float32([[s, 0, config.CX * (1 - s)], [0, s, config.CY * (1 - s)]])
    out = cv2.warpAffine(img, M, (W, H), flags=interp, borderMode=cv2.BORDER_REFLECT)
    return out if out.ndim == img.ndim else out[..., None]

def shift_img(img, dx):
    M = np.float32([[1, 0, dx], [0, 1, 0]])
    out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return out if out.ndim == img.ndim else out[..., None]

def push(F, Az, sp, sr, blur, px, py):
    """slow push (looks.push): the speaker comes nearer faster than the room, which goes a little soft; the chin (the pivot) stays put"""
    def z(img, s): return cv2.warpAffine(img, np.float32([[s, 0, px * (1 - s)], [0, s, py * (1 - s)]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    a = z(Az[..., 0], sp); a = np.clip(a, 0, 1)[..., None]; P = z(F, sp); R = z(F, sr)
    if blur > 0.4:                                         # blurred without the speaker's colours, so no halo around them
        m = 1 - np.clip(z(Az[..., 0], sr), 0, 1)[..., None]; R = cv2.GaussianBlur(R * m, (0, 0), blur) / np.maximum(cv2.GaussianBlur(m, (0, 0), blur)[..., None], 0.02)
    return P * a + R * (1 - a), a

def look_surface(bw, k, sh, Fz, Az):
    import look_surfaces as BD                             # not the looks package: that one starts a new edit
    name = bw["bg"][5:]
    if bw["mode"] == "full": return BD.frame(name, k, bw), np.zeros_like(Az)      # the exception: the whole frame, without the speaker
    if name == "room": return (BD.room(Fz, Az, sh) if sh > 0 else Fz), Az
    M = BD.edge(bw, bw["cut"] * TL.bg_ramp(bw, k)); keep = 1 - M * (1 - Az)
    if bw.get("edge") in ("torn", "sheet"):                           # the paper lies on the room: a soft shadow under its edge
        d = cv2.GaussianBlur(np.broadcast_to(M, (H, W, 1)).astype(np.float32), (0, 0), 12)[..., None]; Fz = Fz * (1 - 0.35 * np.roll(d, 8, 0) * (1 - Az))
    return Fz * keep + BD.frame(name, k, bw) * (1 - keep), Az

def cam_layers(k, rid, i, F, alpha):
    """full-cam frame -> (zoomed footage, graphics layer as premultiplied (rgb, a)). Everything visual sits on the one
    graphics layer, so deleting it in the NLE leaves the clean (zoomed) footage."""
    br = broll_at(k)
    if br is not None:                                     # full-screen B-roll, hard cut in and out, no zoom
        Fb = broll_frame(*br)
        fr = f"gfx/{rid}" if os.path.isdir(f"gfx/{rid}") else None
        front = png16(f"{fr}/{i + 1:04d}.png") if fr else None
        if front is None: return Fb, (np.zeros_like(Fb), np.zeros((H, W, 1), np.float32))
        return Fb, (front[0] * front[1], front[1])
    s = zoom(k); al = refine_alpha(alpha, F) if alpha.any() else alpha
    Fz = zoom_img(F, s); Az = np.clip(zoom_img(al, s, cv2.INTER_LINEAR), 0, 1)[..., None]
    pu = TL.push_at(k)
    if pu is not None: Fz, Az = push(Fz, Az, *pu)
    _, tb = trans_at(k)
    if tb > 0: Fz = radial_blur(Fz, tb, s)
    sh = shift(k)
    if sh > 0:                                             # screenshot layout (user 28 Oct): his picture moves down, black above
        Fz = np.concatenate([np.zeros((sh, W, 3), np.float32), Fz[:H - sh]])
        Az = np.concatenate([np.zeros((sh, W, 1), np.float32), Az[:H - sh]])
    bw = TL.bg_at(k)
    if bw is not None and str(bw["bg"]).startswith("look:"):    # a surface of the looks (engine/look_surfaces.py)
        Fz, Az = look_surface(bw, k, sh, Fz, Az)
    elif bw is not None:                                   # background layout: the background above `cut`, the speaker's cutout in front
        import backgrounds
        Bg = backgrounds.half(bw, k) if bw.get("half") else backgrounds.frame(bw["bg"], k); L = int(bw["cut"]); M = np.zeros((H, 1, 1), np.float32); M[:max(0, L - 2)] = 1
        if 0 < L < H: M[max(0, L - 2):min(H, L + 2), 0, 0] = np.linspace(1, 0, min(H, L + 2) - max(0, L - 2))
        keep = 1 - M * (1 - Az); Fz = Fz * keep + Bg * (1 - keep)
    gp = np.zeros_like(Fz); ga = np.zeros_like(Az)
    w, sg = bg_blur(k)
    if w > 0:                                              # the room goes soft behind him
        m = 1 - Az
        B = cv2.GaussianBlur(Fz * m, (0, 0), sg) / np.maximum(cv2.GaussianBlur(m, (0, 0), sg)[..., None], 1e-3)
        B = B * (1 - BG_DIM)                               # light room: the soft background also steps down a little
        gp = B * w; ga = ga + w
    op, dx = clone_state(k)
    if op > 0:                                             # two copies of him slide out to the sides
        Cs = cv2.GaussianBlur(Fz, (0, 0), 1.6)
        for sgn in (-1, 1):
            ca = shift_img(Az, sgn * dx) * op; cr = shift_img(Cs, sgn * dx)
            gp = cr * ca + gp * (1 - ca); ga = ca + ga * (1 - ca)
    back = png16(f"gfx/{rid}_back/{i + 1:04d}.png") if os.path.isdir(f"gfx/{rid}_back") else None
    if back is not None: gp = back[0] * back[1] + gp * (1 - back[1]); ga = back[1] + ga * (1 - back[1])
    gp = gp * (1 - Az); ga = ga * (1 - Az)                 # all of the above sits behind him
    fr = f"gfx/{rid}_front" if os.path.isdir(f"gfx/{rid}_front") else (f"gfx/{rid}" if os.path.isdir(f"gfx/{rid}") else None)
    front = png16(f"{fr}/{i + 1:04d}.png") if fr else None
    if front is not None: gp = front[0] * front[1] + gp * (1 - front[1]); ga = front[1] + ga * (1 - front[1])
    return Fz, (gp, ga)

def split_layers(k, rid, i, F, alpha):
    """split frame -> (split base: paper + card + head, graphics layer premultiplied). The graphic sits over the
    popped-out hair (user-approved 20 Oct); the face starts far below it."""
    base = compose_split(bg_sheet(BGTAG[rid], k / FPS), F, alpha)
    g = png16(f"gfx/{rid}/{i + 1:04d}.png")
    if g is None: return base, (np.zeros_like(base), np.zeros((H, W, 1), np.float32))
    return base, (g[0] * g[1], g[1])

def frame_layers(k, r, F, alpha):
    i = k - r["f0"]; foot, (gp, ga) = (cam_layers if r["layout"] == "cam" else split_layers)(k, r["id"], i, F, alpha); fl = light.at(k, TL.WIN.get("flash"))
    if fl is not None: gp, ga = fl[0] + gp * (1 - fl[1]), fl[1] + ga * (1 - fl[1])      # a flash of light over the picture and the graphics
    return foot, (gp, ga)

DEEPER, GAMMA = bool(config.S("output.deeper", False)), 2.4 / 1.96      # they chose a deeper picture: QuickTime and Safari show video with a gamma of 1.96, it was made at 2.4

def main():
    a, b = 0, N
    for i_, arg in enumerate(sys.argv):
        if arg == "--frames": a, b = map(int, sys.argv[i_ + 1].split(":"))
    preview = "--preview" in sys.argv
    clip = sys.argv[sys.argv.index("--clip") + 1] if "--clip" in sys.argv else None     # --frames a:b --clip out.mp4 [--nocap]
    stills = None                                                                      # --stills: the frames in stills.json -> stills/NNNN.jpg
    if "--stills" in sys.argv:
        with open("stills.json", encoding="utf-8") as fh: stills = sorted(set(json.load(fh)))
        os.makedirs("stills", exist_ok=True)
    if stills is not None:
        preview = True
    elif clip:
        e1 = encoder(clip, None); nocap = "--nocap" in sys.argv
    elif not preview:
        assert (a, b) == (0, N)
        e1 = encoder(os.path.join(FINALS, f"{NAME}_final.mp4"), "master.wav")
        e2 = encoder(os.path.join(FINALS, f"{NAME}_final_no-captions.mp4"), "master.wav")
    else:
        os.makedirs("preview", exist_ok=True)
    spans = [(a, b)] if stills is None else [(k, k + 1) for k in stills]
    for a, b, r in [(a_, b_, r_) for a_, b_ in spans for r_ in RUNS]:
        if r["f1"] <= a or r["f0"] >= b: continue
        rid = r["id"]; A = np.load(f"matte/{rid}_alpha.npy", mmap_mode="r") if os.path.exists(f"matte/{rid}_alpha.npy") else None
        k0, k1 = max(a, r["f0"]), min(b, r["f1"])
        frames = [src_frame(k) for k in range(k0, k1)]
        gen = (fr for st, cnt in ranges_from_frames(frames) for fr in read_frames(st, cnt, r["layout"]))
        for k, F in zip(range(k0, k1), gen):
            i = k - r["f0"]; t = k / FPS
            alpha = A[i].astype(np.float32) / 255 if A is not None else ZERO_A
            cap = cap_layer(k)
            foot, (gp, ga) = frame_layers(k, r, F, alpha)
            base = gp + foot * (1 - ga)
            withcap = over(base, cap[:2]) if cap is not None else base
            if cap is not None: _behind[cap[2]["png"]] = False      # captions always in front
            base = np.clip(base, 0, 1).astype(np.float32); withcap = np.clip(withcap, 0, 1).astype(np.float32)
            if stills is not None:
                cv2.imwrite(f"stills/{k:04d}.jpg", (withcap[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
            elif clip:
                e1.stdin.write(to_yuv420(base if nocap else withcap, seed=k * 2 + 1))
            elif preview:
                cv2.imwrite(f"preview/{k:04d}.png", (withcap[..., ::-1] * 65535 + 0.5).astype(np.uint16))
            else:
                if DEEPER: withcap, base = withcap ** GAMMA, base ** GAMMA
                e1.stdin.write(to_yuv420(withcap, seed=k * 2 + 1)); e2.stdin.write(to_yuv420(base, seed=k * 2 + 1))
            if k % 100 == 0: print("frame", k, rid, r["layout"], flush=True)
    if clip:
        e1.stdin.close(); e1.wait()
    elif not preview:
        e1.stdin.close(); e2.stdin.close(); e1.wait(); e2.wait()
        json.dump(_behind, open("captions_layers.json", "w"), indent=0)
    print("done", a, b)

if __name__ == "__main__":
    main()
