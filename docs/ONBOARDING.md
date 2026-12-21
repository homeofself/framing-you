# Onboarding: procesul (propunere v3, 6 nov. 2026)

v3 include răspunsurile lui Cristi la v2:
1. ordinea e bună;
2. toate exemplele sunt pe clipurile lui Cristi, iar clientul poate încărca un clip ca să le vadă pe el;
3. ritmul înseamnă zoom-uri foarte subtile, doar pe ideile-cheie, cu previzualizare, fără tranziții;
4. fonturile propuse sunt bune pentru început;
5. clipul clientului e opțional, iar încărcarea lui e oferită de la început;
6. a fost adăugată o fază nouă despre misiune, public și ritm, din care se potrivesc vizualurile.

Onboarding-ul se face o singură dată și durează aproximativ 30 de minute. Rezultatul e profilul creatorului: `profiles/<creator>/style.yaml` (stilul) plus `brief.yaml` (cine e, cui vorbește, cum sună), alături de `fonts/`, `sfx/`, `music/`, `backgrounds/` și `brand/`. Motorul folosește ambele fișiere la fiecare video.

## Cum funcționează (tehnic)

1. **Pornirea.** Clientul îi scrie asistentului „pornește onboarding-ul”. Asistentul rulează `./fyem onboard`, care pornește un server local și deschide pagina în browser.
2. **Salvarea.** Fiecare click se salvează imediat în `profiles/<creator>/onboarding.json`. Clientul se poate opri și relua oricând.
3. **Exemplele.** Toate exemplele sunt gata randate pe clipurile lui Cristi și vin cu repo-ul, deci pagina e rapidă.
   - Dacă clientul a încărcat un clip, fiecare card are butonul **„vezi pe clipul meu”**. Motorul randează 3–5 secunde din clipul lui cu varianta aleasă, iar rezultatul apare în card după câteva secunde.
4. **Finalizarea.** La „Finalizează”, serverul scrie `style.yaml` și `brief.yaml`, iar comanda afișează rezumatul. Asistentul îl vede în chat și continuă.
5. **Asistenți fără acces la comenzi.** Ultima pagină are și butonul „Copiază răspunsurile”.
6. **Refacerea unui pas.** `./fyem onboard --step <pas>` redeschide doar pasul respectiv.

**Sistem:** doar macOS cu Apple Silicon.

**Limba paginii:** română sau engleză.

**Regulă pentru toate exemplele:** fața și capul nu sunt acoperite niciodată. Sub bărbie, elementele pot sta în față.

---

## Faza A: pregătirea (≈ 5 min)

| Pas | Ce vede clientul | Ce alege sau încarcă | Se salvează în |
|---|---|---|---|
| A1. Bun venit | Ce face motorul și cât durează onboarding-ul | Limba (RO / EN) | `onboarding.json` |
| A2. Formatul | Un telefon vertical și un ecran lat | **9:16 · 16:9 · ambele** | `content_formats` |
| A3. Clipul tău (opțional) | O zonă de încărcare, cu mesajul: *„Încarcă 20–60 s în care vorbești la cameră și vei vedea fiecare efect pe tine. Dacă sari peste, vezi exemplele pe clipurile mele. Îl poți încărca și mai târziu, din orice pas.”* | Un clip pentru fiecare format ales, sau „mai târziu” | `profiles/<c>/test/` |
| A4. Brand book (opțional) | Încărcare: PDF, imagini sau link | Brand book-ul, sau „nu am” | `brand/` → pre-completează A5, C1, C2, C4 |
| A5. Brandul | Formular scurt, pre-completat | Nume, handle, limba clipurilor, site, logo. Din logo se propun 2–3 culori. | `name`, `handle`, `language`, `ui.browser_url`, culori |

## Faza B: tu, mesajul și publicul (≈ 7 min) *(nouă)*

Faza B nu are exemple video: are întrebări scurte, cu opțiuni de bifat și un câmp liber unde e nevoie. Din răspunsuri, motorul face **potrivirea** (explicată la sfârșitul fazei), iar în faza C fiecare pas are deja marcată varianta „recomandat pentru tine”, cu motivul într-o frază.

| Pas | Întrebarea | Cum răspunde clientul | Se salvează în `brief.yaml` |
|---|---|---|---|
| B1. Ce faci | „Ce faci, într-o frază? Ce vinzi sau oferi?” | Text liber + domeniul, dintr-o listă (coaching, servicii, produs fizic, software, educație, creativ, sănătate, imobiliare, altul) | `business`, `domain` |
| B2. Misiunea | „De ce faci asta? Ce schimbare vrei să aduci oamenilor?” | Text liber, 1–2 fraze | `mission` |
| B3. Publicul (persona) | „Cine e omul căruia îi vorbești?” | Cine e (rol, etapă, vârstă aproximativă), ce problemă are, ce își dorește, ce obiecție are înainte să cumpere | `persona.*` |
| B4. Unde publici | Platformele | Instagram · TikTok · YouTube Shorts · YouTube · LinkedIn · Facebook | `platforms` |
| B5. Ce fel de conținut | Tipurile de clipuri (poate bifa mai multe) | educativ / tutoriale · povești personale · opinie / poziționare · din culise · studii de caz / rezultate · știri din domeniu · vânzare / ofertă | `content_types` |
| B6. Cum vrei să fii perceput | 5 glisoare, fiecare între doi poli | calm ↔ energic · serios ↔ jucăuș · minimalist ↔ bogat vizual · premium ↔ accesibil · expert ↔ prietenos | `tone.*` (−2…+2) |
| B7. Ritmul | Cât de lungi sunt clipurile, cât de repede vorbești, cât de des apare ceva pe ecran | sub 30 s · 30–60 s · 1–3 min · long form (16:9); vorbesc calm / normal / repede (dacă există clipul de la A3, se măsoară singur); vizualuri doar pe ideile-cheie · la fiecare idee · aproape continuu | `rhythm.*` |
| B8. Acțiunea de la final | „Ce vrei să facă omul după ce vede clipul?” | să te urmărească · să-ți scrie în DM · să se înscrie pe email · să intre pe site · să cumpere · niciuna | `cta` |
| B9. Clipurile tale care au mers cel mai bine (opțional) | „Lipește până la 5 linkuri spre clipurile tale care au mers cel mai bine” | Link-uri sau fișiere. Se descarcă local, se transcriu (whisper) și scripturile intră în document: hook, script, vizualizări, cuvinte/minut. Din ele asistentul face ghidul de scriptare (`docs/STRATEGY.md` §7). | `best_videos`, `viral/` |

**Potrivirea (ce face motorul cu răspunsurile).**
- **Recomandarea din fiecare pas din faza C.** Motorul combină tonul, ritmul, persona și tipul de conținut. Câteva exemple de reguli:

  | Răspunsuri | Recomandare |
  |---|---|
  | calm + premium + expert | serif, accent în italic, puține grafice, intrare fade + blur, zoom doar push-in lent, pop-uri rare, muzică liniștită |
  | energic + jucăuș + accesibil | sans bold cuvânt cu cuvânt, highlight pe cuvintele-cheie, doodle-uri, intrare pop, zoom punch-in pe ideile-cheie |
  | persona ocupată (antreprenori, manageri) + clipuri sub 30 s | 1–2 cuvinte pe ecran, o idee per vizual, fără efecte lungi |
  | educativ / tutoriale | liste cu bife, schițe cu cutii, mockup-uri de interfață |
  | povești personale | poze, titluri simple, puține grafice |
  | studii de caz | grafice, cifre, mesaje de la clienți |

  Brand book-ul are prioritate la culori și fonturi **doar când nu există clipuri de referință**. Dacă antreprenorul dă link-uri la clipuri care îi plac (C0 = referințe), **ele conduc**: felul în care arată vizualurile și motion graphics-ul, fonturile, subtitrările și ritmul se iau din ele (inspirat, nu copiat); din brand book se împrumută **doar culorile**.
- **La fiecare video nou.** Asistentul citește `brief.yaml`. Alege cuvintele-cheie de subliniat, ideile care primesc vizual și zoom, efectele potrivite publicului și cardul de la final (acțiunea de la B8).
- **Ecranul de rezumat de la sfârșitul fazei B.** Arată ce a înțeles motorul, într-o frază de felul: *„Vorbești calm, ca expert, cu antreprenori ocupați, pe Instagram, în clipuri de 30–60 s → stil curat, serif, vizualuri doar pe ideile-cheie.”* Clientul poate corecta înainte de faza C.

## Faza C: stilul (≈ 15 min, sau 3 min pe drumul cu referințe)

**C0. Cum îți alegem stilul?** (bifurcația)
- **Din clipurile care îmi plac (implicit):** lipești 5–20 de linkuri (Instagram, YouTube, TikTok) sau fișiere; se descarcă local și se măsoară. Sari peste C1–C15. După „Finalizează”, asistentul studiază clipurile ca piese de design și face o propunere completă de stil plus 3–5 elemente originale, inspirate (nu copiate), randate pe clipul tău. Le vezi la **C17. Propunerea asistentului**: „îmi place” sau „altceva” cu o notă; asistentul reface ce ai respins.
- **Aleg eu din exemple:** pașii C1–C15 de mai jos.

## Faza C, drumul cu exemple

Fiecare pas are 3–6 carduri cu video în buclă, pe clipurile lui Cristi, plus butoanele „vezi pe clipul meu” (când există clip) și „vezi mai multe”. Cardul marcat **„recomandat pentru tine”** vine din potrivirea de la faza B; dacă există brand book, vine din brand book. Pașii marcați „×format” se întreabă separat pentru 9:16 și pentru 16:9.

| Pas | Opțiunile principale | Cheie |
|---|---|---|
| C1. Familia de font | Aceeași frază în: **serif**, **sans-serif**, display, scris de mână | `fonts.caption_*` |
| C2. Fontul exact | Instrument Serif, Fraunces, Plus Jakarta Sans, Inter, Manrope, Caveat, Geist Mono, sau „încarcă fontul tău” | `fonts.caption_regular` |
| C3. Subtitrări ×format | 9:16: **serif 1–2 cuvinte sub bărbie**, **serif + highlight**, **sans-serif cuvânt cu cuvânt**, **o linie mai lungă**. 16:9: **3–4 cuvinte jos**, frază întreagă. Apoi mărimea și culorile. | `captions.*` |
| C4. Accentul | italic · bold · culoare · highlight (casetă) · marker: subliniere, evidențiere, cerc, chenar, linie ondulată. Imagini statice, nu video. | `captions.accent_style` |
| C5. Pozele și b-roll-ul ×format | da / poate / nu, toate pe „da” la început (un video le folosește pe toate): poză cu pop deasupra capului · poză lângă cap · b-roll în card · clip rotund · b-roll pe tot ecranul | `preferences.photos` |
| C6. Intrarea elementelor | pop direct · slide + blur · fade + blur · zoom + blur | `photos.enter` |
| C7. Fundaluri și layout | cadrul coborât + fundal negru / alb animat / video-ul tău · fundal pe treimea de sus · green screen · b-roll pe tot ecranul | `backgrounds.*` |
| C8. Grafice tip interfață | notificare din sticlă, căutare cu sugestii, widget cu cifră, alertă cu două butoane, card Android, rezultat Google (kitul `engine/ui`, inspirat din Apple, Android, Google), bară de search; „vezi mai multe”: iconițe macOS | da / poate / nu |
| C9. Doodle-uri și adnotări | cele 8 variante votate; statice sau „boil”, grosimea liniei, culoarea | `doodles.*` |
| C10. Mockup-uri și social | browser, mesaj de la client, telefon: comentariu → DM, conversație, notificări, comentarii YouTube, postare X; „vezi mai multe”: buton de follow | da / poate / nu |
| C11. Titluri | titlu + subtitlu deasupra capului (fade + blur) | `titles.*` |
| C12. Grafice și hărți | hartă cu traseu, grafic pe fundal negru | da / poate / nu |
| C13. Efecte custom | Couch wall, UI world, Checklist | da / poate / nu |
| C14. Decupajul | card în spatele capului vs. lângă cap | `photos.placement` |
| C15. Zoom pe ideile-cheie | Toate subtile, fiecare cu previzualizare: **fără zoom** · **push-in lent (2–4 %)** pe toată fraza · **punch-in scurt (6–10 %)** pe tăietura ideii · **push-in + revenire** (6 %). Se aplică doar pe tăieturile care pun accent pe o idee, alese de asistent din text. **Fără tranziții.** | `rhythm.key_zoom` |
| C16. Sunetul | pop-ul (3 variante sau al lui), cât de des (rar / mediu), muzica (folderul lui sau 3 stări), volumul sub voce | `sound.*`, `music.*` |

## Faza D: confirmarea (≈ 4 min)

| Pas | Ce vede clientul | Cheie |
|---|---|---|
| D1. Livrarea | MP4 cu și fără subtitrări, XML (Premiere, DaVinci, Final Cut), SRT. Fișierele se pun lângă clipul original. | `output.*` |
| D2. Testul final | 15 s randate cu tot stilul ales: pe clipul lui dacă l-a încărcat, altfel pe clipul lui Cristi. Pune clientului oferta de a încărca un clip aici, dacă n-a făcut-o. Butoane: „perfect” sau „schimbă pasul X”. | — |
| D3. Gata | Rezumatul și **documentul**: tot ce a completat antreprenorul (răspunsurile în cuvinte, cum vorbește, scripturile clipurilor virale, referințele, stilul), cu instrucțiunile pentru asistentul AI deasupra. Butoane: „Descarcă documentul (.md)” și „cu imaginile (.zip)”, ca să-l încarce asistentului lui pentru identitatea video și ghidul de scriptare (hook-uri, cuvintele lui). Apoi asistentul face strategia (`docs/STRATEGY.md`). | `style.yaml`, `brief.yaml`, `identitatea-mea-video.md` |

## Ce trebuie construit în motor pentru v3

- `fyem onboard`: serverul local, pagina, salvarea, „vezi pe clipul meu”, scrierea fișierelor.
- `brief.yaml`, plus regulile de potrivire (`engine/matching.py`, un tabel editabil).
- Zoom-ul pe ideile-cheie: `rhythm.key_zoom`, aplicat doar pe tăieturile marcate ca idee-cheie. Pentru profilul Framing Reality rămâne oprit, ca stilul lui Cristi să rămână neschimbat.
- Exemplele lipsă, pe clipurile lui Cristi: variantele de zoom (C15), cele de font (C1–C2) și cele de accent (C4).
