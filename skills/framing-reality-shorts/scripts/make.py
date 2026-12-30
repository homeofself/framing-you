#!/usr/bin/env python3
"""The long steps of one video, in the right order (run it with the editor's own Python):
    .venv/bin/python make.py board  projects/<name>      cutouts, graphics, captions, sounds, then one frame per scene for the creator to approve
    .venv/bin/python make.py render projects/<name>      after their yes: the MP4s, the XML, the SRT, the music, the checks
      --again    render over the last version (only when the creator has not seen it)"""
import argparse, json, os, shutil, subprocess, sys
import check, timeline_of
HERE = os.path.dirname(os.path.abspath(__file__))


def editor_of(project):
    d = os.path.abspath(project)
    while d != os.path.dirname(d):
        d = os.path.dirname(d)
        if os.path.isfile(os.path.join(d, "engine", "cli.py")): return d
    raise SystemExit(f"{project} is not inside a Framing You folder")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["board", "render"]); ap.add_argument("project"); ap.add_argument("--again", action="store_true"); a = ap.parse_args()
    import yaml
    p = os.path.abspath(a.project); root = editor_of(p)
    with open(os.path.join(p, "project.yaml"), encoding="utf-8") as fh: C = yaml.safe_load(fh)
    kit = os.path.join(os.path.normpath(os.path.join(p, C["profile"])), "serie_ai")
    if not os.path.exists(os.path.join(kit, "kit.py")): raise SystemExit("the style is not in this editor yet: python scripts/install_profile.py <the editor's folder>")
    with open(os.path.join(p, "edit.py"), encoding="utf-8") as fh: card = any(l.lstrip().startswith("card(") for l in fh)
    for f in (os.path.join(kit, "film_burn.mp4"), os.path.normpath(os.path.join(kit, "..", "sfx", "handmade", "card_whip_01.wav"))):
        if card and not os.path.exists(f): raise SystemExit(f"the series card needs {f}: it is not published with the skill, put your own there")
    def do(*c):
        print("$ " + " ".join(os.path.basename(x) for x in c), flush=True)
        if subprocess.run([sys.executable, *c], cwd=root).returncode: raise SystemExit(f"stopped at: {' '.join(os.path.basename(x) for x in c)}")
    run = lambda *c: do(os.path.join(root, "engine", "cli.py"), "run", p, *c)
    status = (C.get("storyboard") or {}).get("status"); out = os.path.normpath(os.path.join(p, os.path.expanduser(C["output"]))); film = os.path.join(out, C["name"] + "_final.mp4")
    if a.what == "render":                          # every question before the long work, not after it
        tl = os.path.join(p, "timeline.json")
        if not os.path.exists(tl): raise SystemExit("run the board step first")
        with open(tl, encoding="utf-8") as fh: series = json.load(fh)["episodes"][0].get("series_card")
        if not series and not C.get("music"): raise SystemExit("this is not an episode of the series, so it can't take the track of the series: ask the creator for one and write it in project.yaml, `music: <file>`")
        if status not in (None, "approved"): raise SystemExit("the creator has not approved the storyboard yet: ./fyem review <project>")
        if os.path.exists(film) and not a.again: raise SystemExit(f"{os.path.basename(film)} exists already. In project.yaml give this version a new `name:` (_v2) and a new `media:` folder (\"Media 2\")")
    if a.what == "board":
        if status != "pending":                     # new pictures are approved again; without this the editor would render at once
            sys.path.insert(0, os.path.join(root, "engine")); import storyboard; storyboard.set_status(p, "pending")
        run("--from", "plan", "--to", "captions")   # the cutouts that are there already are kept
        run("--from", "graphics")                   # again: the pictures snap to the captions of the run before
        do(os.path.join(kit, "subtitrari.py"), p)
    else:
        run("--from", "plan", "--to", "captions"); run("--from", "graphics", "--to", "sfx")      # from plan: a cutout that was cleaned up is made again
        do(os.path.join(kit, "subtitrari.py"), p)   # no caption on the film burn
        do(os.path.join(kit, "muzica.py"), p)       # their track, never quiet, between the sounds and the mix
        run("--from", "master", "--to", "render")
        do(os.path.join(kit, "straturi.py"), p); do(os.path.join(kit, "xml_clean.py"), p); run("--only", "qa")
        credits = os.path.join(p, "photos", "CREDITS.txt")
        if os.path.exists(credits): shutil.copyfile(credits, os.path.join(out, C["name"] + "_photo_credits.txt"))
    print("\nTHE STYLE"); broken = check.report([timeline_of.write(p)[1]])
    if a.what == "board": print("NEXT: look at every frame in work/storyboard, then ./fyem review <project>: the creator approves the storyboard" if not broken else "NEXT: fix edit.py and run board again")
    else: print(f"The files are in {out}")
    return 1 if broken else 0


if __name__ == "__main__": raise SystemExit(main())
