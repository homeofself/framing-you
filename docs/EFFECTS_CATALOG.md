# Catalogul de efecte (etapa 2, 5 nov. 2026)

## Concluzia cercetării

- **HyperFrames (HeyGen, licență Apache-2.0)** rămâne motorul de efecte.
  - Registrul lui are **448 de elemente** (exportate în `research/hyperframes_catalog.json`, grupate în `research/hyperframes_by_category.md`):
    - 17 stiluri de subtitrări;
    - 28 de titluri și lower-thirds;
    - 63 de efecte de text;
    - 23 de adnotări;
    - 35 de mockup-uri UI și social;
    - 18 grafice și hărți;
    - 61 de tranziții;
    - 47 de overlay-uri;
    - 15 mișcări de cameră;
    - 52 de fundaluri, shadere și 3D.
  - Motorul are deja puntea: orice compoziție HyperFrames se randează ca ProRes 4444 cu transparență și intră în video prin `X.alpha_clip`. Așa a funcționat mesajul unei cliente într-un video anterior.
- **Remotion** acoperă cam aceleași lucruri, dar cu React:
  - un template pentru subtitrări TikTok word-by-word;
  - Audiogram;
  - hărți (template plătit);
  - 3D (React Three Fiber);
  - Code Hike;
  - kit-uri de subtitrări făcute de comunitate.

  Remotion e gratuit doar pentru persoane și firme mici; firmele mai mari plătesc licență. Pentru un produs white-label vândut altor creatori, asta e un risc fără un câștig real față de HyperFrames, așa că **nu îl adăugăm**.
- **Tendințele din 2026 la talking-head** sunt:
  - subtitrările ca standard;
  - grafica pusă doar acolo unde explică ceva;
  - zoom-urile folosite rar, ca accent;
  - tăierea pauzelor ca prim pas;
  - variante diferite pe platformă;
  - sunetul tot mai important.

  Stilul Framing Reality respectă deja aceste reguli: puține pop-uri, grafică pe cuvânt, fără zoom-uri gratuite.

**Statusul fiecărui efect:**
- ✅ **în motor:** există, e validat și merge pe ambele formate;
- 🟡 **bloc HyperFrames:** există în registru și trebuie doar legat de stilul profilului;
- 🔧 **de construit:** nu există în niciuna dintre cele două surse.

---

## 1. Subtitrări (secțiunea 4 din onboarding)

| Efect | Ce face | Sursă | Status |
|---|---|---|---|
| Cuvinte 1–2 pe rând, sub bărbie | linie fixă la o palmă sub bărbie, accente în altă culoare/font | motor (`captions.py`, mode `words`) | ✅ |
| Subtitrare pe frază (16:9) | propoziții până la 44 de caractere, centrate jos, accente pe cuvânt | motor (mode `phrase`) | ✅ |
| Cuvânt-pumn | un cuvânt mare, cu majuscule, în culoarea accentului | motor (`acc: big`) | ✅ |
| Karaoke pe pastilă | pastilă cu cuvântul activ colorat | `caption-pill-karaoke` | 🟡 |
| Highlight pe cuvânt | fundal colorat care trece pe sub cuvântul rostit | `caption-highlight` | 🟡 |
| Contrast editorial | două fonturi, cuvintele importante mult mai mari | `caption-editorial-emphasis` | 🟡 |
| Emoji pop | emoji lângă cuvânt, text cu contur | `caption-emoji-pop` | 🟡 |
| Wipe pe cuvânt | fiecare cuvânt apare cu o dezvăluire de la stânga la dreapta | `caption-clip-wipe` | 🟡 |
| Text în spatele subiectului | subtitrarea trece în spatele capului (cu decupaj) | `caption-parallax-layers` + decupajul motorului | 🟡 |
| Greutate variabilă | fontul se îngroașă pe cuvântul rostit | `caption-weight-shift` | 🟡 |
| Neon, glitch, texturi, particule | stiluri „loud” (neon, RGB glitch, lavă/marmură, explozie de particule) | `caption-neon-*`, `caption-glitch-rgb`, `caption-texture`, `caption-particle-burst` | 🟡 |
| Contur tip CapCut | litere groase cu contur, karaoke | proiectul tău `captions-poppins` (28 oct.) | 🔧 de mutat în motor |

## 2. Poze, capturi, b-roll (secțiunea 6)

| Efect | Ce face | Sursă | Status |
|---|---|---|---|
| Card foto cu pop | poza intră pe cuvânt, deasupra capului (9:16) sau în partea liberă (16:9), cu capul în față | `S.shot` | ✅ |
| Card lângă cap | poza în stânga capului, la mijloc | `S.shot(left=…)` | ✅ |
| B-roll în card | clip mut care rulează în card; clipurile anamorfice sunt corectate automat | `S.clip_shot` | ✅ |
| Marker pe poză | subliniere sau cerc galben desenat pe poză, sincronizat cu un cuvânt | `S.shot(marks=…)` | ✅ |
| Clip rotund decupat | un clip decupat în cerc (ex. ceasul) | `X.round_clip` | ✅ |
| Ramă desenată de mână | poza într-o ramă desenată, cu doodle-uri în colțuri și o legendă scrisă de mână | `hw-frame` | 🟡 |
| Before / after | două imagini cu un separator care glisează | `before-after-wipe`, `comparison-split` | 🟡 |
| Galerie / carusel | mai multe poze care se rotesc sau se așază în grilă | `stagger-cascade`, `parallax-zoom`, blocurile `carousel` | 🟡 |
| Freeze-frame cu hârtie și bandă adezivă | cadrul înghețat, decupat, cu hârtie și bandă | `freeze-frame-dressing` | 🟡 |
| B-roll pe tot ecranul | taietură dură la b-roll, apoi înapoi | motor (`timeline.BROLL`, oprit implicit) | ✅ dezactivat |

## 3. Doodle-uri și adnotări (secțiunea 6)

| Efect | Ce face | Sursă | Status |
|---|---|---|---|
| Flux de iconițe | 1–4 iconițe desenate cu săgeți curbe care sosesc pe cuvânt | `gx.flow` (45 de iconițe) | ✅ |
| Scene custom cu boil | desen liber, scris de mână, linii care „fierb” | `gx.scene` / `_line` / `_text`, `boil=1` | ✅ |
| Spirală „over and over”, crăpătură | forme noi din procesul de lucru | `gx` (exemplu în `docs/example_edit_procesul.py`) | ✅ |
| Balon de vorbire desenat | balon cu coadă, textul scris literă cu literă | `hw-text-cloud` | 🟡 |
| Titlu scris de mână | literele se scriu în ordinea reală a trăsăturilor | `hw-write-title` | 🟡 |
| Text pe o curbă | scris de mână care urmărește o cale | `hw-path-text` | 🟡 |
| Schemă cu cutii | cutii desenate legate de săgeți, desenate pe rând | `hw-pipeline` | 🟡 |
| Adnotare tip Vox | cuvânt marcat, cu o linie spre o etichetă | `vox-annotate`, `hw-callout-circle` | 🟡 |
| Checklist pe hârtie | titlu cu marker, rânduri bifate pe rând | `marker-checklist-card` | 🟡 |
| Pix care desenează | un marker intră în cadru și încercuiește o zonă | `cursor-annotate` | 🟡 |

## 4. Mockup-uri și social (secțiunea 6)

| Efect | Ce face | Sursă | Status |
|---|---|---|---|
| Browser cu înregistrare de ecran | site-ul derulează într-o fereastră macOS | `X.browser` | ✅ |
| Telefon: comentariu, apoi DM | comentariul e scris și postat, apoi conversația privată și răspunsul tău | `X.phone` | ✅ |
| Mesaj de la client (HyperFrames) | card mare, clar, scris cuvânt cu cuvânt, cu datele private încețoșate | `hf_msg` + `X.alpha_clip` | ✅ |
| Conversație pe telefon | bule, indicator de scriere, link, emoji, „Delivered” | `message-thread-reveal`, `chat-thread` | 🟡 |
| Notificări în cascadă | notificări care se adună pe ecran | `notification-cascade`, `notification-pileup`, `native-notification-pop` | 🟡 |
| Comentarii YouTube peste video | avatar, nume, comentariu scris, like-uri | `yt-comment-card` | 🟡 |
| Postare X, Reddit, Instagram, TikTok follow | carduri sociale animate | `x-post`, `reddit-post`, `instagram-follow`, `tiktok-follow` | 🟡 |
| Testimonial | citat de client, apoi avatar și nume | `testimonial-card` | 🟡 |
| Notițe în telefon | o notă scrisă literă cu literă | `notes-reveal` | 🟡 |
| Chat cu AI | întrebare tastată, răspuns care curge | `chatgpt-exchange`, `claude-exchange`, `ai-chat-reveal` | 🟡 |
| Cursor care explică | cursor mare, click, zoom pe interfață | `oversized-cursor`, `cursor-zoom-follow`, `ui-focus-zoom` | 🟡 |

## 5. Text pe ecran, titluri, CTA

| Efect | Ce face | Sursă | Status |
|---|---|---|---|
| Lower third cu nume și rol | 12 variante (linie, bară, pastilă, card închis…) | `lt-*` | 🟡 |
| Titlu calm | titlu care urcă și se estompează, fără efecte | `titlecard-calm` | 🟡 |
| CTA de final | text de acțiune și buton care apare cu pop | `cta-close`, `cta-lockup` | 🟡 |
| Cuvânt care se schimbă | o frază fixă în care un cuvânt se rotește între variante | `kinetic-type-swap`, `strikethrough-replace` | 🟡 |
| Cuvânt uriaș în spate | un cuvânt mare, discret, în spatele subiectului | `mk-emphasis-type` + decupaj | 🟡 |
| Contor de cifre | cifre care se rotesc până la o valoare | `number-wheel`, `slot-machine-roll` | 🟡 |

## 6. Grafice și hărți

| Efect | Ce face | Sursă | Status |
|---|---|---|---|
| Grafic cu bare / linie | se construiește în ordinea citirii, cu valorile exacte | `chart-story`, `mk-line-graph`, `data-chart` | 🟡 |
| Bar race | barele se depășesc în timp | `bar-chart-race` | 🟡 |
| Hartă cu traseu | zbor de la A la B, cerc pe destinație | `nyc-paris-flight`, `world-map` | 🟡 (doar SUA/Europa/lume) |
| Rating cu stele | stelele se umplu până la scor | `star-rating-fill` | 🟡 |

## 7. Ritm, cameră, tranziții (secțiunea 8)

| Efect | Ce face | Sursă | Status |
|---|---|---|---|
| Zoom / punch-in pe tăieturi | 1–4 % zoom lent, 10–25 % punch-in | motor (`timeline.ZOOMS`, oprit implicit) | ✅ dezactivat |
| Tranziție zoom cu blur radial | zoom rapid peste tăietură, plus whoosh | motor (`timeline.TRANS`) | ✅ dezactivat |
| Clone | două copii ale tale alunecă în lateral, în spatele tău | motor (`timeline.CLONES`) | ✅ dezactivat |
| Layout split | capul tău într-un card jos, iar grafica deasupra | motor (`splitcomp`, doar 9:16) | ✅ dezactivat |
| Whip pan, light leak, flash, glitch | tranziții între cadre | `whip-pan-cut`, `light-leak`, `flash-through-white`, `glitch` | 🟡 cer randare cu ambele cadre |
| Camera shake, dolly zoom (vertigo), rack focus | mișcări de cameră | `camera-shake`, `camera-dolly-zoom`, `rack-focus` | 🟡 |
| Grain, vignetă, camcorder HUD | textură peste tot video-ul | `grain-overlay`, `vignette`, `camcorder-hud` | 🟡 (atenție: regula ta e să nu întuneci fundalul) |

## 8. Sunet (secțiunea 9)

| Efect | Ce face | Sursă | Status |
|---|---|---|---|
| Pop pe imagine nouă | sunetul tău, cu un semiton mai jos | motor | ✅ (sau pop generat, dacă profilul nu are) |
| Tick-tock la ceas | generat | motor | ✅ |
| Marker, taste, chime, whoosh, rewind de zoom | evenimente `gx.snd` | motor | ✅ |
| Muzică sub voce | piesa din profil, −35 LUFS, nivelare | motor | ✅ |

---

## Efectele din demo-ul din octombrie (`edit/efecte_demo`, 16 efecte HyperFrames)

Orbit · Couch wall · UI world · Frame break · Phone mockup · Checklist · Headline wall · Zoom-through cut · Chart grow · Pull-back reveal · Green screen · Paper cut · Doodle boil · Vertigo · Cover story · Glass type.

Ele intră în galeria din etapa 3, alături de ce e marcat ✅ și de o selecție de 🟡.

## Ce urmează (etapa 3)

1. Fiecare efect ✅ și o selecție de ~30 de efecte 🟡 primesc:
   - un clip de previzualizare de 3–5 secunde, în ambele formate;
   - parametrii legați de profil (font, culori, accent).
2. Pagina galerie (locală) arată efectele grupate exact ca secțiunile onboarding-ului. Lângă fiecare efect apare cheia din `style.yaml` pe care o setează.
3. Un showreel de 60–90 de secunde cu cele mai bune efecte, pentru întrebarea 3.1 din onboarding.
