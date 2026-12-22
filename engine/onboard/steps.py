"""The onboarding steps, as data: the page draws them, the server saves the answers and compile.py turns them into style.yaml + brief.yaml.
STEPS / PHASES: v3 (the page at /v3). V4_STEPS / SESSIONS: v4, the default (docs/ONBOARDING.md): three sessions that reuse the v3 steps
they need (same ids, same answers) and add their own (V1 ...).

A step: id, phase (A prep, B brief, C style, D confirm), type, title/help ({ro, en}), and by type:
  language / choice : options [{id, label, desc?}]            -> value "<option id>"
  multi             : options                                  -> value ["<id>", ...]
  text / textarea   : placeholder                              -> value "string"
  fields            : fields [{id, label, placeholder?, type?}] -> value {field: string}
  sliders           : sliders [{id, left, right}]              -> value {id: -2..2}
  upload            : kind (clip | brand), accept, multiple    -> value ["file name", ...]  (files saved in the profile folder)
  cards             : options with an example video, optional per_format (asked per chosen format), vote (da / poate / nu per card)
  summary / final   : read-only screens
A choice with "default" is preselected; "recommend" is filled by matching.py (stage 2).
Example videos: engine/onboard/examples/<step id>/<option id>.mp4 (a card without one shows a placeholder).
C13 lists the textured effects of engine/effects/effects.yaml ({id, label {ro, en}, preview}) and is hidden when that file is missing."""
import os, copy
import yaml

ENGINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EFFECTS = os.path.join(ENGINE, "effects", "effects.yaml")


def t(ro, en): return {"ro": ro, "en": en}


def effect_options(path=EFFECTS):
    """the textured effects the engine renders (engine/effects/effects.yaml), as C13 cards; [] when the file is missing"""
    if not os.path.exists(path): return []
    with open(path, encoding="utf-8") as f: y = yaml.safe_load(f) or {}
    out = []
    for e in (y if isinstance(y, list) else (y.get("effects") or [])):
        if not isinstance(e, dict) or not e.get("id"): continue
        lab = e.get("label") or e["id"]; lab = lab if isinstance(lab, dict) else {"ro": str(lab), "en": str(lab)}
        out.append({"id": str(e["id"]), "label": {"ro": lab.get("ro") or lab.get("en") or e["id"], "en": lab.get("en") or lab.get("ro") or e["id"]},
                    **({"preview": e["preview"]} if e.get("preview") else {})})
    return out


def o(id, ro, en, dro=None, den=None, **kw):
    d = {"id": id, "label": t(ro, en)}
    if dro or den: d["desc"] = t(dro or "", den or "")
    d.update(kw); return d


PHASES = [
    {"id": "A", "title": t("Pregătirea", "Getting ready"), "minutes": 5},
    {"id": "B", "title": t("Tu, mesajul și publicul", "You, your message and your audience"), "minutes": 7},
    {"id": "C", "title": t("Stilul, cu exemple", "Your style, with examples"), "minutes": 15},
    {"id": "D", "title": t("Confirmarea", "Confirming"), "minutes": 4},
]

STEPS = [
    # ---------------------------------------------------------------- A
    dict(id="A1", phase="A", type="language", title=t("Bun venit", "Welcome"),
         help=t("Motorul îți editează videoclipurile: subtitrări, poze, grafice, sunet. Acum îi spui cine ești și cum vrei să arate. Durează ~40 de minute, o singură dată. Poți închide oricând și reluăm de unde ai rămas.",
                "The engine edits your videos: captions, photos, graphics, sound. Now you tell it who you are and how you want it to look. About 40 minutes, once. You can close the page at any time and pick up where you left off."),
         question=t("În ce limbă vrei pagina?", "Which language do you want this page in?"),
         options=[o("ro", "Română", "Romanian"), o("en", "English", "English")], default="ro"),
    dict(id="A2", phase="A", type="choice", title=t("Formatul", "Format"),
         question=t("Ce fel de conținut faci?", "What kind of videos do you make?"),
         help=t("9:16 e video vertical (Reels, TikTok, Shorts). 16:9 e video lat, filmat orizontal (YouTube, LinkedIn). La 16:9 elementele se așază singure în partea liberă a cadrului.",
                "9:16 is vertical video (Reels, TikTok, Shorts). 16:9 is landscape, shot horizontally (YouTube, LinkedIn). In 16:9 the elements place themselves in the free part of the frame."),
         options=[o("9:16", "9:16 vertical", "9:16 vertical"), o("16:9", "16:9 orizontal", "16:9 landscape"),
                  o("both", "Ambele", "Both")], default="9:16"),
    dict(id="A3", phase="A", type="upload", kind="clip", accept="video/*", multiple=True, optional=True,
         title=t("Clipul tău (opțional)", "Your clip (optional)"),
         question=t("Încarcă 20–60 s în care vorbești la cameră.", "Upload 20–60 s of you talking to camera."),
         help=t("Vei vedea fiecare efect pe tine. Dacă sari peste, vezi exemplele pe clipurile mele. Îl poți încărca și mai târziu, din orice pas. Dacă faci ambele formate, încarcă câte un clip pentru fiecare.",
                "You will see every effect on yourself. If you skip, you see the examples on my clips. You can also upload it later, from any step. If you make both formats, upload one clip for each."),
         skip=t("Mai târziu", "Later")),
    dict(id="A4", phase="A", type="upload", kind="brand", accept=".pdf,image/*,.zip", multiple=True, optional=True,
         title=t("Brand book (opțional)", "Brand book (optional)"),
         question=t("Ai un brand book?", "Do you have a brand book?"),
         help=t("PDF, imagini sau un link. Dacă ai, fonturile și culorile din el au prioritate, iar pașii următori vin pre-completați.",
                "A PDF, images or a link. If you have one, its fonts and colours take priority, and the next steps come pre-filled."),
         link=t("Sau lipește un link către brand book", "Or paste a link to the brand book"), skip=t("Nu am", "I don't have one")),
    dict(id="A5", phase="A", type="fields", title=t("Brandul", "Your brand"),
         question=t("Câteva date despre tine", "A few details about you"),
         fields=[dict(id="name", label=t("Numele tău sau al brandului", "Your name or brand name"), placeholder="Your Brand"),
                 dict(id="handle", label=t("Handle (fără @)", "Handle (without @)"), placeholder="yourhandle"),
                 dict(id="language", label=t("Limba în care vorbești în clipuri", "Language you speak in your videos"), kind="select",
                       choices=[["ro", "Română"], ["en", "English"], ["both", "Ambele (română și engleză)"]]),
                 dict(id="website", label=t("Site-ul tău", "Your website"), placeholder="www.example.com"),
                 dict(id="color_text", label=t("Culoarea textului", "Text colour"), kind="color", default="#ffffff"),
                 dict(id="color_accent", label=t("Culoarea de accent", "Accent colour"), kind="color", default="#ffd600")]),
    # ---------------------------------------------------------------- B
    dict(id="B1", phase="B", type="fields", title=t("Ce faci", "What you do"),
         question=t("Ce faci, într-o frază? Ce vinzi sau oferi?", "What do you do, in one sentence? What do you sell or offer?"),
         fields=[dict(id="business", label=t("Într-o frază", "In one sentence"), kind="textarea"),
                 dict(id="domain", label=t("Domeniul", "Field"), kind="select",
                       choices=[["coaching", "Coaching / consultanță"], ["services", "Servicii"], ["product", "Produs fizic"],
                                ["software", "Software"], ["education", "Educație"], ["creative", "Creativ"],
                                ["health", "Sănătate / wellness"], ["realestate", "Imobiliare"], ["other", "Altul"]])]),
    dict(id="B2", phase="B", type="textarea", title=t("Misiunea", "Mission"),
         question=t("De ce faci asta? Ce schimbare vrei să aduci oamenilor?", "Why do you do this? What change do you want to bring to people?"),
         help=t("1–2 fraze. Din asta alege asistentul tonul și ideile pe care le subliniază.", "1–2 sentences. The assistant uses it to choose the tone and which ideas to stress.")),
    dict(id="B3", phase="B", type="fields", title=t("Publicul (persona)", "Your audience (persona)"),
         question=t("Cine e omul căruia îi vorbești?", "Who is the person you talk to?"),
         fields=[dict(id="who", label=t("Cine e (rol, etapă, vârstă aproximativă)", "Who they are (role, stage, rough age)"), kind="textarea"),
                 dict(id="problem", label=t("Ce problemă are", "Their problem"), kind="textarea"),
                 dict(id="desire", label=t("Ce își dorește", "What they want"), kind="textarea"),
                 dict(id="objection", label=t("Ce obiecție are înainte să cumpere", "Their objection before buying"), kind="textarea")]),
    dict(id="B4", phase="B", type="multi", title=t("Unde publici", "Where you publish"),
         question=t("Pe ce platforme publici?", "Which platforms do you publish on?"),
         options=[o("instagram", "Instagram", "Instagram"), o("tiktok", "TikTok", "TikTok"), o("shorts", "YouTube Shorts", "YouTube Shorts"),
                  o("youtube", "YouTube", "YouTube"), o("linkedin", "LinkedIn", "LinkedIn"), o("facebook", "Facebook", "Facebook")]),
    dict(id="B5", phase="B", type="multi", title=t("Ce fel de conținut", "Kind of content"),
         question=t("Ce tipuri de clipuri faci? Poți bifa mai multe.", "What kinds of videos do you make? Tick as many as you like."),
         options=[o("educational", "Educativ / tutoriale", "Educational / tutorials"), o("stories", "Povești personale", "Personal stories"),
                  o("opinion", "Opinie / poziționare", "Opinion / positioning"), o("behind", "Din culise", "Behind the scenes"),
                  o("cases", "Studii de caz / rezultate", "Case studies / results"), o("news", "Știri din domeniu", "Industry news"),
                  o("sales", "Vânzare / ofertă", "Sales / offers")]),
    dict(id="B6", phase="B", type="sliders", title=t("Cum vrei să fii perceput", "How you want to come across"),
         question=t("Trage fiecare glisor spre ce ți se potrivește.", "Drag each slider towards what fits you."),
         sliders=[dict(id="energy", left=t("calm", "calm"), right=t("energic", "energetic")),
                  dict(id="mood", left=t("serios", "serious"), right=t("jucăuș", "playful")),
                  dict(id="visual", left=t("minimalist", "minimal"), right=t("bogat vizual", "visually rich")),
                  dict(id="price", left=t("premium", "premium"), right=t("accesibil", "accessible")),
                  dict(id="role", left=t("expert", "expert"), right=t("prietenos", "friendly"))]),
    dict(id="B7", phase="B", type="groups", title=t("Ritmul", "Rhythm"),
         question=t("Cât de lungi sunt clipurile și cât de des apare ceva pe ecran?", "How long are your videos and how often does something appear on screen?"),
         groups=[dict(id="length", label=t("Lungimea clipurilor", "Video length"),
                      options=[o("s30", "sub 30 s", "under 30 s"), o("s60", "30–60 s", "30–60 s"), o("m3", "1–3 min", "1–3 min"), o("long", "long form", "long form")]),
                 dict(id="pace", label=t("Cât de repede vorbești", "How fast you speak"),
                      options=[o("calm", "calm", "calm"), o("normal", "normal", "normal"), o("fast", "repede", "fast")]),
                 dict(id="density", label=t("Vizualuri pe ecran", "Visuals on screen"),
                      options=[o("key", "doar pe ideile-cheie", "only on key ideas"), o("every", "la fiecare idee", "on every idea"),
                               o("always", "aproape continuu", "almost constantly")])]),
    dict(id="B8", phase="B", type="choice", title=t("Acțiunea de la final", "The final action"),
         question=t("Ce vrei să facă omul după ce vede clipul?", "What do you want people to do after watching?"),
         options=[o("follow", "Să te urmărească", "Follow you"), o("dm", "Să-ți scrie în DM", "DM you"), o("email", "Să se înscrie pe email", "Join your email list"),
                  o("site", "Să intre pe site", "Visit your site"), o("buy", "Să cumpere", "Buy"), o("none", "Niciuna", "Nothing")]),
    dict(id="B9", phase="B", type="viral", title=t("Clipurile tale care au mers cel mai bine (opțional)", "Your best-performing videos (optional)"), optional=True,
         question=t("Lipește între 5 și 30 de linkuri spre clipurile TALE care au mers cel mai bine, câte unul pe rând.", "Paste 5 to 30 links to YOUR best-performing videos, one per line."),
         help=t("Le descarc pe calculatorul tău, le transcriu și pun în documentul tău scriptul fiecăruia, cu structura lui de storytelling (hook, întrebări, întorsătură, valoare, CTA), nu subiectul. Din ele, asistentul îți face ghidul de scriptare: ce hook-uri și ce structuri merg la tine, ce cuvinte și expresii sunt ale tale. Poți să și tragi aici fișierele. Clipurile ALTOR creatori care îți plac le pui mai târziu, la pasul C0 (stilul).",
                "I download them onto your computer, transcribe them and put each script in your document with its storytelling structure (hook, questions, turn, value, call to action), not its topic. From them the assistant writes your scripting guide: which hooks and structures work for you, which words and phrases are yours. You can also drop the files here. Videos by OTHER creators that you like go later, at step C0 (style).")),
    dict(id="B10", phase="B", type="summary", title=t("Ce a înțeles motorul", "What the engine understood"),
         help=t("Verifică rezumatul. Dacă nu se potrivește, corectează pașii de mai sus înainte să mergem la stil. La final, asistentul tău analizează tot ce ai spus aici ca un strateg de brand personal: poziționare, public, pilonii de conținut, tonul, ofertele și acțiunea de la final. Primești strategia de citit și o folosește la fiecare video.",
                "Check the summary. If it doesn't fit, correct the steps above before we move on to style. At the end your assistant analyses everything you said here as a personal-brand strategist: positioning, audience, content pillars, voice, offers and the final call to action. You get the strategy to read, and it uses it on every video.")),
    # ---------------------------------------------------------------- C
    dict(id="C0", phase="C", type="stylepath", title=t("Cum îți alegem stilul?", "How do we choose your style?"),
         question=t("Alege cum vrei să stabilim identitatea vizuală.", "Choose how we set your visual identity."),
         options=[o("refs", "Din graficele și clipurile care îmi plac", "From graphics and videos I like", "Pui capturi de ecran cu grafice care îți plac (subtitrări, titluri, carduri) și, dacă vrei, linkuri la clipuri ale altor creatori. Asistentul le studiază și îți propune stilul complet, pe clipul tău. Sari peste pașii cu exemple.",
                    "Add screenshots of graphics you like (captions, titles, cards) and, if you want, links to videos by other creators. The assistant studies them and proposes your whole style, on your own clip. You skip the example steps.", default=True),
                  o("examples", "Aleg eu din exemple", "I pick from examples", "Treci prin fiecare efect (fonturi, subtitrări, poze, interfață, grafice) și alegi.",
                    "Go through every effect (fonts, captions, photos, interface, graphics) and choose.")],
         help=t("Capturile și clipurile rămân pe calculatorul tău și sunt studiate ca piese de design: litere, culori, ferestre și elemente de interfață, animații, ritmul tăieturilor. Elementele propuse sunt inspirate din ele, nu copiate.",
                "The screenshots and videos stay on your computer and are studied as design pieces: type, colours, windows and interface elements, animations, the rhythm of the cuts. The proposed elements are inspired by them, not copied.")),
    dict(id="C1", phase="C", only_path="examples", type="cards", title=t("Familia de font", "Font family"),
         question=t("Ce familie de litere ți se potrivește?", "Which kind of letters suits you?"),
         options=[o("serif", "Serif", "Serif", "elegant, editorial", "elegant, editorial", default=True), o("sans", "Sans-serif", "Sans-serif", "curat, modern", "clean, modern"),
                  o("mono", "Monospațiat", "Monospace", "tehnic", "technical"), o("hand", "Scris de mână", "Handwritten", "cald, personal", "warm, personal")]),
    dict(id="C2", phase="C", only_path="examples", type="cards", title=t("Fontul exact", "The exact font"),
         question=t("Alege fontul sau încarcă-l pe al tău.", "Pick a font or upload your own."),
         options=[o("instrument_serif", "Instrument Serif", "Instrument Serif", family="serif", default=True),
                  o("fraunces", "Fraunces", "Fraunces", family="serif"),
                  o("plus_jakarta", "Plus Jakarta Sans", "Plus Jakarta Sans", family="sans"),
                  o("inter", "Inter", "Inter", family="sans"), o("manrope", "Manrope", "Manrope", family="sans"),
                  o("caveat", "Caveat", "Caveat", family="hand"), o("geist_mono", "Geist Mono", "Geist Mono", family="mono"),
                  o("own", "Fontul meu", "My own font", "încarci un .ttf sau .otf", "upload a .ttf or .otf")], upload_option="own"),
    dict(id="C3", phase="C", only_path="examples", type="cards", per_format=True, title=t("Subtitrările", "Captions"),
         question=t("Cum arată subtitrările tale?", "What do your captions look like?"),
         options_by_format={
             "9:16": [o("serif_words", "Serif, 1–2 cuvinte sub bărbie", "Serif, 1–2 words under the chin", default=True),
                      o("serif_highlight", "Serif + highlight pe cuvântul-cheie", "Serif + highlight on the key word"),
                      o("sans_words", "Sans-serif, cuvânt cu cuvânt", "Sans-serif, word by word"),
                      o("phrases", "3–5 cuvinte, rupte după sens", "3–5 words, broken where the meaning does"),
                      o("long_line", "O linie mai lungă", "A longer line")],
             "16:9": [o("lines_3_4", "3–4 cuvinte jos", "3–4 words at the bottom", default=True),
                      o("phrase", "Frază întreagă", "Full phrase")]},
         extra=dict(id="size", label=t("Mărimea", "Size"), options=[o("s", "S (mai mic)", "S (smaller)"), o("m", "M (ca în exemple)", "M (as in the examples)", default=True), o("l", "L (mai mare)", "L (bigger)")])),
    dict(id="C4", phase="C", only_path="examples", type="cards", still=True, title=t("Accentul", "Emphasis"),
         question=t("Cum arată cuvintele subliniate?", "How do emphasised words look?"),
         options=[o("italic", "Italic", "Italic", default=True), o("bold", "Bold", "Bold"), o("color", "Culoare", "Colour"),
                  o("highlight", "Highlight (casetă)", "Highlight (box)"), o("marker_underline", "Marker: subliniere", "Marker: underline"),
                  o("marker_swipe", "Marker: evidențiere", "Marker: swipe"), o("marker_circle", "Marker: cerc", "Marker: circle", more=True),
                  o("marker_box", "Marker: chenar", "Marker: box", more=True), o("marker_wave", "Marker: linie ondulată", "Marker: wavy line", more=True)]),
    dict(id="C5", phase="C", only_path="examples", type="cards", per_format=True, vote=True, vote_default="da", title=t("Pozele și b-roll-ul", "Photos and B-roll"),
         question=t("Ce poate folosi asistentul pentru poze, clipuri și b-roll?", "What may the assistant use for photos, clips and B-roll?"),
         help=t("Un video are de obicei de toate: poze, clipuri, b-roll, animații. Toate sunt pe „da”; schimbă doar ce nu vrei. La 16:9 elementele merg automat în partea liberă a cadrului.",
                "A video usually has a bit of everything: photos, clips, B-roll, animations. All are on “yes”; change only what you don't want. In 16:9 the elements go automatically to the free part of the frame."),
         options=[o("photo_above", "Poză cu pop deasupra capului", "Photo with a pop above the head"),
                  o("photo_beside", "Poză lângă cap", "Photo beside the head"), o("broll_card", "B-roll într-un card", "B-roll in a card"),
                  o("round_clip", "Clip rotund", "Round clip"), o("broll_full", "B-roll pe tot ecranul", "Full-screen B-roll")]),
    dict(id="C6", phase="C", only_path="examples", type="cards", title=t("Intrarea elementelor", "How elements enter"),
         question=t("Cum intră și cum ies elementele?", "How do elements come in and go out?"),
         options=[o("pop", "Pop direct", "Straight pop", default=True), o("slide_blur", "Slide + blur", "Slide + blur"),
                  o("fade_blur", "Fade + blur", "Fade + blur"), o("scale_blur", "Zoom + blur", "Zoom + blur")]),
    dict(id="C7", phase="C", only_path="examples", type="cards", vote=True, title=t("Fundaluri și layout", "Backgrounds and layout"),
         question=t("Ce layouturi poate folosi asistentul?", "Which layouts may the assistant use?"),
         help=t("Poți pune fundaluri video proprii în folderul backgrounds/ al profilului.", "You can put your own background videos in the profile's backgrounds/ folder."),
         options=[o("split_dark", "Cadrul coborât + fundal negru animat", "Footage moved down + animated black background", engine='X.background(mode="split", bg="dark")'),
                  o("split_light", "Cadrul coborât + fundal alb animat", "Footage moved down + animated white background", engine='X.background(mode="split", bg="light")'),
                  o("split_video", "Cadrul coborât + video-ul tău", "Footage moved down + your own video", "un video din folderul backgrounds/", "a video from the backgrounds/ folder", engine='X.background(mode="split", bg="<file>")'),
                  o("top", "Fundal pe treimea de sus", "Background on the top third", engine='X.background(mode="top")'),
                  o("green", "Fundal în spatele tău (decupaj)", "Background behind you (cutout)", "ca un green screen, fără green screen", "like a green screen, without one", engine='X.background(mode="green")'),
                  o("broll_full", "B-roll pe tot ecranul", "Full-screen B-roll", engine="X.broll_full(...)")]),
    dict(id="C8", phase="C", only_path="examples", type="cards", vote=True, title=t("Grafice tip interfață", "Interface graphics"),
         question=t("Ferestre, notificări și texte în stil de interfață.", "Windows, notifications and text in an interface style."),
         help=t("Inspirate din designul Apple (sticlă), Android și Google, nu copiate. Toate textele se schimbă pentru fiecare video.",
                "Inspired by Apple's glass design, Android and Google, not copied. Every text changes for each video."),
         options=[o("glass_notification", "Notificare din sticlă", "Glass notification"), o("glass_search", "Căutare cu sugestii", "Search with suggestions"),
                  o("glass_widget", "Widget cu cifră care crește", "Widget with a counting number"), o("ios_alert", "Alertă cu două butoane", "Alert with two buttons"),
                  o("material_card", "Card Android", "Android card"), o("google_card", "Rezultat Google", "Google result"),
                  o("searchbar", "Bară de search care se scrie singură", "Search bar that types itself"),
                  o("macos_icons", "Iconițe macOS", "macOS icons", more=True)]),
    dict(id="C9", phase="C", only_path="examples", type="cards", vote=True, title=t("Doodle-uri și adnotări", "Doodles and annotations"),
         question=t("Ce doodle-uri poate folosi?", "Which doodles may be used?"),
         options=[o("flow", "Flux de iconițe", "Icon flow"), o("spiral", "Spirală / formă liberă", "Spiral / free shape"),
                  o("icon_list", "Listă de iconițe + contor", "Icon list + counter"), o("boxes", "Schemă cu cutii", "Box diagram"),
                  o("bubble", "Balon de vorbire", "Speech bubble"), o("hand_title", "Titlu scris de mână", "Handwritten title"),
                  o("circle", "Cerc cu marker", "Marker circle"), o("vox", "Adnotare tip Vox", "Vox-style annotation")],
         extra=dict(id="boil", label=t("Cum se mișcă", "How they move"), options=[o("boil", "Boil (ușor tremurat)", "Boil (slight wobble)", default=True), o("still", "Statice", "Still")])),
    dict(id="C10", phase="C", only_path="examples", type="cards", vote=True, title=t("Mockup-uri și social", "Mockups and social"),
         question=t("Ce mockup-uri poate folosi?", "Which mockups may be used?"),
         options=[o("browser", "Browser cu site-ul tău", "Browser with your site"), o("client_msg", "Mesaj de la client", "Client message"),
                  o("comment_dm", "Telefon: comentariu → DM", "Phone: comment → DM"), o("chat", "Conversație pe telefon", "Phone conversation"),
                  o("notifications", "Notificări", "Notifications"), o("yt_comments", "Comentarii YouTube", "YouTube comments"),
                  o("x_post", "Postare X", "X post"), o("follow_btn", "Buton de follow", "Follow button", more=True)]),
    dict(id="C11", phase="C", only_path="examples", type="cards", title=t("Titluri", "Titles"),
         question=t("Titlu și subtitlu, fără elemente grafice.", "A title and subtitle, no graphics."),
         options=[o("title_above", "Titlu + subtitlu deasupra capului (fade + blur)", "Title + subtitle above the head (fade + blur)", default=True)]),
    # C12 (maps and charts) was removed on 21 Dec 2026: the onboarding offers only what the engine renders for every client.
    dict(id="C13", phase="C", only_path="examples", type="cards", vote=True, title=t("Efecte cu textură", "Textured effects"),
         question=t("Ce efecte cu textură poate folosi asistentul?", "Which textured effects may the assistant use?"),
         options=effect_options(), effects=True),
    dict(id="C14", phase="C", only_path="examples", type="cards", title=t("Decupajul", "Cutout"),
         question=t("Unde stă cardul față de tine?", "Where does the card sit relative to you?"),
         options=[o("behind_head", "În spatele capului", "Behind the head", default=True), o("beside_head", "Lângă cap", "Beside the head")]),
    dict(id="C15", phase="C", only_path="examples", type="cards", title=t("Zoom pe ideile-cheie", "Zoom on key ideas"),
         question=t("Cum vrei să se mărească imaginea când spui o idee importantă?", "How should the picture zoom when you state an important idea?"),
         help=t("Toate sunt subtile și se aplică doar pe tăieturile care pun accent pe o idee, alese de asistent din text. Fără tranziții.",
                "All are subtle and only used on the cuts that stress an idea, picked by the assistant from the text. No transitions."),
         options=[o("none", "Fără zoom", "No zoom", default=True), o("push_in", "Push-in lent (2–4 %)", "Slow push-in (2–4 %)"),
                  o("punch_in", "Punch-in scurt (6–10 %)", "Short punch-in (6–10 %)"), o("push_return", "Push-in + revenire (6 %)", "Push-in + return (6 %)")]),
    dict(id="C16", phase="C", type="groups", title=t("Sunetul", "Sound"),
         question=t("Pop-uri și muzică.", "Pops and music."),
         help=t("Apasă ▶ ca să auzi fiecare pop. La „Al meu” încarci un fișier .wav sau .mp3. Muzica e doar a ta: pune piesele în folderul music/ al profilului (nu există muzică inclusă).",
                "Press ▶ to hear each pop. With “My own” you upload a .wav or .mp3. Music is only your own: put your tracks in the profile's music/ folder (there is no built-in music)."),
         groups=[dict(id="pop", label=t("Pop-ul", "The pop sound"), sounds={"a": "pop_a.wav", "b": "pop_b.wav", "c": "pop_c.wav"},
                      options=[o("a", "Moale", "Soft", default=True), o("b", "Bulă", "Bubble"), o("c", "Lemn", "Wood tick"), o("own", "Al meu", "My own")]),
                 dict(id="density", label=t("Cât de des", "How often"), options=[o("rare", "rar", "rarely"), o("medium", "mediu", "sometimes")]),
                 dict(id="music", label=t("Muzica", "Music"), options=[o("none", "fără muzică", "no music", default=True), o("own", "folderul meu (music/)", "my own folder (music/)")]),
                 dict(id="level", label=t("Volumul muzicii sub voce", "Music level under the voice"), options=[o("low", "foarte încet", "very quiet", default=True), o("mid", "încet", "quiet")])]),
    dict(id="C17", phase="C", type="proposal", only_path="refs", title=t("Propunerea asistentului", "Your assistant's proposal"),
         question=t("Stilul propus din clipurile care îți plac, pe clipul tău.", "The style proposed from the videos you like, on your own clip."),
         help=t("Aprobă ce îți place. La ce nu-ți place, scrie pe scurt ce ai vrea în schimb: asistentul reface propunerea.",
                "Approve what you like. For what you don't, write briefly what you'd want instead: the assistant redoes it.")),
    # ---------------------------------------------------------------- D
    dict(id="D1", phase="D", type="multi", title=t("Livrarea", "Delivery"),
         question=t("Ce primești la fiecare video?", "What do you get with every video?"),
         help=t("Fișierele se pun lângă clipul original.", "The files go next to the original clip."),
         options=[o("mp4_captions", "MP4 cu subtitrări", "MP4 with captions", default=True), o("mp4_clean", "MP4 fără subtitrări", "MP4 without captions", default=True),
                  o("xml", "XML (Premiere, DaVinci, Final Cut)", "XML (Premiere, DaVinci, Final Cut)", default=True), o("srt", "SRT", "SRT", default=True)]),
    dict(id="D2", phase="D", type="info", title=t("Testul final", "Final test"),
         help=t("Se randează 15 secunde cu tot stilul ales: pe clipul tău dacă l-ai încărcat, altfel pe clipul meu. (Disponibil într-o etapă următoare.)",
                "15 seconds are rendered with your whole style: on your clip if you uploaded one, otherwise on mine. (Available in a later stage.)")),
    dict(id="D3", phase="D", type="final", title=t("Gata", "Done"),
         help=t("Apasă „Finalizează”: se scriu fișierele de stil și asistentul îți primește rezumatul în chat. Apoi îți pregătește strategia de brand personal și, dacă ai dat clipuri de referință, elementele inspirate din ele.",
                "Press “Finish”: the style files are written and the assistant gets the summary in chat. Then it prepares your personal-brand strategy and, if you gave reference videos, the elements inspired by them.")),
]

BY_ID = {s["id"]: s for s in STEPS}


# ==================================================================================================================================
# Onboarding v4 (docs/ONBOARDING.md, docs/PLAN_V4.md §4): "understands your style better than you". Three sessions. Session 1 collects
# evidence (no style questions); the AI reads it (hand-off 1) and writes hypotheses + three directions; session 2 is the mirror, the
# directions on the client's own clip and the eye test (pairs written in hand-off 2, rules in hand-off 3); session 3 is the pilot video.
# v3 steps reused here keep their id and their answers (A1 ... B9); the facts of phase B are asked compactly in V5 and saved under
# their v3 ids, so compile.py, matching.py, strategy.py and document.py read them as before.

SESSIONS = [
    {"id": "S1", "title": t("Ce îmi arăți", "What you show me"), "minutes": 15,
     "intro": t("Nu te întreb ce stil vrei: îmi arăți ce iubești, ce scrii și cum vorbești. Din asta îți citesc gustul.",
                "I don't ask which style you want: you show me what you love, what you write and how you speak. I read your taste from that.")},
    {"id": "S2", "title": t("Oglinda și ochiul tău", "The mirror and your eye"), "minutes": 20,
     "intro": t("Îți spun ce am văzut la tine, îți arăt un storyboard pe clipul tău, apoi alegi între perechi. Prezic fiecare alegere înainte s-o faci.",
                "I tell you what I saw in you, show you a storyboard on your own clip, then you choose between pairs. I predict each choice before you make it.")},
    {"id": "S3", "title": t("Primul video", "The first video"), "minutes": 5,
     "intro": t("Primul tău video real, cu fiecare decizie explicată.", "Your first real video, with every decision explained.")},
]


def _v4(step_id, session, **over):
    s = copy.deepcopy(BY_ID[step_id]); s.pop("phase", None); s.pop("only_path", None); s["session"] = session; s.update(over); return s


FACTS = [   # compact questions, each saved under its v3 step (and field): {ask, step, field?, kind, choices?}
    dict(step="B1", field="business", kind="text", label=t("Ce faci, într-o frază", "What you do, in one sentence")),
    dict(step="B1", field="domain", kind="select", label=t("Domeniul", "Field"), choices_from=("B1", "domain")),
    dict(step="B2", kind="text", label=t("De ce o faci (1–2 fraze)", "Why you do it (1–2 sentences)")),
    dict(step="B3", field="who", kind="text", label=t("Cui îi vorbești", "Who you talk to")),
    dict(step="B3", field="problem", kind="text", label=t("Ce problemă are omul acela", "Their problem")),
    dict(step="B3", field="objection", kind="text", label=t("Ce îl oprește să cumpere", "What stops them from buying")),
    dict(step="B4", kind="multi", label=t("Unde publici", "Where you publish"), options_from="B4"),
    dict(step="B5", kind="multi", label=t("Ce fel de clipuri faci", "What kind of videos you make"), options_from="B5"),
    dict(step="B7", field="length", kind="choice", label=t("Cât de lungi sunt", "How long they are"), options_from=("B7", "length")),
    dict(step="B8", kind="choice", label=t("Ce vrei să facă omul la final", "What people should do at the end"), options_from="B8"),
    dict(step="A5", field="website", kind="text", label=t("Site-ul tău (dacă ai)", "Your website (if you have one)")),
]


def _facts():
    out = []
    for f in FACTS:
        f = dict(f)
        src = f.pop("options_from", None); ch = f.pop("choices_from", None)
        if isinstance(src, tuple): f["options"] = copy.deepcopy(next(g for g in BY_ID[src[0]]["groups"] if g["id"] == src[1])["options"])
        elif src: f["options"] = copy.deepcopy(BY_ID[src]["options"])
        if ch: f["choices"] = copy.deepcopy(next(x for x in BY_ID[ch[0]]["fields"] if x["id"] == ch[1])["choices"])
        out.append(f)
    return out


V4_STEPS = [
    # ---------------------------------------------------------------- S1: the evidence
    _v4("A1", "S1", help=t("Motorul îți editează videoclipurile. În loc să te întreb ce stil vrei, îți citesc gustul din ce îmi arăți: clipul tău, ce scrii, imaginile pe care le iubești și pe cele pe care nu le suporți, capturi cu grafice care îți plac. Trei sesiuni scurte. Poți închide oricând și reluăm de unde ai rămas.",
                           "The engine edits your videos. Instead of asking which style you want, I read your taste from what you show me: your clip, what you write, the images you love and the ones you can't stand, screenshots of graphics you like. Three short sessions. You can close the page at any time and pick up where you left off.")),
    _v4("A2", "S1"),
    dict(id="V5", session="S1", type="facts", title=t("Afacerea ta", "Your business"),
         question=t("Întâi să înțeleg ce faci și pentru cine.", "First, what you do and for whom."),
         help=t("Câteva răspunsuri scurte. Pe ele construiesc tot restul.", "A few short answers. Everything else is built on them."), asks=_facts()),
    dict(id="V15", session="S1", type="audience", title=t("Clientul tău ideal", "Your ideal customer"),
         question=t("Așa înțeleg afacerea ta. E corect?", "This is how I understand your business. Is it right?"),
         help=t("Corectează direct în căsuțe ce nu e așa. Stilul și fiecare video se construiesc pe asta.", "Fix directly in the boxes anything that isn't so. The look and every video are built on this."),
         tell=t("Am completat datele despre afacere. Rulează ./fyem strategy --profile {profile} și scrie profilul clientului meu.", "I filled in my business facts. Run ./fyem strategy --profile {profile} and write my customer profile.")),
    _v4("A3", "S1", optional=False, title=t("Clipul tău", "Your clip"),
        question=t("Încarcă 20–60 s în care vorbești la cameră, cum vorbești de obicei.", "Upload 20–60 s of you talking to camera, the way you usually talk."),
        help=t("Din el îți măsor ritmul, pauzele și cuvintele, și pe el îți arăt direcțiile și perechile din sesiunea 2. Rămâne pe calculatorul tău. Dacă faci ambele formate, încarcă câte un clip pentru fiecare.",
               "From it I measure your pace, your pauses and your words, and on it I show you the directions and the pairs of session 2. It stays on your computer. If you make both formats, upload one clip for each."),
        skip=None),
    dict(id="V1", session="S1", type="writing", kind="writing", accept=".txt,.md,.pdf,.docx", min=2,
         title=t("Ce ai scris", "What you wrote"),
         question=t("Lipește sau încarcă 2–5 texte scrise de tine: postări, newslettere, descrierea ofertei, un email către clienți.", "Paste or upload 2–5 texts you wrote: posts, newsletters, your offer page, an email to clients."),
         help=t("Din ele îți citesc vocea: cuvintele tale, cât de direct ești, ce repeți. Nu le corecta, le vreau așa cum sunt.",
                "From them I read your voice: your words, how direct you are, what you repeat. Don't polish them, I want them as they are.")),
    dict(id="V2", session="S1", type="images", kind="love", accept="image/*", min=5, max=10,
         title=t("Imagini pe care le iubești", "Images you love"),
         question=t("5–10 imagini pe care le iubești. Orice: o copertă, un afiș, o cameră, un ambalaj, o fotografie.", "5–10 images you love. Anything: a book cover, a poster, a room, packaging, a photograph."),
         help=t("Nu trebuie să aibă legătură cu video. Le măsor culorile, lumina, cât de aglomerate sunt, și caut ce au în comun.",
                "They don't need to be about video. I measure their colours, light and how busy they are, and look for what they share.")),
    dict(id="V3", session="S1", type="images", kind="dislike", accept="image/*", min=2, max=3,
         title=t("Ce nu suporți", "What you can't stand"),
         question=t("2–3 imagini sau capturi pe care nu le suporți.", "2–3 images or screenshots you can't stand."),
         help=t("De aici începe lista ta „niciodată”: ce nu va apărea în clipurile tale.", "Your “never” list starts here: what will not appear in your videos.")),
    dict(id="V16", session="S1", type="images", kind="caption", accept="image/*", min=1, max=10,
         title=t("Subtitrări care îți plac", "Captions you love"),
         question=t("5 capturi cu subtitrări care îți plac, din clipurile altora sau ale tale.", "5 screenshots of captions you love, from anyone's videos or your own."),
         help=t("Oprește clipul pe subtitrare și fă o captură. Mă uit la litere, mărime, câte cuvinte apar și unde stau.",
                "Pause the video on a caption and take a screenshot. I look at the letters, the size, how many words show and where they sit.")),
    dict(id="V4", session="S1", type="screens", kind="screenshot", accept="image/*", min=1, max=30, links=True,
         title=t("Grafice care îți plac", "Graphics you like"),
         question=t("Capturi de ecran cu grafice din clipuri care îți plac: subtitrări, titluri, carduri, ferestre, tranziții.", "Screenshots of graphics from videos you like: captions, titles, cards, windows, transitions."),
         help=t("E calea principală spre stilul tău: 3–30 de capturi. Dacă vrei, lipește și linkuri la clipurile din care sunt (opțional). Le studiez ca piese de design: elementele propuse sunt inspirate din ele, nu copiate.",
                "This is the main path to your style: 3–30 screenshots. If you want, also paste links to the videos they come from (optional). I study them as design pieces: what I propose is inspired by them, never copied.")),
    _v4("A4", "S1", title=t("Logo și brand book (opțional)", "Logo and brand book (optional)"),
        question=t("Ai un logo sau un brand book?", "Do you have a logo or a brand book?"),
        help=t("PDF, imagini sau un link. Din el iau culorile; restul vine din ce îmi arăți.", "A PDF, images or a link. I take the colours from it; the rest comes from what you show me.")),
    _v4("A5", "S1"),
    _v4("B9", "S1"),
    dict(id="V6", session="S1", type="handoff", stage="handoff1", title=t("Gata pentru azi", "Done for today"),
         question=t("Asistentul tău îți citește acum gustul.", "Your assistant is now reading your taste."),
         help=t("Spune-i asistentului tău AI (în chat): „Am terminat sesiunea 1.” El citește tot ce ai dat și scrie ce a văzut la tine și storyboard-ul tău. Când e gata, pagina trece singură la sesiunea 2 (sau închide și redeschide-o mai târziu).",
                "Tell your AI assistant (in chat): “I finished session 1.” It reads everything you gave and writes what it saw in you and your storyboard. When it's ready the page moves on to session 2 by itself (or close it and reopen it later)."),
         tell=t("Am terminat sesiunea 1 a onboarding-ului. Rulează ./fyem strategy --profile {profile} și scrie ce cere.", "I finished session 1 of the onboarding. Run ./fyem strategy --profile {profile} and write what it asks for.")),
    # ---------------------------------------------------------------- S2: the mirror, the storyboard, the eye test
    dict(id="V7", session="S2", type="mirror", title=t("Oglinda", "The mirror"),
         question=t("Ce am văzut la tine. E adevărat?", "What I saw in you. Is it true?"),
         help=t("Fiecare afirmație vine cu dovada ei. Răspunde „adevărat”, „fals” sau „adevărat, dar vreau să schimb asta”. Între timp, storyboard-ul tău se pregătește.",
                "Each statement comes with its evidence. Answer “true”, “false” or “true, but I want to change it”. Meanwhile your storyboard is being prepared.")),
    dict(id="V8", session="S2", type="board", title=t("Storyboard-ul tău", "Your storyboard"),
         question=t("Un video scurt din clipul tău, în patru scene. Alege cum arată.", "A short video from your clip, in four scenes. Choose how it looks."),
         help=t("Schimbă câte o opțiune și vezi cum se schimbă cadrele. „✦” e recomandarea mea, după clientul tău și capturile tale. „Redă” îți arată mișcarea și sunetul.",
                "Change one option at a time and watch the frames change. “✦” is what I recommend, from your customer and your screenshots. “Play” shows the movement and sound.")),
    dict(id="V9", session="S2", type="handoff", stage="handoff2", title=t("Pregătesc testul", "Preparing the test"),
         question=t("Asistentul pregătește perechile din stilul tău.", "Your assistant is preparing the pairs inside your look."),
         help=t("Spune-i asistentului: „Am ales storyboard-ul.” El scrie 15–20 de perechi și, pentru fiecare, ce crede că vei alege. Nu vezi predicțiile înainte să alegi.",
                "Tell your assistant: “I picked my storyboard.” It writes 15–20 pairs and, for each, what it thinks you will pick. You don't see the predictions before you choose."),
         tell=t("Am ales storyboard-ul în onboarding. Rulează ./fyem strategy --profile {profile} și scrie perechile.", "I picked my storyboard in the onboarding. Run ./fyem strategy --profile {profile} and write the pairs.")),
    dict(id="V10", session="S2", type="eyetest", title=t("Testul ochiului", "The eye test"),        # each pair has its own question
         help=t("Alege repede, după instinct: care e mai mult tu? Apasă pe video pentru sunet. Când nu ghicesc, te întreb de ce, într-o frază.",
                "Pick fast, by instinct: which one is more you? Turn the sound on in the video. When I guess wrong, I ask you why, in one sentence.")),
    dict(id="V11", session="S2", type="handoff", stage="handoff3", title=t("Constituția ta", "Your constitution"),
         question=t("Asistentul scrie regulile gustului tău.", "Your assistant is writing the rules of your taste."),
         help=t("Spune-i asistentului: „Am terminat testul.” El scrie regulile (când, ce, de ce), semnătura ta și lista „niciodată”, apoi desenează grafica ta din capturile tale. Durează mai mult (10–30 de minute).",
                "Tell your assistant: “I finished the test.” It writes the rules (when, what, why), your signature and the “never” list, then draws your own graphics from your screenshots. This one takes longer (10–30 minutes)."),
         tell=t("Am terminat testul ochiului. Rulează ./fyem strategy --profile {profile} și scrie regulile.", "I finished the eye test. Run ./fyem strategy --profile {profile} and write the rules.")),
    dict(id="V14", session="S2", type="elements", title=t("Grafica ta", "Your graphics"),
         question=t("Din capturile tale am desenat grafică doar pentru tine. Ce păstrăm?", "From your screenshots I drew graphics that are only yours. What do we keep?"),
         help=t("Sunt inspirate din ce ți-a plăcut, nu copiate, și le vezi pe clipul tău. Ce păstrezi folosesc în videoclipurile tale. La „altceva”, scrie ce ai vrea în schimb.",
                "They are inspired by what you liked, not copied, and you see them on your own clip. What you keep is used in your videos. For “something else”, write what you'd like instead."),
         tell=t("Vreau alte variante la grafica mea. Rulează ./fyem strategy --profile {profile} și refă ce am cerut.", "I want other versions of my graphics. Run ./fyem strategy --profile {profile} and redo what I asked for.")),
    dict(id="V12", session="S2", type="constitution", title=t("Constituția gustului tău", "Your taste constitution"),
         question=t("Asta e gustul tău, în reguli pe care orice asistent le poate aplica.", "This is your taste, in rules any assistant can apply."),
         help=t("Apasă „Finalizează”: se scriu stilul, documentul tău și constituția. Le poți descărca și da oricărui asistent AI.",
                "Press “Finish”: your style, your document and the constitution are written. You can download them and give them to any AI assistant.")),
    # ---------------------------------------------------------------- S3: the pilot video
    dict(id="V13", session="S3", type="pilot", title=t("Primul tău video", "Your first video"),
         question=t("Următorul pas: primul video real.", "Next: your first real video."),
         help=t("Dă-i asistentului primul tău clip filmat. Îl editează cu gustul tău și scrie lângă el `decisions.md`: fiecare decizie, cu regula din care vine. Apoi îl vezi în pagina de revizuire (`./fyem review <proiect>`): aprobi, sau spui ce nu e tu, și regula se corectează.",
                "Give your assistant your first filmed clip. It edits it with your taste and writes `decisions.md` next to it: every decision, with the rule it comes from. Then you watch it on the review page (`./fyem review <project>`): approve it, or say what isn't you, and the rule gets corrected.")),
]

V4_BY_ID = {s["id"]: s for s in V4_STEPS}


def steps_v4():
    """the v4 steps as the page gets them (C13 and the effects are v3-only)"""
    return copy.deepcopy(V4_STEPS)
