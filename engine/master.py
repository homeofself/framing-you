"""Master: sum the four stems unchanged, one master trim to master.lufs (baseline -14 LUFS) integrated, then a transparent lookahead
true-peak limiter (4x oversampled detection, 5 ms lookahead, 120 ms release) that only acts where the
true peak would exceed -1 dBTP. Writes work/master.wav and prints ebur128 numbers for every stem and the master."""
import os
import numpy as np, soundfile as sf, pyloudnorm as pyln, subprocess, re, json
from scipy.signal import resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d

import config
TARGET = float(config.S("master.lufs"))
SR = 48000
stems = {k: sf.read(f"../stems/{k}.wav", dtype="float64")[0] for k in ["voice", "sfx", "riser", "music"]}
n = min(len(v) for v in stems.values())
mix = sum(v[:n] for v in stems.values())
meter = pyln.Meter(SR)
L0 = meter.integrated_loudness(mix)
base = mix.copy()

def limit(mix, rel_ms=40.0):
    CEIL = 10 ** (-float(os.environ.get("CEIL_DB", str(config.S("master.ceiling_db")))) / 20)   # a hair under -1 dBTP (fear_ro: set so the AAC file stays under -1)
    up = resample_poly(mix, 4, 1, axis=0)
    tp = np.abs(up).max(axis=1)
    tp = tp[: (len(tp) // 4) * 4].reshape(-1, 4).max(axis=1)
    tp = np.pad(tp, (0, n - len(tp)), mode="edge")
    need = np.minimum(1.0, CEIL / np.maximum(tp, 1e-9))
    look = int(0.003 * SR)
    gmin = minimum_filter1d(need, size=2 * look + 1, origin=0)
    # shift so the minimum is reached `look` samples before the peak, then smooth the attack
    gmin = np.concatenate([gmin[look:], np.ones(look)])
    gmin = minimum_filter1d(gmin, size=look, origin=-(look // 2))
    att = uniform_filter1d(gmin, size=look)
    g = np.minimum(att, gmin)
    # release: one-pole, never above the attack curve
    rel = np.exp(-1.0 / (rel_ms / 1000 * SR))
    out_g = np.empty_like(g); cur = 1.0
    for i in range(len(g)):
        cur = g[i] if g[i] < cur else rel * cur + (1 - rel) * g[i]
        out_g[i] = cur
    return mix * out_g[:, None], out_g

trim = TARGET - L0
for it in range(4):
    limited, out_g = limit(base * 10 ** (trim / 20))
    Lf = meter.integrated_loudness(limited)
    if abs(Lf - TARGET) < 0.03: break
    trim += (TARGET - Lf)

gr = 20 * np.log10(out_g.min())
sf.write("master.wav", limited.astype(np.float32), SR, subtype="FLOAT")

def ebu(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    s = r.stderr[r.stderr.rfind("Summary:"):]
    I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1))
    P = re.search(r"Peak:\s+(-?[\d.inf]+) dBFS", s).group(1)
    return I, P
res = {}
for k in ["voice", "sfx", "riser", "music"]:
    res[k] = ebu(f"../stems/{k}.wav")
res["master"] = ebu("master.wav")
print(f"pre-trim sum LUFS {L0:.2f}, master trim {trim:+.2f} dB, limiter max GR {gr:.2f} dB, "
      f"samples with GR>0.5 dB {(out_g < 10**(-0.5/20)).mean() * 100:.2f}%, GR>0.1 dB {(out_g < 10**(-0.1/20)).mean() * 100:.2f}%")
for k, (I, P) in res.items():
    print(f"{k:7s} I {I:7.1f} LUFS   true peak {P} dBTP")
json.dump(dict(pre=L0, trim=trim, gr=gr, res=res), open("loudness.json", "w"), indent=1)
