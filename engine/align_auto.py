"""CTC forced alignment (torchaudio MMS_FA) of the Whisper transcript (already cut by the creator -> source = output).
Takes = Whisper segments, their boundaries snapped to the quietest 20 ms near the gap between two segments. Display text from
tx_clean.json (+ fixes.json [[old, new], ...] applied per segment); spoken forms for digits / English words below.
Writes words_src.json (take L<i>, w, s, e, c) in the format make_edl.py reads."""
import json, re, unicodedata, numpy as np, soundfile as sf, torch, torchaudio
import config
from roughcut import say_number
SPOKEN = config.SPOKEN   # spoken forms: engine/lang/<language>.yaml + project.yaml `spoken`
def key(w): return re.sub(r"[.,;:?!\"]+$", "", w.lower()).strip()
def spoken(w):
    k = key(w); return SPOKEN.get(k, k)
fixes = config.FIXES   # project.yaml `fixes`: [[heard, right], ...] applied per segment
tx = json.load(open("tx_clean.json"))
segs = []
for s in tx["segments"]:
    t = s["text"].strip()
    for a, b in fixes: t = t.replace(a, b)
    segs.append((s["start"], s["end"], t))
y, sr = sf.read("clean16.wav", dtype="float32"); dur = len(y) / sr
n = int(0.02 * sr); R = np.array([np.sqrt(np.mean(y[i:i + n] ** 2)) for i in range(0, len(y) - n, n)])
def snap(t):
    lo, hi = int(max(0, t - 0.25) / 0.02), int(min(dur, t + 0.25) / 0.02)
    return round((lo + int(np.argmin(R[lo:hi])) + 0.5) * 0.02, 3)
bounds = [0.0] + [snap((segs[i][1] + segs[i + 1][0]) / 2) for i in range(len(segs) - 1)] + [round(dur, 3)]
B = torchaudio.pipelines.MMS_FA; model = B.get_model(with_star=False).eval(); labels = B.get_labels(star=None); d = {c: i for i, c in enumerate(labels)}
def roman(w):
    w = unicodedata.normalize("NFD", w.lower().replace("-", " ")); return "".join(c for c in w if c in d)
def letters(w):
    """what the aligner hears for a word; a number in digits with no spoken form is read out ("23.08" -> "douazeci si trei zero opt")"""
    r = roman(spoken(w))
    if not r and re.search(r"\d", w): r = roman(say_number(key(w), config.LANG.get("code", "ro")))
    return r
out = []
for i, (s, e, text) in enumerate(segs):
    t0, t1 = bounds[i], bounds[i + 1]; words = text.split()
    a, b = int(t0 * sr), int(t1 * sr)
    with torch.inference_mode(): em, _ = model(torch.from_numpy(y[a:b])[None])
    em = torch.log_softmax(em, -1); toks, owner = [], []
    for j, w in enumerate(words):
        for c in letters(w): toks.append(d[c]); owner.append(j)
    spans = []
    if toks:
        ali, sc = torchaudio.functional.forced_align(em, torch.tensor([toks], dtype=torch.int32), blank=0)
        spans = torchaudio.functional.merge_tokens(ali[0], sc[0].exp())
    ratio = (b - a) / sr / em.shape[1]
    for j, w in enumerate(words):
        ss = [sp for sp, o in zip(spans, owner) if o == j]
        if not ss:                                   # nothing to pronounce (a symbol on its own): where the last word ended
            prev = out[-1]["e"] if out else round(t0, 3)
            out.append(dict(take=f"L{i + 1}", w=w, s=prev, e=prev, c=0.0)); continue
        out.append(dict(take=f"L{i + 1}", w=w, s=round(t0 + ss[0].start * ratio, 3), e=round(t0 + ss[-1].end * ratio, 3), c=round(float(np.mean([x.score for x in ss])), 2)))
    print(f"L{i + 1} {t0:.2f}-{t1:.2f}", " ".join(f'{o["w"]}@{o["s"]:.2f}' for o in out if o["take"] == f"L{i + 1}")[:200])
json.dump(out, open("words_src.json", "w"), ensure_ascii=False, indent=0)
print("low confidence:", [(o["w"], o["s"], o["c"]) for o in out if o["c"] < 0.3])
