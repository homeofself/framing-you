"""./fyem materials: what the creator gives before the onboarding page opens, one item at a time (client/AGENTS.md, step 4).

One folder holds everything that is theirs, inside the editor's folder, with a shortcut "Framing You" on their Desktop:

  FramingYou/                     the editor itself (nothing to open here)
    files/                        <- the Desktop shortcut opens this
      1 Your clip/ ... 7 Images you can't stand/
      Raw videos/  Finished videos/

  ./fyem materials [--lang ro|en]       makes the folders, takes in what is new, says which ONE thing to ask for next (exit code 3)
  ./fyem materials --enough <item>      the creator has no more of it (or none at all): go on
  exit code 0: everything is in, and ./fyem onboard opens the page (it refuses before that)

What is found is copied into the profile (the originals stay where the creator put them). State: <profile>/materials.json."""
import json, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import taste as TS

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VIDEO = (".mp4", ".mov", ".m4v", ".mkv", ".webm")
# item: kind on the page, folder name, how many, where it goes in the profile, what it accepts, what the assistant says (their words)
ITEMS = [
    dict(id="clip", want=1, to="test", accept=VIDEO, ro=("1 Clipul tău", "Filmează-te 20–60 de secunde vorbind la cameră, așa cum vorbești de obicei. Un telefon e perfect. Pune videoclipul în folderul „1 Clipul tău”. Pe fața ta îți arăt toate stilurile, de asta începem cu el."),
         en=("1 Your clip", "Film yourself talking to the camera for 20–60 seconds, the way you usually talk. A phone is perfect. Put the video in the folder “1 Your clip”. I show you every style on your own face, so this comes first.")),
    dict(id="caption", want=5, to="taste/evidence/captions", accept=TS.IMAGE, ro=("2 Subtitrări care îți plac", "Găsește 5 videoclipuri cu subtitrări care îți plac. Pune pauză pe subtitrare, fă o captură de ecran și pune capturile în „2 Subtitrări care îți plac”."),
         en=("2 Captions you love", "Find 5 videos whose captions you like. Pause on the caption, take a screenshot, and put the screenshots in “2 Captions you love”.")),
    dict(id="screenshot", want=5, to="taste/evidence/screenshots", accept=TS.IMAGE, ro=("3 Grafică care îți place", "Acum 5 capturi cu grafică ce îți place: titluri, liste, desene, carduri, din videoclipuri sau postări. Pune-le în „3 Grafică care îți place”. Din ele îți desenez grafica ta."),
         en=("3 Graphics you love", "Now 5 screenshots of graphics you like: titles, lists, drawings, cards, from videos or posts. Put them in “3 Graphics you love”. I draw your own graphics from these.")),
    dict(id="brand", want=1, to="brand", accept=TS.IMAGE + (".pdf", ".zip", ".svg", ".txt", ".md"), ro=("4 Brandul tău", "Ai un logo sau un brand book? Pune-l în „4 Brandul tău”. Dacă știi doar culorile, spune-mi-le aici. Dacă nu ai nimic, spune „nu am” și mergem mai departe."),
         en=("4 Your brand", "Do you have a logo or a brand book? Put it in “4 Your brand”. If you only know your colours, tell me here. If you have nothing yet, say “I don't have any” and we go on.")),
    dict(id="writing", want=2, to="taste/evidence/writing", accept=TS.TEXT, ro=("5 Texte scrise de tine", "Dă-mi 2–5 texte scrise de tine: o postare, un email, pagina ofertei. Lipește-le aici sau pune fișierele în „5 Texte scrise de tine”. Nu le corecta."),
         en=("5 Texts you wrote", "Give me 2–5 texts you wrote: a post, an email, your offer page. Paste them here or put the files in “5 Texts you wrote”. Don't polish them.")),
    dict(id="love", want=5, to="taste/evidence/love", accept=TS.IMAGE, ro=("6 Imagini care îți plac", "Pune în „6 Imagini care îți plac” 5–10 imagini care îți plac. Orice: o cameră, o copertă, un afiș, o fotografie."),
         en=("6 Images you love", "Put 5–10 images you love in “6 Images you love”. Anything: a room, a book cover, a poster, a photograph.")),
    dict(id="dislike", want=2, to="taste/evidence/dislike", accept=TS.IMAGE, ro=("7 Imagini pe care nu le suporți", "Ultimul lucru: 2–3 imagini sau capturi pe care nu le suporți, în „7 Imagini pe care nu le suporți”. Așa știu ce să nu fac niciodată."),
         en=("7 Images you can't stand", "Last one: 2–3 images or screenshots you can't stand, in “7 Images you can't stand”. That tells me what never to do.")),
]
BY_ID = {i["id"]: i for i in ITEMS}
VIDEOS = {"ro": ("Videoclipuri brute", "Videoclipuri gata"), "en": ("Raw videos", "Finished videos")}
# the steps of the page that ask for the same things: left out once the materials are in
STEPS = {"A3", "A4", "V1", "V2", "V3", "V4", "V16"}


def state_file(p): return os.path.join(p, "materials.json")
def state(p): return TS.read_json(state_file(p), None)


def save(p, st):
    os.makedirs(p, exist_ok=True)
    with open(state_file(p), "w", encoding="utf-8") as f: json.dump(st, f, ensure_ascii=False, indent=1)


def folder(st, item): return os.path.join(st["dir"], item[st["lang"]][0])


def visible(d): return sorted(n for n in os.listdir(d) if not n.startswith(".") and os.path.isfile(os.path.join(d, n))) if os.path.isdir(d) else []


def make(p, lang=None, where=None):
    """the folders (safe to call again); -> state"""
    st = state(p) or {"lang": lang or "en", "dir": where or os.path.join(ROOT, "files", *([] if os.path.basename(p) == "me" else [os.path.basename(p)])), "enough": []}
    if lang and lang != st["lang"]:                     # another language: rename what is there
        for it in ITEMS:
            a, b = os.path.join(st["dir"], it[st["lang"]][0]), os.path.join(st["dir"], it[lang][0])
            if os.path.isdir(a) and not os.path.exists(b): os.rename(a, b)
        for a, b in zip(VIDEOS[st["lang"]], VIDEOS[lang]):
            a, b = os.path.join(st["dir"], a), os.path.join(st["dir"], b)
            if os.path.isdir(a) and not os.path.exists(b): os.rename(a, b)
        st["lang"] = lang
    for it in ITEMS: os.makedirs(folder(st, it), exist_ok=True)
    for n in VIDEOS[st["lang"]]: os.makedirs(os.path.join(st["dir"], n), exist_ok=True)
    save(p, st); return st


def seconds(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
    try: return float(r.stdout.strip())
    except ValueError: return None


def take_in(p, st):
    """copies what is new into the profile -> [notes for the assistant]"""
    notes = []; new = False
    for it in ITEMS:
        src = folder(st, it); dst = os.path.join(p, it["to"])
        for n in visible(src):
            f = os.path.join(src, n)
            if not n.lower().endswith(it["accept"]):
                notes.append(f"{it['id']}: “{n}” is not a file I can use here ({', '.join(it['accept'][:6])} ...)"); continue
            g = os.path.join(dst, n)
            if os.path.exists(g) and os.path.getsize(g) == os.path.getsize(f): continue
            if it["id"] == "clip":
                s = seconds(f)
                if s is None: notes.append(f"clip: “{n}” does not open as a video yet (still copying? ask them to wait, then run this again)"); continue
                if s < 12: notes.append(f"clip: “{n}” is only {s:.0f} s long; 20–60 s are needed, ask for a longer one"); continue
                if s > 180: notes.append(f"clip: “{n}” is {s:.0f} s long; fine, the best part is used, but 20–60 s is quicker")
            os.makedirs(dst, exist_ok=True); shutil.copy2(f, g + ".part"); os.replace(g + ".part", g); new = True
    if new or not TS.is_v4(p):
        os.makedirs(os.path.join(p, "taste", "evidence"), exist_ok=True); TS.index(p)
    return notes


def count(p, item): return sum(1 for n in visible(os.path.join(p, item["to"])) if n.lower().endswith(item["accept"]))


def left(p, st=None):
    """what is still to be asked, in order: [(item, have)]"""
    st = st or state(p) or {"enough": []}
    return [(it, count(p, it)) for it in ITEMS if count(p, it) < it["want"] and not (it["id"] in st.get("enough", []) and (it["id"] != "clip" or count(p, it)))]


def enough(p, kind): return kind in ((state(p) or {}).get("enough") or [])


def ready(p): return state(p) is not None and not left(p)


def answers(p, a):
    """the answers of the steps the page leaves out -> True when something changed"""
    st = state(p); before = json.dumps(a, sort_keys=True)
    if not st: return False
    a.setdefault("A1", st["lang"])
    for sid, kind in (("A3", "clip"), ("A4", "brand")):
        it = BY_ID[kind]; files = [n for n in visible(os.path.join(p, it["to"])) if n.lower().endswith(it["accept"])]
        if files: a[sid] = {**(a.get(sid) if isinstance(a.get(sid), dict) else {}), "files": files}
    return json.dumps(a, sort_keys=True) != before


def shortcut(target, name="Framing You", desktop=None):
    """the Desktop shortcut to the creator's folder; never replaces anything that is already called that. -> its path or None"""
    if os.name == "nt":
        lnk = "$d = [Environment]::GetFolderPath('Desktop'); $f = Join-Path $d ($env:FY_NAME + '.lnk'); if (-not (Test-Path $f)) { $s = (New-Object -ComObject WScript.Shell).CreateShortcut($f); $s.TargetPath = $env:FY_DIR; $s.Save() }; Write-Output $f"
        r = subprocess.run(["powershell", "-NoProfile", "-Command", lnk], env=dict(os.environ, FY_NAME=name, FY_DIR=target), capture_output=True, text=True)
        return r.stdout.strip() or None
    d = desktop or os.path.join(os.path.expanduser("~"), "Desktop"); f = os.path.join(d, name)
    if not os.path.isdir(d): return None
    if os.path.lexists(f): return f if os.path.realpath(f) == os.path.realpath(target) else None
    try: os.symlink(target, f)
    except OSError: return None                          # macOS may refuse the Desktop to this app: the folder opens anyway
    return f


def reveal(d): os.startfile(d) if os.name == "nt" else subprocess.run(["open", d])


def finished_dir(source):
    """a video from the creator's folder: its results go to "Finished videos" next to it (None for any other place)"""
    d = os.path.dirname(os.path.abspath(source)); d = os.path.dirname(d) if os.path.basename(d) in [v[0] for v in VIDEOS.values()] else d
    for v in VIDEOS.values():
        if os.path.isdir(os.path.join(d, v[0])) and os.path.isdir(os.path.join(d, v[1])): return os.path.join(d, v[1])
    return None


def cli(p, lang=None, done=None, open_folder=True):
    if not os.path.isdir(p): shutil.copytree(os.path.join(ROOT, "profiles", "_template"), p)
    first = state(p) is None; st = make(p, lang)
    if done:
        if done not in BY_ID: raise SystemExit("unknown item: " + done + " (one of " + ", ".join(BY_ID) + ")")
        if done == "clip" and not count(p, BY_ID["clip"]): take_in(p, st)
        if done == "clip" and not count(p, BY_ID["clip"]): raise SystemExit("the clip is the one thing that can't be skipped: every choice is shown on it")
        if done not in st["enough"]: st["enough"].append(done); save(p, st)
    notes = take_in(p, st); todo = left(p, st)
    link = shortcut(st["dir"]) if first and os.path.basename(p) == "me" else None
    print(f"their folder: {st['dir']}" + (f"\nshortcut on the Desktop: {link}" if link else ""))
    for it in ITEMS:
        n = count(p, it); print(f"  {'in ' if it not in [x for x, _ in todo] else '-- '} {it['id']:11s} {n} file(s)" + ("  (that is all they have)" if it["id"] in st["enough"] else ""))
    for n in notes: print("note:", n)
    k = len(ITEMS); have = k - len(todo); bar = "■" * have + "□" * (k - have); ro = st["lang"] == "ro"
    print("\nPROGRESS (show them this line):  " + bar + "  " + (f"{have} din {k} gata" if ro else f"{have} of {k} done"))
    if not todo:
        print("\nEVERYTHING IS IN. Say that the page is next and has its own progress bar. Now, and only now, open the page:  ./fyem onboard"); return 0
    it, n = todo[0]
    if open_folder: reveal(folder(st, it) if not first else st["dir"])
    print(f"\nASK FOR ONE THING ONLY, then wait for their answer: {it['id']} ({n} of {it['want']})\nSAY: {it[st['lang']][1]}"
          f"\nTHEN: ./fyem materials" + ("" if it["id"] == "clip" else f"   (they have no more, or none:  ./fyem materials --enough {it['id']})") + "\nDo not open the onboarding page yet.")
    return 3
