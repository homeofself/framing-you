"""Self-check of the rough cut (engine/roughcut.py, ./fyem cut, ./fyem review). No models needed: the words of the test clip are
written by the test (the cache that `./fyem cut` reuses), the clip is made by ffmpeg. Run: .venv/bin/python setup/test_roughcut.py"""
import os, sys, json, shutil, subprocess, tempfile, threading, time, urllib.request
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(ROOT, "engine")
PY = sys.executable
fails = []


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond: fails.append(what)


def W(txt, t=0.3, gap=0.08, dur=0.25):
    """'word word |0.8 word' -> timed words (|x = x seconds of silence)"""
    out = []
    for tok in txt.split():
        if tok.startswith("|"): t += float(tok[1:]); continue
        out.append({"w": tok, "s": round(t, 3), "e": round(t + dur, 3), "c": 1.0, "seg": 0}); t += dur + gap
    return out


tmp = tempfile.mkdtemp(prefix="fyem_roughcut_")
try:
    # ---- a raw clip, a profile, a project ------------------------------------------------------------------------------
    raw = os.path.join(tmp, "raw take.mov")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=1080x1920:rate=25:duration=10", "-f", "lavfi",
                    "-i", "sine=frequency=220:sample_rate=48000:duration=10", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-c:a", "pcm_s16le", "-shortest", raw], check=True)
    prof = os.path.join(tmp, "profile"); os.makedirs(prof); open(os.path.join(prof, "style.yaml"), "w").write("{}\n")
    proj = os.path.join(tmp, "video")
    r = subprocess.run([PY, os.path.join(ENGINE, "cli.py"), "new", proj, "--raw", raw, "--language", "en", "--profile", prof], capture_output=True, text=True)
    check(r.returncode == 0 and "raw:" in open(os.path.join(proj, "project.yaml"), encoding="utf-8").read(), "new --raw writes raw: and cut: pending")
    r = subprocess.run([PY, os.path.join(ENGINE, "cli.py"), "run", proj, "--only", "audio"], capture_output=True, text=True)
    check(r.returncode != 0 and "not approved" in (r.stdout + r.stderr), "run waits for the approved rough cut")

    os.environ["FYEM_PROJECT"] = proj; sys.path.insert(0, ENGINE)
    import roughcut as R
    fillers, restarts, abandon = R.lang_lists(); o = dict(R.DEFAULTS)

    import cli
    other = os.path.join(tmp, "no-source"); os.makedirs(other); open(os.path.join(other, "project.yaml"), "w").write("format: '9:16'\n")
    try: cli._guard(other); passed = True
    except SystemExit: passed = False
    check(passed, "the guard only holds back raw footage: other projects run as before, with or without `source:`")

    # ---- the proposal --------------------------------------------------------------------------------------------------
    words = W("Um Today I want to tal |0.8 Today I want to talk about focus. |1.2 It is simple. |0.6 It is simple and and hard. |0.9 Wait, let me start again. |0.5 Focus wins.")
    why = R.propose([words], None, o, fillers, restarts)[0]
    get = lambda i: why[i]
    check(get(0) == "filler", "a filler sound is cut")
    check(all(why[i] for i in range(1, 6)) and not any(why[i] for i in range(6, 13)), "a false start is cut, the take after it stays")
    check(all(why[i] == "retake" for i in range(13, 16)) and not why[16], "a repeated take is cut, the LAST take stays")
    check(why[19] == "repeat" and not why[20], "'and and': the first one is cut")
    check(all(why[i] == "outtake" for i in range(22, 27)), "talk between takes ('wait, let me start again') is cut")
    check(not why[27] and not why[28], "the rest stays")
    w5 = R.propose([W("And the date, I don't know the date, wait. |0.8 The sixth of November.")], None, o, fillers, restarts, abandon)[0]
    check(all(x == "restart" for x in w5[:9]) and not any(w5[9:]), "a phrase the speaker drops ('..., wait.') is cut, what follows stays")
    w6 = R.propose([W("You just have to wait.")], None, o, fillers, restarts, abandon)[0]
    check(not any(w6), "'wait' at the very end of the talk stays")
    keep = R.segments([words], [why], o, [10.0])
    check(keep[0]["t0"] >= words[5]["e"] and keep[0]["t0"] <= words[6]["s"], "a cut never reaches into a removed word")
    long_gap = [k for k in keep if "simple" in k["text"]]
    check(len(keep) >= 3 and all(k["t1"] - k["t0"] > 0 for k in keep), "kept stretches split at removed words and long silences")
    e2 = W("Hello there, this is a test. |0.3 And here we go.")
    w2 = R.propose([e2], "Hello there, this is a test.\nAnd here we go.", o, fillers, restarts)[0]
    check(not any(w2), "script mode keeps a clean take")
    e3 = W("Hello there this is |0.7 Hello there, this is a test. |0.5 Something else entirely about cats and dogs.")
    w3 = R.propose([e3], "Hello there, this is a test.", o, fillers, restarts)[0]
    check(all(w3[:4]) and not any(w3[4:10]) and all(x == "offscript" for x in w3[10:]), "script mode: the last take of a line, off-script talk cut")
    w7 = R.propose([W("I cannot believe how fast the time goes by, I cannot believe how fast the time goes by.")], None, o, fillers, restarts)[0]
    check(w7 == ["repeat"] * 9 + [None] * 9, "a whole sentence said twice with no pause: the first one goes")
    w4 = R.propose([W("It is not about money. It is not about time. It is about you.")], None, o, fillers, restarts)[0]
    check(not any(w4), "parallel sentences ('it is not about money / time') are not taken for retakes")

    check(R.say_number("23.08,", "ro") == "douăzeci și trei zero opt" and R.say_number("1500", "en") == "one thousand five hundred"
          and R.say_number("10%", "ro") == "zece la sută", "numbers are said the way they sound, for the aligner")

    # ---- edits -----------------------------------------------------------------------------------------------------------
    k2 = R.restore(keep, words, 0, words[0]["s"], words[0]["e"], o, 10.0)
    check(any(k["t0"] <= words[0]["s"] and k["t1"] >= words[0]["e"] for k in k2), "bring back a removed word")
    k3 = R.remove(keep, words, 0, words[9]["s"], words[10]["e"], o, 10.0)
    fl = R.kept_flags([words], k3)[0]
    check(not fl[9] and not fl[10] and fl[8] and fl[11], "cut two kept words, their neighbours stay")

    # ---- the audio joins -----------------------------------------------------------------------------------------------
    t = np.arange(48000 * 3) / 48000; a = (0.5 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)[:, None]
    au = R.join_audio([(0, 0, 10), (0, 23, 40), (0, 51, 60)], [a])
    check(len(au) == 36 * 1920, "the sound is exactly as long as the picture")
    check(float(np.abs(np.diff(au[:, 0])).max()) < 1.5 * float(np.abs(np.diff(a[:, 0])).max()), "no clicks at the joins")

    # ---- ./fyem cut, --render (the words cache stands in for the transcription) -----------------------------------------
    sub = os.path.join(proj, "work", "cut", "src1"); os.makedirs(os.path.join(sub, "work"), exist_ok=True)
    R.save_json(os.path.join(sub, "words.json"), {"file": raw, "duration": 10.0, "words": words})
    R.save_json(os.path.join(sub, "stamp.json"), {"path": os.path.abspath(raw), "size": os.path.getsize(raw), "mtime": int(os.path.getmtime(raw)), "language": "en"})
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", os.path.join(sub, "work", "listen.wav")], check=True)
    r = subprocess.run([PY, os.path.join(ENGINE, "cli.py"), "cut", proj], capture_output=True, text=True)
    cuts = json.load(open(os.path.join(proj, "work", "cut", "cuts.json"), encoding="utf-8"))
    check(r.returncode == 0 and {x["why"] for x in cuts["removed"]} >= {"filler", "retake", "repeat", "outtake"}, "./fyem cut proposes, with a reason for every cut")
    r = subprocess.run([PY, os.path.join(ENGINE, "cli.py"), "cut", proj, "--render"], capture_output=True, text=True)
    out = os.path.join(proj, "raw_take_editat_roughcut.mov")
    check(r.returncode == 0 and os.path.exists(out), "./fyem cut --render writes the rough cut" + ("" if r.returncode == 0 else ": " + (r.stdout + r.stderr)[-300:]))
    items = R.frames(cuts, [words], [10.0]); nf = sum(b - a for _, a, b in items)
    pk = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets,width,height,r_frame_rate",
                         "-of", "json", out], capture_output=True, text=True).stdout
    st = json.loads(pk)["streams"][0]
    check(int(st["nb_read_packets"]) == nf and st["width"] == 1080 and st["height"] == 1920 and st["r_frame_rate"] == "25/1", f"the cut has {nf} frames, 1080x1920, 25 fps")
    pts = sorted(int(x.strip(",")) for x in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts", "-of", "csv=p=0", out],
                                                           capture_output=True, text=True).stdout.split())
    check(len({b - a for a, b in zip(pts, pts[1:])}) == 1, "every frame of the cut is evenly timed (no frame shown twice at a join)")
    wav = os.path.join(tmp, "cut.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-vn", "-c:a", "pcm_f32le", wav], check=True)
    import soundfile as sf
    y, sr = sf.read(wav, always_2d=True)
    check(len(y) == nf * 1920, "picture and sound have the same length")
    joins = np.cumsum([b - a for _, a, b in items])[:-1] * 1920
    jump = max(float(np.abs(np.diff(y[max(0, j - 960):j + 960, 0])).max()) for j in joins) if len(joins) else 0
    check(jump < 1.5 * float(np.abs(np.diff(y[:960, 0])).max()) + 1e-3, "no clicks at the joins of the rendered cut")

    # ---- the review page: change, apply, approve -------------------------------------------------------------------------
    sys.path.insert(0, os.path.join(ENGINE, "review")); import server as RS
    rv, srv = RS.serve(proj, "cut"); threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    def call(path, body=None):
        req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as h: return h.status, json.loads(h.read())
        except urllib.error.HTTPError as e: return e.code, json.loads(e.read())
    code, s = call("/api/state")
    check(code == 200 and s["mode"] == "cut" and s["render"]["current"] and s["words"][0][0]["why"] == "filler", "the page shows the cut, current, with reasons")
    with urllib.request.urlopen(base + "/") as h: check(b"app.js" in h.read(), "the page loads")
    ed = lambda op, i, j: {"op": op, "file": 0, "t0": words[i]["s"], "t1": words[j]["e"], "text": " ".join(w["w"] for w in words[i:j + 1])}
    call("/api/edit", ed("restore", 0, 0))
    call("/api/edit", {"edits": [ed("remove", 9, 10), ed("remove", 12, 12)]})
    code, s = call("/api/undo", {})
    check([e["text"] for e in s["state"]["edits"]] == ["Um"], "undo takes back a whole action, even when it cut several pieces")
    call("/api/edit", {"edits": [ed("remove", 9, 10), ed("restore", 14, 14)]}); call("/api/edit", ed("restore", 10, 10))
    code, _ = call("/api/approve", {})
    check(code == 409, "approval waits while a change is not applied")
    call("/api/apply", {})
    for _ in range(120):
        time.sleep(0.5); code, s = call("/api/state")
        if s["render"]["state"] != "running": break
    check(s["render"]["state"] == "done" and s["render"]["current"] and s["words"][0][0]["k"], "apply re-renders the cut with the word brought back")
    k = [w["k"] for w in s["words"][0]]
    check(k[8] and not k[9] and k[10] and k[11], "a word cut and then brought back stays, the one beside it is cut")
    check(not k[13] and k[14] and not k[15], "one word of a removed piece comes back without the rest")
    call("/api/note", {"t": 1.0, "text": "a bit fast here"})
    code, j = call("/api/approve", {})
    pj = open(os.path.join(proj, "project.yaml"), encoding="utf-8").read()
    check(code == 200 and "status: approved" in pj and 'source: "raw_take_editat_roughcut.mov"' in pj, "Approve makes the cut the source")
    r = subprocess.run([PY, os.path.join(ENGINE, "cli.py"), "run", proj, "--only", "audio"], capture_output=True, text=True)
    check(r.returncode == 0, "after approval ./fyem run starts" + ("" if r.returncode == 0 else ": " + (r.stdout + r.stderr)[-300:]))
    srv.shutdown()

    # ---- final-video mode: a reaction goes to the taste log ------------------------------------------------------------
    shutil.copy(os.path.join(proj, "work", "cut", "preview.mp4"), os.path.join(tmp, "raw_take_editat_final.mp4"))
    json.dump([{"text": "Today", "f0": 20, "f1": 40}], open(os.path.join(proj, "work", "captions.json"), "w"))
    json.dump([{"t": 1.0, "type": "pop", "note": "picture"}], open(os.path.join(proj, "work", "sfx_events.json"), "w"))
    rv2 = RS.Review(proj, "final")
    rv2.note({"t": 1.1, "reaction": "too much", "text": "the pop is loud"})
    log = os.path.join(prof, "taste", "log.yaml")
    import yaml
    entries = yaml.safe_load(open(log, encoding="utf-8")) if os.path.exists(log) else []
    check(len(entries) == 1 and entries[0]["reaction"] == "too much" and {e["kind"] for e in entries[0]["on_screen"]} == {"caption", "sound"},
          "a reaction on the finished video is logged with what was on screen")
    sys.path.insert(0, os.path.join(ENGINE, "onboard")); import taste as TS
    check(not TS.is_v4(prof) and "the pop is loud" in TS.bundle(prof), "a note does not turn an old-style profile into a new one, and the assistant still reads it")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("\nrough cut OK" if not fails else f"\n{len(fails)} check(s) failed")
raise SystemExit(1 if fails else 0)
