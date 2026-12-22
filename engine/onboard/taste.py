"""Onboarding v4, "understands your style better than you" (docs/ONBOARDING.md): the creator's taste files, their schemas and the logic
of session 2 (the audience profile, the mirror, the storyboard, the eye test). The page and the server call these functions; the AI writes the hand-off files
and checks them with `./fyem strategy --check`; `./fyem strategy --profile <p>` prints the bundle of the hand-off that is due (bundle()).

<profile>/taste/
  evidence/index.json         everything given in session 1, each item with a stable id the AI cites: C01 clip, W01 writing, L01 loved image,
                              D01 disliked image, K01 captions they love, S01 screenshot of a graphic they like, B01 brand file, V01 own best video, R01 reference video
  evidence/<folder>/          writing/ (pasted text, .txt .md .pdf .docx; the extracted text in writing/.text/), love/, dislike/, screenshots/
                              (each image has a small copy in .thumbs/ and its palette and measures in the index)
  evidence/screenshots_sheet.jpg, evidence/images_sheet.jpg     the contact sheets the AI reads (every tile labelled with its id)
  hypotheses.yaml   hand-off 1 (AI)   10-15 statements, each with its evidence; the page adds the answers and the settled contradictions
  storyboard.yaml   hand-off 1 (AI)   the four scenes of their storyboard and the recommended looks (board.py); the page adds the choice
  pairs.yaml        hand-off 2 (AI)   15-20 pairs inside their storyboard choice, each with a prediction the page never shows before the pick
  choices.yaml      the page          every pick with its time, the prediction, the reason when asked, the skipped pairs, the score
  rules.yaml        hand-off 3 (AI)   judgment rules (when / do / because, status, evidence), the signature moves, the never list

Nothing here changes a v3 profile: without taste/ every function returns nothing and compile.py works as before."""
import os, re, io, json, time, copy, html, hashlib, zipfile, datetime, subprocess, unicodedata, urllib.parse
import yaml

HERE = os.path.dirname(os.path.abspath(__file__)); ENGINE = os.path.dirname(HERE); ROOT = os.path.dirname(ENGINE)
TEMPLATE = os.path.join(ROOT, "profiles", "_template")
AXES = ("type", "density", "motion", "sound", "colour")
STATUS = ("confirmed", "inferred", "testing")
ANSWERS = ("true", "false", "change")
KINDS = {"writing": "W", "love": "L", "dislike": "D", "caption": "K", "screenshot": "S"}            # what the client uploads in session 1
FOLDER = {"writing": "writing", "love": "love", "dislike": "dislike", "caption": "captions", "screenshot": "screenshots"}
OTHER = {"clip": "C", "brand": "B", "own_video": "V", "reference_video": "R"}         # indexed from the v3 folders
IMAGE = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".heic", ".heif", ".avif")
TEXT = (".txt", ".md", ".pdf", ".docx")
VIDEO = (".mp4", ".mov", ".m4v", ".mkv", ".webm")
WANT = {"writing": 2, "love": 5, "dislike": 2, "caption": 1, "screenshot": 1}       # the least session 1 asks for (the page says so)
ADVICE = {"writing": (2, 30), "love": (5, 10), "dislike": (2, 3), "caption": (5, 10), "screenshot": (3, 30)}
GRAPHICS = ("none", "banner", "title", "bigstat", "flow", "icon_list", "search", "layout", "look")      # what a preview can draw (previews.edit_py)
N_HYP, N_PAIRS, N_SIGNATURE = (10, 15), (15, 20), (2, 3)
SETTLE_AFTER = 3            # the eye test stops asking about an axis after this many picks in a row on it that matched the prediction


# ---------------------------------------------------------------- small helpers
class _D(yaml.SafeDumper):
    def ignore_aliases(self, data): return True


def dump(d): return yaml.dump(d, Dumper=_D, allow_unicode=True, sort_keys=False, width=140)


def load(path, default=None):
    if not os.path.exists(path): return default
    try:
        with open(path, encoding="utf-8") as f: return yaml.safe_load(f)
    except yaml.YAMLError as e: raise ValueError(f"{os.path.basename(path)} is not valid YAML: {e}")


def save(path, data, head=""):
    os.makedirs(os.path.dirname(path), exist_ok=True); tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: f.write(head + dump(data))
    os.replace(tmp, path)


def read_json(path, default=None):
    if not os.path.exists(path): return default
    with open(path, encoding="utf-8") as f: return json.load(f)


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True); tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def now(): return datetime.datetime.now().isoformat(timespec="seconds")


def merge(a, b):
    out = copy.deepcopy(a or {})
    for k, v in (b or {}).items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def _t(x, lang="ro"):
    if isinstance(x, dict): return x.get(lang) or x.get("ro") or x.get("en") or ""
    return "" if x is None else str(x)


def nm(w):
    w = unicodedata.normalize("NFD", str(w).lower()); return re.sub(r"[^a-z0-9]", "", "".join(c for c in w if not unicodedata.combining(c)))


def secs(x):
    """'0:14', '1:02.5', 14, '14s' -> seconds (None if it is not a time)"""
    if isinstance(x, (int, float)): return float(x)
    m = re.fullmatch(r"\s*(?:(\d+):)?(\d+(?:[.,]\d+)?)\s*s?\s*", str(x or ""))
    return (int(m.group(1) or 0) * 60 + float(m.group(2).replace(",", "."))) if m else None


def mmss(s): s = float(s); return f"{int(s // 60)}:{s % 60:04.1f}"


def tdir(p): return os.path.join(p, "taste")
def edir(p): return os.path.join(p, "taste", "evidence")
def kind_dir(p, kind): return os.path.join(edir(p), FOLDER[kind])
def tfile(p, name): return os.path.join(p, "taste", name)
def is_v4(p): return os.path.isdir(os.path.join(tdir(p), "evidence"))     # not just taste/: the review page writes taste/log.yaml for any profile
def has_results(p):
    """the taste changes something: the storyboard was chosen or the rules are written (an empty taste/ folder changes nothing)"""
    return is_v4(p) and bool(_bd().chosen(p) or (directions(p) or {}).get("choice") or rules(p))


def _bd():
    import board        # board.py imports this module
    return board


def has_evidence(p): return is_v4(p) and bool(index(p, False).get("items") or has_results(p) or os.path.exists(tfile(p, "hypotheses.yaml")))


def prep_dir(p, clip): return os.path.join(p, "test", ".prep", re.sub(r"[^\w.-]+", "_", clip))


def answers_of(p):
    d = read_json(os.path.join(p, "onboarding.json"), {}) or {}; return d.get("answers") or {}


def lang_of(p, a=None):
    a = answers_of(p) if a is None else a; return a.get("A1") if a.get("A1") in ("ro", "en") else "ro"


# ---------------------------------------------------------------- session 1: the evidence
def add_text(p, text, title=None):
    """pasted text -> taste/evidence/writing/<title>-<time>.txt; returns the file name"""
    d = kind_dir(p, "writing"); os.makedirs(d, exist_ok=True)
    base = re.sub(r"[^\w\- ]+", "", (title or "").strip(), flags=re.UNICODE)[:40].strip() or "text"
    name = f"{base}-{time.strftime('%Y%m%d-%H%M%S')}.txt"; n = 1
    while os.path.exists(os.path.join(d, name)): n += 1; name = f"{base}-{time.strftime('%Y%m%d-%H%M%S')}-{n}.txt"
    with open(os.path.join(d, name), "w", encoding="utf-8") as f: f.write(text.strip() + "\n")
    return name


def accepts(kind, name):
    ext = os.path.splitext(name)[1].lower()
    return ext in TEXT if kind == "writing" else ext in IMAGE if kind in ("love", "dislike", "screenshot") else True


def extract_text(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".txt", ".md"):
        with open(path, encoding="utf-8", errors="replace") as f: return f.read()
    if ext == ".pdf":
        from pypdf import PdfReader
        return "\n".join((pg.extract_text() or "") for pg in PdfReader(path).pages[:60])
    if ext == ".docx":
        with zipfile.ZipFile(path) as z: x = z.read("word/document.xml").decode("utf-8", "replace")
        paras = [" ".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p_)) for p_ in x.split("</w:p>")]
        return html.unescape("\n".join(q for q in paras if q.strip()))
    return ""


def _open_image(path, thumb):
    """the image, upright, as RGB; also saves a small jpg (browsers can't show HEIC; the sheets use it)"""
    from PIL import Image, ImageOps
    try:
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    except Exception:                                    # HEIC / AVIF without a Pillow plugin: ffmpeg reads them
        tmp = thumb + ".png"; os.makedirs(os.path.dirname(thumb), exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-frames:v", "1", tmp], check=True)
        im = Image.open(tmp).convert("RGB"); im.load(); os.remove(tmp)
    size = im.size; sm = im.copy(); sm.thumbnail((480, 480)); os.makedirs(os.path.dirname(thumb), exist_ok=True); sm.save(thumb, quality=85)
    return sm, size


def measure_image(im, size=None):
    """palette (k-means, refs.py) and a few plain numbers: brightness, saturation, contrast, warmth (red minus blue), busy (edge density)"""
    import numpy as np
    import refs
    a = np.asarray(im.resize((160, max(1, round(160 * im.height / im.width))))).astype(float)
    lum = (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]) / 255
    mx, mn = a.max(2), a.min(2); sat = (mx - mn) / (mx + 1e-6)
    gx_, gy_ = np.abs(np.diff(lum, axis=1)), np.abs(np.diff(lum, axis=0))
    busy = float(((gx_[:-1, :] + gy_[:, :-1]) > 0.12).mean())
    return {"palette": [[h, s] for h, s in refs._palette(a.astype(np.uint8))], "brightness": round(float(lum.mean()), 3),
            "saturation": round(float(np.median(sat)), 3), "contrast": round(float(lum.std()), 3),
            "warmth": round(float((a[..., 0] - a[..., 2]).mean() / 255), 3), "busy": round(busy, 3),
            "size": list(size or im.size)}


def _clip_info(p, clip):
    """what the clip preparation measured (previews.py): format, pace, pauses, the preview window"""
    j = read_json(os.path.join(prep_dir(p, clip), "prep.json"))
    if not j: return {"prepared": False}
    out = {"prepared": True, "format": j.get("fmt"), "pace": j.get("pace"), "window": j.get("full")}
    return out


def clip_words(p, clip):
    f = os.path.join(prep_dir(p, clip), "work", "words_final.json")
    return read_json(f, []) or []


def index(p, refresh=True):
    """taste/evidence/index.json: every piece of evidence with a stable id (an id is never reused for another file)"""
    f = os.path.join(edir(p), "index.json"); old = read_json(f, {"items": []}) or {"items": []}
    if not refresh: return old
    have = {(it["kind"], it["name"]): it for it in old.get("items", [])}; used = {it["id"] for it in old.get("items", [])} | set(old.get("retired", []))
    def nid(prefix):
        n = 1
        while f"{prefix}{n:02d}" in used: n += 1
        used.add(f"{prefix}{n:02d}"); return f"{prefix}{n:02d}"
    def entry(kind, name, prefix, path=None, sig=None):
        it = have.get((kind, name))
        e = {"id": it["id"] if it else nid(prefix), "kind": kind, "name": name, "added": (it or {}).get("added") or now()}
        if path: e["file"] = os.path.relpath(path, p).replace(os.sep, "/")
        if sig: e["sig"] = sig
        return e, it
    items = []
    for kind, prefix in KINDS.items():
        d = kind_dir(p, kind)
        for name in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            path = os.path.join(d, name)
            if name.startswith(".") or not os.path.isfile(path): continue
            st = os.stat(path); sig = f"{st.st_size}:{int(st.st_mtime)}"
            e, it = entry(kind, name, prefix, path, sig)
            if it and it.get("sig") == sig and not it.get("error"): items.append(it); continue
            try:
                if kind == "writing":
                    text = extract_text(path); tf = os.path.join(d, ".text", name + ".txt"); os.makedirs(os.path.dirname(tf), exist_ok=True)
                    with open(tf, "w", encoding="utf-8") as fh: fh.write(text)
                    e.update(text_file=os.path.relpath(tf, p).replace(os.sep, "/"), words=len(text.split()), excerpt=re.sub(r"\s+", " ", text).strip()[:300])
                    if not text.strip(): e["error"] = "no text found in this file (a scanned PDF? paste the text instead)"
                else:
                    thumb = os.path.join(d, ".thumbs", os.path.splitext(name)[0] + ".jpg"); im, size = _open_image(path, thumb)
                    e.update(thumb=os.path.relpath(thumb, p).replace(os.sep, "/"), measures=measure_image(im, size))
            except Exception as ex:
                e["error"] = str(ex)[-300:]
            items.append(e)
    td = os.path.join(p, "test")                                           # the clips (A3) and what their preparation measured
    for name in sorted(os.listdir(td)) if os.path.isdir(td) else []:
        if name.startswith(".") or not name.lower().endswith(VIDEO): continue
        e, _ = entry("clip", name, OTHER["clip"], os.path.join(td, name)); e.update(_clip_info(p, name)); items.append(e)
    bd = os.path.join(p, "brand")                                          # logo and brand book (A4)
    for name in sorted(os.listdir(bd)) if os.path.isdir(bd) else []:
        if name.startswith("."): continue
        e, _ = entry("brand", name, OTHER["brand"], os.path.join(bd, name)); items.append(e)
    for kind, folder in (("own_video", "viral"), ("reference_video", "refs")):        # B9 and the optional reference videos
        for x in read_json(os.path.join(p, folder, folder + ".json"), []) or []:
            if x.get("state") != "done": continue
            e, _ = entry(kind, x["id"], OTHER[kind])
            sc = x.get("script") or {}
            e.update(title=x.get("title") or x.get("file"), url=x.get("url"), hook=sc.get("hook"), words_per_minute=sc.get("words_per_minute"),
                     sheets=[f"{folder}/{s}" for s in x.get("sheets") or []], palette=[h for h, _ in (x.get("metrics") or {}).get("palette", [])])
            items.append(e)
    now_ids = {e["id"] for e in items}                                     # the id of a removed file is retired, never given to another one
    data = {"updated": now(), "items": items, "retired": sorted(set(old.get("retired", [])) | {it["id"] for it in old.get("items", []) if it["id"] not in now_ids})}
    data["sheets"] = _sheets(p, items, old.get("sheets") or {})
    write_json(f, data)
    return data


def _sheets(p, items, old):
    """the contact sheets: screenshots_sheet.jpg (S01 ...) and images_sheet.jpg (L01 ... loved, D01 ... disliked)"""
    out = {}
    for key, kinds in (("screenshots", ("caption", "screenshot")), ("images", ("love", "dislike"))):
        tiles = [(os.path.join(p, it["thumb"]), it["id"], it["kind"]) for it in items if it["kind"] in kinds and it.get("thumb") and os.path.exists(os.path.join(p, it["thumb"]))]
        dst = os.path.join(edir(p), f"{key}_sheet.jpg"); sig = hashlib.sha1(json.dumps([(t[1], os.path.getsize(t[0])) for t in tiles]).encode()).hexdigest()[:12]
        if not tiles:
            if os.path.exists(dst): os.remove(dst)
            continue
        rel = os.path.relpath(dst, p).replace(os.sep, "/")
        if (old.get(key) or {}).get("sig") != sig or not os.path.exists(dst): _sheet(tiles, dst)
        out[key] = {"file": rel, "sig": sig, "tiles": len(tiles)}
    return out


def _sheet(tiles, out, cols=4, w=300):
    from PIL import Image, ImageDraw
    colour = {"love": (46, 160, 90), "dislike": (214, 69, 65), "screenshot": (255, 214, 0), "caption": (90, 170, 255)}
    ims = []
    for path, label, kind in tiles:
        im = Image.open(path).convert("RGB"); im = im.resize((w, max(1, round(w * im.height / im.width))))
        d = ImageDraw.Draw(im); tag = label + {"love": " LOVE", "dislike": " DISLIKE", "screenshot": "", "caption": " CAPTIONS"}[kind]
        d.rectangle([0, 0, 8 + 8 * len(tag), 22], fill=(0, 0, 0)); d.text((5, 5), tag, fill=colour[kind])
        d.rectangle([0, 0, im.width - 1, im.height - 1], outline=colour[kind], width=3); ims.append(im)
    h = max(i.height for i in ims); rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w + (cols - 1) * 6, rows * h + (rows - 1) * 6), (14, 14, 14))
    for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
    sheet.save(out, quality=86)


def session1_missing(p, a=None):
    """what session 1 still needs: [(kind, have, want)]"""
    a = answers_of(p) if a is None else a; idx = index(p, False); out = []
    n = lambda k: sum(1 for it in idx.get("items", []) if it["kind"] == k and not it.get("error"))
    td = os.path.join(p, "test")
    if not (os.path.isdir(td) and any(f.lower().endswith(VIDEO) and not f.startswith(".") for f in os.listdir(td))): out.append(("clip", 0, 1))
    all_they_have = (read_json(os.path.join(p, "materials.json"), None) or {}).get("enough") or []            # ./fyem materials --enough
    for k, want in WANT.items():
        if n(k) < want and k not in all_they_have: out.append((k, n(k), want))
    return out


# ---------------------------------------------------------------- the context: facts + what was measured
def context(p, a=None):
    """the facts of phase B (matching._ctx) + the speaking pace measured on the clip + the medians of the loved images"""
    import statistics
    import matching as MT
    a = answers_of(p) if a is None else a; c = MT._ctx(a)
    idx = index(p, False).get("items", [])
    clips = [it for it in idx if it["kind"] == "clip" and it.get("pace")]
    c["measured_pace"] = (clips[0]["pace"] or {}).get("pace") if clips else None
    if not c["pace"]: c["pace"] = c["measured_pace"]
    ms = [it["measures"] for it in idx if it["kind"] == "love" and it.get("measures")]
    c["images"] = {k: round(statistics.median(m[k] for m in ms), 3) for k in ("brightness", "saturation", "contrast", "warmth", "busy")} if ms else {}
    return c


def _fcmp(v, expr):
    m = re.fullmatch(r"\s*(<=|>=|<|>|==)\s*(-?\d+(?:\.\d+)?)\s*", str(expr))
    if not m: raise ValueError(f"bad condition: {expr!r}")
    b = float(m.group(2)); return {"<=": v <= b, ">=": v >= b, "<": v < b, ">": v > b, "==": v == b}[m.group(1)]


# ---------------------------------------------------------------- direction recipes (engine/matching_rules.yaml, `recipes:`)
def rules_table():
    import matching as MT
    return MT.load_rules()


def recipes(): return rules_table().get("recipes") or []


def axes_vocab(): return rules_table().get("axes") or {}


def recipe_score(r, c):
    import matching as MT
    s = 0.0
    if r.get("when") and MT.holds(r["when"], c): s += float(r.get("weight", 1))
    if r.get("images") and c.get("images") and all(_fcmp(c["images"].get(k, 0), e) for k, e in r["images"].items()): s += float(r.get("images_weight", 1))
    return s


def apply_picks(a, picks):
    """recipe picks in the v3 vocabulary ({"C1": "serif", "C3@9:16": ..., "C16.pop": "a", "C7": [top]}) -> answers"""
    a = copy.deepcopy(a or {})
    for key, val in (picks or {}).items():
        if "." in key and "@" not in key:
            sid, grp = key.split(".", 1); cur = a.get(sid) if isinstance(a.get(sid), dict) else {}; cur[grp] = val; a[sid] = cur; continue
        sid, scope = key.split("@", 1) if "@" in key else (key, "all")
        st = a.get(sid) if isinstance(a.get(sid), dict) else {}; cur = st.setdefault(scope, {}); a[sid] = st
        if isinstance(val, list): cur["votes"] = {o: "da" for o in val}
        else: cur["pick"] = val
    return a


def _diff(base, new):
    out = {}
    for k, v in new.items():
        if k not in base: out[k] = copy.deepcopy(v)
        elif isinstance(v, dict) and isinstance(base[k], dict):
            d = _diff(base[k], v)
            if d: out[k] = d
        elif v != base[k]: out[k] = copy.deepcopy(v)
    return out


def _rgb(h):
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", str(h or "").strip()); return [int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4)] if m else None


def image_accent(p):
    """the most saturated, mid-bright colour of the loved images' palettes (weighted by share), or None"""
    best = None
    for it in index(p, False).get("items", []):
        if it["kind"] != "love" or not it.get("measures"): continue
        for hx, share in it["measures"]["palette"]:
            r, g, b = _rgb(hx); mx, mn = max(r, g, b), min(r, g, b); sat = (mx - mn) / (mx + 1e-6); lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
            if sat < 0.35 or not 0.25 < lum < 0.95: continue
            score = sat * (0.5 + share)
            if not best or score > best[0]: best = (score, hx)
    return best[1] if best else None


def colour_style(spec, p, a):
    """the colour axis: brand (the A5 colours, nothing to change) | images (accent from the loved images) | mono (accent = text) | {text, accent}"""
    brand = (a or {}).get("A5") or {}; text = _rgb(brand.get("color_text")) or [255, 255, 255]
    if spec in (None, "brand"): return {}
    if spec == "images": acc = _rgb(image_accent(p)); txt = text
    elif spec == "mono": acc, txt = text, text
    elif isinstance(spec, dict): acc, txt = _rgb(spec.get("accent")), _rgb(spec.get("text")) or text
    else: return {}
    if not acc: return {}
    return {"captions": {"color": txt, "accent_color": acc}, "marker": {"color": acc}, "doodles": {"accent": acc}}


def recipe_style(r, p, a):
    """a recipe's picks (per axis, v3 vocabulary) compiled into style overrides per axis: what compile.py would change"""
    import compile as CP
    base, _, _ = CP.compile_all(p, a, taste=False); out = {}
    for ax in AXES:
        picks = (r.get("picks") or {}).get(ax) or {}
        out[ax] = _diff(base, CP.compile_all(p, apply_picks(a, picks), taste=False)[0]) if picks else {}
        out[ax] = merge(out[ax], (r.get("style") or {}).get(ax) or {})
    out["colour"] = merge(out["colour"], colour_style(r.get("colour"), p, a))
    tracks = music_tracks(p)
    if ((r.get("picks") or {}).get("sound") or {}).get("C16.music") == "own" and tracks:      # their own music: the preview plays their first track
        out["sound"] = merge(out["sound"], {"music": {"file": tracks[0]}})
    return out


def music_tracks(p):
    d = os.path.join(p, "music")
    return sorted(f for f in os.listdir(d) if f.lower().endswith((".wav", ".mp3", ".m4a", ".aac", ".flac", ".aif", ".aiff", ".ogg"))) if os.path.isdir(d) else []


def axes_apart(x, y):
    return [ax for ax in AXES if nm(x.get(ax, "")) != nm(y.get(ax, ""))]


def draft_directions(p, a=None, lang=None):
    """three recipes that fit the facts and differ on at least 3 axes, compiled for this profile: the AI's starting point"""
    a = answers_of(p) if a is None else a; lang = lang or lang_of(p, a); c = context(p, a)
    ranked = sorted(enumerate(recipes()), key=lambda ir: (-recipe_score(ir[1], c), ir[0]))
    chosen = []
    for _, r in ranked:
        if all(len(axes_apart(r["axes"], x["axes"])) >= 3 for x in chosen): chosen.append(r)
        if len(chosen) == 3: break
    ev = []
    if c.get("measured_pace"): ev.append(("ritmul tău: " if lang == "ro" else "your pace: ") + str(c["measured_pace"]))
    if c.get("images"): ev.append(("imaginile tale: căldură " if lang == "ro" else "your images: warmth ") + f"{c['images']['warmth']:+.2f}, " + ("încărcare " if lang == "ro" else "busy ") + f"{c['images']['busy']:.2f}")
    out = []
    for i, r in enumerate(chosen):
        out.append({"id": f"D{i + 1}", "name": _t(r.get("label"), lang), "built_from": _t(r.get("built_from"), lang) + (f" ({'; '.join(ev)})" if ev else ""),
                    "axes": dict(r["axes"]), "style": recipe_style(r, p, a), "graphic": copy.deepcopy(r.get("graphic") or {"kind": "banner"}), "recipe": r["id"]})
    return {"directions": out}


def validate_recipes():
    """every recipe names the 5 axes, valid steps/options (the matching check), a known graphic and colour"""
    import matching as MT
    bad = []; rs = recipes()
    if not rs: return ["matching_rules.yaml: no recipes"]
    pseudo = []
    for r in rs:
        if set(r.get("axes") or {}) != set(AXES): bad.append(f"recipe {r.get('id')}: axes must be exactly {', '.join(AXES)}")
        if not _t(r.get("label"), "ro") or not _t(r.get("label"), "en"): bad.append(f"recipe {r.get('id')}: label needs ro and en")
        if not _t(r.get("built_from"), "ro") or not _t(r.get("built_from"), "en"): bad.append(f"recipe {r.get('id')}: built_from needs ro and en")
        bad += _graphic_problems(r.get("graphic"), f"recipe {r.get('id')}")
        import compile as CP
        for ax, st in (r.get("style") or {}).items():
            if ax not in AXES: bad.append(f"recipe {r.get('id')}: style for unknown axis {ax}")
            else: bad += [f"recipe {r.get('id')} style.{ax}: {x}" for x in CP.check_keys(st or {})]
        col = r.get("colour")
        if not (col in (None, "brand", "images", "mono") or (isinstance(col, dict) and _rgb(col.get("accent")))): bad.append(f"recipe {r.get('id')}: colour must be brand | images | mono | {{accent: '#rrggbb'}}")
        for ax, picks in (r.get("picks") or {}).items():
            if ax not in AXES: bad.append(f"recipe {r.get('id')}: picks for unknown axis {ax}"); continue
            pick = {k: v for k, v in picks.items() if not isinstance(v, list)}; vote = {k: v for k, v in picks.items() if isinstance(v, list)}
            pseudo.append({"id": f"{r.get('id')}/{ax}", "why": {"ro": "x", "en": "x"}, "pick": pick, "vote": vote})
        try:
            if r.get("when"): MT.holds(r["when"], MT._ctx({}))
            for k, e in (r.get("images") or {}).items(): _fcmp(0.0, e)
        except Exception as e: bad.append(f"recipe {r.get('id')}: {e}")
    bad += [f"recipe {x}" for x in MT.validate({"rules": pseudo})]
    for x in range(len(rs)):
        for y in range(x + 1, len(rs)):
            if len(axes_apart(rs[x].get("axes") or {}, rs[y].get("axes") or {})) < 2: bad.append(f"recipes {rs[x]['id']} and {rs[y]['id']} are too close (fewer than 2 axes apart)")
    return bad


# ---------------------------------------------------------------- validation of the hand-off files
def _icons():
    src = open(os.path.join(ENGINE, "gx.py"), encoding="utf-8").read()
    return set(re.findall(r'name == "([a-z_]+)"', src))


def _graphic_problems(g, where):
    if g in (None, "none"): return []
    if not isinstance(g, dict) or g.get("kind") not in GRAPHICS: return [f"{where}: graphic.kind must be one of {', '.join(GRAPHICS)}"]
    k = g["kind"]; bad = []
    if k in ("flow", "icon_list"):
        items = g.get("items")
        if items is not None:
            if not isinstance(items, list) or not 1 <= len(items) <= 4: bad.append(f"{where}: graphic.items: 1 to 4 items")
            else:
                icons = _icons()
                for it in items:
                    if not isinstance(it, dict) or it.get("icon") not in icons: bad.append(f"{where}: unknown icon {it.get('icon') if isinstance(it, dict) else it!r} (gx.py has {', '.join(sorted(icons))})")
    if k == "look":
        if g.get("look") not in _bd().looks(): bad.append(f"{where}: graphic.look must be one of {', '.join(_bd().looks())}")
        if g.get("do", "title") not in ("title", "points", "number", "ending"): bad.append(f"{where}: graphic.do must be title | points | number | ending")
        if g.get("do") == "points" and (not isinstance(g.get("items"), list) or not 1 <= len(g["items"]) <= 4): bad.append(f"{where}: graphic.items: 1 to 4 short labels")
        if g.get("do") == "number" and not str(g.get("text") or "").strip(): bad.append(f"{where}: number needs text (a figure they say)")
    if k == "layout":
        if g.get("mode", "split") not in ("split", "top", "green"): bad.append(f"{where}: layout mode must be split | top | green")
        if str(g.get("bg", "dark")) not in ("dark", "light") and not str(g.get("bg", "")).strip(): bad.append(f"{where}: layout bg must be dark | light | a file in backgrounds/")
    if k == "bigstat" and g.get("text") is not None and not str(g.get("text")).strip(): bad.append(f"{where}: bigstat needs text")
    return bad


def _style_problems(st, p, where):
    import compile as CP
    if not isinstance(st, dict): return [f"{where}: style must be a mapping of style.yaml keys"]
    bad = [f"{where}: {x}" for x in CP.check_keys(st)]
    fonts = st.get("fonts") or {}
    for k in ("caption_regular", "caption_accent", "doodle_regular", "doodle_italic"):
        f = fonts.get(k)
        if f and not os.path.exists(os.path.join(p, "fonts", f)): bad.append(f"{where}: fonts.{k} {f} is not in the profile's fonts/ folder")
    pop = (st.get("sound") or {}).get("pop")
    if pop and not any(os.path.exists(os.path.join(d, pop)) for d in (os.path.join(p, "sfx"), os.path.join(TEMPLATE, "sfx"))): bad.append(f"{where}: sound.pop {pop} is not in sfx/")
    mus = (st.get("music") or {}).get("file")
    if mus and not os.path.exists(os.path.join(p, "music", mus)): bad.append(f"{where}: music.file {mus} is not in the profile's music/ folder (no built-in music: only the client's own tracks)")
    return bad


def evidence_ids(p): return {it["id"] for it in index(p, False).get("items", [])}


def validate_hypotheses(h, p):
    bad = []; ids = evidence_ids(p)
    st = (h or {}).get("statements")
    if not isinstance(st, list): return ["hypotheses.yaml: needs `statements:` (a list)"]
    if not N_HYP[0] <= len(st) <= N_HYP[1]: bad.append(f"hypotheses.yaml: {len(st)} statements, want {N_HYP[0]}-{N_HYP[1]}")
    seen = set()
    for i, s in enumerate(st):
        w = f"hypotheses.yaml statement {s.get('id') if isinstance(s, dict) else i + 1}"
        if not isinstance(s, dict): bad.append(f"{w}: must be a mapping"); continue
        if not s.get("id") or s["id"] in seen: bad.append(f"{w}: needs a unique id")
        seen.add(s.get("id"))
        if not _t(s.get("text")).strip(): bad.append(f"{w}: needs text")
        ev = s.get("evidence")
        if not isinstance(ev, list) or not ev: bad.append(f"{w}: needs evidence (a quote, a timestamp, an image)"); continue
        for e in ev:
            if not isinstance(e, dict) or not any(k in e for k in ("quote", "time", "image", "fact")): bad.append(f"{w}: each evidence item is {{quote, source}} | {{time, clip}} | {{image}} | {{fact}}"); continue
            if "time" in e and secs(e["time"]) is None: bad.append(f"{w}: time {e['time']!r} is not m:ss")
            for k in ("image", "source", "clip"):
                if k in e and ids and str(e[k]) not in ids: bad.append(f"{w}: {k} {e[k]} is not an evidence id (taste/evidence/index.json)")
        if s.get("answer") is not None and s["answer"] not in ANSWERS: bad.append(f"{w}: answer must be one of {', '.join(ANSWERS)}")
    for s in st:
        for c in (s.get("contradicts") or []) if isinstance(s, dict) else []:
            if c not in seen: bad.append(f"hypotheses.yaml statement {s.get('id')}: contradicts unknown {c}")
    return bad


def validate_directions(d, p):
    bad = []; ds = (d or {}).get("directions")
    if not isinstance(ds, list) or len(ds) != 3: return ["directions.yaml: needs `directions:` with exactly 3 directions"]
    ids = [x.get("id") for x in ds if isinstance(x, dict)]
    if len(set(ids)) != 3 or None in ids: bad.append("directions.yaml: every direction needs a unique id")
    for x in ds:
        w = f"directions.yaml {x.get('id')}"
        if not _t(x.get("name")).strip(): bad.append(f"{w}: needs a name")
        if not _t(x.get("built_from")).strip(): bad.append(f"{w}: needs built_from (one line: what it was built from)")
        ax = x.get("axes") or {}
        if set(ax) != set(AXES) or not all(str(v).strip() for v in ax.values()): bad.append(f"{w}: axes must name all of {', '.join(AXES)}")
        st = x.get("style") or {}
        if not isinstance(st, dict) or set(st) - set(AXES): bad.append(f"{w}: style is keyed by axis ({', '.join(AXES)})"); continue
        for a_, o in st.items(): bad += _style_problems(o or {}, p, f"{w} style.{a_}")
        bad += _graphic_problems(x.get("graphic"), w)
    for i in range(3):
        for j in range(i + 1, 3):
            x, y = ds[i], ds[j]; apart = [a_ for a_ in axes_apart(x.get("axes") or {}, y.get("axes") or {})
                                         if (x.get("style") or {}).get(a_) != (y.get("style") or {}).get(a_) or (a_ == "density" and x.get("graphic") != y.get("graphic"))]
            if len(apart) < 3: bad.append(f"directions.yaml: {x.get('id')} and {y.get('id')} differ on {len(apart)} axes ({', '.join(apart) or 'none'}): want at least 3, in the labels and in the style")
    ch = (d or {}).get("choice")
    if ch:
        if ch.get("base") not in ids: bad.append("directions.yaml choice: base is not a direction")
        for a_, src in (ch.get("take") or {}).items():
            if a_ not in AXES or src not in ids: bad.append(f"directions.yaml choice: take {a_}: {src} is not valid")
    return bad


def validate_pairs(pr, p, dirs=None):
    bad = []; ps = (pr or {}).get("pairs")
    if not isinstance(ps, list): return ["pairs.yaml: needs `pairs:` (a list)"]
    if not N_PAIRS[0] <= len(ps) <= N_PAIRS[1]: bad.append(f"pairs.yaml: {len(ps)} pairs, want {N_PAIRS[0]}-{N_PAIRS[1]}")
    ch = (dirs or {}).get("choice") or {}
    want = "storyboard" if _bd().chosen(p) else ch.get("base")
    if want and (pr or {}).get("direction") != want: bad.append(f"pairs.yaml: direction must be the chosen one ({want})")
    seen = set()
    for x in ps:
        w = f"pairs.yaml {x.get('id') if isinstance(x, dict) else x!r}"
        if not isinstance(x, dict): bad.append(f"{w}: must be a mapping"); continue
        if not x.get("id") or x["id"] in seen: bad.append(f"{w}: needs a unique id")
        seen.add(x.get("id"))
        if not str(x.get("axis") or "").strip(): bad.append(f"{w}: needs the axis it tests")
        kind = x.get("kind", "ab")
        if kind == "word":
            sent = _t(x.get("sentence")); words = {nm(t) for t in sent.split()}
            if not sent.strip(): bad.append(f"{w}: a word pair needs the sentence")
            if nm(x.get("predict") or "") not in words: bad.append(f"{w}: predict must be one word of the sentence")
            continue
        if kind != "ab": bad.append(f"{w}: kind must be ab or word"); continue
        for side in ("a", "b"):
            s = x.get(side)
            if not isinstance(s, dict) or not _t(s.get("label")).strip(): bad.append(f"{w}: side {side} needs a label"); continue
            bad += _style_problems(s.get("style") or {}, p, f"{w} {side}.style") + _graphic_problems(s.get("graphic"), f"{w} {side}")
        if isinstance(x.get("a"), dict) and isinstance(x.get("b"), dict) and x["a"] == x["b"]: bad.append(f"{w}: the two sides are the same")
        if x.get("predict") not in ("a", "b"): bad.append(f"{w}: predict must be a or b")
    return bad


def validate_rules(r, p):
    bad = []
    if not isinstance(r, dict): return ["rules.yaml: must be a mapping with signature, never, rules"]
    sig = r.get("signature") or []
    if not N_SIGNATURE[0] <= len(sig) <= N_SIGNATURE[1]: bad.append(f"rules.yaml: {len(sig)} signature moves, want {N_SIGNATURE[0]}-{N_SIGNATURE[1]}")
    if not r.get("never"): bad.append("rules.yaml: needs the never list (`never:`)")
    for k, lst in (("signature", sig), ("never", r.get("never") or [])):
        for x in lst:
            if not _t(x.get("text") if isinstance(x, dict) else x).strip(): bad.append(f"rules.yaml {k}: every item needs text")
    rs = r.get("rules")
    if not isinstance(rs, list) or len(rs) < 3: bad.append("rules.yaml: needs at least 3 rules"); rs = rs if isinstance(rs, list) else []
    hyp = {s.get("id") for s in ((load(tfile(p, "hypotheses.yaml"), {}) or {}).get("statements") or []) if isinstance(s, dict)}
    pairs = {x.get("id") for x in ((load(tfile(p, "pairs.yaml"), {}) or {}).get("pairs") or []) if isinstance(x, dict)}
    seen = set()
    for x in rs:
        w = f"rules.yaml rule {x.get('id') if isinstance(x, dict) else x!r}"
        if not isinstance(x, dict): bad.append(f"{w}: must be a mapping"); continue
        if not x.get("id") or x["id"] in seen: bad.append(f"{w}: needs a unique id")
        seen.add(x.get("id"))
        for k in ("when", "do", "because"):
            if not _t(x.get(k)).strip(): bad.append(f"{w}: needs `{k}`")
        if x.get("status") not in STATUS: bad.append(f"{w}: status must be one of {', '.join(STATUS)}")
        ev = x.get("evidence")
        if not isinstance(ev, list) or not ev: bad.append(f"{w}: needs evidence (eye_test:P07, mirror:H03, image:L02, quote:W01, clip:C01@0:14, review:...)")
        else:
            for e in ev:
                m = re.fullmatch(r"(eye_test|mirror|image|quote|clip|writing|fact|review):(.+)", str(e))
                if not m: bad.append(f"{w}: evidence {e!r} must look like eye_test:P07 / mirror:H03 / image:L02"); continue
                if m.group(1) == "eye_test" and pairs and m.group(2) not in pairs: bad.append(f"{w}: no pair {m.group(2)}")
                if m.group(1) == "mirror" and hyp and m.group(2) not in hyp: bad.append(f"{w}: no statement {m.group(2)}")
            if x.get("status") == "confirmed" and not any(str(e).startswith(("eye_test:", "mirror:", "review:")) for e in ev):
                bad.append(f"{w}: confirmed needs the client's own confirmation (eye_test:, mirror: or review:), else it is inferred")
        if x.get("style"): bad += _style_problems(x["style"], p, f"{w} style")
    return bad


def stage(p):
    """where the v4 onboarding of this profile is: {id, text, missing}; ids in order:
    session1 -> audience (their profile, confirmed by them, before anything is designed) -> session1 -> handoff1 -> session2 -> handoff2 -> eyetest -> handoff3 -> elements (-> redo -> elements) -> finish -> done
    (elements, redo: only with screenshots or reference videos; the graphics designed from them, for the client's yes)"""
    if not is_v4(p): return {"id": "v3", "text": "no taste/ folder: a v3 profile"}
    miss = session1_missing(p)
    hyp, dirs = load(tfile(p, "hypotheses.yaml")), load(tfile(p, "directions.yaml"))
    a = answers_of(p)
    if hyp is None and (a.get("B1") or a.get("B3")) and not (a.get("V15") or {}).get("confirmed"):
        return {"id": "audience", "written": not audience_problems(p),
                "text": "waiting for the client: they check their audience profile" if not audience_problems(p) else "AUDIENCE: write strategy.md and strategy.yaml from their facts, before anything is designed"}
    legacy = dirs is not None and not validate_directions(dirs, p)          # a profile from before the storyboard
    if hyp is None or validate_hypotheses(hyp, p) or not (_bd().ready(p) or legacy):
        return {"id": "handoff1" if not miss else "session1", "missing": miss,
                "text": "HAND-OFF 1: write taste/hypotheses.yaml and taste/storyboard.yaml" + (f" (session 1 still misses: {', '.join(f'{k} {h}/{w_}' for k, h, w_ in miss)})" if miss else "")}
    unanswered = [s["id"] for s in hyp["statements"] if s.get("answer") is None]
    if unanswered or conflicts(hyp) or not (_bd().chosen(p) or (legacy and dirs.get("choice"))):
        return {"id": "session2", "text": "waiting for the client: the mirror and their storyboard (session 2)", "unanswered": unanswered}
    pr = load(tfile(p, "pairs.yaml"))
    if pr is None or validate_pairs(pr, p, dirs): return {"id": "handoff2", "text": "HAND-OFF 2: write taste/pairs.yaml inside the chosen direction"}
    if not (load(tfile(p, "choices.yaml"), {}) or {}).get("done"): return {"id": "eyetest", "text": "waiting for the client: the eye test"}
    r = load(tfile(p, "rules.yaml"))
    if r is None or validate_rules(r, p): return {"id": "handoff3", "text": "HAND-OFF 3: write taste/rules.yaml (rules, signature moves, never list)"}
    done = (read_json(os.path.join(p, "onboarding.json"), {}) or {}).get("done")
    if not done and element_sources(p):
        import elements as EL
        d = EL.load(p); xs = [x for x in EL.items(d) if not d.get("skip")]
        if any(x.get("decision") == "change" for x in xs): return {"id": "redo", "text": "REDO: the client asked for changes to their graphics (proposal/proposal.json)"}
        if element_problems(p): return {"id": "handoff3", "text": "HAND-OFF 3, part 2: design their graphics from the screenshots (proposal/proposal.json, elements/)"}
        if any(not x.get("decision") for x in xs): return {"id": "elements", "text": "waiting for the client: their graphics (step V14)"}
    return {"id": "done" if done else "finish", "text": "the taste is complete" + ("" if done else ": the client presses «Finalizează» on the page")}


def element_sources(p):
    """what their own graphics are designed from: the captions and screenshots and the videos they like"""
    return {it["id"] for it in index(p, False).get("items", []) if it["kind"] in ("caption", "screenshot", "reference_video") and not it.get("error")}


def element_problems(p):
    import elements as EL
    return EL.validate(p, EL.load(p), element_sources(p))


def check(p):
    """`./fyem strategy --check` for a v4 profile: every taste file present is valid, and the hand-off that is due is written"""
    if not is_v4(p): return []
    if stage(p)["id"] == "audience": return audience_problems(p)
    bad = []; dirs = None
    if os.path.exists(_bd().path(p)):
        try: bad += _bd().validate(_bd().load(p), p)
        except ValueError as e: bad.append(str(e))
    for name, fn in (("hypotheses.yaml", validate_hypotheses), ("directions.yaml", validate_directions)):
        try:
            d = load(tfile(p, name))
            if name == "directions.yaml": dirs = d
            if d is not None: bad += fn(d, p)
        except ValueError as e: bad.append(str(e))
    for name, fn in (("pairs.yaml", lambda d, p_: validate_pairs(d, p_, dirs)), ("rules.yaml", validate_rules)):
        try:
            d = load(tfile(p, name))
            if d is not None: bad += fn(d, p)
        except ValueError as e: bad.append(str(e))
    st = stage(p)["id"]
    need = {"handoff1": ("hypotheses.yaml", "storyboard.yaml"), "handoff2": ("pairs.yaml",), "handoff3": ("rules.yaml",)}.get(st, ())
    bad += [f"missing: taste/{n} (due now: {st})" for n in need if not os.path.exists(tfile(p, n))]
    if st in ("handoff3", "redo") and os.path.exists(tfile(p, "rules.yaml")) and element_sources(p):
        bad += element_problems(p)
        if st == "redo": bad.append("the client asked for changes: redo those elements, then ./fyem elements --profile " + p)
    try: bad += [f"engine/matching_rules.yaml: {x}" for x in validate_recipes()]
    except Exception as e: bad.append(f"engine/matching_rules.yaml: {e}")
    return bad


# ---------------------------------------------------------------- session 2: the mirror
def conflicts(h):
    """contradictions the AI flagged (`contradicts:`) where the client said true (or "true, but change it") to both, not yet settled"""
    st = {s["id"]: s for s in (h or {}).get("statements") or [] if isinstance(s, dict) and s.get("id")}
    done = {tuple(sorted(x.get("pair") or [])) for x in (h or {}).get("settled") or []}
    out, seen = [], set()
    for s in st.values():
        for c in s.get("contradicts") or []:
            key = tuple(sorted((s["id"], c)))
            if key in seen or key in done or c not in st: continue
            seen.add(key)
            if s.get("answer") in ("true", "change") and st[c].get("answer") in ("true", "change"): out.append(list(key))
    return out


def _ev_view(e, by_id, lang):
    if not isinstance(e, dict): return {"kind": "fact", "text": str(e)}
    note = _t(e.get("note"), lang)
    if "image" in e:
        it = by_id.get(str(e["image"])) or {}
        return {"kind": "image", "id": e["image"], "url": "/" + urllib.parse.quote(it["thumb"]) if it.get("thumb") else None, "note": note, "what": it.get("kind")}
    if "quote" in e:
        it = by_id.get(str(e.get("source"))) or {}
        return {"kind": "quote", "text": _t(e["quote"], lang), "source": e.get("source"), "name": it.get("name") or it.get("title"), "note": note}
    if "time" in e:
        it = by_id.get(str(e.get("clip"))) or next((x for x in by_id.values() if x["kind"] == "clip"), {})
        t = secs(e["time"]) or 0.0
        return {"kind": "time", "label": mmss(t), "t": t, "clip": it.get("name"), "url": f"/clip/{urllib.parse.quote(it['name'])}#t={t:.1f}" if it.get("name") else None, "note": note}
    return {"kind": "fact", "text": note or _t(e.get("fact"), lang)}


def mirror(p, lang="ro"):
    h = load(tfile(p, "hypotheses.yaml"))
    if h is None: return {"ready": False, "statements": [], "conflicts": []}
    bad = validate_hypotheses(h, p)
    by_id = {it["id"]: it for it in index(p, False).get("items", [])}; st = []
    for s in h.get("statements") or []:
        if not isinstance(s, dict): continue
        st.append({"id": s.get("id"), "text": _t(s.get("text"), lang), "axis": s.get("axis"), "answer": s.get("answer"), "note": s.get("note", ""),
                   "evidence": [_ev_view(e, by_id, lang) for e in s.get("evidence") or []], "contradicts": s.get("contradicts") or []})
    txt = {s["id"]: s["text"] for s in st}
    return {"ready": not bad, "problems": bad, "statements": st, "settled": h.get("settled") or [],
            "conflicts": [{"pair": c, "texts": [txt.get(c[0]), txt.get(c[1])]} for c in conflicts(h)],
            "answered": sum(1 for s in st if s["answer"]), "total": len(st)}


def answer(p, sid, value, note=""):
    if value not in ANSWERS: raise ValueError("answer must be true, false or change")
    f = tfile(p, "hypotheses.yaml"); h = load(f) or {}
    for s in h.get("statements") or []:
        if s.get("id") == sid:
            s["answer"] = value; s["note"] = note or ""; s["answered_at"] = now(); break
    else: raise KeyError(sid)
    h["settled"] = [x for x in h.get("settled") or [] if sid not in (x.get("pair") or [])]      # a changed answer reopens its contradictions
    save(f, h, "# hand-off 1 (AI): the mirror statements. The page adds `answer` (true | false | change), `note` and `settled`.\n")
    return h


def settle(p, pair, keep, note=""):
    f = tfile(p, "hypotheses.yaml"); h = load(f) or {}
    if keep not in (pair or []) and keep != "both": raise ValueError("keep must be one of the pair, or both")
    h.setdefault("settled", []).append({"pair": sorted(pair), "keep": keep, "note": note or "", "at": now()})
    save(f, h, "# hand-off 1 (AI): the mirror statements. The page adds `answer` (true | false | change), `note` and `settled`.\n")
    return h


# ---------------------------------------------------------------- session 2: the directions
def directions(p):
    d = load(tfile(p, "directions.yaml"))
    return d if isinstance(d, dict) else None


def choose(p, base, take=None):
    f = tfile(p, "directions.yaml"); d = load(f) or {}; ids = [x.get("id") for x in d.get("directions") or []]
    take = {a_: s for a_, s in (take or {}).items() if s and s != base}
    if base not in ids or any(a_ not in AXES or s not in ids for a_, s in take.items()): raise ValueError("unknown direction or axis")
    d["choice"] = {"base": base, "take": take, "at": now()}
    save(f, d, "# hand-off 1 (AI): three directions. The page adds `choice` (base + axes taken from another direction).\n")
    return d


def direction_spec(d, choice=None):
    """(style overrides, graphic) of a direction, or of a choice that mixes parts of two (graphic follows the density axis)"""
    by = {x["id"]: x for x in (d or {}).get("directions") or []}
    if choice is None: return {}, None
    if isinstance(choice, str): choice = {"base": choice}
    base = choice.get("base"); take = choice.get("take") or {}; st = {}
    for ax in AXES: st = merge(st, ((by.get(take.get(ax, base)) or {}).get("style") or {}).get(ax) or {})
    g = (by.get(take.get("density", base)) or {}).get("graphic")
    return st, g


def chosen_spec(p):
    """(style, graphic) the eye test stays inside: their storyboard choice (or, in an older profile, the chosen direction)"""
    B = _bd(); ch = B.chosen(p)
    if ch:
        g = B.graphics(B.load(p), ch["graphics"], ch.get("amount"))
        first = next((dict(x, at=s["at"]) for s in g for x in s["draw"] if x["kind"] != "layout"), {"kind": "none"})
        return B.style_of(p, ch), first
    d = directions(p)
    return direction_spec(d, (d or {}).get("choice")) if d and d.get("choice") else ({}, None)


# ---------------------------------------------------------------- session 2: the eye test
def _choices(p): return load(tfile(p, "choices.yaml"), {}) or {}


def _save_choices(p, c):
    save(tfile(p, "choices.yaml"), c, "# the eye test (written by the page): every pick, its time, the prediction, the reason when it was asked, the score.\n")


def pairs(p):
    pr = load(tfile(p, "pairs.yaml"))
    return pr if isinstance(pr, dict) else None


def settled_axes(picks):
    out, by = set(), {}
    for x in picks: by.setdefault(x["axis"], []).append(x["hit"])
    for ax, hits in by.items():
        if len(hits) >= SETTLE_AFTER and all(hits[-SETTLE_AFTER:]): out.add(ax)
    return out


def score(c, lang="ro"):
    picks = c.get("picks") or []; n = sum(1 for x in picks if x["hit"]); m = len(picks)
    return {"hits": n, "of": m, "text": {"ro": f"Am prezis {n} din cele {m} alegeri ale tale." if m != 1 else f"Am prezis {n} din alegerea ta.",
                                         "en": f"I predicted {n} of your {m} choices." if m != 1 else f"I predicted {n} of your 1 choice."}}


def eye_next(p):
    """the next pair to ask (skipping, and recording, pairs on an axis that is settled), or None when the test is done"""
    pr = pairs(p) or {}; c = _choices(p); picked = {x["pair"] for x in c.get("picks") or []}; skipped = {x["pair"] for x in c.get("skipped") or []}
    settled = settled_axes(c.get("picks") or []); changed = False
    for x in pr.get("pairs") or []:
        if x["id"] in picked or x["id"] in skipped: continue
        if x.get("axis") in settled:
            c.setdefault("skipped", []).append({"pair": x["id"], "axis": x["axis"], "reason": f"axis settled: {SETTLE_AFTER} picks in a row matched the prediction"}); changed = True; continue
        if changed: _save_choices(p, c)
        return x
    if not c.get("done") and (pr.get("pairs") or []):
        c["done"] = True; c["score"] = score(c); c["finished_at"] = now(); changed = True
    if changed: _save_choices(p, c)
    return None


def _public(x, lang):
    """a pair as the page sees it: no prediction, no reason"""
    out = {"id": x["id"], "axis": x.get("axis"), "kind": x.get("kind", "ab"), "question": _t(x.get("question"), lang)}
    if out["kind"] == "word": out["words"] = _t(x.get("sentence"), lang).split()
    else: out.update({s: {"label": _t((x.get(s) or {}).get("label"), lang)} for s in ("a", "b")})
    return out


def eye_state(p, lang="ro"):
    pr = pairs(p); d = directions(p) or {}
    if pr is None: return {"ready": False, "pairs": []}
    bad = validate_pairs(pr, p, d)
    if bad: return {"ready": False, "problems": bad, "pairs": []}
    nxt = eye_next(p); c = _choices(p)
    return {"ready": True, "pairs": [_public(x, lang) for x in pr.get("pairs") or []], "current": nxt["id"] if nxt else None,
            "picked": [x["pair"] for x in c.get("picks") or []], "skipped": [x["pair"] for x in c.get("skipped") or []],
            "settled": sorted(settled_axes(c.get("picks") or [])), "done": bool(c.get("done")), "score": score(c, lang) if c.get("done") else None}


def pick(p, pid, choice, seconds=None, lang="ro"):
    pr = pairs(p) or {}; x = next((q for q in pr.get("pairs") or [] if q.get("id") == pid), None)
    if not x: raise KeyError(pid)
    nxt_ = eye_next(p)
    if not nxt_ or nxt_["id"] != pid: raise ValueError("this is not the pair being asked (already picked, or its axis is settled)")
    c = _choices(p); kind = x.get("kind", "ab")
    if kind == "ab" and choice not in ("a", "b"): raise ValueError("pick a or b")
    hit = (nm(choice) == nm(x.get("predict"))) if kind == "word" else (choice == x.get("predict"))
    d = directions(p) or {}
    c.setdefault("direction", (d.get("choice") or {}))
    c.setdefault("picks", []).append({"pair": pid, "axis": x.get("axis"), "kind": kind, "pick": choice, "predict": x.get("predict"), "hit": hit,
                                      "seconds": round(float(seconds), 2) if seconds is not None else None, "at": now()})
    _save_choices(p, c); nxt = eye_next(p); c = _choices(p)
    return {"hit": hit, "ask_why": not hit, "predicted": x.get("predict"), "next": nxt["id"] if nxt else None, "done": bool(c.get("done")),
            "settled": sorted(settled_axes(c.get("picks") or [])), "score": score(c, lang)}


def why(p, pid, text):
    c = _choices(p)
    for x in c.get("picks") or []:
        if x["pair"] == pid:
            if x["hit"]: raise ValueError("why is asked only when the prediction was wrong")
            x["why"] = (text or "").strip(); _save_choices(p, c); return x
    raise KeyError(pid)


# ---------------------------------------------------------------- hand-off 3 -> the profile
def rules(p):
    r = load(tfile(p, "rules.yaml")); return r if isinstance(r, dict) else None


def style_overrides(p):
    """what the taste adds to style.yaml, in order: their storyboard choice, the sides picked in the eye test, the plain values of
    the rules that are confirmed or inferred (never `testing`) -> (style dict, notes)"""
    if not is_v4(p): return {}, []
    st, notes = {}, []
    d = directions(p)
    if _bd().chosen(p):
        st = _bd().style_of(p, _bd().chosen(p)); notes.append("storyboard " + ", ".join(f"{k} {v}" for k, v in _bd().chosen(p).items()))
    elif d and d.get("choice") and not validate_directions(d, p):
        st, _g = direction_spec(d, d["choice"]); notes.append(f"direction {d['choice']['base']}" + (f" + {d['choice']['take']}" if d["choice"].get("take") else ""))
    pr = pairs(p) or {}; byp = {x.get("id"): x for x in pr.get("pairs") or []}
    for x in _choices(p).get("picks") or []:
        q = byp.get(x["pair"])
        if q and x.get("kind", "ab") == "ab" and (q.get(x["pick"]) or {}).get("style"): st = merge(st, q[x["pick"]]["style"])
    r = rules(p)
    if r and not validate_rules(r, p):
        for x in r.get("rules") or []:
            if x.get("style") and x.get("status") in ("confirmed", "inferred"): st = merge(st, x["style"]); notes.append(f"rule {x['id']}")
    return st, notes


def brief(p, lang="ro"):
    """the taste in brief.yaml: where the files are and what they say in numbers"""
    if not is_v4(p): return None
    h = load(tfile(p, "hypotheses.yaml"), {}) or {}; d = directions(p) or {}; c = _choices(p); r = rules(p) or {}
    ans = [s.get("answer") for s in h.get("statements") or [] if isinstance(s, dict)]
    by = {x["id"]: x for x in d.get("directions") or []}; ch = d.get("choice") or {}
    return {"files": "taste/ (hypotheses, storyboard, pairs, choices, rules) + taste/evidence/index.json",
            "storyboard": _bd().chosen(p),
            "mirror": {k: ans.count(k) for k in ANSWERS} if ans else None,
            "direction": {"base": ch.get("base"), "name": _t((by.get(ch.get("base")) or {}).get("name"), lang), "take": ch.get("take") or {},
                          "axes": {ax: (by.get((ch.get("take") or {}).get(ax, ch.get("base"))) or {}).get("axes", {}).get(ax) for ax in AXES}} if ch else None,
            "eye_test": c.get("score"),
            "signature": [_t(x.get("text") if isinstance(x, dict) else x, lang) for x in r.get("signature") or []],
            "never": [_t(x.get("text") if isinstance(x, dict) else x, lang) for x in r.get("never") or []],
            "rules": [{"id": x.get("id"), "status": x.get("status")} for x in r.get("rules") or []]}


def constitution(p, lang="ro", style=None):
    """the taste constitution, as markdown lines for the document: signature, rules, never list, look and sound"""
    r = rules(p)
    if not r: return []
    ro = lang == "ro"; L = ["## " + ("Constituția gustului meu" if ro else "My taste constitution"), ""]
    L += [("_Regulile după care se editează orice video al meu, cu dovezile lor. Orice asistent AI le poate aplica: „când X, fă Y, pentru că Z”._" if ro
           else "_The rules any video of mine is edited by, with their evidence. Any AI assistant can apply them: “when X, do Y, because Z”._"), ""]
    c = _choices(p)
    if c.get("score"): L += [f"**{'Testul de ochi' if ro else 'The eye test'}:** {_t(c['score']['text'], lang)}", ""]
    L += ["### " + ("Semnătura (ce face un video recunoscut ca al meu, fără logo)" if ro else "Signature (what makes a video mine without a logo)"), ""]
    for x in r.get("signature") or []:
        x = x if isinstance(x, dict) else {"text": x}
        L.append(f"- {_t(x.get('text'), lang)}" + (f" _({', '.join(map(str, x['evidence']))})_" if x.get("evidence") else ""))
    L += ["", "### " + ("Regulile" if ro else "The rules"), ""]
    lab = {"confirmed": "confirmată" if ro else "confirmed", "inferred": "dedusă" if ro else "inferred", "testing": "în test" if ro else "testing"}
    for stt in STATUS:
        for x in [x for x in r.get("rules") or [] if x.get("status") == stt]:
            L += [f"- **{x.get('id')}** ({lab[stt]}) — " + (f"**când** {_t(x.get('when'), lang)} → {_t(x.get('do'), lang)}, **pentru că** {_t(x.get('because'), lang)}" if ro
                  else f"**when** {_t(x.get('when'), lang)} → {_t(x.get('do'), lang)}, **because** {_t(x.get('because'), lang)}")
                  + (f" _(" + ", ".join(map(str, x.get("evidence") or [])) + ")_" if x.get("evidence") else "")]
    L += ["", "### " + ("Niciodată" if ro else "Never"), ""]
    for x in r.get("never") or []:
        x = x if isinstance(x, dict) else {"text": x}
        L.append(f"- {_t(x.get('text'), lang)}" + (f" _({', '.join(map(str, x['evidence']))})_" if x.get("evidence") else ""))
    L += ["", "### " + ("Cum arată" if ro else "Look"), ""]
    if r.get("look"): L += [_t(r["look"], lang), ""]
    d = directions(p) or {}; ch = d.get("choice") or {}; by = {x["id"]: x for x in d.get("directions") or []}
    sb = _bd().chosen(p)
    if sb:
        L.append(f"- Storyboard: " + " · ".join(f"{_t(c_['label'], lang)}: **{_t((_bd().option(c_['id'], sb[c_['id']]) or {}).get('label'), lang)}**" for c_ in _bd().categories()))
    elif ch:
        axes = {ax: (by.get((ch.get("take") or {}).get(ax, ch["base"])) or {}).get("axes", {}).get(ax) for ax in AXES}
        L.append(f"- {'Direcția' if ro else 'Direction'}: **{_t((by.get(ch['base']) or {}).get('name'), lang)}**" + (f" + {', '.join(f'{a_} {s}' for a_, s in ch.get('take', {}).items())}" if ch.get("take") else "")
                 + " — " + ", ".join(f"{a_}: {v}" for a_, v in axes.items()))
    if style:
        f, cap = style.get("fonts") or {}, style.get("captions") or {}
        hx = lambda c_: "#%02x%02x%02x" % tuple(c_) if isinstance(c_, list) and len(c_) == 3 else str(c_)
        L.append(f"- {'Litere' if ro else 'Type'}: {f.get('caption_regular')} / {'accent' if ro else 'accent'} {f.get('caption_accent')}; "
                 + (f"{'subtitrări' if ro else 'captions'} {cap.get('mode', 'words')}, {'accent' if ro else 'accent'} {cap.get('accent_style', 'italic')}"))
        L.append(f"- {'Culori' if ro else 'Colours'}: text {hx(cap.get('color'))}, accent {hx(cap.get('accent_color'))}")
        L.append(f"- {'Mișcare' if ro else 'Motion'}: {'intrare' if ro else 'entrance'} {(style.get('photos') or {}).get('enter', 'pop')}, zoom {(style.get('rhythm') or {}).get('key_zoom', 'none')}")
    L += ["", "### " + ("Cum sună" if ro else "Sound"), ""]
    if r.get("sound"): L += [_t(r["sound"], lang), ""]
    if style:
        pr_ = style.get("preferences") or {}
        L.append(f"- pop: {(style.get('sound') or {}).get('pop')}, {'cât de des' if ro else 'how often'}: {pr_.get('pop_density', 'rare')}")
        L.append(f"- {'muzică' if ro else 'music'}: " + ({"own": "folderul meu (music/)" if ro else "my own folder (music/)"}.get(pr_.get("music_choice"), "fără" if ro else "none")))
    return L + [""]


# ---------------------------------------------------------------- the hand-off bundle (./fyem strategy --profile <p>)
def _clip_lines(p, it, lang):
    out = [f"- **{it['id']}** clip `{os.path.join(p, it['file'])}`" + (f" — {it.get('format')}" if it.get("format") else "")
           + (f", {(it.get('pace') or {}).get('words_per_minute')} wpm ({(it.get('pace') or {}).get('pace')}), {(it.get('pace') or {}).get('pauses_over_0_6s')} pauses > 0.6 s" if it.get("pace") else "")]
    if not it.get("prepared"): return out + ["  (not prepared yet: the page prepares it in the background; run the bundle again in a few minutes for the transcript)"]
    words = clip_words(p, it["name"])
    if words:
        sent, cur, t0 = [], [], None
        for i, w in enumerate(words):
            if t0 is None: t0 = w["s"]
            cur.append(w["w"]); gap = (words[i + 1]["s"] - w["e"]) if i + 1 < len(words) else 9
            if re.search(r"[.?!…]$", w["w"]) or gap > 0.6:
                sent.append(f"  [{mmss(t0)}] " + " ".join(cur) + (f"  ⟨pause {gap:.1f} s⟩" if 0.6 < gap < 9 else "")); cur, t0 = [], None
        out += ["  transcript with times (pauses over 0.6 s marked):", ""] + sent[:400] + [""]
    win = it.get("window")
    if win:
        ww = [w for w in words if w["s"] >= win["t0"] - 0.01 and w["e"] <= win["t1"] + 0.01]
        out += [f"  **preview window** {mmss(win['t0'])}–{mmss(win['t1'])} ({win['t1'] - win['t0']:.1f} s): every direction and pair renders on it; "
                "a graphic's `at:` is a word spoken in it:", "  " + " ".join(f"{w['w']}@{w['s'] - win['t0']:.1f}" for w in ww), ""]
    return out


def _log_lines(p):
    """the reactions the review page saved to taste/log.yaml (docs/PLAN_V4.md §6): rule candidates the assistant weighs"""
    try: log = load(tfile(p, "log.yaml"), []) or []
    except Exception as e: return [f"## Reactions on finished videos", "", f"taste/log.yaml can't be read: {e}", ""]
    new = [x for x in log if isinstance(x, dict) and x.get("status") == "candidate"] if isinstance(log, list) else []
    if not new: return []
    L = ["## Reactions on finished videos (taste/log.yaml, status: candidate)", ""]
    for x in new:
        what = "; ".join(f"{e.get('kind')} «{e.get('label')}»" for e in x.get("on_screen") or [] if isinstance(e, dict))
        L.append(f"- {x.get('date')} {x.get('project')} at {x.get('t')} s: {x.get('reaction') or 'note'}" + (f" — {x['note']}" if x.get("note") else "") + (f" (on screen: {what})" if what else ""))
    return L + ["", "A reaction that repeats 3 times, or that the client accepts, becomes a `confirmed` rule in taste/rules.yaml with evidence `review:<project>@<seconds>`. "
                    "Tell the client what you will do by default from now on; they can say no. Then set those entries to `status: applied`. "
                    "New rules reach style.yaml and the document when the client presses Finalize in `./fyem onboard` again.", ""]


def bundle(p, lang=None):
    """the taste part of `./fyem strategy`: the evidence, the stage, and what to write now"""
    if not is_v4(p): return "\n".join([""] + _log_lines(p)) if _log_lines(p) else ""
    a = answers_of(p); lang = lang or lang_of(p, a); idx = index(p); items = idx.get("items", []); st = stage(p)
    L = ["", "# TASTE (onboarding v4)", "", f"**Stage: {st['text']}**", ""]
    L += ["## Evidence (taste/evidence/index.json; cite these ids)", ""]
    for it in items:
        if it["kind"] == "clip": L += _clip_lines(p, it, lang)
    for it in [x for x in items if x["kind"] == "writing"]:
        txt = ""
        if it.get("text_file") and os.path.exists(os.path.join(p, it["text_file"])):
            with open(os.path.join(p, it["text_file"]), encoding="utf-8") as fh: txt = fh.read()
        L += [f"- **{it['id']}** writing `{os.path.join(p, it['file'])}` ({it.get('words', 0)} words)" + (f" ERROR: {it['error']}" if it.get("error") else ""), "",
              "> " + re.sub(r"\n+", "\n> ", txt.strip()[:6000]) + (" […]" if len(txt) > 6000 else ""), ""]
    for kind, title in (("love", "images they love"), ("dislike", "things they dislike (the never list starts here)"), ("caption", "captions they love (follow these for the captions)"), ("screenshot", "screenshots of graphics they like (the main reference)")):
        xs = [x for x in items if x["kind"] == kind]
        if not xs: continue
        L += [f"### {title}", ""]
        for it in xs:
            m = it.get("measures") or {}
            L.append(f"- **{it['id']}** `{os.path.join(p, it['file'])}`" + (f" — palette {' '.join(h for h, _ in m.get('palette', []))}; brightness {m.get('brightness')}, saturation {m.get('saturation')}, "
                                                                          f"contrast {m.get('contrast')}, warmth {m.get('warmth'):+}, busy {m.get('busy')}" if m else "") + (f" ERROR: {it['error']}" if it.get("error") else ""))
        L.append("")
    for key, what in (("images", "loved + disliked images"), ("screenshots", "screenshots")):
        sh = (idx.get("sheets") or {}).get(key)
        if sh: L += [f"**Contact sheet ({what}) — read it:** `{os.path.join(p, sh['file'])}`", ""]
    for it in [x for x in items if x["kind"] in ("brand", "own_video", "reference_video")]:
        L.append(f"- **{it['id']}** {it['kind'].replace('_', ' ')}: " + (f"`{os.path.join(p, it['file'])}`" if it.get("file") else f"{it.get('title')} {it.get('url') or ''}")
                 + (f" — hook «{it['hook']}», {it.get('words_per_minute')} wpm" if it.get("hook") else "") + (f"; sheets: {', '.join(os.path.join(p, s) for s in it.get('sheets') or [])}" if it.get("sheets") else ""))
    c = context(p, a)
    L += ["", "**Measured context:** " + json.dumps({k: c[k] for k in ("measured_pace", "images", "length", "content", "platforms", "domain") if k in c}, default=sorted, ensure_ascii=False), ""]
    fonts = sorted(f for f in os.listdir(os.path.join(p, "fonts")) if f.lower().endswith((".ttf", ".otf"))) if os.path.isdir(os.path.join(p, "fonts")) else []
    music = sorted(f for f in os.listdir(os.path.join(p, "music")) if not f.startswith(".")) if os.path.isdir(os.path.join(p, "music")) else []
    L += [f"**Fonts in the profile:** {', '.join(fonts) or '(none)'}", f"**Music (the client's own tracks; there is no built-in music):** {', '.join(music) or '(none: no music)'}", ""]
    sid = st["id"]
    if sid == "audience": L += _audience_brief(p) if not st.get("written") else ["(written: the client is checking it on the page)", ""]
    elif sid in ("session1", "handoff1"): L += _handoff1(p, a, lang)
    elif sid in ("session2", "handoff2"): L += _mirror_lines(p, lang) + (_handoff2(p, lang) if sid == "handoff2" else ["(waiting for the client: nothing to write now)", ""])
    elif sid in ("eyetest", "handoff3"): L += _mirror_lines(p, lang) + _eye_lines(p, lang) + (_handoff3(p) if sid == "handoff3" else ["(waiting for the client: nothing to write now)", ""])
    elif sid == "elements": L += ["(waiting for the client: they are looking at their graphics on the page; nothing to write now)", ""]
    elif sid == "redo": L += _redo(p)
    else: L += _mirror_lines(p, lang) + _eye_lines(p, lang) + ["The taste is written. Session 3: the pilot video comes with `<project>/decisions.md` (every choice with its rule), then `./fyem review <project>`.", ""]
    L += _log_lines(p)
    L += [f"Output: write the files above in {tdir(p)}, then run `./fyem strategy --check --profile {p}` until it prints `strategy OK`.", ""]
    return "\n".join(L)


SCHEMA_H = """```yaml
statements:                    # 10-15, in the client's language; specific, never adjectives ("you slow down before the line that matters")
  - id: H01
    text: "Încetinești înainte de fraza care contează: de 4 ori în clip, de ex. la 0:14."
    axis: pace                 # optional: type | density | motion | sound | colour | voice | pace | other
    evidence:                  # at least one; cite the evidence ids above
      - {time: "0:14", clip: C01, note: "1.2 s pause before «…»"}
      - {quote: "…their exact words…", source: W01}
      - {image: L03, note: "the only loved image with a lot of empty space"}
      - {fact: B7, note: "chose 1–3 min, but their best videos run 20–40 s"}
    contradicts: [H07]         # optional: the page shows the pair for the client to settle when both are answered true
```"""

SCHEMA_D = """```yaml
directions:                    # exactly 3; every two differ on at least 3 axes, in the labels AND in the style
  - id: D1
    name: "Editorial liniștit"
    built_from: "din copertele de carte (L02, L05) și felul în care faci pauze (H03)"   # one line: what it was built from
    axes: {type: serif, density: key_ideas, motion: slow, sound: soft_pops, colour: brand}
    style:                     # style.yaml overrides per axis (keys must exist in engine/defaults.yaml; `preferences:` is free)
      type: {fonts: {caption_regular: InstrumentSerif-Regular.ttf, caption_accent: InstrumentSerif-Italic.ttf}, captions: {accent_style: marker_underline}}
      density: {preferences: {density: key_ideas}}
      motion: {photos: {enter: fade_blur}, rhythm: {key_zoom: push_in}}
      sound: {sound: {pop: pop_a.wav}, preferences: {pop_density: rare}}
      colour: {captions: {color: [255, 255, 255], accent_color: [232, 161, 90]}, marker: {color: [232, 161, 90]}, doodles: {accent: [232, 161, 90]}}
    graphic: {kind: banner, text: "…a word they say…", at: "word"}   # the one graphic of its preview
    recipe: quiet_editorial    # optional: the recipe it started from
```
graphic kinds: none | banner {text, at} | title {text, sub, at} | bigstat {text, label, at} | flow {items: [{icon, label, at}]} |
icon_list {items: [{icon, label, at}]} | search {text, at} (a search bar that types itself) |
look {look: depth|paper|scrapbook|lines|page|world, do: title|points|number|ending, text, sub, items: ["…"], label, at} |
layout {mode: split|top|green, bg: dark|light|<file in backgrounds/>, at}. `at` = a word spoken in the
preview window (above); missing words fall back to a third of the way in."""

SCHEMA_P = """```yaml
direction: storyboard          # their storyboard choice
pairs:                         # 15-20, most testing judgment, all inside that look
  - id: P01
    axis: emphasis             # what it tests; after 3 correct predictions in a row on an axis the page stops asking about it
    question: "Care e mai mult tu?"
    a: {label: "accent italic", style: {captions: {accent_style: italic}}}
    b: {label: "accent marcat", style: {captions: {accent_style: marker_swipe}}}
    predict: a                 # your prediction, written BEFORE the client picks; the page never shows it before the pick
    because: "the mirror: H04 true; L02 L05 are quiet"   # optional, for you
  - id: P02
    kind: word                 # tap the one word in this sentence that matters
    axis: emphasis
    sentence: "…an exact sentence from the preview window…"
    predict: "word"
```
A side may change `style` (any style.yaml key, `preferences` included) and/or `graphic` (same kinds as the directions, or `none`).
Renderable today: type, captions, accent, colours, entrances, key zoom, pops, the client's own music, the graphic (or none), layouts.
Not renderable yet (do not ask): two takes of one line, keeping or cutting a pause (they need the raw-footage cut, plan v4 §9)."""

SCHEMA_R = """```yaml
signature:                     # 2-3 moves that would make a video recognisably theirs without a logo
  - {text: "…", evidence: [eye_test:P04, mirror:H02]}
never:                         # the never list: from the dislikes, the mirror ("false") and the eye test
  - {text: "…", evidence: [image:D01, eye_test:P09]}
rules:                         # "when X, do Y, because Z", so any AI in any chat can apply them
  - id: keep-thinking-pauses
    when: "a pause of 0.6–1.5 s before the key line"
    do: "keep it; no graphic, no sound"
    because: "kept 4 of 5 in the eye test; «the pause is where I think» (P07 why)"
    status: confirmed          # confirmed (the client chose it: eye test, mirror, review) | inferred (you deduced it) | testing (to try in the pilot)
    evidence: [eye_test:P07, eye_test:P12, mirror:H03]
    style: {captions: {pause_break: 0.6}}   # optional: plain values compiled into style.yaml (not for `testing`)
look: "…one paragraph: the look, in their words…"   # optional
sound: "…one paragraph: the sound…"                  # optional
```"""


def audience_problems(p):
    """the part of strategy.yaml the client checks before anything is designed"""
    s = load(os.path.join(p, "strategy.yaml"))
    if not isinstance(s, dict): return ["missing: strategy.yaml (their audience profile; docs/STRATEGY.md)"]
    bad = [f"strategy.yaml: needs {what}" for what, ok in (
        ("offers (what they sell)", bool(s.get("offers"))), ("audience.primary.who", bool(((s.get("audience") or {}).get("primary") or {}).get("who"))),
        ("positioning.promise", bool((s.get("positioning") or {}).get("promise"))), ("3-5 pillars", 3 <= len(s.get("pillars") or []) <= 5),
        ("cta.primary", bool((s.get("cta") or {}).get("primary")))) if not ok]
    return bad


AUDIENCE = (   # id, path in strategy.yaml, a list?, label
    ("offer", ("offers", 0, "name"), False, ("Ce vinzi sau oferi", "What you sell or offer")),
    ("who", ("audience", "primary", "who"), False, ("Clientul tău ideal", "Your ideal customer")),
    ("situation", ("audience", "primary", "situation"), False, ("Situația în care e acum", "Where they are now")),
    ("pains", ("audience", "primary", "pains"), True, ("Ce îl doare (câte una pe rând)", "What hurts (one per line)")),
    ("desires", ("audience", "primary", "desires"), True, ("Ce își dorește", "What they want")),
    ("objections", ("audience", "primary", "objections"), True, ("Ce îl oprește să cumpere", "What stops them from buying")),
    ("promise", ("positioning", "promise"), False, ("Ce îi promiți", "What you promise them")),
    ("difference", ("positioning", "difference"), False, ("De ce tu și nu altcineva", "Why you and not someone else")),
    ("pillars", ("pillars",), True, ("Despre ce vorbești în clipuri", "What your videos are about")),
    ("cta", ("cta", "primary"), False, ("Ce să facă la final", "What they should do at the end")),
)


def _dig(s, path):
    for k in path:
        try: s = s[k]
        except (KeyError, IndexError, TypeError): return None
    return s


def audience_view(p, lang="ro"):
    s = load(os.path.join(p, "strategy.yaml")); bad = audience_problems(p)
    if bad: return {"ready": False, "fields": []}
    out = []
    for fid, path, many, lab in AUDIENCE:
        v = _dig(s, path)
        if fid == "pillars": v = [x.get("name") if isinstance(x, dict) else x for x in v or []]
        text = "\n".join(str(x) for x in (v if isinstance(v, list) else [v] if v else [])) if many else str(v or "")
        out.append({"id": fid, "label": lab[0 if lang == "ro" else 1], "many": many, "value": text})
    return {"ready": True, "fields": out}


def audience_save(p, values):
    """the client's corrections go straight into strategy.yaml"""
    f = os.path.join(p, "strategy.yaml"); s = load(f)
    if audience_problems(p): raise ValueError("the audience profile is not written yet")
    for fid, path, many, _lab in AUDIENCE:
        if fid not in (values or {}): continue
        text = str(values[fid]).strip(); v = [x.strip() for x in text.split("\n") if x.strip()] if many else text
        if not v: continue                                   # an emptied box keeps what was there
        if fid == "pillars":
            old = [x if isinstance(x, dict) else {"name": x} for x in s.get("pillars") or []]; byname = {x.get("name"): x for x in old}
            v = [byname.get(n) or (dict(old[i], name=n) if i < len(old) else {"name": n}) for i, n in enumerate(v)]
        cur = s
        for i, k in enumerate(path[:-1]):
            if isinstance(k, int):
                while len(cur) <= k: cur.append({})
                cur = cur[k]
            else:
                if not isinstance(cur.get(k), (dict, list)): cur[k] = [] if isinstance(path[i + 1], int) else {}
                cur = cur[k]
        cur[path[-1]] = v
    save(f, s, "# the personal-brand strategy (docs/STRATEGY.md); the client checks and corrects the audience part on the onboarding page.\n")


def _audience_brief(p):
    return ["## AUDIENCE: what to write now (before anything is designed)", "",
            "Understand their business first: the facts above, their website (read it if they gave one) and anything they uploaded so far.",
            f"Write `{os.path.join(p, 'strategy.md')}` and `{os.path.join(p, 'strategy.yaml')}` following docs/STRATEGY.md: who the customer is, what they",
            "are sold, what hurts, what they want, what stops them, the promise, 3-5 pillars, the action at the end. Plain words in their language;",
            "no guesses presented as facts (put doubts under `questions:`). The page then shows them a one-page summary that they correct.", ""]


def _handoff1(p, a, lang):
    L = ["## HAND-OFF 1: what to write now", "",
         "Read every evidence item above (the sheets are images: open them), the facts (the document above) and the clip transcript. Then write:", "",
         f"1. `{tfile(p, 'hypotheses.yaml')}`: 10–15 statements about this person, each with its evidence. Specific and checkable, never adjectives.",
         "   Look for: how they speak (pace, pauses, how they open and close a thought), the words they repeat, what the loved images share",
         "   (palette, type, density, warmth), what the dislikes share, contradictions between what they say and what they do (flag them with",
         "   `contradicts:`). The page shows each statement; the client answers true / false / «true, but I want to change it».", "", SCHEMA_H, "",
         f"2. `{tfile(p, 'storyboard.yaml')}`: their storyboard, one short video in four scenes (hook, point, example, ending) cut from the preview",
         "   window of their clip. For each scene: `at` (a word they say there, in order), `title` (up to 4 of their words), `points` (2–3 short",
         "   labels) and `number` only if they say one. Then what you recommend in each category and why, from their audience profile",
         "   (strategy.yaml) and their screenshots. The looks themselves are fixed; you only choose among these:", ""]
    B = _bd()
    for c_ in B.categories(): L.append(f"- **{c_['id']}**: " + ", ".join(f"`{o['id']}` ({_t(o['label'], 'en')}: {_t(o.get('note'), 'en')})" for o in B.offered(c_)))
    L += ["", "The board renders on their clip while they answer the mirror.", "", "### Draft (make the words and the picks theirs)", "",
          "```yaml", dump(B.draft(p, a)).rstrip(), "```"]
    return L + [""]


def _mirror_lines(p, lang):
    h = load(tfile(p, "hypotheses.yaml"), {}) or {}; d = directions(p) or {}
    L = ["## The mirror (the client's answers)", ""]
    for s in h.get("statements") or []:
        L.append(f"- {s.get('id')} [{s.get('answer') or '—'}] {_t(s.get('text'), lang)}" + (f" — «{s['note']}»" if s.get("note") else ""))
    for x in h.get("settled") or []: L.append(f"- settled {x.get('pair')}: keep {x.get('keep')}" + (f" — «{x['note']}»" if x.get("note") else ""))
    ch = d.get("choice")
    if _bd().chosen(p):
        st, g = chosen_spec(p)
        L += ["", "**Their storyboard choice:** " + ", ".join(f"{k} `{v}`" for k, v in _bd().chosen(p).items()), "", "```yaml", dump({"style": st, "graphic": g}).rstrip(), "```"]
    elif ch:
        st, g = direction_spec(d, ch)
        L += ["", f"**Chosen direction:** {ch['base']}" + (f", taking {ch['take']}" if ch.get("take") else ""), "", "```yaml", dump({"style": st, "graphic": g}).rstrip(), "```"]
    return L + [""]


def _handoff2(p, lang):
    return ["## HAND-OFF 2: what to write now", "",
            f"Write `{tfile(p, 'pairs.yaml')}`: 15–20 pairs inside their storyboard choice (above; `direction: storyboard`), each rendered on the client's clip. Most pairs test judgment",
            "(this accent or that one, a graphic here or nothing, the whisper or the shout of the same sentence, silence / a pop / their music,",
            "tap the word that matters). Write your prediction for every pair before the client sees it: the score «I predicted N of M» is how",
            "the system shows it understands them. Order them so the axes alternate.", "", SCHEMA_P, ""]


def _eye_lines(p, lang):
    c = _choices(p); pr = {x.get("id"): x for x in (pairs(p) or {}).get("pairs") or []}
    L = ["## The eye test", ""]
    for x in c.get("picks") or []:
        q = pr.get(x["pair"]) or {}; lab = _t((q.get(x["pick"]) or {}).get("label"), lang) if x.get("kind", "ab") == "ab" else x["pick"]
        L.append(f"- {x['pair']} ({x['axis']}): picked {x['pick']} «{lab}», predicted {x['predict']} -> {'hit' if x['hit'] else 'MISS'}, {x.get('seconds')} s" + (f"; why: «{x['why']}»" if x.get("why") else ""))
    for x in c.get("skipped") or []: L.append(f"- {x['pair']} ({x['axis']}): skipped, {x['reason']}")
    if c.get("score"): L.append(f"**Score:** {c['score']['text']['en']}")
    return L + [""]


def _handoff3(p):
    return ["## HAND-OFF 3: what to write now", "",
            f"Write `{tfile(p, 'rules.yaml')}`: the judgment rules (from the mirror, the eye test and the evidence), 2–3 signature moves and the never list.",
            "Every rule says when / do / because, its status and its evidence. A rule is `confirmed` only when the client chose it; an inference",
            "is `inferred`; what to try in the pilot video is `testing`. Plain values (a size, a threshold) go under `style:` and are compiled into",
            "style.yaml when the client presses «Finalizează»; the document gets the whole constitution.", "", SCHEMA_R, ""] + (_elements_brief(p) if element_sources(p) else [])


SCHEMA_E = """```json
{"items": [
  {"step": null, "label": "Bilet lipit", "element": "elements/bilet.html", "from": ["S03", "S07"],
   "why": "S03 and S07 put one idea on one small object; you picked «a graphic here» 4 of 5 times",
   "changed": "S03 is a phone notification: here a paper slip, your font, tilted 2 degrees, it settles instead of sliding",
   "variables": {"title": "o idee pe zi"}, "at": "idee", "front": false}
]}
```"""


def _elements_brief(p):
    src = sorted(element_sources(p))
    return ["### Part 2: their own graphics, from what they showed you", "",
            f"They were promised graphics inspired by their screenshots ({', '.join(src)}), never copies. Open every screenshot at full size, then:", "",
            f"1. Write `{os.path.join(p, 'references.md')}`: per screenshot, what makes it work (type and its size against the frame, colour, shape, where it",
            "   sits, how much it says, how it would move); then what they share; then a **do not copy** list (logos, characters, signature layouts, exact words).",
            f"2. Design **3–5 original elements** as HyperFrames pages in `{os.path.join(p, 'elements')}/` (contract and a skeleton: docs/ELEMENTS.md): transparent page,",
            "   every text a variable, their fonts and colours, text at least 40 px, inside the safe area. At least one is a way to show *words* (a title, a",
            "   key phrase, a label): the text on screen is what most clients notice first. Follow the rules and the never list you just wrote.",
            f"3. List them in `{os.path.join(p, 'proposal', 'proposal.json')}` (below), then render them on their clip, with their captions and cutout:",
            f"   `./fyem elements --profile {p}`. **Look at each still it names** and fix what is unreadable, crowded, too plain or too close to the original.",
            "4. The page shows them; the client keeps, changes or drops each. Only what they keep is used in their videos (`X.element`).", "",
            "`at` = a word they say in the clip (when it appears); `front` = in front of them, only for something below the chin. If HyperFrames can't run on",
            "this computer after `./fyem doctor`, write `{\"items\": [], \"skip\": \"<why>\"}` and tell the client in one sentence.", "", SCHEMA_E, ""]


def _redo(p):
    import elements as EL
    L = ["## REDO: the client wants other versions", ""]
    for x in EL.items(EL.load(p)):
        L.append(f"- {x.get('label')} (`{x.get('element')}`): " + {"ok": "kept, don't touch it", "drop": "dropped, leave it", "change": f"**change** — «{x.get('note') or 'no note: ask them what they would like'}»"}.get(x.get("decision"), "new"))
    return L + ["", f"Change the pages of the **change** items (elements/, docs/ELEMENTS.md), run `./fyem elements --profile {p}`, look at the stills, then tell the client to look at the page again.", ""]
