"""./fyem materials: what the creator gives before the onboarding page opens, one item at a time (client/AGENTS.md, step 4). Three things:
a clip of them talking, screenshots of videos they like, their logo or colours.

One folder holds everything that is theirs, inside the editor's folder, with a shortcut "Framing You" on their Desktop:

  FramingYou/                     the editor itself (nothing to open here)
    files/                        <- the Desktop shortcut opens this
      1 Your clip/  2 Videos you like/  3 Your brand/
      Raw videos/  Finished videos/

  ./fyem materials [--lang ro|en]       makes the folders, takes in what is new, says which ONE thing to ask for next (exit code 3)
  ./fyem materials --enough <item>      the creator has no more of it (or none at all): go on
  ./fyem materials --set accent=#e8a15a name="Ana Pop"      what they say in the chat (also speaks=ro|en|both, format=9:16|16:9|both)
  ./fyem materials --yes                they know what will be drawn on their clip, and agreed (VISUALS; ./fyem strategy waits for it; exit code 4 = ask them)
  exit code 0: everything is in and they agreed; next comes ./fyem strategy, then the page (./fyem onboard refuses to open before both)

What is found is copied into the profile (the originals stay where the creator put them). State: <profile>/materials.json. As soon as the clip
is in, it is prepared in the background (previews.prepare), so that the page has less to wait for."""
import json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import taste as TS

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VIDEO = (".mp4", ".mov", ".m4v", ".mkv", ".webm")
# item: kind on the page, folder name, how many, where it goes in the profile, what it accepts, what the assistant says (their words)
ITEMS = [
    dict(id="clip", want=1, to="test", accept=VIDEO, ro=("1 Clipul tău", "Filmează-te 20–60 de secunde vorbind la cameră, așa cum vorbești de obicei. Un telefon e perfect. Pune videoclipul în folderul „1 Clipul tău”. Pe fața ta îți arăt toate stilurile, de asta începem cu el."),
         en=("1 Your clip", "Film yourself talking to the camera for 20–60 seconds, the way you usually talk. A phone is perfect. Put the video in the folder “1 Your clip”. I show you every style on your own face, so this comes first.")),
    dict(id="screenshot", want=5, to="taste/evidence/screenshots", accept=TS.IMAGE, ro=("2 Videoclipuri care îți plac", "Găsește 5 videoclipuri care îți plac ca stil. Pune pauză când vezi subtitrări, titluri sau grafică bune, fă o captură de ecran și pune capturile în „2 Videoclipuri care îți plac”. Din ele îți aleg stilul și îți desenez grafica ta."),
         en=("2 Videos you like", "Find 5 videos whose style you like. Pause when you see good captions, titles or graphics, take a screenshot, and put the screenshots in “2 Videos you like”. From these I choose your look and draw your own graphics.")),
    dict(id="brand", want=1, to="brand", accept=TS.IMAGE + (".pdf", ".zip", ".svg", ".txt", ".md"), ro=("3 Brandul tău", "Ultimul lucru: ai un logo sau un brand book? Pune-l în „3 Brandul tău”. Dacă știi doar culorile, spune-mi-le aici. Dacă nu ai nimic, spune „nu am” și mergem mai departe."),
         en=("3 Your brand", "Last one: do you have a logo or a brand book? Put it in “3 Your brand”. If you only know your colours, tell me here. If you have nothing yet, say “I don't have any” and we go on.")),
]
BY_ID = {i["id"]: i for i in ITEMS}
# said once, when everything is in and before anything is drawn: what the visuals are, what happens to their clip, and may I start
VISUALS = dict(ro="""Am tot ce îmi trebuie. Urmează vizualurile, adică tot ce apare pe ecran în afară de tine: subtitrările (textul cu ce spui), titlurile, fundalurile, desenele și imaginile. Iată ce fac:

1. Citesc ce spui în clip și mă uit la câteva cadre din el și la capturile tale, ca să înțeleg ce îți place. Pe acestea le văd eu, asistentul tău AI, care lucrez online.
2. Desenez câteva variante peste cadre din clipul tău, ca să le vezi pe fața ta, nu pe a altcuiva.
3. Deschid o pagină în browser, iar tu atingi pozele care îți plac. Nu trebuie să știi nimic despre montaj.

Clipul tău original rămâne neatins și nu public nimic. Pregătirea durează câteva minute, iar pagina, cam 10.

Pot să încep?""", en="""I have everything I need. Next come the visuals: everything on the screen besides you. That is the captions (the text of what you say), titles, backgrounds, drawings and pictures. This is what I do:

1. I read what you say in the clip and look at a few frames of it and at your screenshots, to understand what you like. I see these myself: I am your AI assistant, and I work online.
2. I draw a few versions over frames of your clip, so you see them on your own face, not on somebody else's.
3. I open a page in your browser and you tap the photos you like. You don't need to know anything about editing.

Your original clip stays untouched and I publish nothing. Getting ready takes a few minutes, and the page about 10.

May I start?""")
VIDEOS = {"ro": ("Videoclipuri brute", "Videoclipuri gata"), "en": ("Raw videos", "Finished videos")}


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


def agreed(p): return bool((state(p) or {}).get("visuals"))      # they know what will be drawn, and said yes


def ask_visuals(p):
    """what to say before anything is drawn on their clip"""
    return f"SAY THIS TO THE PERSON, then wait for their yes:\n\n{VISUALS[state(p)['lang']]}\n\nNOTHING IS DRAWN YET. They said yes:  ./fyem materials --yes --profile {p}"


def ready(p): return state(p) is not None and not left(p)


def _prepared(p):
    """what the clip preparation found in their first ready clip (previews.py), or {}"""
    it = BY_ID["clip"]
    return next((j for n in visible(os.path.join(p, it["to"])) if n.lower().endswith(it["accept"]) for j in [TS.read_json(os.path.join(TS.prep_dir(p, n), "prep.json"))] if j), {})


def answers(p, a):
    """fills in what the files already say: language, format, clip, brand files -> True when something changed. What they chose is never replaced"""
    st = state(p); before = json.dumps(a, sort_keys=True)
    if not st: return False
    a["A1"] = st["lang"]
    for sid, kind in (("A3", "clip"), ("A4", "brand")):
        it = BY_ID[kind]; files = [n for n in visible(os.path.join(p, it["to"])) if n.lower().endswith(it["accept"])]
        if files: a[sid] = {**(a.get(sid) if isinstance(a.get(sid), dict) else {}), "files": files}
    j = _prepared(p)
    if j.get("fmt"): a.setdefault("A2", j["fmt"])
    if j.get("language") and not (a.get("A5") or {}).get("language"): a["A5"] = {**(a.get("A5") or {}), "language": j["language"]}
    return json.dumps(a, sort_keys=True) != before


SET = {"accent": ("A5", "color_accent"), "text": ("A5", "color_text"), "name": ("A5", "name"), "handle": ("A5", "handle"), "website": ("A5", "website"),
       "speaks": ("A5", "language"), "format": ("A2", None)}


def save_answers(p, said=()):
    """onboarding.json before the page has ever opened: what the files say and what the creator told the assistant (`key=value`)"""
    f = os.path.join(p, "onboarding.json"); d = TS.read_json(f, {}) or {}; a = d.setdefault("answers", {}); changed = answers(p, a)
    for x in said or ():
        k, _, v = x.partition("="); k, v = k.strip(), v.strip()
        if k not in SET or not v: raise SystemExit(f"--set {x}: use key=value, with one of: " + ", ".join(SET))
        if k in ("accent", "text"):
            v = "#" + v.lstrip("#").lower()
            if not re.fullmatch(r"#[0-9a-f]{6}", v): raise SystemExit(f"--set {k}: a colour like #e8a15a")
        if k == "speaks" and v not in ("ro", "en", "both"): raise SystemExit("--set speaks: ro, en or both")
        if k == "format" and v not in ("9:16", "16:9", "both"): raise SystemExit("--set format: 9:16, 16:9 or both")
        sid, field = SET[k]; changed = True
        if field: a[sid] = {**(a.get(sid) or {}), field: v}
        else: a[sid] = v
    if changed: TS.write_json(f, d)
    return a


def unprepared(p):
    it = BY_ID["clip"]; clips = [n for n in visible(os.path.join(p, it["to"])) if n.lower().endswith(it["accept"])]
    return [n for n in clips if not os.path.exists(os.path.join(TS.prep_dir(p, n), "full", "window.json"))]


def prepare_in_background(p):
    """transcript, faces and cutout of the clip, while the creator looks for the next thing. A program that is closed with the command that
    started it (some assistants do that) loses nothing: ./fyem strategy and the page do what is still missing"""
    todo = unprepared(p); locks = [os.path.join(TS.prep_dir(p, n), k) for n in todo for k in (".preparing", ".windowing")]
    if not todo or any(os.path.exists(f) and time.time() - os.path.getmtime(f) < 45 for f in locks): return False      # done, or being done
    log = os.path.join(p, "test", ".prep", "prepare.log"); os.makedirs(os.path.dirname(log), exist_ok=True)
    how = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}
    with open(log, "ab") as fh:
        subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "previews.py"), p, "--prepare"], stdin=subprocess.DEVNULL, stdout=fh, stderr=fh, **how)
    return True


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


def cli(p, lang=None, done=None, open_folder=True, said=None, background=True, yes=False):
    if not os.path.isdir(p): shutil.copytree(os.path.join(ROOT, "profiles", "_template"), p)
    first = state(p) is None; st = make(p, lang)
    if done:
        if done not in BY_ID: raise SystemExit("unknown item: " + done + " (one of " + ", ".join(BY_ID) + ")")
        if done == "clip" and not count(p, BY_ID["clip"]): take_in(p, st)
        if done == "clip" and not count(p, BY_ID["clip"]): raise SystemExit("the clip is the one thing that can't be skipped: every choice is shown on it")
        if done not in st["enough"]: st["enough"].append(done); save(p, st)
    notes = take_in(p, st); save_answers(p, said); todo = left(p, st)
    if yes and not todo: st["visuals"] = True; save(p, st)
    busy = background and prepare_in_background(p)
    link = shortcut(st["dir"]) if first and os.path.basename(p) == "me" else None
    print(f"their folder: {st['dir']}" + (f"\nshortcut on the Desktop: {link}" if link else ""))
    for it in ITEMS:
        n = count(p, it); print(f"  {'in ' if it not in [x for x, _ in todo] else '-- '} {it['id']:11s} {n} file(s)" + ("  (that is all they have)" if it["id"] in st["enough"] else ""))
    for n in notes: print("note:", n)
    k = len(ITEMS); have = k - len(todo); bar = "■" * have + "□" * (k - have); ro = st["lang"] == "ro"
    print("\nPROGRESS (show them this line):  " + bar + "  " + (f"{have} din {k} gata" if ro else f"{have} of {k} done"))
    if not todo:
        if not agreed(p): print("\nEVERYTHING IS IN. " + ask_visuals(p)); return 4
        print("\nEVERYTHING IS IN, and they agreed. Now:"
              f"\n  ./fyem strategy --profile {p}\nand write what it asks for. The page opens after that."); return 0
    it, n = todo[0]
    if open_folder: reveal(folder(st, it) if not first else st["dir"])
    if busy: print("\nALSO SAY, once: " + ("Am primit clipul. Cât cauți următorul lucru, pregătesc o copie a lui aici, pe calculatorul tău: scriu ce spui și te decupez de pe fundal." if ro else
                                           "I have your clip. While you look for the next thing, I prepare a copy of it here, on your computer: I write down what you say and cut you out from the background."))
    print(f"\nASK FOR ONE THING ONLY, then wait for their answer: {it['id']} ({n} of {it['want']})\nSAY: {it[st['lang']][1]}"
          f"\nTHEN: ./fyem materials" + ("" if it["id"] == "clip" else f"   (they have no more, or none:  ./fyem materials --enough {it['id']})") + "\nDo not open the onboarding page yet." + ("" if it["id"] != "brand" else "\nColours or a name said in the chat:  ./fyem materials --set accent=#e8a15a name=\"Ana Pop\""))
    return 3
