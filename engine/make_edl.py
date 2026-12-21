"""The source is already cut by the user, so nothing is cut again: output = source, frame for frame. The EDL lists the
user's shots (between the detected picture cuts in cuts_final.json) as segments with S = T = P, so layout changes can
land on those cuts. Writes edl.json, voice_raw.wav (48 kHz mono float, the source audio untouched), voice_raw16.wav,
words_final.json (= the source alignment, the time base is identical)."""
import json, numpy as np, soundfile as sf
from scipy.signal import resample_poly
FPS = 25
C = json.load(open("cuts_final.json")); N = C["n"]; END = round(N / FPS, 2)
P = [0.0] + [round(round(t * FPS) / FPS, 2) for t in C["cuts"]] + [END]
x, sr = sf.read("clean48.wav", dtype="float32"); L = int(round(END * sr))
x = np.pad(x, (0, max(0, L - len(x))))[:L]
segs = []
for i, (a, b) in enumerate(zip(P[:-1], P[1:])):
    segs.append(dict(line=f"C{i + 1}", part=0, text="", on=a, end=b, hard_lo=a, hard_hi=b, clamped=False, A=a, S=a, T=a, P=a,
                     pre=0.0, delta=0.0, tail=0.0, join_quiet=0.0, P_end=b, dur_out=round(b - a, 2)))
json.dump(dict(fps=FPS, END=END, N=N, segments=segs, note="already cut by the user: identity EDL, one segment per shot"),
          open("edl.json", "w"), ensure_ascii=False, indent=0)
sf.write("voice_raw.wav", x, sr, subtype="FLOAT")
sf.write("voice_raw16.wav", resample_poly(x, 1, 3).astype(np.float32), 16000, subtype="FLOAT")
W = json.load(open("words_src.json"))
json.dump([dict(line=w["take"], w=w["w"], s=w["s"], e=w["e"], c=w["c"]) for w in W], open("words_final.json", "w"), ensure_ascii=False, indent=0)
print("END", END, "N", N, "shots", len(segs), "words", len(W))
