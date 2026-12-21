"""The starter pop sounds of the onboarding (step C16), synthesised (no licence questions): profiles/_template/sfx/pop_{a,b,c}.wav, 48 kHz stereo.
  a  soft pop     a short downward blip with a tiny click (the engine's built-in pop)
  b  bubble       a rounder, higher pop, like a bubble
  c  wood tick    a dry, short knock
usage: .venv/bin/python setup/make_sounds.py"""
import os
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt

SR = 48000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "profiles", "_template", "sfx")


def fade(x, ms=4):
    n = int(SR * ms / 1000); x[-n:] *= np.linspace(1, 0, n); return x


def soft_pop():
    n = int(0.12 * SR); t = np.arange(n) / SR; f = 900 * np.exp(-t / 0.03) + 260
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.035) + 0.15 * np.random.default_rng(7).standard_normal(n) * np.exp(-t / 0.004)
    return x


def bubble():
    n = int(0.10 * SR); t = np.arange(n) / SR; f = 520 + 1300 * (1 - np.exp(-t / 0.018))      # rising, like a bubble closing
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.028) * np.minimum(1, t / 0.002)
    return x


def wood():
    n = int(0.08 * SR); t = np.arange(n) / SR; rng = np.random.default_rng(3)
    body = sum(a * np.sin(2 * np.pi * fr * t) * np.exp(-t / d) for fr, a, d in ((820, 1.0, 0.018), (1730, 0.5, 0.010), (3100, 0.25, 0.006)))
    click = sosfilt(butter(2, [2000, 6000], "band", fs=SR, output="sos"), rng.standard_normal(n)) * np.exp(-t / 0.002) * 0.6
    return body + click


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (("pop_a", soft_pop), ("pop_b", bubble), ("pop_c", wood)):
        x = fade(fn()); x = x / np.abs(x).max() * 0.7; sf.write(os.path.join(OUT, name + ".wav"), np.stack([x, x], 1).astype(np.float32), SR, subtype="PCM_16")
        print("wrote", name + ".wav")
