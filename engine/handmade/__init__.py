"""The handmade library (docs/HANDMADE_LIBRARY.md): original textures, torn edges, tape, hand-drawn marks and transitions, made in code
on the creator's computer and seeded per creator. Nothing here needs a project, except marks.put / marks.draw (a gx scene).

    import handmade as H
    H.motion      the handmade motion layer (style block `handmade:`), used by gx.py and layers.py
    H.marks       arrow, circle, underline, highlight, scribble, tick, cross, bracket, box, burst
    H.textures    paper, grain and dust (frames and seamless loops)
    H.torn        torn-paper edges, a photo on torn paper
    H.tape        a strip of tape, a picture taped on
    H.transitions paper tear and shutter, as alpha clips
    H.seed()      the creator's seed (style `handmade.seed`, else crc32 of the profile name), for marks in edit.py
    engine/handmade/make.py   the creator's whole set + sheet.jpg (python engine/handmade/make.py --profile profiles/<name>)
    engine/handmade/sounds.py paper, pen, marker and tape sounds (setup/make_handmade_sounds.py writes them)"""
from . import core, motion
from . import stroke, marks, textures, torn, tape, transitions


def sound(name, t, take=1, gain_db=0.0):
    """play a handmade sound at t seconds in edit.py: H.sound("paper_tear", T("word")). Names: handmade.sounds.SOUNDS"""
    import gx
    from . import sounds
    if name not in sounds.SOUNDS: raise ValueError(f"unknown handmade sound {name!r}: one of {', '.join(sounds.SOUNDS)}")
    gx.snd(t, "handmade", name.replace("_", " "), name=name, take=take, gain_db=gain_db)


def seed():
    """the creator's seed in a project (H.marks.arrow(..., seed=H.seed()))"""
    return motion.settings()["client"]
