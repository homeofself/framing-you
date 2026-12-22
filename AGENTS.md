# Framing You Editing Machine: guide for any AI assistant

You are helping a creator (an entrepreneur, usually not technical) install their AI video editor and define their style. This file
is for every assistant: Claude Code, Codex, Cursor, Gemini CLI and others. The engine notes are in `CLAUDE.md`; read them too, they
apply to every assistant, not only Claude.

## How to talk to the creator

- Use their language (Romanian or English, or whatever they write in). Plain words, short messages, one step at a time.
- Their questions about what the editor does, the onboarding, privacy or files: answer from `docs/USER_GUIDE.md`, which is
  written for them. Don't promise what it lists as not built yet.
- Before each step, say what you are about to do and how long it takes. After it, say what happened.
- When they must do something themselves (a password prompt, a click), say exactly what they will see and what to do.

## Rules

- **Never** ask the creator to log in to GitHub, Hugging Face or any other service. Nothing here needs an account.
- **Never** type a password, never run `sudo` or an administrator prompt, and never accept licence terms for them. Steps that need
  their password, a "Yes" in a Windows prompt or an "I agree" are done by the creator, with the exact words to follow (below).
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
   the computer. Give the exact words and what they will see, then wait.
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

### Windows: the usual errors and their fix

| What you see | Cause | Fix (you do it unless it says *creator*) |
|---|---|---|
| `ffmpeg`, `node`, `npx`, `git` or `py` "is not recognized", right after the winget line | your terminal started before they were installed | the editor's commands and `install.ps1` already re-read the PATH. For your own commands, start them with `$env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User");` |
| "running scripts is disabled on this system" | the PowerShell execution policy | run `powershell -NoProfile -ExecutionPolicy Bypass -File setup\install.ps1` (that one run only). Don't change the policy |
| `py -3.11` not found, or "No suitable Python runtime" | Python 3.11 missing (another version doesn't count) | *creator* runs `winget install -e --id Python.Python.3.11`, then run the installer again |
| "DLL load failed" or "The specified module could not be found" when importing torch, onnxruntime, cv2 or ctranslate2 | the Microsoft Visual C++ runtime is missing | *creator* runs `winget install -e --id Microsoft.VCRedist.2015+.x64` and clicks Yes. Then repeat the step |
| `pip` can't find a version of a package | Python is not 3.11 64-bit, or the network dropped | check `py -3.11 -c "import struct; print(struct.calcsize('P') * 8)"` gives 64; otherwise run the installer again |
| "path too long", or files that can't be found deep inside `.venv` | the folder is too deep | move `FramingYou` to `C:\Users\<name>\FramingYou` and run the installer again (it rebuilds `.venv`; `profiles` and `projects` move with it) |
| the folder is in OneDrive, "cloud file provider", videos that won't read | OneDrive keeps files online only | move `FramingYou` out of OneDrive as above. For a video kept in OneDrive, copy it into the project folder (a copy; the original stays) |
| "asr: … transcribing on the processor" | no NVIDIA card, or its libraries (cuBLAS, cuDNN) aren't installed | nothing to fix: this is normal and only slower. Don't install CUDA unless the creator asks for speed |
| transcription very slow or out of memory | the processor with the largest model | for that video: `style: {transcribe: {faster_model: large-v3-turbo}}` in `project.yaml`; close other apps |
| the cutout (`matte`) fails with CUDA, DirectML or onnxruntime | the graphics card path of the cutout | `style: {matte: {device: cpu}}` in `project.yaml`, then `--from matte` |
| `UnicodeDecodeError` or `'charmap' codec` | a command ran without UTF-8 | run through `.\fyem.cmd`, or set `$env:PYTHONUTF8 = "1"` first |
| a reference link doesn't download (403, "Sign in to confirm") | the site changed, or wants a login | `.venv\Scripts\python -m pip install -U yt-dlp`, then retry. Instagram: the creator ticks "use my browser's login" on the page, or drops the video file instead |
| "No space left on device" | the disk is full | tell them how much is free and how much is needed (about 8 GB to install, plus a few GB per video while it renders). Offer to remove the `work/` folders of finished videos, and ask first |
| Windows Defender or SmartScreen blocks a file | a security check | don't turn it off. Tell them what was blocked and ask; usually cloning with `git` (not the zip) avoids it |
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

### 2. The tools the installer needs (Mac)

```bash
command -v brew; command -v git; command -v ffmpeg; command -v python3.11; command -v node
```

- **No `brew` (Homebrew):** it asks for the Mac password, so the creator installs it. Tell them: *"Open the Terminal app (press
  Cmd+Space, type Terminal, press Enter), paste the line from https://brew.sh, press Enter, type your Mac password when asked (you
  won't see the letters, that's normal), and tell me when it says it's done."* If it prints "Next steps" with two or three commands,
  ask them to run those too. Then check again.
- **No `git`:** macOS offers to install the Command Line Tools: ask them to click **Install** in the window that appears and to
  tell you when it finishes.
- Then install the rest yourself:

```bash
brew install ffmpeg python@3.11 node
```

### 2. The tools the installer needs (Windows)

Check in PowerShell: `Get-Command ffmpeg, py, node, git -ErrorAction SilentlyContinue`. If any is missing, the creator installs them
(winget asks them to accept the licence terms, and Windows asks them to click **Yes**). Tell them: *"Open PowerShell (Start menu,
type PowerShell, press Enter), paste this line, press Enter, answer Y when it asks about the terms and click Yes when Windows asks.
Tell me when it's done."*

```powershell
winget install -e --id Python.Python.3.11; winget install -e --id OpenJS.NodeJS.LTS; winget install -e --id Gyan.FFmpeg; winget install -e --id Git.Git
```

No `winget`: ask them to install **App Installer** from the Microsoft Store first.

### 3. Get the editor (no account needed)

```bash
git clone --depth 1 https://github.com/homeofself/framing-you.git ~/FramingYou
```

On Windows: `git clone --depth 1 https://github.com/homeofself/framing-you.git "$HOME\FramingYou"`.

Use `~/FramingYou` (Windows: `C:\Users\<name>\FramingYou`), not the Desktop or Documents: they are often synced to iCloud or OneDrive,
which breaks large videos. If the folder already exists, don't clone again: `git pull` inside it.

### 4. Install (10–20 minutes the first time)

```bash
cd ~/FramingYou && ./setup/install.sh
```

On Windows, in `~\FramingYou`:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File setup\install.ps1
```

It checks the tools, builds a local Python environment, fetches HyperFrames and runs the self-checks. Tell the creator it is working
and roughly how long it takes. If it stops, the last line says what is missing and how to fix it; fix it and run it again (it is safe
to run again). The first video later downloads the speech-recognition model (about 3 GB) once.

### 5. Before the onboarding: collect their things, one at a time

First make a folder `FramingYou materials` on their Desktop and open it for them. Then ask for **one item per message**, say in one
sentence why you want it and how to get it, and **wait** until they have it (or say they don't) before asking for the next:

1. **A clip** of 20–60 s talking to the camera, in each format they use (9:16 vertical, 16:9 wide). A phone video is fine.
   **Required:** every choice is shown on **their own** face.
2. **5 captions they love:** screenshots of videos whose captions they like (pause on the caption, take a screenshot; tell them the
   keys on their computer or phone).
3. **5 graphics they love:** screenshots of titles, cards, lists, drawings from videos or posts. Most creators have no reference
   videos: screenshots are the main path.
4. **Their brand:** logo, brand book (PDF or images) or just the colour codes. Nothing yet is fine.
5. **2–5 texts they wrote:** posts, emails, an offer page. Unpolished.
6. **5–10 images of anything they love, and 2–3 they can't stand.**
7. **Their website or social page**, and optionally links to their own best videos.

Don't send the whole list at once. Never do anything with what is in the folder beyond this onboarding. They add each item on the
page at the step that asks for it.

### 6. The onboarding (about 40 minutes, once, in two sittings)

Start it **in the background**, so you can keep talking to them:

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

### 7. After the onboarding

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

Any size or frame rate is fine: when a file isn't 1080x1920 / 1920x1080 at 25 fps, `new` writes a converted copy into the project
folder (the original is never changed). Tell the creator in one line when that happens. HDR footage looks washed out: ask for an SDR
export.

**Corrections:** `./fyem review <project>` on a finished video saves each reaction to `profiles/me/taste/log.yaml`. A reaction
repeated 3 times, or accepted by the creator, becomes a `confirmed` rule in `rules.yaml`. Log corrections they give you in chat
there too.

## Updating

```bash
cd ~/FramingYou && git pull && ./setup/install.sh
```

(Windows: `git pull`, then `powershell -NoProfile -ExecutionPolicy Bypass -File setup\install.ps1`.)

`profiles/` and `projects/` are never touched by an update.
