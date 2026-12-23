"""Framing You Editing Machine: one engine, one style profile per creator, one project folder per video.

Every engine step runs with the current directory = <project>/work. Settings come from three layers, each one overriding
the one before it:
  1. engine/defaults.yaml          every key the engine knows, with its baseline value
  2. <profile>/style.yaml          the creator's style (made by the onboarding)
  3. <project>/project.yaml        the video: source, assets, output, words to accent, text fixes, per-video overrides
                                   (key `style:` inside project.yaml)
Paths inside style.yaml are relative to the profile folder; paths inside project.yaml are relative to the project folder."""
import os, copy
import yaml

ENGINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ENGINE)
PROJECT = os.path.abspath(os.environ.get("FYEM_PROJECT") or os.path.dirname(os.getcwd()))
WORK = os.path.join(PROJECT, "work")


def _load(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def _merge(a, b):
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def _abs(base, p):
    p = os.path.expanduser(str(p))
    return p if os.path.isabs(p) else os.path.normpath(os.path.join(base, p))


PROJ = _load(os.path.join(PROJECT, "project.yaml"))
PROFILE_DIR = _abs(PROJECT, PROJ["profile"]) if PROJ.get("profile") else os.path.join(ROOT, "profiles", "_template")
SOURCE = _abs(PROJECT, PROJ["source"]) if PROJ.get("source") else None


# ---- the frame: 9:16 (1080x1920) or 16:9 (1920x1080), from the source unless project.yaml sets `format` -----------------
def _probe(path):
    import subprocess
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_side_data=rotation",
                        "-of", "default=nw=1", path], capture_output=True, text=True).stdout
    kv = dict(l.split("=", 1) for l in r.splitlines() if "=" in l)
    w, h = int(kv["width"]), int(kv["height"])
    return (h, w) if kv.get("rotation", "0").lstrip("-") in ("90", "270") else (w, h)


_fmt = str(PROJ.get("format", ""))
if not _fmt and SOURCE and os.path.exists(SOURCE):
    _w, _h = _probe(SOURCE); _fmt = "9:16" if _h > _w else "16:9"
ASPECT = _fmt or "9:16"
W, H = (1080, 1920) if ASPECT == "9:16" else (1920, 1080)
CX, CY = W // 2, H // 2
PORTRAIT = ASPECT == "9:16"
FPS = 25

# style = defaults -> defaults' block for this format -> profile -> profile's block for this format -> project overrides
_D, _P = _load(os.path.join(ENGINE, "defaults.yaml")), _load(os.path.join(PROFILE_DIR, "style.yaml"))
STYLE = _D
import json as _json
_ENV = _json.loads(os.environ.get("FYEM_STYLE", "{}") or "{}")      # previews / onboarding: try a style without editing files
for layer in (_D.get("formats", {}).get(ASPECT, {}), _P, _P.get("formats", {}).get(ASPECT, {}), PROJ.get("style", {}), _ENV):
    STYLE = _merge(STYLE, layer)
LANG = _merge(_load(os.path.join(ENGINE, "lang", f"{PROJ.get('language', STYLE.get('language', 'ro'))}.yaml")), STYLE.get("lang", {}))


def S(path, default=None):
    """style value by dotted path, e.g. S('captions.size')"""
    cur = STYLE
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            if default is not None:
                return default
            raise KeyError(f"style key missing: {path}")
        cur = cur[part]
    return cur


def col(path):
    """a colour from the style as a tuple (PIL wants tuples)"""
    return tuple(int(v) for v in S(path))


def profile_path(p):
    return _abs(PROFILE_DIR, p)


def font(key):
    """font file for a style key under fonts:, e.g. font('caption_regular')"""
    return os.path.join(profile_path(S("fonts.dir")), S(f"fonts.{key}"))


def font_dir():
    return profile_path(S("fonts.dir")) + "/"


# ---- the project -----------------------------------------------------------------------------------------------------
NAME = PROJ.get("name", os.path.basename(PROJECT) + STYLE.get("output", {}).get("suffix", "_editat"))
ASSETS = _abs(PROJECT, PROJ.get("assets", "assets")) + "/"
OUT = _abs(PROJECT, PROJ.get("output", "out"))
MEDIA = _abs(PROJECT, PROJ.get("media", "Media"))           # the clips the XML points to; another folder keeps the clips of a timeline that is already being edited
FIXES = PROJ.get("fixes", [])
SPOKEN = _merge(LANG.get("spoken", {}), PROJ.get("spoken", {}))
ACCENTS = {w: "y" for w in PROJ.get("accents", [])}


def sfx_path(name):
    return os.path.join(profile_path(S("sound.sfx_dir")), name)


def music_path():
    m = PROJ.get("music") or S("music.file")
    return _abs(PROJECT, m) if PROJ.get("music") else os.path.join(profile_path(S("music.dir")), m)
