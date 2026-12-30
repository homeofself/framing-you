"""fyem: run the editing pipeline on one project folder.

  ./fyem new <project> --source <video> [--assets <folder>] [--profile <profile folder>] [--name <out name>]
  ./fyem run <project> [--from STEP] [--to STEP] [--only STEP[,STEP]]
  ./fyem steps
  ./fyem doctor | ./fyem update                                    (check this computer | get the newest version)
  ./fyem materials [--lang ro|en] [--enough <item>] [--set k=v]    (before the page: the creator's files, one thing at a time)
  ./fyem photos "<topic>" --project <project> [--n 8]               (free photographs with their credits: NASA, Wikimedia Commons, museums)
  ./fyem library [--add <folder>]                                   (the backgrounds, marks and sounds: what is there; make them from a kit folder)
  ./fyem onboard [--profile <folder>] [--step <id>] [--no-open]     (the visual onboarding: sets the creator's style)
  ./fyem refs [--profile <folder>] [--add <url> ...]               (reference videos: download + measure, then print where to look)
  ./fyem strategy [--profile <folder>] [--check]                   (the onboarding's hand-offs: what the assistant reads and writes, or a check of it)

A project folder holds project.yaml (the video's settings), edit.py (what appears when: photos, clips, doodles, phone ...,
written per video) and, made by the engine: work/ (intermediate files), stems/ (audio stems), Media/ (layer clips for the
XML) and the output folder (MP4 with and without captions, XML, SRT). Every step logs to work/logs/<step>.log."""
import os, sys, subprocess, argparse, time, textwrap
import winpath, tools_path

ENGINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ENGINE)
PY = sys.executable
winpath.refresh()      # Windows only
tools_path.add()       # the editor's own Python / Node / ffmpeg, when the installer had to bring them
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
    ("export", "layer clips + FCP7 XML for Premiere / DaVinci", [["export_layers.py"], ["export_half.py"], ["export_xml.py"]]),
    ("qa", "checks: frames, contact sheets, loudness", [["qa.py"]]),
]
NAMES = [s[0] for s in STEPS]


def storyboard_steps(project, steps):
    """a project with `storyboard: {status: ...}` not yet approved is not rendered: what comes before the render runs, the graphics draw one
    frame per scene, and the creator approves them on ./fyem review -> (the steps to run, True when a storyboard is made at the end)"""
    import storyboard
    project = os.path.abspath(project)
    if storyboard.status(project) in (None, "approved"):
        if os.path.exists(os.path.join(project, "work", ".stills_only")) and {"render", "export", "qa"} & set(steps) and "graphics" not in steps:
            steps = [n for n in NAMES if n in steps or n in ("graphics", "captions")]        # only single frames were drawn: draw them all
        return steps, False
    return [n for n in steps if n not in ("render", "export", "qa")], "graphics" in steps


def run(project, steps):
    project = os.path.abspath(project); work = os.path.join(project, "work")
    asked = steps; steps, board = storyboard_steps(project, steps)
    os.makedirs(os.path.join(work, "logs"), exist_ok=True)
    for d in ("stems",): os.makedirs(os.path.join(project, d), exist_ok=True)
    env = dict(os.environ, FYEM_PROJECT=project, PYTHONPATH=ENGINE + os.pathsep + os.environ.get("PYTHONPATH", ""))
    for name, desc, cmds in STEPS:
        if name not in steps: continue
        cmds = cmds(project) if callable(cmds) else cmds
        e = dict(env)
        if name == "graphics" and board: e["FYEM_STILLS"] = "storyboard"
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
        if name in ("graphics", "captions", "music", "export"):
            for l in open(log, encoding="utf-8", errors="replace"):
                if l.strip().startswith(("HEAD CHECK", "TEXT CHECK", "BUDGET CHECK", "CHIN CHECK", "CAMERA CHECK", "LOOK CHECK", "LIGHT CHECK", "MUSIC CHECK", "XML:")): print("  " + l.strip(), flush=True)
        if name == "graphics":
            mark = os.path.join(work, ".stills_only")
            if board: open(mark, "w").close()
            elif os.path.exists(mark): os.remove(mark)
    if board: make_storyboard(project, env)
    elif set(asked) - set(steps): print("not rendered: the creator has not approved the storyboard yet (./fyem review <project>)", flush=True)


def make_storyboard(project, env):
    import storyboard
    work = os.path.join(project, "work"); log = os.path.join(work, "logs", "storyboard.log"); t0 = time.time()
    print(f"[{time.strftime('%H:%M:%S')}] storyboard    one frame per scene", flush=True)
    with open(log, "w") as fh:
        r = subprocess.run([PY, os.path.join(ENGINE, "compose.py"), "--stills"], cwd=work, env=env, stdout=fh, stderr=subprocess.STDOUT)
    if r.returncode:
        print(textwrap.indent("".join(open(log).readlines()[-15:]), "    ")); raise SystemExit(1)
    scenes = storyboard.collect(work); storyboard.set_status(project, "pending")
    print(f"  ok in {time.time() - t0:.0f} s: {len(scenes)} scenes. NOT RENDERED YET.\nNEXT: ./fyem review {project}  (the creator approves the storyboard or asks for changes),"
          f" then ./fyem run {project} --from graphics", flush=True)


PROJECT_YAML = """# Project settings for one video. Paths are relative to this folder.
name: {name}                    # output files: <name>_final.mp4, <name>_final_no-captions.mp4, <name>.xml
source: {source}                # the creator's video, already cut (other sizes and frame rates: `new` makes a 25 fps copy);
                                # from raw footage: the approved rough cut (./fyem cut, ./fyem review)
assets: {assets}                # photos, screenshots, B-roll clips named by where they go
output: {output}                # where the MP4s, the XML and the SRT go
profile: {profile}              # the creator's style profile (folder with style.yaml)
language: {language}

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


VIDEO_EXT = (".mov", ".mp4", ".m4v", ".mkv", ".avi", ".mts", ".webm", ".3gp")


def _raw_files(paths):
    out = []
    for r in paths:
        r = os.path.abspath(r)
        if os.path.isdir(r):
            out += sorted(os.path.join(r, f) for f in os.listdir(r) if f.lower().endswith(VIDEO_EXT) and not f.startswith("."))
        elif os.path.isfile(r): out.append(r)
        else: raise SystemExit(f"not found: {r}")
    if not out: raise SystemExit("no video files found in " + ", ".join(paths))
    return out


def _wants_storyboard(profile):
    """a creator who chose their storyboard in the onboarding approves one for every video"""
    import yaml
    f = os.path.join(profile, "taste", "storyboard.yaml")
    if not os.path.exists(f): return False
    with open(f, encoding="utf-8") as fh: return bool((yaml.safe_load(fh) or {}).get("choice"))


def _language(args, profile):
    if args.language: return args.language
    import yaml
    st = os.path.join(profile, "style.yaml")
    lang = ((yaml.safe_load(open(st, encoding="utf-8")) or {}).get("language") if os.path.exists(st) else None) or "ro"
    return lang if os.path.exists(os.path.join(ENGINE, "lang", f"{lang}.yaml")) else "ro"


def new(args):
    if bool(args.source) == bool(args.raw):
        raise SystemExit("give --source (a video already cut) or --raw (raw footage: one or more files, or a folder)")
    p = os.path.abspath(args.project); os.makedirs(os.path.join(p, "work"), exist_ok=True)
    rel = lambda x: os.path.relpath(os.path.abspath(x), p).replace("\\", "/")
    y = os.path.join(p, "project.yaml")
    if os.path.exists(y): raise SystemExit(f"{y} exists already")
    import conform
    profile = os.path.abspath(args.profile or os.path.join(ROOT, "profiles", "_template"))
    if args.raw:                                # raw footage: the rough cut comes first (./fyem cut, ./fyem review)
        files = _raw_files(args.raw); src = files[0]
        use = [conform.conform(f, os.path.join(p, "raw")) for f in files]
        source = '""'
    else:
        src = os.path.abspath(args.source)
        use = conform.conform(src, p)           # a phone clip (4K, 30 fps, 4:5 ...) -> a 1080x1920 / 1920x1080 25 fps copy
        source = f'"{rel(use)}"'
    sys.path.insert(0, os.path.join(ENGINE, "onboard")); from materials import finished_dir
    out = args.output or finished_dir(src) or os.path.dirname(src)          # from the creator's folder: "Finished videos" next to it
    text = PROJECT_YAML.format(
        name=args.name or (os.path.splitext(os.path.basename(src))[0].replace(" ", "_") + "_editat"), source=source,
        assets=f'"{rel(args.assets or os.path.dirname(src))}"', output=f'"{rel(out)}"',
        profile=f'"{rel(profile)}"', language=_language(args, profile))
    if _wants_storyboard(profile):
        text += "storyboard: {status: pending}   # the creator approves one frame per scene (./fyem review) before the video is rendered\n"
    if args.raw:
        text += "raw:                            # the raw footage in filming order (a converted copy in raw/ when one was needed)\n"
        text += "".join(f'  - "{rel(u)}"\n' for u in use)
        if args.script: text += f'script: "{rel(args.script)}"          # what the creator meant to say: the last good take of every line stays\n'
        text += "cut: {status: pending}          # the rough cut: ./fyem cut, then ./fyem review; ./fyem run waits until it is approved\n"
    open(y, "w", encoding="utf-8").write(text)
    if not os.path.exists(os.path.join(p, "edit.py")):
        open(os.path.join(p, "edit.py"), "w", encoding="utf-8").write(EDIT_PY.format(name=os.path.basename(p)))
    print("project ready:", p)
    if args.raw: print(f"raw footage: {len(use)} file(s). NEXT: ./fyem cut {args.project}  (the rough cut, for the creator's approval)")


def cut(args):
    p = os.path.abspath(args.project); work = os.path.join(p, "work"); os.makedirs(work, exist_ok=True)
    env = dict(os.environ, FYEM_PROJECT=p, PYTHONPATH=ENGINE + os.pathsep + os.environ.get("PYTHONPATH", ""))
    cmd = [PY, os.path.join(ENGINE, "roughcut.py"), "render" if args.render else "propose"]
    if args.script: cmd += ["--script", os.path.abspath(args.script)]
    if args.fresh: cmd.append("--fresh")
    raise SystemExit(subprocess.run(cmd, cwd=work, env=env).returncode)


def _guard(project):
    """a video from raw footage starts only after the creator approved its rough cut"""
    import yaml
    py = os.path.join(os.path.abspath(project), "project.yaml")
    if not os.path.exists(py): raise SystemExit(f"no project.yaml in {project}: make the project with ./fyem new")
    pj = yaml.safe_load(open(py, encoding="utf-8")) or {}
    if pj.get("raw") and (pj.get("cut") or {}).get("status") != "approved":
        raise SystemExit("the rough cut is not approved yet: ./fyem cut <project> --render, then ./fyem review <project> (the creator approves it)")


def main():
    ap = argparse.ArgumentParser(prog="fyem", description="Framing You Editing Machine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("new"); a.add_argument("project"); a.add_argument("--source"); a.add_argument("--raw", nargs="+"); a.add_argument("--assets")
    a.add_argument("--profile"); a.add_argument("--output"); a.add_argument("--name"); a.add_argument("--script"); a.add_argument("--language")
    k = sub.add_parser("cut"); k.add_argument("project"); k.add_argument("--render", action="store_true"); k.add_argument("--script"); k.add_argument("--fresh", action="store_true")
    v = sub.add_parser("review"); v.add_argument("project"); v.add_argument("--mode", choices=["cut", "storyboard", "final"]); v.add_argument("--no-open", action="store_true")
    sub.add_parser("doctor"); sub.add_parser("update")
    h = sub.add_parser("handmade"); h.add_argument("--profile", default=os.path.join(ROOT, "profiles", "me")); h.add_argument("--quick", action="store_true")
    b = sub.add_parser("run"); b.add_argument("project"); b.add_argument("--from", dest="frm"); b.add_argument("--to"); b.add_argument("--only")
    sub.add_parser("steps")
    e = sub.add_parser("strategy"); e.add_argument("--profile", default=os.path.join(ROOT, "profiles", "me")); e.add_argument("--check", action="store_true")
    d = sub.add_parser("refs"); d.add_argument("--profile", default=os.path.join(ROOT, "profiles", "me")); d.add_argument("--add", nargs="*", default=[])
    n = sub.add_parser("elements"); n.add_argument("--plan", action="store_true"); n.add_argument("--yes", action="store_true"); n.add_argument("--profile", default=os.path.join(ROOT, "profiles", "me"))
    ph = sub.add_parser("photos"); ph.add_argument("query"); ph.add_argument("--project"); ph.add_argument("--n", default="8"); ph.add_argument("--source")
    lb = sub.add_parser("library"); lb.add_argument("--add", metavar="FOLDER")
    m = sub.add_parser("materials"); m.add_argument("--profile", default=os.path.join(ROOT, "profiles", "me")); m.add_argument("--lang", choices=["ro", "en"]); m.add_argument("--enough", metavar="ITEM"); m.add_argument("--set", nargs="+", metavar="KEY=VALUE"); m.add_argument("--no-open", action="store_true"); m.add_argument("--yes", action="store_true")
    c = sub.add_parser("onboard"); c.add_argument("--profile", default=os.path.join(ROOT, "profiles", "me")); c.add_argument("--step"); c.add_argument("--no-open", action="store_true")
    args = ap.parse_args()
    if args.cmd == "steps":
        for n, d, _ in STEPS: print(f"  {n:13s} {d}")
    elif args.cmd == "new": new(args)
    elif args.cmd == "cut": cut(args)
    elif args.cmd == "review":
        sys.path.insert(0, os.path.join(ENGINE, "review")); import server; raise SystemExit(server.main(args.project, args.mode, not args.no_open))
    elif args.cmd == "handmade":                  # the creator's own paper, grain, tape, marks and transitions -> <profile>/handmade/
        prof = os.path.abspath(args.profile)
        if not os.path.isdir(prof): raise SystemExit(f"no profile folder: {prof}")
        sys.path.insert(0, ENGINE); from handmade import make; make.make(prof, quick=args.quick)
    elif args.cmd == "doctor":
        import doctor; raise SystemExit(doctor.main())
    elif args.cmd == "update":
        import update; raise SystemExit(update.main())
    elif args.cmd == "strategy":
        sys.path.insert(0, os.path.join(ENGINE, "onboard")); import strategy; raise SystemExit(strategy.cli(os.path.abspath(args.profile), args.check))
    elif args.cmd == "elements":                  # the client's own designed graphics, rendered on their clip for approval
        sys.path.insert(0, os.path.join(ENGINE, "onboard")); import elements; raise SystemExit(elements.cli(os.path.abspath(args.profile), args.plan, args.yes))
    elif args.cmd == "refs":
        sys.path.insert(0, os.path.join(ENGINE, "onboard")); import refs; raise SystemExit(refs.cli(os.path.abspath(args.profile), args.add))
    elif args.cmd == "photos":
        import photos; raise SystemExit(photos.main([args.query, "--n", args.n] + (["--project", args.project] if args.project else []) + (["--source", args.source] if args.source else [])))
    elif args.cmd == "library":                   # the backgrounds, marks and sounds every creator can use (engine/library.yaml)
        import library; raise SystemExit(library.main(args.add))
    elif args.cmd == "materials":                 # before the page: the creator's files, one thing at a time
        sys.path.insert(0, os.path.join(ENGINE, "onboard")); import materials; raise SystemExit(materials.cli(os.path.abspath(args.profile), args.lang, args.enough, not args.no_open, args.set, yes=args.yes))
    elif args.cmd == "onboard":
        sys.path.insert(0, os.path.join(ENGINE, "onboard")); import server; raise SystemExit(server.main(args.profile, args.step, not args.no_open))
    else:
        if args.only: steps = args.only.split(",")
        else:
            i = NAMES.index(args.frm) if args.frm else 0; j = NAMES.index(args.to) + 1 if args.to else len(NAMES); steps = NAMES[i:j]
        bad = [s for s in steps if s not in NAMES]
        if bad: raise SystemExit(f"unknown step(s): {bad}; see ./fyem steps")
        _guard(args.project)
        run(args.project, steps)


if __name__ == "__main__":
    main()
