"""SFX + riser stems (48 kHz stereo float, full length). Events in work/sfx_events.json (output seconds):
  {"type":"pop|click|chime|whoosh|zoom|lib","t":<s>,"d":<zoom dur>,"note":".."}
pop/click/chime peak -10 dB vs voice peak, whoosh -9 dB (loudest moment exactly at t = whip midpoint),
zoom = the zoom sound (library/sounds/zoom, else sound.zoom_tick) as long as the move, up to 2 s, its ticks following the speed of the
picture; lib = a sound of the library (library.yaml) by name, else the handmade one that stands in for it; riser peak -14 dB."""
import sys, json, numpy as np, soundfile as sf, subprocess
from scipy.signal import butter, sosfilt, resample_poly
from timeline import END, RUNS

SR = 48000
N = int(round(END * SR))
voice, _ = sf.read("../stems/voice.wav", dtype="float64")
# reference = the voice's typical peak (95th percentile of 10 ms window peaks), not its single loudest peak
_m = np.abs(voice).max(1); _n = int(0.01 * 48000); _w = _m[: len(_m) // _n * _n].reshape(-1, _n).max(1)
VPK = float(np.percentile(_w[_w > 10 ** (-30 / 20)], 95))
VPK_DB = 20 * np.log10(VPK)
import config
SND = config.STYLE["sound"]

def load(name):
    out = "_sfx_tmp.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", config.sfx_path(name), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", out], check=True)
    x, _ = sf.read(out, dtype="float64", always_2d=True)
    return x
def lp(x, fc): return sosfilt(butter(2, fc, "low", fs=SR, output="sos"), x, axis=0)
def hp(x, fc): return sosfilt(butter(2, fc, "high", fs=SR, output="sos"), x, axis=0)
def peak_to(x, db_rel_voice):
    target = VPK * 10 ** (db_rel_voice / 20)
    return x * (target / np.abs(x).max())

import os as _os
def load_opt(name):
    """an optional library sound: None if the profile has none or the file is missing"""
    return load(name) if name and _os.path.exists(config.sfx_path(name)) else None
def synth_pop():
    """a soft built-in pop for profiles without their own pop sound: a short downward sine blip with a noise click"""
    n = int(0.12 * SR); t = np.arange(n) / SR; f = 900 * np.exp(-t / 0.03) + 260
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.035) + 0.15 * np.random.default_rng(7).standard_normal(n) * np.exp(-t / 0.004)
    return np.stack([x, x], 1) * 0.5
POP_SRC = load(SND["pop"]) if SND.get("pop") and _os.path.exists(config.sfx_path(SND["pop"])) else synth_pop()
# dull soft pop: down 3 semitones (resample) + low-pass
DULL = lp(resample_poly(POP_SRC, 1189, 1000, axis=0), 1100)
DULL = peak_to(DULL, -10)
# soft click (no dings/chimes): the pop's attack only, high-passed, 70 ms, 4 dB under the pops
_c = hp(POP_SRC[: int(0.07 * SR)].copy(), 450); _c[-int(0.02 * SR):] *= np.linspace(1, 0, int(0.02 * SR))[:, None]
CLICK = peak_to(_c, -14)
# insta (user 27 Oct: visuals pop in "folosind un sunet pop like"): a brighter pop than DULL, one semitone down, soft top end
POP2 = peak_to(lp(resample_poly(POP_SRC, SND["pop_resample"][0], SND["pop_resample"][1], axis=0), SND["pop_lowpass_hz"]), SND["pop_db"])
WHOOSH = load_opt(SND.get("whoosh"))
WHOOSH2 = load_opt(SND.get("whoosh_deep"))
if WHOOSH2 is not None: WHOOSH2 = lp(WHOOSH2, 1400)   # second variant, darkened to stay low and airy
REWIND = load_opt(SND.get("zoom_tick"))
if REWIND is not None: REWIND = peak_to(REWIND, -16)

def chime():
    t = np.arange(int(0.95 * SR)) / SR
    def note(f):
        s = np.sin(2 * np.pi * f * t) + 0.18 * np.sin(4 * np.pi * f * t) + 0.04 * np.sin(6 * np.pi * f * t)
        return s * np.minimum(1, t / 0.005) * np.exp(-t / 0.32)
    a = note(880.0); b = note(1318.5)
    off = int(0.11 * SR)
    y = np.zeros(len(t) + off); y[:len(t)] += a; y[off:] += b * 0.9
    y = np.stack([y * 0.95, y], 1)
    return peak_to(y, -10)
CHIME = chime()
def _tick(fc, seed):
    n = int(0.07 * SR); t = np.arange(n) / SR; rng = np.random.default_rng(seed)
    x = sosfilt(butter(2, [fc * 0.7, fc * 1.4], "band", fs=SR, output="sos"), rng.standard_normal(n)) * np.exp(-t / 0.006)
    x += 0.5 * np.sin(2 * np.pi * fc * 0.5 * t) * np.exp(-t / 0.012)
    return peak_to(np.stack([x, x * 0.95], 1), SND["ticktock_db"])
TICK, TOCK = _tick(3400, 1), _tick(2300, 2)

def marker(d):
    """a soft felt-tip stroke under a word (fear): band-passed noise, 2-6 kHz, with the stroke's own drag (slow tremolo)
    over the drawing time d, rounded ends; quiet (-24 dB vs the voice peak)"""
    n = int(d * SR); t = np.arange(n) / SR; rng = np.random.default_rng(int(d * 1000))
    x = sosfilt(butter(2, [2000, 6000], "band", fs=SR, output="sos"), rng.standard_normal(n))
    env = np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.06) * (0.75 + 0.25 * np.sin(2 * np.pi * 9 * t))
    y = x * env; return peak_to(np.stack([y, y * 0.96], 1), SND["marker_db"])

def handmade_sound(e):
    """a paper / pen / marker / tape sound (docs/HANDMADE_LIBRARY.md): the profile's own recording (sfx/handmade/<name>_01.wav), else the
    one shipped with the editor, else synthesised. Quiet: sound.handmade_db against the voice peak, plus the event's gain_db."""
    name, take = e["name"], int(e.get("take", 1)); fn = f"handmade/{name}_{take:02d}.wav"
    shipped = _os.path.join(config.ROOT, "profiles", "_template", "sfx", fn)
    if _os.path.exists(config.sfx_path(fn)): x = load(fn)
    elif _os.path.exists(shipped): x, _ = sf.read(shipped, dtype="float64", always_2d=True)
    else:
        from handmade import sounds
        x = sounds.make(name, 0, take).astype("float64")
    if x.shape[1] == 1: x = np.repeat(x, 2, 1)
    return peak_to(x, config.S("sound.handmade_db", -16) + float(e.get("gain_db", 0)))

import library
def library_sound(name, hold=None):
    """a sound of the library, or the handmade stand-in of an item whose file is not here (None: it stays silent). hold (s): it begins with its
    first loud moment and has faded out after `hold` seconds (a long hit as a short one under the voice)"""
    x = library.sound(name)
    if x is None or not hold: return x
    a = int(np.argmax(np.abs(x).max(1) > 0.35 * np.abs(x).max())); a = max(0, a - int(0.004 * SR)); x = x[a:a + int(hold * SR)].copy(); n = len(x); u = np.linspace(0, 1, n)
    x *= (np.minimum(1, np.arange(n) / (0.004 * SR)) * np.cos(np.pi / 2 * u) ** 2)[:, None]; return x

def zoom_sound(d):
    """the zoom sound for a move of d seconds (library.zoom: its ticks follow the speed of the picture)"""
    return peak_to(library.zoom(d, REWIND), float(SND.get("zoom_db", -14)))

def env_peak_index(x):
    m = np.abs(x).mean(1); n = int(0.005 * SR); k = len(m) // n
    e = np.sqrt((m[:k * n].reshape(k, n) ** 2).mean(1))
    return int(np.argmax(e) * n + n // 2)

def place(buf, sig, t, align_peak=False):
    i = int(round(t * SR))
    if align_peak:
        i -= env_peak_index(sig)
    j0 = max(0, -i); i = max(0, i)
    n = min(len(sig) - j0, N - i)
    if n > 0:
        buf[i:i + n] += sig[j0:j0 + n]

def riser():
    join = [r for r in RUNS if r["id"] == "R2"][0]["start"]    # hook ends here
    T = 2.2
    t = np.arange(int(T * SR)) / SR
    u = t / T
    f = 52 * 2 ** (u * 1.0)                                       # low glide, one octave
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.35 * np.sin(1.5 * ph) + 0.15 * np.sin(2 * ph)
    rng = np.random.default_rng(3)
    noise = rng.standard_normal(len(t))
    # moving band-pass on the noise: process in blocks with rising centre frequency
    out = np.zeros_like(noise); blk = 2400
    for k in range(0, len(t), blk):
        fc = 180 + 1400 * (k / len(t)) ** 1.6
        sos = butter(2, [fc * 0.6, fc * 1.6], "band", fs=SR, output="sos")
        seg = noise[max(0, k - 4800):k + blk]
        out[k:k + blk] = sosfilt(sos, seg)[-len(noise[k:k + blk]):]
    swell = u ** 2.4
    sig = (0.8 * tone * (0.3 + 0.7 * u) + 1.4 * out) * swell
    rel = int(0.018 * SR); sig[-rel:] *= np.linspace(1, 0, rel)  # audible end exactly at the join
    st = np.stack([sig, sig * 0.97], 1)
    st = peak_to(lp(st, 2600), -14)
    buf = np.zeros((N, 2))
    place(buf, st, join - T)
    return buf, join - T, join

if __name__ == "__main__":
    ev = json.load(open("sfx_events.json"))
    buf = np.zeros((N, 2))
    log = []
    for e in ev:
        ty, t = e["type"], e["t"]
        if ty == "pop": place(buf, POP2, t)
        elif ty == "click": place(buf, CLICK, t)
        elif ty == "marker": place(buf, marker(e["d"]), t)
        elif ty == "chime": place(buf, CHIME, t)
        elif ty == "handmade": place(buf, handmade_sound(e), t)
        elif ty == "ticktock":                                # user 4 Nov: a quiet clock tick-tock under the clock (synthesised: a wooden click, tick high / tock low)
            k = 0; tt = t
            while tt < t + e["d"]:
                place(buf, TICK if k % 2 == 0 else TOCK, tt); k += 1; tt += 0.5
        elif ty == "ticks":                                   # light key-press stream while text is typed
            rng = np.random.default_rng(int(t * 100)); tk = peak_to(CLICK.copy(), -20); tt = t
            while tt < t + e["d"]:
                place(buf, tk * (0.7 + 0.3 * rng.random()), tt); tt += 0.07 + 0.06 * rng.random()
        elif ty == "whoosh": place(buf, peak_to(WHOOSH if e.get("variant", 1) == 1 else WHOOSH2, -9), t, align_peak=True)
        elif ty == "zoom":
            if not 0.2 <= e["d"] <= 2.1: raise SystemExit(f"a zoom sound of {e['d']} s: the move it goes with takes 1-2 s")
            place(buf, zoom_sound(e["d"]), t)
        elif ty == "lib":                                     # the cards' own movements (looks/cards.py): the whoosh peaks on the cut
            x = library_sound(e["name"], e.get("hold"))
            if x is not None: place(buf, peak_to(x, float(e.get("gain_db", -15))), t, align_peak=e.get("align") == "peak")
        elif ty == "broll":                                   # the B-roll's own sound (the match-cut), as the user made it
            import subprocess
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(e.get("off", 0)), "-t", str(e["d"]), "-i", e["file"], "-vn", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", "_broll.wav"], check=True)
            x, _ = sf.read("_broll.wav", dtype="float64", always_2d=True); g = 10 ** (e.get("gain_db", 0) / 20)
            fo = int(0.03 * SR); x[-fo:] *= np.linspace(1, 0, fo)[:, None]; place(buf, x * g, t)
        log.append(e)
    sf.write("../stems/sfx.wav", buf.astype(np.float32), SR, subtype="FLOAT")
    if "--no-riser" in sys.argv or not any(r["id"] == "R2" for r in RUNS):      # no riser (the default step), or a video of a single shot: silence
        rb, rs, re_ = np.zeros_like(buf), 0.0, 0.0
    else:
        rb, rs, re_ = riser()
    sf.write("../stems/riser.wav", rb.astype(np.float32), SR, subtype="FLOAT")
    print("voice peak dBFS", round(VPK_DB, 2), "| sfx peak dBFS", round(20 * np.log10(np.abs(buf).max() + 1e-12), 2),
          "| riser", round(rs, 3), "->", round(re_, 3), "peak dBFS", round(20 * np.log10(np.abs(rb).max() + 1e-12), 2))
    for e in log:
        print(e)
