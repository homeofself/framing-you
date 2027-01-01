#!/usr/bin/env python3
"""Puts the film burn and its whip right after the hook of a finished video:  python film_burn.py video.mp4

The hook ends before "Bine ai venit" when it is said, else after the first sentence; the moment is snapped to the cut of the picture
next to it. --at SECONDS names the moment yourself, --dry-run only says which moment it would take. The video itself is never changed:
the result is <name>_burn.mp4 next to it (_burn_v2, _v3 ... after that). A video
that already has the whip at that moment gets only the picture, and its sound stays as it is.

The burn clip and the whip come from other people's packs and are not in the published copy. Without them the script draws its own
burn (warm light on black that blooms to white) and uses the skill's whoosh, so it works in any copy. Run it with the editor's Python (.venv/bin/python),
which has the speech model."""
import argparse, os, re, shutil, subprocess, sys, tempfile, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__)); PROFILE = os.path.join(os.path.dirname(HERE), "assets", "profile")
BURN = os.path.join(PROFILE, "serie_ai", "film_burn.mp4")
WHIP = os.path.join(PROFILE, "sfx", "handmade", "card_whip_01.wav")
WHOOSH = os.path.join(os.path.dirname(HERE), "assets", "sounds", "whoosh.flac")      # its loudest point is 0.31 s in
LENGTH = 0.12                                                   # 3 frames at 25 fps
LOOK = 12                                                       # the hook is in the first seconds


def tool(name):
    return shutil.which(name) or (f"/opt/homebrew/bin/{name}" if os.path.exists(f"/opt/homebrew/bin/{name}") else sys.exit(f"{name} is not installed"))


def probe(video, stream, fields):
    out = subprocess.run([tool("ffprobe"), "-v", "error", "-select_streams", stream, "-show_entries", f"stream={fields}", "-of", "default=nw=1", video], capture_output=True, text=True, check=True).stdout
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


def words(video):
    """[(word, start, end)] of the first seconds"""
    with tempfile.TemporaryDirectory() as d:
        wav = os.path.join(d, "a.wav")
        subprocess.run([tool("ffmpeg"), "-v", "error", "-i", video, "-t", str(LOOK), "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
        os.environ["PATH"] = os.path.dirname(tool("ffmpeg")) + os.pathsep + os.environ.get("PATH", "")      # the speech model calls ffmpeg by name
        try:
            import mlx_whisper
        except ImportError:
            try: from faster_whisper import WhisperModel
            except ImportError: sys.exit("No speech model in this Python. Run it with the editor's .venv/bin/python, or give the moment: --at SECONDS")
            segments, _ = WhisperModel("large-v3").transcribe(wav, word_timestamps=True)
            return [(w.word.strip(), w.start, w.end) for s in segments for w in s.words]
        r = mlx_whisper.transcribe(wav, path_or_hf_repo="mlx-community/whisper-large-v3-mlx", word_timestamps=True, condition_on_previous_text=False)
        return [(w["word"].strip(), float(w["start"]), float(w["end"])) for s in r["segments"] for w in s.get("words", [])]


def plain(w):
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", w.lower()).encode("ascii", "ignore").decode())


def hook_end(said):
    """the second on which what follows the hook begins, and why"""
    p = [plain(w) for w, _, _ in said]
    for i in range(1, len(said) - 2):
        if p[i:i + 3] == ["bine", "ai", "venit"]: return said[i][1], "before „Bine ai venit”"
    for i, (w, _, end) in enumerate(said[:-1]):
        if w.endswith((".", "!", "?")) and 1.2 <= end <= 8: return said[i + 1][1], f"after the first sentence („… {w}”)"
    gaps = [(said[i + 1][1] - said[i][2], i) for i in range(len(said) - 1) if 1.5 <= said[i][2] <= 7]
    if not gaps: sys.exit("I can't tell where the hook ends. Give the moment: --at SECONDS")
    i = max(gaps)[1]
    return said[i + 1][1], f"at the longest pause (after „{said[i][0]}”)"


def nearest_cut(video, t, fps):
    """the frame of the picture cut next to t (0.4 s before to 0.25 s after), or None: much of the picture changes at once"""
    import numpy as np
    w, h = 90, 160
    raw = subprocess.run([tool("ffmpeg"), "-v", "error", "-i", video, "-t", f"{t + 1:.3f}", "-an", "-vf", f"fps={fps},scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.int16)
    share = (np.abs(np.diff(f, axis=0)) > 20).mean(axis=(1, 2))           # share[i]: how much changes going into frame i + 1
    usual = float(np.median(share))
    cuts = [i + 1 for i, s in enumerate(share) if s > max(0.08, 3 * usual) and t - 0.4 <= (i + 1) / fps <= t + 0.25]
    return min(cuts, key=lambda n: abs(n / fps - t)) if cuts else None


def has_whip(video, sound, start):
    """is this whip already heard at `start`? The episodes of the series have it there, without the burn"""
    import numpy as np
    def load(f, ss=0.0, t=None):
        cmd = [tool("ffmpeg"), "-v", "error", "-ss", f"{ss:.3f}", *(["-t", str(t)] if t else []), "-i", f, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]
        return np.diff(np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).astype(float), n=2)      # the whip is air: voice and music sit low
    ss = max(0.0, start - 0.3); w = load(sound); a = load(video, ss, 0.9); n = len(w)
    if len(a) < n: return False
    loud = np.sqrt(np.clip(np.convolve(a * a, np.ones(n), "valid"), 0, None)) * np.linalg.norm(w)
    same = np.abs(np.correlate(a, w, "valid")) / (loud + 1e-9)
    i = int(same.argmax())
    return bool(same[i] >= 0.12 and abs(ss + i / 16000 - start) <= 0.04)


def draw_burn(out, frames, fps, W, H):
    """a film burn drawn here, for copies without the clip: a warm light comes in from the left and blooms to white"""
    import numpy as np
    w, h = 270, max(2, round(270 * H / W / 2) * 2)
    y, x = np.mgrid[0:h, 0:w].astype(float); x /= w; y /= h
    rng = np.random.default_rng(7)
    def cloud(nx, ny):                                          # soft noise, so the edge is not a clean oval
        g = rng.standard_normal((ny + 1, nx + 1)); gx = x * nx * 0.999; gy = y * ny * 0.999; i = gx.astype(int); j = gy.astype(int); u = gx - i; v = gy - j
        return (g[j, i] * (1 - u) + g[j, i + 1] * u) * (1 - v) + (g[j + 1, i] * (1 - u) + g[j + 1, i + 1] * u) * v
    grain = 0.6 * cloud(3, 6) + 0.4 * cloud(8, 14)
    stops = [0, 0.18, 0.42, 0.68, 0.92, 1.2]
    colours = np.array([(8, 5, 4), (96, 24, 6), (214, 82, 8), (255, 168, 36), (255, 236, 180), (252, 250, 242)], float)
    raw = bytearray()
    for k in range(frames):
        p = k / max(1, frames - 1)                              # 0 at the edge, 1 fully open
        cx, cy = -0.08 + 0.62 * p, 0.66 - 0.2 * p
        rx, ry = 0.28 + 0.52 * p, 0.34 + 0.22 * p
        light = (1.0 + 0.45 * p) * np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2) ** 1.6)
        light += (0.55 - 0.2 * p) * np.exp(-((x - cx - 0.34) / 0.07) ** 2 - ((y - 0.3) / 0.5) ** 2)      # a thin streak ahead of it
        light *= 1 + 0.22 * grain
        raw += np.stack([np.interp(light, stops, colours[:, c]) for c in range(3)], axis=2).astype(np.uint8).tobytes()
    subprocess.run([tool("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                    "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "12", "-colorspace", "bt709", out], input=bytes(raw), check=True)


def free_name(video):
    stem = os.path.splitext(video)[0]; out = f"{stem}_burn.mp4"; v = 2
    while os.path.exists(out): out = f"{stem}_burn_v{v}.mp4"; v += 1
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video"); ap.add_argument("--at", type=float); ap.add_argument("-o", "--out"); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--burn", help="another burn clip"); ap.add_argument("--sound", help="another sound")
    a = ap.parse_args()
    clip = a.burn or (BURN if os.path.isfile(BURN) else None)            # None: drawn below
    sound_file = a.sound or (WHIP if os.path.isfile(WHIP) else WHOOSH)
    lead, gain = (0.25, -2) if sound_file == WHOOSH else (0.0, 2)        # lead: how long before the burn the sound starts
    for f in (a.video, clip, sound_file):
        if f and not os.path.isfile(f): sys.exit(f"Missing file: {f}")
    if a.out and os.path.exists(a.out): sys.exit(f"{a.out} is already there; I never write over a file")
    v = probe(a.video, "v:0", "width,height,r_frame_rate")
    W, H = int(v["width"]), int(v["height"]); num, den = v["r_frame_rate"].split("/"); fps = int(num) / int(den)
    if a.at is not None:
        n, why = round(a.at * fps), "the moment you gave"
    else:
        t, why = hook_end(words(a.video))
        cut = nearest_cut(a.video, t, fps)
        n = cut if cut is not None else round(t * fps)
        why += ", on the cut of the picture" if cut is not None else ", no picture cut next to it"
    k = max(1, round(LENGTH * fps))
    if n < k: sys.exit("The moment is too close to the start of the video")
    start = (n - k) / fps
    if not probe(a.video, "a:0", "codec_name"): sys.exit("This video has no sound; I expected a talking video")
    hit_at = max(0.0, start - lead)
    if has_whip(a.video, sound_file, max(0.0, n / fps - lead)): sys.exit(f"This video already has the effect right before {n / fps:.2f} s. Nothing to do.")
    there = has_whip(a.video, sound_file, hit_at)
    print(f"Hook ends at {n / fps:.2f} s ({why}). Film burn from {start:.2f} to {n / fps:.2f} s, " + ("picture only: the sound is already there." if there else "with its sound."))
    if a.dry_run: return
    out = a.out or free_name(a.video)
    picture = (f"[0:v]setpts=PTS-STARTPTS[main];[1:v]fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,"
               f"setpts=PTS-STARTPTS+{start}/TB[burn];[main][burn]overlay=enable='between(n,{n - k},{n - 1})':eof_action=pass,format=yuv420p[v]")
    hit = f"[2:a]aresample=48000,volume={gain}dB,adelay={round(hit_at * 1000)}:all=1[hit]"
    sound = f";{hit};[0:a]aresample=48000[voice];[voice][hit]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.98:level=false[a]"
    filters, audio = (picture, ["-map", "0:a:0", "-c:a", "copy"]) if there else (picture + sound, ["-map", "[a]", "-c:a", "aac", "-b:a", "320k"])
    with tempfile.TemporaryDirectory() as d:
        if not clip:
            clip = os.path.join(d, "burn.mp4"); draw_burn(clip, k, fps, W, H)
        subprocess.run([tool("ffmpeg"), "-v", "error", "-n", "-i", a.video, "-i", clip, "-i", sound_file, "-filter_complex", filters,
                        "-map", "[v]", *audio, "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                        "-movflags", "+faststart", out], check=True)
    print("Saved:", out)


if __name__ == "__main__":
    main()
