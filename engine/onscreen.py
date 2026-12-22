"""Words drawn on screen (doodle text) and the captions that would only say them again. Style key `captions.hide_repeated`
(off by default): a caption whose words are all written above at that moment is not burned in. The .srt keeps every word.
layers.render saves onscreen.json; captions.py reads it."""
import json, os, re, unicodedata

FILE = "onscreen.json"
EXTRA = []          # the words of the looks (engine/looks), added by kit.act


def words(text):
    t = unicodedata.normalize("NFD", str(text).lower())
    return re.findall(r"[a-z0-9]+", "".join(c for c in t if not unicodedata.combining(c)))


def same(a, b):
    """the same word, allowing another ending (blocajele / blocajul); short words must match exactly"""
    if a == b: return True
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]: n += 1
    return n >= max(4, min(len(a), len(b)) - 2)


def repeated(text, t0, t1, shown, lead=0.6):
    """True when every word of the caption that carries meaning (3+ letters, or a number) is on screen during t0..t1.
    shown = [{t0, t1, text}]; `lead`: a text drawn this soon after the caption still counts (it is drawn on the word)."""
    content = [w for w in words(text) if len(w) > 2 or w.isdigit()]
    if not content: return False
    up = [w for s in shown if s["t0"] - lead < t1 and s["t1"] > t0 for w in words(s["text"])]
    return all(any(same(w, u) for u in up) for w in content)


def save(scenes, path=FILE):
    out = [dict(t0=round(float(s["t0"]), 3), t1=round(float(sc["t_out"]), 3), text=s["txt"])
           for sc in scenes for s in sc["strokes"] if s["kind"] == "text"] + EXTRA
    with open(path, "w", encoding="utf-8") as fh: json.dump(out, fh, ensure_ascii=False, indent=0)


def load(path=FILE):
    if not os.path.exists(path): return []
    with open(path, encoding="utf-8") as fh: return json.load(fh)
