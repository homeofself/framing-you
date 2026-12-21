"""fyem: run the editing pipeline on one project folder.

  ./fyem new <project> --source <video> [--assets <folder>] [--profile <profile folder>] [--name <out name>]
  ./fyem run <project> [--from STEP] [--to STEP] [--only STEP[,STEP]]
  ./fyem steps
  ./fyem onboard [--profile <folder>] [--step <id>] [--no-open]     (the visual onboarding: sets the creator's style)
  ./fyem refs [--profile <folder>] [--add <url> ...]               (reference videos: download + measure, then print where to look)
  ./fyem strategy [--profile <folder>] [--check]                   (the personal-brand strategy: the input bundle, or a check of strategy.yaml)

A project folder holds project.yaml (the video's settings), edit.py (what appears when: photos, clips, doodles, phone ...,
written per video) and, made by the engine: work/ (intermediate files), stems/ (audio stems), Media/ (layer clips for the
XML) and the output folder (MP4 with and without captions, XML, SRT). Every step logs to work/logs/<step>.log."""
import os, sys, subprocess, argparse, time, textwrap

ENGINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ENGINE)
PY = sys.executable
if os.name == "nt": os.environ.setdefault("PYTHONUTF8", "1")   # Windows: every engine process reads and writes UTF-8 (Romanian diacritics)

# (step, what it does, command); command items: a script in engine/ (str), or a callable(project) -> list of commands
def _faces(project):
    import yaml
    p = yaml.safe_load(open(os.path.join(project, "project.yaml"), encoding="utf-8")) or {}
    f = p.get("faces", {})
    cmds = [["faces_src.py"]]
    if f.get("fix_local", False): cmds.append(["fix_faces.py"])
    if f.get("fix_global", True): cmds.append(["fix_faces_global.py"])
    return cmds

def _runs_only(work):
    p = os.path.join(work, "matte_runs.txt")
    return open(p).read().split() if os.path.exists(p) else []

STEPS = [
    ("audio", "extract the source audio (mono 48 kHz + 16 kHz)", [["prep_audio.py"]]),
    ("transcribe", "Whisper transcription with word times", [["transcribe.py", "clean"]]),
    ("align", "forced alignment of every word (+ fixes, spoken forms)", [["align_auto.py"]]),
    ("cuts", "find the creator's own picture cuts", [["detect_cuts.py"], ["union_cuts.py"]]),
    ("edl", "timeline = the creator's shots (nothing is re-cut)", [["make_edl.py"], ["voice_stem.py"]]),
    ("faces", "face box per frame (+ clean-up)", _faces),
    ("plan", "edit.py --dry: which shots need a cutout", [["@edit", "--dry"]]),
    ("matte-inputs", "the frames to cut out", [["make_matte_inputs.py"]]),
    ("matte", "subject cutout (HyperFrames remove-background)", [["run_mattes.py"]]),
    ("refine", "head-shaped matte clean-up", [["refine_matte.py"]]),
    ("graphics", "edit.py: photos, clips, doodles, mockups -> graphics frames + sound events", [["@edit"]]),
    ("captions", "captions (one fixed line under the chin) + SRT", [["captions.py"]]),
    ("music", "music bed", [["music_lib.py"]]),
    ("sfx", "pops and other sound effects", [["sfx.py", "--no-riser"]]),
    ("master", "mix, -14 LUFS master, AAC peak check", [["master.py"], ["aac_peaks.py"]]),
    ("render", "the MP4s (with and without captions)", [["compose.py"]]),
    ("export", "layer clips + FCP7 XML for Premiere / DaVinci", [["export_layers.py"], ["export_xml.py"]]),
    ("qa", "checks: frames, contact sheets, loudness", [["qa.py"]]),
]
NAMES = [s[0] for s in STEPS]


def run(project, steps):
    project = os.path.abspath(project); work = os.path.join(project, "work")
    os.makedirs(os.path.join(work, "logs"), exist_ok=True)
    for d in ("stems", "Media"): os.makedirs(os.path.join(project, d), exist_ok=True)
    env = dict(os.environ, FYEM_PROJECT=project, PYTHONPATH=ENGINE + os.pathsep + os.environ.get("PYTHONPATH", ""))
    for name, desc, cmds in STEPS:
        if name not in steps: continue
        cmds = cmds(project) if callable(cmds) else cmds
        e = dict(env)
        if name in ("matte-inputs", "matte", "refine"):
            only = _runs_only(work)
            if not os.environ.get("FYEM_FORCE_MATTES"):       # keep the mattes already made (FYEM_FORCE_MATTES=1 redoes them)
                only = [r for r in only if not os.path.exists(os.path.join(work, "matte", f"{r}_alpha.npy"))]
                if not only: print(f"[{time.strftime('%H:%M:%S')}] {name:13s} every shot already has its cutout", flush=True); continue
            if only: e["RUNS_ONLY"] = " ".join(only)
        t0 = time.time(); log = os.path.join(work, "logs", f"{name}.log")
        print(f"[{time.strftime('%H:%M:%S')}] {name:13s} {desc}", flush=True)
        with open(log, "w") as fh:
            for c in cmds:
                script = os.path.join(project, "edit.py") if c[0] == "@edit" else os.path.join(ENGINE, c[0])
                fh.write(f"$ {os.path.basename(script)} {' '.join(c[1:])}\n"); fh.flush()
                r = subprocess.run([PY, script, *c[1:]], cwd=work, env=e, stdout=fh, stderr=subprocess.STDOUT)
                if r.returncode:
                    print(f"  FAILED ({os.path.basename(script)} exit {r.returncode}); last lines of {log}:", flush=True)
                    print(textwrap.indent("".join(open(log).readlines()[-15:]), "    "))
                    raise SystemExit(1)
        print(f"  ok in {time.time() - t0:.0f} s", flush=True)
        if name == "graphics":
            for l in open(log):
                if l.startswith("HEAD CHECK"): print("  " + l.strip(), flush=True)


PROJECT_YAML = """# Project settings for one video. Paths are relative to this folder.
name: {name}                    # output files: <name>_final.mp4, <name>_final_no-captions.mp4, <name>.xml
source: {source}                # the creator's video, already cut (other sizes and frame rates: `new` makes a 25 fps copy)
assets: {assets}                # photos, screenshots, B-roll clips named by where they go
output: {output}                # where the MP4s, the XML and the SRT go
profile: {profile}              # the creator's style profile (folder with style.yaml)
language: ro

accents: []                     # words shown in the accent colour/font, e.g. [disciplină, delegi]
fixes: []                       # transcript fixes, e.g. [["mă puc", "mă apuc"]]
spoken: {{}}                    # extra spoken forms for the aligner, e.g. {{"skill": "schil"}}
faces:
  fix_local: false              # smooth single-frame face misdetections (hands)
  fix_global: true              # replace boxes far from the video's usual face position (an object taken for the face)
# music: ../my-track.wav        # another track for this video only
# style:                        # per-video overrides of the profile, e.g.
#   captions: {{size: 76}}
"""

EDIT_PY = '''"""{name}: what appears when. Times come from spoken words (T("word"), T("word", after=12.5)).
See docs/example_edit_procesul.py for a complete video."""
import timeline as TL
import shots_lib as S
import extras as X
import gx
from gx import T, flow

S.PHOTOS.update({{
    # "name": ("file in assets.jpg", None),
}})
# S.shot(T("word"), T("next"), "name", note="«what he says»")
# S.clip_shot(T("word"), T("next"), "clip.mp4", "clip", start=2.0)
# flow(T("end word") - 0.06, [("brain", "label", T("word")), ("gear", "label 2", T("word2"))], "scene name")

if __name__ == "__main__":
    import layers; layers.render()
'''


def new(args):
    p = os.path.abspath(args.project); os.makedirs(os.path.join(p, "work"), exist_ok=True)
    rel = lambda x: os.path.relpath(os.path.abspath(x), p)
    y = os.path.join(p, "project.yaml")
    if os.path.exists(y): raise SystemExit(f"{y} exists already")
    src = os.path.abspath(args.source)
    import conform
    use = conform.conform(src, p)               # a phone clip (4K, 30 fps, 4:5 ...) -> a 1080x1920 / 1920x1080 25 fps copy
    open(y, "w", encoding="utf-8").write(PROJECT_YAML.format(
        name=args.name or (os.path.splitext(os.path.basename(src))[0].replace(" ", "_") + "_editat"), source=f'"{rel(use)}"',
        assets=f'"{rel(args.assets or os.path.dirname(src))}"', output=f'"{rel(args.output or os.path.dirname(src))}"',
        profile=f'"{rel(args.profile or os.path.join(ROOT, "profiles", "_template"))}"'))
    if not os.path.exists(os.path.join(p, "edit.py")):
        open(os.path.join(p, "edit.py"), "w", encoding="utf-8").write(EDIT_PY.format(name=os.path.basename(p)))
    print("project ready:", p)


def main():
    ap = argparse.ArgumentParser(prog="fyem", description="Framing You Editing Machine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("new"); a.add_argument("project"); a.add_argument("--source", required=True); a.add_argument("--assets")
    a.add_argument("--profile"); a.add_argument("--output"); a.add_argument("--name")
    b = sub.add_parser("run"); b.add_argument("project"); b.add_argument("--from", dest="frm"); b.add_argument("--to"); b.add_argument("--only")
    sub.add_parser("steps")
    e = sub.add_parser("strategy"); e.add_argument("--profile", default=os.path.join(ROOT, "profiles", "me")); e.add_argument("--check", action="store_true")
    d = sub.add_parser("refs"); d.add_argument("--profile", default=os.path.join(ROOT, "profiles", "me")); d.add_argument("--add", nargs="*", default=[])
    c = sub.add_parser("onboard"); c.add_argument("--profile", default=os.path.join(ROOT, "profiles", "me")); c.add_argument("--step"); c.add_argument("--no-open", action="store_true")
    args = ap.parse_args()
    if args.cmd == "steps":
        for n, d, _ in STEPS: print(f"  {n:13s} {d}")
    elif args.cmd == "new": new(args)
    elif args.cmd == "strategy":
        sys.path.insert(0, os.path.join(ENGINE, "onboard")); import strategy; raise SystemExit(strategy.cli(os.path.abspath(args.profile), args.check))
    elif args.cmd == "refs":
        sys.path.insert(0, os.path.join(ENGINE, "onboard")); import refs; raise SystemExit(refs.cli(os.path.abspath(args.profile), args.add))
    elif args.cmd == "onboard":
        sys.path.insert(0, os.path.join(ENGINE, "onboard")); import server; raise SystemExit(server.main(args.profile, args.step, not args.no_open))
    else:
        if args.only: steps = args.only.split(",")
        else:
            i = NAMES.index(args.frm) if args.frm else 0; j = NAMES.index(args.to) + 1 if args.to else len(NAMES); steps = NAMES[i:j]
        bad = [s for s in steps if s not in NAMES]
        if bad: raise SystemExit(f"unknown step(s): {bad}; see ./fyem steps")
        run(args.project, steps)


if __name__ == "__main__":
    main()
