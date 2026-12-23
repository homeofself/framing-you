"""Captions (style: captions.* in the profile): 1-2 words per chunk, the caption font (baseline Instrument Serif 80 px), white
with a soft shadow, no box; a few accents (project.yaml `accents`) in the accent colour and font; one big punch word. All of them sit above the head (the photos pop in under the chin), moved up per
shot when he leans in so they stay clear of the hair (see the hair rule below). Social safe zone: full cam at
y ~1205 or lower, always clear of the chin (see the chin rule below), split at the top y ~290 (above the information graphic);
text kept within x 200-880. Layer 'auto' = behind the speaker only if it barely touches the head (compose decides).
Writes cap/<i>.png, captions.json, <output>/<name>.srt"""
import json, os, re, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
from scipy.ndimage import median_filter
from timeline import words, RUNS, N, FPS, f, SEGS, zoom
import config
import onscreen
import legible
FONT = {"Bold": config.font("caption_regular"), "ExtraBold": config.font("caption_accent")}   # regular + accent font (baseline: serif, accents in italic)
CS = config.STYLE["captions"]
TXT, ACC = config.col("captions.color") + (255,), config.col("captions.accent_color") + (255,)
W = [w for w in words() if w["w"]]   # empty display words (a filler like 'aaa') are aligned but never shown
ACCENT = {}
GROUP = {}
# project.yaml `groups`: phrases always shown together in one caption, e.g. ["Apple Log 2", "Rec. 709"]
def _k(w): return re.sub(r"[.,?!:;]+$", "", w).lower()
for ph in config.PROJ.get("groups") or []:
    ph = ph.lower().split()
    for j in range(len(W) - len(ph) + 1):
        if [_k(x["w"]) for x in W[j:j + len(ph)]] == ph: GROUP[(W[j]["line"], W[j]["w"])] = len(ph)
TRANSL = {}
ACCENT_ANY = config.ACCENTS   # accent words of this video (project.yaml `accents`)
TOP_RUNS = set()   # user 28 Oct: subtitles ALWAYS at the bottom, under the chin (the photos sit at the top)
def clean(w): return re.sub(r"[.,]+$", "", w) if not w.endswith("...") else w
chunks, i, USED = [], 0, set()
while i < len(W):
    w = W[i]
    if w["line"] in TRANSL:                  # a read-out English passage: translated phrase chunks (italic), timed on its words
        lw = [x for x in W if x["line"] == w["line"]]
        for a, b, txt, acc in TRANSL[w["line"]]:
            chunks.append(dict(text=txt, s=lw[a]["s"], e=lw[b]["e"], acc=acc or "it", line=w["line"]))
        i += len(lw); continue
    key = (w["line"], w["w"]); acc = ACCENT.get(key) or ACCENT_ANY.get(re.sub(r"[.,?!:;]+$", "", w["w"]).lower()); n = GROUP.get(key, 1)
    if key in USED:                          # an accent/group belongs to the first occurrence only ("mai" appears twice in V3 L8)
        acc, n = None, 1
    elif acc or n > 1: USED.add(key)
    ws = W[i:i + n]
    if n == 1 and acc is None and i + 1 < len(W) and W[i + 1]["line"] == w["line"]:
        nxt = W[i + 1]; nkey = (nxt["line"], nxt["w"])
        short = (len(clean(w["w"])) + len(clean(nxt["w"])) <= CS["group_max_chars"] and (nxt["s"] - w["s"]) < CS["group_max_gap"] and not re.search(r"[.,?!]$", w["w"]))
        if short and nkey not in ACCENT and nkey not in GROUP: ws = [w, nxt]
    chunks.append(dict(text=" ".join(clean(x["w"]) for x in ws), s=ws[0]["s"], e=ws[-1]["e"], acc=acc, line=w["line"]))
    i += len(ws)
PHRASE = CS.get("mode", "words") == "phrase"
MEANING = PHRASE and CS.get("break_by", "length") == "meaning"
MARKS = MEANING and bool(CS.get("break_at_marks"))      # never a comma or a full stop between two words of one line
if MEANING:     # lines broken where the meaning does (phrases.py), all at the same size: a line too wide for the frame is never made
    import phrases
    _pf = ImageFont.truetype(FONT["Bold"], CS["size"]); _pa = ImageFont.truetype(FONT["ExtraBold"], CS["size"]); _keep = set()
    for ph in config.PROJ.get("groups") or []:
        ph = ph.lower().split()
        for j in range(len(W) - len(ph) + 1):
            if [_k(x["w"]) for x in W[j:j + len(ph)]] == ph: _keep |= set(range(j, j + len(ph) - 1))
    _wide = lambda t: sum((_pa if re.sub(r"[.,?!:;…]+$", "", x).lower() in ACCENT_ANY else _pf).getlength(x + " ") for x in t.split(" ")) + 80
    chunks = [dict(text=" ".join(x["w"] for x in W[a:b + 1]), s=W[a]["s"], e=W[b]["e"], acc=None, line=W[a]["line"], whole=phrases.sentence(W, a, b, CS["pause_break"]))
              for a, b in phrases.lines(W, CS["max_chars"], CS.get("max_words", 99), CS["pause_break"], config.LANG.get("glue") or (), lambda t: _wide(t) <= CS["max_width"], _keep, MARKS)]
    for c in chunks: c["text"] = clean(c["text"])      # no full stop or comma left hanging at the end of a line
elif PHRASE:      # subtitle lines (16:9 default): a phrase per line, up to max_chars, broken at sentence ends, commas and pauses
    chunks, cur = [], []
    def _flush():
        if cur: chunks.append(dict(text=" ".join(x["w"] for x in cur), s=cur[0]["s"], e=cur[-1]["e"], acc=None, line=cur[0]["line"]))
    for w in W:
        if cur:
            txt = " ".join(x["w"] for x in cur)
            if (len(txt) + 1 + len(w["w"]) > CS["max_chars"] or len(cur) >= CS.get("max_words", 99) or re.search(r"[.?!…]$", cur[-1]["w"]) or w["s"] - cur[-1]["e"] > CS["pause_break"]
                    or (re.search(r"[,;:]$", cur[-1]["w"]) and len(txt) >= CS["max_chars"] * 0.45)):
                _flush(); cur = []
        cur.append(w)
    _flush()
ALONE = CS.get("key_word", "inline") == "alone"      # the key word by itself, large (captions.key_word)
if ALONE and PHRASE:                                 # a phrase is cut around its key word: what comes before, the word, what comes after
    _cutp = []
    for c in chunks:
        ws = [w for w in W if c["s"] - 1e-6 <= w["s"] and w["e"] <= c["e"] + 1e-6]; hit = [i for i, w in enumerate(ws) if _k(w["w"]) in ACCENT_ANY]
        if not hit or len(ws) != len(c["text"].split()): _cutp.append(c); continue
        a = 0; n0 = len(_cutp)
        for i in hit + [len(ws)]:
            for g, acc in ((ws[a:i], None), (ws[i:i + 1], "key")):
                if g: _cutp.append(dict(c, text=clean(" ".join(x["w"] for x in g)), s=g[0]["s"], e=g[-1]["e"], acc=acc, **({"part": True} if len(_cutp) > n0 else {})))
            a = i + 1
    chunks = _cutp
def seg_start_frame(t):
    seg = [g for g in SEGS if g["T"] - 0.06 <= t]
    return f(seg[-1]["P"]) if seg else 0
for c in chunks:
    c["f0"] = max(0, f(c["s"]), seg_start_frame(c["s"]))
k = 0
while k < len(chunks):                       # fold flashes (< 4 frames) into a neighbour in the same line, never into an accent
    c = chunks[k]; nxt = chunks[k + 1] if k + 1 < len(chunks) else None; prv = chunks[k - 1] if k else None
    dur = (nxt["f0"] if nxt else N) - c["f0"]
    if dur < 4 and c["acc"] is None and c["line"] not in TRANSL and not MARKS:      # with break_at_marks the lines stay as they were cut
        if nxt and nxt["acc"] is None and nxt["line"] == c["line"] and not re.search(r"[.,?!]$", c["text"]):
            nxt["text"] = c["text"] + " " + nxt["text"]; nxt["s"] = c["s"]; nxt["f0"] = c["f0"]; chunks.pop(k); continue
        if prv and prv["acc"] is None and prv["line"] == c["line"]:
            prv["text"] = prv["text"] + " " + c["text"]; prv["e"] = c["e"]; chunks.pop(k); continue
    k += 1
if MARKS:                                    # short lines cut at the marks: one that would only flash comes in a few frames early, while the line before stays readable
    for a, b, d in zip(chunks, chunks[1:], [x["f0"] for x in chunks[2:]] + [N]):
        if d - b["f0"] < 6: b["f0"] = max(min(b["f0"], a["f0"] + 6), d - 6)
for k, c in enumerate(chunks):
    c["f1"] = chunks[k + 1]["f0"] if k + 1 < len(chunks) else N
for k, c in enumerate(chunks):
    run = next(r for r in RUNS if r["f0"] <= c["f0"] < r["f1"]); c["run"] = run["id"]; c["layout"] = run["layout"]
    if k + 1 < len(chunks) and chunks[k + 1]["f0"] >= run["f1"] and c["line"] not in TRANSL: c["f1"] = min(c["f1"], run["f1"])
    if k + 1 < len(chunks): c["f1"] = min(max(c["f1"], c["f0"] + 3), chunks[k + 1]["f0"])
from timeline import broll_at as _broll_at
for _c in chunks:
    if any(_broll_at(k) is not None for k in range(_c["f0"], _c["f1"])):
        if CS.get("broll_ink") == "dark": _c["ink"] = "dark"; _c["f1"] = max(k for k in range(_c["f0"], _c["f1"]) if _broll_at(k) is not None) + 1   # never dark over the footage
from timeline import bg_at as _bg_at, WIN as _WIN
def _card(k):                                              # what a caption stands on at frame k: 1 = a light full screen, -1 = a dark one, 0 = the footage
    w = _bg_at(min(N - 1, k)); return 0 if not w or w["mode"] != "full" else 1 if w.get("light") else -1
_cut = []
for _c in chunks:                                          # the picture cuts to (or from) a light card in the middle of a caption: the same words go on in the other ink
    a = _c["f0"]; parts_ = []
    for k in range(_c["f0"] + 1, _c["f1"]):
        if (_card(k) == 1) != (_card(k - 1) == 1): parts_.append((a, k)); a = k
    for j, (a, b) in enumerate(parts_ + [(a, _c["f1"])]): _cut.append(dict(_c, f0=a, f1=b, **({"cont": True} if j else {})))
chunks = _cut
for _c in chunks:                                          # over a light full-screen look: dark letters
    _w = _bg_at(min(N - 1, (_c["f0"] + _c["f1"]) // 2))
    if _w and _w["mode"] == "full" and _w.get("light"): _c["ink"] = "dark"
if ALONE:
    for _c in chunks:
        if _c["acc"] in ("y", "big", "it", "key"): _c["acc"] = "key"
def key_word(text, size, ink):
    """the key word alone: the accent font, large, in the captions' own colour (never the accent colour: that one belongs to the graphics)"""
    im, asc = render(text, int(size * float(CS.get("key_scale", 1.9))), "ExtraBold", ink, shadow=ink == TXT); return im, asc
def render(text, size, weight, color, track=0.0, shadow=True):
    font = ImageFont.truetype(FONT[weight], size)
    adv = [font.getlength(ch) for ch in text]; sp = track * size
    wid = int(sum(adv) + sp * (len(text) - 1)) + 80
    asc, desc = font.getmetrics(); hgt = asc + desc + 60
    img = Image.new("RGBA", (wid, hgt), (0, 0, 0, 0)); d = ImageDraw.Draw(img); x = 40
    for ch, a in zip(text, adv):
        d.text((x, 30), ch, font=font, fill=color); x += a + sp
    alpha = img.split()[3]
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sh.putalpha(alpha.point(lambda v: int(v * CS["shadow_opacity"]))); sh = sh.filter(ImageFilter.GaussianBlur(CS["shadow_blur"]))
    else:                                                  # dark ink on the white B-roll: a soft white halo instead of the shadow
        sh = Image.new("RGBA", img.size, (255, 255, 255, 0)); sh.putalpha(alpha.filter(ImageFilter.MaxFilter(9)).point(lambda v: int(v * 0.9)))
        sh = sh.filter(ImageFilter.GaussianBlur(7))
    base = Image.new("RGBA", img.size, (0, 0, 0, 0)); base.alpha_composite(sh, (0, 5))
    if shadow:                                             # fear: under the chin they cross the grey mic -> a fine dark edge too
        edge = Image.new("RGBA", img.size, (0, 0, 0, 0)); edge.putalpha(alpha.filter(ImageFilter.MaxFilter(5)).point(lambda v: int(v * 0.8)))
        base.alpha_composite(edge.filter(ImageFilter.GaussianBlur(2.2)), (0, 1))
    base.alpha_composite(img)
    return base, asc
AS = CS.get("accent_style", "color")
HL = AS == "highlight"
MARKERS = ("marker_underline", "marker_swipe", "marker_circle", "marker_box", "marker_wave")      # hand-drawn marker on the accent word (onboarding step C4)
MK = AS if AS in MARKERS else None
_PT = [0]      # extra room above the text in the last marker image (circle / box), so the caption position can follow the text, not the image
def _stroke(mask, pts, w, SS, taper=True):
    """a pen stroke through pts (px of the final image) on a supersampled mask: round, a little thinner at both ends like a pressed marker"""
    d = ImageDraw.Draw(mask); n = len(pts) - 1
    for i in range(n):
        u = i / max(n - 1, 1); ww = w * ((0.70 + 0.45 * math.sin(u * math.pi)) if taper else 1.0) * SS
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        d.line([(x0 * SS, y0 * SS), (x1 * SS, y1 * SS)], fill=255, width=max(1, int(ww)))
        d.ellipse([x0 * SS - ww / 2, y0 * SS - ww / 2, x0 * SS + ww / 2, y0 * SS + ww / 2], fill=255)
def _wob(rng, x0, y0, x1, y1, amp, n):
    """a slightly shaky straight-ish line from (x0, y0) to (x1, y1)"""
    out = []; ph = rng.random() * 6
    for i in range(n + 1):
        u = i / n; nx, ny = -(y1 - y0), (x1 - x0); L = math.hypot(nx, ny) or 1
        o = amp * math.sin(u * math.pi * 1.6 + ph) + rng.uniform(-amp, amp) * 0.35
        out.append((x0 + (x1 - x0) * u + nx / L * o, y0 + (y1 - y0) * u + ny / L * o))
    return out
def marker(text, size, kind):
    """the accent word in the accent font with a hand-drawn marker: underline (two strokes), swipe (a wide stroke behind, dark word),
    circle (a loop that overshoots), box (a quick rectangle with crossing corners) or wave (a squiggle under it). Ink = accent colour."""
    import zlib
    rng = random.Random(zlib.crc32(text.encode()) ^ len(kind))            # the same drawing on every run (no Python hash())
    font = ImageFont.truetype(FONT["ExtraBold"], size); asc, desc = font.getmetrics(); tw = int(font.getlength(text))
    around = kind in ("marker_circle", "marker_box")
    padx = int(size * (0.55 if around else 0.22)); pt = int(size * 0.5) if around else 0
    pb = int(size * (0.5 if kind in ("marker_underline", "marker_wave", "marker_circle", "marker_box") else 0.1))
    wid = tw + 80 + 2 * padx; hgt = asc + desc + 60 + pt + pb
    ox, oy = 40 + padx, 30 + pt; base = oy + asc; xh = base - 0.30 * size; SS = 3
    mask = Image.new("L", (wid * SS, hgt * SS), 0)
    if kind == "marker_underline":
        _stroke(mask, _wob(rng, ox - 0.06 * size, base + 0.27 * size, ox + tw + 0.08 * size, base + 0.25 * size, 0.03 * size, 24), 0.15 * size, SS)
        _stroke(mask, _wob(rng, ox + 0.12 * size, base + 0.43 * size, ox + tw - 0.04 * size, base + 0.41 * size, 0.025 * size, 20), 0.085 * size, SS)
    elif kind == "marker_wave":
        A, lam = 0.05 * size, 0.40 * size; pts = [(ox - 0.02 * size + i * 3, base + 0.31 * size + A * math.sin((i * 3) / lam * 2 * math.pi)) for i in range(int((tw + 0.06 * size) / 3) + 1)]
        _stroke(mask, pts, 0.075 * size, SS)
    elif kind == "marker_swipe":                                              # a ragged wide stroke, slightly tilted
        x0, x1, h = ox - 0.14 * size, ox + tw + 0.16 * size, 0.66 * size; top, bot = [], []
        for i in range(0, int((x1 - x0) / 6) + 1):
            x = x0 + i * 6; tilt = -0.02 * (x - (x0 + x1) / 2); r = 1 if 0 < i < (x1 - x0) / 6 else 0.55
            top.append((x * SS, (xh + 0.04 * size + tilt - h / 2 * r + rng.uniform(-1, 1) * 0.025 * size) * SS)); bot.append((x * SS, (xh + 0.04 * size + tilt + h / 2 * r + rng.uniform(-1, 1) * 0.025 * size) * SS))
        ImageDraw.Draw(mask).polygon(top + bot[::-1], fill=255)
    elif kind == "marker_circle":                                              # a loop that goes round a bit more than once
        cx, cy, rx, ry = ox + tw / 2, base - 0.28 * size, tw / 2 + 0.42 * size, 0.76 * size; a0 = -2.2; n = 70
        pts = [(cx + rx * (1 + 0.07 * u) * math.cos(a0 + (2 * math.pi + 0.7) * u) + rng.uniform(-1, 1) * 0.01 * size,
                cy + ry * (1 + 0.07 * u) * math.sin(a0 + (2 * math.pi + 0.7) * u) + rng.uniform(-1, 1) * 0.01 * size) for u in [i / n for i in range(n + 1)]]
        _stroke(mask, pts, 0.07 * size, SS)
    elif kind == "marker_box":                                                 # four quick strokes, the corners cross
        l, r, t, b = ox - 0.30 * size, ox + tw + 0.30 * size, base - 0.82 * size, base + 0.30 * size; o = 0.08 * size
        for (x0, y0, x1, y1) in ((l - o, t + 0.02 * size, r + o, t - 0.01 * size), (r - 0.02 * size, t - o, r + 0.01 * size, b + o),
                                 (r + o, b, l - o, b + 0.02 * size), (l + 0.01 * size, b + o, l - 0.02 * size, t - o)):
            _stroke(mask, _wob(rng, x0, y0, x1, y1, 0.02 * size, 16), 0.062 * size, SS)
    ink = Image.new("RGBA", (wid, hgt), ACC[:3] + (255,)); ink.putalpha(mask.resize((wid, hgt), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.7)))
    dark = kind == "marker_swipe"                                              # on the wide stroke the word is dark; otherwise white with the soft shadow
    word = Image.new("RGBA", (wid, hgt), (0, 0, 0, 0)); ImageDraw.Draw(word).text((ox, oy), text, font=font, fill=(24, 22, 18, 255) if dark else TXT)
    out = Image.new("RGBA", (wid, hgt), (0, 0, 0, 0))
    if not dark:
        sh = Image.new("RGBA", out.size, (0, 0, 0, 0)); sh.putalpha(word.split()[3].point(lambda v: int(v * CS["shadow_opacity"]))); out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(CS["shadow_blur"])), (0, 5))
    out.alpha_composite(ink); out.alpha_composite(word)
    _PT[0] = pt
    return out, asc
def highlight(text, size):
    """the accent as a marker box: a rounded box in the accent colour behind the word, the word in a dark ink"""
    font = ImageFont.truetype(FONT["ExtraBold"], size); asc, desc = font.getmetrics()
    wid = int(font.getlength(text)) + 80 + int(size * 0.5); hgt = asc + desc + 60
    g = Image.new("L", (wid, hgt), 0); ImageDraw.Draw(g).text((40 + int(size * 0.25), 30), text, font=font, fill=255)
    a = np.array(g); ys, xs = np.where(a > 100)
    pad_x, pad_y = int(size * 0.22), int(size * 0.14); x0, x1 = xs.min() - pad_x, xs.max() + pad_x; y0, y1 = 30 + int(asc * 0.18) - pad_y, 30 + asc + pad_y
    out = Image.new("RGBA", (wid, hgt), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 6, x1, y1 + 6), int(size * 0.2), fill=(0, 0, 0, 100))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    box = Image.new("RGBA", out.size, (0, 0, 0, 0)); ImageDraw.Draw(box).rounded_rectangle((x0, y0, x1, y1), int(size * 0.2), fill=ACC); out.alpha_composite(box)
    ink = Image.new("RGBA", out.size, tuple(CS.get("highlight_ink", [20, 18, 16])) + (255,)); ink.putalpha(g); out.alpha_composite(ink)
    return out, asc
ROOM = {"highlight": 0.14, "marker_swipe": 0.08, "marker_box": 0.22, "marker_circle": 0.5}      # a phrase line: air on both sides of a boxed or circled word (x size)
def line_marked(text, size):
    """a phrase line whose accent words carry the highlight or the hand-drawn marker, on the same baseline as the rest of the line"""
    bold = ImageFont.truetype(FONT["Bold"], size); asc, desc = bold.getmetrics(); x = 40.0; plain, marked = [], []; room = ROOM.get(AS, 0) * size
    toks = text.split(" ")
    for j, tk in enumerate(toks):
        word = re.sub(r"[.,?!:;…”\"]+$", "", tk); tail = tk[len(word):] + (" " if j < len(toks) - 1 else "")
        if word and word.lower() in ACCENT_ANY:
            im, a = highlight(word, size) if HL else marker(word, size, MK); pt = _PT[0] if MK else 0
            ox = 40 + int(size * (0.25 if HL else 0.55 if MK in ("marker_circle", "marker_box") else 0.22)); x += room if j else 0
            marked.append((im, x - ox, a + 30 + pt)); x += ImageFont.truetype(FONT["ExtraBold"], size).getlength(word) + room; tk = tail
        else: tk = word + tail
        plain.append((tk, x)); x += bold.getlength(tk)
    up = max([30] + [b - asc for _, _, b in marked]); left = max([0] + [-px for _, px, _ in marked]); base = up + asc      # room for a loop that goes above or beside the line
    wid = int(max([x + 40] + [px + im.size[0] for im, px, _ in marked]) + left); hgt = int(max([base + desc + 30] + [base - b + im.size[1] for im, _, b in marked]))
    img = Image.new("RGBA", (wid, hgt), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    for t, px in plain: d.text((px + left, up), t, font=bold, fill=TXT)
    alpha = img.split()[3]; sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sh.putalpha(alpha.point(lambda v: int(v * CS["shadow_opacity"])))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0)); out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(CS["shadow_blur"])), (0, 5))
    edge = Image.new("RGBA", img.size, (0, 0, 0, 0)); edge.putalpha(alpha.filter(ImageFilter.MaxFilter(5)).point(lambda v: int(v * 0.8)))
    out.alpha_composite(edge.filter(ImageFilter.GaussianBlur(2.2)), (0, 1))
    for im, px, b in marked:                                  # the box or the stroke first, the plain words on top of its edges
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); lay.paste(im, (int(px + left), int(base - b))); out.alpha_composite(lay)
    out.alpha_composite(img); _PT[0] = int(up - 30); return out, asc
ROUND, WEAR = float(CS.get("accent_round", 0) or 0), float(CS.get("accent_wear", 0) or 0)      # the accent words as printed ink (ink.py)
def render_line(text, size, dark=False):
    """a phrase line: regular words in the caption font, accent words (project.yaml accents) in the accent font and colour, or with the marker of accent_style"""
    if (HL or MK) and not dark and any(re.sub(r"[.,?!:;…”\"]+$", "", w).lower() in ACCENT_ANY for w in text.split(" ")): return line_marked(text, size)
    toks = text.split(" "); segs = []
    for j, tk in enumerate(toks):
        a = re.sub(r"[.,?!:;…]+$", "", tk).lower() in ACCENT_ANY
        segs.append((tk + (" " if j < len(toks) - 1 else ""), "ExtraBold" if a else "Bold", (24, 22, 20, 255) if dark else ACC if a else TXT))
    fonts = {k: ImageFont.truetype(FONT[k], size) for k in ("Bold", "ExtraBold")}
    wid = int(sum(fonts[wt].getlength(t) for t, wt, _ in segs)) + 80
    asc, desc = fonts["Bold"].getmetrics(); hgt = asc + desc + 60
    img = Image.new("RGBA", (wid, hgt), (0, 0, 0, 0)); d = ImageDraw.Draw(img); x = 40
    for t, wt, colr in segs:
        if wt == "ExtraBold" and (ROUND or WEAR):
            import ink; img.alpha_composite(ink.word(img.size, (x, 30), t, FONT[wt], size, colr, ROUND * size / 96, 0 if dark else WEAR))
        else: d.text((x, 30), t, font=fonts[wt], fill=colr)
        x += fonts[wt].getlength(t)
    alpha = img.split()[3]
    if dark: return img, asc
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sh.putalpha(alpha.point(lambda v: int(v * CS["shadow_opacity"]))); sh = sh.filter(ImageFilter.GaussianBlur(CS["shadow_blur"]))
    base = Image.new("RGBA", img.size, (0, 0, 0, 0)); base.alpha_composite(sh, (0, 5))
    edge = Image.new("RGBA", img.size, (0, 0, 0, 0)); edge.putalpha(alpha.filter(ImageFilter.MaxFilter(5)).point(lambda v: int(v * 0.8)))
    base.alpha_composite(edge.filter(ImageFilter.GaussianBlur(2.2)), (0, 1)); base.alpha_composite(img)
    return base, asc
os.makedirs("cap", exist_ok=True)
MAXW = CS["max_width"]
for k, c in enumerate(chunks):
    big = c["acc"] == "big"; yel = c["acc"] == "y"; size = CS["big_size"] if big else CS["size"]; _PT[0] = 0
    while True:
        if c["acc"] == "key": im, asc = key_word(c["text"], size, (24, 22, 20, 255) if c.get("ink") == "dark" else TXT)
        elif PHRASE: im, asc = render_line(c["text"], size, c.get("ink") == "dark")
        elif big: im, asc = render(c["text"].upper(), size, "ExtraBold", ACC, 0.0)
        elif c.get("ink") == "dark": im, asc = render(c["text"], size, "Bold", (24, 22, 20, 255), shadow=False)   # on the white B-roll
        elif yel and HL:
            im, asc = highlight(c["text"], size)
        elif yel and MK:
            im, asc = marker(c["text"], size, MK)
        else: im, asc = render(c["text"], size, "ExtraBold" if yel or c["acc"] == "it" else "Bold", ACC if yel else TXT)
        if im.size[0] <= MAXW or size <= CS["min_size"]: break
        size -= 4
    low = c["layout"] == "cam" and c["run"] not in TOP_RUNS
    if big: cy = 1195 if low else 300; c["layer"] = "front"
    else: cy = 1205 if low else 288; c["layer"] = "front"
    c["size"] = size; wid, hgt = im.size; c["base"] = int(30 + _PT[0] + asc)      # where its line stands inside the image
    c["x"] = int(config.CX - wid / 2); c["y"] = int(cy - 30 - _PT[0] - asc * 0.62)
    rows = np.where(np.array(im.split()[3]) > 40)[0]
    c["g0"], c["g1"] = int(rows[0]), int(rows[-1])            # glyph rows inside the png (accents and commas included)
    if c["acc"] == "key": _al = np.array(ImageFont.truetype(FONT["ExtraBold"], int(size * float(CS.get("key_scale", 1.9)))).getbbox("H")); c["cap"] = [int(30 + _al[1]), int(30 + _al[3])]      # its capital height: the line it stands on
    if PHRASE and not config.PORTRAIT: c["y"] = int(config.H - CS["bottom_margin"] - asc - 30 - _PT[0])   # 16:9 subtitle: baseline bottom_margin above the frame bottom
    c["png"] = f"cap/{k:03d}.png"; im.save(c["png"])
# Hair rule (fear): the top captions stay clear of the top of the head. Hair top per frame ~ face box top - 0.29 x box
# height (measured on this footage), through the zoom; per shot the glyph bottom goes >= 12 px above the 3rd-percentile hair
# top, moving the caption up (never above glyph top 236, the Reels header zone); one shift per shot, so nothing jitters.
from timeline import zoom as _zoom
_F = json.load(open("faces.json")); _R = {r["id"]: r for r in RUNS}
def _hair(rid):
    r = _R[rid]; v = []
    for i, b in enumerate(_F[rid]):
        y = b[1] - 0.29 * b[3]; v.append(config.CY + (y - config.CY) * _zoom(r["f0"] + i))
    return float(np.percentile(v, 3))
_HAIR = {rid: _hair(rid) for rid in _R}
for rid in _R:                               # one shift for every caption of the shot (no jumps between chunks)
    cs = [c for c in chunks if c["run"] == rid and rid in TOP_RUNS]
    if not cs: continue
    up = max(0, max(c["y"] + c["g1"] for c in cs) - (_HAIR[rid] - 12))
    up = int(min(up, min(c["y"] + c["g0"] for c in cs) - 236))
    for c in cs:
        if up > 0: c["y"] -= up; c["up"] = up
# Full-cam captions never touch the chin (user, 20 Oct): chin per frame = max(face box bottom + 12, mouth + 0.55 x
# eye-to-mouth) (calibrated on videocontent 0:04,90 / BOMBIȚĂ and on close leans in urmeaza), glyph top >= chin + 26 px; the
# shift is the max over the chunk and its neighbours in the same run (no jitter), in 10 px steps; glyph bottom stays <= 1350
# (clear of the Instagram caption text). If it still can't clear the chin (a deep nod), the caption moves sideways next to
# the chin instead, inside x 130-860 (clear of the action buttons).
FACES = json.load(open("faces.json")); RUN = {r["id"]: r for r in RUNS}
from timeline import shift as _shift
def zb(rid, i):
    """face box + landmarks of run frame i, mapped through the footage zoom (scale about the frame centre)"""
    b = list(FACES[rid][i]); z = zoom(RUN[rid]["f0"] + i)
    if abs(z - 1) > 1e-6:
        for j in range(0, 14, 2): b[j] = config.CX + z * (b[j] - config.CX); b[j + 1] = config.CY + z * (b[j + 1] - config.CY)
        b[2] = z * FACES[rid][i][2]; b[3] = z * FACES[rid][i][3]
        b[0] = config.CX + z * (FACES[rid][i][0] - config.CX); b[1] = config.CY + z * (FACES[rid][i][1] - config.CY)
    sh = _shift(RUN[rid]["f0"] + i)                      # the screenshot layout moves his picture down
    if sh:
        for j in (1, 5, 7, 9, 11, 13): b[j] += sh
    return b
def chin(rid, i):
    b = zb(rid, i); x, y, w, h = b[:4]; eye = (b[5] + b[7]) / 2; mouth = (b[11] + b[13]) / 2
    return max(y + h + 12, mouth + 0.55 * (mouth - eye))
# User 4 Nov: «Captions-urile le-ai tot mutat de jos în sus. Pune-le la aprox. o palmă sub bărbie»: ONE fixed height for the whole
# video (no per-chunk jumps): glyph top = median chin + a palm (~0.47 x the median face height), glyph bottom kept <= 1350.
_ch = [chin(rid, i) for rid in RUN for i in range(RUN[rid]["f1"] - RUN[rid]["f0"])] if config.PORTRAIT else [0]
_fh = [b[3] for rid in FACES for b in FACES[rid]]
if config.PORTRAIT:
    Y_FIX = int(min(np.median(_ch) + CS["below_chin_faces"] * np.median(_fh), CS["lowest_top"]))
    _ref = float(np.median([c["y"] + c["g0"] for c in chunks if c["acc"] != "big"]))
    for c in chunks:
        c["dy"] = int(round(Y_FIX - _ref)); c["y"] += c["dy"]
    for c in chunks:                                       # the large word stands on the same line: its middle a little lower, its top never above it
        if c["acc"] == "key": c["y"] = int(min(Y_FIX - 0.10 * CS["size"], 1350 - c["cap"][1]) - c["cap"][0]); c["y"] = max(c["y"], Y_FIX - c["g0"] - int(0.12 * CS["size"]))
    print("captions: one fixed line, glyph top", Y_FIX, "(median chin", int(np.median(_ch)), ")")
    for c in chunks:                                       # the picture moved down (background layout): the line moves with the chin
        sh = max(_shift(k) for k in range(c["f0"], max(c["f0"] + 1, c["f1"])))
        if sh: c["y"] += int(min(sh, config.H - 250 - (c["y"] + c["g1"])))
    for w in _WIN.get("bg", []):                           # the looks (engine/looks): clear of the chin by a finger, one line for the whole moment
        cs = [c for c in chunks if str(w["bg"]).startswith("look:") and w["mode"] != "full" and f(w["t0"]) <= (c["f0"] + c["f1"]) // 2 < f(w["t1"])]
        if cs:
            low = max(c["y"] for c in cs); ch = np.percentile([chin(r["id"], k - r["f0"]) for r in RUNS for k in range(max(r["f0"], f(w["t0"])), min(r["f1"], f(w["t1"])), 3)], 92)
            for c in cs: c["y"] = int(max(low, min(ch + 26 - c["g0"], config.H - 250 - c["g1"])))
else: print("captions: subtitle lines, baseline", config.H - CS["bottom_margin"])
for w in _WIN.get("bg", []):                                # half a screen of B-roll (X.half): the line stands on the B-roll, just above the head
    if not w.get("caption_base"): continue
    a, b = f(w["t0"]), f(w["t1"])
    for c in chunks:
        if a <= (c["f0"] + c["f1"]) // 2 < b: c["f0"], c["f1"], c["y"] = max(c["f0"], a), min(c["f1"], b), int(w["caption_base"] - c["base"])
        elif c["f0"] < a < c["f1"]: c["f1"] = a              # never a frame of it over the other layout
        elif c["f0"] < b < c["f1"]: c["f0"] = b
burned = chunks
if config.S("captions.hide_repeated", False):               # not said twice: what is drawn above isn't captioned (the .srt keeps it); in lines broken by meaning only whole sentences go, so none loses its middle
    shown = onscreen.load()
    burned = [c for c in chunks if not c.get("whole", True) or not onscreen.repeated(c["text"], c["f0"] / FPS, c["f1"] / FPS, shown)]
    print("captions repeating the text on screen, not burned in:", len(chunks) - len(burned))
if _WIN.get("nocap"):                                       # the looks' own big words stand where the captions would (looks.kinetic)
    burned = [c for c in burned if not any(a - 0.05 <= (c["f0"] + min(c["f1"], c["f0"] + 12)) / 2 / FPS < b for a, b in _WIN["nocap"])]
if config.PORTRAIT and (_WIN.get("bg") or _WIN.get("push")):   # words never touch the chin, also when the picture is moved down
    _bad = [c for c in burned if not any((w["mode"] == "full" or w.get("caption_base")) and f(w["t0"]) <= c["f0"] < f(w["t1"]) for w in _WIN.get("bg", []))
            and any(c["y"] + c["g0"] < chin(r["id"], k - r["f0"]) - 12 for r in RUNS for k in range(max(r["f0"], c["f0"]), min(r["f1"], c["f1"]), 4))]
    _lk = [w for w in _WIN.get("bg", []) if str(w.get("bg", "")).startswith("look:")] + [w if isinstance(w, dict) else dict(t0=w[0], t1=w[1]) for w in _WIN.get("push", [])]
    for c in list(_bad):                                    # a caption that begins or ends while the picture moves for a look: that one goes a little lower
        if not any(f(w["t0"]) - 12 < c["f1"] and c["f0"] < f(w["t1"]) + 12 for w in _lk): continue
        y = int(max(chin(r["id"], k - r["f0"]) for r in RUNS for k in range(max(r["f0"], c["f0"]), min(r["f1"], c["f1"])))) + 14 - c["g0"]
        if y + c["g1"] <= config.H - 250: c["y"] = y; _bad.remove(c)
    if _bad: print(f"CHIN CHECK: {len(_bad)} caption(s) touch the chin while the picture is moved down ({_bad[0]['f0'] / FPS:.1f} s): a smaller drop, or keep the picture where it is", flush=True)
def _once(cs, parts=False):                                              # a caption that goes on in the other ink is one caption (.srt, reading time)
    out = []
    for c in cs:
        if c.get("cont") and out: out[-1]["f1"] = c["f1"]
        elif parts and c.get("part") and out: out[-1]["f1"] = c["f1"]; out[-1]["text"] += " " + c["text"]      # the .srt keeps the phrase whole
        else: out.append(dict(c))
    return out
legible.captions(_once(burned), FPS)
json.dump(burned, open("captions.json", "w"), ensure_ascii=False, indent=1)
def ts(fr):
    t = fr / FPS; return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(round((t % 1) * 1000)):03d}"
os.makedirs(config.OUT, exist_ok=True)
_said = _once(chunks, True)
open(os.path.join(config.OUT, f"{config.NAME}.srt"), "w").write("\n".join(f"{i}\n{ts(c['f0'])} --> {ts(c['f1'])}\n{c['text']}\n" for i, c in enumerate(_said, 1)))
for c in chunks: print(f"{c['f0']:4d}-{c['f1']:4d} {c['run']:3s} {c['acc'] or '':3s} {c['text']:28s} y{c['y'] + c['g0']}-{c['y'] + c['g1']} {'up ' + str(c['up']) if c.get('up') else ''}")
print(len(chunks), "chunks;", sum(1 for c in chunks if c["acc"]), "accents")
