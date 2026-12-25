"""The half screens (X.half) as clips of their own for the XML, so every part can be moved, trimmed, replaced or deleted in Premiere / DaVinci.

Runs after export_layers.py and adds `half` to its manifest. Per window, in Media/half/ (full frames, so they land in place by themselves):
  <n>_<name>_speaker.mov   ProRes 422 HQ          the speaker's picture moved down (black above)
  paper_<id>.mov           ProRes 4444 + alpha    the paper with the shadow of the card (one file for every window that uses it)
  <n>_<name>_picture.mov   ProRes 4444 + alpha    the B-roll or the photos, in the upper half or as the card; the clip's own longer end stays, to trim
  <n>_<name>_drawing.mov   ProRes 4444 + alpha    what is drawn on it (X.half drawing=)
  <n>_<name>_head.mov      ProRes 4444 + alpha    the top of the head, which stands in front of the B-roll
The speaker and the head go on up to HANDLE frames before and after the window, inside the same shot. One over the other they are the frame of the
video (setup/test_half.py)."""
import json, os, re, subprocess, sys, unicodedata
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import timeline as TL
import backgrounds as B
import config
from config import W, H, FPS

MEDIA = config.MEDIA; OUT = os.path.join(MEDIA, "half"); HANDLE = 25
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFD", str(s).lower()).encode("ascii", "ignore").decode()).strip("-")[:40]


def edge(cut):
    """1 above the line of the half, 0 below it, soft over 4 px (the same as compose.cam_layers)"""
    m = np.zeros((H, 1, 1), np.float32); m[:max(0, cut - 2)] = 1
    if 0 < cut < H: a, b = max(0, cut - 2), min(H, cut + 2); m[a:b, 0, 0] = np.linspace(1, 0, b - a)
    return np.broadcast_to(m, (H, W, 1)).copy()


def picture(w, im):
    """a frame of the B-roll (or of a drawing with alpha) where backgrounds.half puts it -> (rgb, alpha)"""
    L = int(w["cut"]); rgb, a = np.zeros((H, W, 3), np.float32), np.zeros((H, W, 1), np.float32)
    if not w.get("paper"): box = (0, 0, W, L); inside = 1.0
    else: x0, y0, x1, y1, inside = B.card(w)[2:]; box = (x0, y0, x1, y1)
    x0, y0, x1, y1 = box; c = B._cover(im, x1 - x0, y1 - y0); rgb[y0:y1, x0:x1] = c[..., :3]; a[y0:y1, x0:x1] = inside * (c[..., 3:4] if c.shape[2] == 4 else 1.0)
    if w.get("paper"): return rgb, a
    rgb[L:L + 2], a[L:L + 2] = rgb[L - 1], a[L - 1]; return rgb, a * edge(L)      # its last row goes on under the soft edge, as in backgrounds.half


def head(w, rgb, alpha):
    """the speaker in front of the B-roll, whole down to the last row of the soft line (below it the picture under it is the same): fading out together with
    the paper let a thin light line of it through the hair"""
    return rgb, alpha * (edge(int(w["cut"])) > 0)


def over(base, layer): return layer[0] * layer[1] + base * (1 - layer[1])


def rgba(path):
    """a clip with alpha -> array [frame, h, w, 4]"""
    w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout.strip().split(",")[:2])
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={FPS}", "-pix_fmt", "rgba", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.uint8).reshape(-1, h, w, 4)


class Movie:
    def __init__(self, path, alpha):
        pix = ["-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le", "-alpha_bits", "16"] if alpha else ["-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le"]
        self.path, self.n = path, 0
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba64le" if alpha else "rgb48le", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *pix, "-vendor", "apl0",
                                   "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", path], stdin=subprocess.PIPE)

    def add(self, *x): self.p.stdin.write((np.clip(np.concatenate(x, 2) if len(x) > 1 else x[0], 0, 1) * 65535 + 0.5).astype(np.uint16).tobytes()); self.n += 1

    def close(self):
        self.p.stdin.close()
        if self.p.wait(): raise SystemExit(f"{self.path}: could not be written")
        return dict(file=os.path.relpath(self.path, MEDIA), frames=self.n)


def paper(w):
    path = os.path.join(OUT, f"paper_{slug(w['paper'])}.mov"); m = Movie(path, True); a = edge(int(w["cut"])); most = max(TL.f(x["t1"]) - TL.f(x["t0"]) for x in TL.WIN["bg"] if x.get("paper") == w["paper"])
    for _ in range(most + HANDLE): m.add(B.card(w)[0], a)
    return m.close()


def window(n, w):
    """one half screen -> its line in the manifest"""
    import compose as C
    from src import read_frames, ranges_from_frames
    a, b, dy = TL.f(w["t0"]), TL.f(w["t1"]), int(w["dy"]); name = os.path.join(OUT, f"{n:02d}_{slug(w.get('note') or 'half')}"); e = dict(f0=a, f1=b, note=w.get("note") or "half", paper=w.get("paper"), speaker=[], head=[])
    runs = [r for r in TL.RUNS if r["f0"] < b and r["f1"] > a]
    for r in runs:                                                            # a window over a cut: a clip for every shot
        k0, k1 = max(r["f0"], a - HANDLE), min(r["f1"], b + HANDLE); s0, s1 = max(r["f0"], a), min(r["f1"], b); part = "" if len(runs) == 1 else f"_{r['id']}"
        A = np.load(f"matte/{r['id']}_alpha.npy", mmap_mode="r") if os.path.exists(f"matte/{r['id']}_alpha.npy") else None
        sp, hd = Movie(f"{name}{part}_speaker.mov", False), Movie(f"{name}{part}_head.mov", True) if A is not None else None
        for k, F in zip(range(k0, k1), (fr for st, cnt in ranges_from_frames([TL.src_frame(k) for k in range(k0, k1)]) for fr in read_frames(st, cnt, r["layout"]))):
            al = A[k - r["f0"]].astype(np.float32) / 255 if A is not None else C.ZERO_A; z = C.zoom(k); Fz = C.zoom_img(F, z); down = lambda x: np.concatenate([np.zeros((dy, W, x.shape[2]), np.float32), x[:H - dy]])
            Fz = down(Fz); sp.add(Fz)
            if hd: hd.add(*head(w, Fz, down(np.clip(C.zoom_img(C.refine_alpha(al, F) if al.any() else al, z, C.cv2.INTER_LINEAR), 0, 1).reshape(H, W, 1))))
        for key, m in (("speaker", sp), ("head", hd)):
            if m: e[key].append(dict(m.close(), f0=s0, f1=s1, start=s0 - k0))
    im = B.clip(w.get("clean") or w["bg"]); m = Movie(f"{name}_picture.mov", True)
    for i in range(max(len(im), b - a)): m.add(*picture(w, im[min(i, len(im) - 1)]))
    e["picture"] = m.close()
    if w.get("drawing"):
        dr = rgba(w["drawing"]); m = Movie(f"{name}_drawing.mov", True)
        for i in range(max(len(dr), b - a)): m.add(*picture(w, dr[min(i, len(dr) - 1)]))
        e["drawing"] = m.close()
    cuts = [(max(a, min(b, TL.f(t))), label) for t, label in w.get("parts") or []] or [(a, e["note"])]; cuts[0] = (a, cuts[0][1])
    e["parts"] = [dict(f0=p, f1=q, name=label) for (p, label), q in zip(cuts, [c[0] for c in cuts[1:]] + [b]) if q > p]
    print(f"{n:02d} {w['t0']:6.2f} -> {w['t1']:6.2f}  {e['note']}: {', '.join(p['name'] for p in e['parts'])}", flush=True); return e


def main():
    with open("layers_manifest.json", encoding="utf-8") as fh: M = json.load(fh)
    ws = [w for w in TL.WIN.get("bg", []) if w.get("half")]; M["half"], M["paper"] = [], {}
    if ws:
        os.makedirs(OUT, exist_ok=True); inside = lambda s: any(TL.f(w["t0"]) <= s["f0"] < TL.f(w["t1"]) for w in ws); M["shifted"] = [s for s in M.get("shifted", []) if not inside(s)]
        for w in ws:
            if w.get("paper") and w["paper"] not in M["paper"]: M["paper"][w["paper"]] = paper(w)
        with ProcessPoolExecutor(min(3, os.cpu_count() or 1)) as ex: M["half"] = list(ex.map(window, range(1, len(ws) + 1), ws))
    with open("layers_manifest.json", "w", encoding="utf-8") as fh: json.dump(M, fh, ensure_ascii=False, indent=1)
    print("half screens:", len(ws))


if __name__ == "__main__": main()
