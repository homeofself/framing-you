"""`./fyem onboard [--profile <folder>] [--step <id>] [--no-open]`: a small local web server (stdlib only) and the onboarding page.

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

HERE = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.join(HERE, "web"); EX = os.path.join(HERE, "examples")
ROOT = os.path.dirname(os.path.dirname(HERE))
UP = {"clip": "test", "brand": "brand", "font": "fonts", "ref": "refs", "viral": "viral", "sfx": "sfx"}


class State:
    def __init__(self, profile, first=None):
        self.dir = profile; self.file = os.path.join(profile, "onboarding.json"); self.lock = threading.Lock()
        self.data = {"answers": {}, "current": first or "A1", "done": False}
        if os.path.exists(self.file):
            try: self.data.update(json.load(open(self.file, encoding="utf-8")))
            except Exception: pass
        if first: self.data["current"] = first
    def save(self):
        with self.lock:
            os.makedirs(self.dir, exist_ok=True)                  # the profile folder may have been moved away while the page was open
            tmp = self.file + ".tmp"; json.dump(self.data, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, self.file)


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


def steps_for_page():
    out = []
    for s in ST.STEPS:
        s = json.loads(json.dumps(s))
        for opts in [s.get("options") or []] + list((s.get("options_by_format") or {}).values()):
            for opt in opts: opt["has_video"] = any(os.path.exists(example_path(s, opt["id"], f)[:-4] + (".jpg" if s.get("still") else ".mp4")) for f in (None, "9:16", "16:9"))
        out.append(s)
    return {"phases": ST.PHASES, "steps": out}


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
            if p in ("/app.js", "/style.css"): return self._file(os.path.join(WEB, p[1:]))
            if p == "/api/steps": return self._send(200, steps_for_page())
            if p == "/api/state":
                d = dict(state.data); d["files"] = {k: sorted(f for f in os.listdir(os.path.join(state.dir, v)) if not f.startswith(".")) if os.path.isdir(os.path.join(state.dir, v)) else [] for k, v in UP.items()}
                return self._send(200, d)
            if p == "/api/recommend": return self._send(200, MT.recommend(state.data["answers"]))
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
                return self._send(200, {"ok": True, "file": name})
            body = json.loads(self.rfile.read(n) or b"{}")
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
                    pr["items"][i]["decision"] = body.get("decision"); pr["items"][i]["note"] = body.get("note", "")
                    json.dump(pr, open(pf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                    state.data["answers"]["C17"] = [{"i": k, "decision": x.get("decision"), "note": x.get("note", "")} for k, x in enumerate(pr["items"])]; state.save()
                return self._send(200, pr)
            if u.path == "/api/preview":
                return self._send(200, pv.request(body.get("step"), body.get("option"), body.get("fmt")))
            if u.path == "/api/answer":
                sid = body.get("id")
                if sid not in ST.BY_ID: return self._send(400, {"error": "step"})
                state.data["answers"][sid] = body.get("value")
                if body.get("current"): state.data["current"] = body["current"]
                state.save(); return self._send(200, {"ok": True})
            if u.path == "/api/current":
                state.data["current"] = body.get("id", "A1"); state.save(); return self._send(200, {"ok": True})
            if u.path == "/api/finish":
                style, brief, warn = CP.write(state.dir, state.data["answers"]); state.data["done"] = True; state.save()
                lang = state.data["answers"].get("A1") if state.data["answers"].get("A1") in ("ro", "en") else "ro"
                open(os.path.join(state.dir, "identitatea-mea-video.md" if lang == "ro" else "my-video-identity.md"), "w", encoding="utf-8").write(DOC.build(state.dir, lang))
                text = CP.summary(style, brief)
                finish_cb(text, warn); return self._send(200, {"ok": True, "summary": text, "warnings": warn})
            return self._send(404, {"error": "not found"})
        def do_DELETE(self):
            q = parse_qs(urlparse(self.path).query); kind = (q.get("kind") or [""])[0]; name = safe_name((q.get("name") or [""])[0])
            if (q.get("ref") or [""])[0]: rf.remove(q["ref"][0]); return self._send(200, rf.state())
            if (q.get("viral") or [""])[0]: rv.remove(q["viral"][0]); return self._send(200, rv.state())
            if kind in UP:
                p = os.path.join(state.dir, UP[kind], name)
                if os.path.isfile(p): os.remove(p)
            return self._send(200, {"ok": True})
    return H


def copy_text(state):
    """the answers as plain text, for assistants that can't run commands (pasted into the chat)"""
    style, brief, warn = CP.compile_all(state.dir, state.data["answers"])
    return "FYEM ONBOARDING ANSWERS\n\n" + CP.summary(style, brief) + "\n\n--- style.yaml ---\n" + CP.dump(style) + "\n--- brief.yaml ---\n" + CP.dump(brief)


def main(profile, step=None, open_browser=True):
    profile = os.path.abspath(profile)
    if not os.path.isdir(profile):                      # a new profile starts from the template (fonts, sfx, music folders)
        shutil.copytree(os.path.join(ROOT, "profiles", "_template"), profile)
    for sub in ("test", "brand", "backgrounds"): os.makedirs(os.path.join(profile, sub), exist_ok=True)
    state = State(profile, step)
    result = {}
    srv = ThreadingHTTPServer(("127.0.0.1", 0), None)
    def finish(text, warn):
        result["summary"], result["warn"] = text, warn
        threading.Thread(target=lambda: (time.sleep(1.5), srv.shutdown()), daemon=True).start()
    pv = PV.Previews(profile, lambda: state.data["answers"]); pv.ensure_prep()
    rf = RF.Refs(profile); rv = RF.Refs(profile, "viral", (state.data["answers"].get("A5") or {}).get("language"))
    srv.RequestHandlerClass = make_handler(state, finish, pv, rf, rv)
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"onboarding page: {url}\nprofile: {profile}\n(the page saves every answer; close it and run the command again to continue)", flush=True)
    if open_browser: webbrowser.open(url)
    try: srv.serve_forever()
    except KeyboardInterrupt: print("\nstopped; answers so far are saved in", state.file); return 1
    print("\nONBOARDING DONE\n" + result.get("summary", ""))
    for w in result.get("warn", []): print("warning:", w)
    print(f"\nwritten: {os.path.join(profile, 'style.yaml')}, {os.path.join(profile, 'brief.yaml')}")
    print("\nNEXT (assistant): 1) the personal-brand strategy: run  ./fyem strategy --profile " + profile + "  and follow docs/STRATEGY.md"
          " -> strategy.md + strategy.yaml;  2) the reference videos, if any:  ./fyem refs --profile " + profile + "  (CLAUDE.md, Reference videos).")
    return 0
