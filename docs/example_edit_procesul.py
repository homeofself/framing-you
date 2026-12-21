"""procesul de lucru: photos and B-roll clips (each with one pop, on the word) above his head, thin still doodles between them
(copilotul way of working), the landing-page screen recording in a browser window on «Framing You… te voi ajuta să-ți faci
această structură». His own «Detalii în descriere» overlay at the top from 98.4 s stays free."""
import json, os, shutil, sys, math
import numpy as np
from PIL import Image
import timeline as TL
import shots_lib as S
import extras as X
import gx
from gx import T, flow
END = TL.N / TL.FPS; OVERLAY = 98.35
def nopop(): S.SOUNDS.pop()          # a clip that continues the previous one: no second pop
# ---- photos and clips (pop on the word) ----
S.shot(T("vine"), T("urăsc"), "sambata", note="«când vine sâmbăta»")
S.shot(T("urăsc"), T("las"), "gatesc", note="«deși urăsc să gătesc»")
S.shot(T("las"), T("și", after=10.5), "capul", note="«o să las capul să nu mai ruleze chestii»")
S.clip_shot(T("și", after=10.5), T("și", after=15), "o sa ma pun sa toc.mp4", "toc", note="B-roll: «o să mă pun să toc»", start=3.0)
S.clip_shot(T("băi"), T("Și", after=21), "bai, du-te si dormi.mp4", "dormi", note="B-roll: «băi, du-te și dormi»")
S.clip_shot(T("dacă", after=22), T("Nu", after=25.5), "daca as putea as lucra incontinuu.mp4", "lucra", note="B-roll: «dacă aș putea, aș lucra în continuu»", start=2.0)
S.clip_shot(T("deschizi"), T("care", after=41), "vei fi omul.mp4", "omul", note="B-roll: «vei fi omul»", start=5.0)
S.clip_shot(T("care", after=41), T("În", after=44), "care le va face pe toate.mp4", "toate", note="B-roll: «care le face pe toate»", start=4.0); nopop()
S.clip_shot(T("Ar", after=67), T("în", after=71.5), "ar trebui sa fie o disciplina la scoala care sa se numeasca disciplina.mp4", "scoala", note="B-roll: «o disciplină la școală»", start=1.0)
S.clip_shot(T("în", after=71.5), T("Faptul", after=74), "in crearea de content e aceeasi chestie.mp4", "content", note="B-roll: «în crearea de content»"); nopop()
X.browser(T("Framing"), OVERLAY, "te voi ajuta sa-ti faci aceasta structura astfel incat sa nu mai bajbai.mov", "site", note="Framing You: «te voi ajuta să-ți faci această structură»", start=4.0)

# ---- doodles in between (band above his head, still, no pops; a few new shapes, 4 Nov) ----
def over_and_over(t1):
    """«același lucru over and over again… la un moment dat vei crăpa»: a coil drawn across the band, then a crack (yellow)"""
    sc = gx.scene(T("același"), t1, "over and over -> vei crăpa"); gx.FLOWED.add("coil")
    ta = T("același"); pts = [(170 + 5.6 * i + 34 * math.cos(i * 0.42 + math.pi), 245 + 46 * math.sin(i * 0.42 + math.pi)) for i in range(0, 120)]
    gx._line(sc, pts, ta, T("again.", end=True) - ta, gx.STROKE_W, 0.6, True)
    gx._text(sc, "over and over again", (540, 338), 46, T("over"), 0.8, True)
    tc = T("crăpa."); crack = [(880, 160), (858, 205), (892, 232), (850, 280), (884, 305), (862, 345)]
    gx._line(sc, crack, tc - 0.1, 0.35, 3.6, 0.6, False, col=1)
    gx._line(sc, [(892, 232), (930, 222)], tc + 0.2, 0.15, 3.0, 0.4, False, col=1); gx._line(sc, [(850, 280), (812, 296)], tc + 0.3, 0.15, 3.0, 0.4, False, col=1)
over_and_over(T("Și", after=35.5) - 0.06)
flow(T("ăla", after=52.6) - 0.06, [("brain", "tot procesul", T("proces")), ("gear", "îl controlezi", T("controlezi")), ("people", "delegi", T("delegi."))], "proces -> controlezi -> delegi")
flow(T("Dacă", after=60.5) - 0.06, [("doc", "contabilitatea", T("contabilitatea")), ("coin", "popriri", T("popriri."))], "contabilitate -> popriri")
flow(T("Și", after=63) - 0.06, [("chat", "furnizorii", T("furnizorii")), ("clock", "întârzieri", T("întârzieri."))], "furnizori -> întârzieri")
def discipline(t1):
    """«disciplina este acel skill… no matter what»: the word lettered big, a yellow marker underline, a small note"""
    t0 = T("disciplina", after=63); sc = gx.scene(t0, t1, "disciplina — no matter what"); gx.FLOWED.add("disciplina")
    gx._text(sc, "disciplina", (540, 235), 96, t0, 0.7, True)
    gx._line(sc, S.underline_path(330, 750, 300), T("skill") - 0.1, 0.5, 4.2, 0.6, True, col=1)
    gx._text(sc, "no matter what", (540, 360), 44, T("no", after=66) - 0.05, 0.6, True)
discipline(T("Ar", after=67) - 0.06)
flow(T("Partea") - 0.06, [("calendar", "îți planifici", T("planifici,")), ("bulb", "gândit dinainte", T("dinainte")), ("star", "minunea", T("minunea."))], "planifici -> dinainte -> minunea")

def runs_with_layer():
    ts = [(t0, t1) for t0, t1, _ in S.POPS] + [(s["t_in"], s["t_out"] + 0.45) for s in gx.SC]
    return [r for r in TL.RUNS if any(TL.f(a) < r["f1"] and TL.f(b) > r["f0"] for a, b in ts)]
if __name__ == "__main__":
    photo_runs = [r["id"] for r in TL.RUNS if any(TL.f(a) < r["f1"] and TL.f(b) > r["f0"] for a, b, _ in S.POPS)]
    open("matte_runs.txt", "w").write(" ".join(photo_runs))
    ev = [dict(t=round(e["t"], 3), type="pop", note=e["note"]) for e in S.SOUNDS if e["type"] == "pop"] + gx.SND
    json.dump(sorted(ev, key=lambda e: e["t"]), open("sfx_events.json", "w"), ensure_ascii=False, indent=0)
    print(len(S.POPS), "photos,", len(gx.SCENES), "doodle scenes,", len(ev), "sounds; photos in shots", photo_runs)
    # photos and doodles never at the same time
    for a0, a1, _f in S.POPS:
        nm = _f.__qualname__
        for b0, b1, sn in gx.SCENES:
            if a0 < b1 - 0.05 and b0 < a1 - 0.05: print("  WARNING overlap photo / doodle:", nm, sn)
    if "--dry" in sys.argv: raise SystemExit
    blank = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); runs = runs_with_layer()
    for r in TL.RUNS:
        for d in (f"gfx/{r['id']}", f"gfx/{r['id']}_back"): shutil.rmtree(d, ignore_errors=True)
        if r not in runs: continue
        os.makedirs(f"gfx/{r['id']}_back")
        for i, k in enumerate(range(r["f0"], r["f1"])):
            im = None
            for L in (gx.frame_layer(k), S.frame_rgba(k), gx.frame_layer(k, top=True)):       # doodles, photos, then the few doodles over the phone
                if L is not None: im = L if im is None else Image.alpha_composite(im, L)
            (im or blank).save(f"gfx/{r['id']}_back/{i + 1:04d}.png", compress_level=1)
        print(r["id"], "frames", r["f1"] - r["f0"], flush=True)
