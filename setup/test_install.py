"""The install with and without Homebrew, never with a password or git, and ./fyem update: on stand-in programs (nothing is downloaded).
Run: .venv/bin/python setup/test_install.py"""
import hashlib, io, os, shutil, subprocess, sys, tarfile, tempfile, gzip
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, "engine"))
import update, tools_path
from urllib.parse import urlparse
import re

# the list: every program for both systems, a full checksum, a fixed version from a known place
rows = [l.split() for l in open(os.path.join(R, "setup", "tools.txt"), encoding="utf-8") if l.strip() and not l.startswith("#")]
assert sorted((r[0], r[1]) for r in rows) == sorted((s, t) for s in ("mac", "win") for t in ("python", "node", "ffmpeg", "ffprobe") + (("homebrew",) if s == "mac" else ())), rows
for r in rows:
    assert len(r) == 5 and re.fullmatch(r"[0-9a-f]{64}", r[2]), r
    u = urlparse(r[4]); assert u.scheme == "https" and u.netloc in ("github.com", "nodejs.org") and "latest" not in u.path, r

T = tempfile.mkdtemp()
if sys.platform == "darwin":
    ED = os.path.join(T, "My Editor"); os.makedirs(os.path.join(ED, "setup")); SRC = os.path.join(T, "src"); os.makedirs(SRC)     # a space in the path
    for f in ("setup/install.sh", "setup/homebrew.sh", "setup/storage.txt", "setup/what.ro.txt", "setup/what.en.txt", "fyem"): shutil.copy2(os.path.join(R, f), os.path.join(ED, f))

    def script(p, body):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f: f.write("#!/bin/sh\n" + body + "\n")
        os.chmod(p, 0o755)
    base = os.path.realpath(sys.executable)
    script(os.path.join(SRC, "python", "bin", "python3.11"), f'exec "{base}" "$@"')
    script(os.path.join(SRC, "node", "bin", "node"), "echo v22.0.0"); script(os.path.join(SRC, "node", "bin", "npx"), "echo npx")
    lines = []
    for n in ("python", "node"):
        p = os.path.join(SRC, n + ".tar.gz")
        with tarfile.open(p, "w:gz") as t: t.add(os.path.join(SRC, n), arcname=n)
        lines.append((n, p))
    for n in ("ffmpeg", "ffprobe"):
        p = os.path.join(SRC, n + ".gz")
        with gzip.open(p, "wb") as f: f.write(b"#!/bin/sh\necho ' V..... libx264 stand-in'\n")
        lines.append((n, p))

    def listing(broken=None):
        p = os.path.join(T, "tools.txt")
        with open(p, "w") as f:
            for n, q in lines: f.write(f"mac {n} {'0' * 64 if n == broken else hashlib.sha256(open(q, 'rb').read()).hexdigest()} 1 file://{q}\n")
        return p

    def install(broken=None, folder=ED, say=("--yes",)):
        env = {"HOME": T, "FYEM_FREE_GB": "80", "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "FYEM_TOOLS_LIST": listing(broken), "FYEM_TOOLS_ONLY": "1", "FYEM_OWN_TOOLS": "1"}
        r = subprocess.run(["/bin/zsh", os.path.join(folder, "setup", "install.sh"), *say], env=env, capture_output=True, text=True); return r.returncode, r.stdout + r.stderr
    def space(gb): r = subprocess.run(["/bin/zsh", os.path.join(ED, "setup", "install.sh"), "--space"], env={"HOME": T, "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "FYEM_FREE_GB": str(gb)}, capture_output=True, text=True); return r.returncode, r.stdout + r.stderr
    code, out = space(6); assert code and "6 GB free" in out and "Nothing was downloaded" in out and "at least 15 GB" in out, out            # the space is said and checked before any download
    code, out = space(18); assert not code and "It fits" in out and "Downloading" not in out, out
    code, out = space(80); assert not code and "enough space" in out and "takes about 12 GB" in out, out
    # a first install only says what each program does and asks; the same programs in both languages, nothing downloaded
    for say, words in (((), "SAY THIS TO THE PERSON"), (("--what", "ro"), "Ești de acord"), (("--what", "en"), "Do you agree")):
        code, out = install(say=say); assert code == 3 and words in out and "NOTHING IS INSTALLED YET" in out and "Downloading" not in out and "{" not in out and "|" not in out and not os.path.exists(os.path.join(ED, ".tools")) and not os.path.exists(os.path.join(ED, ".venv")), out
        for n in ("Homebrew", "Python", "Node.js", "ffmpeg", "yt-dlp", "Whisper", "MMS", "OpenCV", "HyperFrames"): assert f"• {n}" in out, n
    code, out = install("node"); assert code and "not the expected file" in out and not os.path.exists(os.path.join(ED, ".tools", "node")), out
    code, out = install(); assert not code and "Downloading ffmpeg" in out and "Downloading python" not in out, out        # python was already there
    assert os.path.exists(os.path.join(ED, ".venv", "bin", "python")) and not os.path.exists(os.path.join(ED, ".tools", "download")), out
    code, out = install(); assert not code and "Downloading" not in out, out                                              # safe to run again
    for word in ("brew", "sudo", "password", "xcode"): assert word not in out.lower(), out
    # Homebrew: its window is opened for them, only when the download is the right file; then the missing programs come from it
    PKG = os.path.join(T, "Homebrew.pkg"); open(PKG, "w").write("pkg"); BIN = os.path.join(T, "hb", "bin"); BREW = os.path.join(BIN, "brew")
    def homebrew(sha=None, macos="15.2", say=("--yes",)):
        p = os.path.join(T, "hb.txt"); open(p, "w").write(f"mac homebrew {sha or hashlib.sha256(b'pkg').hexdigest()} 1 file://{PKG}\n")
        r = subprocess.run(["/bin/zsh", os.path.join(ED, "setup", "homebrew.sh"), *say], capture_output=True, text=True,
                           env={"HOME": T, "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "FYEM_TOOLS_LIST": p, "FYEM_BREW": BREW, "FYEM_OPEN": "echo OPENED", "FYEM_MACOS": macos}); return r.returncode, r.stdout + r.stderr
    code, out = homebrew("0" * 64); assert code == 1 and "OPENED" not in out and "not the expected file" in out, out
    code, out = homebrew(macos="14.6"); assert code == 0 and "OPENED" not in out, out
    code, out = homebrew(say=()); assert code == 4 and "OPENED" not in out and "--what" in out, out             # not before they agreed
    code, out = homebrew(); assert code == 3 and "OPENED" in out and "WAITING FOR THE PERSON" in out, out
    script(BREW, f"""case "$1" in --version) echo Homebrew;; install) echo "$3" >> "{T}/asked"; [ "$3" = ffmpeg ] || exit 1
for n in ffmpeg ffprobe; do printf '#!/bin/sh\\necho libx264\\n' > "{BIN}/$n"; chmod +x "{BIN}/$n"; done;; esac""")
    code, out = homebrew(); assert code == 0 and "OPENED" not in out and not os.path.exists(os.path.join(ED, ".tools", "download")), out
    shutil.rmtree(os.path.join(ED, ".tools"))
    r = subprocess.run(["/bin/zsh", os.path.join(ED, "setup", "install.sh"), "--yes"], capture_output=True, text=True, env={"HOME": T, "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "FYEM_TOOLS_LIST": listing(), "FYEM_TOOLS_ONLY": "1", "FYEM_BREW": BREW}); out = r.stdout + r.stderr
    assert not r.returncode and "Homebrew could not install node" in out and "Downloading node" in out and "Downloading ffmpeg" not in out and "ffmpeg (already on this Mac)" in out, out
    code, out = install(); assert not code, out
    MOVED = os.path.join(T, "Moved"); shutil.move(ED, MOVED); shutil.rmtree(os.path.join(MOVED, ".venv", "lib"))
    code, out = install(folder=MOVED); assert not code and "Making the Python environment again" in out, out
    assert tools_path.folders(MOVED, False) == [os.path.join(MOVED, ".tools", "bin"), os.path.join(MOVED, ".tools", "node", "bin")]


# the update keeps what is the creator's and puts everything back when it can't finish
def put(root, name, text="x"):
    p = os.path.join(root, name); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f: f.write(text)
old = os.path.join(T, "old"); new = os.path.join(T, "new")
for n in ("engine/cli.py", "engine/gone.py", ".fyem-client", "profiles/_template/style.yaml", "profiles/me/style.yaml", "projects/a/edit.py", "files/clip.mov", ".tools/bin/ffmpeg"): put(old, n, "old")
for n in ("engine/cli.py", "engine/added.py", ".fyem-client", "profiles/_template/style.yaml", "docs/x.md"): put(new, n, "new")
put(old, ".fyem-client", "made by\nurl: https://example.org/a/b\n"); assert update.address(old) == "https://example.org/a/b"
rd = lambda n: open(os.path.join(old, n)).read()
update.replace(new, old)
assert rd("engine/cli.py") == rd("engine/added.py") == rd("profiles/_template/style.yaml") == rd("docs/x.md") == "new" and not os.path.exists(os.path.join(old, "engine", "gone.py"))
assert rd("profiles/me/style.yaml") == rd("projects/a/edit.py") == rd("files/clip.mov") == rd(".tools/bin/ffmpeg") == "old"
try: update.replace(os.path.join(T, "src") if sys.platform == "darwin" else T, old); raise AssertionError("a wrong download was accepted")
except SystemExit as e: assert "nothing was changed" in str(e)
assert rd("engine/cli.py") == "new"
shutil.rmtree(T, ignore_errors=True)
print("install OK")
