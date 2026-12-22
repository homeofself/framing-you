"""BT.709 limited-range 4:2:0 conversion with TPDF dither + libx264 encoder."""
import os, subprocess, numpy as np
import config
W, H, FPS = config.W, config.H, 25
from timeline import END

def to_yuv420(rgb, seed):
    """rgb float32 HxWx3 (Rec.709 gamma-encoded) -> planar yuv420p bytes, limited range, TPDF dithered"""
    R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    Yn = 0.2126 * R + 0.7152 * G + 0.0722 * B
    Cb = (B - Yn) / 1.8556
    Cr = (R - Yn) / 1.5748
    rng = np.random.default_rng(seed)
    def tpdf(shape):
        return rng.random(shape, dtype=np.float32) - rng.random(shape, dtype=np.float32)
    Y8 = np.clip(np.floor(16 + 219 * Yn + 0.5 + tpdf(Yn.shape)), 0, 255).astype(np.uint8)
    def sub(c):
        # 4:2:0, left (co-sited) horizontal siting: [1 2 1]/4 horizontally at even x, vertical pair average
        cp = np.pad(c, ((0, 0), (1, 1)), mode="edge")
        h = (cp[:, 0:-2] + 2 * cp[:, 1:-1] + cp[:, 2:]) * 0.25
        h = h[:, 0::2]
        return (h[0::2] + h[1::2]) * 0.5
    cb, cr = sub(Cb), sub(Cr)
    Cb8 = np.clip(np.floor(128 + 224 * cb + 0.5 + tpdf(cb.shape)), 0, 255).astype(np.uint8)
    Cr8 = np.clip(np.floor(128 + 224 * cr + 0.5 + tpdf(cr.shape)), 0, 255).astype(np.uint8)
    return Y8.tobytes() + Cb8.tobytes() + Cr8.tobytes()

def encoder(path, audio):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", str(FPS),
           "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-i", "-"]
    if audio:
        cmd += ["-i", audio]
    cmd += ["-map", "0:v"] + (["-map", "1:a"] if audio else []) + [
        "-c:v", "libx264", *(["-preset", "veryfast", "-crf", "20"] if os.environ.get("FYEM_FAST_CLIP") else ["-preset", "slow", "-crf", "16"]),       # fast: previews only "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709:range=tv"]
    if audio:
        cmd += ["-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2"]
    cmd += ["-r", str(FPS), "-movflags", "+faststart", "-t", f"{END:.3f}", path]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)

