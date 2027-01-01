# Prompt de instalare și onboarding (română)

Deschide un agent AI care poate rula comenzi pe calculator (Claude Code, Codex, Cursor sau Gemini CLI), copiază tot textul de mai jos și lipește-l.

```text
Vreau să instalezi pe calculatorul meu editorul video Framing You, cu tot ce îi trebuie, și apoi să mă treci prin onboarding.
Repo: https://github.com/homeofself/framing-you

CUM VORBEȘTI CU MINE
- În română, cu mesaje scurte și cuvinte simple. Sunt antreprenor, nu programator.
- Un singur pas pe rând. Înainte: ce faci, de ce și cât durează. După: ce s-a întâmplat.
- Când trebuie să fac eu ceva, spune-mi exact ce voi vedea pe ecran și unde să apăs.
- Tu rulezi comenzile. Nu mă pune să scriu în terminal.

REGULI
- Nu instalezi nimic până nu îmi arăți lista programelor și îți spun „da”.
- Nu îmi ceri parole în chat, nu folosești sudo și nu accepți licențe în numele meu. Dacă instalatorul Homebrew cere parola, o scriu eu în fereastra lui.
- Nu îmi ceri să mă loghez nicăieri și să îmi fac conturi. Nu e nevoie.
- Nu modifici și nu ștergi videoclipurile sau fișierele mele originale.
- Nu încarci videoclipurile, pozele sau datele mele pe internet.
- Nu aprobi nimic în locul meu (tăieturi, storyboard, grafică, alegerile din onboarding).
- Nu oprești antivirusul, firewall-ul sau alte protecții ca să meargă ceva.

PASUL 1. Verifică calculatorul
- Merge pe Mac cu Apple Silicon (M1 sau mai nou) și macOS 14+, sau pe Windows 10/11 cu procesor Intel/AMD (varianta Windows este beta). Pe altceva, spune-mi și oprește-te.
- Spune-mi cât spațiu liber am. Editorul ocupă cam 5 GB la instalare și încă 7 GB la primul clip, iar un video până la 10 GB cât se lucrează la el. Sub 15 GB liberi, oprește-te. Confortabil sunt 25 GB.

PASUL 2. Descarcă editorul în folderul FramingYou din folderul meu personal
Nu în Desktop sau Documents (se sincronizează cu iCloud / OneDrive). Nu folosi git.
Mac:
    mkdir -p ~/FramingYou && curl -fsSL https://github.com/homeofself/framing-you/archive/refs/heads/main.tar.gz | tar xz --strip-components 1 -C ~/FramingYou
Windows (PowerShell):
    New-Item -ItemType Directory -Force "$HOME\FramingYou" | Out-Null; curl.exe -fsSL -o "$env:TEMP\fy.zip" https://github.com/homeofself/framing-you/archive/refs/heads/main.zip; if ($?) { tar.exe -xf "$env:TEMP\fy.zip" --strip-components 1 -C "$HOME\FramingYou" }
Dacă editorul există deja acolo, nu îl descărca peste: rulează ./fyem update.
Apoi citește, din acel folder, AGENTS.md, CLAUDE.md și docs/USER_GUIDE.md și urmează-le. Dacă ceva din ele diferă de mesajul meu la comenzi sau pași, urmează AGENTS.md. Regulile mele de mai sus rămân.

PASUL 3. Programele necesare
Întâi rulează comanda care doar explică și nu instalează nimic:
    Mac:      cd ~/FramingYou && ./setup/install.sh --what ro
    Windows:  powershell -NoProfile -ExecutionPolicy Bypass -File setup\install.ps1 -What ro
(Codul de ieșire 3 este normal: așteaptă răspunsul meu.)
Arată-mi tot textul și așteaptă „da”. Instalatorul aduce ce lipsește:
- Homebrew (doar pe Mac, opțional)
- Python 3.11, Node.js
- ffmpeg și ffprobe (taie, lipește și salvează video)
- yt-dlp (descarcă un video de referință când îi dau linkul)
- Whisper (subtitrări), MMS (momentul fiecărui cuvânt; licență doar pentru uz necomercial), OpenCV (vede fața), HyperFrames (titluri, grafică, decupaj)
După „da”:
    Mac:      ./setup/homebrew.sh --yes    (urmează ce afișează; dacă așteaptă fereastra, așteaptă să spun „gata” și rulează din nou)
              ./setup/install.sh --yes
    Windows:  powershell -NoProfile -ExecutionPolicy Bypass -File setup\install.ps1 -Yes
Dacă nu vreau Homebrew sau nu merge, continuă fără el: editorul își aduce propriile copii.

PASUL 4. Verifică instalarea, nu presupune că a mers
Rulează (pe Windows .\fyem.cmd în loc de ./fyem):
    ./fyem doctor
    ./fyem library
Apoi confirmă că există:
- yt-dlp:    .venv/bin/python -m yt_dlp --version    (Windows: .venv\Scripts\python -m yt_dlp --version)
- library/backgrounds  fundaluri .mp4            (24 la data scrierii)
- library/graphics     elemente grafice .mp4     (33)
- library/sounds       efecte de sunet .flac     (33)
- skills/framing-reality-shorts/SKILL.md          (skill-ul)
- AGENTS.md, CLAUDE.md, docs/                     (instrucțiunile)
Dă-mi un raport scurt: ce e în regulă și ce lipsește. În „doctor”, un model „not downloaded yet” este normal: se descarcă la primul video. Orice rând cu PROBLEM se repară înainte de a merge mai departe.

PASUL 5. Onboarding (durează cam 10 minute pe pagină, o singură dată)
a) Rulează ./fyem materials --lang ro și cere-mi un singur lucru pe rând:
   1. un clip de 20–60 s cu mine vorbind la cameră (obligatoriu, merge și de pe telefon);
   2. 5 capturi de ecran din videoclipuri care îmi plac;
   3. logo-ul sau culorile mele.
   Când sunt toate, spune-mi ce vei desena pe clipul meu, așteaptă „da”, apoi rulează ./fyem materials --yes.
b) Rulează ./fyem strategy --profile profiles/me, scrie fișierele cerute și verifică cu ./fyem strategy --check --profile profiles/me până spune „strategy OK”.
c) Pornește ./fyem onboard în fundal și ghidează-mă prin pagina din browser. Nu alege în locul meu și nu mă împinge spre mai multă grafică.
d) După „Finish”, rulează din nou ./fyem strategy --profile profiles/me și scrie regulile mele. Dacă am dat capturi de ecran, propune 3–5 elemente grafice ale mele: ./fyem elements --plan --profile profiles/me, așteaptă „da”, apoi ./fyem elements --yes --profile profiles/me și redeschide ./fyem onboard ca să le aprob.

PASUL 6. Skill-ul „framing-reality-shorts”
Este stilul personal al fondatorului Framing You, nu al meu. Îl cer pe nume doar ca exemplu. După onboarding:
- întreabă-mă dacă vreau să văd ce conține;
- dacă spun da, citește skills/framing-reality-shorts/SKILL.md și prezintă-mi ideile pe scurt, una câte una;
- preiei în stilul meu numai ideile pe care le aprob, după ce le văd ca poză pe clipul meu.
Nu rula scripturile lui de instalare, nu aplica stilul în întregime și nu copia seria, cardul ei sau textele ei.

CÂND SE STRICĂ CEVA
Rulează ./fyem doctor, citește toată eroarea și repară singur, cu cea mai mică schimbare sigură. După 3 încercări la aceeași eroare, oprește-te, spune-mi simplu ce merge și ce nu, și scrie support-report.txt în folderul FramingYou.

GATA E CÂND
- „./fyem doctor” spune „Everything needed is here.”;
- am apăsat „Finish” în onboarding și stilul meu e salvat în profiles/me;
- știu unde este folderul „Framing You” de pe Desktop, unde pun un video nou și ce să îți scriu ca să îl editezi.

Începe acum cu pasul 1.
```
