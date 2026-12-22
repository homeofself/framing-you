"""The creator's files come before the page (engine/onboard/materials.py): one thing asked at a time, the page closed until everything is
in, nothing asked twice. Run: .venv/bin/python setup/test_materials.py"""
import contextlib, io, json, os, shutil, subprocess, sys, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(R, "engine", "onboard"), os.path.join(R, "engine")]
import materials as MA, server as SV, taste as TS
from PIL import Image
T = tempfile.mkdtemp(); P = os.path.join(T, "ana"); D = os.path.join(T, "files"); shutil.copytree(os.path.join(R, "profiles", "_template"), P)


def ask(**k):
    b = io.StringIO()
    with contextlib.redirect_stdout(b): code = MA.cli(P, open_folder=False, **k)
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
code, out = ask(); assert code == 3 and "caption (0 of 5)" in out and "notes.xyz" in out, out
for i, n in enumerate(("2 Captions you love", "3 Graphics you love", "6 Images you love")):
    for k in range(5): Image.new("RGB", (60, 90), (40 * k, 50 * i, 90)).save(os.path.join(D, n, f"s{k}.png"))
code, out = ask(); assert code == 3 and "brand (0 of 1)" in out, out
code, out = ask(done="brand"); assert "writing (0 of 2)" in out, out
for k in range(2): open(os.path.join(D, "5 Texts you wrote", f"post{k}.txt"), "w").write("Scriu simplu, pe scurt.")
Image.new("RGB", (60, 90), "red").save(os.path.join(D, "7 Images you can't stand", "bad.png"))
code, out = ask(); assert code == 3 and "dislike (1 of 2)" in out, out
code, out = ask(done="dislike"); assert code == 0 and "EVERYTHING IS IN" in out and MA.ready(P), out
assert not TS.session1_missing(P, {}), TS.session1_missing(P, {})
kinds = {it["kind"] for it in TS.index(P, False)["items"]}; assert {"clip", "caption", "screenshot", "writing", "love", "dislike"} <= kinds, kinds
shown = {s["id"] for s in SV.steps_for_page(4, P)["steps"]}; assert not shown & MA.STEPS and {"A1", "V5", "V15", "V8"} <= shown, shown
assert MA.STEPS <= {s["id"] for s in SV.steps_for_page(4, None)["steps"]}
a = {}; assert MA.answers(P, a) and a["A1"] == "en" and a["A3"]["files"] == ["me talking.mp4"] and "A4" not in a and not MA.answers(P, a), a
# a profile that already started keeps its page; a video from their folder is finished in their folder
Q = os.path.join(T, "old"); os.makedirs(Q); json.dump({"answers": {"A1": "ro"}}, open(os.path.join(Q, "onboarding.json"), "w")); assert MA.state(Q) is None and MA.STEPS & {s["id"] for s in SV.steps_for_page(4, Q)["steps"]}
assert MA.finished_dir(os.path.join(D, "Raw videos", "a.mov")) == os.path.join(D, "Finished videos") and MA.finished_dir(os.path.join(T, "x.mov")) is None
desk = os.path.join(T, "Desktop"); os.makedirs(desk)
if os.name != "nt":
    assert MA.shortcut(D, desktop=desk) == MA.shortcut(D, desktop=desk) == os.path.join(desk, "Framing You")
    os.remove(os.path.join(desk, "Framing You")); os.makedirs(os.path.join(desk, "Framing You")); assert MA.shortcut(D, desktop=desk) is None      # theirs is never replaced
shutil.rmtree(T); print("materials OK")
