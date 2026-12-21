"""QA on the exported files: probe, cadence/duplicates, join pairs, contact + safe-zone sheets, colours, audio events,
voice joins, loudness."""
import os, json, subprocess, re, numpy as np, cv2, soundfile as sf
from timeline import RUNS, SEGS, N, FPS, f
import config
NAME = config.NAME; FINALS = config.OUT
FILES = [f"{NAME}_final.mp4", f"{NAME}_final_no-captions.mp4"]; QA = "qa"; os.makedirs(QA, exist_ok=True)
def probe(p):
    return subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,profile,width,height,pix_fmt,r_frame_rate,nb_frames,color_range,color_space,color_primaries,color_transfer,sample_rate,channels,bit_rate:format=duration",
                           "-of", "compact=p=0", p], capture_output=True, text=True).stdout.strip()
TW, TH = config.W // 4, config.H // 4
def frames(p, w=TW, h=TH):
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-i", p, "-vf", f"scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    fs = w * h * 3
    while True:
        b = pr.stdout.read(fs)
        if len(b) < fs: break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
for nm in FILES: print(nm, "\n ", probe(os.path.join(FINALS, nm)).replace("\n", "\n  "))
allf = list(frames(os.path.join(FINALS, FILES[0]))); print("decoded frames", len(allf), "expected", N)
dups = [k for k in range(1, len(allf)) if np.abs(allf[k].astype(int) - allf[k - 1].astype(int)).mean() < 0.15]
print("near-identical consecutive frames:", dups[:20], "count", len(dups))
def sheet(step, path, safe=False, cols=10 if config.PORTRAIT else 6):
    tiles = []
    for k in range(0, len(allf), step):
        t = allf[k].copy(); sc = TW / config.W
        if safe and config.PORTRAIT:
            cv2.rectangle(t, (int(110 * sc), int(250 * sc)), (int(970 * sc), int(1250 * sc)), (0, 255, 0), 1)
            cv2.rectangle(t, (int(870 * sc), int(950 * sc)), (TW - 1, int(1600 * sc)), (255, 0, 0), 1)
        elif safe:                                     # 16:9: title-safe 5 % inside every edge
            cv2.rectangle(t, (int(0.05 * TW), int(0.05 * TH)), (int(0.95 * TW), int(0.95 * TH)), (0, 255, 0), 1)
        cv2.putText(t, str(k), (6, 22), 0, 0.6, (255, 0, 0), 2); tiles.append(t)
    for s in range(0, len(tiles), cols * 4):
        g = tiles[s:s + cols * 4]
        while len(g) % cols: g.append(np.zeros_like(tiles[0]))
        cv2.imwrite(path.format(s // (cols * 4)), cv2.cvtColor(np.vstack([np.hstack(g[i:i + cols]) for i in range(0, len(g), cols)]), cv2.COLOR_RGB2BGR))
sheet(6, f"{QA}/contact_{{:02d}}.jpg"); sheet(8, f"{QA}/safezone_{{:02d}}.jpg", safe=True)
cuts = sorted(set(f(s["P"]) for s in SEGS[1:])); pairs = []
for c in cuts:
    a, b = allf[c - 1].copy(), allf[c].copy()
    cv2.putText(a, str(c - 1), (6, 22), 0, 0.6, (255, 0, 0), 2); cv2.putText(b, str(c), (6, 22), 0, 0.6, (255, 0, 0), 2)
    pairs.append(np.hstack([a, b, np.full((TH, 10, 3), 255, np.uint8)]))
if pairs:                                       # a video of a single shot has no joins to show
    while len(pairs) % 4: pairs.append(np.zeros_like(pairs[0]))
    cv2.imwrite(f"{QA}/joins.jpg", cv2.cvtColor(np.vstack([np.hstack(pairs[i:i + 4]) for i in range(0, len(pairs), 4)]), cv2.COLOR_RGB2BGR))
print("picture cuts checked", len(cuts))
print(f"frame0->1 diff {np.abs(allf[0].astype(int) - allf[1].astype(int)).mean():.2f}, frame1->2 {np.abs(allf[1].astype(int) - allf[2].astype(int)).mean():.2f}")
print("pure #FFFF00 pixels (sampled):", sum(int(((im[..., 0] > 250) & (im[..., 1] > 250) & (im[..., 2] < 10)).sum()) for im in allf[::10]))
sfx, sr = sf.read("../stems/sfx.wav"); m = np.abs(sfx).mean(1); n = int(0.005 * sr); kk = len(m) // n
env = np.sqrt((m[:kk * n].reshape(kk, n) ** 2).mean(1))
for e in json.load(open("sfx_events.json")):
    i0 = int(max(0, e["t"] - 0.3) / 0.005); i1 = int((e["t"] + 0.6) / 0.005)
    on = i0 + int(np.argmax(env[i0:i1] > env[i0:i1].max() * 0.1)); pk = i0 + int(np.argmax(env[i0:i1]))
    print(f"  sfx {e['type']:6s} event {e['t']:6.2f} onset {on * 0.005:6.3f} peak {pk * 0.005:6.3f}  ({e['note']})")
rz, _ = sf.read("../stems/riser.wav"); rm = np.abs(rz).mean(1)
print("riser:", "none (raw edit)" if not (rm > 1e-3).any() else round(np.where(rm > 1e-3)[0][-1] / sr, 3))
v, sr = sf.read("voice_raw.wav"); n = int(0.01 * sr); mm = len(v) // n
R = 20 * np.log10(np.sqrt(np.mean(v[:mm * n].reshape(mm, n) ** 2, 1)) + 1e-12)
joins = []
for s in SEGS[1:]:
    i = int(s["T"] / 0.01); a = i
    while a > 0 and R[a - 1] < -32: a -= 1
    b = i
    while b < mm and R[b] < -32: b += 1
    joins.append((b - a) * 10)
print("join quiet (ms):", joins, "max", max(joins, default=0))
for nm in FILES:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", os.path.join(FINALS, nm), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    s = r.stderr[r.stderr.rfind("Summary:"):]
    print(nm, "I", re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1), "LUFS, TP", re.search(r"Peak:\s+(-?[\d.]+) dBFS", s).group(1), "dBTP")
