"""The client's own designed graphics: one HyperFrames composition (HTML) per element in <profile>/elements/, with a transparent page,
rendered here once per set of words and laid over the footage by X.element (behind the speaker's cutout, or in front below the chin).
The contract is in docs/ELEMENTS.md."""
import hashlib, html, json, os, re, shutil, subprocess
import config

VERSION = "hyperframes@0.9.10"
FONT = (".ttf", ".otf", ".woff2")


def info(path):
    """what the page declares: {w, h, dur, vars: {id: default}, id}"""
    with open(path, encoding="utf-8") as f: s = f.read()
    g = lambda k: next(iter(re.findall(rf'data-{k}\s*=\s*["\']([^"\']+)', s)), None)
    m = re.search(r"data-composition-variables\s*=\s*('([^']*)'|\"([^\"]*)\")", s)
    vs = json.loads(html.unescape(m.group(2) or m.group(3) or "[]")) if m else []
    return {"w": int(float(g("width") or 0)), "h": int(float(g("height") or 0)), "dur": float(g("duration") or 0), "id": g("composition-id"),
            "vars": {v["id"]: v.get("default") for v in vs}}


def problems(path, w=None, h=None):
    """what would keep an element from working in a video (also used by `./fyem strategy --check`)"""
    n = os.path.basename(path)
    if not os.path.exists(path): return [f"{n}: the file does not exist"]
    try: i = info(path)
    except (ValueError, KeyError, TypeError) as e: return [f"{n}: data-composition-variables is not valid JSON ({e})"]
    out = []
    with open(path, encoding="utf-8") as f: s = f.read()
    if not i["id"] or f'__timelines["{i["id"]}"]' not in s.replace("'", '"'): out.append(f"{n}: needs data-composition-id and window.__timelines[\"<the same id>\"]")
    if (i["w"], i["h"]) not in ((1080, 1920), (1920, 1080)): out.append(f"{n}: data-width x data-height must be 1080x1920 (9:16) or 1920x1080 (16:9), not {i['w']}x{i['h']}")
    elif w and (i["w"], i["h"]) != (w, h): out.append(f"{n}: made for {i['w']}x{i['h']}, the video is {w}x{h}")
    if not 0.8 <= i["dur"] <= 12: out.append(f"{n}: data-duration must be 0.8-12 s")
    if not i["vars"]: out.append(f"{n}: every text must be a variable (data-composition-variables), so it can say something else in the next video")
    if re.search(r"<video|background\"", s): out.append(f"{n}: no footage inside: the page is transparent, the video goes underneath by itself")
    return out


def stamp(path, variables):
    with open(path, "rb") as f: return hashlib.sha1(f.read() + json.dumps(variables or {}, sort_keys=True, ensure_ascii=False).encode() + VERSION.encode()).hexdigest()[:14]


def _box(mov, w, h, step=2, k=4):
    """((x0, y0, x1, y1) of everything the graphic ever touches, the same without shadows while it rests: the middle third of its time)"""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mov, "-vf", f"select='not(mod(n,{step}))',format=rgba,alphaextract,scale={w // k}:{h // k}:flags=area", "-fps_mode", "vfr",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, h // k, w // k); out = []; n = len(a)
    for lim, pad, fr in ((3, 2, a), (128, 0, a[n // 3:max(n // 3 + 1, 2 * n // 3)])):
        ys, xs = np.where(fr.max(0) > lim)
        if not len(ys): out.append(None); continue
        out.append((max(0, int(xs.min() - pad) * k), max(0, int(ys.min() - pad) * k), min(w, int(xs.max() + 1 + pad) * k), min(h, int(ys.max() + 1 + pad) * k)))
    return out


def render(path, variables, out_dir):
    """-> {mov (cropped, with alpha), x, y, solid: box, dur}; cached in out_dir until the page or its words change"""
    path = os.path.abspath(path); i = info(path); bad = problems(path)
    if bad: raise SystemExit("\n".join(bad))
    unknown = set(variables or {}) - set(i["vars"])
    if unknown: raise SystemExit(f"{os.path.basename(path)}: no variable called {', '.join(sorted(unknown))}; it has {', '.join(i['vars'])}")
    os.makedirs(out_dir, exist_ok=True); base = os.path.join(out_dir, f"{os.path.splitext(os.path.basename(path))[0]}_{stamp(path, variables)}"); meta = base + ".json"
    if os.path.exists(meta) and os.path.exists(base + ".mov"):
        with open(meta, encoding="utf-8") as f: return json.load(f)
    d = os.path.dirname(path); fonts = os.path.join(d, "assets", "fonts"); os.makedirs(fonts, exist_ok=True)
    src = config.STYLE.get("fonts", {}).get("dir") or "fonts"; src = src if os.path.isabs(src) else os.path.join(config.PROFILE_DIR, src)
    for f in os.listdir(src) if os.path.isdir(src) else []:                 # the client's own fonts, as assets/fonts/<file>
        if f.lower().endswith(FONT) and not os.path.exists(os.path.join(fonts, f)): shutil.copy(os.path.join(src, f), os.path.join(fonts, f))
    if not os.path.exists(os.path.join(d, "hyperframes.json")): shutil.copy(os.path.join(config.ENGINE, "ui", "hyperframes.json"), d)
    full = base + "_full.mov"
    vf = base + "_vars.json"
    with open(vf, "w", encoding="utf-8") as f: json.dump(variables or {}, f, ensure_ascii=False)
    r = subprocess.run([shutil.which("npx") or "npx", "--yes", VERSION, "render", d, "-c", os.path.basename(path), "-o", full, "--format", "mov", "--fps", "25", "--variables-file", vf],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode or not os.path.exists(full): raise SystemExit(f"{os.path.basename(path)}: HyperFrames could not render it:\n" + (r.stdout + r.stderr)[-900:])
    box, solid = _box(full, i["w"], i["h"])
    if not box: raise SystemExit(f"{os.path.basename(path)}: nothing is drawn (is the timeline registered, is everything transparent?)")
    x0, y0, x1, y1 = box
    if (x1 - x0) * (y1 - y0) > 0.97 * i["w"] * i["h"]: raise SystemExit(f"{os.path.basename(path)}: it covers the whole frame: html, body and #root must have no background")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", full, "-vf", f"crop={x1 - x0}:{y1 - y0}:{x0}:{y0}", "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", base + ".mov"], check=True)
    os.remove(full); os.remove(vf)
    m = {"mov": base + ".mov", "x": x0, "y": y0, "solid": solid or box, "dur": i["dur"]}
    with open(meta, "w", encoding="utf-8") as f: json.dump(m, f)
    return m
