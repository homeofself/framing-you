"""The engine reads the creator's video frame by frame at exactly 1080x1920 (9:16) or 1920x1080 (16:9), 25 fps. A phone clip is often
4K, 30 or 60 fps, or 4:5. conform() gives the path to use: the original when it is already in that format (so nothing changes for
footage exported for the engine), else a converted copy next to the project. The original is never touched.

The copy: scaled to fill the frame (a 4:5 or 3:4 clip loses a little top and bottom, centred), 25 fps (frames dropped or repeated,
the sound stays in sync), H.264 at near-lossless quality, the sound as 24-bit PCM."""
import os, subprocess
from fractions import Fraction


def probe(path):
    """(width, height as displayed, frame rate)"""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate:stream_side_data=rotation", "-of", "default=nw=1", path],
                       capture_output=True, text=True).stdout
    kv = dict(l.split("=", 1) for l in r.splitlines() if "=" in l)
    if "width" not in kv:
        raise SystemExit(f"{path}: no video stream found (is it a video file?)")
    w, h = int(kv["width"]), int(kv["height"])
    if kv.get("rotation", "0").lstrip("-") in ("90", "270"):
        w, h = h, w
    try:
        fps = Fraction(kv.get("r_frame_rate", "0/1"))
    except (ValueError, ZeroDivisionError):
        fps = Fraction(0)
    return w, h, fps


def target(w, h):
    return (1080, 1920) if h > w else (1920, 1080)


def conform(path, out_dir, log=print):
    w, h, fps = probe(path)
    tw, th = target(w, h)
    if (w, h) == (tw, th) and fps == 25:
        return path
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{os.path.splitext(os.path.basename(path))[0]}_{tw}x{th}_25fps.mov")
    if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(path):
        return out
    log(f"converting {os.path.basename(path)} ({w}x{h}, {float(fps):g} fps) to {tw}x{th} at 25 fps: "
        f"a copy in {out_dir}, the original stays as it is", flush=True)
    tmp = out[:-4] + ".part.mov"
    vf = f"scale={tw}:{th}:force_original_aspect_ratio=increase:flags=lanczos,crop={tw}:{th},setsar=1,fps=25"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-map", "0:v:0", "-map", "0:a:0?", "-vf", vf,
                    "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p",
                    "-c:a", "pcm_s24le", "-ar", "48000", tmp], check=True)
    os.replace(tmp, out)
    return out
