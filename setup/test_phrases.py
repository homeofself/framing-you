"""Caption lines broken by meaning (engine/phrases.py). Run: .venv/bin/python setup/test_phrases.py"""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, "engine"))
import yaml
import phrases as P

GLUE = {l: yaml.safe_load(open(os.path.join(R, "engine", "lang", l + ".yaml"), encoding="utf-8"))["glue"] for l in ("ro", "en")}
assert all(isinstance(w, str) and w == w.lower() for g in GLUE.values() for w in g)          # no / on are words, not booleans

def say(text, step=0.3, pauses=()):
    t, out = 0.0, []
    for i, w in enumerate(text.split()): t += 0.9 if i in pauses else 0; out.append(dict(w=w, s=t, e=t + step - 0.03)); t += step
    return out
def cut(text, lang="ro", max_chars=24, max_words=5, **k):
    w = say(text, **{x: k.pop(x) for x in ("step", "pauses") if x in k}); return [" ".join(x["w"] for x in w[a:b + 1]) for a, b in P.lines(w, max_chars, max_words, glue=GLUE[lang], **k)]

for lang, text in (("ro", "De exemplu, o casă, să te muți într-un apartament nou, o pisică sau un nou job, mai mulți bani."),
                   ("ro", "Lucrul respectiv se apropie de tine sau se îndepărtează? Pentru cei mai mulți dintre noi, lucrul respectiv se îndepărtează."),
                   ("en", "If you want to grow on social media, you have to talk to the person in front of you. Not to the camera.")):
    out = cut(text, lang); print(" | ".join(out))
    assert " ".join(out) == text                                                             # every word once, in order
    assert all(len(x) <= 24 and len(x.split()) <= 5 for x in out)
    assert not [x for x in out if x.split()[-1].lower() in GLUE[lang]], out                    # never ends on a word that leans on the next
    assert not [x for x in out if len(x.split()) == 1], out                                   # no lonely word
assert cut("Bine. Hai să vedem acum", pauses=(1,))[0] == "Bine."                              # a sentence of one word may stand alone
assert cut("unu doi trei patru cinci", pauses=(2,)) == ["unu doi", "trei patru cinci"]        # a pause breaks the line
assert cut("filmezi cu Apple Log 2 mereu bine", max_chars=16, keep={2, 3}) == ["filmezi cu", "Apple Log 2", "mereu bine"] or "Apple Log 2" in " | ".join(cut("filmezi cu Apple Log 2 mereu bine", max_chars=16, keep={2, 3}))
assert cut("supercalifragilisticexpialidocious da", max_chars=10)[0].startswith("super")     # one word longer than the limit still shows
assert max(len(x) for x in cut("unu doi trei patru cinci șase", fits=lambda t: len(t) <= 12)) <= 12
assert P.lines([], 24) == []
w = say("Peste 2 ani. Îl vezi undeva departe de tine."); assert P.sentence(w, 0, 2) and not P.sentence(w, 3, 5) and P.sentence(w, 3, 8)
print("phrases OK")
