"""Rough cut from raw footage. Every raw file is transcribed word for word (fillers included) and every word is timed; a proposal
says what to keep and what to cut, with a reason for each cut; the assistant and the creator adjust it (cut/cuts.json, the review
page); the cut is rendered and the creator approves it before any graphics (./fyem review). docs/ROUGH_CUT.md has the whole flow.

usage (run by ./fyem, cwd = <project>/work, FYEM_PROJECT = the project):
  roughcut.py propose [--script FILE] [--fresh]   words of each raw file (cached) -> work/cut/proposal.json + work/cut/cuts.json
  roughcut.py render                              work/cut/cuts.json -> <project>/<name>_roughcut.mov + a light copy for the page

Cutting policy: cut filler sounds, dead air and long pauses, false starts and restarts, repeated takes (the LAST take stays: it is
the one they meant). Keep the personality, the humour, the way the creator talks, and a beat of air after a sentence.
Style keys (inline defaults; docs/ROUGH_CUT.md): cut.max_pause, cut.pad_before, cut.pad_after, cut.pad_sentence, cut.phrase_gap,
cut.take_match, cut.take_window, cut.crossfade."""
import os, sys, re, json, difflib, hashlib, subprocess, unicodedata, time
import yaml
import config

FPS = 25
SR = 48000
SPF = SR // FPS                                      # audio samples per frame
DEFAULTS = dict(max_pause=0.35,     # a silence longer than this between two kept words is shortened
                pad_before=0.06,    # air kept before a word at a cut
                pad_after=0.12,     # air kept after a word at a cut
                pad_sentence=0.25,  # air kept after the last word of a sentence (a beat)
                phrase_gap=0.6,     # a silence this long starts a new phrase (for finding takes)
                take_match=0.85,    # share of an earlier attempt said again at the start of a later phrase = a retake
                take_window=6,      # how many phrases ahead a retake is looked for
                crossfade=0.010)    # seconds of audio crossfade at every join (no clicks)
REASONS = {"filler": "filler sound", "outtake": "talk between takes", "restart": "false start", "retake": "repeated take",
           "repeat": "repeated words", "offscript": "not in the script", "you": "removed by you"}
VIDEO_EXT = (".mov", ".mp4", ".m4v", ".mkv", ".avi", ".mts", ".webm", ".3gp")


def opts():
    return {k: type(v)(config.S(f"cut.{k}", v)) for k, v in DEFAULTS.items()}


# ---- words --------------------------------------------------------------------------------------------------------------
def plain(w):
    """comparison form: lower case, no accents, letters and digits only ("Vă," -> "va")"""
    return "".join(c for c in unicodedata.normalize("NFD", w.lower()) if c.isalnum())


def filler_key(w):
    """the letters of a word, lower case, accents kept ("Ăăă," -> "ăăă"): what the `fillers:` patterns of the language match"""
    return "".join(c for c in unicodedata.normalize("NFC", w.lower()) if c.isalpha())


def is_filler(w, fillers):
    k = filler_key(w)
    return not plain(w) or any(r.fullmatch(k) for r in fillers)


def sentence_end(w):
    return bool(re.search(r"[.?!…]['\"»”)]*$", w.strip()))


def lang_lists():
    L = config.LANG
    return ([re.compile(x) for x in L.get("fillers", [])], [[plain(t) for t in r.split()] for r in L.get("restarts", [])],
            [[plain(t) for t in r.split()] for r in L.get("abandon", [])])


# ---- numbers as they are said (the aligner hears sounds, not digits) ----------------------------------------------------
_RO1 = "zero unu doi trei patru cinci șase șapte opt nouă".split()
_RO_TEEN = "zece unsprezece doisprezece treisprezece paisprezece cincisprezece șaisprezece șaptesprezece optsprezece nouăsprezece".split()
_RO_TEN = {2: "douăzeci", 3: "treizeci", 4: "patruzeci", 5: "cincizeci", 6: "șaizeci", 7: "șaptezeci", 8: "optzeci", 9: "nouăzeci"}
_EN1 = "zero one two three four five six seven eight nine".split()
_EN_TEEN = "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_EN_TEN = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty", 6: "sixty", 7: "seventy", 8: "eighty", 9: "ninety"}


def _say_int(n, lang):
    ro = lang == "ro"
    one, teen, ten = (_RO1, _RO_TEEN, _RO_TEN) if ro else (_EN1, _EN_TEEN, _EN_TEN)
    if n < 10: return one[n]
    if n < 20: return teen[n - 10]
    if n < 100:
        t, u = divmod(n, 10)
        return ten[t] + ((" și " if ro else " ") + one[u] if u else "")
    if n < 1000:
        h, r = divmod(n, 100)
        head = ("o sută" if h == 1 else ("două" if h == 2 else one[h]) + " sute") if ro else one[h] + " hundred"
        return head + (" " + _say_int(r, lang) if r else "")
    if n < 10000:
        th, r = divmod(n, 1000)
        head = ("o mie" if th == 1 else ("două" if th == 2 else one[th]) + " mii") if ro else one[th] + " thousand"
        return head + (" " + _say_int(r, lang) if r else "")
    return " ".join(one[int(d)] for d in str(n))


def say_number(token, lang):
    """"23.08" -> "douăzeci și trei zero opt" / "twenty three zero eight"; "10%" -> "zece la sută"; groups said one by one"""
    out = []
    for g in re.findall(r"\d+|%", token):
        if g == "%": out.append("la sută" if lang == "ro" else "percent"); continue
        if len(g) > 1 and g.startswith("0"): out.append(("zero" if lang == "ro" else "oh") + (" " + _say_int(int(g), lang) if int(g) else ""))
        else: out.append(_say_int(int(g), lang))
    return " ".join(out)


# ---- the proposal -------------------------------------------------------------------------------------------------------
def _coverage(a, b, anchored=True):
    """how much of a (an earlier attempt) is said again in b, from its start; a's last word may be cut off ("vor-" / "vorbesc")"""
    if not a or not b: return 0.0
    blocks = [m for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks() if m.size]
    matched = sum(m.size for m in blocks)
    end_a, end_b = (blocks[-1].a + blocks[-1].size, blocks[-1].b + blocks[-1].size) if blocks else (0, 0)
    if end_a == len(a) - 1 and end_b < len(b) and len(a[-1]) >= 2 and b[end_b].startswith(a[-1]): matched += 1
    if not blocks:
        return 1.0 if len(a) == 1 and len(a[0]) >= 2 and b[0].startswith(a[0]) else 0.0
    if anchored and (blocks[0].a > 1 or blocks[0].b > 1): return 0.0
    if len(a) <= 3 and (blocks[0].a or blocks[0].b): return 0.0           # a short attempt must match from the very first word
    return matched / len(a)


def _inner_repeats(seq):
    """restarts inside one breath: "vreau să vă vor- vreau să vă vorbesc" -> the first attempt; "și și" -> the first "și".
    seq = [(word id, plain word)]; returns the ids to cut"""
    def same(a, b):
        return a[:-1] == b[:-1] and (a[-1] == b[-1] or (len(a[-1]) >= 2 and b[-1].startswith(a[-1]) and len(a) >= 2))
    cut, i, n_ = set(), 0, len(seq)
    while i < n_:
        hit = None
        for n in range(min(24, (n_ - i) // 2), 0, -1):          # up to a whole sentence said twice with no pause
            a = [p for _, p in seq[i:i + n]]
            for j in range(i + n, min(i + n + 3, n_ - n + 1)):
                if n == 1 and (j != i + 1 or len(a[0]) > 3 or not a[0]): continue      # one word twice: only short ones ("și și")
                if same(a, [p for _, p in seq[j:j + n]]): hit = j; break
            if hit: break
        if hit:
            cut.update(k for k, _ in seq[i:hit]); i = hit
        else:
            i += 1
    return cut


def propose(files_words, script=None, o=None, fillers=None, restarts=None, abandon=None):
    """files_words: per raw file, its words [{w, s, e, ...}] in time order. Returns why[f][i]: None = keep, else a REASONS key.
    restarts: phrases that are talk between takes when said alone; abandon: words that drop the phrase they end ("..., stai.")."""
    o = o or dict(DEFAULTS)
    abandon = abandon or []
    fillers = fillers or []
    restarts = restarts or []
    why = [[None] * len(W) for W in files_words]
    for f, W in enumerate(files_words):                                   # 1. filler sounds
        for i, w in enumerate(W):
            if is_filler(w["w"], fillers): why[f][i] = "filler"
    phrases = []                                                          # 2. phrases: a pause, the end of a sentence, a new file
    for f, W in enumerate(files_words):
        cur = []
        for i, w in enumerate(W):
            if cur and (w["s"] - W[i - 1]["e"] >= o["phrase_gap"] or sentence_end(W[i - 1]["w"])):
                phrases.append(cur); cur = []
            cur.append((f, i))
        if cur: phrases.append(cur)
    def content(ph):
        return [(k, plain(files_words[k[0]][k[1]]["w"])) for k in ph if why[k[0]][k[1]] is None]
    vocab = {t for r in restarts for t in r}                              # 3. talk between takes ("stai, o iau de la capăt")
    for ph in phrases:
        words = [p for _, p in content(ph)]
        if words and len(words) <= 8 and all(t in vocab for t in words) and any(
                words[k:k + len(r)] == r for r in restarts for k in range(len(words) - len(r) + 1)):
            for k in ph: why[k[0]][k[1]] = why[k[0]][k[1]] or "outtake"
    for n, ph in enumerate(phrases):                                      # "... nu mai știu data, stai." and more speech after: dropped
        words = [p for _, p in content(ph)]
        more = any(content(q) for q in phrases[n + 1:n + 3])
        if more and words and any(len(words) >= len(r) and words[-len(r):] == r for r in abandon):
            for k in ph: why[k[0]][k[1]] = why[k[0]][k[1]] or "restart"
    for ph in phrases:                                                    # 4. restarts inside one breath
        for (f, i) in _inner_repeats(content(ph)): why[f][i] = "repeat"
    if script:                                                            # 5a. a script: the last take of every line
        lines = [[plain(t) for t in s.split() if plain(t)] for s in re.split(r"(?<=[.?!…])\s+|\n+", script) if s.strip()]
        lines = [l for l in lines if l]
        covered = {}
        for ph in reversed(phrases):
            c = content(ph)
            if not c: continue
            a = [p for _, p in c]
            best, bl, bmap = 0, None, None
            for li, line in enumerate(lines):
                sm = difflib.SequenceMatcher(None, a, line, autojunk=False)
                m = sum(b.size for b in sm.get_matching_blocks())
                if m > best:
                    mp = {}
                    for b in sm.get_matching_blocks():
                        for d in range(b.size): mp[b.a + d] = b.b + d
                    best, bl, bmap = m, li, mp
            if bl is None or best / len(a) < 0.4:
                for k, _ in c: why[k[0]][k[1]] = "offscript"
                continue
            idx, last = [], None                                          # every word -> its place in the line
            for j in range(len(a)):
                last = bmap.get(j, last); idx.append(last)
            first = next((x for x in idx if x is not None), 0); idx = [first if x is None else x for x in idx]
            cov = covered.setdefault(bl, set())
            hit = [x in cov for x in idx]
            if sum(hit) >= 0.5 * len(a):
                for k, _ in c: why[k[0]][k[1]] = "retake"
                continue
            if any(hit):                                                  # a later take redid the end of this one
                p = hit.index(True)
                if all(hit[p:]):
                    for k, _ in c[p:]: why[k[0]][k[1]] = "retake"
                    c, idx = c[:p], idx[:p]
            cov.update(idx)
    else:                                                                 # 5b. no script: an attempt said again soon after is a retake
        for j, ph in enumerate(phrases):
            c = content(ph); a = [p for _, p in c]
            if len(a) < 2 and not (len(a) == 1 and len(a[0]) >= 4): continue
            for ph2 in phrases[j + 1:j + 1 + o["take_window"]]:
                b = [p for _, p in content(ph2)]
                if not b: continue
                if _coverage(a, b) >= o["take_match"]:
                    r = "restart" if len(a) < 0.6 * len(b) else "retake"
                    for k, _ in c: why[k[0]][k[1]] = r
                    break
                tail = next((p for p in range(1, len(a) - 2) if b[0] == a[p] and _coverage(a[p:], b) >= o["take_match"]), None)
                if tail is not None:                                      # the next phrase starts again from the middle of this one
                    for k, _ in c[tail:]: why[k[0]][k[1]] = "retake"
                    break
    return why


def segments(files_words, why, o, durations):
    """kept words -> kept stretches of each file (seconds), cut at removed words and at long silences"""
    out = []
    for f, W in enumerate(files_words):
        run = None
        def close(r):
            a, b = r
            t0 = W[a]["s"] - o["pad_before"]
            if a: t0 = max(t0, W[a - 1]["e"])
            t0 = min(max(0.0, t0), W[a]["s"])
            t1 = W[b]["e"] + (o["pad_sentence"] if sentence_end(W[b]["w"]) else o["pad_after"])
            if b + 1 < len(W): t1 = min(t1, W[b + 1]["s"])
            t1 = max(min(t1, durations[f]), W[b]["e"])
            out.append({"file": f, "t0": round(t0, 3), "t1": round(t1, 3), "text": " ".join(W[k]["w"] for k in range(a, b + 1))})
        for i, w in enumerate(W):
            if why[f][i]:
                if run: close(run); run = None
                continue
            if run and run[1] == i - 1 and w["s"] - W[i - 1]["e"] <= o["max_pause"]:
                run = (run[0], i)
            else:
                if run: close(run)
                run = (i, i)
        if run: close(run)
    return out


def removed_runs(files_words, why):
    out = []
    for f, W in enumerate(files_words):
        i = 0
        while i < len(W):
            if not why[f][i]: i += 1; continue
            j = i
            while j + 1 < len(W) and why[f][j + 1] == why[f][i]: j += 1
            out.append({"file": f, "t0": W[i]["s"], "t1": W[j]["e"], "text": " ".join(W[k]["w"] for k in range(i, j + 1)), "why": why[f][i]})
            i = j + 1
    return out


def kept_flags(files_words, keep):
    """which words the current cut keeps: a word stays when its middle is inside a kept stretch of its file"""
    out = []
    for f, W in enumerate(files_words):
        spans = [(k["t0"], k["t1"]) for k in keep if k["file"] == f]
        out.append([any(a <= (w["s"] + w["e"]) / 2 < b for a, b in spans) for w in W])
    return out


# ---- edits (the review page and the assistant) --------------------------------------------------------------------------
def _span(W, t0, t1, o, dur, inside=True):
    idx = [i for i, w in enumerate(W) if w["s"] >= t0 - 0.01 and w["e"] <= t1 + 0.01]
    if not idx: return None
    a, b = idx[0], idx[-1]
    gb = W[a]["s"] - (W[a - 1]["e"] if a else 0.0); ga = (W[b + 1]["s"] if b + 1 < len(W) else dur) - W[b]["e"]
    if inside:                                     # bring back: the words with their air, never into a neighbour
        return (max(W[a]["s"] - o["pad_before"], W[a - 1]["e"] if a else 0.0), min(W[b]["e"] + o["pad_after"], W[b + 1]["s"] if b + 1 < len(W) else dur))
    return (W[a]["s"] - min(o["pad_before"], max(gb, 0) / 2), W[b]["e"] + min(o["pad_after"], max(ga, 0) / 2))


def restore(keep, W, f, t0, t1, o, dur):
    sp = _span(W, t0, t1, o, dur)
    if not sp: return keep
    a, b = sp; out, placed = [], False
    for k in keep:
        if k["file"] == f and k["t0"] <= b + 0.02 and k["t1"] >= a - 0.02:
            a, b = min(a, k["t0"]), max(b, k["t1"]); continue
        out.append(k)
    new = {"file": f, "t0": round(a, 3), "t1": round(b, 3)}
    new["text"] = " ".join(w["w"] for w in W if a <= (w["s"] + w["e"]) / 2 < b)
    pos = len(out)                                 # in time order among the stretches of the same file
    for n, k in enumerate(out):
        if k["file"] == f and k["t0"] >= b: pos = n; break
        if k["file"] > f and not any(x["file"] == f for x in out[n:]): pos = n; break
    out.insert(pos, new)
    return out


def remove(keep, W, f, t0, t1, o, dur):
    sp = _span(W, t0, t1, o, dur, inside=False)
    if not sp: return keep
    a, b = sp; out = []
    for k in keep:
        if k["file"] != f or k["t1"] <= a or k["t0"] >= b:
            out.append(k); continue
        for x0, x1 in ((k["t0"], a), (b, k["t1"])):
            if x1 - x0 >= 0.08:
                out.append({**k, "t0": round(x0, 3), "t1": round(x1, 3), "text": " ".join(w["w"] for w in W if x0 <= (w["s"] + w["e"]) / 2 < x1)})
    return out


def apply_edits(cuts, files_words, edits, o, durations):
    keep = cuts["keep"]
    for e in edits:
        f = int(e["file"]); fn = restore if e["op"] == "restore" else remove
        keep = fn(keep, files_words[f], f, float(e["t0"]), float(e["t1"]), o, durations[f])
    cuts["keep"] = keep
    return cuts


def keep_hash(cuts):
    return hashlib.sha1(json.dumps([[k["file"], k["t0"], k["t1"], k.get("hold", 0)] for k in cuts["keep"]]).encode()).hexdigest()[:16]


# ---- the render ---------------------------------------------------------------------------------------------------------
def frames(cuts, files_words, durations):
    """cuts.json -> [(file, first frame, end frame)], whole frames, neighbours of one file joined"""
    out = []
    for k in cuts["keep"]:
        f = int(k["file"]); t0, t1 = float(k["t0"]), float(k["t1"])
        hold = float(k.get("hold", 0) or 0)
        if hold > 0:                               # more air after this stretch, never into the next word
            nxt = [w["s"] for w in files_words[f] if w["s"] >= t1 - 0.01]
            t1 = min(t1 + hold, nxt[0] if nxt else durations[f], durations[f])
        a, b = round(t0 * FPS), min(round(t1 * FPS), int(durations[f] * FPS))
        if b <= a: continue
        if out and out[-1][0] == f and out[-1][1] <= a <= out[-1][2]:
            out[-1] = (f, out[-1][1], max(out[-1][2], b))
        else:
            out.append((f, a, b))
    return out


def join_audio(items, audio, cross=0.010):
    """the kept stretches end to end, with an equal-power crossfade at every join; the length stays exactly frames x 1920 samples
    (each join borrows half the fade from outside the two stretches), so picture and sound stay in sync"""
    import numpy as np
    h = max(1, int(round(cross * SR / 2)))
    ch = max(a.shape[1] for a in audio)
    def take(f, x0, x1):
        a = audio[f]; seg = np.zeros((x1 - x0, ch), np.float32)
        lo, hi = max(x0, 0), min(x1, len(a))
        if hi > lo: seg[lo - x0:hi - x0] = a[lo:hi] if a.shape[1] == ch else np.repeat(a[lo:hi, :1], ch, 1)
        return seg
    parts = [take(f, a * SPF, b * SPF) for f, a, b in items]
    t = (np.arange(2 * h, dtype=np.float32) + 0.5) / (2 * h)
    fo, fi = np.cos(t * np.pi / 2)[:, None], np.sin(t * np.pi / 2)[:, None]
    for n in range(1, len(items)):
        (f0, _, b0), (f1, a1, _) = items[n - 1], items[n]
        x, y = take(f0, b0 * SPF - h, b0 * SPF + h), take(f1, a1 * SPF - h, a1 * SPF + h)
        z = x * fo + y * fi
        parts[n - 1][-h:] = z[:h]; parts[n][:h] = z[h:]
    if not parts: return np.zeros((0, ch), np.float32)
    out = np.concatenate(parts)
    r = min(h, len(out) // 2)                      # no click at the very start and end either
    if r:
        out[:r] *= np.linspace(0, 1, r, dtype=np.float32)[:, None]; out[-r:] *= np.linspace(1, 0, r, dtype=np.float32)[:, None]
    return out


def cut_words(items, files_words):
    """the kept words on the cut's clock"""
    out, off = [], 0
    for f, a, b in items:
        t0, t1 = a / FPS, b / FPS
        for w in files_words[f]:
            if t0 <= (w["s"] + w["e"]) / 2 < t1:
                out.append({"w": w["w"], "s": round(off / FPS + w["s"] - t0, 3), "e": round(off / FPS + min(w["e"], t1) - t0, 3), "file": f, "raw_s": w["s"]})
        off += b - a
    return out


# ---- project files ------------------------------------------------------------------------------------------------------
CUT = os.path.join(config.WORK, "cut")


def raw_files():
    raw = config.PROJ.get("raw") or []
    if not raw: raise SystemExit("this project has no raw footage (project.yaml `raw:`); make one with ./fyem new <project> --raw <file or folder>")
    return [config._abs(config.PROJECT, r) for r in raw]


def sub(i): return os.path.join(CUT, f"src{i + 1}")


def load_words():
    files = raw_files(); W, D = [], []
    for i, _ in enumerate(files):
        p = os.path.join(sub(i), "words.json")
        if not os.path.exists(p): raise SystemExit("the words of the raw footage are missing: run ./fyem cut <project> first")
        d = json.load(open(p, encoding="utf-8")); W.append(d["words"]); D.append(d["duration"])
    return files, W, D


def load_cuts():
    p = os.path.join(CUT, "cuts.json")
    if not os.path.exists(p): raise SystemExit("no cut yet: run ./fyem cut <project> first")
    return json.load(open(p, encoding="utf-8"))


def save_json(path, obj):
    tmp = path + ".tmp"
    json.dump(obj, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def out_path():
    return os.path.join(config.PROJECT, f"{config.NAME}_roughcut.mov")


def _ff(*args):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *args], capture_output=True, text=True)
    if r.returncode: raise SystemExit("ffmpeg failed: " + (r.stderr or "")[-600:])


def _has_audio(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


# ---- words of one raw file: Whisper word for word + the CTC aligner -----------------------------------------------------
_MMS = {}


def _mms():
    if not _MMS:
        import torchaudio
        B = torchaudio.pipelines.MMS_FA
        _MMS["model"] = B.get_model(with_star=True).eval()          # the * token takes any sound: a number written in digits
        _MMS["dict"] = {c: i for i, c in enumerate(B.get_labels(star="*"))}
    return _MMS["model"], _MMS["dict"]


def align(wav16, tx, fixes=(), spoken=None, lang="ro"):
    """Whisper's segments (verbatim pass) -> every word timed by the aligner. A word with nothing to pronounce (a number in digits
    with no spoken form) is aligned to the wildcard token, so it gets the sound it really took. A segment the aligner cannot do keeps
    Whisper's own word times."""
    import numpy as np, soundfile as sf, torch, torchaudio
    spoken = spoken or {}
    y, sr = sf.read(wav16, dtype="float32")
    if y.ndim > 1: y = y.mean(1)
    dur = len(y) / sr
    segs = []
    for s in sorted(tx.get("segments", []), key=lambda s: s["start"]):
        text = s["text"].strip()
        for a, b in fixes: text = text.replace(a, b)
        toks = [w for w in text.split() if any(ch.isalnum() for ch in w)]
        if toks: segs.append((float(s["start"]), float(s["end"]), toks, s.get("words") or []))
    if not segs: return [], dur
    n = int(0.02 * sr); R = np.array([np.sqrt(np.mean(y[i:i + n] ** 2)) for i in range(0, max(len(y) - n, 1), n)]) if len(y) > n else np.zeros(1)
    def snap(t):
        lo, hi = int(max(0, t - 0.25) / 0.02), int(min(dur, t + 0.25) / 0.02)
        return round((lo + int(np.argmin(R[lo:hi])) + 0.5) * 0.02, 3) if hi > lo else t
    bounds = [0.0] + [snap((segs[i][1] + segs[i + 1][0]) / 2) for i in range(len(segs) - 1)] + [round(dur, 3)]
    for i in range(1, len(bounds)): bounds[i] = max(bounds[i], bounds[i - 1])
    def key(w): return re.sub(r"[.,;:?!\"]+$", "", w.lower()).strip()
    model, d = _mms()
    def roman(w):
        k = key(w); k = spoken.get(k) or (say_number(k, lang) if re.search(r"\d", k) else k)
        w = unicodedata.normalize("NFD", k.lower().replace("-", " ")); return "".join(c for c in w if c in d and c != "*") or "*"
    out = []
    for si, (s, e, words, ww) in enumerate(segs):
        t0, t1 = bounds[si], bounds[si + 1]; a, b = int(t0 * sr), int(t1 * sr)
        timed = [None] * len(words)
        try:
            toks, owner = [], []
            for j, w in enumerate(words):
                for c in roman(w): toks.append(d[c]); owner.append(j)
            if toks and b - a > 0.05 * sr:
                with torch.inference_mode(): em, _ = model(torch.from_numpy(np.ascontiguousarray(y[a:b]))[None])
                em = torch.log_softmax(em, -1)
                ali, sc = torchaudio.functional.forced_align(em, torch.tensor([toks], dtype=torch.int32), blank=0)
                spans = torchaudio.functional.merge_tokens(ali[0], sc[0].exp()); ratio = (b - a) / sr / em.shape[1]
                for j in range(len(words)):
                    ss = [sp for sp, o in zip(spans, owner) if o == j]
                    if ss: timed[j] = (round(t0 + ss[0].start * ratio, 3), round(t0 + ss[-1].end * ratio, 3), round(float(np.mean([x.score for x in ss])), 2))
                    if ss and roman(words[j]) == "*":       # the wildcard takes silence too: keep only where there is sound
                        f0, f1 = int(timed[j][0] / 0.02), max(int(timed[j][0] / 0.02) + 1, int(timed[j][1] / 0.02))
                        seg = R[int(t0 / 0.02):max(int(t1 / 0.02), int(t0 / 0.02) + 1)]
                        thr = 0.15 * float(np.percentile(seg, 90)) if len(seg) else 0.0
                        while f0 < f1 - 1 and f0 < len(R) and R[f0] < thr: f0 += 1
                        while f1 - 1 > f0 and f1 - 1 < len(R) and R[f1 - 1] < thr: f1 -= 1
                        timed[j] = (round(f0 * 0.02, 3), round(f1 * 0.02, 3), timed[j][2])
        except Exception as ex:                     # too many sounds for too little audio, ...: Whisper's own times
            print(f"  (segment {si + 1}: aligner skipped, {type(ex).__name__})", flush=True)
        if all(x is None for x in timed):
            if len(ww) == len(words):
                timed = [(round(float(x["start"]), 3), round(float(x["end"]), 3), 0.0) for x in ww]
            else:
                step = (e - s) / len(words)
                timed = [(round(s + j * step, 3), round(s + (j + 1) * step, 3), 0.0) for j in range(len(words))]
        for j, w in enumerate(words):              # nothing to pronounce: between the neighbours
            if timed[j] is None:
                prev = next((timed[k][1] for k in range(j - 1, -1, -1) if timed[k]), t0)
                nxt = next((timed[k][0] for k in range(j + 1, len(words)) if timed[k]), max(prev, t1))
                timed[j] = (round(prev, 3), round(max(prev, nxt), 3), 0.0)
            out.append({"w": w, "s": timed[j][0], "e": timed[j][1], "c": timed[j][2], "seg": si})
    out.sort(key=lambda w: (w["s"], w["e"]))
    return out, dur


def words_for(i, path):
    """transcribe + align one raw file (cached in work/cut/src<i>/, redone when the file changes)"""
    d = sub(i); w = os.path.join(d, "work"); os.makedirs(w, exist_ok=True)
    stamp = {"path": os.path.abspath(path), "size": os.path.getsize(path), "mtime": int(os.path.getmtime(path)), "language": config.LANG.get("code")}
    sp, wp = os.path.join(d, "stamp.json"), os.path.join(d, "words.json")
    if os.path.exists(wp) and os.path.exists(sp) and json.load(open(sp, encoding="utf-8")) == stamp:
        return json.load(open(wp, encoding="utf-8"))
    if not _has_audio(path): raise SystemExit(f"{os.path.basename(path)} has no sound: the rough cut needs the speech")
    print(f"  {os.path.basename(path)}: sound", flush=True)
    yaml.safe_dump({"name": f"src{i + 1}", "source": os.path.abspath(path), "profile": config.PROFILE_DIR, "language": config.LANG.get("code", "ro")},
                   open(os.path.join(d, "project.yaml"), "w", encoding="utf-8"), allow_unicode=True, sort_keys=False)
    _ff("-i", path, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_f32le", os.path.join(w, "clean16.wav"))
    _ff("-i", path, "-vn", "-ar", str(SR), "-c:a", "pcm_f32le", os.path.join(w, "audio48.wav"))
    _ff("-i", path, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", os.path.join(w, "listen.wav"))     # for the review page
    print(f"  {os.path.basename(path)}: transcribing word for word (fillers included)", flush=True)
    env = dict(os.environ, FYEM_PROJECT=d, PYTHONPATH=config.ENGINE + os.pathsep + os.environ.get("PYTHONPATH", ""))
    log = os.path.join(w, "transcribe.log")
    with open(log, "w", encoding="utf-8") as fh:
        r = subprocess.run([sys.executable, os.path.join(config.ENGINE, "transcribe.py"), "verbatim"], cwd=w, env=env, stdout=fh, stderr=subprocess.STDOUT)
    if r.returncode:
        raise SystemExit(f"transcribing {os.path.basename(path)} failed; last lines of {log}:\n" + "".join(open(log, encoding="utf-8", errors="replace").readlines()[-12:]))
    tx = json.load(open(os.path.join(w, "tx_verbatim.json"), encoding="utf-8"))
    print(f"  {os.path.basename(path)}: timing every word", flush=True)
    words, dur = align(os.path.join(w, "clean16.wav"), tx, config.FIXES, config.SPOKEN, config.LANG.get("code", "ro"))
    data = {"file": os.path.abspath(path), "duration": round(dur, 3), "words": words}
    save_json(wp, data); save_json(sp, stamp)
    return data


# ---- commands -----------------------------------------------------------------------------------------------------------
def mmss(t): return f"{int(t // 60)}:{int(t % 60):02d}"


def cmd_propose(script_path=None, fresh=False):
    files = raw_files(); os.makedirs(CUT, exist_ok=True)
    o = opts(); fillers, restarts, abandon = lang_lists()
    print(f"rough cut: {len(files)} raw file(s), language {config.LANG.get('code')}", flush=True)
    data = [words_for(i, p) for i, p in enumerate(files)]
    W, D = [x["words"] for x in data], [x["duration"] for x in data]
    sp = script_path or config.PROJ.get("script")
    script = open(config._abs(config.PROJECT, sp), encoding="utf-8").read() if sp else None
    why = propose(W, script, o, fillers, restarts, abandon)
    keep, rem = segments(W, why, o, D), removed_runs(W, why)
    raw_t = sum(D); cut_t = sum(k["t1"] - k["t0"] for k in keep)
    counts = {}
    for r in rem: counts[r["why"]] = counts.get(r["why"], 0) + 1
    short = sum(1 for f, Wf in enumerate(W) for i in range(1, len(Wf)) if not why[f][i] and not why[f][i - 1] and Wf[i]["s"] - Wf[i - 1]["e"] > o["max_pause"])
    prop = {"files": [os.path.relpath(p, config.PROJECT) for p in files], "fps": FPS, "script": bool(script), "options": o,
            "keep": keep, "removed": rem,
            "stats": {"raw": round(raw_t, 2), "cut": round(cut_t, 2), "removed": counts, "pauses_shortened": short}}
    save_json(os.path.join(CUT, "proposal.json"), prop)
    cp = os.path.join(CUT, "cuts.json")
    if os.path.exists(cp) and not fresh:
        print(f"kept your current cut ({cp}); the new proposal is in proposal.json (--fresh replaces the cut with it)")
    else:
        save_json(cp, {**prop, "note": "edit `keep` (order, t0/t1, hold: extra seconds of air after a stretch); docs/ROUGH_CUT.md"})
        rv = os.path.join(CUT, "review.json")
        if os.path.exists(rv): os.remove(rv)
    print(f"\nraw {mmss(raw_t)} -> cut {mmss(cut_t)} ({len(keep)} stretches)")
    for k, n in sorted(counts.items(), key=lambda x: -x[1]): print(f"  removed: {n} x {REASONS[k]}")
    print(f"  silences shortened: {short}")
    print("\nNEXT (assistant): read work/cut/cuts.json (keep + removed, with the reason of every cut) as an editor: check every"
          " 'repeated take' and 'false start', cut what does not earn its place, keep the personality and the jokes."
          " Then  ./fyem cut <project> --render  and  ./fyem review <project>  for the creator's approval.")


def set_status(status):
    """project.yaml `cut: {status: ...}` (and `source:` when approved), keeping the comments"""
    py = os.path.join(config.PROJECT, "project.yaml"); txt = open(py, encoding="utf-8").read()
    new, n = re.subn(r"(?m)^(cut:\s*\{\s*status:\s*)[\w-]+", lambda m: m.group(1) + status, txt)
    if not n:
        new, n = re.subn(r"(?m)^(cut:\s*\n\s+status:\s*)[\w-]+", lambda m: m.group(1) + status, txt)
    if not n:
        y = yaml.safe_load(txt) or {}; y.setdefault("cut", {})["status"] = status; new = yaml.safe_dump(y, allow_unicode=True, sort_keys=False)
    if status == "approved":
        rel = os.path.relpath(out_path(), config.PROJECT).replace("\\", "/")
        line = f'source: "{rel}"'
        new, n = re.subn(r'(?m)^source:[^\n#]*', line + "   ", new, count=1)
        if not n: new = line + "\n" + new
    tmp = py + ".tmp"; open(tmp, "w", encoding="utf-8").write(new); os.replace(tmp, py)


def cmd_render():
    files, W, D = load_words(); cuts = load_cuts(); o = opts()
    items = frames(cuts, W, D)
    if not items: raise SystemExit("the cut keeps nothing: check work/cut/cuts.json")
    import numpy as np, soundfile as sf
    w0, h0, _ = __import__("conform").probe(files[0])
    for p in files[1:]:
        w, h, _ = __import__("conform").probe(p)
        if (w > h) != (w0 > h0): raise SystemExit("the raw files mix vertical and horizontal video: one rough cut takes one orientation")
    tmp = os.path.join(CUT, "render"); os.makedirs(tmp, exist_ok=True)
    total = sum(b - a for _, a, b in items)
    print(f"rough cut: {len(items)} stretches, {mmss(total / FPS)}", flush=True)
    audio = []
    for i, p in enumerate(files):
        a48 = os.path.join(sub(i), "work", "audio48.wav")
        if not os.path.exists(a48): _ff("-i", p, "-vn", "-ar", str(SR), "-c:a", "pcm_f32le", a48)
        a, sr = sf.read(a48, dtype="float32", always_2d=True)
        if sr != SR: raise SystemExit(f"{a48}: unexpected sample rate {sr}")
        audio.append(a)
    sf.write(os.path.join(tmp, "audio.wav"), join_audio(items, audio, o["crossfade"]), SR, subtype="FLOAT")
    chunks, cur = [], []                            # one pass over a raw file per run of stretches from it
    for it in items:
        if cur and (cur[-1][0] != it[0] or len(cur) >= 300): chunks.append(cur); cur = []
        cur.append(it)
    if cur: chunks.append(cur)
    lst = []
    for n, ch in enumerate(chunks):
        sel = "+".join(f"between(n,{a},{b - 1})" for _, a, b in ch)
        out = os.path.join(tmp, f"part{n:03d}.mov")
        print(f"  picture {n + 1}/{len(chunks)}", flush=True)
        # fps= first: a phone file with a variable frame rate is made even by its timestamps, so frame n is n/25 s like the sound;
        # passthrough after: no frame is added or dropped to the chosen ones
        _ff("-i", files[ch[0][0]], "-map", "0:v:0", "-an", "-vf", f"fps={FPS},select='{sel}',setpts=round(N/{FPS}/TB)", "-fps_mode", "passthrough",
            "-c:v", "libx264", "-crf", "12", "-preset", "fast", "-pix_fmt", "yuv420p", out)
        lst.append("file '" + out.replace("\\", "/").replace("'", "'\\''") + "'")
    open(os.path.join(tmp, "list.txt"), "w", encoding="utf-8").write("\n".join(lst) + "\n")
    dst = out_path(); part = dst + ".part.mov"
    _ff("-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "list.txt"), "-i", os.path.join(tmp, "audio.wav"), "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "pcm_s24le", part)
    os.replace(part, dst)
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets",
                        "-of", "csv=p=0", dst], capture_output=True, text=True)
    got = int((r.stdout.strip() or "0").split(",")[0] or 0)
    if got != total: print(f"  WARNING: {got} frames written, {total} expected (check the raw file's frame rate)", flush=True)
    landscape = w0 > h0
    print("  a light copy for the review page", flush=True)
    _ff("-i", dst, "-vf", f"scale={'960:540' if landscape else '540:960'}:flags=bicubic", "-c:v", "libx264", "-crf", "26", "-preset", "veryfast",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", os.path.join(CUT, "preview.part.mp4"))
    os.replace(os.path.join(CUT, "preview.part.mp4"), os.path.join(CUT, "preview.mp4"))
    save_json(os.path.join(CUT, "words_cut.json"), cut_words(items, W))
    save_json(os.path.join(CUT, "render.json"), {"hash": keep_hash(cuts), "frames": total, "seconds": round(total / FPS, 2), "at": time.strftime("%Y-%m-%d %H:%M:%S"),
                                                "file": os.path.relpath(dst, config.PROJECT)})
    for f in os.listdir(tmp): os.remove(os.path.join(tmp, f))
    if ((config.PROJ.get("cut") or {}).get("status")) == "approved":
        set_status("pending")
        print("  the cut changed after it was approved: it waits for the creator's approval again (./fyem review)")
    print(f"\nrough cut: {dst} ({mmss(total / FPS)})")
    print("NEXT: ./fyem review <project>  (the creator watches it, brings back or cuts pieces, and approves it)")


def approve():
    """the creator approved the cut on the review page: it becomes the video's source"""
    cuts = load_cuts(); rj = os.path.join(CUT, "render.json")
    if not os.path.exists(rj) or json.load(open(rj, encoding="utf-8")).get("hash") != keep_hash(cuts) or not os.path.exists(out_path()):
        raise ValueError("the cut changed since the last render: apply the changes first")
    set_status("approved")
    return os.path.relpath(out_path(), config.PROJECT)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "propose":
        sp = a[a.index("--script") + 1] if "--script" in a else None
        cmd_propose(sp, "--fresh" in a)
    elif a and a[0] == "render":
        cmd_render()
    else:
        print(__doc__); raise SystemExit(2)
