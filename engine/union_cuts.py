"""Final cut list: candidates from the face test (cuts.json) plus whole-frame spikes, kept when the top half of the
frame (head + room) changes at once (not a hand passing) and at least one side of the join is quiet (< -25 dB, the
user cuts on pauses). Writes cuts_final.json and ref/cuts_final.jpg for the visual check."""
import json, subprocess, numpy as np, cv2, soundfile as sf
from src import SRC, FPS
import config
TW, TH = config.W // 6, config.H // 6; TOPR = int(TH * 0.45)   # thumbnails; the top 45 % = head + room
C = json.load(open("cuts.json")); n = C["n"]
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-vf", f"scale={TW}:{TH}:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                     capture_output=True, check=True).stdout
B = np.frombuffer(raw, np.uint8).reshape(-1, TH, TW, 3); G = B.mean(3).astype(np.float32)
top = np.zeros(n, np.float32); top[1:] = np.abs(G[1:, :TOPR] - G[:-1, :TOPR]).mean((1, 2))
whole = np.zeros(n, np.float32); whole[1:] = np.abs(G[1:] - G[:-1]).mean((1, 2))
x, sr = sf.read("clean48.wav", dtype="float32")
def rms(a, b):
    s = x[max(0, int(a * sr)):max(1, int(b * sr))]; return float(20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-9))
def loc(a, k):
    lo, hi = max(1, k - 25), min(n, k + 26); return float(np.median(np.r_[a[lo:k], a[k + 1:hi]]))
cand = {c["f"] for c in C["cuts"]} | {k for k in range(2, n - 1) if whole[k] > max(4, 3 * loc(whole, k)) and whole[k] >= whole[k - 1:k + 2].max()}
out = []
for k in sorted(cand):
    st = float(top[k] / max(loc(top, k), 0.4)); ab, aa = rms(k / FPS - 0.04, k / FPS), rms(k / FPS, k / FPS + 0.04)
    keep = st > 2.5 and top[k] > 2.5 and min(ab, aa) < -25
    out.append(dict(f=k, t=round(k / FPS, 2), st=round(st, 1), top=round(float(top[k]), 1), a=(round(ab, 1), round(aa, 1)), keep=bool(keep)))
# merge candidates closer than 3 frames (keep the strongest)
fin = []
for c in [o for o in out if o["keep"]]:
    if fin and c["f"] - fin[-1]["f"] < 3:
        if c["st"] > fin[-1]["st"]: fin[-1] = c
    else: fin.append(c)
json.dump(dict(n=n, cuts=[c["t"] for c in fin], detail=out), open("cuts_final.json", "w"), indent=0)
print("kept:", [c["t"] for c in fin]); print("dropped:", [(o["t"], o["st"], o["a"]) for o in out if not o["keep"]])
tiles = []
for c in fin:
    k = c["f"]; a, b = B[k - 1].copy(), B[k].copy()
    cv2.putText(a, f"{(k - 1) / FPS:.2f}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)
    cv2.putText(b, f"{k / FPS:.2f} s{c['st']}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1)
    tiles.append(np.hstack([a, b, np.zeros((TH, 8, 3), np.uint8)]))
rows = [] if not tiles else [np.hstack(tiles[i:i + 6] + [np.zeros_like(tiles[0])] * (6 - len(tiles[i:i + 6]))) for i in range(0, len(tiles), 6)]
if rows: cv2.imwrite("ref/cuts_final.jpg", np.vstack(rows))
