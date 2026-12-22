"""The creator's document: everything they filled in (every question with its answer, in words), how they speak (their uploaded clip),
the scripts of their best videos, the videos they like, the style they chose, and at the top the brief for an AI assistant: analyse all of
it as a personal-brand strategist and write the video identity and the scripting guide (hooks, their own words, structures, CTAs).

The creator downloads it at the end of the onboarding (Markdown, or a .zip with the reference images) and can give it to any AI assistant.
The assistant of this repo reads the same text through `./fyem strategy` (with the local file paths added).

Onboarding v4 (a profile with taste/): the taste constitution comes right after the brief (signature, rules, never list, look and sound),
then what the creator showed (screenshots; in older profiles also their writing, images and the mirror), then the rest as in v3.

    build(profile, lang="ro", local=False) -> markdown text
    zip_bytes(profile, lang) -> a .zip with the document + the reference and viral sheets (+ the taste files and evidence sheets)"""
import os, io, json, time, zipfile
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
import steps as ST
import taste as TS

BRIEF4 = {"ro": """## Pentru asistentul tău AI (citește asta întâi)

Acesta e stilul meu video: cum arată și cum sună clipurile mele. E ales de mine pe clipul meu, verificat în testul ochiului și scris ca
reguli „când X, fă Y, pentru că Z”. Aplică-l la fiecare video: eu sunt pe primul plan, grafica stă în spatele meu sau deasupra capului,
textul din față stă sub bărbie. Spune ce regulă ai folosit la fiecare decizie, iar o regulă „în test” încearc-o și întreabă-mă. Nu face
nimic din lista „Niciodată” și nu inventa cifre, citate sau imagini realiste făcute cu AI.
""", "en": """## For your AI assistant (read this first)

This is my video style: how my videos look and sound. I chose it on my own clip, checked it in the eye test, and it is written as rules
“when X, do Y, because Z”. Apply it to every video: I come first, graphics stand behind me or above my head, text in front stays below the
chin. Say which rule each decision comes from, and try a “testing” rule and ask me. Never do anything on the “Never” list, and never invent
figures, quotes or realistic AI-generated pictures.
"""}


def _taste(profile, lang, local, a):
    """the v4 sections: the constitution, what I showed, the mirror"""
    import compile as CP
    ro = lang == "ro"; L = []
    r = TS.rules(profile)
    if r and not TS.validate_rules(r, profile):
        L += TS.constitution(profile, lang, CP.compile_all(profile, a)[0])
    idx = TS.index(profile, False).get("items", [])
    ev = [x for x in idx if x["kind"] in TS.KINDS]
    if ev:
        L += ["## " + ("Ce am arătat" if ro else "What I showed"), ""]
        for x in [x for x in ev if x["kind"] == "writing"]:
            txt = ""
            if x.get("text_file") and os.path.exists(os.path.join(profile, x["text_file"])):
                with open(os.path.join(profile, x["text_file"]), encoding="utf-8") as f: txt = f.read().strip()
            L += [f"### {x['id']} · {x['name']}", "", "> " + "\n> ".join(txt[:2500].splitlines()) + (" […]" if len(txt) > 2500 else ""), ""]
        lab = {"love": "Iubesc" if ro else "I love", "dislike": "Nu suport" if ro else "I can't stand", "caption": "Subtitrări care îmi plac" if ro else "Captions I like", "screenshot": "Capturi din videoclipuri care îmi plac" if ro else "Screenshots of videos I like"}
        for kind in ("love", "dislike", "caption", "screenshot"):
            xs = [x for x in ev if x["kind"] == kind]
            if not xs: continue
            L += [f"**{lab[kind]}:**", ""]
            for x in xs:
                m = x.get("measures") or {}
                where = os.path.join(profile, x["file"]) if local else (f"evidence/{TS.FOLDER[kind]}/{os.path.basename(x['thumb'])}" if x.get("thumb") else x["name"])
                L.append(f"- {x['id']} `{where}`" + (f" — {' '.join(h for h, _ in m.get('palette', []))}" if m else ""))
            L.append("")
        sh = TS.index(profile, False).get("sheets") or {}
        if sh: L += [("_Foile de contact sunt în arhiva .zip (folderul evidence/)._" if ro else "_The contact sheets are in the .zip (folder evidence/)._") if not local
                     else " · ".join(f"`{os.path.join(profile, v['file'])}`" for v in sh.values()), ""]
    h = TS.load(TS.tfile(profile, "hypotheses.yaml"), {}) or {}
    st = [x for x in h.get("statements") or [] if isinstance(x, dict) and x.get("answer")]
    if st:
        word = {"true": "adevărat" if ro else "true", "false": "fals" if ro else "false", "change": "adevărat, dar vreau să schimb" if ro else "true, but I want to change it"}
        L += ["## " + ("Oglinda (ce a văzut asistentul la mine)" if ro else "The mirror (what the assistant saw in me)"), ""]
        L += [f"- **{word.get(x['answer'], x['answer'])}** — {TS._t(x.get('text'), lang)}" + (f" _({x['note']})_" if x.get("note") else "") for x in st] + [""]
    return L

VOTE = {"ro": {"da": "da", "poate": "poate", "nu": "niciodată"}, "en": {"da": "yes", "poate": "maybe", "nu": "never"}}
SCOPE = {"all": "", "9:16": "9:16: ", "16:9": "16:9: "}


def t(x, lang):
    if isinstance(x, dict): return x.get(lang) or x.get("ro") or ""
    return x or ""


def _opt(step, oid, lang, scope=None):
    opts = (step.get("options_by_format") or {}).get(scope) or step.get("options") or [o for v in (step.get("options_by_format") or {}).values() for o in v]
    o = next((o for o in opts if o["id"] == oid), None)
    return t(o["label"], lang) if o else str(oid)


def answer_text(step, v, lang="ro"):
    """an answer as words (labels, not ids)"""
    ty = step["type"]
    if v in (None, "", [], {}): return None
    if ty in ("language", "choice"): return _opt(step, v, lang)
    if ty == "multi":
        ids = v.get("all", {}).get("multi", []) if isinstance(v, dict) else v
        return ", ".join(_opt(step, i, lang) for i in ids) or None
    if ty in ("text", "textarea", "viral"): return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    if ty == "fields":
        out = []
        for f in step["fields"]:
            x = (v or {}).get(f["id"])
            if x in (None, ""): continue
            if f.get("choices"): x = dict(f["choices"]).get(x, x)
            out.append(f"{t(f['label'], lang)}: {x}")
        return "; ".join(out) or None
    if ty == "sliders":
        out = []
        for sl in step["sliders"]:
            x = int((v or {}).get(sl["id"], 0)); L, R = t(sl["left"], lang), t(sl["right"], lang)
            word = {-2: f"clar {L}", -1: f"mai degrabă {L}", 0: "la mijloc", 1: f"mai degrabă {R}", 2: f"clar {R}"} if lang == "ro" else \
                   {-2: f"clearly {L}", -1: f"rather {L}", 0: "in the middle", 1: f"rather {R}", 2: f"clearly {R}"}
            out.append(f"{L} ↔ {R}: {word[x]} ({x:+d})")
        return "; ".join(out)
    if ty == "groups":
        return "; ".join(f"{t(g['label'], lang)}: {_opt(dict(options=g['options']), (v or {}).get(g['id']), lang)}" for g in step["groups"] if (v or {}).get(g["id"]))
    if ty == "upload":
        v = v or {}; parts = []
        if v.get("files"): parts.append(", ".join(v["files"]))
        if v.get("link"): parts.append(v["link"])
        if v.get("skipped") and not parts: parts.append("—")
        return "; ".join(parts) or None
    if ty == "cards":
        out = []
        for scope, cur in (v or {}).items():
            pre = SCOPE.get(scope, scope + ": ")
            if step.get("vote"):
                vs = cur.get("votes") or {}
                groups = {k: [_opt(step, o, lang, scope) for o, x in vs.items() if x == k] for k in ("da", "poate", "nu")}
                out.append(pre + "; ".join(f"{VOTE[lang][k]}: {', '.join(g)}" for k, g in groups.items() if g))
            elif cur.get("pick"):
                x = _opt(step, cur["pick"], lang, scope)
                if cur.get("extra") and step.get("extra"): x += f" ({t(step['extra']['label'], lang)} {_opt(dict(options=step['extra']['options']), cur['extra'], lang)})"
                if cur.get("own_file"): x += f" — {cur['own_file']}"
                out.append(pre + x)
        return " | ".join(o for o in out if o.strip()) or None
    if ty == "stylepath": return _opt(step, (v or {}).get("path"), lang) if isinstance(v, dict) else _opt(step, v, lang)
    return json.dumps(v, ensure_ascii=False)


BRIEF = {"ro": """## Pentru asistentul tău AI (citește asta mai întâi)

Ești strategul de brand personal și scenaristul acestui antreprenor. Mai jos e tot ce a spus despre el, cum vorbește, scripturile clipurilor
lui care au mers cel mai bine, clipurile care îi plac și stilul vizual ales. Analizează-le ca un strateg, pe dovezi: citează-i cuvintele,
spune clar ce e dedus, fără sfaturi generice care s-ar potrivi oricui. Scrie în limba lui.

Livrează:

1. **Identitatea video:** poziționarea într-o frază („Pentru [cine] care [problema], [nume] e [categoria] care [promisiunea], pentru că
   [diferența]”), publicul (situație, dureri, dorințe, obiecția dinainte de cumpărare, cât de conștient e de problemă), 3–5 piloni de
   conținut cu subiecte concrete, tonul (adjective, ce să facă, ce să evite), ofertele și acțiunea de la final pe fiecare platformă, mesajele-
   cheie pe care orice video le întărește, ce înseamnă toate astea vizual (ce merită subliniat pe ecran, ce grafice dovedesc ceva pentru
   publicul lui), riscurile și contradicțiile.
2. **Ghidul de scriptare:** din scripturile clipurilor care au mers analizează **structura de storytelling, nu subiectul**: ce tip de hook
   deschide (întrebare, afirmație îndrăzneață, „tu”, cifră, poveste), în câte secunde, dacă deschide o buclă și când o închide, unde e
   întorsătura, când vine prima valoare, cum se construiește tensiunea, unde e CTA-ul; tabelul „Ce face fraza” de la fiecare clip e un prim
   pas automat, verifică-l. Scoate de aici 2–3 structuri care se repetă la clipurile care au mers. Apoi lungimea și ritmul (cuvinte pe minut), cuvintele și expresiile lui personale (de păstrat), cuvintele de
   evitat, cum formulează acțiunea de final; apoi 10–15 hook-uri noi în vocea lui, legate de piloni, și 3 șabloane de script cu un exemplu
   scris pentru fiecare.

3. **Identitatea vizuală** (dacă am pus clipuri ale altor creatori): studiază-le după ghidul din secțiunea lor (copy, scripturi, formule de
   storytelling, vizualuri, tipuri de cadre, elemente grafice, screenshot-uri, fonturi, subtitrări, paletă) și propune-mi stilul: fonturile,
   subtitrările, cuvântul-cheie scos în evidență, paleta, tipurile de cadre, elementele grafice și cum intră, ritmul; plus 3–5 elemente
   grafice originale, inspirate din ele, nu copiate.

La final, pune-i 3–5 întrebări unde informația lipsește sau se contrazice.
""", "en": """## For your AI assistant (read this first)

You are this entrepreneur's personal-brand strategist and scriptwriter. Below is everything they said about themselves, how they speak, the
scripts of their best-performing videos, the videos they like and the visual style they chose. Analyse it as a strategist, from evidence:
quote their words, mark what you infer, no generic advice that would fit anyone. Write in their language.

Deliver:

1. **The video identity:** a one-line positioning ("For [who] who [problem], [name] is the [category] that [promise], because [difference]"),
   the audience (situation, pains, desires, the objection before buying, how aware they are of the problem), 3–5 content pillars with
   concrete topics, the voice (adjectives, do, don't), the offers and the call to action per platform, the key messages every video
   reinforces, what all this means visually (what to emphasise on screen, which graphics prove a point to this audience), risks and
   contradictions.
2. **The scripting guide:** from the scripts of the videos that worked, analyse the **storytelling structure, not the topic**: which kind of hook
   opens (question, bold claim, “you”, number, story), in how many seconds, whether it opens a loop and when it closes it, where the turn is,
   when the first value comes, how tension builds, where the call to action is; the “What it does” table of each video is an automatic first
   pass, check it. Extract the 2–3 structures that repeat in the videos that worked. Then length and pace (words per minute), their own words and phrases (keep them), words to avoid, how
   they phrase the call to action; then 10–15 new hooks in their voice tied to the pillars, and 3 script templates with a written example each.

3. **The visual identity** (if I gave videos by other creators): study them with the guide in their section (copy, scripts, storytelling
   formulas, visuals, shot types, graphic elements, screenshots, fonts, captions, palette) and propose my style: fonts, captions, how the key
   word is emphasised, palette, shot types, graphic elements and how they enter, pace; plus 3–5 original graphic elements inspired by them, not copied.

End with 3–5 questions where information is missing or contradicts itself.
"""}


GUIDE = {"ro": """**Ghid pentru asistent: cum studiezi aceste clipuri.** Sunt clipuri ale altor creatori, alese de mine pentru stilul lor. Pentru fiecare ai
linkul, cifrele, screenshot-urile (în arhivă), scriptul transcris și structura lui. Studiază-le pe rând, apoi împreună, și notează ce au în comun:

1. **Copy-ul și scripturile:** cum sună primele cuvinte, lungimea frazelor, cum se adresează privitorului, cuvintele care revin, cum formulează acțiunea de final.
2. **Formulele de storytelling:** tipul de hook, buclele deschise și când se închid, întorsătura, când vine valoarea, cum se termină (tabelul „Ce face fraza”).
3. **Vizualurile și tipurile de cadre:** cadre largi sau strânse, vorbitorul centrat sau lateral, B-roll, ecrane filmate, cât de des se schimbă cadrul.
4. **Elementele grafice:** cum arată ferestrele, cardurile, săgețile, iconițele, screenshot-urile din video și cum intră și ies (în screenshot-uri și în foaia cu momentele de mișcare).
5. **Fonturile și subtitrările:** familia de litere, grosimea, mărimea, poziția pe ecran, câte cuvinte pe rând, cum e scos în evidență cuvântul-cheie.
6. **Paleta de culori:** culorile dominante (codurile de mai jos) și cum sunt folosite pentru accent.

Apoi propune-mi un stil care **se inspiră** din ce au în comun, adaptat la publicul meu. **Aceste clipuri contează mai mult decât brand book-ul meu:** felul în care arată vizualurile, motion graphics-ul, fonturile, subtitrările și ritmul vin din ele; din brand book împrumuți **doar culorile**.
**Nu copia:** fără logo-urile, personajele, layout-urile-semnătură sau textele lor; schimbă formele, literele, mișcările și cuvintele.""",
         "en": """**Guide for the assistant: how to study these videos.** These are videos by other creators, chosen for their style. For each you have the link,
the numbers, the screenshots (in the archive), the transcribed script and its structure. Study them one by one, then together, and write down what they share:

1. **Copy and scripts:** how the first words sound, sentence length, how they address the viewer, recurring words, how they phrase the call to action.
2. **Storytelling formulas:** the kind of hook, open loops and when they close, the turn, when the value comes, how it ends (the “What it does” table).
3. **Visuals and shot types:** wide or tight, the speaker centred or to the side, B-roll, screen recordings, how often the shot changes.
4. **Graphic elements:** what the windows, cards, arrows, icons and on-screen screenshots look like and how they enter and leave (screenshots and the motion sheet).
5. **Fonts and captions:** typeface family, weight, size, position on screen, words per line, how the key word is emphasised.
6. **Colour palette:** the dominant colours (the codes below) and how they are used for emphasis.

Then propose a style **inspired** by what they share, adapted to my audience. **These videos count for more than my brand book:** how the visuals, the motion graphics, the fonts, the captions and the pace look comes from them; from the brand book you borrow **only the colours**.
**Do not copy:** no logos, characters, signature layouts or texts of theirs; change the shapes, the type, the motion and the words."""}


def _script(profile, kind, x, lang, local):
    """the hook, the storytelling structure (an automatic first pass) and the script of one video"""
    ro = lang == "ro"; sc = x.get("script") or {}; out = []
    if sc.get("hook"): out += [f"**Hook ({'prima frază' if ro else 'first line'}):** {sc['hook']}", ""]
    tj = os.path.join(profile, kind, x["id"] + ".transcript.json"); stc = None
    if os.path.exists(tj):
        import refs as RFM
        stc = RFM.structure(json.load(open(tj, encoding="utf-8")).get("segments", []))
    if stc:
        lab = RFM.LABELS[lang]
        out += [f"**{'Structura (automat, primul pas: analizeaz-o mai departe)' if ro else 'Structure (automatic first pass: analyse it further)'}:** "
                + (f"hook {stc['hook_seconds']} s · {stc['sentences']} {'fraze' if ro else 'sentences'} · {stc['words_per_sentence']} {'cuvinte/frază' if ro else 'words/sentence'} · "
                   f"{stc['questions']} {'întrebări' if ro else 'questions'} · {stc['turns']} {'întorsături' if ro else 'turns'} · "
                   f"{stc['you_address']}× {'„tu”' if ro else '“you”'} · " + (f"{'prima valoare la' if ro else 'first value at'} {stc['first_value_at']} s · " if stc['first_value_at'] is not None else "")
                   + (f"CTA {'la' if ro else 'at'} {stc['cta_at']} %" if stc['cta_at'] is not None else ("fără CTA" if ro else "no CTA"))), ""]
        out += [f"| {'Moment' if ro else 'Time'} | {'Ce face fraza' if ro else 'What it does'} | {'Textul' if ro else 'Text'} |", "|---|---|---|"]
        out += [f"| {b['start']}–{b['end']} s | {lab[b['beat']]} | {b['text'].replace('|', '/')} |" for b in stc["beats"]] + [""]
    elif sc.get("text"):
        out += ["**Script:**", "", "> " + sc["text"].strip(), ""]
    if local and x.get("sheets"): out += [f"(sheets: {', '.join(os.path.join(profile, kind, s) for s in x['sheets'])})", ""]
    return out


def build(profile, lang="ro", local=False):
    f = os.path.join(profile, "onboarding.json")
    a = json.load(open(f, encoding="utf-8"))["answers"] if os.path.exists(f) else {}
    name = (a.get("A5") or {}).get("name") or os.path.basename(profile.rstrip("/"))
    ro = lang == "ro"
    L = [f"# {'Identitatea mea video' if ro else 'My video identity'}: {name}", f"_{time.strftime('%Y-%m-%d')} · Framing You Editing Machine_", "", (BRIEF4 if TS.is_v4(profile) else BRIEF)[lang]]
    if TS.has_evidence(profile): L += _taste(profile, lang, local, a)
    path = (a.get("C0") or {}).get("path") if isinstance(a.get("C0"), dict) else a.get("C0")
    def section(title, ids):
        rows = []
        for s in ST.STEPS:
            if s["id"] not in ids or s["id"] not in a: continue
            if s.get("only_path") and path and s["only_path"] != path: continue
            x = answer_text(s, a[s["id"]], lang)
            if x: rows.append(f"**{s['id']} · {t(s['title'], lang)}** — _{t(s.get('question'), lang) or t(s['title'], lang)}_\n\n{x}\n")
        if rows: L.extend([f"## {title}", ""] + rows)
    section(("Detalii" if ro else "Details") if TS.is_v4(profile) else "Despre mine" if ro else "About me", {"A2", "A5", "B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8"})
    # how they speak: their uploaded clip
    pd = os.path.join(profile, "test", ".prep"); clips = []
    for c in sorted(os.listdir(pd)) if os.path.isdir(pd) else []:
        p = os.path.join(pd, c, "prep.json")
        if os.path.exists(p): clips.append((c, json.load(open(p, encoding="utf-8"))))
    if clips:
        L += ["## " + ("Cum vorbesc (clipul meu de test)" if ro else "How I speak (my test clip)"), ""]
        for c, j in clips:
            pc = j.get("pace") or {}
            L += [f"**{c}** — {pc.get('words_per_minute', '?')} {'cuvinte pe minut' if ro else 'words per minute'}, {pc.get('pauses_over_0_6s', '?')} {'pauze mai lungi de 0,6 s' if ro else 'pauses over 0.6 s'}", "",
                  "> " + (j.get("transcript") or "").strip(), ""]
    # the scripts of their best videos
    vj = os.path.join(profile, "viral", "viral.json")
    vir = [x for x in (json.load(open(vj, encoding="utf-8")) if os.path.exists(vj) else []) if x.get("state") == "done"]
    if vir:
        L += ["## " + ("Clipurile mele care au mers cel mai bine (scripturile)" if ro else "My best-performing videos (the scripts)"), ""]
        for i, x in enumerate(vir, 1):
            st, sc, m = x.get("stats") or {}, x.get("script") or {}, x.get("metrics") or {}
            facts = [f"{st['view_count']:,} {'vizualizări' if ro else 'views'}".replace(",", ".") if st.get("view_count") else None,
                     f"{st['like_count']:,} like-uri".replace(",", ".") if st.get("like_count") else None,
                     f"{st['comment_count']} {'comentarii' if ro else 'comments'}" if st.get("comment_count") else None,
                     f"{m.get('duration')} s", f"{sc.get('words_per_minute')} {'cuvinte/min' if ro else 'words/min'}" if sc.get("words_per_minute") else None,
                     ]   # no cuts/min here: scene detection misses the jump cuts of a talking head
            L += [f"### {i}. {x.get('title') or x.get('url') or x.get('file')}", (x.get("url") or ""), "", " · ".join(f for f in facts if f), ""]
            L += _script(profile, "viral", x, lang, local)
    # the videos they like (other creators): everything to study, and the guide for studying it
    rj = os.path.join(profile, "refs", "refs.json")
    refs = [x for x in (json.load(open(rj, encoding="utf-8")) if os.path.exists(rj) else []) if x.get("state") == "done"]
    if refs or path == "refs":
        L += ["## " + ("Clipurile altor creatori care îmi plac" if ro else "Videos by other creators that I like"), "", GUIDE[lang], ""]
        sj = os.path.join(profile, "refs", "summary.json")
        if os.path.exists(sj):
            sm = json.load(open(sj, encoding="utf-8")); L += [f"**{'Media lor' if ro else 'Across them'}:** {sm['mean_shot_s']} s/{'plan' if ro else 'shot'}, {sm['cuts_per_minute']} {'schimbări de cadru/min' if ro else 'scene changes/min'}, "
                                            f"{'paleta comună' if ro else 'shared palette'} {' '.join(sm['palette'])}", ""]
        for i, x in enumerate(refs, 1):
            m, st = x.get("metrics") or {}, x.get("stats") or {}
            facts = [x.get("uploader"), m.get("format"), f"{m.get('duration')} s", f"{m.get('mean_shot_s')} s/{'plan' if ro else 'shot'}",
                     f"{st['view_count']:,} {'vizualizări' if ro else 'views'}".replace(",", ".") if st.get("view_count") else None,
                     f"{'paletă' if ro else 'palette'} {' '.join(h for h, _ in m.get('palette', []))}"]
            L += [f"### R{i}. {x.get('title') or x.get('file')}", x.get("url") or "", "", " · ".join(f for f in facts if f), ""]
            shots = x.get("shots") or []
            if shots:
                where = os.path.join(profile, "refs", x["id"]) if local else f"refs/{x['id']}/"
                L += [f"**{'Screenshot-uri' if ro else 'Screenshots'} ({len(shots)}):** `{where}` — " + ", ".join(shots), ""]
            if local and x.get("file"): L += [f"**Video:** {os.path.join(profile, 'refs', x['file'])}", ""]
            L += _script(profile, "refs", x, lang, local)
        if not local: L += [("_Screenshot-urile și foile de cadre sunt în arhiva .zip a documentului (folderul refs/). Clipurile întregi sunt pe calculatorul meu, dacă ai nevoie de ele._" if ro
                             else "_The screenshots and frame sheets are in the document's .zip (folder refs/). The full videos are on my computer if you need them._"), ""]
    section("Alegerile mele de stil" if ro else "My style choices", {f"C{i}" for i in range(1, 18)})
    section("Livrarea" if ro else "Delivery", {"D1"})
    if local and (not TS.is_v4(profile) or [x for x in (os.listdir(os.path.join(profile, "brand")) if os.path.isdir(os.path.join(profile, "brand")) else []) if not x.startswith(".")]):
        bd = os.path.join(profile, "brand"); files = sorted(x for x in os.listdir(bd) if not x.startswith(".")) if os.path.isdir(bd) else []
        L += ["## Brand book (read these files)", "", ("Regulă: dacă există clipuri de referință (C0), ele conduc stilul vizual și motion graphics; din brand book iei doar culorile." if ro else "Rule: if there are reference videos (C0), they lead the visual style and the motion graphics; from the brand book take only the colours."), ""] + [f"- {os.path.join(bd, x)}" for x in files] + ([] if files else ["- (none)"])
        if (a.get("A4") or {}).get("link"): L.append(f"- link: {a['A4']['link']}")
    elif (a.get("A4") or {}).get("files") or (a.get("A4") or {}).get("link"):
        L += ["## Brand book", "", ("Am un brand book: îl atașez separat." if ro else "I have a brand book: I attach it separately"), ""]
    return "\n".join(L).rstrip() + "\n"


def file_name(lang): return "identitatea-mea-video.md" if lang == "ro" else "my-video-identity.md"


def write(profile, lang="ro"):
    doc = build(profile, lang)
    with open(os.path.join(profile, file_name(lang)), "w", encoding="utf-8") as f: f.write(doc)
    return doc


def zip_bytes(profile, lang="ro"):
    buf = io.BytesIO(); doc = build(profile, lang)
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(file_name(lang), doc)
        for kind in ("refs", "viral"):
            d = os.path.join(profile, kind)
            for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
                fp = os.path.join(d, f)
                if f.endswith(".jpg"): z.write(fp, f"{kind}/{f}")
                elif os.path.isdir(fp):                                   # the separate screenshots of each video
                    for g in sorted(os.listdir(fp)):
                        if g.endswith(".jpg"): z.write(os.path.join(fp, g), f"{kind}/{f}/{g}")
        bd = os.path.join(profile, "brand")
        for f in sorted(os.listdir(bd)) if os.path.isdir(bd) else []:
            if not f.startswith("."): z.write(os.path.join(bd, f), f"brand/{f}")
        td = os.path.join(profile, "taste")                                # v4: the taste files and the evidence sheets
        for f in sorted(os.listdir(td)) if os.path.isdir(td) else []:
            if f.endswith(".yaml"): z.write(os.path.join(td, f), f"taste/{f}")
        ed = os.path.join(td, "evidence")
        for f in sorted(os.listdir(ed)) if os.path.isdir(ed) else []:
            if f.endswith("_sheet.jpg"): z.write(os.path.join(ed, f), f"evidence/{f}")
        for kind in TS.KINDS:
            th = os.path.join(TS.kind_dir(profile, kind), ".thumbs")
            for f in sorted(os.listdir(th)) if os.path.isdir(th) else []: z.write(os.path.join(th, f), f"evidence/{TS.FOLDER[kind]}/{f}")
    return buf.getvalue()
