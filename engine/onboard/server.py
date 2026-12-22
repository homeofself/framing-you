"""`./fyem onboard [--profile <folder>] [--step <id>] [--no-open]`: a small local web server (stdlib only) and the onboarding page.

`/` is onboarding v4 (three sessions, the taste: docs/ONBOARDING.md); `/v3` is the v3 page (the example cards), same server, same answers.
Every answer is saved at once to <profile>/onboarding.json. "Finalizează" writes style.yaml + brief.yaml, the server stops, and the
command prints the summary (the assistant reads it as the command's output). Files the client uploads (a clip, a brand book, a font)
are saved inside the profile folder. Nothing leaves the machine: the server listens on 127.0.0.1 only."""
import os, sys, json, re, shutil, threading, time, webbrowser, mimetypes, subprocess
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import steps as ST
import compile as CP
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))       # engine/, for matching.py
import matching as MT
import previews as PV
import refs as RF
import document as DOC
import taste as TS
import board as BD
import materials as MA

HERE = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.join(HERE, "web"); EX = os.path.join(HERE, "examples")
ROOT = os.path.dirname(os.path.dirname(HERE))
UP = {"clip": "test", "brand": "brand", "font": "fonts", "ref": "refs", "viral": "viral", "sfx": "sfx",
      "writing": "taste/evidence/writing", "love": "taste/evidence/love", "dislike": "taste/evidence/dislike", "caption": "taste/evidence/captions",
      "screenshot": "taste/evidence/screenshots"}


class State:
    def __init__(self, profile, first=None):
        self.dir = profile; self.file = os.path.join(profile, "onboarding.json"); self.lock = threading.Lock()
        self.data = {"answers": {}, "current": first or "A1", "current4": "A1", "done": False}
        if os.path.exists(self.file):
            try: self.data.update(json.load(open(self.file, encoding="utf-8")))
            except Exception: pass
        if first: self.data["current" if first in ST.BY_ID and first not in ST.V4_BY_ID else "current4"] = first
        self.data.setdefault("current4", "A1")
    def save(self):
        with self.lock:
            os.makedirs(self.dir, exist_ok=True)                  # the profile folder may have been moved away while the page was open
            tmp = self.file + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f: json.dump(self.data, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.file)


def example_path(step, opt_id, fmt=None):
    """engine/onboard/examples/<step>/<option>.mp4, or <9x16|16x9>_<option>.mp4 for a per-format step (what the page asks for)"""
    pre = fmt.replace(":", "x") + "_" if fmt and fmt != "all" else ""
    return os.path.join(EX, step["id"], pre + opt_id + ".mp4")


def missing_examples():
    """cards without an example video: [(step id, format or None, option id)] (the font steps draw the phrase in the font itself)"""
    out = []
    for s in ST.STEPS:
        if s["type"] != "cards" or s["id"] in ("C1", "C2"): continue
        for fmt, opts in ([(f, o_) for f, o_ in s["options_by_format"].items()] if s.get("options_by_format")
                          else [(f, s["options"]) for f in (["9:16", "16:9"] if s.get("per_format") else [None])]):
            for opt in opts:
                pth = example_path(s, opt["id"], fmt)
                if s.get("still"): pth = pth[:-4] + ".jpg"
                if not os.path.exists(pth): out.append((s["id"], fmt, opt["id"]))
    return out


def steps_for_page(version=3, profile=None):
    """the steps the page draws: v3 (phases A-D, the example cards) or v4 (sessions S1-S3). C13 is left out while engine/effects/effects.yaml
    is missing (no textured effects to offer); its cards show the effect's own preview."""
    if version == 4:                                 # what the creator already gave (./fyem materials) is not asked again
        given = MA.STEPS if profile and MA.ready(profile) else set()
        return {"version": 4, "sessions": ST.SESSIONS, "steps": [s for s in ST.steps_v4() if s["id"] not in given]}
    out = []
    for s in ST.STEPS:
        s = json.loads(json.dumps(s))
        if s.get("effects"):
            if not s.get("options"): continue
            for opt in s["options"]: opt["has_video"] = bool(opt.get("preview")); opt["fx"] = opt.get("preview")
        for opts in [s.get("options") or []] + list((s.get("options_by_format") or {}).values()):
            for opt in opts:
                if not s.get("effects"): opt["has_video"] = any(os.path.exists(example_path(s, opt["id"], f)[:-4] + (".jpg" if s.get("still") else ".mp4")) for f in (None, "9:16", "16:9"))
        out.append(s)
    return {"version": 3, "phases": ST.PHASES, "steps": out}


def lang_of(state):
    a = state.data["answers"]; return a.get("A1") if a.get("A1") in ("ro", "en") else "ro"


def doc_name(lang): return "identitatea-mea-video.md" if lang == "ro" else "my-video-identity.md"


def board_job(state, pv, choice):
    """the four stills of one combination of the storyboard (rendered once, then served from the cache)"""
    d = BD.load(state.dir)
    return pv.board_request(BD.style_of(state.dir, choice, state.data["answers"]), BD.graphics(d, choice["graphics"], choice.get("amount")))


def look_jobs(state, pv, pick):
    """every look on the client's own clip: {look: {"stills": job, "demo": job}}. The stills and the demos (with sound) render when the machine has
    nothing else to do; a demo somebody presses play on goes first (`first`)"""
    d = BD.load(state.dir); out = {}
    for g in BD.looks():
        st = BD.style_of(state.dir, dict(pick, graphics=g, amount="more"), state.data["answers"]); sc = BD.graphics(d, g)
        st = TS.merge(st, {"rhythm": {"key_zoom": "none"}})                     # a zoom would take the place of one of the scenes
        out[g] = {"stills": pv.board_request(st, sc, idle=True), "demo": pv.full_request(st, {"kind": "board", "scenes": sc}, idle=True)}
    return out


def taste_previews(state, pv, queue_pairs=True):
    """the previews of onboarding v4: the storyboard as recommended (or as chosen), then the pairs of the eye test.
    Asking is idempotent: a preview that is rendered or queued is not queued again. -> {"board": job, "directions": {id: job}, "pairs": {id: {a, b}}}"""
    out = {"board": None, "directions": {}, "pairs": {}}
    if not pv.clip_for(): return out
    d = TS.directions(state.dir)
    if d and TS.validate_directions(d, state.dir): d = None
    if BD.ready(state.dir): out["board"] = board_job(state, pv, BD.chosen(state.dir) or BD.load(state.dir)["recommend"])
    elif d:                                        # a profile from before the storyboard: its three directions
        for x in d["directions"]:
            st, g = TS.direction_spec(d, x["id"]); out["directions"][x["id"]] = pv.full_request(st, g)
    pr = TS.pairs(state.dir)
    if (BD.chosen(state.dir) or (d or {}).get("choice")) and queue_pairs and pr and not TS.validate_pairs(pr, state.dir, d):
        st, g = TS.chosen_spec(state.dir)
        for x in pr["pairs"]:
            if x.get("kind", "ab") != "ab": continue
            out["pairs"][x["id"]] = {side: pv.full_request(TS.merge(st, (x[side] or {}).get("style") or {}),
                                                           (x[side] or {}).get("graphic", g) if (x[side] or {}).get("graphic") != "none" else {"kind": "none"}, short=True)
                                     for side in ("a", "b")}
    return out


def safe_name(n):
    n = os.path.basename(unquote(n)); n = re.sub(r"[^\w.\- ()]+", "_", n).strip(" .")
    return n or "file"


def make_handler(state, finish_cb, pv, rf, rv):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self, *a): pass
        def _send(self, code, body, ctype="application/json", extra=None):
            if isinstance(body, (dict, list)): body = json.dumps(body, ensure_ascii=False).encode()
            elif isinstance(body, str): body = body.encode()
            self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (extra or {}).items(): self.send_header(k, v)
            self.end_headers(); self.wfile.write(body)
        def _file(self, path):
            if not os.path.isfile(path): return self._send(404, {"error": "not found"})
            size = os.path.getsize(path); ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"; rng = self.headers.get("Range")
            a, b = 0, size - 1; code = 200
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
            u = urlparse(self.path); p = u.path
            if p in ("/", "/index.html"): return self._file(os.path.join(WEB, "index.html"))
            if p in ("/v3", "/v3/"): return self._file(os.path.join(WEB, "index.html"))          # app.js reads the path: v3 mode
            if p in ("/app.js", "/style.css", "/v3/app.js", "/v3/style.css"): return self._file(os.path.join(WEB, p.split("/")[-1]))
            if p == "/api/steps": return self._send(200, steps_for_page(3 if (parse_qs(u.query).get("v") or ["4"])[0] == "3" else 4, state.dir))
            if p == "/api/state":
                d = dict(state.data); d["profile"] = state.dir; d["files"] = {k: sorted(f for f in os.listdir(os.path.join(state.dir, v)) if not f.startswith(".")) if os.path.isdir(os.path.join(state.dir, v)) else [] for k, v in UP.items()}
                return self._send(200, d)
            if p == "/api/recommend": return self._send(200, MT.recommend(state.data["answers"]))
            # ---- onboarding v4: the taste (engine/onboard/taste.py)
            if p == "/api/taste/state":
                stg = TS.stage(state.dir); pvs = taste_previews(state, pv)
                return self._send(200, {"stage": stg, "previews": pvs, "window": pv.window_info(), "clips": pv.state()["clips"]})
            if p == "/api/taste/evidence":
                idx = TS.index(state.dir, False)
                return self._send(200, {"items": idx.get("items", []), "sheets": idx.get("sheets", {}), "missing": TS.session1_missing(state.dir, state.data["answers"])})
            if p == "/api/taste/text":
                f = os.path.join(TS.kind_dir(state.dir, "writing"), ".text", safe_name((parse_qs(u.query).get("name") or [""])[0]) + ".txt")
                return self._send(200, open(f, encoding="utf-8").read() if os.path.exists(f) else "", "text/plain; charset=utf-8")
            if p == "/api/taste/audience": return self._send(200, TS.audience_view(state.dir, lang_of(state)))
            if p == "/api/taste/board":
                out = BD.public(state.dir, lang_of(state))
                if out["ready"] and pv.clip_for(): out["preview"] = board_job(state, pv, out["choice"] or out["recommend"])
                return self._send(200, out)
            if p == "/api/taste/board/looks":
                if not BD.ready(state.dir) or not pv.clip_for(): return self._send(200, {})
                b = BD.public(state.dir, lang_of(state)); return self._send(200, look_jobs(state, pv, b["recommend"]))
            if p == "/api/taste/mirror": return self._send(200, TS.mirror(state.dir, lang_of(state)))
            if p == "/api/taste/directions":
                d = TS.directions(state.dir) or {}; bad = TS.validate_directions(d, state.dir) if d else ["directions.yaml is not written yet"]
                lang = lang_of(state); pvs = taste_previews(state, pv, False)["directions"]
                return self._send(200, {"ready": not bad, "problems": bad, "choice": d.get("choice"), "axes": list(TS.AXES),
                                        "directions": [{"id": x["id"], "name": TS._t(x.get("name"), lang), "built_from": TS._t(x.get("built_from"), lang), "axes": x.get("axes"),
                                                        "preview": pvs.get(x["id"])} for x in d.get("directions") or []] if not bad else []})
            if p == "/api/taste/eye":
                st_ = TS.eye_state(state.dir, lang_of(state)); pvs = taste_previews(state, pv)["pairs"] if st_.get("ready") else {}
                for x in st_.get("pairs", []): x["preview"] = pvs.get(x["id"])
                return self._send(200, st_)
            if p == "/api/taste/rules":
                r = TS.rules(state.dir); bad = TS.validate_rules(r, state.dir) if r else ["rules.yaml is not written yet"]
                style = CP.compile_all(state.dir, state.data["answers"])[0] if not bad else None
                return self._send(200, {"ready": not bad, "problems": bad, "markdown": "\n".join(TS.constitution(state.dir, lang_of(state), style)) if not bad else "",
                                        "score": (TS._choices(state.dir) or {}).get("score")})
            if p == "/api/full": return self._send(200, pv.full_state((parse_qs(u.query).get("key") or [""])[0]))
            if p.startswith("/taste/"):      # the evidence: thumbnails and contact sheets, nothing outside taste/evidence
                rel = os.path.normpath(unquote(p[7:]))
                if rel.startswith("..") or os.path.isabs(rel) or not rel.startswith("evidence"): return self._send(403, {"error": "no"})
                return self._file(os.path.join(state.dir, "taste", rel))
            if p.startswith("/fx/"):         # the preview of a textured effect (engine/effects/, when it exists)
                rel = os.path.normpath(unquote(p[4:]))
                if rel.startswith("..") or os.path.isabs(rel) or ":" in rel: return self._send(403, {"error": "no"})     # ":" = a Windows drive
                return self._file(os.path.join(os.path.dirname(ST.EFFECTS), rel))
            if p == "/api/preview/state": return self._send(200, pv.state())
            if p == "/api/refs": return self._send(200, rf.state())
            if p == "/api/viral": return self._send(200, rv.state())
            if p.startswith("/viral/"): return self._file(os.path.join(rv.dir, safe_name(p[7:])))
            if p in ("/api/document", "/api/document.zip"):            # everything the creator filled in, for their AI assistant
                lang = state.data["answers"].get("A1") if state.data["answers"].get("A1") in ("ro", "en") else "ro"
                nm = "identitatea-mea-video" if lang == "ro" else "my-video-identity"
                if p.endswith(".zip"): return self._send(200, DOC.zip_bytes(state.dir, lang), "application/zip", {"Content-Disposition": f'attachment; filename="{nm}.zip"'})
                return self._send(200, DOC.build(state.dir, lang), "text/markdown; charset=utf-8", {"Content-Disposition": f'attachment; filename="{nm}.md"'})
            if p == "/api/proposal":
                pf = os.path.join(state.dir, "proposal", "proposal.json")
                return self._send(200, json.load(open(pf, encoding="utf-8")) if os.path.exists(pf) else {"items": []})
            if p.startswith("/proposal/"): return self._file(os.path.join(state.dir, "proposal", safe_name(p[10:])))
            if p.startswith("/refs/"): return self._file(os.path.join(rf.dir, safe_name(p[6:])))
            if p == "/api/preview/job": return self._send(200, pv.job((parse_qs(u.query).get("id") or [""])[0]))
            if p.startswith("/preview/"): return self._file(os.path.join(pv.out, safe_name(p[9:])))
            if p == "/api/copy": return self._send(200, copy_text(state), "text/plain; charset=utf-8")
            if p.startswith("/ex/"):
                rel = os.path.normpath(unquote(p[4:]))
                if rel.startswith(".."): return self._send(403, {"error": "no"})
                return self._file(os.path.join(EX, rel))
            if p.startswith("/font/"):       # the starter fonts, so the page can show text in them
                return self._file(os.path.join(ROOT, "profiles", "_template", "fonts", safe_name(p[6:])))
            if p.startswith("/sfx/"):        # the pop sounds of C16: the creator's own, else the starter ones
                own = os.path.join(state.dir, "sfx", safe_name(p[5:]))
                return self._file(own if os.path.exists(own) else os.path.join(ROOT, "profiles", "_template", "sfx", safe_name(p[5:])))
            if p.startswith("/clip/"):       # the client's own clip, for preview cards
                return self._file(os.path.join(state.dir, "test", safe_name(p[6:])))
            return self._send(404, {"error": "not found"})
        def do_POST(self):
            u = urlparse(self.path); q = parse_qs(u.query); n = int(self.headers.get("Content-Length") or 0)
            if u.path == "/api/upload":
                kind = (q.get("kind") or [""])[0]; name = safe_name((q.get("name") or ["file"])[0])
                if kind not in UP: return self._send(400, {"error": "kind"})
                if kind in TS.KINDS and not TS.accepts(kind, name):
                    self.rfile.read(n); return self._send(400, {"error": "type", "accept": list(TS.TEXT if kind == "writing" else TS.IMAGE)})
                d = os.path.join(state.dir, UP[kind]); os.makedirs(d, exist_ok=True); dst = os.path.join(d, name)
                with open(dst + ".part", "wb") as f:
                    left = n
                    while left > 0:
                        chunk = self.rfile.read(min(1 << 20, left))
                        if not chunk: break
                        f.write(chunk); left -= len(chunk)
                os.replace(dst + ".part", dst)
                if kind == "clip": pv.ensure_prep()                      # get the clip ready for "vezi pe clipul meu" while the client goes on
                if kind == "ref": rf.add_file(name)                       # a reference video dropped in: measured, not downloaded
                if kind == "viral": rv.add_file(name)
                if kind == "sfx": c16 = state.data["answers"].setdefault("C16", {}); c16["pop"] = "own"; c16["pop_file"] = name; state.save()
                if kind in TS.KINDS or (kind in ("clip", "brand") and TS.is_v4(state.dir)):
                    idx = TS.index(state.dir); it = next((x for x in idx["items"] if x["name"] == name and x["kind"] == kind), None)
                    if it and it.get("error"): return self._send(200, {"ok": True, "file": name, "error": it["error"]})
                return self._send(200, {"ok": True, "file": name})
            body = json.loads(self.rfile.read(n) or b"{}")
            if u.path == "/api/taste/start":                              # the v4 page opened: the profile gets its taste/ folder
                os.makedirs(os.path.join(state.dir, "taste", "evidence"), exist_ok=True); pv.full_wanted = True; pv.ensure_prep()
                return self._send(200, {"stage": TS.stage(state.dir)})
            if u.path == "/api/taste/text":
                if not (body.get("text") or "").strip(): return self._send(400, {"error": "empty"})
                name = TS.add_text(state.dir, body["text"], body.get("title")); TS.index(state.dir); return self._send(200, {"ok": True, "file": name})
            if u.path == "/api/taste/audience":                           # their corrections, then "yes, that is my business"
                try: TS.audience_save(state.dir, body.get("fields") or {})
                except ValueError as e: return self._send(400, {"error": str(e)})
                state.data["answers"]["V15"] = {"confirmed": True}; state.save()
                return self._send(200, {"ok": True, "stage": TS.stage(state.dir)})
            if u.path in ("/api/taste/board/preview", "/api/taste/board/play", "/api/taste/board/choose", "/api/taste/board/demo"):
                pick = body.get("pick") or {}; known = BD.ids()
                if not BD.ready(state.dir) or set(pick) != set(known) or any(pick[k] not in known[k] for k in known): return self._send(400, {"error": "pick one option in each category"})
                if u.path.endswith("/demo"):                                 # play one look, all of its scenes, before anything else that waits
                    job = look_jobs(state, pv, BD.public(state.dir, lang_of(state))["recommend"]).get(pick["graphics"])
                    if not job: return self._send(400, {"error": "no demo for this one"})
                    pv.first(job["demo"]["key"]); return self._send(200, job["demo"])
                if u.path.endswith("/preview"): return self._send(200, board_job(state, pv, pick))
                if u.path.endswith("/play"):
                    bd = BD.load(state.dir)
                    return self._send(200, pv.full_request(BD.style_of(state.dir, pick, state.data["answers"]), {"kind": "board", "scenes": BD.graphics(bd, pick["graphics"], pick["amount"])}))
                BD.choose(state.dir, pick)
                return self._send(200, {"ok": True, "stage": TS.stage(state.dir)})
            if u.path == "/api/taste/answer":
                try: TS.answer(state.dir, body.get("id"), body.get("answer"), body.get("note", ""))
                except (KeyError, ValueError) as e: return self._send(400, {"error": str(e)})
                return self._send(200, TS.mirror(state.dir, lang_of(state)))
            if u.path == "/api/taste/settle":
                try: TS.settle(state.dir, body.get("pair") or [], body.get("keep"), body.get("note", ""))
                except ValueError as e: return self._send(400, {"error": str(e)})
                return self._send(200, TS.mirror(state.dir, lang_of(state)))
            if u.path == "/api/taste/mix":                                # a preview of one direction with parts of another (before choosing)
                d = TS.directions(state.dir) or {}
                st, g = TS.direction_spec(d, {"base": body.get("base"), "take": body.get("take") or {}})
                return self._send(200, pv.full_request(st, g))
            if u.path == "/api/taste/choose":
                try: TS.choose(state.dir, body.get("base"), body.get("take") or {})
                except ValueError as e: return self._send(400, {"error": str(e)})
                return self._send(200, {"ok": True, "stage": TS.stage(state.dir)})
            if u.path == "/api/taste/pick":
                try: return self._send(200, TS.pick(state.dir, body.get("id"), body.get("pick"), body.get("seconds"), lang_of(state)))
                except (KeyError, ValueError) as e: return self._send(400, {"error": str(e)})
            if u.path == "/api/taste/why":
                try: TS.why(state.dir, body.get("id"), body.get("text", "")); return self._send(200, {"ok": True})
                except (KeyError, ValueError) as e: return self._send(400, {"error": str(e)})
            if u.path == "/api/refs":                                     # the links of B9: saved as the answer, then downloaded and measured in the background
                c0 = state.data["answers"].get("C0"); c0 = dict(c0) if isinstance(c0, dict) else {"path": c0 or "refs"}
                c0["links"] = body.get("text", ""); state.data["answers"]["C0"] = c0; state.save()
                rf.add_links(RF.parse_links(body.get("text", "")), body.get("cookies")); return self._send(200, rf.state())
            if u.path == "/api/viral":                                    # B9: the creator's own best videos, downloaded + transcribed
                state.data["answers"]["B9"] = body.get("text", ""); state.save()
                rv.language = (state.data["answers"].get("A5") or {}).get("language")
                rv.add_links(RF.parse_links(body.get("text", "")), body.get("cookies")); return self._send(200, rv.state())
            if u.path == "/api/reveal":                                   # "Deschide folderul": show the downloaded videos in Finder
                d = {"refs": rf.dir, "viral": rv.dir}.get(body.get("kind"))
                if d: os.makedirs(d, exist_ok=True); os.startfile(d) if os.name == "nt" else subprocess.run(["open", d])   # Explorer | Finder
                return self._send(200, {"ok": bool(d)})
            if u.path == "/api/proposal":                                 # C17: the creator approves or asks for something else, item by item
                pf = os.path.join(state.dir, "proposal", "proposal.json"); pr = json.load(open(pf, encoding="utf-8")) if os.path.exists(pf) else {"items": []}
                i = int(body.get("i", -1))
                if 0 <= i < len(pr["items"]):
                    if body.get("decision") not in ("ok", "change", "drop"): return self._send(400, {"error": "decision"})
                    pr["items"][i]["decision"] = body.get("decision"); pr["items"][i]["note"] = body.get("note", "")
                    json.dump(pr, open(pf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                    state.data["answers"]["C17"] = [{"i": k, "decision": x.get("decision"), "note": x.get("note", "")} for k, x in enumerate(pr["items"])]; state.save()
                return self._send(200, pr)
            if u.path == "/api/preview":
                return self._send(200, pv.request(body.get("step"), body.get("option"), body.get("fmt")))
            if u.path == "/api/answer":
                sid = body.get("id"); cur = "current4" if body.get("v") == 4 else "current"
                if sid not in ST.BY_ID and sid not in ST.V4_BY_ID: return self._send(400, {"error": "step"})
                state.data["answers"][sid] = body.get("value")
                if body.get("current"): state.data[cur] = body["current"]
                state.save(); return self._send(200, {"ok": True})
            if u.path == "/api/current":
                state.data["current4" if body.get("v") == 4 else "current"] = body.get("id", "A1"); state.save(); return self._send(200, {"ok": True})
            if u.path == "/api/finish":
                v4 = body.get("v") == 4 and TS.is_v4(state.dir)
                if v4 and TS.stage(state.dir)["id"] not in ("finish", "done"): return self._send(400, {"error": "not ready", "stage": TS.stage(state.dir)})
                style, brief, warn = CP.write(state.dir, state.data["answers"]); state.data["done"] = True
                if v4: state.data["current4"] = "V13"
                state.save()
                lang = lang_of(state); doc = DOC.build(state.dir, lang)
                with open(os.path.join(state.dir, doc_name(lang)), "w", encoding="utf-8") as f: f.write(doc)
                text = CP.summary(style, brief)
                finish_cb(text, warn, 4 if v4 else 3)
                return self._send(200, {"ok": True, "summary": text, "warnings": warn, "document": doc if v4 else None, "file": os.path.join(state.dir, doc_name(lang))})
            return self._send(404, {"error": "not found"})
        def do_DELETE(self):
            q = parse_qs(urlparse(self.path).query); kind = (q.get("kind") or [""])[0]; name = safe_name((q.get("name") or [""])[0])
            if (q.get("ref") or [""])[0]: rf.remove(q["ref"][0]); return self._send(200, rf.state())
            if (q.get("viral") or [""])[0]: rv.remove(q["viral"][0]); return self._send(200, rv.state())
            if kind in UP:
                p = os.path.join(state.dir, UP[kind], name)
                if os.path.isfile(p): os.remove(p)
                if kind in TS.KINDS: TS.index(state.dir)                  # the id of a removed file is never given to another one
            return self._send(200, {"ok": True})
    return H


def copy_text(state):
    """the answers as plain text, for assistants that can't run commands (pasted into the chat)"""
    style, brief, warn = CP.compile_all(state.dir, state.data["answers"])
    return "FYEM ONBOARDING ANSWERS\n\n" + CP.summary(style, brief) + "\n\n--- style.yaml ---\n" + CP.dump(style) + "\n--- brief.yaml ---\n" + CP.dump(brief)


def main(profile, step=None, open_browser=True):
    profile = os.path.abspath(profile)
    if step is None and not os.path.exists(os.path.join(profile, "onboarding.json")) or MA.state(profile):       # their files first, the page after
        if MA.state(profile): MA.take_in(profile, MA.state(profile))
        if not MA.ready(profile):
            print("The page opens after the creator's files are in: every choice on it is shown on their clip and comes from their screenshots.\nRun  ./fyem materials  and ask for one thing at a time.")
            return 2
    if not os.path.isdir(profile):                      # a new profile starts from the template (fonts, sfx, music folders)
        shutil.copytree(os.path.join(ROOT, "profiles", "_template"), profile)
    for sub in ("test", "brand", "backgrounds"): os.makedirs(os.path.join(profile, sub), exist_ok=True)
    state = State(profile, step)
    if MA.answers(profile, state.data["answers"]): state.save()
    result = {}
    srv = ThreadingHTTPServer(("127.0.0.1", 0), None)
    def finish(text, warn, version=3):
        result["summary"], result["warn"], result["v"] = text, warn, version
        threading.Thread(target=lambda: (time.sleep(1.5), srv.shutdown()), daemon=True).start()
    pv = PV.Previews(profile, lambda: state.data["answers"]); pv.full_wanted = TS.is_v4(profile); pv.ensure_prep()
    rf = RF.Refs(profile); rv = RF.Refs(profile, "viral", (state.data["answers"].get("A5") or {}).get("language"))
    srv.RequestHandlerClass = make_handler(state, finish, pv, rf, rv)
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    if step in ST.BY_ID and step not in ST.V4_BY_ID: url += "v3"            # e.g. --step C17: a card step of the v3 page
    print(f"onboarding page: {url}\nprofile: {profile}\n(the page saves every answer; close it and run the command again to continue; the v3 page with the example cards: /v3)", flush=True)
    if TS.is_v4(profile): print("taste: " + TS.stage(profile)["text"] + f"\n(the assistant: ./fyem strategy --profile {profile})", flush=True)
    if open_browser: webbrowser.open(url)
    try: srv.serve_forever()
    except KeyboardInterrupt: print("\nstopped; answers so far are saved in", state.file); return 1
    print("\nONBOARDING DONE\n" + result.get("summary", ""))
    for w in result.get("warn", []): print("warning:", w)
    print(f"\nwritten: {os.path.join(profile, 'style.yaml')}, {os.path.join(profile, 'brief.yaml')}")
    if result.get("v") == 4:
        print(f"the taste constitution is in {os.path.join(profile, doc_name(lang_of(state)))} (taste/rules.yaml compiled into style.yaml)")
        print("\nNEXT (assistant), session 3, the pilot video: edit the client's first real video with the taste; write <project>/decisions.md"
              " (every decision with the rule it comes from: taste/rules.yaml ids), then the client reviews it with  ./fyem review <project>  and"
              " every correction updates taste/rules.yaml (a `testing` rule becomes `confirmed` or is dropped). If strategy.md / strategy.yaml"
              " are missing: ./fyem strategy --profile " + profile)
        return 0
    print("\nNEXT (assistant): 1) the personal-brand strategy: run  ./fyem strategy --profile " + profile + "  and follow docs/STRATEGY.md"
          " -> strategy.md + strategy.yaml;  2) the reference videos, if any:  ./fyem refs --profile " + profile + "  (CLAUDE.md, Reference videos).")
    return 0
