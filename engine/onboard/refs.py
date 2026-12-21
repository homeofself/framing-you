"""Reference videos (kind "refs": 5-20 videos the creator likes, phase C) and the creator's own best videos (kind "viral": up to 5, phase B,
also TRANSCRIBED so their scripts can be studied: hooks, structure, their own words). Reference videos: videos the creator likes (Instagram, YouTube, TikTok links, or files), downloaded with yt-dlp onto this machine
only and measured, so the assistant can study them as design pieces and build ORIGINAL elements inspired by them (never copies).

For every reference, in <profile>/refs/:
  <id>.mp4                the video (at most the first 3 minutes, at most 1080p)
  <id>.info.json          title, uploader, duration (from yt-dlp)
  <id>_sheet.jpg          16 frames across the video (the look: framing, type, colours, layout)
  <id>_motion.jpg         the 8 moments with the most movement, 3 frames each (before / during / after): animations, transitions
  <id>_cuts.jpg           the first frame after each of the first 12 cuts (how shots and graphics change)
  <id>.json               the measurements: shots, cuts per minute, mean shot length, motion energy, brightness, saturation, palette
refs.json                 the list and the state of each reference
summary.json              the measurements across all references (medians) + the shared palette

What the assistant does with them (after the onboarding): see "Reference videos" in CLAUDE.md.
CLI: ./fyem refs [--profile profiles/me] [--add <url> ...]  (downloads and measures what is missing, prints a summary)"""
import os, re, sys, json, shutil, hashlib, threading, queue, subprocess, time
import numpy as np

VIDEO = (".mp4", ".mov", ".m4v", ".mkv", ".webm")
MAX_SECONDS = 180
SCRIPT_V = 2          # the transcript version: 2 = language detected per video + the storytelling structure


def ytdlp():
    """yt-dlp from the project's .venv (kept up to date by install.sh), else the one on PATH"""
    here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(os.path.dirname(here))
    for p in (os.path.join(root, ".venv", "bin", "yt-dlp"), os.path.join(root, ".venv", "Scripts", "yt-dlp.exe")):   # macOS | Windows
        if os.path.exists(p): return p
    return shutil.which("yt-dlp")


def ref_id(url):
    return hashlib.sha1(url.strip().encode()).hexdigest()[:10]


def parse_links(text):
    return [l.strip() for l in re.split(r"[\s,]+", text or "") if re.match(r"https?://", l.strip())]


# ---------------------------------------------------------------- measuring one video
def _frames(path, fps, w=160):
    """grey + colour frames at `fps`, small"""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(",")
    W, H = int(r[0]), int(r[1]); h = int(round(H * w / W / 2)) * 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-t", str(MAX_SECONDS), "-vf", f"fps={fps},scale={w}:{h}:flags=fast_bilinear", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3), (W, H)


def _cuts(path):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-t", str(MAX_SECONDS), "-vf", "scale=320:-2,select='gt(scene,0.32)',showinfo", "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
    return [float(m) for m in re.findall(r"pts_time:([\d.]+)", out)]


def _palette(px, k=5, iters=12):
    """k-means on sampled pixels -> [(hex, share)] sorted by share"""
    rng = np.random.default_rng(0); x = px.reshape(-1, 3).astype(float); x = x[rng.choice(len(x), min(len(x), 20000), replace=False)]
    c = x[rng.choice(len(x), k, replace=False)]
    for _ in range(iters):
        lab = ((x[:, None] - c[None]) ** 2).sum(2).argmin(1)
        c = np.array([x[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(k)])
    share = np.bincount(lab, minlength=k) / len(lab); order = np.argsort(-share)
    return [("#%02x%02x%02x" % tuple(int(v) for v in c[j]), round(float(share[j]), 3)) for j in order]


def _sheet(path, times, out, cols=4, w=270):
    """frames at `times` (s) in a grid, each with its time in the corner -> out (jpg)"""
    from PIL import Image, ImageDraw
    ims = []
    for i, t in enumerate(times):
        tmp = f"{out}.{i}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0.0, t):.3f}", "-i", path, "-frames:v", "1", "-vf", f"scale={w}:-2", tmp], check=True)
        if os.path.exists(tmp):
            im = Image.open(tmp).convert("RGB"); ImageDraw.Draw(im).text((6, 4), f"{t:.1f}s", fill=(255, 230, 0)); ims.append(im); os.remove(tmp)
    if not ims: return None
    h = max(im.height for im in ims); rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w + (cols - 1) * 4, rows * h + (rows - 1) * 4), (12, 12, 12))
    for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
    sheet.save(out, quality=85); return out


# ---------------------------------------------------------------- the storytelling structure of a script (not its topic)
_W = {
    "cta": r"\b(urmăre[șs]te|urmareste|salveaz[ăa]|scrie-mi|scrie[țt]i|comenteaz[ăa]|comentariu|distribuie|trimite|link|bio|abone|follow|save|comment|share|subscribe|dm)\b",
    "turn": r"\b(dar|însă|insa|doar că|numai că|problema|totuși|totusi|în schimb|but|however|the problem|except|yet|instead)\b",
    "value": r"(\b(uite|deschide|apas[ăa]|intr[ăa]|mergi|alege|f[ăa]|pasul|primul|al doilea|apoi|după aceea|in loc|here's|open|tap|go to|first|second|then|step|try|use)\b|^(acum,?\s)?\w+(a[țt]i|e[țt]i|i[țt]i)\b)",
    "proof": r"(\d+\s?%|\d+[\d.,]*\s?(mii|k|lei|euro|€|\$|clien[țt]i|vizualiz[ăa]ri|urm[ăa]ritori|views|followers|clients)|\b(rezultat\w*|am testat|studiu|results?|tested|study)\b)",
    "you": r"\b(tu|te|ți|ti|îți|iti|tău|tau|ta|voi|vă|va|your|you)\b",
}
LABELS = {"ro": {"hook": "HOOK", "question": "ÎNTREBARE", "turn": "ÎNTORSĂTURĂ", "value": "VALOARE / PAȘI", "proof": "DOVADĂ", "cta": "CTA", "context": "CONTEXT"},
          "en": {"hook": "HOOK", "question": "QUESTION", "turn": "TURN", "value": "VALUE / STEPS", "proof": "PROOF", "cta": "CTA", "context": "CONTEXT"}}


def structure(segments):
    """the script cut into sentences and labelled by what each sentence DOES (hook, question, turn, value, proof, call to action, context),
    with times, plus numbers about the structure. A first pass by rules: the assistant reads it and goes deeper."""
    sents = []
    for sg in segments:
        parts = [p for p in re.split(r"(?<=[.?!…])\s+", sg["text"].strip()) if p]
        tot = sum(len(p) for p in parts) or 1; t = sg["start"]
        for p in parts:
            d = (sg["end"] - sg["start"]) * len(p) / tot; sents.append({"start": round(t, 1), "end": round(t + d, 1), "text": p}); t += d
    if not sents: return None
    end = sents[-1]["end"] or 1; low = lambda x: x.lower()
    for i, s in enumerate(sents):
        x = low(s["text"]); pos = s["start"] / end
        s["beat"] = ("hook" if i == 0 else "cta" if pos > 0.7 and re.search(_W["cta"], x) else "question" if x.endswith("?") else
                     "turn" if re.search(_W["turn"], x) else "proof" if re.search(_W["proof"], x) else "value" if re.search(_W["value"], x) else "context")
    beats = []
    for s in sents:
        if beats and beats[-1]["beat"] == s["beat"] and s["beat"] != "hook": beats[-1]["end"] = s["end"]; beats[-1]["text"] += " " + s["text"]
        else: beats.append(dict(s))
    words = [len(s["text"].split()) for s in sents]; cta = next((s for s in sents if s["beat"] == "cta"), None)
    first_value = next((s["start"] for s in sents if s["beat"] in ("value", "proof")), None)
    return {"beats": beats, "hook_seconds": sents[0]["end"], "sentences": len(sents), "words_per_sentence": round(sum(words) / len(words), 1),
            "questions": sum(1 for s in sents if s["text"].endswith("?")), "turns": sum(1 for s in sents if s["beat"] == "turn"),
            "you_address": sum(len(re.findall(_W["you"], low(s["text"]))) for s in sents), "first_value_at": first_value,
            "cta_at": round(cta["start"] / end * 100) if cta else None, "duration": end}


def screenshots(path, folder, dur, moments=(), n=8, w=540):
    """separate screenshots of a video, for studying its visuals one by one (layout, type, captions, graphics, shot types):
    n frames spread over the video + one in the middle of each animated moment -> folder/NN_<time>s.jpg"""
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder): os.remove(os.path.join(folder, f))
    times = sorted(set([round(float(t), 1) for t in np.linspace(0.5, max(0.6, dur - 0.5), n)] + [round(float(t), 1) for t in moments]))
    out = []
    for i, t in enumerate(times, 1):
        f = os.path.join(folder, f"{i:02d}_{t:05.1f}s.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1", "-vf", f"scale={w}:-2", "-q:v", "4", f], check=True)
        if os.path.exists(f): out.append(os.path.basename(f))
    return out


def transcribe(path, base, language=None):
    """the script of a video: Whisper on its audio (engine/asr.py) -> base.transcript.json + dict (text, hook = the first ~6 s, words per minute)"""
    import asr
    wav = base + ".16k.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
    kw = {}          # the language is detected per video: a creator may post in Romanian and in English (forcing one translates the other)
    r = asr.transcribe(wav, model="mlx-community/whisper-large-v3-mlx", condition_on_previous_text=False, temperature=0.0, **kw)
    os.remove(wav)
    segs = [{"start": round(x["start"], 2), "end": round(x["end"], 2), "text": x["text"].strip()} for x in r.get("segments", [])]
    text = " ".join(x["text"] for x in segs).strip(); words = len(text.split())
    talk = (segs[-1]["end"] - segs[0]["start"]) if segs else 0
    hook = " ".join(x["text"] for x in segs if x["start"] < 6.0).strip()
    if len(hook.split()) > 22:                                     # a long first segment: keep its first sentence (the opening line)
        import re as _re
        m = _re.match(r"(.{20,}?[.?!…])(\s|$)", hook); hook = m.group(1) if m else " ".join(hook.split()[:22]) + "…"
    out = {"language": r.get("language"), "text": text, "hook": hook, "words": words, "words_per_minute": round(60 * words / talk) if talk > 1 else None, "segments": segs,
           "structure": structure(segs)}
    json.dump(out, open(base + ".transcript.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


def measure(path, base):
    """-> measurements dict; writes base_sheet.jpg, base_motion.jpg, base_cuts.jpg"""
    fr, (W, H) = _frames(path, 5)
    dur = min(MAX_SECONDS, float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip() or 0))
    g = fr.mean(3); diff = np.abs(np.diff(g, axis=0)).mean((1, 2)) if len(g) > 1 else np.zeros(1)
    cuts = _cuts(path); shots = len(cuts) + 1
    hsv_s = (fr.max(3).astype(float) - fr.min(3)) / (fr.max(3).astype(float) + 1e-6)
    m = {"duration": round(dur, 2), "width": W, "height": H, "format": "9:16" if H > W else ("16:9" if W > H * 1.3 else "other"),
         "cuts": len(cuts), "cuts_per_minute": round(len(cuts) / max(dur, 1) * 60, 1), "mean_shot_s": round(dur / shots, 2),
         "motion_energy": round(float(np.median(diff)), 2), "motion_peaks": round(float(np.percentile(diff, 95)), 2),
         "brightness": round(float(g.mean() / 255), 3), "saturation": round(float(np.median(hsv_s)), 3), "palette": _palette(fr[::max(1, len(fr) // 40)])}
    # the sheets
    _sheet(path, list(np.linspace(0.3, max(0.4, dur - 0.3), 16)), base + "_sheet.jpg")
    peaks = []
    for i in np.argsort(-diff):
        t = (i + 1) / 5
        if all(abs(t - p) > 2.0 for p in peaks) and not any(abs(t - c) < 0.25 for c in cuts): peaks.append(t)    # movement that is not a cut = an animation
        if len(peaks) == 8: break
    peaks.sort(); _sheet(path, [t + d for t in peaks for d in (-0.25, 0.0, 0.3)], base + "_motion.jpg", cols=6, w=200)
    m["motion_moments"] = [round(t, 2) for t in peaks]
    if cuts: _sheet(path, [c + 0.08 for c in cuts[:12]], base + "_cuts.jpg", cols=6, w=200)
    return m


# ---------------------------------------------------------------- the list, the worker
class Refs:
    def __init__(self, profile, kind="refs", language=None, limit=None):
        self.kind = kind; self.language = language; self.limit = limit or 30            # 5 to 30 videos, both kinds
        self.dir = os.path.join(profile, kind); self.file = os.path.join(self.dir, kind + ".json"); self.lock = threading.Lock(); self.q = queue.Queue()
        os.makedirs(self.dir, exist_ok=True)
        self.items = json.load(open(self.file, encoding="utf-8")) if os.path.exists(self.file) else []
        for it in self.items:                                     # a run that was stopped half-way starts again
            if it["state"] in ("queued", "downloading", "measuring", "transcribing"): it["state"] = "queued"; self.q.put(it["id"])
            elif it["state"] == "done" and ((it.get("script") or {}).get("v") != SCRIPT_V or "shots" not in it):      # made by an older version: redo (no new download)
                it["state"] = "queued"; self.q.put(it["id"])
        self.cookies = None
        threading.Thread(target=self._worker, daemon=True).start()

    def save(self):
        with self.lock:
            tmp = self.file + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f: json.dump(self.items, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.file)

    def add_links(self, urls, cookies=None):
        self.cookies = cookies or None; have = {it.get("url") for it in self.items}
        for u in urls:
            if u in have: continue
            if len(self.items) >= self.limit: break                     # at most 20 references / 5 own videos
            it = {"id": ref_id(u), "url": u, "state": "queued"}; self.items.append(it); self.q.put(it["id"])
        self.save()

    def add_file(self, name):
        """a video the creator dropped in (for sites yt-dlp can't reach): measured, not downloaded"""
        it = {"id": ref_id("file:" + name), "url": None, "file": name, "title": name, "state": "queued"}
        if not any(x["id"] == it["id"] for x in self.items): self.items.append(it); self.save(); self.q.put(it["id"])

    def remove(self, rid):
        self.items = [x for x in self.items if x["id"] != rid]; self.save()

    def state(self):
        return {"items": self.items, "ytdlp": bool(ytdlp()), "summary": self.summary(), "dir": self.dir, "limit": self.limit, "min": 5}

    def _get(self, rid): return next((x for x in self.items if x["id"] == rid), None)

    def _worker(self):
        while True:
            rid = self.q.get(); it = self._get(rid)
            if not it or it["state"] == "done": continue
            try:
                if it.get("url") and not (it.get("file") and os.path.exists(os.path.join(self.dir, it["file"]))): self._download(it)
                it["state"] = "measuring"; self.save()
                it["metrics"] = measure(os.path.join(self.dir, it["file"]), os.path.join(self.dir, it["id"]))
                it["shots"] = screenshots(os.path.join(self.dir, it["file"]), os.path.join(self.dir, it["id"]), it["metrics"]["duration"], it["metrics"].get("motion_moments", []))
                if True:                                                       # both kinds: the script too (copy, storytelling structure)
                    it["state"] = "transcribing"; self.save()
                    it["script"] = {k: v for k, v in transcribe(os.path.join(self.dir, it["file"]), os.path.join(self.dir, it["id"]), self.language).items() if k != "segments"}
                    it["script"]["v"] = SCRIPT_V
                it["sheets"] = [f for f in (f"{it['id']}_sheet.jpg", f"{it['id']}_motion.jpg", f"{it['id']}_cuts.jpg") if os.path.exists(os.path.join(self.dir, f))]
                it["state"] = "done"; it.pop("error", None)
            except Exception as e:
                it["state"] = "error"; it["error"] = str(e)[-600:]
            self.save(); self._write_summary()

    def _download(self, it):
        exe = ytdlp()
        if not exe: raise RuntimeError("yt-dlp is not installed (./setup/install.sh adds it)")
        it["state"] = "downloading"; self.save()
        out = os.path.join(self.dir, it["id"] + ".%(ext)s")
        cmd = [exe, "--no-playlist", "--no-progress", "-f", "bv*[height<=1080]+ba/b[height<=1080]/b", "--merge-output-format", "mp4", "--write-info-json",
               "--download-sections", f"*0-{MAX_SECONDS if self.kind == 'refs' else 600}", "-o", out, it["url"]]
        if self.cookies: cmd[1:1] = ["--cookies-from-browser", self.cookies]      # only when the creator ticked it (private or login-only posts)
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        if r.returncode:
            err = (r.stderr or r.stdout).strip().splitlines()[-1:] or ["unknown error"]
            hint = " (Instagram often needs a login: tick «use my browser's login» or drop the video file here)" if "instagram" in it["url"] and not self.cookies else ""
            raise RuntimeError(err[0] + hint)
        files = [f for f in os.listdir(self.dir) if f.startswith(it["id"] + ".") and f.endswith(VIDEO)]
        if not files: raise RuntimeError("downloaded nothing")
        it["file"] = files[0]
        info = os.path.join(self.dir, it["id"] + ".info.json")
        if os.path.exists(info):
            j = json.load(open(info, encoding="utf-8")); it["title"] = j.get("title") or j.get("description", "")[:80]; it["uploader"] = j.get("uploader") or j.get("channel"); it["source_duration"] = j.get("duration")
            it["stats"] = {k: j.get(k) for k in ("view_count", "like_count", "comment_count", "upload_date") if j.get(k) is not None}

    def summary(self):
        done = [x["metrics"] for x in self.items if x.get("state") == "done" and x.get("metrics")]
        if not done: return None
        def med(k):
            v = [d[k] for d in done if isinstance(d.get(k), (int, float))]
            return round(float(np.median(v)), 2) if v else None
        cols = {}
        for d in done:
            for hx, sh in d.get("palette") or []: cols[hx] = cols.get(hx, 0) + sh
        return {"count": len(done), "mean_shot_s": med("mean_shot_s"), "cuts_per_minute": med("cuts_per_minute"), "motion_energy": med("motion_energy"),
                "brightness": med("brightness"), "saturation": med("saturation"), "formats": sorted({d.get("format") for d in done if d.get("format")}),
                "palette": [h for h, _ in sorted(cols.items(), key=lambda kv: -kv[1])[:8]]}

    def _write_summary(self):
        s = self.summary()
        if s: json.dump(s, open(os.path.join(self.dir, "summary.json"), "w", encoding="utf-8"), indent=1)

    def wait(self, timeout=3600):
        t0 = time.time()
        while any(x["state"] in ("queued", "downloading", "measuring", "transcribing") for x in self.items) and time.time() - t0 < timeout: time.sleep(2)


def cli(profile, add=()):
    R = Refs(profile)
    if add: R.add_links(list(add))
    R.wait()
    for it in R.items:
        m = it.get("metrics") or {}
        print(f"[{it['state']}] {it.get('title') or it.get('url') or it.get('file')}" + (f"  {m.get('format')}, {m.get('mean_shot_s')} s/shot, {m.get('cuts_per_minute')} cuts/min" if m else "") + (f"  ERROR: {it['error']}" if it.get("error") else ""))
        for sh in it.get("sheets") or []: print("    look at:", os.path.join(R.dir, sh))
    print("summary:", json.dumps(R.summary(), ensure_ascii=False))
    return 0
