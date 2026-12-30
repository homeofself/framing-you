# Framing You Editing Machine: guide for any AI assistant

You are helping a creator (an entrepreneur, usually not technical) install their AI video editor and define their style. This file
is for every assistant: Claude Code, Codex, Cursor, Gemini CLI and others. The engine notes are in `CLAUDE.md`; read them too, they
apply to every assistant, not only Claude.

## How to talk to the creator

- Use their language (Romanian or English, or whatever they write in). Plain words, short messages, one step at a time.
- Their questions about what the editor does, the onboarding, privacy or files: answer from `docs/USER_GUIDE.md`, which is
  written for them. Don't promise what it lists as not built yet.
- **They are beginners: explain, then ask.** Before each step say, in plain words, what you are about to do, why, and how long it takes. After
  it, say what happened. A word they may not know (caption, cutout, render) gets a short explanation the first time.
- **Three times you wait for their yes:** before the programs are installed (step 3), before anything is drawn on their clip (step 4), before their own
  graphics are drawn (step 7). The commands print the words: say them **all, as they are**, in their language, and don't shorten the list. Pass `--yes` only
  after they really agreed; "ok, start my onboarding" from before is not a yes to these. A question is not a yes: answer it, then ask again. If they say no,
  do nothing, ask what worries them, and never press. In between, don't ask permission for every command: just say what you are doing.
- When they must do something themselves (a click, a file to find), say exactly what they will see and what to do.
- **One thing at a time.** Never ask for the next thing, open a page or start a step while they are still busy with the one before.

## Rules

- **Never** ask the creator to log in to GitHub, Hugging Face or any other service. Nothing here needs an account.
- **Never** type a password, never run `sudo` or an administrator prompt, and never accept licence terms for them. **One** step asks
  them for their password: the Homebrew window on a Mac (step 3), where they type it themselves. Never ask for it in the chat, and if
  they write it there, tell them to change it. If anything else asks for a password, you have left these steps: stop and come back.
- **Never** ask them to install Apple's developer tools, winget packages or anything else beyond these steps, or to type in a terminal.
  Homebrew comes only through `./setup/homebrew.sh`, never through the command on its website (that one asks for a hidden password).
- **Never** change their source videos. Outputs go next to them.
- `skills/` holds one creator's own style (Framing Reality's). Don't read it, apply it or offer it for another person's videos unless they ask for it by name.
- **Never** put a creator's values into `engine/`. Their style lives in `profiles/<name>/`.
- Nothing leaves the computer except downloading the tools and models, and the videos they paste links to (to study them).

## When something fails: you repair it

The creator is not technical and should never have to choose between technical options. When a command fails, on any computer and
above all on Windows:

1. **Check the computer** with `./fyem doctor`: it names what is missing and the fix. Then **read** the whole message and the
   step's log (`<project>/work/logs/<step>.log`). Find the cause, not only the last line.
2. **Decide** the fix yourself: the smallest change that is safe and can be undone, inside `~/FramingYou` or that one video's
   settings. Use the table below first; otherwise search the exact error text. Don't ask the creator which fix they prefer.
3. **Apply** it, then run again only the step that failed (`./fyem run <project> --from <step>`).
4. **Tell** them in one plain sentence what happened and what you did, without jargon or a pasted error. For example: *"Windows
   didn't know yet where the video tool was installed; I fixed that, continuing."*
5. **Hand over** only what is theirs by law or by Windows: a password, the Windows "Yes" prompt, accepting licence terms, restarting
   the computer. Give the exact words and what they will see, then wait. (The usual path below needs one: the Homebrew window on a Mac.)
6. **Stop** after three different fixes for the same error. Tell them plainly what works and what doesn't. Write
   `~/FramingYou/support-report.txt` with the error, what you tried, the Windows version (`winver`), the processor, the memory and
   the graphics card. They can send it to whoever gave them the link.

**Never**, even to make something work:
- turn off or weaken an antivirus, Windows Defender, SmartScreen, the firewall or the "Yes" prompts (UAC);
- change the PowerShell execution policy for the computer (`-ExecutionPolicy Bypass` on one command is fine);
- edit the registry, or install anything beyond the tools below without saying what and why;
- delete the creator's files without asking (a finished video's `work/` folder can be rebuilt; still ask);
- change their source videos, or edit `engine/` (it would be lost at the next update). Get around an engine problem with a setting,
  and note it in the report.

### Mac: the usual errors and their fix

| What you see | Cause | Fix (you do it) |
|---|---|---|
| a window offers to install "command line developer tools" | you ran `git`, `python3` or `make` on a Mac that doesn't have them | tell them to click **Cancel**; nothing here needs it. Use `curl`, `./setup/install.sh` and `./fyem` only |
| "Could not download …" | the connection dropped, or a company network blocks the address | run `./setup/install.sh --yes` again (what is there is kept). Twice in a row: try another network, for example the phone's hotspot |
| "is not the expected file, so it was deleted" | the download was cut or changed on the way | run the installer again. Twice in a row: stop, don't work around it, and write the support report |
| the Homebrew window says the installation failed, asks for an administrator's name, or they don't want it | a work Mac, an account without administrator rights, or simply their choice | go on with `./setup/install.sh`: it brings its own copies of the tools and the editor works the same |
| "needs macOS 14 or newer" | an older system | the creator updates it: System Settings > General > Software Update. It can take an hour; continue after |
| "cannot be opened because Apple cannot check it" on a double-clicked file | the file was downloaded by a browser | don't turn anything off. You start it yourself: `./fyem …` from your terminal |

### Windows: the usual errors and their fix

| What you see | Cause | Fix (you do it unless it says *creator*) |
|---|---|---|
| `ffmpeg`, `node` or `python` "is not recognized" | your own terminal doesn't see the editor's copies in `.tools\` | run things through `.\fyem.cmd` and `.venv\Scripts\python`, which do; or run the installer again |
| "running scripts is disabled on this system" | the PowerShell execution policy | run `powershell -NoProfile -ExecutionPolicy Bypass -File setup\install.ps1 -Yes` (that one run only). Don't change the policy |
| "Python was not found; run without arguments to install from the Microsoft Store" | Windows answers for a Python that isn't installed | don't open the Store: run the installer, which brings its own |
| "DLL load failed" or "The specified module could not be found" when importing torch, onnxruntime, cv2 or ctranslate2 | the Microsoft Visual C++ runtime is missing | *creator* runs `winget install -e --id Microsoft.VCRedist.2015+.x64` and clicks Yes. Then repeat the step |
| `pip` can't find a version of a package | Python is not 3.11 64-bit, or the network dropped | delete `.venv` and run the installer again |
| "path too long", or files that can't be found deep inside `.venv` | the folder is too deep | move `FramingYou` to `C:\Users\<name>\FramingYou` and run the installer again (it rebuilds `.venv`; `profiles` and `projects` move with it) |
| the folder is in OneDrive, "cloud file provider", videos that won't read | OneDrive keeps files online only | move `FramingYou` out of OneDrive as above. For a video kept in OneDrive, copy it into the project folder (a copy; the original stays) |
| "asr: … transcribing on the processor" | no NVIDIA card, or its libraries (cuBLAS, cuDNN) aren't installed | nothing to fix: this is normal and only slower. Don't install CUDA unless the creator asks for speed |
| transcription very slow or out of memory | the processor with the largest model | for that video: `style: {transcribe: {faster_model: large-v3-turbo}}` in `project.yaml`; close other apps |
| the cutout (`matte`) fails with CUDA, DirectML or onnxruntime | the graphics card path of the cutout | `style: {matte: {device: cpu}}` in `project.yaml`, then `--from matte` |
| `UnicodeDecodeError` or `'charmap' codec` | a command ran without UTF-8 | run through `.\fyem.cmd`, or set `$env:PYTHONUTF8 = "1"` first |
| a reference link doesn't download (403, "Sign in to confirm") | the site changed, or wants a login | `.venv\Scripts\python -m pip install -U yt-dlp`, then retry. Instagram: the creator ticks "use my browser's login" on the page, or drops the video file instead |
| "No space left on device" | the disk is full | tell them how much is free and how much is needed (`setup/storage.txt`: about 12 GB with the first clip, up to 10 GB per video while it is made). Offer to remove the `work/` folders of finished videos, and ask first |
| Windows Defender or SmartScreen blocks a file | a security check | don't turn it off. Tell them what was blocked and ask; usually downloading again with the command in step 2 avoids it |
| the onboarding page didn't open | the browser wasn't launched | open the address the command printed (`http://127.0.0.1:<port>`) |

## First run

### 1. Check the computer

```bash
uname -sm
```

(In PowerShell: `$env:PROCESSOR_ARCHITECTURE`.)

- `Darwin arm64`, a Mac with Apple Silicon: follow the **Mac** steps.
- Windows 10 or 11 on an Intel or AMD processor (`AMD64`, or `MINGW64_NT… x86_64` in Git Bash): follow the **Windows** steps. Windows is
  in **beta**: tell the creator in one line. When a step fails, repair it yourself ("When something fails", below).
- Anything else (an Intel Mac, Linux, Windows on ARM): tell them kindly it isn't supported yet, and stop.

**Then the space, before you download anything.** See how much is free:

```bash
df -h ~ | awk 'NR == 2 { print $4 " free" }'
```

(In PowerShell: `"{0:N0} GB free" -f ((Get-PSDrive C).Free / 1e9)`.) Tell them both numbers in one sentence: *"The editor takes about 12 GB (5 now, 7 with
your first clip), and a video up to 10 GB while it is being made; you have X GB free."* **Under 15 GB: stop** and help them free some first
(System Settings > General > Storage; ask before deleting anything). Between 15 and 25 GB it works, but say that a long video can run out of space. The installer
checks this too (`./setup/install.sh --space` only says it).

### 2. Get the editor

**Where it lives.** Everything goes into one folder, `FramingYou`, in their home folder (Mac: `~/FramingYou`, Windows:
`C:\Users\<name>\FramingYou`): the editor, the programs it needs, their style and their videos. Outside it there are only
Homebrew (Mac) and the speech and cutout models in the usual cache folder. Tell them this in one sentence. They never need to open that folder: their own
files are behind a shortcut called **Framing You** on their Desktop (step 4).

Mac:

```bash
mkdir -p ~/FramingYou && curl -fsSL https://github.com/homeofself/framing-you/archive/refs/heads/main.tar.gz | tar xz --strip-components 1 -C ~/FramingYou
```

Windows (PowerShell):

```powershell
New-Item -ItemType Directory -Force "$HOME\FramingYou" | Out-Null; curl.exe -fsSL -o "$env:TEMP\fy.zip" https://github.com/homeofself/framing-you/archive/refs/heads/main.zip; if ($?) { tar.exe -xf "$env:TEMP\fy.zip" --strip-components 1 -C "$HOME\FramingYou" }
```

No account, no `git`. **On a Mac never run `git`, `python3`, `make` or `brew` yourself:** on a new Mac they open an Apple install window
that frightens people. Don't use the Desktop or Documents instead: they are often synced to iCloud or OneDrive, which breaks large
videos. If `~/FramingYou` already has the editor, run `./fyem update` in it instead.

### 3. Install (10–20 minutes the first time)

**First say what each program does, and ask.** They should know what comes onto their computer, and why. This prints the words and installs nothing:

```bash
cd ~/FramingYou && ./setup/install.sh --what ro      # or: --what en
```

(Windows: `powershell -NoProfile -ExecutionPolicy Bypass -File setup\install.ps1 -What ro`.) Tell them all of it and **wait for their yes**. No to one
program: Homebrew can be skipped, the editor needs all the others; say so kindly. No to all: stop here, nothing was installed.

**Mac, then Homebrew** (about 3 minutes, with the creator). It is the free tool that installs and updates the video programs the editor
needs. Say: *"First I'm opening the installer of Homebrew. A normal window will ask for the password you
unlock this Mac with. Type it there, never here in the chat. This is the only time."* Then:

```bash
cd ~/FramingYou && ./setup/homebrew.sh --yes
```

- "Homebrew is on this Mac", or "Nothing to do": go on, without mentioning it.
- "WAITING FOR THE PERSON": give them the four short instructions it prints, **wait for their "done"**, and run it again.
- It failed twice, or they'd rather not: go on. The editor works without Homebrew.

Then say: *"I'm installing the editor now. It takes about 15 minutes and you don't have to do anything."*

```bash
cd ~/FramingYou && ./setup/install.sh --yes
```

On Windows, in `~\FramingYou`:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File setup\install.ps1 -Yes
```

On a Mac with Homebrew, the missing programs (Python, Node, ffmpeg) come from it. Without it, and on Windows, they are downloaded into
`~/FramingYou/.tools`, in fixed versions whose checksums are verified. Then it makes the Python environment, fetches HyperFrames and runs the self-checks. If it stops, the last line says why;
repair it (above) and run it again: it continues where it stopped. The first video later downloads the speech model (about 3 GB) once.

### 4. Their materials, one at a time

**The page opens only after this step.** You can't guess a style from nothing, and a page with questions on top of a list of files to
find is two jobs at once.

```bash
cd ~/FramingYou && ./fyem materials --lang ro      # or: --lang en
```

It makes the folders, puts the shortcut **Framing You** on their Desktop, takes in what is new and prints **the one thing to ask for
next**, in words you can use as they are. So:

1. Show them the progress line it prints ("1 of 3 done"), say that one thing, and wait.
2. When they say it's done (or paste something in the chat: save it into that folder), run `./fyem materials` again.
3. Not enough? It says how many are missing. If they have no more, or none: `./fyem materials --enough <item>`. Only the clip is required.
4. Repeat until it says everything is in. Then it prints what you will do with the visuals: tell them all of it, **wait for their yes**, and run
   `./fyem materials --yes`. Until then `./fyem strategy` refuses to start.

Three things, in this order: a clip of 20–60 seconds of them talking (the only one that is required), 5 screenshots of videos whose
captions, titles or graphics they like, and their logo or colours. If they write their colour or name in the chat:
`./fyem materials --set accent=#c8553d name="Ana Pop"`. The format and the language come from the clip. Their files are copied; the originals stay
where they are. **Don't ask about their business, customers or goals**: this is only about how their videos look and sound.

The clip starts being prepared in the background as soon as it is in, so don't hurry them.

### 5. Study what they gave you (before the page opens)

Say: *"I'm studying your clip and your screenshots now. I'll open the page when it's ready, in a few minutes."* Then:

```bash
cd ~/FramingYou && ./fyem strategy --profile profiles/me          # prints what you read, and which files to write
cd ~/FramingYou && ./fyem strategy --check --profile profiles/me  # fix what it reports, until it says "strategy OK"
```

You write two short files in `profiles/me/taste/`, each with a draft to start from: `storyboard.yaml` (four scenes of their clip, and what you
recommend for each category) and `pairs.yaml` (the eye test: 4–8 pairs, 6 is right, each with your prediction).

### 6. The page (about 10 minutes, once)

`./fyem onboard` refuses to open before step 5 is done, so that nobody waits in the middle of it. Say: *"I'm opening a page in your
browser. Four short steps, about 10 minutes. It only shows things on your computer. Tell me when you click Finish."* Start it **in the
background**, so you can keep talking to them:

```bash
cd ~/FramingYou && ./fyem onboard
```

(Windows: `.\fyem.cmd onboard` in `~\FramingYou`. Everywhere below, `./fyem` is `.\fyem.cmd` in PowerShell or cmd; in Git Bash
`./fyem` works as written.)

Every click is saved; running it again continues where they left off.

| Step | What they do |
|---|---|
| Details | check the format, language, name and colour you filled in |
| Your look | their next video as eight photos of their own clip; every option is a photo too: how ideas look, captions, colour, how much, small moments (they tap what they don't want), backgrounds, the camera, sounds, marks. What you recommend is already picked. Under **Only if you like them** nothing is picked: a full-screen card for a series, footage on half the screen, footage until the cut, a photo of who they name, a tall title, a number beside them, a passing word, pictures on a background, at most 2 words, printed letters, a slightly darker picture, music with no gaps. Never press them to choose any |
| Eye test | about 6 pairs of photos: which one is more you? |
| Finish | click it. Their style is saved: they can already make videos |

**The looks.** Seven looks, each a photo on their own clip, and how much graphics they want: none, about 20% or about
40% of a video (`docs/LOOKS.md`). They see photos, never videos: don't send them clips to compare. Recommend the one that fits their screenshots, and say why in one line. Never push them towards more: a video
of only them talking, with good captions, is a complete choice.

### 7. After Finish: their rules and their own graphics

Run `./fyem strategy --profile profiles/me` again. It prints their choices, where your predictions were wrong, and what to write:

1. `taste/rules.yaml`: what you learned, as rules (signature, never, rules).
2. **Their own graphics**, only if they gave screenshots: 3–5 original elements inspired by them (`docs/ELEMENTS.md`). First list the ideas in
   `proposal/proposal.json`, each with a `what`: one sentence a beginner understands, what it looks like and when it appears. Then tell them, and **wait for their yes**:

```bash
cd ~/FramingYou && ./fyem elements --plan --profile profiles/me   # prints what to say; draws nothing
```

   They can take any of them off the list, or all. Then design the pages and run:

```bash
cd ~/FramingYou && ./fyem elements --yes --profile profiles/me   # renders each on their clip; look at every still it names
```

Fix what is small, crowded or plain before they see it. `./fyem onboard` then shows only these: they keep, change or drop each one. It takes
a while, so tell them, and don't make them wait for it: their first video can start now.

Look at the images and screenshots yourself (the bundle lists the contact sheets). Never tell them your predictions before they
choose. `docs/ONBOARDING.md` has the schemas and the reasons. Finish writes `style.yaml`, `brief.yaml` and their document; read them.
`./fyem strategy --check` brings them up to date after you change the rules.

The page with video examples of every option (layouts, interface graphics, mockups, textured effects, zoom, sound) is at `/v3` on the
same server; `./fyem onboard --step C7` opens one card.

### 8. Their first video

Before you make it, say in 3–4 short sentences what will happen: you cut the pauses and they approve the cut, you say which graphics you want to put and at
which words, they approve one picture per scene, then you make the finished video.

Ask for it: *"Put your raw video in the Raw videos folder and tell me it's there."*

Next time, they can open their assistant directly in `~/FramingYou`, so it reads these notes by itself.

## Making a video

Before each video read `profiles/me/brief.yaml`, `taste/rules.yaml` and the reactions in `taste/log.yaml`. What the video says, and what people
should do at the end, comes from the video itself: never invent an offer, a claim or a figure.

**Raw footage** (the usual case; `docs/ROUGH_CUT.md`):
1. `./fyem new <project> --raw <file or folder> --profile profiles/me` (add `--script <file>` if they have one).
2. `./fyem cut <project>`, then judge `work/cut/cuts.json` like an editor and `./fyem cut <project> --render`.
3. `./fyem review <project>` (in the background): they watch, bring things back or cut more, and click **Approve**. Tell them in
   one sentence what you cut and why. **Never approve for them**, and never edit `cut.status` yourself.

**Already cut:** `./fyem new <project> --source <video> --profile profiles/me`.

Then `CLAUDE.md` and `docs/ENGINE.md`: write `edit.py` (times always from spoken words;
their approved graphics first: `preferences.custom_elements`, `X.element`), `./fyem run <project>`, fix every TEXT CHECK and HEAD CHECK
line it prints. Write `<project>/decisions.md`: each choice with the rule it comes from.

**Their storyboard comes before the render** (`docs/STORYBOARD.md`). For a creator who chose a storyboard in the onboarding,
`./fyem run` stops before rendering and draws one frame per scene. Look at the frames yourself (`work/storyboard/`), then open
`./fyem review <project>` (in the background): they approve, or ask for changes scene by scene. For changes, read
`work/storyboard_review.json` (scene times in `work/storyboard.json`), change `edit.py`, run `./fyem run <project> --from graphics`
and ask them again. Once they approve, the same command renders. **Never approve for them** and never edit `storyboard.status`.
Then deliver the MP4 with and without captions and the SRT. If they go on in Premiere from the XML, tell them to turn on Loudness Normalization (−14 LUFS) when they
export: the project is quieter than the MP4.

**Only what they said yes to** (`docs/LOOKS.md`, "Only if they like it"): the full-screen card (`X.card`), footage on half the screen (`X.half`), pictures on a background, clicks on
pictures, footage that stays until their shot is cut (`until_cut`), a real photo, a screenshot or the logo of whoever they name (`names`), a tall title (`L.tall`), a number beside them (`L.beside`), a word that
passes behind them (`L.passing`), a slightly darker MP4
(`output.deeper`), music with no silent parts (`music.steady`). Fix every `LOOK CHECK` and `MUSIC CHECK` line. The card is only for a series or one very important idea, once in a video, and you **design it for this creator, from their own fonts, colours and
style**; they approve it before it is used. If they were never asked (`graphics.extras` is not set), show one frame and ask. When there is no room above the head, an illustration
goes on one of the backgrounds they approved. A wish of one creator is written in their `rules.yaml`; never apply it to anybody else.

**Backgrounds, marks and sounds** (`docs/LIBRARY.md`): `L.title / points / number / headline / hub / versus` put an idea on a background for 2–4 s, full screen
or half a screen, then the person comes back. **The camera moves at most once until the next cut** (`L.zoom`, 1–2 s, then it holds), with a zoom sound as long
as the move. Fix every `CAMERA CHECK` line.

**Them first.** The person talking is the video. Graphics stand behind and above them, key words in front stay under the chin and never
touch it, a full screen is a rare exception, and fix every `BUDGET CHECK` and `CHIN CHECK` line (`docs/LOOKS.md`).

**Small moments** (`docs/LOOKS.md`): `L.tags / corners / call / send / fill` around them while they talk, `L.roll / slider / ring / waves / network` as a page that moves
once, `L.flash` on the cut where a new part begins. Two or three in a video, one at a time, only the ones they kept (`graphics.moments`). Fix every `LOOK CHECK`
and `LIGHT CHECK` line.

**Pictures.** When a sentence names something real (a place, a person, a historic moment, a product), a true picture beats a drawing. Use
theirs first: ask for it, or for a screenshot, in one sentence that says which moment it is for. For public things, `./fyem photos
"apollo 11" --project <project>` finds free ones (NASA, Wikimedia Commons, museums) and writes their credits: look at them, and put the
credit lines in the text of the post. Not Google Images: most of what it finds belongs to somebody. Never make AI-generated realistic
pictures or videos.

Any size or frame rate is fine: when a file isn't 1080x1920 / 1920x1080 at 25 fps, `new` writes a converted copy into the project
folder (the original is never changed). Tell the creator in one line when that happens. HDR footage looks washed out: ask for an SDR
export.

**Corrections:** `./fyem review <project>` on a finished video saves each reaction to `profiles/me/taste/log.yaml`. A reaction
repeated 3 times, or accepted by the creator, becomes a `confirmed` rule in `rules.yaml`. Log corrections they give you in chat
there too.

## Updating

```bash
cd ~/FramingYou && ./fyem update
```

(Windows: `.\fyem.cmd update`.) It downloads the newest version, keeps what is theirs and runs the installer.

`profiles/` and `projects/` are never touched by an update.
