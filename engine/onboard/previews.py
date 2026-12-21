""""Vezi pe clipul meu": 5 seconds of the client's own clip, rendered with the style option on a card.

  prepare   when a clip is uploaded (A3) the engine gets it ready once, in the background: audio -> transcribe -> align -> cuts -> edl
            -> faces, in a hidden project at <profile>/test/.prep/<clip>/ (about a minute for a 30 s clip), and picks the 5 s window with
            the most speech plus one longer word to show as the accent.
  render    a preview = the option on top of the client's answers so far (compile.compile_all, so it is exactly what the finished
            style.yaml would hold), tried through FYEM_STYLE on a light copy of that project (footage + captions, no pictures, no cutout)
            -> <profile>/test/.previews/<hash>.mp4, small, no sound. The same preview is never rendered twice.

Which steps: the ones that change captions or the footage itself (C1 font family, C2 font, C3 captions, C4 accent, C15 zoom). The other
cards need pictures and a cutout of the speaker, so they keep the example on Cristi's clips (PREVIEW_STEPS).

One worker thread does everything, one job at a time, so the machine is never overloaded."""
import os, sys, re, json, copy, hashlib, shutil, subprocess, threading, queue, time
import yaml

HERE = os.path.dirname(os.path.abspath(__file__)); ENGINE = os.path.dirname(HERE); ROOT = os.path.dirname(ENGINE)
sys.path.insert(0, HERE)
import compile as CP
import steps as ST

PREVIEW_STEPS = ("C1", "C2", "C3", "C4", "C15")
VIDEO = (".mp4", ".mov", ".m4v", ".mkv", ".webm")
WINDOW = 5.0            # seconds shown
PREP_STEPS = "audio,transcribe,align,cuts,edl,faces"


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_side_data=rotation", "-of", "default=nw=1", path],
                       capture_output=True, text=True).stdout
    kv = dict(l.split("=", 1) for l in r.splitlines() if "=" in l); w, h = int(kv["width"]), int(kv["height"])
    return (h, w) if kv.get("rotation", "0").lstrip("-") in ("90", "270") else (w, h)


def fmt_of(path):
    w, h = probe(path); return "9:16" if h > w else "16:9"


def pick_window(words, end, length=WINDOW):
    """the `length`-second stretch with the most spoken words (not in the first half second) + the longest word in it, to show as the accent.
    -> (t0, t1, accent word or None); words = [{w, s, e}]"""
    if not words: return 0.0, min(length, end), None
    best = (-1, 0.0)
    for w in words:
        t0 = max(0.0, w["s"] - 0.15)
        if t0 + length > end + 1e-6: t0 = max(0.0, end - length)
        n = sum(1 for x in words if x["s"] >= t0 and x["e"] <= t0 + length)
        if n > best[0]: best = (n, t0)
    t0 = best[1]; t1 = min(end, t0 + length)
    inside = [x for x in words if x["s"] >= t0 + 0.4 and x["e"] <= t1 - 0.4]
    clean = lambda s: re.sub(r"[^\w-]+", "", s, flags=re.UNICODE).lower()
    cand = sorted((clean(x["w"]) for x in inside if len(clean(x["w"])) >= 6), key=len, reverse=True)
    return round(t0, 2), round(t1, 2), (cand[0] if cand else None)


def speech_pace(words, end):
    """how the creator speaks in the clip they uploaded: words per minute while speaking, pauses -> dict (goes into brief.yaml `measured`)"""
    if len(words) < 5: return None
    talk = words[-1]["e"] - words[0]["s"]; gaps = [b["s"] - a["e"] for a, b in zip(words, words[1:])]
    long_ = [g for g in gaps if g > 0.6]
    wpm = 60 * len(words) / max(talk, 1e-6)
    return {"words": len(words), "seconds": round(talk, 1), "words_per_minute": round(wpm), "pace": "calm" if wpm < 130 else "fast" if wpm > 175 else "normal",
            "pauses_over_0_6s": len(long_), "pause_share": round(sum(g for g in gaps if g > 0.25) / max(talk, 1e-6), 3)}


def style_for(step, option, fmt, answers, profile_dir):
    """the style the finished onboarding would hold if `option` were chosen at `step` (for this format) -> (style dict, warnings)"""
    a = copy.deepcopy(answers or {})
    scope = fmt if (ST.BY_ID[step].get("per_format")) else "all"
    cur = dict((a.get(step) or {}).get(scope) or {}); cur["pick"] = option; a.setdefault(step, {})[scope] = cur
    if step == "C1": (a.get("C2") or {}).pop("all", None)          # the family decides the font, not an earlier exact-font pick
    style, _brief, warn = CP.compile_all(profile_dir, a)
    style.pop("preferences", None)
    return style, warn


class Previews:
    def __init__(self, profile, answers_fn):
        self.profile = profile; self.answers = answers_fn
        self.test = os.path.join(profile, "test"); self.prep_dir = os.path.join(self.test, ".prep"); self.out = os.path.join(self.test, ".previews")
        self.q = queue.Queue(); self.lock = threading.Lock(); self.prep = {}; self.jobs = {}; self.n = 0
        threading.Thread(target=self._worker, daemon=True).start()

    # ------------------------------------------------------------ clips
    def clips(self):
        if not os.path.isdir(self.test): return []
        return sorted(f for f in os.listdir(self.test) if f.lower().endswith(VIDEO) and not f.startswith("."))

    def state(self):
        out = []
        for c in self.clips():
            p = os.path.join(self.test, c)
            try: f = fmt_of(p)
            except Exception: continue
            st = self.prep.get(c) or {"state": "ready" if os.path.exists(os.path.join(self._proj(c), "prep.json")) else "none"}
            out.append({"name": c, "fmt": f, **st})
        return {"steps": list(PREVIEW_STEPS), "clips": out}

    def _proj(self, clip): return os.path.join(self.prep_dir, re.sub(r"[^\w.-]+", "_", clip))

    def ensure_prep(self):
        """start the preparation of every uploaded clip that is not ready yet"""
        for c in self.clips():
            if os.path.exists(os.path.join(self._proj(c), "prep.json")): self.prep.setdefault(c, {"state": "ready"}); continue
            if (self.prep.get(c) or {}).get("state") in ("queued", "running"): continue
            self.prep[c] = {"state": "queued"}; self.q.put(("prep", c))

    # ------------------------------------------------------------ requests
    def request(self, step, option, fmt):
        if step not in PREVIEW_STEPS: return {"error": "this step has no preview on your clip"}
        fmt = fmt if fmt in ("9:16", "16:9") else None
        want = fmt or ((self.answers().get("A2") or "9:16").replace("both", "9:16"))
        clip = next((c for c in self.state()["clips"] if c["fmt"] == want), None)
        if not clip: return {"error": f"no {want} clip uploaded"}
        self.ensure_prep()
        with self.lock:
            self.n += 1; jid = str(self.n); self.jobs[jid] = {"state": "queued"}
        self.q.put(("render", jid, clip["name"], step, option, want)); return {"job": jid}

    def job(self, jid): return self.jobs.get(jid) or {"state": "error", "error": "unknown job"}

    # ------------------------------------------------------------ worker
    def _worker(self):
        while True:
            item = self.q.get()
            try:
                if item[0] == "prep": self._do_prep(item[1])
                else: self._do_render(*item[1:])
            except Exception as e:                      # a failed job says why, the worker lives on
                if item[0] == "prep": self.prep[item[1]] = {"state": "error", "error": str(e)[-400:]}
                else: self.jobs[item[1]] = {"state": "error", "error": str(e)[-400:]}

    def _do_prep(self, clip):
        self.prep[clip] = {"state": "running"}
        d = self._proj(clip); os.makedirs(os.path.join(d, "work"), exist_ok=True)
        import conform                              # a phone clip (4K, 30 fps, 4:5 ...) -> a 25 fps copy in the hidden project
        src = conform.conform(os.path.join(self.test, clip), d)
        lang = ((self.answers().get("A5") or {}).get("language")) or "ro"
        yml = {"name": "preview", "source": src, "assets": self.test, "output": os.path.join(d, "out"), "profile": self.profile, "language": lang,
               "accents": [], "faces": {"fix_local": False, "fix_global": True}}
        yaml.safe_dump(yml, open(os.path.join(d, "project.yaml"), "w", encoding="utf-8"), allow_unicode=True, sort_keys=False)
        env = dict(os.environ, FYEM_STYLE=json.dumps({"transcribe": {"force_language": True}}))
        r = subprocess.run([sys.executable, os.path.join(ENGINE, "cli.py"), "run", d, "--only", PREP_STEPS], env=env, capture_output=True, text=True)
        if r.returncode: raise RuntimeError("preparing the clip failed:\n" + (r.stdout + r.stderr)[-500:])
        words = json.load(open(os.path.join(d, "work", "words_final.json"))); end = json.load(open(os.path.join(d, "work", "edl.json")))["END"]
        t0, t1, acc = pick_window(words, end)
        if acc: yml["accents"] = [acc]; yaml.safe_dump(yml, open(os.path.join(d, "project.yaml"), "w", encoding="utf-8"), allow_unicode=True, sort_keys=False)
        json.dump({"t0": t0, "t1": t1, "accent": acc, "fps": 25, "fmt": fmt_of(src), "pace": speech_pace(words, end),
                   "transcript": " ".join(w["w"] for w in words)}, open(os.path.join(d, "prep.json"), "w"), ensure_ascii=False)
        self.prep[clip] = {"state": "ready"}

    def _do_render(self, jid, clip, step, option, fmt):
        self.jobs[jid] = {"state": "running"}
        d = self._proj(clip)
        if not os.path.exists(os.path.join(d, "prep.json")): self._do_prep(clip)
        prep = json.load(open(os.path.join(d, "prep.json")))
        style, warn = style_for(step, option, fmt, self.answers(), self.profile)
        t0, t1 = prep["t0"], prep["t1"]; mode = (style.get("rhythm") or {}).get("key_zoom", "none")
        ideas = [] if mode == "none" else ([{"t0": t0 + 1.2, "t1": t0 + 3.4}] if mode == "punch_in" else [{"t0": t0 + 0.3, "t1": t1 - 0.3}])
        key = hashlib.sha1(json.dumps([clip, os.path.getsize(os.path.join(self.test, clip)), style, ideas, t0, t1], sort_keys=True).encode()).hexdigest()[:16]
        dst = os.path.join(self.out, key + ".mp4")
        if not os.path.exists(dst):
            os.makedirs(self.out, exist_ok=True); work = os.path.join(d, "work"); big = os.path.join(d, "clip.mp4")
            json.dump({"bg": [], "broll": []}, open(os.path.join(work, "windows.json"), "w")); json.dump(ideas, open(os.path.join(work, "key_ideas.json"), "w"))
            env = dict(os.environ, FYEM_PROJECT=d, PYTHONPATH=ENGINE, FYEM_STYLE=json.dumps(style))
            a, b = round(t0 * 25), round(t1 * 25)
            for cmd in (["captions.py"], ["compose.py", "--frames", f"{a}:{b}", "--clip", big]):
                r = subprocess.run([sys.executable, os.path.join(ENGINE, cmd[0])] + cmd[1:], cwd=work, env=env, capture_output=True, text=True)
                if r.returncode: raise RuntimeError(f"{cmd[0]} failed:\n" + (r.stdout + r.stderr)[-500:])
            w, h = probe(big); sc = "432:768" if h > w else "768:432"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", big, "-an", "-vf", f"scale={sc}:flags=lanczos", "-c:v", "libx264", "-crf", "29", "-preset", "fast",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst + ".part.mp4"], check=True)
            os.replace(dst + ".part.mp4", dst)
        self.jobs[jid] = {"state": "done", "url": f"/preview/{key}.mp4", "warnings": warn}
