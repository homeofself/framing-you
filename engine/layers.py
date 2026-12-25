"""The end of every edit.py: writes matte_runs.txt (the shots that need the creator's cutout), sfx_events.json (one pop per new
picture + the doodle / clock sounds) and, unless --dry, the graphics frames gfx/<RID>_back/NNNN.png: doodles, then photos /
clips / mockups, then the few doodles marked top=True (over a mockup). compose.py cuts this layer with the matte, so the head
always stays in front."""
import json, os, shutil, sys
from PIL import Image
import timeline as TL
import shots_lib as S
import gx
import onscreen
import rhythm
import config
import legible
import light
import handmade.motion as HM          # the handmade motion layer (style handmade:), off unless strength > 0

# ---- head guard: the face must never be covered (graphics below the chin may be in front) ---------------------------------
import numpy as np
_FACES = None
def _head_rect(rid, i):
    global _FACES
    if _FACES is None: _FACES = json.load(open("faces.json"))
    x, y, w, h = _FACES[rid][i][:4]; y += TL.shift(next(r["f0"] for r in TL.RUNS if r["id"] == rid) + i)
    return max(0, int(x - 0.2 * w)), max(0, int(y - 0.5 * h)), int(x + 1.2 * w), int(y + h)      # head + hair, down to the chin

def head_check(rid, i, back, front, A):
    """problems on this frame: front graphics on the head, back graphics on the head with no cutout, or a cutout that
    misses the face (an object taken for the face, e.g. a pillow on a chair)"""
    k = i + next(r["f0"] for r in TL.RUNS if r["id"] == rid); w = TL.bg_at(k); out = []
    if w and w["mode"] == "full": return out                          # a full-screen look: there is no head in the picture
    x0, y0, x1, y1 = _head_rect(rid, i)
    def cover(im):
        if im is None: return 0.0
        a = np.asarray(im.split()[3])[y0:y1, x0:x1]; return float((a > 40).mean()) if a.size else 0.0
    if cover(front) > 0.005: out.append("front graphics over the head")
    if back is not None and cover(back) > 0.005:
        if A is None: out.append("no cutout in this shot: graphics behind the speaker cover the head")
        else:
            fx, fy, fw, fh = _FACES[rid][i][:4]; m = A[i, int(fy + 0.25 * fh):int(fy + 0.85 * fh), int(fx + 0.2 * fw):int(fx + 0.8 * fw)]
            if m.size and (m > 128).mean() < 0.6: out.append("the cutout misses the face (check faces.json / the matte)")
    return out

def cards_layer(k, front=False):
    """photos, clips, mockups and titles at frame k; with handmade titles / cards they move on held frames with a seeded jitter"""
    if HM.on("titles") or HM.on("cards"): return HM.frame_rgba(S, TL, k, front)
    return S.frame_rgba(k, front=front)

def runs_with_front():
    return [r for r in TL.RUNS if any(TL.f(a) < r["f1"] and TL.f(b) > r["f0"] for a, b, _ in S.FRONT)]

def runs_with_layer():
    ts = [(t0, t1) for t0, t1, _ in S.POPS] + [(s["t_in"], s["t_out"] + 0.45) for s in gx.SC]
    return [r for r in TL.RUNS if any(TL.f(a) < r["f1"] and TL.f(b) > r["f0"] for a, b in ts)]

def check_budget():
    """BUDGET CHECK: how much of the video holds graphics, against what the creator chose (style graphics.amount); the full-screen exceptions"""
    if config.S("graphics.look", "") in (None, "") and "looks" not in sys.modules: return
    import looks
    full = [w for w in TL.WIN.get("bg", []) if w["mode"] == "full"]
    ws = [dict(t0=a, t1=b, full=False) for a, b, _ in S.POPS + S.FRONT] + [dict(t0=sc["t_in"], t1=sc["t_out"], full=False) for sc in gx.SC] + [dict(t0=w["t0"], t1=w["t1"], full=True) for w in full] + [dict(t0=b[0], t1=b[1], full=True) for b in TL.WIN.get("broll", [])]
    amount = config.S("graphics.amount", "")
    for p in looks.budget(ws, TL.N / TL.FPS, None if amount in ("", None) else float(amount), int(config.S("graphics.full_screen_max", 1)), float(config.S("graphics.full_screen_len", 4)),
                          float(config.S("graphics.full_screen_share", 0.25)) if config.S("graphics.look", "") == "cards" else None): print("BUDGET CHECK:", p, flush=True)

def check_pictures():
    """LOOK CHECK: footage until the cut, and a picture of whoever is named, for the creators who chose them (pictures.py)"""
    import pictures
    ex = config.S("graphics.extras", "")
    if not isinstance(ex, (list, tuple)) or not {"until_cut", "names"} & set(ex): return
    half = [w for w in TL.WIN.get("bg", []) if w.get("half")]; full = [(b[0], b[1]) for b in TL.WIN.get("broll", [])]; shots = [(a, b, "a full-screen shot") for a, b in full]
    for w in half:
        ps = w.get("parts") or [[w["t0"], w.get("note") or "footage"]]; ts = [w["t0"]] + [p[0] for p in ps[1:]] + [w["t1"]]; shots += [(a, b, str(p[1])) for a, b, p in zip(ts, ts[1:], ps)]
    foot = [(w["t0"], w["t1"]) for w in half] + full; pics = foot + [(a, b) for a, b, _ in S.POPS] + [(w["t0"], w["t1"]) for w in (sys.modules["looks"].WINDOWS if "looks" in sys.modules else []) if w["kind"] == "photo"]
    words = []
    if os.path.exists("words_final.json"):
        with open("words_final.json", encoding="utf-8") as fh: words = json.load(fh)
    for p in pictures.check(ex, foot, shots, [r["end"] for r in TL.RUNS], words, pics, config.S("language", ""), TL.FPS): print("LOOK CHECK:", p, flush=True)

def check_camera():
    """CAMERA CHECK: the picture moves at most once between two cuts (style camera.per_shot)"""
    moves = [(m["t0"], m["t1"], "zoom") for m in rhythm.MOVES] + [(w["t0"], w["t1"], "push") for w in TL.WIN.get("push", [])] + ([(i["t0"], i["t1"], "key idea") for i in rhythm.IDEAS] if config.S("rhythm.key_zoom") not in (None, "none") else [])
    for r in TL.RUNS:
        here = [m for m in moves if r["start"] - 0.02 <= m[0] < r["end"] - 0.02]
        if len(here) > int(config.S("camera.per_shot", 1)): print(f"CAMERA CHECK: {len(here)} camera moves in the shot {r['start']:.1f}-{r['end']:.1f} s ({', '.join(f'{m[2]} {m[0]:.1f} s' for m in here)}): one until the next cut, keep the strongest", flush=True)

def settle_light():
    """the flashes of light (looks.flash) land on the cut they were meant for: a shot, a page or B-roll that begins or ends there -> TL.WIN["flash"]"""
    if "looks" not in sys.modules or not sys.modules["looks"].FLASHES: return []
    fl = sys.modules["looks"].FLASHES; cuts = [r["start"] for r in TL.RUNS] + [x for w in TL.WIN.get("bg", []) if not w.get("ease") for x in (w["t0"], w["t1"])] + [x for b in TL.WIN.get("broll", []) for x in b[:2]]; out = []
    for w in sorted(fl, key=lambda w: w["t"]):
        c = min(cuts, key=lambda c: abs(c - w["t"]))
        if abs(c - w["t"]) > 0.35: print(f"  LIGHT CHECK: the flash at {w['t']:.1f} s is in the middle of a shot: put it on a cut where a new part begins", flush=True); c = w["t"]
        out.append(dict(w, t=round(c, 3)))
    for a, b in zip(out, out[1:]):
        if b["t"] - a["t"] < 4: print(f"  LIGHT CHECK: flashes at {a['t']:.1f} and {b['t']:.1f} s: too close, at least 4 s apart", flush=True)
    most = max(1, round(TL.N / TL.FPS / 10))
    if len(out) > most: print(f"  LIGHT CHECK: {len(out)} flashes in {TL.N / TL.FPS:.0f} s, at most {most}: only where a new part begins", flush=True)
    TL.WIN["flash"] = out; return out

def light_sounds(flashes, heard):
    """a soft whoosh under a flash, unless something already whooshes on that cut"""
    if not config.S("sound.moves", True): return []
    near = lambda t: any(str(e.get("name", "")).startswith("whoosh") and abs(e["t"] - t) < 0.2 for e in heard)
    return [dict(t=w["t"], type="lib", name="whoosh_4", note="flash of light", gain_db=config.S("sound.whoosh_db", -15) - 2, align="peak") for w in flashes if not near(w["t"])]

def camera_sounds():
    """the zoom sound under every camera move of 1-2 s, as long as the move (sfx.py follows its speed)"""
    if not (config.S("sound.moves", True) and config.S("camera.sound", True)): return []
    ws = [(m["t0"], m["t1"] - m["t0"], m["out"]) for m in rhythm.MOVES] + [(w["t0"], w["t1"] - w["t0"], False) for w in TL.WIN.get("push", []) if w["t1"] - w["t0"] <= 2.05]
    return [dict(t=round(t, 3), type="zoom", note="zoom out" if o else "zoom in", d=round(d, 3), out=bool(o)) for t, d, o in ws]

def render():
    flashes = settle_light()
    with open("windows.json", "w", encoding="utf-8") as fh: json.dump(TL.WIN, fh, indent=0)   # background layouts + full-screen B-roll, for captions / render
    onscreen.save(gx.SC)                                              # the words drawn on screen, for captions.hide_repeated
    busy = [(t0, t1) for t0, t1, _ in S.POPS] + [(sc["t_in"], sc["t_out"] + 0.45) for sc in gx.SC]
    full = [(w["t0"], w["t1"]) for w in TL.WIN.get("bg", []) if w["mode"] == "full"]
    moved = rhythm.settle([(r["start"], r["end"]) for r in TL.RUNS], busy + full, [b for b in busy if not any(f[0] - 0.05 <= b[0] < f[1] for f in full)])
    for i, why in moved: print(f"  note: no zoom at {i['t0']:.1f} s ({why})")
    for i, why in rhythm.save(busy):                                  # key ideas for the zoom (rhythm.py): none where a picture or doodle is on screen
        if config.S("rhythm.key_zoom") != "none": print(f"  note: no zoom on the idea {i['t0']:.1f}-{i['t1']:.1f} s ({why})")
    bgw = [(w["t0"], w["t1"]) for w in TL.WIN.get("bg", [])]
    bgw += [(w["t0"], w["t1"]) for w in TL.WIN.get("push", [])]
    photo_runs = [r["id"] for r in TL.RUNS if r in runs_with_layer() or any(TL.f(a) < r["f1"] and TL.f(b) > r["f0"] for a, b in bgw)]   # every shot with graphics behind the speaker (head rule) or a background layout gets a cutout
    open("matte_runs.txt", "w").write(" ".join(photo_runs))
    ev = [dict(t=round(e["t"], 3), type=e["type"], note=e["note"], **({"d": e["d"]} if "d" in e else {})) for e in S.SOUNDS if e["type"] in ("pop", "marker")]
    if config.S("sound.pictures", False):                             # they chose a click on pictures instead of the pop
        for e in [e for e in ev if e["type"] == "pop"]: ev.remove(e); gx.click(e["t"], e["note"])
    ev += gx.SND + camera_sounds()
    ev += light_sounds(flashes, ev)
    json.dump(sorted(ev, key=lambda e: e["t"]), open("sfx_events.json", "w"), ensure_ascii=False, indent=0)
    json.dump([dict(t0=round(a, 3), t1=round(b, 3), name=n) for a, b, n in gx.SCENES], open("scenes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)   # the review page names what is drawn at a moment
    print(len(S.POPS), "pictures,", len(gx.SCENES), "doodle scenes,", len(ev), "sounds; pictures in shots", photo_runs)
    for a0, a1, _f in S.POPS:                    # pictures and doodles never at the same time
        for b0, b1, sn in gx.SCENES:
            if a0 < b1 - 0.05 and b0 < a1 - 0.05: print("  WARNING overlap picture / doodle:", _f.__qualname__, sn)
    legible.graphics(gx.SC, gx._font)                                 # text too small, too fast or under the app's buttons
    check_budget(); check_camera(); check_pictures()
    if "--dry" in sys.argv: return
    only = None                                  # a storyboard draws single frames (stills.json), not the whole shot
    if os.environ.get("FYEM_STILLS") == "storyboard":
        import storyboard; print(len(storyboard.write_plan(S, gx, TL, legible)), "scenes in the storyboard", flush=True)
    if os.environ.get("FYEM_STILLS"):
        with open("stills.json", encoding="utf-8") as fh: only = set(json.load(fh))
    blank = Image.new("RGBA", (TL.W, TL.H), (0, 0, 0, 0)); runs = runs_with_layer(); problems = {}
    for r in TL.RUNS:
        for d in (f"gfx/{r['id']}", f"gfx/{r['id']}_back", f"gfx/{r['id']}_front"): shutil.rmtree(d, ignore_errors=True)
        FR = {}
        if r in runs_with_front():
            os.makedirs(f"gfx/{r['id']}_front")
            for i, k in enumerate(range(r["f0"], r["f1"])):
                if only is not None and k not in only: continue
                FR[i] = cards_layer(k, front=True); (FR[i] or blank).save(f"gfx/{r['id']}_front/{i + 1:04d}.png", compress_level=1)
        A = np.load(f"matte/{r['id']}_alpha.npy", mmap_mode="r") if os.path.exists(f"matte/{r['id']}_alpha.npy") else None
        if r not in runs:
            for i, f_ in FR.items():
                for p in head_check(r["id"], i, None, f_, A): problems.setdefault(p, []).append(round((r["f0"] + i) / TL.FPS, 2))
        if r not in runs: continue
        os.makedirs(f"gfx/{r['id']}_back")
        for i, k in enumerate(range(r["f0"], r["f1"])):
            if only is not None and k not in only: continue
            im = None
            for L in (gx.frame_layer(k), cards_layer(k), gx.frame_layer(k, top=True)):
                if L is not None: im = L if im is None else Image.alpha_composite(im, L)
            (im or blank).save(f"gfx/{r['id']}_back/{i + 1:04d}.png", compress_level=1)
            for p in head_check(r["id"], i, im, FR.get(i), A): problems.setdefault(p, []).append(round(k / TL.FPS, 2))
        print(r["id"], "frames", r["f1"] - r["f0"], flush=True)
    json.dump(problems, open("head_check.json", "w"), indent=0)
    if problems:
        for p, ts in problems.items(): print(f"HEAD CHECK: {p}: {len(ts)} frames, {ts[0]:.2f}-{ts[-1]:.2f} s", flush=True)
    else: print("HEAD CHECK: the face is clear in every frame", flush=True)
