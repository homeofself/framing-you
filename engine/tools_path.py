"""The programs the installer put inside the editor's folder (.tools/: Python, Node, ffmpeg) come first on the PATH of everything the
engine starts. A computer where they were already installed has no .tools/, and nothing changes there."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def folders(root=ROOT, win=os.name == "nt"):
    t = os.path.join(root, ".tools")
    return [d for d in ((os.path.join(t, "bin"), os.path.join(t, "node")) if win else (os.path.join(t, "bin"), os.path.join(t, "node", "bin"))) if os.path.isdir(d)]


def add(env=os.environ):
    have = env.get("PATH", "").split(os.pathsep); new = [d for d in folders() if d not in have]
    if new: env["PATH"] = os.pathsep.join(new + have)
