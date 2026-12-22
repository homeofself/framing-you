#!/usr/bin/env python3
"""Self-check of the video storyboard (engine/storyboard.py): the scenes, what is listed in them, the approval that unlocks the render,
and the review page's actions. Nothing is rendered; a 2 s clip is made for the throwaway project."""
import json, os, shutil, subprocess, sys, tempfile

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(R, "engine"), os.path.join(R, "engine", "review")]
import storyboard as SB
import cli

# ---- the scenes follow the speech: a pause or a sentence end after 3 s, something new on screen, never longer than 7 s
words = [{"w": w, "s": s, "e": s + 0.3} for w, s in (("Unu.", 0.2), ("doi", 1.6), ("trei.", 3.0), ("patru", 4.0), ("cinci", 5.0), ("sase", 6.0), ("sapte", 7.0),
                                                        ("opt", 8.0), ("noua", 9.0), ("zece", 10.0), ("unsprezece", 11.0), ("doisprezece", 12.0), ("gata", 13.0))]
things = [dict(kind="drawing", label="Titlu", t0=0.3, t1=3.0), dict(kind="picture", label="poza", t0=5.05, t1=8.0), dict(kind="layout", label="", t0=5.0, t1=13.0)]
sc = SB.plan(words, things, 14.0, 25, 350)
assert sc[0]["t0"] == 0 and sc[-1]["t1"] == 14.0 and all(a["t1"] == b["t0"] for a, b in zip(sc, sc[1:])), sc
assert max(s["t1"] - s["t0"] for s in sc) <= 8.0 and all(s["t1"] - s["t0"] >= 1.2 for s in sc), [s["t1"] - s["t0"] for s in sc]
assert [s["id"] for s in sc] == [f"s{i + 1:02d}" for i in range(len(sc))] and all(0 <= s["frame"] < 350 for s in sc)
assert " ".join(s["words"] for s in sc) == " ".join(w["w"] for w in words)                      # every word is in exactly one scene
listed = [(s["id"], i["label"], bool(i.get("stays"))) for s in sc for i in s["items"]]
assert ("s01", "Titlu", False) in listed and sum(1 for _, lab, stays in listed if lab == "poza" and not stays) == 1, listed
pic = next(s for s in sc if any(i["label"] == "poza" and not i.get("stays") for i in s["items"]))
assert 5.0 < pic["frame"] / 25 < 8.0                                                            # its frame shows the picture
assert any(stays for _, lab, stays in listed if lab == "") and SB.plan([], [], 2.0, 25, 50)[0]["frame"] == 25

# ---- what edit.py drew, as a list: a title, a drawing with its words, a picture, a layout, full-screen footage
got = SB.items([dict(name="poza", t0=1, t1=2)], [dict(text="poza", t0=1, t1=2), dict(text="Titlu jos", t0=3.45, t1=5)], [(0.0, 1.0, "banner")],
               [dict(t_in=0.0, t_out=1.0, strokes=[dict(kind="text", txt="Salut"), dict(kind="text", txt="x", icon=True), dict(kind="line")])],
               {"bg": [dict(t0=6, t1=7, mode="split", note="split")], "broll": [[8, 9, "/a/b/strada.mp4", 0]]})
assert [(o["kind"], o["label"]) for o in got] == [("drawing", "Salut"), ("picture", "poza"), ("text", "Titlu jos"), ("layout", ""), ("broll", "strada.mp4")], got

# ---- a throwaway project of a creator who chose their storyboard in the onboarding
tmp = tempfile.mkdtemp(); prof = os.path.join(tmp, "profile"); shutil.copytree(os.path.join(R, "profiles", "_template"), prof)
os.makedirs(os.path.join(prof, "taste"))
with open(os.path.join(prof, "taste", "storyboard.yaml"), "w", encoding="utf-8") as f: f.write("choice: {text: serif}\n")
clip = os.path.join(tmp, "talk.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=1080x1920:r=25:d=2", "-f", "lavfi", "-i", "sine=d=2", "-shortest", clip], check=True)
P = os.path.join(tmp, "video")
subprocess.run([sys.executable, os.path.join(R, "engine", "cli.py"), "new", P, "--source", clip, "--profile", prof], check=True, capture_output=True)
assert SB.status(P) == "pending"
plain = os.path.join(tmp, "plain")
subprocess.run([sys.executable, os.path.join(R, "engine", "cli.py"), "new", plain, "--source", clip, "--profile", os.path.join(R, "profiles", "_template")], check=True, capture_output=True)
assert SB.status(plain) is None and cli.storyboard_steps(plain, cli.NAMES) == (cli.NAMES, False)          # without a storyboard nothing changes

# ---- the gate: not rendered until approved
steps, board = cli.storyboard_steps(P, cli.NAMES)
assert board and not {"render", "export", "qa"} & set(steps) and {"graphics", "captions", "master"} <= set(steps), steps
assert cli.storyboard_steps(P, ["render"]) == ([], False) and cli.storyboard_steps(P, ["audio"]) == (["audio"], False)

# ---- the review page: decide scene by scene, send the changes, approve
os.makedirs(os.path.join(P, "work", "storyboard"), exist_ok=True)
with open(os.path.join(P, "work", "storyboard.json"), "w", encoding="utf-8") as f: json.dump({"scenes": sc}, f)
import server
rv = server.Review(P)
assert rv.mode == "storyboard" and len(rv.board_state()["scenes"]) == len(sc) and rv.board_state()["scenes"][0]["decision"] is None
for bad in ({"id": "s99", "decision": "ok"}, {"id": "s01", "decision": "maybe"}, {"id": "s01", "decision": "change"}):
    try: rv.decide(bad); raise AssertionError(bad)
    except ValueError: pass
try: rv.board_finish({}); raise AssertionError("nothing to send")
except ValueError: pass
rv.decide({"id": "s01", "decision": "change", "note": "mai mare"}); rv.decide({"id": "s02", "decision": "remove"})
try: rv.board_finish({"approve": True}); raise AssertionError("approved with changes asked")
except ValueError: pass
rv.board_finish({"note": "mai puțin text"}); assert SB.status(P) == "changes" and rv.board_state()["note"] == "mai puțin text"
assert cli.storyboard_steps(P, cli.NAMES)[1]                                                               # still not rendered
with open(os.path.join(prof, "taste", "log.yaml"), encoding="utf-8") as f: log = f.read()
assert "mai mare" in log and "remove" in log, log
rv.decide({"id": "s01", "decision": "ok"}); assert SB.status(P) == "pending"
rv.decide({"id": "s02", "decision": "ok"}); rv.board_finish({"approve": True})
assert SB.status(P) == "approved" and cli.storyboard_steps(P, cli.NAMES) == (cli.NAMES, False)
open(os.path.join(P, "work", ".stills_only"), "w").close()                                                # only single frames were drawn so far
assert cli.storyboard_steps(P, ["music", "render"])[0] == ["graphics", "captions", "music", "render"]
with open(os.path.join(P, "project.yaml"), encoding="utf-8") as f: txt = f.read()
assert "# the creator approves one frame per scene" in txt and txt.count("storyboard:") == 1              # the comment is kept

shutil.rmtree(tmp)
print("storyboard OK:", len(sc), "scenes, approval, gate")
