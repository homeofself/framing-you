"""Interface graphics for talking-head videos (onboarding step C8), written as HyperFrames compositions: frosted "liquid glass" panels
in the spirit of Apple's 2025 design language, an Android Material card and a Google search result. Inspired by those systems, not copies
of them: our own layout, the Plus Jakarta Sans face, Romanian copy by default.

Each composition is 1080x1920, sits in the band ABOVE the speaker's head (y ~120-420 on a usual framing; the head is never covered) and
plays the speaker's own footage underneath (`background`), so the glass blurs the real picture. Every text is a variable.

    .venv/bin/python engine/ui/make_ui.py                    # (re)writes the compositions next to this file
    npx --yes hyperframes@0.9.10 render engine/ui -c glass_notification.html -o out.mp4 --fps 25 \\
        --variables '{"background": "assets/bg.mp4", "title": "Framing You", "text": "Ai un mesaj nou"}'

For a video, the assistant cuts the footage of that moment into assets/, renders the composition over it and lays the result back on the
timeline with the speaker's cutout in front (so a panel may also tuck behind the hair)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
DUR = 3.6

HEAD = """<!doctype html>
<html lang="ro" data-composition-variables='{vars}'>
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
@font-face {{ font-family: "Jakarta"; font-weight: 400; src: url(assets/fonts/PlusJakartaSans-Regular.ttf); }}
@font-face {{ font-family: "Jakarta"; font-weight: 500; src: url(assets/fonts/PlusJakartaSans-Medium.ttf); }}
@font-face {{ font-family: "Jakarta"; font-weight: 700; src: url(assets/fonts/PlusJakartaSans-Bold.ttf); }}
@font-face {{ font-family: "Jakarta"; font-weight: 800; src: url(assets/fonts/PlusJakartaSans-ExtraBold.ttf); }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #000; }}
body {{ font-family: "Jakarta", sans-serif; color: #fff; -webkit-font-smoothing: antialiased; }}
#root {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}
#bg {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
/* frosted glass: the footage under the panel blurred and brightened, a light rim on top, a soft shadow under */
.glass {{ position: absolute; backdrop-filter: blur(28px) saturate(170%) brightness(1.08); -webkit-backdrop-filter: blur(28px) saturate(170%) brightness(1.08);
  background: linear-gradient(145deg, rgba(255,255,255,.30), rgba(255,255,255,.10) 55%, rgba(255,255,255,.18));
  border: 1.5px solid rgba(255,255,255,.42);
  box-shadow: inset 0 1.5px 0 rgba(255,255,255,.7), inset 0 -12px 34px rgba(255,255,255,.07), 0 24px 60px rgba(0,0,0,.32); }}
.shine {{ position: absolute; inset: 0; border-radius: inherit; pointer-events: none;
  background: linear-gradient(115deg, rgba(255,255,255,0) 30%, rgba(255,255,255,.28) 46%, rgba(255,255,255,0) 60%); background-size: 260% 100%; background-position: 120% 0; }}
.t-shadow {{ text-shadow: 0 1px 10px rgba(0,0,0,.25); }}
{css}
</style>
</head>
<body>
<div id="root" data-composition-id="{cid}" data-start="0" data-width="1080" data-height="1920" data-duration="{dur}">
<video id="bg" class="clip" src="assets/bg.mp4" data-var-src="background" muted playsinline data-start="0" data-duration="{dur}" data-track-index="0"></video>
{body}
</div>
<script>
window.__timelines = window.__timelines || {{}};
var tl = gsap.timeline({{ paused: true }});
{js}
window.__timelines["{cid}"] = tl;
</script>
</body>
</html>
"""


def var(id, label, default, type="string"):
    return {"id": id, "type": type, "label": label, "default": default}


def write(cid, vars_, css, body, js):
    html = HEAD.format(vars=json.dumps([var("background", "Footage under the panel", "assets/bg.mp4")] + vars_, ensure_ascii=False).replace("'", "&#39;"),
                       css=css, cid=cid, dur=DUR, body=body, js=js)
    open(os.path.join(HERE, cid + ".html"), "w", encoding="utf-8").write(html); print("wrote", cid + ".html")


SHINE = 'tl.fromTo("{sel} .shine", {{ backgroundPosition: "120% 0" }}, {{ backgroundPosition: "-40% 0", duration: 1.1, ease: "power2.inOut" }}, {t});'

# 1. a notification banner that drops in with a soft spring
write("glass_notification",
      [var("app", "App name", "Framing You"), var("time", "Time", "acum"), var("text", "Message", "Ai un mesaj nou: „Vreau pachetul complet”")],
      """#n { left: 80px; top: 150px; width: 920px; border-radius: 48px; padding: 30px 36px; display: flex; gap: 28px; align-items: center; }
#n .icon { width: 108px; height: 108px; border-radius: 28px; flex: none; background: linear-gradient(150deg, #ffd84a, #ff8a1f); display: grid; place-items: center;
  font-weight: 800; font-size: 58px; color: #fff; box-shadow: inset 0 2px 0 rgba(255,255,255,.55), 0 8px 18px rgba(0,0,0,.18); }
#n .head { display: flex; justify-content: space-between; align-items: baseline; }
#n .app { font-weight: 700; font-size: 34px; } #n .time { font-weight: 500; font-size: 27px; opacity: .78; }
#n .text { font-weight: 500; font-size: 33px; line-height: 1.25; margin-top: 6px; }""",
      """<div id="n" class="glass"><div class="shine"></div><div class="icon">F</div>
<div style="flex:1"><div class="head t-shadow"><span class="app" data-var-text="app">Framing You</span><span class="time" data-var-text="time">acum</span></div>
<div class="text t-shadow" data-var-text="text">Ai un mesaj nou: „Vreau pachetul complet”</div></div></div>""",
      """gsap.set("#n", { y: -300, scaleX: 0.92, scaleY: 0.9, opacity: 0 });
tl.to("#n", { y: 0, opacity: 1, duration: 0.42, ease: "power3.out" }, 0.2);
tl.to("#n", { scaleX: 1, scaleY: 1, duration: 0.7, ease: "elastic.out(1, 0.55)" }, 0.24);
""" + SHINE.format(sel="#n", t=0.75) + """
tl.to("#n", { y: -280, scaleY: 0.94, opacity: 0, duration: 0.42, ease: "power2.in" }, 3.05);""")

# 2. a search field that types itself, then two suggestions
write("glass_search",
      [var("query", "What is typed", "cum îmi cresc afacerea"), var("s1", "Suggestion 1", "cum îmi cresc afacerea online"), var("s2", "Suggestion 2", "cum îmi cresc afacerea fără reclame")],
      """#s { left: 90px; top: 120px; width: 900px; height: 108px; border-radius: 54px; display: flex; align-items: center; gap: 22px; padding: 0 40px; }
#s svg { flex: none; } #s .q { font-weight: 500; font-size: 38px; white-space: nowrap; } #s .caret { display: inline-block; width: 3px; height: 42px; background: #fff; margin-left: 4px; vertical-align: -8px; }
#p { left: 90px; top: 244px; width: 900px; border-radius: 40px; padding: 14px 18px; }
#p .row { display: flex; align-items: center; gap: 20px; font-size: 32px; font-weight: 500; padding: 16px 22px; border-radius: 26px; }
#p .row svg { flex: none; opacity: .8; } #p .row b { font-weight: 800; }""",
      """<div id="s" class="glass"><div class="shine"></div>
<svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg>
<div class="t-shadow"><span id="q" class="q" data-var-text="query">cum îmi cresc afacerea</span><span id="caret" class="caret"></span></div></div>
<div id="p" class="glass">
<div id="r1" class="row t-shadow"><svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg><span data-var-text="s1">cum îmi cresc afacerea online</span></div>
<div id="r2" class="row t-shadow"><svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg><span data-var-text="s2">cum îmi cresc afacerea fără reclame</span></div></div>""",
      """var q = document.getElementById("q"), full = q.textContent; q.textContent = "";
gsap.set("#s", { scale: 0.9, opacity: 0 }); gsap.set("#p", { y: -20, opacity: 0 });
tl.to("#s", { scale: 1, opacity: 1, duration: 0.5, ease: "back.out(1.6)" }, 0.15);
var typed = { n: 0 };
tl.to(typed, { n: full.length, duration: 1.2, ease: "none", onUpdate: function () { q.textContent = full.slice(0, Math.round(typed.n)); } }, 0.6);
tl.to("#caret", { opacity: 0, duration: 0.01, repeat: 7, yoyo: true, repeatDelay: 0.24 }, 0.0);
tl.to("#p", { y: 0, opacity: 1, duration: 0.45, ease: "power3.out" }, 1.9);
tl.to("#r1", { backgroundColor: "rgba(255,255,255,.22)", duration: 0.25 }, 2.5);
""" + SHINE.format(sel="#s", t=0.55) + """
tl.to(["#s", "#p"], { y: -24, opacity: 0, duration: 0.35, ease: "power2.in", stagger: 0.05 }, 3.1);""")

# 3. a widget with a number that counts up and a line that draws
write("glass_widget",
      [var("label", "Label", "Vizualizări"), var("value", "Final number", 128400, "number"), var("delta", "Change", "+38% săptămâna asta")],
      """#w { left: 315px; top: 120px; width: 450px; height: 296px; border-radius: 52px; padding: 34px 38px; }
#w .label { font-weight: 700; font-size: 30px; opacity: .85; } #w .num { font-weight: 800; font-size: 92px; letter-spacing: -.02em; line-height: 1.05; margin-top: 6px; }
#w svg { position: absolute; left: 38px; right: 38px; bottom: 76px; } #w .delta { position: absolute; left: 38px; bottom: 28px; font-weight: 700; font-size: 25px;
  padding: 6px 16px; border-radius: 99px; background: rgba(120, 255, 170, .22); color: #eafff1; }""",
      """<div id="w" class="glass"><div class="shine"></div><div class="label t-shadow" data-var-text="label">Vizualizări</div><div id="num" class="num t-shadow">0</div>
<svg width="374" height="64" viewBox="0 0 374 64"><path id="line" d="M2 58 C 50 54, 70 40, 110 44 S 170 30, 210 34 S 280 10, 372 6" fill="none" stroke="#ffd84a" stroke-width="6" stroke-linecap="round"/></svg>
<div class="delta" data-var-text="delta">+38% săptămâna asta</div></div>""",
      """var root = document.getElementById("root"), target = Number(getComputedStyle(root).getPropertyValue("--value")) || 128400;
var num = document.getElementById("num"), c = { v: 0 }, fmt = function (v) { return Math.round(v).toString().replace(/\\B(?=(\\d{3})+(?!\\d))/g, "."); };
var line = document.getElementById("line"), L = line.getTotalLength(); gsap.set(line, { strokeDasharray: L, strokeDashoffset: L });
gsap.set("#w", { scale: 0.86, opacity: 0, y: 20 });
tl.to("#w", { scale: 1, opacity: 1, y: 0, duration: 0.6, ease: "back.out(1.5)" }, 0.15);
tl.to(c, { v: target, duration: 1.5, ease: "power2.out", onUpdate: function () { num.textContent = fmt(c.v); } }, 0.5);
tl.to(line, { strokeDashoffset: 0, duration: 1.3, ease: "power2.inOut" }, 0.6);
""" + SHINE.format(sel="#w", t=1.9) + """
tl.to("#w", { scale: 0.92, opacity: 0, duration: 0.35, ease: "power2.in" }, 3.1);""")

# 4. an alert with two buttons; one is "pressed"
write("ios_alert",
      [var("title", "Title", "Ești sigur?"), var("text", "Text", "Renunți la tot ce ai construit până acum?"), var("no", "Left button", "Anulează"), var("yes", "Right button", "Da, renunț")],
      """#a { left: 250px; top: 112px; width: 580px; border-radius: 48px; overflow: hidden; text-align: center; }
#a .body { padding: 38px 40px 30px; } #a .title { font-weight: 800; font-size: 38px; } #a .text { font-weight: 500; font-size: 29px; line-height: 1.3; margin-top: 10px; opacity: .92; }
#a .btns { display: flex; border-top: 1.5px solid rgba(255,255,255,.35); } #a .btn { flex: 1; padding: 26px 0; font-size: 32px; font-weight: 700; }
#a .btn + .btn { border-left: 1.5px solid rgba(255,255,255,.35); } #a .yes { color: #ff8a80; }""",
      """<div id="a" class="glass"><div class="shine"></div><div class="body t-shadow"><div class="title" data-var-text="title">Ești sigur?</div>
<div class="text" data-var-text="text">Renunți la tot ce ai construit până acum?</div></div>
<div class="btns t-shadow"><div id="no" class="btn" data-var-text="no">Anulează</div><div class="btn yes" data-var-text="yes">Da, renunț</div></div></div>""",
      """gsap.set("#a", { scale: 1.14, opacity: 0 });
tl.to("#a", { scale: 1, opacity: 1, duration: 0.38, ease: "power2.out" }, 0.2);
""" + SHINE.format(sel="#a", t=0.7) + """
tl.to("#no", { backgroundColor: "rgba(255,255,255,.28)", duration: 0.12 }, 2.3).to("#no", { backgroundColor: "rgba(255,255,255,0)", duration: 0.3 }, 2.5);
tl.to("#a", { scale: 0.94, opacity: 0, duration: 0.3, ease: "power2.in" }, 2.75);""")

# 5. an Android-style card: tonal surface, round icon, two buttons, a ripple
write("material_card",
      [var("app", "App and time", "Framing You · acum"), var("title", "Title", "Ai un client nou"), var("text", "Message", "„Vreau pachetul complet. Când putem începe?”"),
       var("primary", "Main button", "Răspunde"), var("secondary", "Second button", "Mai târziu")],
      """#m { position: absolute; left: 80px; top: 136px; width: 920px; border-radius: 34px; padding: 30px 34px 26px; background: #2b2930; box-shadow: 0 18px 46px rgba(0,0,0,.4); overflow: hidden; }
#m .top { display: flex; gap: 24px; } #m .icon { width: 76px; height: 76px; border-radius: 50%; background: #d0bcff; color: #381e72; display: grid; place-items: center; font-weight: 800; font-size: 40px; flex: none; }
#m .app { font-size: 25px; color: #cac4d0; font-weight: 500; } #m .title { font-size: 34px; font-weight: 700; color: #e6e0e9; margin-top: 2px; }
#m .text { font-size: 29px; color: #cac4d0; margin-top: 6px; line-height: 1.3; }
#m .btns { display: flex; gap: 14px; margin: 22px 0 0 100px; } #m .b1 { position: relative; overflow: hidden; background: #4f378b; color: #eaddff; font-weight: 700; font-size: 27px; padding: 14px 30px; border-radius: 99px; }
#m .b2 { color: #d0bcff; font-weight: 700; font-size: 27px; padding: 14px 22px; } #m .ripple { position: absolute; left: 50%; top: 50%; width: 260px; height: 260px; margin: -130px 0 0 -130px; border-radius: 50%; background: rgba(234, 221, 255, .35); }""",
      """<div id="m"><div class="top"><div class="icon">F</div><div><div class="app" data-var-text="app">Framing You · acum</div><div class="title" data-var-text="title">Ai un client nou</div>
<div class="text" data-var-text="text">„Vreau pachetul complet. Când putem începe?”</div></div></div>
<div class="btns"><div class="b1"><span id="rp" class="ripple"></span><span style="position:relative" data-var-text="primary">Răspunde</span></div><div class="b2" data-var-text="secondary">Mai târziu</div></div></div>""",
      """gsap.set("#m", { y: -60, opacity: 0 }); gsap.set("#rp", { scale: 0, opacity: 0 });
tl.to("#m", { y: 0, opacity: 1, duration: 0.5, ease: "expo.out" }, 0.2);
tl.to("#rp", { scale: 1, opacity: 1, duration: 0.45, ease: "power2.out" }, 2.1).to("#rp", { opacity: 0, duration: 0.3 }, 2.55);
tl.to("#m", { y: -50, opacity: 0, duration: 0.35, ease: "power2.in" }, 3.1);""")

# 6. a search result card: site, blue title (underlined on "hover"), snippet
write("google_card",
      [var("site", "Site name", "Framing Reality"), var("url", "Address", "framingreality.com › blog"), var("title", "Title", "Cum să-ți structurezi oferta în 3 pași"),
       var("text", "Snippet", "Un ghid scurt pentru antreprenori: ce vinzi, cui și de ce acum. Cu un exemplu complet.")],
      """#g { position: absolute; left: 90px; top: 132px; width: 900px; border-radius: 30px; padding: 30px 36px 32px; background: #fff; color: #202124; box-shadow: 0 18px 50px rgba(0,0,0,.35); }
#g .src { display: flex; gap: 18px; align-items: center; } #g .fav { width: 50px; height: 50px; border-radius: 50%; background: #f1f3f4; border: 1px solid #dadce0; display: grid; place-items: center; font-weight: 800; font-size: 24px; color: #202124; }
#g .site { font-size: 26px; font-weight: 500; } #g .url { font-size: 22px; color: #4d5156; }
#g .title { position: relative; display: inline-block; font-size: 36px; font-weight: 500; color: #1a0dab; margin-top: 14px; line-height: 1.25; }
#g .ul { position: absolute; left: 0; bottom: 0; height: 3px; width: 100%; background: #1a0dab; transform-origin: 0 50%; }
#g .text { font-size: 26px; color: #4d5156; line-height: 1.4; margin-top: 8px; }""",
      """<div id="g"><div class="src"><div class="fav">F</div><div><div class="site" data-var-text="site">Framing Reality</div><div class="url" data-var-text="url">framingreality.com › blog</div></div></div>
<div id="gt" class="title"><span data-var-text="title">Cum să-ți structurezi oferta în 3 pași</span><span id="ul" class="ul"></span></div>
<div class="text" data-var-text="text">Un ghid scurt pentru antreprenori: ce vinzi, cui și de ce acum. Cu un exemplu complet.</div></div>""",
      """gsap.set("#g", { y: 30, opacity: 0 }); gsap.set("#ul", { scaleX: 0 });
tl.to("#g", { y: 0, opacity: 1, duration: 0.45, ease: "power3.out" }, 0.2);
tl.to("#ul", { scaleX: 1, duration: 0.45, ease: "power2.out" }, 1.5);
tl.to("#g", { y: -26, opacity: 0, duration: 0.35, ease: "power2.in" }, 3.1);""")
