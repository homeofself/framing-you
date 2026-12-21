"""Music bed: the profile's track (music.file in the creator's music folder, or project.yaml `music`), from music.start, one quiet
level (music.lufs; the voice is left at its original level); the leveller only pulls down the track's own swells; 5 ms declick,
music.fade_out s fade at the end."""
import json, os, numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy.signal import resample_poly
from scipy.ndimage import uniform_filter1d
import config
TARGET = float(config.S("music.lufs")); START = float(config.PROJ.get("music_start", config.S("music.start")))
if not (config.PROJ.get("music") or config.S("music.file", "")):              # no track in the profile: a silent music stem
    E = json.load(open("edl.json")); sf.write("../stems/music.wav", np.zeros((int(round(E["END"] * 48000)), 2), np.float32), 48000, subtype="FLOAT")
    print("music: none (the profile has no track)"); raise SystemExit
SRC = config.music_path()
E = json.load(open("edl.json")); END = E["END"]; SR = 48000
x, sr = sf.read(SRC, dtype="float64", always_2d=True)
y = x if sr == SR else resample_poly(x, SR // np.gcd(SR, sr), sr // np.gcd(SR, sr), axis=0)
N = int(round(END * SR)); a = int(round(START * SR)); m = y[a:a + N].copy(); assert len(m) == N
meter = pyln.Meter(SR); hop = int(0.1 * SR); win = int(3.0 * SR); ts, Ls = [], []
for i in range(0, N, hop):
    seg = m[max(0, i - win // 2):min(N, i + win // 2)]
    try: L = meter.integrated_loudness(seg)
    except Exception: L = -70.0
    ts.append(i); Ls.append(L if np.isfinite(L) else -70.0)
Ls = np.array(Ls); ref = float(np.median(Ls[Ls > -60]))
g_db = np.minimum(0.0, ref + 1.0 - Ls); g_db = uniform_filter1d(uniform_filter1d(g_db, 15), 15)
m *= (10 ** (np.interp(np.arange(N), ts, g_db) / 20))[:, None]
d = int(0.005 * SR); m[:d] *= np.linspace(0, 1, d)[:, None]
fo = int(float(config.S("music.fade_out")) * SR); m[-fo:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo)))[:, None]
L = meter.integrated_loudness(m); m *= 10 ** ((TARGET - L) / 20)
sf.write("../stems/music.wav", m.astype(np.float32), SR, subtype="FLOAT")
print("music:", os.path.basename(SRC), "| leveller max cut", round(float(g_db.min()), 1), "dB; loudness", round(L, 2), "->", TARGET, "LUFS; peak dBFS", round(20 * np.log10(np.abs(m).max() + 1e-12), 2))
