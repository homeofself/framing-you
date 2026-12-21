"""faces.json clean-up: a hand or a second detection can replace the face for a few frames (V2 R9: a hand at y ~1400).
Per run, a box whose centre is > 160 px from the median of its +-7 frame neighbourhood is replaced by the nearest good box."""
import json, numpy as np
F = json.load(open("faces.json")); fixed = 0
for rid, boxes in F.items():
    B = np.array([b[:4] for b in boxes], np.float32); c = B[:, :2] + B[:, 2:] / 2; n = len(B)
    bad = np.zeros(n, bool)
    for i in range(n):
        lo, hi = max(0, i - 7), min(n, i + 8); m = np.median(c[lo:hi], 0)
        bad[i] = np.hypot(*(c[i] - m)) > 160
    good = np.where(~bad)[0]
    for i in np.where(bad)[0]:
        j = good[np.argmin(np.abs(good - i))]; boxes[i] = list(boxes[j]); fixed += 1
json.dump(F, open("faces.json", "w")); print("faces fixed:", fixed)
