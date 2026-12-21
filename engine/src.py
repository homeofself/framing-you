"""Source frame readers (the creator's video, 1080x1920 25p, already cut and graded -> no colour change).
16-bit through ffmpeg, float32 out.
cam   : the frame as is (1080x1920)
split : footage x SPLIT_S centred horizontally, shifted down by Y_OFF (rows above black): the face sits in the bottom
        half (card from y 940) and the hair pops a little above the card edge"""
import subprocess, numpy as np, os
import config
SRC = config.SOURCE
W, H = config.W, config.H
FPS = 25
SPLIT_S = 1.10
SW, SH = 1188, 2112
SPLIT_X = -54        # face centre on the canvas centre
Y_OFF = 260          # face in the bottom half, the hair pops above the card edge (y 940)
FLIP = False

def _vf(mode):
    base = "format=rgb48le"
    if mode == "cam":
        return base
    if mode == "split":
        if Y_OFF >= 0:
            ch = H - Y_OFF
            return (f"scale={SW}:{SH}:flags=lanczos+accurate_rnd+full_chroma_int,crop={W}:{ch}:{-SPLIT_X}:0,"
                    f"pad={W}:{H}:0:{Y_OFF}:black,{base}")
        return f"scale={SW}:{SH}:flags=lanczos+accurate_rnd+full_chroma_int,crop={W}:{H}:{-SPLIT_X}:{-Y_OFF},{base}"
    raise ValueError(mode)

def read_frames(f0, count, mode="cam"):
    t = f0 / FPS - 0.004
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.4f}", "-i", SRC, "-frames:v", str(count),
           "-vf", _vf(mode), "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=W * H * 6 * 2)
    fs = W * H * 6
    for i in range(count):
        buf = p.stdout.read(fs)
        if len(buf) < fs:
            raise RuntimeError(f"short read at {f0 + i}")
        fr = np.frombuffer(buf, np.uint16).reshape(H, W, 3).astype(np.float32) / 65535.0
        yield np.ascontiguousarray(fr[:, ::-1]) if FLIP else fr
    p.stdout.close(); p.wait()

def ranges_from_frames(frames):
    out = []
    for fr in frames:
        if out and fr == out[-1][0] + out[-1][1]:
            out[-1][1] += 1
        else:
            out.append([fr, 1])
    return out
