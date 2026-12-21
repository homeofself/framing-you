"""Textured effects for talking-head videos (onboarding card C13), written as HyperFrames compositions: a photo on torn paper with tape,
a grainy paper title card, a wall of cut-out words and a scrapbook checklist. Original designs in the handmade language of
docs/HANDMADE_LIBRARY.md (collage, zines, stop-motion): torn edges and paper grain are drawn by code in the page, seeded by `seed`
(the creator's seed: core.client_seed), and everything moves on held frames (a new drawing every 3 frames) while the footage plays at
full rate.

The same contract as engine/ui: 1080x1920, in the band above the head (`top` = the band's top in px; the head must stay clear, so
check faces.json), every text a variable, the footage of the moment underneath (`background`).

    .venv/bin/python engine/effects/make_effects.py            # (re)writes the compositions and effects.yaml next to this file
    .venv/bin/python engine/effects/make_effects.py render     # renders the previews (needs engine/ui/assets/bg.mp4, the maintainer's footage)
    npx --yes hyperframes@0.9.10 render engine/effects -c paper_title.html -o out.mp4 --fps 25 \\
        --variables '{"background": "assets/<moment>.mp4", "title": "Mai puțin, dar constant", "seed": 1234, "top": 120}'

For a video, the assistant cuts the footage of that moment into engine/effects/assets/, renders the composition over it and lays the result
back on the timeline with the speaker's cutout in front (X.alpha_clip / a full-frame clip with the cutout over it)."""
import json, os, sys, shutil, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
DUR = 3.6
HF = "hyperframes@0.9.10"

HEAD = """<!doctype html>
<html lang="ro" data-composition-variables='{vars}'>
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
@font-face {{ font-family: "Serif"; src: url(assets/fonts/InstrumentSerif-Regular.ttf); }}
@font-face {{ font-family: "Serif"; font-style: italic; src: url(assets/fonts/InstrumentSerif-Italic.ttf); }}
@font-face {{ font-family: "Hand"; font-weight: 700; src: url(assets/fonts/Caveat-Bold.ttf); }}
@font-face {{ font-family: "Jakarta"; font-weight: 500; src: url(assets/fonts/PlusJakartaSans-Medium.ttf); }}
@font-face {{ font-family: "Jakarta"; font-weight: 800; src: url(assets/fonts/PlusJakartaSans-ExtraBold.ttf); }}
@font-face {{ font-family: "Mono"; font-weight: 700; src: url(assets/fonts/GeistMono-Bold.ttf); }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #000; }}
body {{ font-family: "Jakarta", sans-serif; -webkit-font-smoothing: antialiased; }}
#root {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}
#bg {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
/* a piece of paper: the wrapper casts the shadow, the sheet inside is clipped to its torn shape */
.piece {{ position: absolute; opacity: 0; filter: drop-shadow(0 5px 6px rgba(0,0,0,.34)) drop-shadow(0 1px 1px rgba(0,0,0,.25)); }}
.sheet {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}
.tex {{ position: absolute; inset: 0; width: 100%; height: 100%; mix-blend-mode: multiply; pointer-events: none; }}     /* paper fibres */
.grain {{ position: absolute; inset: 0; width: 100%; height: 100%; mix-blend-mode: overlay; opacity: .15; pointer-events: none; }}   /* grain: always Overlay at 15 % */
.tape {{ position: absolute; opacity: 0; width: 150px; height: 44px; background: linear-gradient(180deg, rgba(236,226,198,.78), rgba(224,212,180,.70) 45%, rgba(236,226,198,.76));
  box-shadow: 0 1px 2px rgba(0,0,0,.18); }}
.mark {{ fill: none; stroke-linecap: round; stroke-linejoin: round; }}
{css}
</style>
</head>
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <filter id="fibre" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="3"/>
    <feColorMatrix type="matrix" values="0 0 0 0 0.36  0 0 0 0 0.30  0 0 0 0 0.24  2.4 0 0 0 -1.12"/></filter>
  <filter id="noise" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feTurbulence class="turb" type="fractalNoise" baseFrequency="0.7" numOctaves="1" seed="9"/>
    <feColorMatrix type="matrix" values="3 0 0 0 -1  3 0 0 0 -1  3 0 0 0 -1  0 0 0 0 1"/></filter>
  <filter id="blotch" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.011" numOctaves="3" seed="5"/>
    <feColorMatrix type="matrix" values="0 0 0 0 0.45  0 0 0 0 0.38  0 0 0 0 0.30  1.6 0 0 0 -0.72"/></filter>
</svg>
<div id="root" data-composition-id="{cid}" data-start="0" data-width="1080" data-height="1920" data-duration="{dur}">
<video id="bg" class="clip" src="assets/bg.mp4" data-var-src="background" muted playsinline data-start="0" data-duration="{dur}" data-track-index="0"></video>
{body}
</div>
<script>
window.__timelines = window.__timelines || {{}};
{lib}
var tl = gsap.timeline({{ paused: true }});
{js}
window.__timelines["{cid}"] = tl;
</script>
</body>
</html>
"""

# the handmade helpers, in the page: seeded randomness, torn edges as a clip-path, wobbly strokes drawn at pen speed, held frames
LIB = r"""
var VARS = (window.__hyperframes && window.__hyperframes.getVariables && window.__hyperframes.getVariables()) || {};
function val(id, d) { var x = VARS[id]; return (x === undefined || x === null || x === "") ? d : x; }
function mulberry(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function hsh(s) { var h = 2166136261 >>> 0; s = String(s); for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } return h >>> 0; }
var SEED = Number(val("seed", 7)) >>> 0, TOP = Number(val("top", 110)), STEP = 3 / 25;
function R(id) { return mulberry(hsh(SEED + "|" + id)); }
function U(r, a, b) { return a + (b - a) * r(); }
function noise1(n, scale, r) { var k = Math.ceil(n / scale) + 2, v = [], out = []; for (var i = 0; i < k; i++) v.push(r() * 2 - 1);
  for (var j = 0; j < n; j++) { var x = j / scale, i0 = Math.floor(x), f = x - i0; f = f * f * (3 - 2 * f); out.push(v[i0] * (1 - f) + v[i0 + 1] * f); } return out; }
/* a torn shape for any box size: points in % along each side, pushed in by a seeded depth in px */
function torn(id, depth, sides, n) { sides = sides || "ltrb"; n = n || 90; var r = R("torn:" + id), P = [];
  function edge() { var a = noise1(n + 1, 14, r), b = noise1(n + 1, 3, r), o = []; for (var i = 0; i <= n; i++) o.push(Math.max(0, depth * (0.55 + 0.3 * a[i] + 0.2 * b[i] + 0.3 * (r() - 0.5)))); return o; }
  var e, i, pc = function (i) { return (100 * i / n).toFixed(2) + "%"; };
  e = sides.indexOf("t") >= 0 ? edge() : null; for (i = 0; i <= n; i++) P.push(pc(i) + " " + (e ? e[i].toFixed(1) : 0) + "px");
  e = sides.indexOf("r") >= 0 ? edge() : null; for (i = 0; i <= n; i++) P.push("calc(100% - " + (e ? e[i].toFixed(1) : 0) + "px) " + pc(i));
  e = sides.indexOf("b") >= 0 ? edge() : null; for (i = 0; i <= n; i++) P.push(pc(n - i) + " calc(100% - " + (e ? e[i].toFixed(1) : 0) + "px)");
  e = sides.indexOf("l") >= 0 ? edge() : null; for (i = 0; i <= n; i++) P.push((e ? e[i].toFixed(1) : 0) + "px " + pc(n - i));
  return "polygon(" + P.join(",") + ")"; }
/* the torn zig-zag ends of a strip of tape */
function tapeEnds(id) { var r = R("tape:" + id), P = [], n = 9, i; for (i = 0; i <= n; i++) P.push((i % 2 ? U(r, 2, 6) : U(r, 0, 1.5)).toFixed(1) + "% " + (100 * i / n).toFixed(1) + "%");
  for (i = n; i >= 0; i--) P.push("calc(100% - " + (i % 2 ? U(r, 2, 6) : U(r, 0, 1.5)).toFixed(1) + "%) " + (100 * i / n).toFixed(1) + "%"); return "polygon(" + P.join(",") + ")"; }
/* a hand-drawn line through points: densified, a seeded wobble pinned at both ends */
function hand(pts, amt, id) { var r = R("hand:" + id), d = [], i, j;
  for (i = 0; i < pts.length - 1; i++) { var a = pts[i], b = pts[i + 1], n = Math.max(2, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / 9)); for (j = 0; j < n; j++) d.push([a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n]); }
  d.push(pts[pts.length - 1]); var nx = noise1(d.length, 5, r), ny = noise1(d.length, 5, r);
  return "M" + d.map(function (p, i) { var pin = Math.min(1, i / 2, (d.length - 1 - i) / 2); return (p[0] + nx[i] * amt * pin).toFixed(1) + " " + (p[1] + ny[i] * amt * pin).toFixed(1); }).join(" L"); }
function pen(u, ph) { if (u <= 0) return 0; if (u >= 1) return 1; var b = 0.72 * u * u * (3 - 2 * u) + 0.28 * u; return Math.min(1, Math.max(0, b + 0.035 * Math.sin(6.2832 * 2.3 * u + ph) * u * (1 - u) * 4)); }
/* a stroke drawn on at pen speed (slow, fast, slow), advancing only on held frames */
function drawOn(el, t, d) { var L = el.getTotalLength() + 2, n = Math.max(2, Math.round(d / STEP)), ph = R("pen:" + t)() * 6.28;
  gsap.set(el, { strokeDasharray: L, strokeDashoffset: L }); for (var i = 1; i <= n; i++) tl.set(el, { strokeDashoffset: L * (1 - pen(i / n, ph)) }, t + (i - 1) * STEP); }
/* placed, not animated in: two held steps of overshoot (2-4 % scale, 1-3°) that settle unevenly */
function place(el, t, rot, id) { var r = R("place:" + id), o = U(r, 0.02, 0.04), ro = U(r, 1, 3) * (r() < 0.5 ? -1 : 1);
  tl.set(el, { opacity: 1, scale: 1 + o, rotation: rot + ro }, t); tl.set(el, { scale: 1 + o * 0.35, rotation: rot + ro * 0.35 }, t + STEP); tl.set(el, { scale: 1, rotation: rot }, t + 2 * STEP); }
/* then it boils: a new seeded nudge every held step, like a cut-out moved by hand between frames */
function boil(el, t0, t1, rot, id, px, deg) { var r = R("boil:" + id); px = px || 1.4; deg = deg || 0.45;
  for (var t = t0; t < t1 - 1e-6; t += STEP) tl.set(el, { x: (r() - 0.5) * 2 * px, y: (r() - 0.5) * 2 * px, rotation: rot + (r() - 0.5) * 2 * deg }, t); }
/* taken off: one held step lifted, then gone */
function lift(el, t) { tl.set(el, { scale: 1.03, y: -8 }, t); tl.set(el, { opacity: 0 }, t + STEP); }
/* the grain is redrawn every held step; the paper itself stays still */
function grainBoil(t0, t1) { var r = R("grain"); for (var t = t0; t < t1; t += STEP) tl.set(".turb", { attr: { seed: 1 + Math.floor(r() * 997) } }, t); }
function grainSvg() { return '<svg class="tex" preserveAspectRatio="none"><rect width="100%" height="100%" filter="url(#blotch)" opacity=".45"/><rect width="100%" height="100%" filter="url(#fibre)" opacity=".8"/></svg>'
  + '<svg class="grain" preserveAspectRatio="none"><rect width="100%" height="100%" filter="url(#noise)"/></svg>'; }
document.querySelectorAll(".sheet").forEach(function (s) { s.insertAdjacentHTML("beforeend", grainSvg()); });
"""


def var(id, label, default, type="string"):
    return {"id": id, "type": type, "label": label, "default": default}


COMMON = [var("background", "Footage under the effect", "assets/bg.mp4"), var("seed", "The creator's seed (same seed, same torn edges)", 7, "number"),
          var("top", "Top of the band above the head (px)", 110, "number")]
EFFECTS = []


def write(cid, label, about, vars_, css, body, js):
    vs = COMMON + vars_
    html = HEAD.format(vars=json.dumps(vs, ensure_ascii=False).replace("'", "&#39;"), css=css, cid=cid, dur=DUR, body=body, lib=LIB, js=js)
    open(os.path.join(HERE, cid + ".html"), "w", encoding="utf-8").write(html)
    EFFECTS.append(dict(id=cid, file=cid + ".html", label=label, about=about, duration=DUR, variables=vs,
                        preview=f"previews/{cid}.mp4", example=f"../onboard/examples/C13/{cid}.mp4"))
    print("wrote", cid + ".html")


# 1. a photo on a torn piece of paper, two strips of tape slapped on, a handwritten caption and an arrow drawn to it
write("torn_photo", {"ro": "Poză pe hârtie ruptă, cu bandă adezivă", "en": "Photo on torn paper, taped"},
      {"ro": "Poza ta apare ca lipită în jurnal: margini rupte, bandă, o notă scrisă de mână.", "en": "Your photo, stuck in like a journal page: torn edges, tape, a handwritten note."},
      [var("photo", "Photo", "assets/photo.jpg"), var("caption", "Handwritten note", "prima mea filmare"), var("ink", "Note colour", "#fff6e6"),
       var("accent", "Arrow colour", "#ffd23f")],
      """#ph { left: 78px; width: 306px; height: 204px; }
#ph .sheet { background: #f6f2e8; }
#ph img { position: absolute; left: 13px; top: 13px; width: calc(100% - 26px); height: calc(100% - 26px); object-fit: cover; }
#t1 { left: 40px; } #t2 { left: 278px; }
#cap { position: absolute; left: 470px; width: 560px; font: 700 66px/1.0 "Hand", cursive; text-shadow: 0 2px 10px rgba(0,0,0,.45); }
#arr { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; overflow: visible; }""",
      """<div id="ph" class="piece"><div class="sheet"><img id="img" src="assets/photo.jpg" data-var-src="photo" alt=""></div></div>
<div id="t1" class="tape"></div><div id="t2" class="tape"></div>
<div id="cap" data-var-text="caption">prima mea filmare</div>
<svg id="arr"><path id="a1" class="mark" stroke-width="7"/><path id="a2" class="mark" stroke-width="7"/><path id="a3" class="mark" stroke-width="7"/></svg>""",
      """var ph = document.getElementById("ph"), cap = document.getElementById("cap"), r = R("layout");
ph.style.top = (TOP + 10) + "px"; ph.querySelector(".sheet").style.clipPath = torn("ph", 9, "ltrb");
document.getElementById("img").style.clipPath = torn("img", 5, "ltrb");
cap.style.top = (TOP + 34) + "px"; cap.style.color = val("ink", "#fff6e6");
var rot = U(r, -4, -1.5);
["t1", "t2"].forEach(function (id, i) { var t = document.getElementById(id); t.style.clipPath = tapeEnds(id); t.style.top = (TOP + U(r, -2, 10)) + "px";
  t.dataset.rot = (i ? 1 : -1) * U(r, 30, 44); });
var ac = val("accent", "#ffd23f"), ax = 470, ay = TOP + 146, bx = 398, by = TOP + 112;
var a1 = document.getElementById("a1"), a2 = document.getElementById("a2"), a3 = document.getElementById("a3");
var q = [], P0 = [ax + 170, ay + 14], C = [ax + 30, ay + 78], P1 = [bx + 6, by + 8];        // one bend, like a quick pen gesture
for (var k = 0; k <= 12; k++) { var u = k / 12; q.push([(1 - u) * (1 - u) * P0[0] + 2 * (1 - u) * u * C[0] + u * u * P1[0], (1 - u) * (1 - u) * P0[1] + 2 * (1 - u) * u * C[1] + u * u * P1[1]]); }
a1.setAttribute("d", hand(q, 2.0, "a1")); bx = P1[0]; by = P1[1];
var ang = Math.atan2(P1[1] - q[10][1], P1[0] - q[10][0]); [a2, a3].forEach(function (p, i) { var s = i ? 1 : -1, aa = ang + Math.PI + s * 0.55;
  p.setAttribute("d", hand([[bx, by], [bx + 34 * Math.cos(aa), by + 34 * Math.sin(aa)]], 0.8, "ah" + i)); });
[a1, a2, a3].forEach(function (p) { p.setAttribute("stroke", ac); p.style.filter = "drop-shadow(0 2px 3px rgba(0,0,0,.35))"; });
place(ph, 0.16, rot, "ph"); boil(ph, 0.16 + 3 * STEP, 3.12, rot, "ph");
["t1", "t2"].forEach(function (id, i) { var t = document.getElementById(id), tr = Number(t.dataset.rot); place(t, 0.6 + i * 0.24, tr, id); boil(t, 0.6 + i * 0.24 + 3 * STEP, 3.12, tr, id, 1.0, 0.3); });
gsap.set(cap, { clipPath: "inset(0 100% 0 0)" }); var n = 8; for (var i = 1; i <= n; i++) tl.set(cap, { clipPath: "inset(0 " + (100 - 100 * pen(i / n, 1.3)).toFixed(1) + "% 0 0)" }, 1.02 + (i - 1) * STEP);
boil(cap, 1.02, 3.12, 0, "cap", 1.0, 0.6);
drawOn(a1, 2.0, 0.42); drawOn(a2, 2.0 + 0.42 + 2 / 25, 0.12); drawOn(a3, 2.0 + 0.54 + 2 / 25, 0.1);
grainBoil(0, 3.6);
[ph, "#t1", "#t2", cap, "#arr"].forEach(function (e) { lift(e, 3.24); });""")

# 2. a title on a grainy torn paper card, a small label, the title placed word by word, a marker underline drawn on
write("paper_title", {"ro": "Titlu pe hârtie cu granulație", "en": "Grainy paper title card"},
      {"ro": "Un titlu scris pe o bucată de hârtie ruptă, cu o subliniere de marker.", "en": "A title on a torn piece of paper, with a marker underline."},
      [var("kicker", "Small label", "LECȚIA DE AZI"), var("title", "Title", "Mai puțin, dar constant"), var("paper", "Paper colour", "#efe5d3"),
       var("ink", "Title colour", "#1d1916"), var("accent", "Marker colour", "#e4572e")],
      """#card { left: 84px; width: 912px; height: 196px; }
#card .sheet { background: var(--paper, #efe5d3); }
#kick { position: absolute; left: 58px; top: 30px; font: 500 28px/1 "Jakarta", sans-serif; letter-spacing: .16em; }
#title { position: absolute; left: 54px; right: 40px; top: 64px; font: 400 96px/1.02 "Serif", serif; white-space: nowrap; }
#title span { opacity: 0; display: inline-block; margin-right: .22em; }
#ul { position: absolute; left: 0; top: 0; width: 912px; height: 196px; overflow: visible; }""",
      """<div id="card" class="piece"><div class="sheet"><div id="kick" data-var-text="kicker">LECȚIA DE AZI</div><div id="title" data-var-text="title">Mai puțin, dar constant</div>
<svg id="ul"><path id="u1" class="mark" stroke-width="11" stroke-opacity=".88"/></svg></div></div>""",
      """var card = document.getElementById("card"), r = R("layout"), rot = U(r, -1.6, -0.4);
card.style.top = (TOP + 4) + "px"; card.querySelector(".sheet").style.clipPath = torn("card", 11, "ltrb");
card.querySelector(".sheet").style.background = val("paper", "#efe5d3");
var kick = document.getElementById("kick"), title = document.getElementById("title"), ac = val("accent", "#e4572e");
kick.style.color = ac; title.style.color = val("ink", "#1d1916");
var words = title.textContent.trim().split(/\\s+/); title.innerHTML = words.map(function (w) { return "<span>" + w.replace(/&/g, "&amp;").replace(/</g, "&lt;") + "</span>"; }).join("");
var chars = words.join(" ").length, fit = Math.min(100, 800 / (0.37 * Math.max(1, chars))); title.style.fontSize = fit.toFixed(1) + "px";   // no measuring: fonts may still load
var u1 = document.getElementById("u1"), y = 64 + fit * 1.04 + 4, x1 = Math.min(870, 64 + chars * 0.37 * fit);
u1.setAttribute("d", hand([[60, y + 4], [x1 * 0.5, y - 2], [x1, y - 7]], 2.0, "u1")); u1.setAttribute("stroke", ac);
place(card, 0.14, rot, "card"); boil(card, 0.14 + 3 * STEP, 3.12, rot, "card", 1.2, 0.35);
tl.set(kick, { opacity: 0 }, 0); tl.set(kick, { opacity: 1 }, 0.4);
title.querySelectorAll("span").forEach(function (s, i) { tl.set(s, { opacity: 1, y: -3 }, 0.62 + i * 2 * STEP); tl.set(s, { y: 0 }, 0.62 + i * 2 * STEP + STEP); });
drawOn(u1, 0.7 + words.length * 2 * STEP + 0.12, 0.5);
grainBoil(0, 3.6); lift(card, 3.24);""")

# 3. a wall of cut-out words: each one on its own scrap (paper, type and tilt from the seed), slapped on one after another
write("word_wall", {"ro": "Perete de cuvinte decupate", "en": "Cut-out word wall"},
      {"ro": "Patru cuvinte-cheie, fiecare decupat pe altă hârtie, lipite unul după altul.", "en": "Four key words, each cut from a different paper, stuck on one after another."},
      [var("w1", "Word 1", "clar"), var("w2", "Word 2", "simplu"), var("w3", "Word 3", "constant"), var("w4", "Word 4", "al tău"),
       var("accent", "Accent paper", "#ffd23f")],
      """.row { position: absolute; left: 0; width: 1080px; display: flex; justify-content: center; align-items: center; gap: 30px; }
.chip { position: relative; opacity: 0; filter: drop-shadow(0 4px 5px rgba(0,0,0,.36)); }
.chip .sheet { padding: 10px 28px 12px; white-space: nowrap; }
.f0 { font: italic 400 72px/1 "Serif", serif; } .f1 { font: 800 50px/1.1 "Jakarta", sans-serif; text-transform: uppercase; letter-spacing: .02em; }
.f2 { font: 700 50px/1.1 "Mono", monospace; } .f3 { font: 700 72px/1 "Hand", cursive; }
.pin { position: absolute; opacity: 0; width: 96px; height: 34px; top: -16px; left: 50%; margin-left: -48px; background: linear-gradient(180deg, rgba(240,232,208,.8), rgba(226,214,184,.72)); }""",
      """<div id="r1" class="row"><div class="chip" id="c1"><div class="sheet"><span data-var-text="w1">clar</span></div></div><div class="chip" id="c2"><div class="sheet"><span data-var-text="w2">simplu</span></div><div class="pin" id="p2"></div></div></div>
<div id="r2" class="row"><div class="chip" id="c3"><div class="sheet"><span data-var-text="w3">constant</span></div><div class="pin" id="p3"></div></div><div class="chip" id="c4"><div class="sheet"><span data-var-text="w4">al tău</span></div></div></div>""",
      """document.getElementById("r1").style.top = (TOP + 4) + "px"; document.getElementById("r2").style.top = (TOP + 104) + "px";
var ac = val("accent", "#ffd23f"), r = R("layout");
var papers = [["#f3ecdf", "#1c1916"], ["#1f1d1b", "#f3ecdf"], [ac, "#1c1916"], ["#c9a77c", "#221a12"], ["#e9e4d8", "#b8361f"]];
var order = [0, 1, 2, 3, 4].sort(function () { return r() - 0.5; }), fonts = [0, 1, 2, 3].sort(function () { return r() - 0.5; });
[1, 2, 3, 4].forEach(function (i, j) { var c = document.getElementById("c" + i), s = c.querySelector(".sheet"), p = papers[order[j]];
  s.style.background = p[0]; s.style.color = p[1]; s.classList.add("f" + fonts[j]); s.style.clipPath = torn("c" + i, 7, "ltrb");
  var rot = U(r, -4.5, 4.5), t = 0.18 + j * 0.34; place(c, t, rot, "c" + i); boil(c, t + 3 * STEP, 3.12, rot, "c" + i, 1.3, 0.5); lift(c, 3.24 + (j % 2) * STEP); });
["p2", "p3"].forEach(function (id, k) { var p = document.getElementById(id); p.style.clipPath = tapeEnds(id); var rr = U(r, -12, 12), t = 0.18 + (k + 1) * 0.34 + 2 * STEP; place(p, t, rr, id); });""")

# 4. a scrapbook checklist: a notebook scrap torn at the top, taped on, three items ticked off by hand one after another
write("scrap_checklist", {"ro": "Checklist de caiet, bifat de mână", "en": "Scrapbook checklist, ticked by hand"},
      {"ro": "O listă scurtă pe o foaie de caiet ruptă; fiecare punct se bifează când îl spui.", "en": "A short list on a torn notebook page; each item is ticked as you say it."},
      [var("title", "Title", "Înainte să filmezi:"), var("i1", "Item 1", "o idee clară"), var("i2", "Item 2", "lumină din față"), var("i3", "Item 3", "telefonul pe trepied"),
       var("t1", "Tick item 1 at (s)", 1.0, "number"), var("t2", "Tick item 2 at (s)", 1.6, "number"), var("t3", "Tick item 3 at (s)", 2.2, "number"),
       var("ink", "Text colour", "#22303f"), var("accent", "Tick colour", "#d9412b")],
      """#note { left: 96px; width: 888px; height: 196px; }
#note .sheet { background-color: #fbf8ef; background-image: repeating-linear-gradient(180deg, transparent 0 41px, rgba(80,120,190,.30) 41px 43px);
  background-position: 0 22px; }
#note .margin { position: absolute; left: 86px; top: 0; bottom: 0; width: 2px; background: rgba(214,80,70,.45); }
#nt { position: absolute; left: 112px; top: 12px; font: 700 46px/1 "Hand", cursive; }
.it { position: absolute; left: 166px; font: 500 33px/1 "Jakarta", sans-serif; opacity: 0; }
#marks { position: absolute; left: 0; top: 0; width: 888px; height: 196px; overflow: visible; }
#tp { left: 470px; }""",
      """<div id="note" class="piece"><div class="sheet"><div class="margin"></div><div id="nt" data-var-text="title">Înainte să filmezi:</div>
<div class="it" id="l1" data-var-text="i1">o idee clară</div><div class="it" id="l2" data-var-text="i2">lumină din față</div><div class="it" id="l3" data-var-text="i3">telefonul pe trepied</div>
<svg id="marks"></svg></div></div><div id="tp" class="tape"></div>""",
      """var note = document.getElementById("note"), r = R("layout"), rot = U(r, -1.2, 1.0), ink = val("ink", "#22303f"), ac = val("accent", "#d9412b");
note.style.top = (TOP + 4) + "px"; note.querySelector(".sheet").style.clipPath = torn("note", 12, "t") ;
document.getElementById("nt").style.color = ink; var svg = document.getElementById("marks"), NS = "http://www.w3.org/2000/svg";
function path(d, col, w) { var p = document.createElementNS(NS, "path"); p.setAttribute("d", d); p.setAttribute("class", "mark"); p.setAttribute("stroke", col); p.setAttribute("stroke-width", w); svg.appendChild(p); return p; }
place(note, 0.14, rot, "note"); boil(note, 0.14 + 3 * STEP, 3.12, rot, "note", 1.1, 0.3);
var tp = document.getElementById("tp"); tp.style.top = (TOP - 14) + "px"; tp.style.clipPath = tapeEnds("tp"); var tr = U(r, -8, 8); place(tp, 0.42, tr, "tp"); boil(tp, 0.42 + 3 * STEP, 3.12, tr, "tp", 0.8, 0.3);
[1, 2, 3].forEach(function (i) { var l = document.getElementById("l" + i), y = 66 + (i - 1) * 42; l.style.top = y + "px"; l.style.color = ink;
  tl.set(l, { opacity: 1 }, 0.5 + i * STEP);
  var bx = 116, by = y + 1, s = 28, bp = path(hand([[bx, by], [bx + s, by + 1], [bx + s - 1, by + s], [bx + 1, by + s - 1], [bx, by - 2]], 1.0, "box" + i), ink, 3);
  drawOn(bp, 0.36 + i * 0.12, 0.2);
  var tt = Number(val("t" + i, [1.0, 1.6, 2.2][i - 1])), k1 = path(hand([[bx + 4, by + 14], [bx + 13, by + 25]], 0.8, "k1" + i), ac, 6), k2 = path(hand([[bx + 13, by + 25], [bx + 36, by - 9]], 1.2, "k2" + i), ac, 6);
  drawOn(k1, tt, 0.12); drawOn(k2, tt + 0.12, 0.16); });
grainBoil(0, 3.6); lift(note, 3.24); lift(tp, 3.24);""")


def default_photo():
    """assets/photo.jpg: an original placeholder picture (a calm landscape drawn by code), replaced by the creator's photo in a video"""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 640, 440; y = np.linspace(0, 1, h)[:, None, None]
    sky = (np.array([250, 196, 140]) * (1 - y) + np.array([238, 120, 96]) * y) * np.ones((h, w, 3)); im = Image.fromarray(sky.astype(np.uint8)); d = ImageDraw.Draw(im)
    d.ellipse((400, 120, 520, 240), fill=(255, 236, 196)); d.polygon([(0, 300), (160, 230), (330, 290), (480, 250), (640, 300), (640, 440), (0, 440)], fill=(92, 70, 88))
    d.polygon([(0, 360), (220, 320), (420, 370), (640, 340), (640, 440), (0, 440)], fill=(54, 44, 62))
    im.filter(ImageFilter.GaussianBlur(0.6)).save(os.path.join(HERE, "assets", "photo.jpg"), quality=86)


def write_index():
    import yaml
    doc = {"about": "Textured effects (onboarding card C13): HyperFrames compositions, 1080x1920, in the band above the head, every text a variable, "
                    "the footage underneath (`background`). Made by engine/effects/make_effects.py; render with npx --yes " + HF + " render engine/effects -c <file>.",
           "effects": EFFECTS}
    with open(os.path.join(HERE, "effects.yaml"), "w", encoding="utf-8") as fh:
        class Plain(yaml.SafeDumper):                       # no &id001 anchors: the shared variables are written out in each effect
            def ignore_aliases(self, data): return True
        fh.write("# written by engine/effects/make_effects.py: edit that file, not this one\n"); yaml.dump(doc, fh, Dumper=Plain, allow_unicode=True, sort_keys=False, width=200)
    print("wrote effects.yaml")


# ---------------------------------------------------------------- previews (the maintainer's footage, never committed)
BG = os.environ.get("FYEM_FX_BG") or os.path.join(ROOT, "engine", "ui", "assets", "bg.mp4")      # FYEM_FX_BG: other footage for the previews


def encode(src, dst):
    """the small preview the onboarding shows: 432x768, no sound"""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    subprocess.run([shutil.which("ffmpeg") or "ffmpeg", "-v", "error", "-y", "-i", src, "-an", "-vf", "scale=432:768:flags=lanczos,fps=25",
                    "-c:v", "libx264", "-crf", "29", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst], check=True)


def render(only=None, bg=BG, top=110, seed=7, tmp=None):
    """render each effect over `bg` in a scratch copy of this folder -> previews/<id>.mp4 and onboard/examples/C13/<id>.mp4 (432x768, no sound)"""
    if not os.path.exists(bg): raise SystemExit(f"no footage for the previews: {bg} (put 3.6 s of a talking-head clip there, or set FYEM_FX_BG=<clip>)")
    tmp = tmp or os.path.join(tempfile.mkdtemp(prefix="fyem_fx_"), "fx")
    shutil.copytree(HERE, tmp, ignore=shutil.ignore_patterns("previews", "__pycache__", "*.py")); shutil.copy(bg, os.path.join(tmp, "assets", "bg.mp4"))
    npx = shutil.which("npx") or "npx"
    for e in EFFECTS:
        if only and e["id"] not in only: continue
        big = os.path.join(tmp, "render_" + e["id"] + ".mp4")
        r = subprocess.run([npx, "--yes", HF, "render", ".", "-c", e["file"], "-o", big, "--fps", "25", "--quiet",
                            "--variables", json.dumps({"seed": seed, "top": top}, ensure_ascii=False)], cwd=tmp, capture_output=True, text=True)
        if r.returncode: raise SystemExit(f"{e['id']}: render failed\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
        for dst in (os.path.join(HERE, "previews", e["id"] + ".mp4"), os.path.join(ROOT, "engine", "onboard", "examples", "C13", e["id"] + ".mp4")): encode(big, dst)
        print("rendered", e["id"], "->", big)


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "assets"), exist_ok=True)
    if not os.path.exists(os.path.join(HERE, "assets", "photo.jpg")): default_photo()
    write_index()
    if "render" in sys.argv: render([a for a in sys.argv[2:]] or None)
