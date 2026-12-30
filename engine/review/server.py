"""./fyem review <project>: a page on this computer only (127.0.0.1) where the creator reviews a video.

Rough-cut mode (a project made from raw footage): the cut plays next to the transcript of everything that was filmed; removed
pieces are greyed with the reason, can be heard and brought back, whole or word by word; kept words can be cut (mouse or keyboard); notes go to a moment. "Apply my changes"
re-renders the cut; "Approve the cut" makes it the video's source (project.yaml) so the assistant can go on to the graphics.
Everything is saved in work/cut/review.json.

Final-video mode (the learning loop, docs/PLAN_V4.md §6): the finished video plays; the creator stops at a moment and reacts
(remove, too much, too little, wrong word, too fast, keep this, more like this) or writes a note. Each note is tied to what is on
screen then (caption, picture, sound, zoom, layout), saved in work/review.json and added to <profile>/taste/log.yaml as a rule
candidate for the assistant."""
import os, sys, json, re, threading, time, webbrowser, mimetypes, subprocess
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.dirname(HERE)
WEB = os.path.join(HERE, "web")
REACTIONS = ["remove", "too much", "too little", "wrong word", "too fast", "keep this", "more like this"]


def _load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return default


class Review:
    def __init__(self, project, mode=None):
        self.project = os.path.abspath(project)
        if not os.path.exists(os.path.join(self.project, "project.yaml")): raise SystemExit(f"no project.yaml in {self.project}")
        os.environ["FYEM_PROJECT"] = self.project
        if ENGINE not in sys.path: sys.path.insert(0, ENGINE)
        import config, roughcut
        self.C, self.R = config, roughcut
        self.work = config.WORK; self.cut = roughcut.CUT
        self.final = os.path.join(config.OUT, f"{config.NAME}_final.mp4")
        has_raw = bool(config.PROJ.get("raw"))
        status = (config.PROJ.get("cut") or {}).get("status")
        import storyboard
        self.SB = storyboard
        board = storyboard.status(self.project)
        waiting = board not in (None, "approved") and os.path.exists(os.path.join(self.work, "storyboard.json"))
        self.mode = mode or ("cut" if has_raw and status != "approved" else "storyboard" if waiting else "cut" if has_raw and not os.path.exists(self.final) else "final")
        if self.mode == "storyboard" and not os.path.exists(os.path.join(self.work, "storyboard.json")):
            raise SystemExit("no storyboard yet: ./fyem run <project>")
        if self.mode == "cut" and not os.path.exists(os.path.join(self.cut, "cuts.json")):
            raise SystemExit("no rough cut to review yet: ./fyem cut <project>, then ./fyem cut <project> --render")
        if self.mode == "final" and not os.path.exists(self.final):
            raise SystemExit(f"no finished video to review yet ({self.final}): ./fyem run <project>")
        self.lock = threading.Lock(); self.job = {"state": "idle"}
        self.rfile = os.path.join(self.cut, "review.json") if self.mode == "cut" else os.path.join(self.work, "storyboard_review.json" if self.mode == "storyboard" else "review.json")

    # ---- the review file --------------------------------------------------------------------------------------------------
    def data(self):
        d = _load(self.rfile, {})
        for k in ("edits", "applied", "notes"): d.setdefault(k, [])
        return d

    def save(self, d):
        os.makedirs(os.path.dirname(self.rfile), exist_ok=True)
        self.R.save_json(self.rfile, d)

    def status(self):
        import yaml
        return ((yaml.safe_load(open(os.path.join(self.project, "project.yaml"), encoding="utf-8")) or {}).get("cut") or {}).get("status")

    # ---- rough-cut mode ---------------------------------------------------------------------------------------------------
    def cut_state(self):
        R = self.R
        files, W, D = R.load_words(); cuts = R.load_cuts()
        flags = R.kept_flags(W, cuts["keep"])
        prop = _load(os.path.join(self.cut, "proposal.json"), {})
        rendered = _load(os.path.join(self.cut, "render.json"), {})
        current = rendered.get("hash") == R.keep_hash(cuts) and os.path.exists(os.path.join(self.cut, "preview.mp4"))
        clock = {}
        if current:
            for w in _load(os.path.join(self.cut, "words_cut.json"), []): clock[(w["file"], w["raw_s"])] = w["s"]
        words = []
        for f, Wf in enumerate(W):
            rm = [r for r in prop.get("removed", []) if r["file"] == f]
            row = []
            for i, w in enumerate(Wf):
                why = None
                if not flags[f][i]:
                    m = (w["s"] + w["e"]) / 2
                    why = next((r["why"] for r in rm if r["t0"] - 0.01 <= m <= r["t1"] + 0.01), "you")
                row.append({"w": w["w"], "s": w["s"], "e": w["e"], "k": flags[f][i], "why": why, "c": clock.get((f, w["s"]))})
            words.append(row)
        d = self.data()
        return {"mode": "cut", "lang": self.C.LANG.get("code", "ro"), "name": self.C.NAME, "status": self.status(),
                "files": [os.path.basename(p) for p in files], "words": words, "reasons": R.REASONS,
                "raw": round(sum(D), 2), "seconds": round(sum(k["t1"] - k["t0"] for k in cuts["keep"]), 2),
                "render": {**self.job, "current": current, "seconds": rendered.get("seconds"), "at": rendered.get("at")},
                "video": "/media/cut.mp4?v=" + str(rendered.get("at", "")).replace(" ", "_"),
                "edits": d["edits"], "notes": d["notes"]}

    def edit(self, body):
        """one change, or {"edits": [...]}: the pieces of one action, undone together (`g`)"""
        new = body.get("edits") or [body]
        if any(e.get("op") not in ("restore", "remove") for e in new): raise ValueError("unknown change")
        with self.lock:
            d = self.data(); g = max([e.get("g", 0) for e in d["edits"]], default=0) + 1
            d["edits"] += [{"op": e["op"], "file": int(e["file"]), "t0": float(e["t0"]), "t1": float(e["t1"]), "text": str(e.get("text", ""))[:300], "g": g} for e in new]
            self.save(d)

    def undo(self):
        with self.lock:
            d = self.data()
            if not d["edits"]: return
            g = d["edits"].pop().get("g")
            if g is not None: d["edits"] = [e for e in d["edits"] if e.get("g") != g]
            self.save(d)

    def apply(self):
        with self.lock:
            if self.job.get("state") == "running": return
            d = self.data()
            if d["edits"]:
                files, W, D = self.R.load_words(); cuts = self.R.load_cuts()
                cuts = self.R.apply_edits(cuts, W, d["edits"], self.R.opts(), D)
                self.R.save_json(os.path.join(self.cut, "cuts.json"), cuts)
                d["applied"] += [{**x, "at": time.strftime("%Y-%m-%d %H:%M:%S")} for x in d["edits"]]; d["edits"] = []
                self.save(d)
            self.job = {"state": "running"}
        threading.Thread(target=self._render, daemon=True).start()

    def _render(self):
        env = dict(os.environ, FYEM_PROJECT=self.project, PYTHONPATH=ENGINE + os.pathsep + os.environ.get("PYTHONPATH", ""))
        log = os.path.join(self.cut, "render.log")
        with open(log, "w", encoding="utf-8") as fh:
            r = subprocess.run([sys.executable, os.path.join(ENGINE, "roughcut.py"), "render"], cwd=self.work, env=env, stdout=fh, stderr=subprocess.STDOUT)
        self.job = {"state": "done"} if r.returncode == 0 else {"state": "error", "error": "".join(open(log, encoding="utf-8", errors="replace").readlines()[-8:])}

    def approve(self):
        d = self.data()
        if d["edits"]: raise ValueError("apply your changes first")
        if self.job.get("state") == "running": raise ValueError("the cut is still being rendered")
        return self.R.approve()

    # ---- final-video mode -------------------------------------------------------------------------------------------------
    def elements(self):
        w = self.work; E = []
        for c in _load(os.path.join(w, "captions.json"), []):
            E.append({"kind": "caption", "label": c.get("text", ""), "t0": c["f0"] / 25, "t1": c["f1"] / 25})
        for c in _load(os.path.join(w, "cards.json"), []):
            E.append({"kind": "picture", "label": c.get("name", ""), "t0": c["t0"], "t1": c["t1"]})
        for e in _load(os.path.join(w, "sfx_events.json"), []):
            E.append({"kind": "sound", "label": f'{e.get("type", "")}: {e.get("note", "")}'.strip(": "), "t0": e["t"] - 0.3, "t1": e["t"] + 0.6})
        for x in _load(os.path.join(w, "scenes.json"), []):
            E.append({"kind": "drawing", "label": x.get("name", ""), "t0": x["t0"], "t1": x["t1"]})
        for z in _load(os.path.join(w, "key_ideas.json"), []):
            E.append({"kind": "zoom", "label": z.get("note", ""), "t0": z["t0"], "t1": z["t1"]})
        win = _load(os.path.join(w, "windows.json"), {})
        for x in win.get("bg", []): E.append({"kind": "layout", "label": str(x.get("name") or x.get("layout") or ""), "t0": x["t0"], "t1": x["t1"]})
        for x in win.get("broll", []): E.append({"kind": "b-roll", "label": os.path.basename(str(x[2])), "t0": x[0], "t1": x[1]})      # [t0, t1, file, offset]
        return [dict(e, t0=round(float(e["t0"]), 3), t1=round(float(e["t1"]), 3)) for e in E]

    def final_state(self):
        words = [{"w": w["w"], "s": w["s"], "e": w["e"]} for w in _load(os.path.join(self.work, "words_final.json"), [])]
        return {"mode": "final", "lang": self.C.LANG.get("code", "ro"), "name": self.C.NAME, "words": words, "elements": self.elements(),
                "reactions": REACTIONS, "notes": self.data()["notes"],
                "video": "/media/final.mp4?v=" + str(int(os.path.getmtime(self.final)))}

    def note(self, n):
        t = round(float(n.get("t", 0)), 2); text = str(n.get("text", "")).strip()[:1000]
        reaction = n.get("reaction") if n.get("reaction") in REACTIONS else None
        if not text and not reaction: raise ValueError("write a note or pick a reaction")
        entry = {"t": t, "reaction": reaction, "text": text, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
        if self.mode == "final":
            entry["on_screen"] = [{"kind": e["kind"], "label": e["label"]} for e in self.elements() if e["t0"] <= t <= e["t1"]][:6]
            self._taste_log(entry)
        d = self.data(); d["notes"].append(entry); self.save(d)

    def _taste_log(self, entry):
        """<profile>/taste/log.yaml: every reaction is a rule candidate the assistant weighs (never the shared template)"""
        import yaml
        prof = self.C.PROFILE_DIR
        if os.path.basename(os.path.normpath(prof)) == "_template": return
        d = os.path.join(prof, "taste"); os.makedirs(d, exist_ok=True)
        item = {"date": time.strftime("%Y-%m-%d"), "project": self.C.NAME, "t": entry["t"], "reaction": entry["reaction"], "note": entry["text"],
                "on_screen": entry["on_screen"], "status": "candidate"}
        with open(os.path.join(d, "log.yaml"), "a", encoding="utf-8") as fh:
            fh.write(yaml.safe_dump([item], allow_unicode=True, sort_keys=False))

    # ---- the storyboard, before the video is rendered (engine/storyboard.py) ------------------------------------------------
    def board_state(self):
        scenes = _load(os.path.join(self.work, "storyboard.json"), {}).get("scenes", []); d = _load(self.rfile, {})
        v = int(os.path.getmtime(os.path.join(self.work, "storyboard.json")))
        if d.get("drawn") != v: d = {}                       # a redrawn storyboard is judged afresh
        return {"mode": "storyboard", "lang": self.C.LANG.get("code", "ro"), "name": self.C.NAME, "status": self.SB.status(self.project),
                "scenes": [dict(s, image=f"/media/scene/{s['id']}.jpg?v={v}", decision=d.get("scenes", {}).get(s["id"])) for s in scenes],
                "note": d.get("note", "")}

    def _board_save(self, d):
        d["drawn"] = int(os.path.getmtime(os.path.join(self.work, "storyboard.json"))); self.R.save_json(self.rfile, d)

    def decide(self, body):
        """one scene: ok | change (with a note) | remove"""
        st = self.board_state(); sid = body.get("id"); what = body.get("decision")
        if sid not in [s["id"] for s in st["scenes"]] or what not in ("ok", "change", "remove"): raise ValueError("which scene, and ok, change or remove?")
        note = str(body.get("note", "")).strip()[:1000]
        if what == "change" and not note: raise ValueError("say what to change")
        d = {"scenes": {s["id"]: s["decision"] for s in st["scenes"] if s["decision"]}, "note": st["note"]}
        d["scenes"][sid] = {"decision": what, "note": note}; self._board_save(d)
        if st["status"] == "changes" or st["status"] == "approved": self.SB.set_status(self.project, "pending")

    def board_finish(self, body):
        """"approve" -> the video may be rendered; "send" -> the assistant makes the changes and draws the storyboard again"""
        st = self.board_state(); asked = [s for s in st["scenes"] if (s["decision"] or {}).get("decision") in ("change", "remove")]
        note = str(body.get("note", "")).strip()[:2000]
        d = {"scenes": {s["id"]: s["decision"] for s in st["scenes"] if s["decision"]}, "note": note}
        if body.get("approve"):
            if asked: raise ValueError("you asked for changes: send them, or mark those scenes ok")
            self._board_save(d); self.SB.set_status(self.project, "approved"); return
        if not asked and not note: raise ValueError("nothing to change yet")
        self._board_save(d); self.SB.set_status(self.project, "changes")
        for s in asked:                                      # what they turn down teaches the taste too
            self._taste_log({"t": s["t0"], "reaction": "remove" if s["decision"]["decision"] == "remove" else None, "text": s["decision"]["note"],
                             "on_screen": [{"kind": i["kind"], "label": i["label"]} for i in s["items"]][:6]})

    def state(self):
        return self.cut_state() if self.mode == "cut" else self.board_state() if self.mode == "storyboard" else self.final_state()


def make_handler(rv):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self, *a): pass

        def _send(self, code, body, ctype="application/json"):
            if isinstance(body, (dict, list)): body = json.dumps(body, ensure_ascii=False).encode()
            elif isinstance(body, str): body = body.encode()
            self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)

        def _file(self, path):
            if not os.path.isfile(path): return self._send(404, {"error": "not found"})
            size = os.path.getsize(path); ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"; rng = self.headers.get("Range")
            a, b, code = 0, size - 1, 200
            if rng and (m := re.match(r"bytes=(\d*)-(\d*)", rng)):
                if m.group(1): a = int(m.group(1))
                if m.group(2): b = min(int(m.group(2)), size - 1)
                if not m.group(1) and m.group(2): a, b = max(0, size - int(m.group(2))), size - 1
                code = 206
            self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(b - a + 1))
            if code == 206: self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
            self.end_headers()
            try:
                with open(path, "rb") as f:
                    f.seek(a); left = b - a + 1
                    while left > 0:
                        chunk = f.read(min(1 << 20, left))
                        if not chunk: break
                        self.wfile.write(chunk); left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError): pass

        def do_GET(self):
            u = urlparse(self.path).path
            try:
                if u in ("/", "/index.html"): return self._file(os.path.join(WEB, "index.html"))
                if u in ("/app.js", "/style.css"): return self._file(os.path.join(WEB, u[1:]))
                if u == "/api/state": return self._send(200, rv.state())
                if u == "/media/cut.mp4": return self._file(os.path.join(rv.cut, "preview.mp4"))
                if m := re.fullmatch(r"/media/scene/(s\d+)\.(jpg|mp4)", u): return self._file(os.path.join(rv.work, "storyboard", f"{m.group(1)}.{m.group(2)}"))
                if u == "/media/final.mp4": return self._file(rv.final)
                if m := re.fullmatch(r"/media/raw/(\d+)\.wav", u): return self._file(os.path.join(rv.R.sub(int(m.group(1))), "work", "listen.wav"))
                if m := re.fullmatch(r"/font/([\w.-]+\.ttf)", u): return self._file(os.path.join(rv.C.ROOT, "profiles", "_template", "fonts", m.group(1)))
                self._send(404, {"error": "not found"})
            except SystemExit as e: self._send(409, {"error": str(e)})
            except Exception as e: self._send(500, {"error": f"{type(e).__name__}: {e}"})

        def do_POST(self):
            u = urlparse(self.path).path
            n = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
                if u == "/api/edit" and rv.mode == "cut": rv.edit(body)
                elif u == "/api/undo" and rv.mode == "cut": rv.undo()
                elif u == "/api/apply" and rv.mode == "cut": rv.apply()
                elif u == "/api/approve" and rv.mode == "cut":
                    src = rv.approve(); return self._send(200, {"ok": True, "source": src, "state": rv.state()})
                elif u == "/api/scene" and rv.mode == "storyboard": rv.decide(body)
                elif u == "/api/storyboard" and rv.mode == "storyboard": rv.board_finish(body)
                elif u == "/api/play" and rv.mode == "storyboard":
                    sid = str(body.get("id"))
                    if rv.SB.status(rv.project) == "approved" and not os.path.exists(os.path.join(rv.work, "storyboard", sid + ".mp4")):
                        raise ValueError("approved: the whole video is being made")      # drawing a scene now would collide with the render
                    with rv.lock: rv.SB.play(rv.project, sid)                           # one scene at a time: it uses the work folder
                    return self._send(200, {"ok": True, "video": f"/media/scene/{body.get('id')}.mp4"})
                elif u == "/api/note": rv.note(body)
                else: return self._send(404, {"error": "not found"})
                self._send(200, {"ok": True, "state": rv.state()})
            except (ValueError, SystemExit) as e: self._send(409, {"error": str(e)})
            except Exception as e: self._send(500, {"error": f"{type(e).__name__}: {e}"})
    return H


def serve(project, mode=None):
    rv = Review(project, mode)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(rv))
    return rv, srv


def main(project, mode=None, open_browser=True):
    rv, srv = serve(project, mode)
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    what = {"cut": "the rough cut", "storyboard": "the storyboard"}.get(rv.mode, "the finished video")
    print(f"review page ({what}): {url}\n(everything is saved as the creator works; Ctrl+C stops the page)", flush=True)
    if open_browser: webbrowser.open(url)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    d = rv.data()
    print(f"\nstopped. notes: {len(d['notes'])}" + (f", changes not applied yet: {len(d['edits'])}" if rv.mode == "cut" else ""))
    if rv.mode == "cut": print("status:", rv.status(), "(approved = the assistant can go on: ./fyem run <project>)")
    return 0
