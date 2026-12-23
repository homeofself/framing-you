"""Answers (onboarding.json) -> the creator's profile: style.yaml (what the engine reads) and brief.yaml (who they are, what the
assistant reads when it plans a video).

style.yaml keys the engine understands are written as they are (and checked against engine/defaults.yaml); the creator's picks that
are about *which* elements the assistant may use (layouts, doodles, mockups ...) go under `preferences:`."""
import os, re, sys, json, functools
import yaml
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import matching
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import steps as ST, taste as TS

class _D(yaml.SafeDumper):
    def ignore_aliases(self, data): return True       # write repeated colours out in full, no &id001 anchors
def dump(d): return yaml.dump(d, Dumper=_D, allow_unicode=True, sort_keys=False)

ENGINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# font id -> (regular, italic or accent, bold); files live in <profile>/fonts/
FONTS = {
    "instrument_serif": ("InstrumentSerif-Regular.ttf", "InstrumentSerif-Italic.ttf", "InstrumentSerif-Regular.ttf"),
    "fraunces": ("Fraunces-Regular.ttf", "Fraunces-Italic.ttf", "Fraunces-Bold.ttf"),
    "plus_jakarta": ("PlusJakartaSans-Bold.ttf", "PlusJakartaSans-Bold.ttf", "PlusJakartaSans-Bold.ttf"),
    "inter": ("Inter-Bold.ttf", "Inter-Bold.ttf", "Inter-ExtraBold.ttf"),
    "manrope": ("Manrope-Bold.ttf", "Manrope-Bold.ttf", "Manrope-ExtraBold.ttf"),
    "caveat": ("Caveat-Bold.ttf", "Caveat-Bold.ttf", "Caveat-Bold.ttf"),
    "geist_mono": ("GeistMono-Bold.ttf", "GeistMono-Bold.ttf", "GeistMono-Bold.ttf"),
}
FAMILY_DEFAULT = {"serif": "instrument_serif", "sans": "plus_jakarta", "mono": "geist_mono", "hand": "caveat"}
SIZE = {"s": 0.9, "m": 1.0, "l": 1.15}
# caption variant -> (captions overrides, font id or None); sizes are the engine defaults times the S/M/L factor
CAPTIONS = {
    "9:16": {"serif_words": ({}, None),
             "serif_highlight": ({"accent_style": "highlight"}, None),
             "sans_words": ({"size": 70}, "plus_jakarta"),
             "phrases": ({"mode": "phrase", "break_by": "meaning", "max_chars": 24, "max_words": 5, "size": 72, "min_size": 60, "max_width": 940}, None),
             "long_line": ({"mode": "phrase", "break_by": "meaning", "max_chars": 28, "size": 64, "min_size": 50, "max_width": 940}, None)},
    "16:9": {"lines_3_4": ({"mode": "phrase", "break_by": "meaning", "max_words": 4, "size": 58}, None),
             "phrase": ({"mode": "phrase", "break_by": "meaning", "max_words": 8, "size": 52}, None)},
}
MUSIC_LUFS = {"low": -35, "mid": -31}


def rgb(h, fallback):
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", (h or "").strip())
    return [int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4)] if m else fallback


def formats_of(a):
    return {"9:16": ["9:16"], "16:9": ["16:9"], "both": ["9:16", "16:9"]}.get(a.get("A2"), ["9:16"])


def card(a, step, fmt="all"):
    return (a.get(step) or {}).get(fmt) or {}


def apply_proposal(profile_dir, a):
    """the style the assistant proposed from the reference videos (proposal/proposal.json), item by item as the creator approved it at C17:
    an approved item {step, scope, pick | votes} becomes that step's answer"""
    pf = os.path.join(profile_dir, "proposal", "proposal.json")
    if not os.path.exists(pf): return a
    a = json.loads(json.dumps(a))
    for it in json.load(open(pf, encoding="utf-8")).get("items", []):
        if it.get("decision") != "ok" or not it.get("step"): continue
        cur = a.setdefault(it["step"], {}).setdefault(it.get("scope", "all"), {}) if isinstance(a.get(it["step"], {}), dict) else None
        if cur is None: continue
        if "pick" in it: cur["pick"] = it["pick"]
        if "votes" in it: cur["votes"] = it["votes"]
        if "extra" in it: cur["extra"] = it["extra"]
    return a


OLD_MOODS = ("calm", "warm", "drive")      # the built-in music moods of C16, removed on 21 Dec 2026 (no built-in music: only the client's own tracks)


def music_tracks(profile_dir):
    d = os.path.join(profile_dir, "music")
    return sorted(f for f in os.listdir(d) if f.lower().endswith((".wav", ".mp3", ".m4a", ".aac", ".flac", ".aif", ".aiff", ".ogg"))) if os.path.isdir(d) else []


def compile_all(profile_dir, a, taste=True):
    """returns (style dict, brief dict, warnings). taste=False leaves out what onboarding v4 adds from taste/ (the chosen direction, the
    eye-test picks, the rules): the previews compose those themselves."""
    a = apply_proposal(profile_dir, a)
    warn = []; fmts = formats_of(a); brand = a.get("A5") or {}
    fonts_dir = os.path.join(profile_dir, "fonts"); have = set(os.listdir(fonts_dir)) if os.path.isdir(fonts_dir) else set()
    # ---- fonts
    fam = card(a, "C1").get("pick") or "serif"; fid = card(a, "C2").get("pick") or FAMILY_DEFAULT.get(fam, "instrument_serif")
    own = (a.get("C2") or {}).get("all", {}).get("own_file")
    if fid == "own" and own and own in have: reg = it = bold = own
    else:
        if fid == "own": warn.append("C2: 'my own font' chosen but no file uploaded; Instrument Serif used"); fid = "instrument_serif"
        reg, it, bold = FONTS[fid]
        if reg not in have:
            warn.append(f"C2: font file {reg} is not in the profile's fonts/ folder yet; Instrument Serif used"); reg, it, bold = FONTS["instrument_serif"]
    acc_style = card(a, "C4").get("pick") or "italic"
    if acc_style == "marker": acc_style = "marker_underline"            # an older answers file
    accent_font = {"italic": it, "bold": bold}.get(acc_style, reg if acc_style == "color" else it)   # the markers draw the word in the italic accent
    style = {"name": brand.get("name") or "Your Brand", "handle": (brand.get("handle") or brand.get("name") or "yourhandle").lstrip("@"),      # shown in the phone mockup: never a placeholder
             "language": "ro" if (brand.get("language") or "ro") == "both" else (brand.get("language") or "ro"),
             "languages": ["ro", "en"] if brand.get("language") == "both" else [brand.get("language") or "ro"],
             "content_formats": fmts,
             "fonts": {"dir": "fonts", "caption_regular": reg, "caption_accent": accent_font, "doodle_regular": reg, "doodle_italic": it,
                       "ui": "PlusJakartaSans-{weight}.ttf"},
             "transcribe": {"force_language": brand.get("language") != "both"}}    # both languages: Whisper detects the language of each video
    # ---- colours
    text, accent = rgb(brand.get("color_text"), [255, 255, 255]), rgb(brand.get("color_accent"), [255, 214, 0])
    cap = {"color": text, "accent_color": accent}
    if acc_style == "highlight" or acc_style.startswith("marker_"): cap["accent_style"] = acc_style
    style["captions"] = cap
    style["marker"] = {"color": accent}; style["doodles"] = {"accent": accent}
    if brand.get("website"): style["ui"] = {"browser_url": brand["website"]}
    style["titles"] = {"sub_size": 42}          # readable on a phone (the engine's own default, 34, is kept for older profiles)
    # ---- captions per format
    per = {}
    for f in fmts:
        sel = card(a, "C3", f); var = sel.get("pick") or ("serif_words" if f == "9:16" else "lines_3_4")
        over, vfont = CAPTIONS[f].get(var, ({}, None)); over = dict(over)
        k = SIZE.get(sel.get("extra") or "m", 1.0)
        if k != 1.0 and "size" in over: over["size"] = round(over["size"] * k)
        elif k != 1.0: over["size"] = round({"9:16": 80, "16:9": 58}[f] * k)
        if vfont and vfont in FONTS and FONTS[vfont][0] in have and fid != vfont and not (a.get("C2") or {}).get("all", {}).get("pick"):
            over["_font"] = vfont      # the variant brings its own font unless a font was chosen explicitly in C2
        per[f] = over
    for f, over in per.items():
        vf = over.pop("_font", None)
        if f == "9:16":
            style["captions"].update(over)
            if vf: style["fonts"].update(caption_regular=FONTS[vf][0], caption_accent=FONTS[vf][2])
        else:
            style.setdefault("formats", {}).setdefault("16:9", {}).setdefault("captions", {}).update(over)
    # ---- photos, sound, music, rhythm
    enter = card(a, "C6").get("pick")
    if enter: style["photos"] = {"enter": enter}
    sound = a.get("C16") or {}
    pop = {"a": "pop_a.wav", "b": "pop_b.wav", "c": "pop_c.wav"}.get(sound.get("pop") or "a") or sound.get("pop_file") or "pop_a.wav"
    src, dst = os.path.join(ENGINE, "..", "profiles", "_template", "sfx", pop), os.path.join(profile_dir, "sfx", pop)
    if not os.path.exists(dst) and os.path.exists(src):                 # a profile made before the starter sounds existed
        import shutil; os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(src, dst)
    style["sound"] = {"sfx_dir": "sfx", "pop": pop}
    style["music"] = {"dir": "music", "file": None, "lufs": MUSIC_LUFS.get(sound.get("level") or "low", -35)}
    music = sound.get("music") or "none"
    if music in OLD_MOODS:
        new = "own" if music_tracks(profile_dir) else "none"
        warn.append(f"C16: the built-in music moods were removed: '{music}' becomes '{new}' (music is only the client's own tracks, in music/)"); music = new
    elif music not in ("none", "own"): music = "none"
    zoom = card(a, "C15").get("pick") or "none"
    style["rhythm"] = {"key_zoom": zoom}      # used from the rhythm stage on; "none" = off
    # ---- the assistant's preferences
    prefs = {"photos": {f: card(a, "C5", f).get("votes") or {} for f in fmts}, "doodles_motion": card(a, "C9").get("extra") or "boil",
             "pop_density": sound.get("density") or "rare", "music_choice": music,
             "title_style": card(a, "C11").get("pick") or "title_above", "cutout": card(a, "C14").get("pick") or "behind_head",
             "deliverables": (a.get("D1") or {}).get("all", {}).get("multi") or ["mp4_captions", "mp4_clean", "xml", "srt"]}
    for step, name in (("C7", "layouts"), ("C8", "interface"), ("C9", "doodles"), ("C10", "mockups")):
        votes = card(a, step).get("votes") or {}
        prefs[name] = {k: v for k, v in votes.items()}
    fx = {o["id"] for o in ST.effect_options()}           # C13: the textured effects of engine/effects/effects.yaml (C12 maps/charts was removed)
    if fx: prefs["effects"] = {k: v for k, v in (card(a, "C13").get("votes") or {}).items() if k in fx}
    pf = os.path.join(profile_dir, "proposal", "proposal.json")      # elements the assistant designed from the reference videos and the creator approved
    if os.path.exists(pf):
        prefs["custom_elements"] = [{"name": x.get("label"), "file": x.get("element"), "why": x.get("why"), **({"front": True} if x.get("front") else {}), **({"card": True, **{k: x[k] for k in ("surface", "light", "vignette", "caption_base") if x.get(k) is not None}} if x.get("card") else {}), **({"variables": x["variables"]} if x.get("variables") else {})} for x in json.load(open(pf, encoding="utf-8")).get("items", [])
                                    if x.get("decision") == "ok" and not x.get("step")]
    style["preferences"] = prefs
    # ---- brief
    b1, b3, b7 = a.get("B1") or {}, a.get("B3") or {}, a.get("B7") or {}
    brief = {"business": b1.get("business", ""), "domain": b1.get("domain", ""), "mission": a.get("B2", ""),
             "persona": {k: b3.get(k, "") for k in ("who", "problem", "desire", "objection")},
             "platforms": a.get("B4") or [], "content_types": a.get("B5") or [],
             "tone": a.get("B6") or {}, "rhythm": b7, "cta": a.get("B8") or "", "references": [l.strip() for l in ((a.get("C0") or {}).get("links", "") if isinstance(a.get("C0"), dict) else "").splitlines() if l.strip()],
             "style_path": ((a.get("C0") or {}).get("path") if isinstance(a.get("C0"), dict) else a.get("C0")) or "examples",
             "best_videos": best_videos(profile_dir),
             "reference_metrics": (json.load(open(os.path.join(profile_dir, "refs", "summary.json"), encoding="utf-8")) if os.path.exists(os.path.join(profile_dir, "refs", "summary.json")) else None),
             "understood": matching.sentence(a)[a.get("A1") if a.get("A1") in ("ro", "en") else "ro"],
             "measured": measured(profile_dir),
             "style_priority": "references_first: the reference videos set how visuals, motion graphics, fonts and captions look; the brand book gives only the colours" if (((a.get("C0") or {}).get("path") if isinstance(a.get("C0"), dict) else a.get("C0")) == "refs") else "brand_book_first: the brand book sets fonts and colours (no reference videos given)",
             "brand_book": {"files": (a.get("A4") or {}).get("files") or [], "link": (a.get("A4") or {}).get("link") or ""},
             "strategy": None if TS.is_v4(profile_dir) and not os.path.exists(os.path.join(profile_dir, "strategy.yaml")) else "strategy.md + strategy.yaml in this profile: the assistant's personal-brand analysis of everything above (docs/STRATEGY.md). Missing = not done yet.",
             "formats": fmts, "has_brand_book": bool((a.get("A4") or {}).get("files") or (a.get("A4") or {}).get("link")),
             "test_clips": (a.get("A3") or {}).get("files") or []}
    if taste and TS.has_results(profile_dir):              # onboarding v4: the taste (taste/) on top of the cards
        over, notes = TS.style_overrides(profile_dir)
        style = TS.merge(style, over)
        brief["taste"] = TS.brief(profile_dir, a.get("A1") if a.get("A1") in ("ro", "en") else "ro")
        if notes: brief["taste"]["compiled"] = notes
        brief["style_priority"] = "taste_first: the client's chosen direction, eye-test picks and confirmed rules (taste/) set the look; the brand book gives the colours unless a rule says otherwise"
    if TS.is_v4(profile_dir):                              # the short onboarding asks nothing about the business: no empty lines about it
        for k in ("business", "domain", "mission", "persona", "platforms", "content_types", "tone", "rhythm", "cta", "references", "best_videos", "understood", "strategy", "style_path", "reference_metrics"):
            v = brief.get(k)
            if not (any(v.values()) if isinstance(v, dict) else v) or k == "style_path": brief.pop(k, None)
    warn += check_keys(style)
    return style, brief, warn


def _flat(d, p=""):
    for k, v in d.items():
        if isinstance(v, dict) and v: yield from _flat(v, p + k + ".")
        else: yield p + k


@functools.lru_cache(maxsize=1)
def _default_keys():
    with open(os.path.join(ENGINE, "defaults.yaml"), encoding="utf-8") as f: return frozenset(_flat(yaml.safe_load(f)))


def check_keys(style):
    """every engine key we write must exist in defaults.yaml (new keys of later stages are listed in PENDING)"""
    PENDING = set(); OPTIONAL = {"captions.accent_style", "captions.max_words", "captions.min_size", "captions.highlight_ink", "captions.broll_ink"}
    SKIP = ("name", "handle", "language", "languages", "content_formats", "preferences")   # OPTIONAL: read with .get(), no default
    have = _default_keys(); out = []
    for key in _flat({k: v for k, v in style.items() if k not in SKIP}):
        k2 = re.sub(r"^formats\.[^.]+\.", "", key)
        if key in PENDING or k2 in OPTIONAL or k2 in have or key in have: continue
        out.append(f"key not in defaults.yaml: {key}")
    return out


def summary(style, brief):
    """a short human summary of the choices (shown at the end and returned to the assistant)"""
    L = []
    L.append(f"{style['name']}{'' if style['handle'] in (style['name'], 'yourhandle') else ' (@' + style['handle'] + ')'}, formats {', '.join(style['content_formats'])}, language {style['language']}")
    if brief.get("business"): L.append(f"business: {brief['business']}")
    if brief.get("mission"): L.append(f"mission: {brief['mission']}")
    p = brief.get("persona") or {}
    if p.get("who"): L.append(f"audience: {p['who']}; problem: {p.get('problem', '')}; wants: {p.get('desire', '')}; objection: {p.get('objection', '')}")
    if brief.get("platforms"): L.append("platforms: " + ", ".join(brief["platforms"]))
    if brief.get("content_types"): L.append("content: " + ", ".join(brief["content_types"]))
    if brief.get("tone"): L.append("tone (-2..2): " + ", ".join(f"{k} {v:+d}" for k, v in brief["tone"].items()))
    f = style["fonts"]; L.append(f"font {f['caption_regular']} / accent {f['caption_accent']}; captions {style['captions']}")
    if "formats" in style: L.append(f"16:9 captions {style['formats']['16:9']['captions']}")
    L.append(f"key zoom: {style['rhythm']['key_zoom']}; entrance: {style.get('photos', {}).get('enter', 'pop')}")
    return "\n".join(L)


def best_videos(profile_dir):
    """the creator's own best videos (B9): link, numbers, the hook and the script"""
    vj = os.path.join(profile_dir, "viral", "viral.json")
    out = []
    for x in (json.load(open(vj, encoding="utf-8")) if os.path.exists(vj) else []):
        if x.get("state") != "done": continue
        sc = x.get("script") or {}
        out.append({"title": x.get("title"), "url": x.get("url"), "stats": x.get("stats"), "words_per_minute": sc.get("words_per_minute"), "hook": sc.get("hook"), "script": sc.get("text")})
    return out or None


def measured(profile_dir):
    """what the engine measured on the creator's own clips (A3): speaking pace, pauses, the transcript (the creator's real words)"""
    out = []; d = os.path.join(profile_dir, "test", ".prep")
    for c in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        p = os.path.join(d, c, "prep.json")
        if os.path.exists(p):
            j = json.load(open(p, encoding="utf-8")); out.append({"clip": c, "format": j.get("fmt"), "pace": j.get("pace"), "transcript": j.get("transcript", "")[:3000]})
    return out or None


def write(profile_dir, a):
    style, brief, warn = compile_all(profile_dir, a)
    head = "# Written by `./fyem onboard`. Edit by hand or re-run `./fyem onboard --step <id>`. Keys not set here fall back to engine/defaults.yaml.\n"
    open(os.path.join(profile_dir, "style.yaml"), "w", encoding="utf-8").write(head + dump(style))
    open(os.path.join(profile_dir, "brief.yaml"), "w", encoding="utf-8").write(
        "# Who the creator is and who they talk to. The assistant reads this before it plans every video.\n" + dump(brief))
    return style, brief, warn
