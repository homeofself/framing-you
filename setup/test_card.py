"""The page for the name of a series (X.card): its darker edges (look_surfaces.frame), the short low hit (sfx.library_sound), two sounds at once in the XML. Run: .venv/bin/python setup/test_card.py"""
import os, sys, tempfile
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "engine")); bad = []


def ok(what, good): print(("ok    " if good else "FAIL  ") + what); bad.extend([] if good else [what])


with tempfile.TemporaryDirectory() as d:
    os.environ["FYEM_PROJECT"] = d; head = f"name: t\nsource: x.mov\nassets: raw\noutput: out\nprofile: {os.path.join(ROOT, 'profiles', '_template')!r}\n"
    open(os.path.join(d, "project.yaml"), "w").write(head + "media: Media 2\n"); os.makedirs(os.path.join(d, "work"), exist_ok=True); os.chdir(os.path.join(d, "work"))
    import config, look_surfaces as LS
    ok("media: in project.yaml names the folder of the clips", os.path.basename(config.MEDIA) == "Media 2")
    W, H = config.W, config.H; w = dict(t0=2.0, t1=4.0); f = lambda k, v: LS.frame("lib:light_paper_warm", k, dict(w, vignette=v))
    plain, first, late = f(100, 0), f(50, 0.6), f(100, 0.6); mid = np.s_[H // 2 - 60:H // 2 + 60, W // 2 - 60:W // 2 + 60]; edge = np.s_[:80, :80]
    ok("without a vignette the page is the background itself", np.array_equal(plain, LS._frame("lib:light_paper_warm", 100, w)))
    ok("the middle stays light, the corners darken", late[mid].mean() >= plain[mid].mean() - 0.01 and late[edge].mean() < 0.85 * plain[edge].mean())
    ok("the edges close in slowly", first[edge].mean() > late[edge].mean() + 0.03)
    tones = np.array([f(k, 0.6)[mid].mean((0, 1)) for k in range(80, 100, 2)]); ok("the paper keeps one tint while the page is up (only its texture moves)", np.ptp(tones, 0).max() < 0.012)
    ok("the page never clips or turns grey", 0 <= late.min() and late.max() <= 1 and late.shape == (H, W, 3))
    import library
    sr = library.SR; t = np.arange(4 * sr) / sr; x = np.where(t < 0.15, 0, np.sin(2 * np.pi * 85 * t) * np.exp(-1.2 * np.maximum(0, t - 0.15))); library.sound = lambda name: np.repeat(x[:, None], 2, 1)
    src = open(os.path.join(ROOT, "engine", "sfx.py"), encoding="utf-8").read(); a = src.index("def library_sound"); b = src.index("\ndef ", a + 5) if "\ndef " in src[a + 5:] else len(src)
    ns = dict(np=np, SR=sr, library=library); exec(src[a:b], ns); y = ns["library_sound"]("hit_1", 1.1); whole = ns["library_sound"]("hit_1")
    ok("without hold a sound is as it was", len(whole) == len(x))
    ok("a held hit starts at once and is gone after its time", np.abs(y[:int(0.03 * sr)]).max() > 0.4 and abs(len(y) / sr - 1.1) < 0.01 and np.abs(y[-200:]).max() < 0.01)
    # only if they like it: said out loud when they did not choose it, their own backgrounds, the sounds they asked for
    import io, contextlib, json, types
    json.dump({"fps": 25, "N": 250, "END": 10.0, "segments": [{"P": 0.0, "P_end": 10.0, "S": 0.0, "T": 0.0}]}, open("edl.json", "w")); json.dump({"R1": [[380, 760, 320, 440, 460, 920, 620, 920, 540, 1020, 470, 1100, 610, 1100, 0.9]] * 250}, open("faces.json", "w"))
    import timeline as TL
    sys.modules["hf"] = types.SimpleNamespace(render=lambda *a: dict(dur=3.0, mov="x.mov", x=0, y=0, solid=(0, 0, 10, 10)))
    import extras as X, gx, looks as L; X.alpha_clip = lambda *a, **k: None; X.legible.note = lambda *a, **k: None
    def said(fn, **style):
        for k, v in style.items(): g, n = k.split("__"); config.STYLE.setdefault(g, {})[n] = v
        o = io.StringIO()
        with contextlib.redirect_stdout(o): fn()
        return o.getvalue()
    one = lambda: X.card(1.0, 3.0, "elements/a.html"); clear = lambda: (TL.WIN.pop("bg", None), gx.SND.clear())
    ok("a card nobody asked them about is pointed out", "never asked" in said(one, graphics__extras=None)); clear()
    ok("a card they did not choose is pointed out", "did not choose" in said(one, graphics__extras=["broll"])); clear()
    ok("the card they chose is not, and it stands on their own background, silent unless they want sounds", "LOOK CHECK" not in said(one, graphics__extras=["series"], graphics__backgrounds=["dark_grid", "light_paper"]) and TL.WIN["bg"][0]["bg"] == "look:lib:dark_grid" and not TL.WIN["bg"][0]["light"] and not gx.SND)
    ok("a second one in the same video is pointed out", "a second full-screen card" in said(one)); clear()
    said(one, graphics__tone="light", sound__parts=True); ok("only light backgrounds, and the sounds of a new part", TL.WIN["bg"][0]["bg"] == "look:lib:light_paper" and TL.WIN["bg"][0]["light"] and [e["name"] for e in gx.SND] == ["whoosh_1", "hit_1"]); clear()
    gx.click(1.0); L.part(2.0); n = len(gx.SND); said(lambda: [gx.click(t) for t in (1.0, 2.0, 3.0, 4.0)], sound__pictures=True, sound__parts=False); L.part(5.0)
    ok("clicks only when they chose them, three takes in turn", n == 2 and [e["take"] for e in gx.SND[n:]] == [1, 2, 3, 1] and all(e["name"] == "click" for e in gx.SND[n:])); clear()
    ok("both tones in turn, or the pair itself when a tone is missing", (config.STYLE["graphics"].update(tone="both"), library.theirs())[1] == ["dark_grid", "light_paper"] and (config.STYLE["graphics"].update(backgrounds=["dark_grid"], tone="light"), library.theirs())[1] == ["dark_grid"])
    os.chdir(ROOT)
print("\n" + (f"{len(bad)} FAILED" if bad else "all good")); sys.exit(bool(bad))
