"""The creator's files come before the page (engine/onboard/materials.py): one thing asked at a time, the page closed until everything is
in, nothing asked twice. Run: .venv/bin/python setup/test_materials.py"""
import contextlib, io, json, os, shutil, subprocess, sys, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(R, "engine", "onboard"), os.path.join(R, "engine")]
import materials as MA, server as SV, taste as TS
from PIL import Image
T = tempfile.mkdtemp(); P = os.path.join(T, "ana"); D = os.path.join(T, "files"); shutil.copytree(os.path.join(R, "profiles", "_template"), P)


def ask(**k):
    b = io.StringIO()
    with contextlib.redirect_stdout(b): code = MA.cli(P, open_folder=False, background=False, **k)
    return code, b.getvalue()


def page():
    b = io.StringIO()
    with contextlib.redirect_stdout(b): code = SV.main(P, None, False)
    return code, b.getvalue()


MA.make(P, "ro", D); assert os.path.isdir(os.path.join(D, "1 Clipul tău")) and os.path.isdir(os.path.join(D, "Videoclipuri gata"))
code, out = ask(lang="en"); assert code == 3 and "ASK FOR ONE THING ONLY" in out and "clip (0 of 1)" in out and out.count("SAY:") == 1, out
assert os.path.isdir(os.path.join(D, "1 Your clip")) and not os.path.exists(os.path.join(D, "1 Clipul tău"))
code, out = page(); assert code == 2 and "./fyem materials" in out, out
try: ask(done="clip"); raise AssertionError("the clip was skipped")
except SystemExit as e: assert "can't be skipped" in str(e)


def video(name, s): subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=gray:s=108x192:d={s}:r=5", os.path.join(D, "1 Your clip", name)], check=True)
video("short.mp4", 3); code, out = ask(); assert "only 3 s long" in out and "clip (0 of 1)" in out, out
video("me talking.mp4", 24); open(os.path.join(D, "1 Your clip", "notes.xyz"), "w").close()
code, out = ask(yes=True); assert code == 3 and not MA.agreed(P), out      # a yes before everything is in counts for nothing
code, out = ask(); assert code == 3 and "screenshot (0 of 5)" in out and "notes.xyz" in out and "1 of 3 done" in out, out
for k in range(5): Image.new("RGB", (60, 90), (40 * k, 50, 90)).save(os.path.join(D, "2 Videos you like", f"s{k}.png"))
code, out = ask(); assert code == 3 and "brand (0 of 1)" in out and "--set accent=" in out, out
code, out = ask(done="brand", said=["accent=E8A15A", "name=Ana Pop"]); assert code == 4 and "EVERYTHING IS IN" in out and "May I start?" in out and "Your original clip stays untouched" in out and MA.ready(P) and not MA.agreed(P), out
import strategy as STG                                   # nothing is studied or drawn before they said yes
b = io.StringIO()
with contextlib.redirect_stdout(b): assert STG.cli(P) == 3
assert "NOTHING IS DRAWN YET" in b.getvalue() and not MA.agreed(P)
code, out = ask(yes=True); assert code == 0 and "./fyem strategy" in out and "SAY" not in out and MA.agreed(P), out
code, out = ask(); assert code == 0 and "SAY" not in out, out      # asked once
assert not TS.files_missing(P) and {it["kind"] for it in TS.index(P, False)["items"]} == {"clip", "screenshot"} and len(MA.ITEMS) == 3
for bad in ("accent=red", "speaks=xx", "nope=1", "name="):
    try: ask(said=[bad]); raise AssertionError(bad)
    except SystemExit: pass
a = TS.answers_of(P); assert a["A1"] == "en" and a["A3"]["files"] == ["me talking.mp4"] and a["A5"] == {"color_accent": "#e8a15a", "name": "Ana Pop"} and "A4" not in a and not MA.answers(P, a), a
# the page waits for what the assistant writes; what the clip says (format, language) is filled in, what the creator chose stays
code, out = page(); assert code == 2 and "./fyem strategy" in out, out
d = TS.prep_dir(P, "me talking.mp4"); os.makedirs(d); json.dump({"fmt": "9:16", "language": "ro"}, open(os.path.join(d, "prep.json"), "w"))
assert MA.answers(P, a) and a["A2"] == "9:16" and a["A5"]["language"] == "ro"; a["A5"]["language"] = "both"; a["A2"] = "both"; assert not MA.answers(P, a) and a["A5"]["language"] == "both"
assert MA.unprepared(P) == ["me talking.mp4"]; os.makedirs(os.path.join(d, "full")); open(os.path.join(d, "full", "window.json"), "w").close(); assert not MA.unprepared(P) and not MA.prepare_in_background(P)
# a long clip: only its first part is prepared, and the original stays as it is
import previews as PV
assert PV._first_part(os.path.join(P, "test", "me talking.mp4"), d) == os.path.join(P, "test", "me talking.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=gray:s=108x192:d=120:r=5", os.path.join(D, "long.mp4")], check=True)
cut = PV._first_part(os.path.join(D, "long.mp4"), d); assert 80 < MA.seconds(cut) < 95 and MA.seconds(os.path.join(D, "long.mp4")) > 119, cut
# a profile that already started keeps its page; a video from their folder is finished in their folder
Q = os.path.join(T, "old"); os.makedirs(Q); json.dump({"answers": {"A1": "ro"}}, open(os.path.join(Q, "onboarding.json"), "w")); assert MA.state(Q) is None and not MA.answers(Q, {})
assert MA.finished_dir(os.path.join(D, "Raw videos", "a.mov")) == os.path.join(D, "Finished videos") and MA.finished_dir(os.path.join(T, "x.mov")) is None
desk = os.path.join(T, "Desktop"); os.makedirs(desk)
if os.name != "nt":
    assert MA.shortcut(D, desktop=desk) == MA.shortcut(D, desktop=desk) == os.path.join(desk, "Framing You")
    os.remove(os.path.join(desk, "Framing You")); os.makedirs(os.path.join(desk, "Framing You")); assert MA.shortcut(D, desktop=desk) is None      # theirs is never replaced
shutil.rmtree(T); print("materials OK")
