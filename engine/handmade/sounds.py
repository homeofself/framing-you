"""Physical sounds of the handmade look, synthesised from filtered noise and short resonances (48 kHz). They are stand-ins: Framing You
records real ones (docs/RECORDING_CHECKLIST.md) that replace these files one by one, under the same names.

    python setup/make_handmade_sounds.py          # writes profiles/_template/sfx/handmade/<name>.wav

Each generator takes a numpy Generator, so a creator's seed gives their own take of every sound."""
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000


def _t(sec): return np.arange(int(sec * SR)) / SR
def _bp(x, lo, hi, order=2): return sosfilt(butter(order, [lo, hi], "band", fs=SR, output="sos"), x)
def _hp(x, f, order=2): return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)
def _lp(x, f, order=2): return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)
def _env(n, a, d, sus=1.0):
    """attack a s, release d s, in between `sus`"""
    e = np.full(n, sus, float); na, nd = max(1, int(a * SR)), max(1, int(d * SR))
    e[:na] = np.linspace(0, sus, na); e[-nd:] *= np.linspace(1, 0, nd) ** 1.5; return e


def _clicks(n, r, rate, lo=1500, hi=9000, dens=None, width=0.0012):
    """a crackle: short bandpassed bursts at random times (rate per second, or a density curve)"""
    out = np.zeros(n); k = int(width * SR)
    times = np.sort(r.random(int(rate * n / SR)) * n).astype(int) if dens is None else np.flatnonzero(r.random(n) < dens * rate / SR)
    for t in times:
        m = min(k, n - t)
        if m > 4: out[t:t + m] += r.standard_normal(m) * np.exp(-np.arange(m) / (k / 4)) * r.uniform(0.3, 1.0)
    return _bp(out, lo, hi)


def paper_crumple(r):
    n = int(r.uniform(0.9, 1.3) * SR); bursts = np.zeros(n)
    for _ in range(int(r.integers(5, 9))):                                     # the hand squeezes in a few pushes
        c = int(r.uniform(0, 0.85) * n); w = int(r.uniform(0.06, 0.18) * SR); g = np.zeros(n); g[c:c + w] = np.hanning(w)[:len(g[c:c + w])]
        bursts += g * r.uniform(0.5, 1.0)
    x = _clicks(n, r, 900, 900, 9000, dens=bursts) + 0.25 * _bp(r.standard_normal(n), 2000, 7000) * bursts
    return x


def paper_slide(r):
    n = int(r.uniform(0.5, 0.75) * SR); t = np.arange(n) / SR
    fric = 1 + 0.35 * np.sin(2 * np.pi * r.uniform(18, 30) * t) * r.uniform(0.4, 1)
    return _bp(r.standard_normal(n), 900, 6500) * np.hanning(n) ** 0.8 * fric + 0.2 * _clicks(n, r, 60)


def paper_tear(r):
    n = int(r.uniform(0.45, 0.8) * SR); t = np.arange(n) / SR; ramp = np.clip(t / (n / SR) * 1.4, 0, 1)
    x = _clicks(n, r, 2600, 1200, 10000, dens=0.3 + ramp) + 0.45 * _bp(r.standard_normal(n), 1800, 8000) * ramp
    return x * _env(n, 0.03, 0.06)


def page_flip(r):
    n = int(0.42 * SR); t = np.arange(n) / SR; sw = np.exp(-((t - 0.17) / 0.08) ** 2)
    x = _bp(r.standard_normal(n), 400, 3500) * sw + 0.6 * _clicks(n, r, 30, 1500, 7000) * sw
    snap = int(0.27 * SR); x[snap:snap + 600] += _bp(r.standard_normal(600), 800, 5000) * np.exp(-np.arange(600) / 120) * 1.4
    return x


def paper_tap(r):
    n = int(0.16 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * r.uniform(150, 190) * t) * np.exp(-t / 0.025) * 0.8 + _bp(r.standard_normal(n), 1500, 6000) * np.exp(-t / 0.012) * 0.5


def pen_tap(r):
    n = int(0.08 * SR); t = np.arange(n) / SR
    body = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((r.uniform(2200, 2800), 1, 0.006), (r.uniform(4800, 5600), 0.5, 0.003)))
    return body + _hp(r.standard_normal(n), 3000) * np.exp(-t / 0.0015) * 0.7


def click(r):
    """a small dry click, down and up, for a picture that comes in"""
    n = int(0.09 * SR); t = np.arange(n) / SR; f = r.uniform(1500, 1900); x = np.zeros(n)
    for at, a in ((0.0, 1.0), (r.uniform(0.032, 0.042), 0.45)):
        i = int(at * SR); u = t[:n - i]; x[i:] += a * (np.sin(2 * np.pi * f * u) * np.exp(-u / 0.0035) + 0.5 * np.sin(2 * np.pi * 420 * u) * np.exp(-u / 0.008) + 0.5 * _bp(r.standard_normal(n - i), 2000, 7000) * np.exp(-u / 0.002))
    return x


def pen_line(r, sec=None):
    n = int((sec or r.uniform(0.35, 0.6)) * SR); t = np.arange(n) / SR
    grain = 1 + 0.5 * _lp(r.standard_normal(n), 60) * 6                        # the nib catching on paper fibres
    return _bp(r.standard_normal(n), 2500, 11000) * np.clip(grain, 0.2, 2) * _env(n, 0.02, 0.05) * 0.8


def pen_scribble(r):
    x = pen_line(r, r.uniform(0.8, 1.2)); t = np.arange(len(x)) / SR; f = r.uniform(5, 8)
    return x * (0.25 + np.abs(np.sin(np.pi * f * t + r.uniform(0, 1))) ** 1.5)


def marker_line(r):
    n = int(r.uniform(0.4, 0.7) * SR); t = np.arange(n) / SR
    f0 = r.uniform(1900, 2700); vib = f0 * (1 + 0.04 * np.sin(2 * np.pi * r.uniform(9, 14) * t))
    gate = np.clip(_lp(r.standard_normal(n), 25) * 30, 0, 1)                   # the squeak comes and goes
    squeak = np.sin(2 * np.pi * np.cumsum(vib) / SR) * gate * 0.35
    felt = _bp(r.standard_normal(n), 800, 5000) * 0.6
    return (felt + squeak) * _env(n, 0.02, 0.06)


def marker_cap_off(r):
    n = int(0.14 * SR); t = np.arange(n) / SR; f = 700 * np.exp(-t / 0.02) + 260
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.03) * 0.8 + _hp(r.standard_normal(n), 2500) * np.exp(-t / 0.002) * 0.4


def marker_cap_on(r):
    n = int(0.10 * SR); t = np.arange(n) / SR
    return (sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((r.uniform(1300, 1700), 1, 0.01), (r.uniform(3200, 3800), 0.6, 0.005)))
            + _hp(r.standard_normal(n), 3000) * np.exp(-t / 0.0012))


def tape_rip(r):
    n = int(r.uniform(0.45, 0.7) * SR); t = np.arange(n) / SR
    x = _clicks(n, r, 5000, 600, 9000, dens=np.ones(n), width=0.0008) + 0.35 * _bp(r.standard_normal(n), 300, 2500)
    return x * _env(n, 0.04, 0.08) * (0.7 + 0.3 * np.sin(2 * np.pi * r.uniform(3, 6) * t))


def tape_stick(r):
    n = int(0.22 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 120 * t) * np.exp(-t / 0.03) * 0.6 + _clicks(n, r, 600, 1000, 8000) * np.exp(-t / 0.06)


def paper_whoosh(r):
    n = int(r.uniform(0.4, 0.6) * SR); t = np.arange(n) / SR; u = t / t[-1]
    lo = _bp(r.standard_normal(n), 250, 1200); hi = _bp(r.standard_normal(n), 1200, 5000)
    return (lo * (1 - u) + hi * u) * np.sin(np.pi * u) ** 2 + 0.25 * _clicks(n, r, 80) * np.sin(np.pi * u)


SOUNDS = {"paper_crumple": paper_crumple, "paper_slide": paper_slide, "paper_tear": paper_tear, "page_flip": page_flip, "paper_tap": paper_tap, "click": click,
          "pen_tap": pen_tap, "pen_line": pen_line, "pen_scribble": pen_scribble, "marker_line": marker_line, "marker_cap_off": marker_cap_off,
          "marker_cap_on": marker_cap_on, "tape_rip": tape_rip, "tape_stick": tape_stick, "paper_whoosh": paper_whoosh}
PEAK = 0.6                                                                     # quiet: physical sounds sit under the voice


def make(name, seed=0, take=1):
    """stereo float32 (n x 2) of one take of a sound; the two channels differ slightly (a little width)"""
    from . import core
    r = core.rng(seed, "sound", name, int(take)); x = SOUNDS[name](r); n = len(x); f = min(int(0.004 * SR), n // 4)
    x = x.astype(np.float64); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    d = int(r.integers(8, 30)); y = np.r_[np.zeros(d), x[:-d]] * 0.85 + x * 0.15
    st = np.stack([x, y], 1); return (st / max(1e-9, np.abs(st).max()) * PEAK).astype(np.float32)
