"""check sheet: the finished frame (compose --preview, with captions) at given output frames, safe zone drawn
usage: prev_sheet.py out.jpg k1 k2 ...   (or 'runs' = middle + late frame of every run)"""
import sys, subprocess, numpy as np, cv2
import timeline as TL
out = sys.argv[1]; ks = sys.argv[2:]
if ks == ["runs"]:
    ks = [k for r in TL.RUNS for k in (r["f0"] + int((r["f1"] - r["f0"]) * 0.45), r["f1"] - 6)]
ks = [int(k) for k in ks]
tiles = []
for k in ks:
    subprocess.run([sys.executable, "compose.py", "--preview", "--frames", f"{k}:{k + 1}"], capture_output=True, check=True)
    im = cv2.imread(f"preview/{k:04d}.png", cv2.IMREAD_UNCHANGED); im = (im / 257).astype(np.uint8)
    cv2.rectangle(im, (110, 250), (970, 1250), (0, 0, 255), 3)
    r = TL.run_at(k); cv2.putText(im, f"{r['id']} {k / 25:.2f}", (16, 70), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0, 255, 255), 4)
    tiles.append(cv2.resize(im, (360, 640), interpolation=cv2.INTER_AREA))
cols = 6
rows = [np.hstack(tiles[i:i + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[i:i + cols]))) for i in range(0, len(tiles), cols)]
cv2.imwrite(out, np.vstack(rows)); print(out, len(tiles))
