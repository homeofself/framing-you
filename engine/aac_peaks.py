"""AAC-aware peak touch-up of master.wav: the AAC encode can overshoot the -1 dBTP master on a hard plosive (fear_ro: the
"p" of "spune-mi" at 31.92 s, +0.6 dB). Encode, find the decoded true peak, and if it is above -1.05 dBTP dip the master
by the excess over +-25 ms there (10 ms ramps), up to 8 times. Only those few spots change; loudness is unaffected."""
import subprocess, numpy as np, soundfile as sf
from scipy.signal import resample_poly
SR = 48000
m, _ = sf.read("master.wav", dtype="float64")
for it in range(8):
    sf.write("_m.wav", m.astype(np.float32), SR, subtype="FLOAT")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "_m.wav", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2", "_m.m4a"], check=True)
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", "_m.m4a", "-f", "f32le", "-ac", "2", "-ar", "48000", "-"], capture_output=True).stdout, np.float32).reshape(-1, 2)
    up = np.abs(resample_poly(a, 4, 1, axis=0)).max(1); tp = 20 * np.log10(up.max()); i = int(np.argmax(up) / 4) - 1024   # AAC priming delay
    print(f"pass {it}: AAC true peak {tp:.2f} dBTP at {i / SR:.3f} s")
    if tp <= -1.05: break
    g = 10 ** (-(tp + 1.1) / 20); w = int(0.025 * SR); r = int(0.010 * SR)
    env = np.ones(len(m)); a0, a1 = max(0, i - w), min(len(m), i + w)
    env[a0:a1] = g; env[max(0, a0 - r):a0] = np.linspace(1, g, a0 - max(0, a0 - r)); env[a1:a1 + r] = np.linspace(g, 1, len(env[a1:a1 + r]))
    m *= env[:, None]
sf.write("master.wav", m.astype(np.float32), SR, subtype="FLOAT")
