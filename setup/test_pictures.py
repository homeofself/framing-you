"""What a creator chose about pictures (pictures.py) and the music that never goes quiet (steady.py). Run: .venv/bin/python setup/test_pictures.py"""
import os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "engine")); bad = []
import pictures as P, steady as S


def ok(what, good): print(("ok    " if good else "FAIL  ") + what); bad.extend([] if good else [what])


W = lambda *x: [{"w": w, "s": round(1.0 + 0.4 * i, 2), "e": round(1.3 + 0.4 * i, 2)} for i, w in enumerate(x)]
cuts = [4.0, 9.0, 15.0]
ok("footage that ends before the cut is named, with the cut", P.early([(5.0, 8.2)], cuts) == [(5.0, 8.2, 9.0)])
ok("footage up to the cut is fine, a frame more or less too", P.early([(5.0, 9.0), (10.0, 14.96)], cuts) == [])
ok("one piece right after another is one piece", P.early([(5.0, 7.0), (7.04, 9.0)], cuts) == [])
ok("a film burn of 3 frames is not footage", P.early([(3.0, 3.12)], cuts) == [] and P.short([(3.0, 3.12, "burn")]) == [])
ok("a shot of half a second is too short, a second is enough", [x[2] for x in P.short([(1.0, 1.6, "a"), (2.0, 3.0, "b"), (3.0, 3.98, "c")])] == ["a"])
said = W("Îl", "cheamă", "Ana", "Pop,", "iar", "firma", "Morfo", "plantează.", "Dar", "AI", "și", "AI-ului", "scrie.", "Noi", "spunem", "Ana", "Pop.")
ok("names in the middle of a sentence, once each", P.names(said) == [(1.8, "Ana Pop"), (3.4, "Morfo")])
ok("not the first word of a sentence, not AI, not a title of four words, not German", P.names(W("Salut.", "Bine", "ai", "venit")) == P.names(W("la", "Partea", "Bună", "Din", "Lume", "azi")) == P.names(said, "de") == [])
no = lambda **k: P.check(**{**dict(extras=["until_cut", "names"], footage=[(5.0, 8.2)], shots=[(5.0, 5.6, "norul"), (5.6, 8.2, "marea")], cuts=cuts, words=said, pictures=[(1.6, 2.6)]), **k})
ok("the three lines, for who chose them", len(no()) == 3 and "0.8 s before" in no()[0] and "norul" in no()[1] and "Morfo (3.4 s)" in no()[2] and "Ana" not in no()[2])
ok("nothing for a creator who did not choose them, or was never asked", no(extras=["series", "broll"]) == no(extras=None) == no(extras="") == [])

sr = 8000; t = np.arange(int(40 * sr)) / sr; x = np.stack([np.sin(2 * np.pi * 220 * t) * 0.3] * 2, 1); g = np.ones(len(t))
for a, b in ((0, 1.0), (18.0, 19.2), (25.0, 25.3), (39.0, 40.0)): g[int(a * sr):int(b * sr)] = 0.004
x *= g[:, None]; q = S.holes(x, sr)
ok("the silent beginning, middle and end are found, a breath of 0.3 s is left alone", [(round(a), round(b, 1)) for a, b in q] == [(0, 1.0), (18, 19.2), (39, 40.0)])
p = S.plan(q, 40.0, 60.0)
ok("it begins where the music begins and covers the whole video", p[0][2] == 1.0 and p[0][0] == 0 and p[-1][1] == 60.0 and all(a[1] == b[0] for a, b in zip(p, p[1:])))
ok("it goes on after the hole, and starts again when the track is over", [round(s, 1) for _, _, s in p] == [1.0, 19.2, 1.0, 19.2])
ok("the join is on a picture cut when one is near", S.plan(q, 40.0, 30.0, cuts=[5.0, 16.2])[0][1] == 16.2 and S.plan(q, 40.0, 30.0, cuts=[5.0, 12.0])[0][1] == 17.0)
m = S.lay(x, sr, p, 60 * sr); h = int(0.1 * sr); r = np.sqrt((m[:len(m) // h * h].reshape(-1, h, 2) ** 2).mean((1, 2)))
ok("no silence is left, and no join is louder than the music", len(m) == 60 * sr and (r < 0.1).sum() <= 6 and np.abs(m).max() <= 0.43 and S.holes(m, sr) == [])      # (the breath of 0.3 s is heard twice)
ok("a track without holes stays as it is", np.array_equal(S.lay(x[sr * 2:sr * 17], sr, S.plan([], 15.0, 10.0), 10 * sr), x[sr * 2:sr * 12]))
print("\n" + (f"{len(bad)} FAILED" if bad else "all good")); sys.exit(bool(bad))
