"""Background / B-roll windows (work/windows.json): each run of edit.py starts empty, so a call removed from edit.py leaves
the video and nothing is written twice; the later steps still read what the last run wrote. Runs edit.py the way
`./fyem run <project> --only plan` does, on a tiny made-up project (no video needed). Run: .venv/bin/python setup/test_windows.py"""
import json, os, subprocess, sys, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ENGINE = os.path.join(R, "engine")

P = tempfile.mkdtemp(); WORK = os.path.join(P, "work"); os.makedirs(WORK)


def write(name, text):
    with open(os.path.join(P, name), "w", encoding="utf-8") as fh: fh.write(text)


write("project.yaml", "format: '9:16'\nsource: video.mp4\n")      # run wants a source line; the plan step never opens it
write("work/edl.json", json.dumps({"fps": 25, "N": 250, "END": 10.0, "segments": [{"P": 0.0, "P_end": 10.0, "S": 0.0}]}))
write("work/faces.json", json.dumps({"R1": [[390, 620, 300, 300]] * 250}))


def python(*args):
    r = subprocess.run([sys.executable, *args], cwd=WORK, capture_output=True, text=True, encoding="utf-8",
                       env=dict(os.environ, FYEM_PROJECT=P, PYTHONPATH=ENGINE, PYTHONUTF8="1"))
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


def run_edit(*body, imports=("import extras as X",)):
    """write edit.py with these lines, run the plan step, return what it left in windows.json: (bg notes, b-roll files)"""
    write("edit.py", "\n".join([*imports, *body, 'if __name__ == "__main__":', "    import layers; layers.render()", ""]))
    python(os.path.join(ENGINE, "cli.py"), "run", P, "--only", "plan")
    with open(os.path.join(WORK, "windows.json"), encoding="utf-8") as fh: w = json.load(fh)
    return [b["note"] for b in w.get("bg", [])], [os.path.basename(b[2]) for b in w.get("broll", [])]


def later_step():
    """what captions.py / compose.py / export_*.py get from timeline: (bg notes, b-roll files)"""
    out = python("-c", "import json, os, timeline as TL; "
                       "print(json.dumps([[w['note'] for w in TL.WIN.get('bg', [])], [os.path.basename(b[2]) for b in TL.BROLL]]))")
    return tuple(json.loads(out))


first = ['X.broll_full(1.0, 2.0, "plimbare în oraș.mp4")', 'X.background(3.0, 4.0, "top", note="fundal")']
want = (["fundal"], ["plimbare în oraș.mp4"])
got = run_edit(*first); assert got == want, got
got = run_edit(*first); assert got == want, f"a second run must not add the same windows again: {got}"
assert later_step() == want, later_step()

got = run_edit('X.broll_full(5.0, 6.0, "alt.mp4")'); want = ([], ["alt.mp4"])
assert got == want, f"the removed background / B-roll is still there: {got}"
assert later_step() == want, later_step()

run_edit(*first)
got = run_edit(imports=()); assert got == ([], []), f"edit.py without any window call (no extras import) keeps the old ones: {got}"
assert later_step() == ([], []), later_step()
print("windows OK")
