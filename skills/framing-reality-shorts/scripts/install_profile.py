#!/usr/bin/env python3
"""Puts the creator's style in a Framing You editor that doesn't have it:  python install_profile.py <the editor's folder> [--name me]
Files that are already there are never replaced."""
import argparse, os, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(os.path.dirname(HERE), "assets", "profile")


def add(src, dst):
    new = kept = 0
    for d, dirs, files in os.walk(src):
        dirs[:] = [x for x in dirs if x != "__pycache__"]
        for f in files:
            if f == ".DS_Store": continue
            to = os.path.join(dst, os.path.relpath(os.path.join(d, f), src))
            if os.path.exists(to): kept += 1; continue
            os.makedirs(os.path.dirname(to), exist_ok=True); shutil.copyfile(os.path.join(d, f), to); new += 1
    return new, kept


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("editor"); ap.add_argument("--name", default="me"); a = ap.parse_args()
    base = os.path.join(a.editor, "profiles", "_template"); to = os.path.join(a.editor, "profiles", a.name)
    if not os.path.isdir(base): raise SystemExit(f"{a.editor} is not a Framing You folder (no profiles/_template)")
    new, kept = add(SRC, to); new2, _ = add(base, to)                       # the style first, then the starter's fonts and small sounds
    for d in ("music", "taste"): os.makedirs(os.path.join(to, d), exist_ok=True)
    print(f"{to}: {new + new2} files added, {kept} of the style were there already and stay as they are")
    if not any(f.startswith("Echo Sax Feeling Blue") for f in os.listdir(os.path.join(to, "music"))): print("still missing: the track of the series (Echo Sax Feeling Blue). Ask the creator for the file and put it in", os.path.join(to, "music"))


if __name__ == "__main__": main()
