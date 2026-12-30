"""The creator's own track under the whole video, at the volume they asked for (25.12.2026: „la -19db ca volum”): the file is only turned down by 19 dB,
with a short fade at the end. It never goes quiet (rule music-never-quiet, as they cut it themselves in Premiere): the silent beginning and the hole of the song
are left out, on the cut of the talking head when one is near (engine/steady.py). Runs after the sfx step and before the master:
    .venv/bin/python profiles/me/serie_ai/muzica.py projects/video6
The XML gets the same parts at the same level, a clip each (xml_clean.py reads work/music_parts.json)."""
import glob, json, math, os, subprocess, sys
import numpy as np, soundfile as sf, yaml
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "engine"))
try: import steady
except ImportError: steady = None                  # an editor from before 25.12.2026: the track as it is
DB, FADE, SR, FPS = -19.0, 0.8, 48000, 25
def track(project=None):
    """the video's own track (`music:` in its project.yaml), or the one of the series, in the profile's music/ folder"""
    y = os.path.join(project, "project.yaml") if project else ""; own = (yaml.safe_load(open(y, encoding="utf-8")) or {}).get("music") if os.path.isfile(y) else None
    if isinstance(own, str): return os.path.normpath(os.path.join(project, os.path.expanduser(own)))
    d = os.path.join(os.path.dirname(HERE), "music"); hit = sorted(glob.glob(os.path.join(glob.escape(d), "Echo Sax Feeling Blue*")))
    if not hit: raise SystemExit(f"the track of the series is missing: put „Echo Sax Feeling Blue” in {d}, or name another one with `music:` in project.yaml")
    return hit[0]
TRACK = track(os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]) else None)
def parts_of(x, project, n):
    """[(t0, t1, second of the track)] on whole frames, so the XML says the same as the MP4"""
    if steady is None: return [(0.0, n / SR, 0.0)]
    with open(os.path.join(project, "work", "edl.json"), encoding="utf-8") as fh: cuts = [s["P"] for s in json.load(fh)["segments"][1:]]
    ps = steady.plan(steady.holes(x, SR), len(x) / SR, n / SR, cuts); r = lambda t: round(t * FPS) / FPS
    return [(0.0 if i == 0 else r(a), n / SR if i == len(ps) - 1 else r(b), math.ceil(s * FPS - 1e-6) / FPS) for i, (a, b, s) in enumerate(ps)]
def main(project):
    v, sr = sf.read(os.path.join(project, "stems", "voice.wav"), dtype="float32", always_2d=True); assert sr == SR; n = len(v)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", TRACK, "-ar", str(SR), "-ac", "2", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2); ps = parts_of(x, project, n)
    if steady is None: assert len(x) >= n, "the track is shorter than the video"
    m = (steady.lay(x, SR, ps, n) if steady else x[:n].astype(np.float64)) * 10 ** (DB / 20); k = int(FADE * SR); m[-k:] *= np.linspace(1, 0, k)[:, None]
    sf.write(os.path.join(project, "stems", "music.wav"), m.astype(np.float32), SR, subtype="FLOAT")
    with open(os.path.join(project, "work", "music_parts.json"), "w", encoding="utf-8") as fh: json.dump(ps, fh)
    print(f"music: {os.path.basename(TRACK)[:32]}…, {DB:g} dB, " + ", ".join(f"{a:.2f}-{b:.2f} s from {s:.2f} s of the track" for a, b, s in ps))
if __name__ == "__main__": main(os.path.abspath(sys.argv[1]))
