"""The part of the install that is the same on every computer. setup/install.sh (Mac) and setup/install.ps1 (Windows) check the
tools, make .venv and then run this with its Python: the packages, yt-dlp, HyperFrames, the self-checks."""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIN = os.name == "nt"
sys.path.insert(0, os.path.join(ROOT, "engine"))
from doctor import HF_VERSION

MARK = "OK " if WIN else "\033[32m\u2713\033[0m"


def ok(what):
    print(f"{MARK} {what}", flush=True)


def run(what, cmd, quiet=False):
    r = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.DEVNULL if quiet else None)
    if r.returncode:
        raise SystemExit(f"X  {what} failed (exit code {r.returncode}). Read the lines above.")


def main():
    pip = [sys.executable, "-m", "pip", "install", "--quiet"]
    print("Installing the Python packages (several minutes the first time) ...", flush=True)
    run("Updating pip", pip + ["--upgrade", "pip"])
    run("Installing the Python packages", pip + ["-r", os.path.join("setup", "requirements.lock.txt")])
    ok("Python packages")
    run("Installing yt-dlp", pip + ["--upgrade", "yt-dlp"])     # reference videos: always the newest (the sites change often), not pinned
    ok("yt-dlp")

    print("Fetching HyperFrames (pinned in the engine) ...", flush=True)
    npx = shutil.which("npx")
    if not npx or subprocess.run([npx, "--yes", HF_VERSION, "--version"], capture_output=True).returncode:
        raise SystemExit("X  Could not fetch HyperFrames (needs Node and, the first time, internet).")
    ok(HF_VERSION.replace("hyperframes@", "HyperFrames "))

    for name, test in (("onboarding", "test_onboard.py"), ("rhythm", "test_rhythm.py"), ("captions", "test_phrases.py"), ("text", "test_legible.py"), ("storyboard", "test_storyboard.py")):
        run(f"The {name} self-check", [sys.executable, os.path.join("setup", test)], quiet=True)
        ok(f"{name} self-check")

    fyem = ".\\fyem.cmd" if WIN else "./fyem"
    print(f"\nInstalled. Next:  {fyem} onboard      (about 40 minutes, once: sets your style)")
    print("The first transcription downloads the speech model (about 3 GB), the first cutout downloads the background-removal model.")
    if WIN:
        print("Without an NVIDIA graphics card both run on the processor: it works, only slower.")


if __name__ == "__main__":
    main()
