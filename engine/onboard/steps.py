"""The onboarding steps, as data: the page draws them, the server saves the answers and compile.py turns them into style.yaml + brief.yaml.
STEPS / PHASES: v3 (the page at /v3). V4_STEPS / SESSIONS: v4, the default (docs/ONBOARDING.md): four short
steps about the video only (details, look, eye test, finish), then one more for their own graphics. Answers keep their v3 ids.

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
# Onboarding v4 (docs/ONBOARDING.md): short, and only about the video. The creator's files come first (./fyem materials: a clip, screenshots
# of videos they like, their logo or colours), the AI studies them before the page opens (one hand-off: storyboard + pairs), and the page has
# four steps: a few details, the look on their own clip, a quick eye test, done. Their business is not asked about. Their own graphics (V14)
# are designed after they press Finish and shown on a page of their own. Answers reused from v3 keep their v3 id (A2, A5), so compile.py,
# matching.py and document.py read them as before.

SESSIONS = [
    {"id": "S1", "title": t("Detalii", "Details")},
    {"id": "S2", "title": t("Stilul tău", "Your look")},
    {"id": "S3", "title": t("Testul ochiului", "Eye test")},
    {"id": "S4", "title": t("Gata", "Done")},
]
OWN_GRAPHICS = [{"id": "S5", "title": t("Grafica ta", "Your graphics")}]


def _facts():
    """compact questions, each saved under its v3 step (and field): {step, field?, kind, label, options?}; ./fyem materials fills them in"""
    langs = next(x for x in BY_ID["A5"]["fields"] if x["id"] == "language")["choices"]
    return [dict(step="A2", kind="choice", label=t("Formatul", "Format"), options=copy.deepcopy(BY_ID["A2"]["options"])),
            dict(step="A5", field="language", kind="choice", label=t("Limba în care vorbești în videoclipuri", "The language you speak in your videos"),
                 options=[o(k, lab, lab if k != "both" else "Both (Romanian and English)") for k, lab in langs]),
            dict(step="A5", field="name", kind="line", label=t("Numele tău sau al brandului", "Your name or brand name")),
            dict(step="A5", field="color_accent", kind="color", default="#ffd600", label=t("Culoarea ta principală", "Your main colour"))]


V4_STEPS = [
    dict(id="V5", session="S1", type="facts", title=t("Câteva detalii", "A few details"),
         question=t("E totul corect?", "Is this right?"),
         help=t("Am completat ce am aflat din fișierele tale. Schimbă ce nu se potrivește, apoi continuă. Durează cam 10 minute cu totul și poți închide pagina oricând: reluăm de unde ai rămas.",
                "I filled in what I found in your files. Change what doesn't fit, then continue. The whole thing takes about 10 minutes, and you can close the page at any time: we pick up where you left off."), asks=_facts()),
    dict(id="V8", session="S2", type="board", title=t("Stilul tău", "Your look"),
         question=t("Așa ar arăta un video de-al tău. Îți place?", "This is how a video of yours would look. Do you like it?"),
         help=t("Am ales deja totul pentru tine, după capturile tale și felul în care vorbești (✦). Dacă îți place, apasă „Continuă”. Dacă nu, atinge altă poză și cadrele de sus se schimbă. Doar la „Doar dacă îți plac” nu e nimic ales: acolo hotărăști tu.",
                "Everything is already chosen for you, from your screenshots and the way you speak (✦). If you like it, press “Continue”. If not, tap another photo and the shots at the top change. Only under “Only if you like them” nothing is chosen: that is for you to decide.")),
    dict(id="V10", session="S3", type="eyetest", title=t("Testul ochiului", "The eye test"),        # each pair has its own question
         help=t("Câteva perechi de poze. Alege repede, după instinct: care e mai mult tu?",
                "A few pairs of photos. Pick fast, by instinct: which one is more you?")),
    dict(id="V12", session="S4", type="finish", title=t("Gata", "Done"),
         question=t("Ăsta e stilul tău.", "This is your look."),
         help=t("Apasă „Finalizează” și se salvează. Se poate schimba oricând: îi spui asistentului sau redeschizi pagina.",
                "Press “Finish” to save it. It can change at any time: tell your assistant, or open this page again.")),
    dict(id="V14", session="S5", type="elements", title=t("Grafica ta", "Your graphics"),
         question=t("Am desenat grafică doar pentru tine. Ce păstrăm?", "I drew graphics that are only yours. What do we keep?"),
         help=t("Sunt inspirate din ce ți-a plăcut și din stilul ales de tine, nu copiate, și le vezi pe clipul tău: cum intră, cum stau și cum ies. Ce păstrezi folosesc în videoclipurile tale. La „altceva”, scrie ce ai vrea în schimb.",
                "They are inspired by what you liked and by the look you chose, not copied, and you see them on your own clip: coming in, on screen and going out. What you keep is used in your videos. For “something else”, write what you'd like instead."),
         tell=t("Vreau alte variante la grafica mea. Rulează ./fyem strategy --profile {profile} și refă ce am cerut.", "I want other versions of my graphics. Run ./fyem strategy --profile {profile} and redo what I asked for.")),
]

V4_BY_ID = {s["id"]: s for s in V4_STEPS}


def steps_v4(own_graphics=False):
    """the v4 steps as the page gets them; own_graphics: the page after the onboarding, with only the graphics drawn from their screenshots"""
    return copy.deepcopy([s for s in V4_STEPS if (s["id"] == "V14") == own_graphics])
