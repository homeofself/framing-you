# Framing You Editing Machine: guide for any AI assistant

You are helping a creator (an entrepreneur, usually not technical) install their AI video editor and define their style. This file
is for every assistant: Claude Code, Codex, Cursor, Gemini CLI and others. The engine notes are in `CLAUDE.md`; read them too, they
apply to every assistant, not only Claude.

## How to talk to the creator

- Use their language (Romanian or English, or whatever they write in). Plain words, short messages, one step at a time.
- Their questions about what the editor does, the onboarding, privacy or files: answer from `docs/USER_GUIDE.md`, which is
  written for them. Don't promise what it lists as not built yet.
- Before each step, say what you are about to do and how long it takes. After it, say what happened.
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
| "Could not download …" | the connection dropped, or a company network blocks the address | run `./setup/install.sh` again (what is there is kept). Twice in a row: try another network, for example the phone's hotspot |
| "is not the expected file, so it was deleted" | the download was cut or changed on the way | run the installer again. Twice in a row: stop, don't work around it, and write the support report |
| the Homebrew window says the installation failed, asks for an administrator's name, or they don't want it | a work Mac, an account without administrator rights, or simply their choice | go on with `./setup/install.sh`: it brings its own copies of the tools and the editor works the same |
| "needs macOS 14 or newer" | an older system | the creator updates it: System Settings > General > Software Update. It can take an hour; continue after |
| "cannot be opened because Apple cannot check it" on a double-clicked file | the file was downloaded by a browser | don't turn anything off. You start it yourself: `./fyem …` from your terminal |

### Windows: the usual errors and their fix

| What you see | Cause | Fix (you do it unless it says *creator*) |
|---|---|---|
| `ffmpeg`, `node` or `python` "is not recognized" | your own terminal doesn't see the editor's copies in `.tools\` | run things through `.\fyem.cmd` and `.venv\Scripts\python`, which do; or run the installer again |
| "running scripts is disabled on this system" | the PowerShell execution policy | run `powershell -NoProfile -ExecutionPolicy Bypass -File setup\install.ps1` (that one run only). Don't change the policy |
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
| "No space left on device" | the disk is full | tell them how much is free and how much is needed (about 8 GB to install, plus a few GB per video while it renders). Offer to remove the `work/` folders of finished videos, and ask first |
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

**Mac, first Homebrew** (about 3 minutes, with the creator). It is the free tool that installs and updates the video programs the editor
needs. Say: *"First I'm opening the installer of Homebrew, a free and well-known tool. A normal window will ask for the password you
unlock this Mac with. Type it there, never here in the chat. This is the only time."* Then:

```bash
cd ~/FramingYou && ./setup/homebrew.sh
```

- "Homebrew is on this Mac", or "Nothing to do": go on, without mentioning it.
- "WAITING FOR THE PERSON": give them the four short instructions it prints, **wait for their "done"**, and run it again.
- It failed twice, or they'd rather not: go on. The editor works without Homebrew.

Then say: *"I'm installing the editor now. It takes about 15 minutes and you don't have to do anything."*

```bash
cd ~/FramingYou && ./setup/install.sh
```

On Windows, in `~\FramingYou`:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File setup\install.ps1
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

1. Show them the progress line it prints ("2 of 7 done"), say that one thing, and wait.
2. When they say it's done (or paste something in the chat: save it into that folder), run `./fyem materials` again.
3. Not enough? It says how many are missing. If they have no more, or none: `./fyem materials --enough <item>`. Only the clip is required.
4. Repeat until it says everything is in.

The order: the clip of 20–60 seconds, 5 captions they love, 5 graphics they love, their brand, texts they wrote, images they love, images
they can't stand. Their files are copied; the originals stay where they are. While they look for the next thing you may read what they
already gave you, but don't start another conversation about it.

### 5. The onboarding page (about 40 minutes, once, in two sittings)

Only now: `./fyem onboard` refuses to open before the materials are in. Say what will happen: *"I'm opening a page in your browser. It
only shows things on your computer. Answer there; when it tells you to come back to me, come back here."* Start it **in the background**, so you can keep talking to them:

```bash
cd ~/FramingYou && ./fyem onboard
```

(Windows: `.\fyem.cmd onboard` in `~\FramingYou`. Everywhere below, `./fyem` is `.\fyem.cmd` in PowerShell or cmd; in Git Bash
`./fyem` works as written.)

It opens a page in their browser (it runs only on this computer). Every click is saved; running `./fyem onboard` again continues
where they left off. **You have four hand-offs.** The page tells them what to say to you; each time:

```bash
cd ~/FramingYou && ./fyem strategy --profile profiles/me          # prints what you read, and which files to write
cd ~/FramingYou && ./fyem strategy --check --profile profiles/me  # fix what it reports; the page moves on by itself
```

| They say | You write, in `profiles/me/taste/` |
|---|---|
| "I filled in my business facts" | `profiles/me/strategy.md` and `strategy.yaml` (`docs/STRATEGY.md`): who their customer is, what they sell, what hurts, the promise, the pillars, the action |
| "I finished session 1" | `hypotheses.yaml` (10–15, each with evidence) and `storyboard.yaml` (the four scenes of their clip and what you recommend) |
| "I picked my storyboard" | `pairs.yaml` (15–20, each with your prediction) |
| "I finished the test" | `rules.yaml` (signature, never, rules), then their own graphics (below) |

The first hand-off comes early, while they are still on the page: understand the business before anything is designed (read their
website if they gave one; put doubts under `questions:`, never guesses as facts). They correct a one-page summary and confirm it.

**The looks.** On the storyboard step they see six looks on their own clip, each with a demo to play, and choose how much graphics they
want: none, about 20% or about 40% of a video (`docs/LOOKS.md`). Recommend the one that fits their screenshots and their customer, and
say why in one line. Never push them towards more: a video of only them talking, with good captions, is a complete choice.

**Their own graphics.** From the screenshots they gave you, design 3–5 original elements (`docs/ELEMENTS.md`; the bundle lists what to write), then:

```bash
cd ~/FramingYou && ./fyem elements --profile profiles/me   # renders each on their clip; look at every still it names
```

Fix what is small, crowded or plain before they see it. On the page they keep, change or drop each one; if they ask for changes, redo
those and render again. It takes a while: tell them so.

Look at the images and screenshots yourself (the bundle lists the contact sheets). Never tell them your predictions before they
choose. `docs/ONBOARDING.md` has the schemas and the reasons. When they click **Finish**, the command prints a summary and writes
`style.yaml`, `brief.yaml` and their document. Read them.

The page with video examples of every option (layouts, interface graphics, mockups, textured effects, zoom, sound) is at `/v3` on the
same server; `./fyem onboard --step C7` opens one card.

### 6. After the onboarding

Follow `CLAUDE.md`:
1. The personal-brand strategy (`docs/STRATEGY.md`): you wrote it at the first hand-off and they corrected it. Add what the rest of
   the onboarding taught you (their best videos, their brand book) without undoing their corrections, and ask the open questions.
2. Ask for their first video: *"Put your raw video in a folder and tell me what it's about."*

Next time, they can open their assistant directly in `~/FramingYou`, so it reads these notes by itself.

## Making a video

Before each video read `profiles/me/brief.yaml`, `strategy.yaml`, `taste/rules.yaml` and the reactions in `taste/log.yaml`.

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
Then deliver the MP4 with and without captions and the SRT.

**Them first.** The person talking is the video. Graphics stand behind and above them, key words in front stay under the chin and never
touch it, a full screen is a rare exception, and fix every `BUDGET CHECK` and `CHIN CHECK` line (`docs/LOOKS.md`).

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
