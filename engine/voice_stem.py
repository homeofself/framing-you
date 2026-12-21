"""stems/voice.wav: the user's own audio, untouched (no gain, no filter), as stereo float. The XML plays it at its original level."""
import numpy as np, soundfile as sf
x, sr = sf.read("voice_raw.wav", dtype="float32")
sf.write("../stems/voice.wav", np.stack([x, x], 1), sr, subtype="FLOAT")
print("voice: untouched, peak dBFS", round(20 * np.log10(np.abs(x).max()), 2), "len", len(x) / sr)
