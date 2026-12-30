"""./fyem update: brings the editor to the newest version, then runs the installer (new packages, self-checks).

A copy made with git is updated with git. A copy that was downloaded (the usual client install: no git needed) gets the newest archive
of the same public address, written in .fyem-client. Never touched: profiles/ (except the starter _template), projects/, files/ (the
creator's materials and videos), .tools/, .venv/."""
import os, shutil, subprocess, sys, tarfile, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEP = {"profiles", "projects", "files", ".tools", ".venv", ".git", ".update"}


def address(root=ROOT):
    f = os.path.join(root, ".fyem-client")
    if os.path.exists(f):
        for l in open(f, encoding="utf-8"):
            if l.startswith("url:"): return l.split(":", 1)[1].strip()
    return None


def replace(new, root=ROOT):
    """the unpacked archive `new` takes the place of the engine's files; what is the creator's stays"""
    if not os.path.isfile(os.path.join(new, "engine", "cli.py")) or not os.path.isfile(os.path.join(new, ".fyem-client")):
        raise SystemExit("the download is not the editor: nothing was changed")
    old = os.path.join(root, ".update", "old"); shutil.rmtree(old, ignore_errors=True); os.makedirs(old)
    moved = []
    pairs = [(n, n) for n in sorted(os.listdir(new)) if n not in KEEP]
    if os.path.isdir(os.path.join(new, "profiles", "_template")): pairs.append((os.path.join("profiles", "_template"), "_template"))
    try:
        for rel, flat in pairs:
            dst = os.path.join(root, rel)
            if os.path.lexists(dst): shutil.move(dst, os.path.join(old, flat)); moved.append((rel, flat))
            else: moved.append((rel, None))
            os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.move(os.path.join(new, rel), dst)
    except OSError as e:                               # put everything back: a half-updated editor is worse than an old one
        for rel, flat in reversed(moved):
            dst = os.path.join(root, rel)
            if os.path.isdir(dst): shutil.rmtree(dst, ignore_errors=True)
            elif os.path.lexists(dst): os.remove(dst)
            if flat: shutil.move(os.path.join(old, flat), dst)
        raise SystemExit(f"the update stopped ({e}); the editor is as it was before")
    return [r for r, _ in pairs]


def main():
    if os.path.isdir(os.path.join(ROOT, ".git")) and shutil.which("git"):
        r = subprocess.run(["git", "pull", "--ff-only"], cwd=ROOT)
        if r.returncode: raise SystemExit("git pull failed: read the lines above")
    else:
        url = address()
        if not url: raise SystemExit("this copy doesn't say where it came from (.fyem-client has no url:): download the editor again next to it and move profiles/, projects/ and files/ over")
        tmp = os.path.join(ROOT, ".update"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
        print(f"downloading the newest version from {url} ...", flush=True)
        tgz = os.path.join(tmp, "new.tar.gz")
        with urllib.request.urlopen(url + "/archive/refs/heads/main.tar.gz", timeout=60) as r, open(tgz, "wb") as f: shutil.copyfileobj(r, f)
        with tarfile.open(tgz) as t: t.extractall(os.path.join(tmp, "new"), filter="data")
        top = [n for n in os.listdir(os.path.join(tmp, "new"))]
        replace(os.path.join(tmp, "new", top[0]) if len(top) == 1 else os.path.join(tmp, "new"))
        shutil.rmtree(tmp, ignore_errors=True)
    print("updated; checking the install ...", flush=True)
    cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(ROOT, "setup", "install.ps1"), "-Yes"] if os.name == "nt" else ["/bin/zsh", os.path.join(ROOT, "setup", "install.sh"), "--yes"]
    return subprocess.run(cmd, cwd=ROOT).returncode
