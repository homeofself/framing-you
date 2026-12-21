"""The source is already cut by the user (jump cuts on a locked-off camera): find those picture cuts so layout changes
land on them. Hand gestures make big whole-frame differences, so the test is on the head, which a gesture rarely moves:
per frame YuNet finds the face (540x960); a cut = the face patch (eyes-to-chin box of frame k-1, same coordinates in
frame k) changes far more than its local level AND the face box itself jumps or the whole frame changes at once.
Writes cuts.json and ref/cuts.jpg (last frame before | first frame after, with the scores)."""
import json, os, subprocess, numpy as np, cv2, soundfile as sf
import config
from src import SRC, FPS
W, H = config.W // 2, config.H // 2          # detection at half resolution
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-vf", f"scale={W}:{H}:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                     capture_output=True, check=True).stdout
F = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
n = len(F)
det = cv2.FaceDetectorYN.create(os.path.join(config.ROOT, "models", "face_detection_yunet_2023mar.onnx"), "", (W, H), 0.6, 0.3, 5000)
box = np.zeros((n, 4), np.float32); ok = np.zeros(n, bool)
for k in range(n):
    _, f = det.detect(F[k])
    if f is not None and len(f):
        b = max(f, key=lambda r: r[2] * r[3]); box[k] = b[:4]; ok[k] = True
for k in range(1, n):                                  # hold the last box through misses
    if not ok[k]: box[k] = box[k - 1]
G = F.mean(3).astype(np.float32)
patch = np.zeros(n, np.float32); jump = np.zeros(n, np.float32); whole = np.zeros(n, np.float32)
for k in range(1, n):
    x, y, w, h = box[k - 1]
    x0, y0, x1, y1 = int(max(0, x + 0.1 * w)), int(max(0, y + 0.2 * h)), int(min(W, x + 0.9 * w)), int(min(H, y + 0.95 * h))
    patch[k] = np.abs(G[k, y0:y1, x0:x1] - G[k - 1, y0:y1, x0:x1]).mean() if x1 > x0 + 4 and y1 > y0 + 4 else 0
    c0, c1 = box[k - 1, :2] + box[k - 1, 2:] / 2, box[k, :2] + box[k, 2:] / 2
    jump[k] = np.hypot(*(c1 - c0)) + abs(box[k, 2] - box[k - 1, 2])
    whole[k] = np.abs(G[k, :int(H * 0.45)] - G[k - 1, :int(H * 0.45)]).mean()     # top half: head + room, rarely hands
def loc(a, k):
    lo, hi = max(1, k - 25), min(n, k + 26)
    return float(np.median(np.r_[a[lo:k], a[k + 1:hi]]))
cuts, info = [], []
for k in range(2, n - 1):
    lp, lj, lw = loc(patch, k), loc(jump, k), loc(whole, k)
    sp = patch[k] / max(lp, 0.8); sj = jump[k] / max(lj, 1.0); sw = whole[k] / max(lw, 0.5)
    peak = patch[k] >= patch[k - 1:k + 2].max()
    if peak and patch[k] > 6 and sp > 3.0 and (sj > 4.0 or sw > 3.0):
        cuts.append(k); info.append(dict(f=k, t=round(k / FPS, 2), patch=round(float(patch[k]), 1), sp=round(float(sp), 1),
                                         sj=round(float(sj), 1), sw=round(float(sw), 1)))
x_, sr = sf.read("clean48.wav", dtype="float32")
def rms(a, b):
    s = x_[max(0, int(a * sr)):max(1, int(b * sr))]
    return float(20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-9))
for c in info: c["a_before"], c["a_after"] = round(rms(c["t"] - 0.03, c["t"]), 1), round(rms(c["t"], c["t"] + 0.03), 1)
json.dump(dict(n=n, cuts=info, patch=[round(float(v), 2) for v in patch], jump=[round(float(v), 2) for v in jump]),
          open("cuts.json", "w"), indent=0)
for c in info: print(c)
print("frames", n, "cuts", len(cuts), "face misses", int((~ok).sum()))
os.makedirs("ref", exist_ok=True)
TW, TH = config.W // 6, config.H // 6
tiles = []
for c in info:
    k = c["f"]; a, b = cv2.resize(F[k - 1], (TW, TH)), cv2.resize(F[k], (TW, TH))
    cv2.putText(a, f"{(k - 1) / FPS:.2f}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)
    cv2.putText(b, f"{k / FPS:.2f} p{c['sp']} j{c['sj']} w{c['sw']}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 255, 0), 1)
    tiles.append(np.hstack([a, b, np.zeros((TH, 8, 3), np.uint8)]))
if tiles:
    rows = [np.hstack(tiles[i:i + 5] + [np.zeros_like(tiles[0])] * (5 - len(tiles[i:i + 5]))) for i in range(0, len(tiles), 5)]
    cv2.imwrite("ref/cuts.jpg", np.vstack(rows))
