"""Lost Romanian diacritics (engine/asr.py): when they are missed, and what is put back. No model runs. Run: .venv/bin/python setup/test_asr.py"""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine"))
import numpy as np, soundfile as sf
import asr as A

for text, lang, want in (("Am facut recordul pe saptamana. Si a fost ok.", "ro", True), ("Și a fost ok, si gata.", "ro", False), ("La mare e bine.", "ro", False),
                         ("Si, in the end", "en", False), ("sa vedem ca merge", "ro", False), ("ma duc intr-un parc", "ro", True)):
    assert A.lost_diacritics(text, lang) == want, (text, lang)

def seg(seek, t0, text):
    toks = text.split(); return dict(seek=seek, start=t0, end=t0 + 1, text=" " + text, words=[dict(word=" " + w, start=t0 + i * .1, end=t0 + i * .1 + .08) for i, w in enumerate(toks)])
def talk(): return dict(language="ro", segments=[seg(0, 0, "Până aici e bine."), seg(3000, 30, "Si acum, fara graba,"), seg(3000, 32, "stiu ce sa fac.")])
wav = os.path.join(tempfile.mkdtemp(), "a.wav"); sf.write(wav, np.zeros(16000 * 40, np.float32), 16000)
calls = []
def run(x, **kw): calls.append(len(x)); return dict(text=" și acum fără grabă! Știu ce să mai fac")
r = A.restore_diacritics(talk(), wav, run); b = talk()
assert calls == [16000 * 10], calls                                  # only the block that lost them is transcribed again
assert [s["text"] for s in r["segments"]] == [" Până aici e bine.", " Și acum, fără grabă,", " știu ce să fac."], r["segments"]   # the old words, commas and capitals
assert "".join(w["word"] for s in r["segments"] for w in s["words"]) == r["text"]
assert [(w["start"], w["end"]) for s in r["segments"] for w in s["words"]] == [(w["start"], w["end"]) for s in b["segments"] for w in s["words"]]
bad = A.restore_diacritics(talk(), wav, lambda x, **kw: dict(text=" Nu uitați să vă abonați la canal"))
assert "abonați" not in bad["text"] and len(bad["segments"][1]["words"]) == 4      # an invented sentence never gets in
good = dict(language="ro", segments=[seg(0, 0, "Și așa mai departe.")]); assert A.restore_diacritics(good, "missing.wav", None) is good
print("asr OK")
