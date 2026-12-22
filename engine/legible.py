"""Can people read the text on screen? Looks at every text the graphics draw (doodles, titles) and at the captions, and prints one
"TEXT CHECK:" line per kind of problem: too small, gone too soon, or under the app's own buttons and headers. It changes nothing: the
assistant fixes edit.py (or the style) and runs `--from graphics` again. Limits: style `legibility.*`, for a 1080 px wide frame.
layers.render calls graphics(), captions.py calls captions(); cli.py shows the lines after those steps."""
import json, re
import config

NOTES = []            # texts that are not doodles (X.title): note() adds them while edit.py runs


def note(text, size, t0, t1, box=None): NOTES.append(dict(text=text, size=size, t0=t0, t1=t1, box=box))


def need(text):
    """seconds a short text must stay complete on screen to be read once"""
    return max(config.S("legibility.min_time"), 0.4 + 0.25 * len(re.findall(r"\w+", text)))


def find(texts, W, H):
    """texts = [{text, size, t0 (complete), t1 (gone), box or None}] -> {problem: [text, ...]} for a W x H frame"""
    k = 1.0 if H > W else 0.75; L = config.S("legibility"); out = {}
    top, side = (L["top"], L["side"]) if H > W else (0.05 * H, 0.05 * W)
    for x in texts:
        if x["size"] < L["min_text"] * k: out.setdefault("small", []).append(x)
        if x["t1"] - x["t0"] < need(x["text"]) - 0.04: out.setdefault("fast", []).append(x)
        if x.get("box"):
            x0, y0, x1, y1 = x["box"]
            under = H > W and x1 > L["buttons"][0] and y1 > L["buttons"][1] and y0 < L["buttons"][2]
            if y0 < top or x0 < side or x1 > W - side or under: out.setdefault("hidden", []).append(x)
    return out


def _say(kind, xs):
    names = ", ".join(f"«{x['text']}» {x['t0']:.1f} s" + (f" ({x['size']} px)" if kind == "small" else f" ({x['t1'] - x['t0']:.1f} s)" if kind == "fast" else "") for x in xs[:6]) + (f" and {len(xs) - 6} more" if len(xs) > 6 else "")
    fix = {"small": f"too small for a phone (under {config.S('legibility.min_text')} px): fewer words, bigger",
           "fast": "gone before it can be read: start it earlier or keep it longer",
           "hidden": "under the app's header or buttons, or too close to the edge: move it; no room above the head = X.background, or the graphic below the chin"}[kind]
    print(f"TEXT CHECK: {len(xs)} text(s) {fix}: {names}", flush=True)


def scene_texts(scenes, font):
    """the texts of gx.SC (icons' own letters left out), with the box of the letters; font(size, italic) = gx._font"""
    out = []
    for sc in scenes:
        for s in sc["strokes"]:
            if s["kind"] != "text" or s.get("icon"): continue
            f = font(s["size"], s["italic"]); w = f.getlength(s["txt"]); x, y = s["at"]; x0 = x - w / 2 if s["align"] == "c" else x
            a, b = f.getbbox(s["txt"])[1::2]; mid = sum(f.getmetrics()) / 2
            out.append(dict(text=s["txt"], size=s["size"], t0=s["t0"] + s["d"], t1=sc["t_out"], box=(x0, y + a - mid, x0 + w, y + b - mid)))
    return out


def graphics(scenes, font):
    texts = scene_texts(scenes, font) + NOTES; bad = find(texts, config.W, config.H)
    for k, xs in bad.items(): _say(k, xs)
    if texts and not bad: print("TEXT CHECK: every text can be read", flush=True)
    with open("text_check.json", "w", encoding="utf-8") as fh: json.dump(bad, fh, ensure_ascii=False, indent=0)
    return bad


def captions(chunks, fps):
    """one line when many captions flash by (one or two words at a time, for a fast speaker)"""
    d = [(c["f1"] - c["f0"]) / fps for c in chunks]; quick = sum(x < config.S("legibility.min_caption") for x in d)
    if d and quick > 0.1 * len(d):
        print(f"TEXT CHECK: {quick} of {len(d)} captions stay up less than {config.S('legibility.min_caption')} s: hard to read. Longer lines: captions "
              "{mode: phrase, break_by: meaning, max_chars: 24, max_words: 5}", flush=True)
    return quick
