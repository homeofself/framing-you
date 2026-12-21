"""./fyem doctor: checks this computer's editor and says, in plain words, what is wrong and how to fix it. The assistant runs it
first whenever something fails (client/AGENTS.md, "When something fails"). Exit code 1 when something must be fixed.

It checks: Python and the editor's own packages, ffmpeg / ffprobe / node / npx / git, the downloaded models (they download on
first use otherwise), free disk space, a OneDrive or too-long folder, that the folder can be written, and where transcription runs."""
import os, sys, re, shutil, subprocess, platform, importlib, glob, json, tempfile

ENGINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ENGINE)
WIN = os.name == "nt"
HF_VERSION = "hyperframes@0.9.10"
rows = []


def ok(what, detail=""): rows.append(("ok", what, detail, ""))
def warn(what, detail, fix=""): rows.append(("note", what, detail, fix))
def bad(what, detail, fix): rows.append(("PROBLEM", what, detail, fix))


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return r.returncode, (r.stdout or r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


INSTALL = r"run the installer again: setup\install.ps1 (Windows) or ./setup/install.sh (Mac)" if WIN else "run the installer again: ./setup/install.sh"


def check_python():
    v = sys.version_info
    if (v.major, v.minor) != (3, 11): bad("Python", f"{platform.python_version()} is running; the editor needs 3.11", INSTALL)
    else: ok("Python", platform.python_version())
    venv = os.path.join(ROOT, ".venv")
    if os.path.normcase(os.path.abspath(sys.prefix)) != os.path.normcase(os.path.abspath(venv)):
        warn("Python environment", f"not the editor's own ({sys.prefix})", "start the editor with ./fyem (Windows: .\\fyem.cmd), which uses .venv")
    mods = ["numpy", "scipy", "cv2", "PIL", "yaml", "soundfile", "librosa", "torch", "torchaudio", "yt_dlp", "pypdf"]
    mods.append("mlx_whisper" if sys.platform == "darwin" and platform.machine() == "arm64" else "faster_whisper")
    missing = []
    for m in mods:
        try: importlib.import_module(m)
        except Exception as e: missing.append(f"{m} ({type(e).__name__}: {str(e)[:80]})")
    if missing:
        dll = any("DLL" in x or "OSError" in x for x in missing)
        bad("Python packages", "cannot load: " + "; ".join(missing),
            ("install Microsoft's Visual C++ runtime: winget install -e --id Microsoft.VCRedist.2015+.x64, restart the computer, then " + INSTALL) if dll and WIN else INSTALL)
    else: ok("Python packages", f"{len(mods)} load")


def check_tools():
    for t, why in (("ffmpeg", "reads and writes every video"), ("ffprobe", "measures the videos"), ("node", "runs HyperFrames (cutout, interface graphics)"),
                   ("npx", "starts HyperFrames"), ("git", "updates the editor")):
        p = shutil.which(t)
        if not p:
            fix = {"ffmpeg": "winget install -e --id Gyan.FFmpeg" if WIN else "brew install ffmpeg",
                   "ffprobe": "it comes with ffmpeg: " + ("winget install -e --id Gyan.FFmpeg" if WIN else "brew install ffmpeg"),
                   "node": "winget install -e --id OpenJS.NodeJS.LTS" if WIN else "brew install node",
                   "npx": "it comes with Node.js: " + ("winget install -e --id OpenJS.NodeJS.LTS" if WIN else "brew install node"),
                   "git": "winget install -e --id Git.Git" if WIN else "xcode-select --install"}[t]
            (bad if t != "git" else warn)(t, f"not found ({why})", fix + ("; then close this window and open a new one" if WIN else ""))
            continue
        if t == "node":
            _, out = run([p, "--version"]); m = re.match(r"v(\d+)", out)
            if m and int(m.group(1)) < 20: bad("node", f"{out} is too old (20 or newer)", "winget upgrade -e --id OpenJS.NodeJS.LTS" if WIN else "brew upgrade node")
            else: ok("node", out)
        elif t == "ffmpeg":
            _, out = run([p, "-version"]); ok("ffmpeg", out.splitlines()[0][:60] if out else p)
        else: ok(t, p)


def size_gb(p):
    return os.path.getsize(p) / 1e9 if os.path.isfile(p) else 0


def check_models():
    home = os.path.expanduser("~")
    hub = os.path.join(os.environ.get("HF_HOME", os.path.join(home, ".cache", "huggingface")), "hub")
    try:
        import yaml
        lang = yaml.safe_load(open(os.path.join(ENGINE, "lang", "ro.yaml"), encoding="utf-8"))["transcribe"]["model"]
    except Exception:
        lang = "mlx-community/whisper-large-v3-mlx"
    if sys.platform == "darwin" and platform.machine() == "arm64":
        repo = lang
    else:
        sys.path.insert(0, ENGINE)
        try:
            import asr
            name = asr.faster_model(lang)
            try:
                from faster_whisper.utils import _MODELS
                repo = _MODELS.get(name, name)
            except Exception:
                repo = f"Systran/faster-whisper-{name}"
        except Exception:
            repo = "Systran/faster-whisper-large-v3"
    d = os.path.join(hub, "models--" + repo.replace("/", "--"))
    if glob.glob(os.path.join(d, "snapshots", "*", "*")): ok("transcription model", repo)
    else: warn("transcription model", f"{repo} is not downloaded yet (about 3 GB)", "it downloads by itself the first time a video is transcribed: keep the internet on")
    th = os.path.join(os.environ.get("TORCH_HOME", os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.join(home, ".cache")), "torch")), "hub", "checkpoints")
    mms = [p for p in glob.glob(os.path.join(th, "*.pt")) if size_gb(p) > 1.0]
    if mms: ok("word-timing model", os.path.basename(mms[0]))
    else: warn("word-timing model", "not downloaded yet (about 1.5 GB)", "it downloads by itself at the first video: keep the internet on")
    u2 = os.path.join(home, ".cache", "hyperframes", "background-removal", "models", "u2net_human_seg.onnx")
    if os.path.isfile(u2): ok("cutout model", "u2net_human_seg")
    else: warn("cutout model", "not downloaded yet", "it downloads by itself at the first cutout: keep the internet on")
    yunet = os.path.join(ROOT, "models", "face_detection_yunet_2023mar.onnx")
    if os.path.isfile(yunet): ok("face model", "YuNet")
    else: bad("face model", "models/face_detection_yunet_2023mar.onnx is missing", "update the editor: git pull (or download it again)")
    npm = shutil.which("npm")
    if npm:
        _, cache = run([npm, "config", "get", "cache"])
        want = HF_VERSION.split("@")[1]; found = []
        for pj in glob.glob(os.path.join(cache.strip(), "_npx", "*", "node_modules", "hyperframes", "package.json")):
            try: found.append(json.load(open(pj, encoding="utf-8")).get("version"))
            except Exception: pass
        if want in found: ok("HyperFrames", want)
        else: warn("HyperFrames", f"{want} is not downloaded yet", "it downloads by itself at the first cutout (npx): keep the internet on")


def check_disk():
    seen = set()
    for where in (ROOT, os.path.expanduser("~")):
        dev = os.stat(where).st_dev
        if dev in seen: continue
        seen.add(dev)
        free = shutil.disk_usage(where).free / 1e9
        if free < 3: bad("disk space", f"{free:.1f} GB free on the disk of {where}", "free at least 10 GB: empty the Trash / Recycle Bin, delete old exports")
        elif free < 10: warn("disk space", f"{free:.1f} GB free on the disk of {where}", "a video needs up to 10 GB while it is made: free some space")
        else: ok("disk space", f"{free:.0f} GB free ({where})")


def check_folder():
    p = os.path.abspath(ROOT)
    if "onedrive" in p.lower():
        bad("folder", f"the editor is inside OneDrive ({p}): files get moved to the cloud and videos fail",
            "move the folder out of OneDrive, e.g. to C:\\Users\\<you>\\FramingYou, and run the installer there")
    elif "icloud" in p.lower() or "mobile documents" in p.lower():
        bad("folder", f"the editor is inside iCloud Drive ({p})", "move the folder to ~/FramingYou and run the installer there")
    elif WIN and len(p) > 80:
        warn("folder", f"a long path ({len(p)} characters): deep files may go over Windows' 260-character limit", "move the folder to C:\\Users\\<you>\\FramingYou")
    else: ok("folder", p)
    for d in (ROOT, os.path.join(ROOT, "profiles")):
        try:
            fd, t = tempfile.mkstemp(dir=d); os.close(fd); os.remove(t)
        except OSError as e:
            bad("write access", f"cannot write in {d} ({type(e).__name__})", "move the folder to your user folder (~/FramingYou) where you can write")
            return
    ok("write access", "the folder can be written")


def check_device():
    if sys.platform == "darwin" and platform.machine() == "arm64":
        ok("transcription runs on", "Apple Silicon (mlx-whisper)"); return
    try:
        sys.path.insert(0, ENGINE); import asr
        dev = asr._device()
        ok("transcription runs on", "the NVIDIA graphics card" if dev == "cuda" else "the processor (a 1-minute video takes a few minutes)")
    except Exception as e:
        warn("transcription device", f"could not check ({type(e).__name__})", "it falls back to the processor by itself")


def main():
    print("Framing You editor: checking this computer\n", flush=True)
    for c in (check_python, check_tools, check_models, check_disk, check_folder, check_device):
        try: c()
        except Exception as e: warn(c.__name__[6:], f"the check itself failed ({type(e).__name__}: {e})")
    for kind, what, detail, fix in rows:
        print(f"{kind:8s} {what}: {detail}")
        if fix: print(f"{'':8s}   fix: {fix}")
    n = sum(1 for r in rows if r[0] == "PROBLEM")
    print("\n" + (f"{n} problem(s) to fix (see 'fix:' above)." if n else "Everything needed is here."), flush=True)
    return 1 if n else 0


if __name__ == "__main__":
    raise SystemExit(main())
