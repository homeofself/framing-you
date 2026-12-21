"""The handmade sounds (paper, pen, marker, tape, paper whoosh), synthesised at 48 kHz: profiles/_template/sfx/handmade/<name>_0N.wav,
two takes each. They are stand-ins until Framing You records the real ones (docs/RECORDING_CHECKLIST.md); a recording replaces the file
of the same name, and this script leaves existing files alone so it never overwrites a recording.
usage: .venv/bin/python setup/make_handmade_sounds.py [--force]   (--force rewrites every file, recordings included)"""
import os, sys
import soundfile as sf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, "engine"))
from handmade import sounds

OUT = os.path.join(R, "profiles", "_template", "sfx", "handmade")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name in sounds.SOUNDS:
        for take in (1, 2):
            fn = os.path.join(OUT, f"{name}_{take:02d}.wav")
            if os.path.exists(fn) and "--force" not in sys.argv: continue
            x = sounds.make(name, 0, take)
            sf.write(fn, x, sounds.SR, subtype="PCM_16"); print(f"wrote {os.path.relpath(fn, R)}  {len(x) / sounds.SR:.2f} s")
