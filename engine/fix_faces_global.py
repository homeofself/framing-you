"""faces.json clean-up across the whole video (found on a client video, 4 Nov): the white pillow on the chair at his right was detected as
his face for whole shots (x ~840), so the local clean-up could not see it. A box whose centre is > 170 px from the median
centre of the whole video, or whose height is off by > 35 %, is replaced by the nearest good box in time (the camera is static)."""
import json, numpy as np
from timeline import RUNS
F = json.load(open("faces.json"))
seq = [(r["id"], i) for r in RUNS for i in range(len(F[r["id"]]))]
B = np.array([F[rid][i][:4] for rid, i in seq], np.float32); c = B[:, :2] + B[:, 2:] / 2
mc = np.median(c, 0); mh = np.median(B[:, 3])
bad = (np.hypot(*(c - mc).T) > 170) | (np.abs(B[:, 3] / mh - 1) > 0.35)
good = np.where(~bad)[0]
for j in np.where(bad)[0]:
    g = good[np.argmin(np.abs(good - j))]; rid, i = seq[j]; gr, gi = seq[g]; F[rid][i] = list(F[gr][gi])
json.dump(F, open("faces.json", "w")); print("faces fixed (global):", int(bad.sum()), "of", len(seq), "median centre", mc.astype(int), "h", int(mh))
