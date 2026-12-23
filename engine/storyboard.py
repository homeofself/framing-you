"""The storyboard of one video, before it is rendered (docs/STORYBOARD.md).

A project whose project.yaml holds `storyboard: {status: pending}` stops `./fyem run` after the sound: instead of every frame, one frame
per scene is drawn, and the creator looks at these photos on `./fyem review` (approve all, or ask for a change / removal scene by scene, or play a
scene). Only after "approve" does `./fyem run <project> --from graphics` draw and render the whole video.

Scenes follow the speech: a new one at a sentence end or a pause once 3 s have passed, or when something new appears, at most 7 s.

    work/storyboard.json          {"scenes": [{id, t0, t1, words, frame, items: [{kind, label}], shot: {kind, background, camera, sounds}}]}
    work/storyboard/<id>.jpg      one frame per scene (with its captions and graphics)
    work/storyboard/<id>.mp4      a scene played, made when the creator asks for it"""
import json, os, re, shutil, subprocess, sys
import yaml

LO, HI = 3.0, 7.0
DIR = "storyboard"


def status(project):
    """None (this project has no storyboard step) | pending | changes | approved"""
    try:
        with open(os.path.join(project, "project.yaml"), encoding="utf-8") as fh: y = yaml.safe_load(fh) or {}
    except OSError: return None
    return (y.get("storyboard") or {}).get("status")


def set_status(project, value):
    """project.yaml `storyboard: {status: ...}`, keeping the comments"""
    py = os.path.join(project, "project.yaml")
    with open(py, encoding="utf-8") as fh: txt = fh.read()
    new, n = re.subn(r"(?m)^(storyboard:\s*\{\s*status:\s*)[\w-]+", lambda m: m.group(1) + value, txt)
    if not n: new, n = re.subn(r"(?m)^(storyboard:\s*\n\s+status:\s*)[\w-]+", lambda m: m.group(1) + value, txt)
    if not n: new = txt.rstrip("\n") + f"\nstoryboard: {{status: {value}}}\n"
    with open(py + ".tmp", "w", encoding="utf-8") as fh: fh.write(new)
    os.replace(py + ".tmp", py)


# ---- planning (called by layers.render, after edit.py has said what appears when) ---------------------------------------
def items(cards, notes, scenes, strokes, win, moments=()):
    """what appears on screen, from what edit.py drew: pictures and screens (cards), titles and the client's own graphics (notes),
    drawings (their words), background layouts and full-screen B-roll; moments = the small ones of the looks (looks.MOMENTS) [{kind, t0, t1}]"""
    out = []
    for c in cards: out.append(dict(kind="picture", label=str(c.get("name", "")), t0=c["t0"], t1=c["t1"]))
    names = {o["label"] for o in out}
    for n in notes:
        if n["text"] in names: continue
        out.append(dict(kind="text", label=str(n["text"]), t0=max(0.0, n["t0"] - 0.45), t1=n["t1"]))
    for t0, t1, name in scenes:
        said = [s["txt"] for sc in strokes if abs(sc["t_in"] - t0) < 1e-3 and abs(sc["t_out"] - t1) < 1e-3 for s in sc["strokes"] if s["kind"] == "text" and not s.get("icon")]
        out.append(dict(kind="drawing", label=" · ".join(said) or str(name), t0=t0, t1=t1))
    for w in win.get("bg", []): out.append(dict(kind="layout", label=str(w.get("note") if w.get("note") != w.get("mode") and not str(w.get("bg") or "").startswith("look:") else ""), t0=w["t0"], t1=w["t1"]))
    for b in win.get("broll", []): out.append(dict(kind="broll", label=os.path.basename(str(b[2])), t0=b[0], t1=b[1]))
    for m in moments: out.append(dict(kind="moment", label=m["kind"], t0=m["t0"], t1=m["t1"]))
    return sorted(out, key=lambda o: (o["t0"], o["kind"]))


def plan(words, things, end, fps, n_frames):
    """the scenes of the video -> [{id, t0, t1, words, frame, items}]; words = [{w, s, e}] on the video's own clock"""
    starts = sorted({round(o["t0"], 2) for o in things})
    spans, cur = [], 0.0
    for w, nxt in zip(words, words[1:]):
        length = nxt["s"] - cur
        pause = nxt["s"] - w["e"] >= 0.35 or bool(re.search(r"[.!?…]$", w["w"]))
        new = any(w["s"] + 0.05 < t <= nxt["s"] + 0.2 and t - cur > 1.0 for t in starts)          # something appears with the next word
        if length >= HI or (length >= LO and pause) or (new and length >= 1.8):
            spans.append((cur, nxt["s"])); cur = nxt["s"]
    if spans and end - cur < 1.2: cur = spans.pop()[0]                                              # no scrap at the end
    spans.append((cur, end))
    pages = [o for o in things if o["kind"] == "layout"]                                            # a background is a picture of its own: the scenes are cut where it comes and goes
    for t in sorted({x for o in pages for x in (o["t0"], o["t1"])}):
        k = next((k for k, (a, b) in enumerate(spans) if a < t < b), None)
        if k is None: continue
        a, b = spans[k]
        if t - a >= 1.2 and b - t >= 1.2: spans[k:k + 1] = [(a, t), (t, b)]
        elif t - a < 1.2 and k: spans[k - 1], spans[k] = (spans[k - 1][0], t), (t, b)              # closer to the cut that is there: that one moves
        elif b - t < 1.2 and k + 1 < len(spans): spans[k], spans[k + 1] = (a, t), (t, spans[k + 1][1])
    out = []
    for i, (a, b) in enumerate(spans):
        here = [o for o in things if a - 0.2 <= o["t0"] < b - 0.2 or (i == 0 and o["t0"] < b - 0.2)]
        stay = [o for o in things if o not in here and o["t0"] < a and o["t1"] > a + 0.8]
        if here:                    # the last thing to appear, fully there: a drawing near its end, anything else 1.5 s in
            o = max(here, key=lambda x: (x["t0"], x["kind"] == "drawing"))
            t = max(o["t0"] + 0.05, min(o["t1"] - 0.4 if o["kind"] == "drawing" else o["t0"] + 1.5, o["t1"] - 0.4, b - 0.05))
        elif stay: t = min((a + min(b, stay[0]["t1"])) / 2, stay[0]["t1"] - 0.4)
        else: t = (a + b) / 2
        said = " ".join(w["w"] for w in words if a - 0.05 <= w["s"] < b - 0.05)
        out.append(dict(id=f"s{i + 1:02d}", t0=round(a, 3), t1=round(b, 3), words=said, frame=min(n_frames - 1, max(0, int(round(t * fps)))),
                        items=[dict(kind=o["kind"], label=o["label"]) for o in here] + [dict(kind=o["kind"], label=o["label"], stays=True) for o in stay]))
    return out


AROUND = {"tags", "corners", "call", "send", "fill"}      # small things around them: the picture is still them talking


def shot(s, win, moves=(), sounds=(), fps=25):
    """what kind of picture a scene is, as the creator reads it: {kind: you | room | split | full | broll, background: {id, label}, camera: in | out,
    moments: [ids of looks.MOMENTS], light: True when a flash opens it, sounds: [names]}"""
    small = {i["label"] for i in s["items"] if i["kind"] == "moment"}; t = s["frame"] / fps; bg = next((w for w in win.get("bg", []) if w["t0"] - 0.05 <= t < w["t1"]), None); film = any(b[0] <= t < b[1] for b in win.get("broll", []))
    out = {"kind": "broll" if film else bg["mode"] if bg and bg["mode"] in ("full", "split") else "split" if bg else "room" if any(i["kind"] in ("picture", "text", "drawing") for i in s["items"]) and not (small and small <= AROUND) else "you"}
    if small: out["moments"] = [m for m in [i["label"] for i in s["items"]] if m in small]
    if any(s["t0"] - 0.12 <= w["t"] < s["t1"] - 0.12 for w in win.get("flash", [])): out["light"] = True
    name = str((bg or {}).get("bg") or "")
    if name.startswith("look:lib:"):
        import library; out["background"] = {"id": name[9:], "label": library.item("backgrounds", name[9:])["label"]}
    elif (bg or {}).get("paper"):
        import library; out["background"] = {"id": bg["paper"], "label": library.item("backgrounds", bg["paper"])["label"]}
    m = next((m for m in moves if s["t0"] - 0.02 <= m["t0"] < s["t1"] - 0.02), None)
    if m: out["camera"] = "out" if m.get("out") else "in"
    heard = []
    for e in sounds:
        if s["t0"] - 0.02 <= e["t"] < s["t1"] - 0.02: n = re.sub(r"_\d+$", "", str(e.get("name") or e["type"])); heard += [n] if n not in heard else []
    if heard: out["sounds"] = heard
    return out


def write_plan(S, gx, TL, legible):
    """in work/: storyboard.json + stills.json (the frames layers.render and compose.py --stills then draw)"""
    with open("words_final.json", encoding="utf-8") as fh: words = json.load(fh)
    L = sys.modules.get("looks"); small = [w for w in L.WINDOWS if w["kind"] in L.MOMENTS] if L else []
    scenes = plan(words, items(S.CARDS, legible.NOTES, gx.SCENES, gx.SC, TL.WIN, small), TL.N / TL.FPS, TL.FPS, TL.N)
    import rhythm
    with open("sfx_events.json", encoding="utf-8") as fh: heard = json.load(fh)
    for s in scenes: s["shot"] = shot(s, TL.WIN, rhythm.MOVES, heard, TL.FPS)
    with open("storyboard.json", "w", encoding="utf-8") as fh: json.dump({"scenes": scenes}, fh, ensure_ascii=False, indent=1)
    with open("stills.json", "w", encoding="utf-8") as fh: json.dump([s["frame"] for s in scenes], fh)
    return scenes


# ---- after the frames are composed ------------------------------------------------------------------------------------
def collect(work):
    """work/stills/NNNN.jpg -> work/storyboard/<id>.jpg; old played scenes are thrown away -> the scenes"""
    with open(os.path.join(work, "storyboard.json"), encoding="utf-8") as fh: scenes = json.load(fh)["scenes"]
    d = os.path.join(work, DIR); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for s in scenes: shutil.copyfile(os.path.join(work, "stills", f"{s['frame']:04d}.jpg"), os.path.join(d, s["id"] + ".jpg"))
    return scenes


def play(project, scene_id):
    """one scene as a small video with its sound: its frames are drawn now, composed, and muxed with the master -> path"""
    project = os.path.abspath(project); work = os.path.join(project, "work"); engine = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(work, "storyboard.json"), encoding="utf-8") as fh: scenes = {s["id"]: s for s in json.load(fh)["scenes"]}
    s = scenes[scene_id]; dst = os.path.join(work, DIR, scene_id + ".mp4")
    if os.path.exists(dst): return dst
    a, b = int(round(s["t0"] * 25)), int(round(s["t1"] * 25))
    env = dict(os.environ, FYEM_PROJECT=project, PYTHONPATH=engine + os.pathsep + os.environ.get("PYTHONPATH", ""), FYEM_FAST_CLIP="1")
    def run(cmd, extra=None):
        r = subprocess.run([sys.executable] + cmd, cwd=work, env=dict(env, **(extra or {})), capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode: raise RuntimeError((r.stdout + r.stderr)[-600:])
    with open(os.path.join(work, "stills.json"), "w", encoding="utf-8") as fh: json.dump(list(range(a, b)), fh)
    run([os.path.join(project, "edit.py")], {"FYEM_STILLS": "1"})
    big = os.path.join(work, DIR, scene_id + ".big.mp4")
    run([os.path.join(engine, "compose.py"), "--frames", f"{a}:{b}", "--clip", big])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", big, "-ss", f"{a / 25:.3f}", "-t", f"{(b - a) / 25:.3f}", "-i", os.path.join(work, "master.wav"),
                    "-map", "0:v", "-map", "1:a", "-vf", "scale='if(gt(ih,iw),540,960)':'if(gt(ih,iw),960,540)':flags=lanczos", "-c:v", "libx264", "-crf", "24",
                    "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", dst + ".part.mp4"], check=True)
    os.replace(dst + ".part.mp4", dst); os.remove(big)
    return dst
