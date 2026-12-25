"""Music that never goes quiet (style music.steady, only for a creator who chose it): many songs fall almost silent for a second or begin with silence,
and under a voice that sounds as if the video broke. The silent parts of the track are left out: it goes on from the place where it comes back, on a cut of
the picture when one is near, and starts again when it is over (so a short track is enough)."""
import numpy as np
HOP, DROP, LEAST = 0.05, 12.0, 0.6      # s; dB under the usual level of the track; s: a shorter silence is a breath of the song and stays
NEAR, LAP = 1.5, 0.02                   # s before a silence in which a picture cut is taken instead; s of overlap at a join


def holes(x, sr):
    """[(from, to)] in seconds: where the track is almost silent"""
    h = int(HOP * sr); n = len(x) // h
    if not n: return []
    r = 20 * np.log10(np.sqrt((np.asarray(x[:n * h], np.float64).reshape(n, -1) ** 2).mean(1)) + 1e-9); loud = r[r > -60]
    if not len(loud): return []
    low = np.concatenate([[False], r < np.median(loud) - DROP, [False]]); e = np.flatnonzero(low[1:] != low[:-1])
    return [(round(float(a) * HOP, 3), round(float(b) * HOP, 3)) for a, b in zip(e[::2], e[1::2]) if (b - a) * HOP >= LEAST - 1e-9]


def plan(quiet, length, end, cuts=(), start=0.0):
    """[(t0, t1, second of the track)]: what is heard in a video of `end` seconds; cuts = the seconds of its picture cuts"""
    quiet = list(quiet); first = next((b for a, b in quiet if a <= 0.01), 0.0)
    after = lambda s: next((b if b < length - 0.5 else first for a, b in quiet if a - 0.01 <= s < b), s)
    out, t, s = [], 0.0, after(start if start < length - 0.5 else 0.0)
    while t < end - 1e-6:
        q = next((a for a, b in quiet if a > s + 1e-6), length); u = t + q - s
        if u < end:
            near = [c for c in cuts if u - NEAR <= c <= u + 0.1 and c > t + 1.0]
            if near: u = max(near)
        u = min(u, end)
        if u - t < 0.05: raise ValueError("the track is almost all silence")
        out.append((round(t, 4), round(u, 4), round(s, 4))); t = u; s = after(q + 1e-6) if q < length else first
    return out


def lay(x, sr, parts, n):
    """the track cut and joined as in plan() -> n samples; every join overlaps a little, so it does not click"""
    out = np.zeros((n, x.shape[1]), np.float64); k = int(LAP * sr / 2)
    for i, (t0, t1, s) in enumerate(parts):
        a, b = int(round(t0 * sr)) - (k if i else 0), int(round(t1 * sr)) + (k if i < len(parts) - 1 else 0); o = int(round(s * sr)) - (k if i else 0)
        src = np.arange(o, o + b - a); m = x[np.clip(src, 0, len(x) - 1)] * ((src >= 0) & (src < len(x)))[:, None]; g = np.ones(b - a)
        if i: g[:2 * k] = np.linspace(0, 1, 2 * k)
        if i < len(parts) - 1: g[-2 * k:] = np.minimum(g[-2 * k:], np.linspace(1, 0, 2 * k))
        j0, j1 = max(0, a), min(n, b); out[j0:j1] += (m * g[:, None])[j0 - a:j1 - a]
    return out
