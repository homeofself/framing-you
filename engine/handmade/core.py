"""Seeds and small shared helpers of the handmade library (docs/HANDMADE_LIBRARY.md). No project needed.

Every random choice in the library goes through rng(): the creator's seed (crc32 of the profile name, or `handmade.seed`) plus the
element's own id, so the same profile gives the same files on every computer, and two creators never share one look."""
import os, zlib, subprocess, shutil
import numpy as np

FPS = 25
SIZES = {"9:16": (1080, 1920), "16:9": (1920, 1080)}


def crc(s):
    """stable 32-bit hash of a string (Python's hash() changes on every run)"""
    return zlib.crc32(str(s).encode("utf-8")) & 0xFFFFFFFF


def client_seed(profile=None, seed=None):
    """the creator's seed: `seed` if given (style handmade.seed), else crc32 of the profile folder's name"""
    if seed is not None: return int(seed) & 0xFFFFFFFF
    name = os.path.basename(os.path.normpath(str(profile))) if profile else "framing-you"
    return crc(name)


def element_seed(element_id, client=0):
    """the seed of one element (a mark, a card, a title): crc32 of its id, mixed with the creator's seed"""
    return crc(f"{int(client)}|{element_id}")


def rng(*parts):
    """a numpy generator seeded by any mix of ints and strings"""
    return np.random.default_rng([p if isinstance(p, (int, np.integer)) else crc(p) for p in parts] or [0])


def smooth_noise(n, scale, r, octaves=3):
    """1-D value noise of length n, features ~scale samples, in about -1..1 (used for torn edges, wobble, flicker)"""
    out = np.zeros(n, np.float32); amp = 1.0; tot = 0.0; s = max(2.0, float(scale))
    for _ in range(octaves):
        k = int(n / s) + 3; v = r.uniform(-1, 1, k).astype(np.float32)
        x = np.linspace(0, k - 3, n); i = np.floor(x).astype(int); f = x - i; f = f * f * (3 - 2 * f)
        out += amp * (v[i] * (1 - f) + v[i + 1] * f); tot += amp; amp *= 0.5; s /= 2.3
    return out / tot


def noise2d(h, w, scale, r):
    """2-D value noise (h x w), features ~scale px, 0..1, made with a bicubic upscale of a small random grid"""
    import cv2
    gh, gw = max(2, int(h / scale) + 2), max(2, int(w / scale) + 2)
    g = r.random((gh, gw)).astype(np.float32)
    return np.clip(cv2.resize(g, (int(gw * scale), int(gh * scale)), interpolation=cv2.INTER_CUBIC)[:h, :w], 0, 1)


def ffmpeg():
    exe = shutil.which("ffmpeg")
    if not exe: raise SystemExit("ffmpeg is missing: run the installer again (setup/install.sh or setup\\install.ps1)")
    return exe


class Writer:
    """frames (H x W x 3 or 4, uint8) -> a video through ffmpeg's stdin.
    kind: 'mp4' (H.264, for loops and backgrounds), 'alpha' (ProRes 4444 .mov with alpha, for overlays and transitions),
    'cycle' (H.264 that re-uses frames seen up to 15 frames before: grain loops stay small)"""
    def __init__(self, path, w, h, kind="mp4", fps=FPS, crf=20):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        pix = "rgba" if kind == "alpha" else "rgb24"; self.ch = 4 if kind == "alpha" else 3
        cmd = [ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", pix, "-s", f"{w}x{h}", "-r", str(fps), "-i", "-"]
        if kind == "alpha": cmd += ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-vendor", "apl0"]
        else:
            cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
            if kind == "cycle": cmd += ["-x264-params", "ref=16:keyint=250:scenecut=0", "-preset", "slower"]
        self.p = subprocess.Popen(cmd + [path], stdin=subprocess.PIPE); self.path = path

    def write(self, fr):
        fr = np.ascontiguousarray(fr[..., :self.ch] if fr.shape[2] >= self.ch else fr, np.uint8)
        if fr.shape[2] < self.ch: fr = np.concatenate([fr, np.full(fr.shape[:2] + (1,), 255, np.uint8)], 2)
        self.p.stdin.write(fr.tobytes())

    def close(self):
        self.p.stdin.close()
        if self.p.wait(): raise RuntimeError(f"ffmpeg failed writing {self.path}")
        return self.path
