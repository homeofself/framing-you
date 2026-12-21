"""captions.hide_repeated: which captions only repeat the text drawn above. Run: .venv/bin/python setup/test_onscreen.py"""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine"))
import onscreen as O

shown = [dict(t0=0.5, t1=3.5, text="blocajul"), dict(t0=0.9, t1=3.5, text="manifestării"), dict(t0=7.0, t1=12.0, text="casă"),
         dict(t0=46.0, t1=52.0, text="peste 2 ani"), dict(t0=66.0, t1=67.0, text="aici și acum")]
for text, t0, t1, want in (("blocajele", 1.1, 1.6, True), ("manifestării.", 2.5, 3.2, True), ("principale", 1.6, 2.4, False),
                           ("o casă,", 7.4, 7.9, True), ("2 ani", 46.5, 47.0, True), ("și acum", 66.4, 66.9, True),
                           ("o", 7.3, 7.4, False), ("casă", 20.0, 20.5, False), ("acel", 66.2, 66.4, False)):
    got = O.repeated(text, t0, t1, shown)
    assert got == want, f"{text!r} at {t0}: {got}, expected {want}"
p = os.path.join(tempfile.mkdtemp(), O.FILE)
O.save([dict(t_out=4.0, strokes=[dict(kind="text", txt="bani", t0=1.0), dict(kind="line", t0=1.0)])], p)
assert O.load(p) == [dict(t0=1.0, t1=4.0, text="bani")] and O.load(p + ".none") == []
print("onscreen OK")
