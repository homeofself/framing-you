"""The creator's handmade set (docs/HANDMADE_LIBRARY.md §9), seeded by their profile, into <profile>/handmade/:

    paper_<kind>_<9x16|16x9>.mp4     25 s seamless paper loops (backgrounds: X.background(t0, t1, "top", bg=<path>))
    grain_<fmt>.mp4, dust_<fmt>.mp4  25 s overlay loops (grain: Overlay blend at 15 % opacity; dust: Screen blend, in an editor)
    tape_1..3.png, torn_frame.png    transparent pieces (tape, a torn-paper frame) for cards and effects
    marks/<kind>.mov                 every mark drawn on, then boiling (ProRes 4444 with alpha)
    tear_<fmt>.mov, shutter_<fmt>.mov  the transitions (alpha clips)
    sheet.jpg                        everything on one page, to look at

usage: .venv/bin/python engine/handmade/make.py --profile profiles/<name> [--quick] [--formats 9:16,16:9] [--seconds 25]
(--quick: 3 s loops and no mark clips, to check the look in a few seconds). The settings come from the profile's style.yaml
(`handmade.seed`, `handmade.paper`, `handmade.ink`); nothing here touches the creator's videos."""
import os, sys, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from handmade import core, textures, torn, tape, marks, transitions


def _style(profile):
    import yaml
    p = os.path.join(profile, "style.yaml")
    if not os.path.exists(p): return {}
    with open(p, encoding="utf-8") as fh: return (yaml.safe_load(fh) or {}).get("handmade") or {}


def _ink(st, profile):
    ink = st.get("ink", "white")
    if ink == "black": return (24, 22, 20)
    if ink == "accent":
        import yaml
        with open(os.path.join(profile, "style.yaml"), encoding="utf-8") as fh: s = yaml.safe_load(fh) or {}
        return tuple((s.get("captions") or {}).get("accent_color") or (255, 214, 0))
    return (248, 240, 226)


def demo_marks(seed, w=1080):
    """one of every mark, laid out on a 1080 x 640 board (for the sheet and the mark clips)"""
    return {"arrow": marks.arrow((70, 230), (420, 90), seed, "sheet"), "circle": marks.circle(640, 150, 150, 70, seed, "sheet"),
            "underline": marks.underline(860, 1040, 200, seed, "sheet", style="wavy"), "highlight": marks.highlight(80, 420, 330, 56, seed, "sheet"),
            "scribble": marks.scribble(500, 780, 330, 44, seed, "sheet"), "tick": marks.tick(880, 330, 70, seed, "sheet"),
            "cross": marks.cross(990, 330, 60, seed, "sheet"), "bracket": marks.bracket(80, 420, 600, "left", seed, "sheet"),
            "box": marks.box(180, 450, 460, 590, seed, "sheet"), "burst": marks.burst(700, 520, 70, seed, "sheet")}


def make(profile, out=None, formats=("9:16", "16:9"), seconds=25.0, quick=False, log=print):
    st = _style(profile); seed = core.client_seed(profile, st.get("seed")); out = out or os.path.join(profile, "handmade")
    os.makedirs(os.path.join(out, "marks"), exist_ok=True); kind = st.get("paper") if st.get("paper") not in (None, "none") else "card"
    secs = 3.0 if quick else float(seconds); made = []
    log(f"handmade set for {os.path.basename(os.path.normpath(profile))} (seed {seed}) -> {out}")
    for fmt in formats:
        tag = fmt.replace(":", "x")
        for k in (kind, "kraft") if kind != "kraft" else (kind, "card"):
            made.append(textures.paper_loop(os.path.join(out, f"paper_{k}_{tag}.mp4"), k, fmt, seed, secs))
        made.append(textures.grain_loop(os.path.join(out, f"grain_{tag}.mp4"), fmt, seed, secs))
        made.append(textures.dust_loop(os.path.join(out, f"dust_{tag}.mp4"), fmt, seed, secs))
        made.append(transitions.tear(os.path.join(out, f"tear_{tag}.mov"), fmt, seed))
        made.append(transitions.shutter(os.path.join(out, f"shutter_{tag}.mov"), fmt, seed))
        log(f"  {fmt}: paper, grain, dust, tear, shutter")
    for i, tint in enumerate(("beige", "white", "grey")):
        p = os.path.join(out, f"tape_{i + 1}.png"); tape.strip(seed, f"set{i}", tint=tint).save(p); made.append(p)
    fr = torn.photo(Image.fromarray(textures.paper("kraft", 600, 400, seed)), seed, "frame"); p = os.path.join(out, "torn_frame.png"); fr.save(p); made.append(p)
    ink = _ink(st, profile); tool = st.get("tool", "marker"); M = demo_marks(seed)
    if not quick:
        for name, m in M.items():
            x0, y0, x1, y1 = m["box"]; pad = 60; size = (int(x1 - x0 + 2 * pad) // 2 * 2, int(y1 - y0 + 2 * pad) // 2 * 2)
            st_, end = marks.strokes_of([m], tool, seed, offset=(x0 - pad, y0 - pad))
            p = os.path.join(out, "marks", f"{name}.mov"); wr = core.Writer(p, size[0], size[1], "alpha")
            for k in range(int((end + 1.0) * core.FPS)): wr.write(marks.frame(st_, k, size, ink))
            made.append(wr.close())
        log(f"  marks: {', '.join(M)}")
    sheet(os.path.join(out, "sheet.jpg"), seed, kind, ink, tool, M); made.append(os.path.join(out, "sheet.jpg"))
    log(f"  {len(made)} files"); return made


def sheet(path, seed, kind, ink, tool, M=None):
    """everything on one page: the papers, tape, a torn frame, the marks (drawn), a tear and a shutter frame"""
    M = M or demo_marks(seed); W = 2160; sh = Image.new("RGB", (W, 1830), (74, 78, 86)); d = ImageDraw.Draw(sh)
    try: f = ImageFont.truetype(os.path.join(os.path.dirname(os.path.dirname(HERE)), "profiles", "_template", "fonts", "PlusJakartaSans-Medium.ttf"), 30)
    except OSError: f = ImageFont.load_default()
    for i, k in enumerate(("card", "kraft", "newsprint", "wall")):
        for j, dark in enumerate((False, True)):
            im = Image.fromarray(textures.paper(k, 250, 440, seed, dark=dark)); x = 20 + (i * 2 + j) * 266; sh.paste(im, (x, 60)); d.text((x, 14), f"{k}{' dark' if dark else ''}", font=f, fill=(235, 235, 235))
    y = 540; d.text((20, y), "tape · torn frame · grain · dust", font=f, fill=(235, 235, 235))
    for i, tint in enumerate(("beige", "white", "grey")):
        t = tape.strip(seed, f"set{i}", tint=tint); sh.paste(t, (20, y + 60 + i * 100), t)
    fr = torn.photo(Image.fromarray(textures.paper("kraft", 600, 400, seed)), seed, "frame"); fr = tape.on(fr, seed, ("tl", "tr")); fr.thumbnail((700, 560)); sh.paste(fr, (400, y + 50), fr)
    base = np.full((420, 380, 3), 60, np.uint8); sh.paste(Image.fromarray(textures.grain(np.full((420, 380, 3), 128, np.uint8), 0, seed)), (1140, y + 60))
    sh.paste(Image.fromarray(textures.dust(base, 7, seed)), (1560, y + 60))
    y = 1120; d.text((20, y), f"marks ({tool})", font=f, fill=(235, 235, 235))
    st_, end = marks.strokes_of(list(M.values()), tool, seed); board = Image.fromarray(marks.frame(st_, int(end * 25) + 3, (1080, 640), ink, boil=False))
    sh.paste(board, (20, y + 50), board)
    for i, fr_ in enumerate((transitions.tear_frames("9:16", seed)[2], transitions.shutter_frames("9:16", seed)[3])):
        im = Image.fromarray(fr_).resize((300, 533)); bg = Image.new("RGBA", im.size, (40, 110, 160, 255)); bg.alpha_composite(im)
        sh.paste(bg.convert("RGB"), (1200 + i * 330, y + 50)); d.text((1200 + i * 330, y + 590), ("tear", "shutter")[i], font=f, fill=(235, 235, 235))
    sh.save(path, quality=88)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--profile", required=True); ap.add_argument("--out"); ap.add_argument("--quick", action="store_true")
    ap.add_argument("--formats", default="9:16,16:9"); ap.add_argument("--seconds", type=float, default=25.0)
    a = ap.parse_args(); make(os.path.abspath(a.profile), a.out, tuple(a.formats.split(",")), a.seconds, a.quick)
