"""Face box per output frame straight from the source (YuNet at 540x960, full-res coordinates) -> faces.json in the format
captions.py / refine_matte.py read ({RID: [[x, y, w, h, 10 landmark coords, score], ...]}). insta needs no matte: nothing
is placed behind the speaker and nothing is blurred."""
import json, os, subprocess, numpy as np, cv2
import config
import timeline as TL
from src import SRC
det = cv2.FaceDetectorYN.create(os.path.join(config.ROOT, "models", "face_detection_yunet_2023mar.onnx"), "", (config.W // 2, config.H // 2), 0.6, 0.3, 5000)
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-vf", f"scale={config.W // 2}:{config.H // 2}:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
Fr = np.frombuffer(raw, np.uint8).reshape(-1, config.H // 2, config.W // 2, 3)
out = {}
for r in TL.RUNS:
    boxes, last = [], None
    for k in range(r["f0"], r["f1"]):
        _, f = det.detect(Fr[TL.src_frame(k)])
        if f is not None and len(f):
            b = max(f, key=lambda q: q[2] * q[3]); last = [float(v) * 2 for v in b[:14]] + [float(b[14])]
        boxes.append(last)
    first = next((b for b in boxes if b), None); out[r["id"]] = [b or first for b in boxes]
# shots with no face at all (a screen recording, a graphic on its own): the video's usual face box, so the caption line and
# every step after this one still have a position; faceless.json lists them
found = [b for v in out.values() for b in v if b]
if not found: raise SystemExit("no face found anywhere in the video")
med = [float(x) for x in np.median(np.array(found), 0)]
faceless = [rid for rid, v in out.items() if not v[0]]
for rid in faceless: out[rid] = [med] * len(out[rid])
json.dump(faceless, open("faceless.json", "w"))
if faceless: print("shots without a face:", ", ".join(faceless))
json.dump(out, open("faces.json", "w")); print("faces", sum(len(v) for v in out.values()))
