"""The creator's cutout (matte) for every run that needs one: HyperFrames remove-background (u2net; CoreML on Apple Silicon, else
HyperFrames picks CUDA or the processor; style key matte.device)
on matte/<RID>_in.mov -> matte/<RID>_alpha.mov. RUNS_ONLY (space-separated run ids) limits it to those runs."""
import os, glob, platform, shutil, subprocess, sys
import config
ONLY = os.environ.get("RUNS_ONLY", "").split()
HF = config.STYLE.get("tools", {}).get("hyperframes", "hyperframes@0.9.10")
DEV = config.S("matte.device", "auto")
if DEV == "auto" and sys.platform == "darwin" and platform.machine() == "arm64": DEV = "coreml"   # as before on the Mac
NPX = shutil.which("npx") or "npx"        # npx.cmd on Windows: subprocess needs the full name
for f in sorted(glob.glob("matte/*_in.mov")):
    rid = os.path.basename(f)[:-len("_in.mov")]
    if ONLY and rid not in ONLY: continue
    out = f"matte/{rid}_alpha.mov"
    with open(f"matte/{rid}.log", "w") as log:
        r = subprocess.run([NPX, "--yes", HF, "remove-background", os.path.abspath(f), "-o", os.path.abspath(out), "--device", DEV],
                           cwd=config.ROOT, stdout=log, stderr=subprocess.STDOUT)
    print(rid, "done", r.returncode, flush=True)
    if r.returncode: raise SystemExit(f"remove-background failed on {rid}, see matte/{rid}.log")
