# Framing You Editing Machine

Your own AI video editor for talking-head videos. You film yourself, raw is fine; your AI assistant cuts the pauses and retakes (you
approve the cut), then edits with **your** style: captions, backgrounds and graphics that appear on the word you say, hand-drawn marks, sounds that follow the movement, one calm zoom on a key idea. You are the video: your face is never covered, and you choose how much graphics there is. You get a
finished MP4, with and without captions, plus subtitles (SRT).

**9:16 and 16:9.** **Languages:** Romanian and English. **Computer:** a Mac with Apple Silicon (M1 or newer) and macOS 14 or newer, or Windows 10/11 on an Intel or AMD processor (**beta**).

## Before you start: free space

| | |
|---|---|
| **Free on your disk** | **15 GB at least, 25 GB to be comfortable** |
| The editor | about 5 GB when you install it, about 7 GB more with your first clip (the speech model and your onboarding) |
| Each video | up to 10 GB while it is being made; most of it can be deleted afterwards |

The installer checks this first and downloads nothing when there isn't enough. On a Mac you see it in System Settings > General > Storage, on Windows
in Settings > System > Storage.

## Start: one sentence to your AI assistant

Open your AI assistant (Claude Code, Codex, Cursor or Gemini CLI) and write:

> Set this up on my computer and start my Framing You onboarding: https://github.com/homeofself/framing-you

In Romanian, with every step and check written out: [docs/PROMPT_INSTALARE.md](docs/PROMPT_INSTALARE.md).

You don't need an account and you never have to log in anywhere. What happens, one thing at a time:

1. **Your assistant tells you which free programs it needs and what each one does**, and asks if you agree. Nothing is installed before your yes.
2. **It installs the editor** (10–20 minutes). On a Mac it first opens the installer of Homebrew, a free tool that brings the
   video programs: you click through a normal window and type your Mac's password there, once. Never type it in the chat.
3. **It asks for three things, one at a time**, and tells you how to get each: a 20–60 s clip of you talking to the camera (a phone is
   perfect), 5 screenshots of videos you like, your logo or colours. You put them in a folder called **Framing You** on your Desktop.
   Then it tells you what it will draw on your clip, and asks before it starts.
4. **Then a page opens in your browser.** You see your next video as eight photos of your own clip: you, a background with your idea on it, you again.
   Tap another photo and they change. Only photos, four short steps, about 10 minutes, once.

**Where it lives:** in one folder, `FramingYou`, in your home folder. You never have to open it; your own files are behind the Desktop
shortcut.

Everything stays on your computer. The onboarding page only runs locally.

**The complete guide** (what you need, the onboarding step by step, making a video, asking for changes, privacy, questions):
[docs/USER_GUIDE.md](docs/USER_GUIDE.md).

---

## For AI assistants: start here

The person who gave you this link wants their editor installed and their onboarding started. **Read `AGENTS.md` in this
repository and follow "First run" step by step.** In short:

1. Check the computer: a Mac with Apple Silicon, or Windows 10/11 on Intel or AMD (beta; `AGENTS.md` has its steps). Anything else:
   say kindly that it isn't supported yet and stop. Then **say how much space it needs and how much is free, before you download anything**.
2. Download it, no account and no `git` needed (on a Mac without Apple's developer tools `git` opens an install window: don't run it):
   `mkdir -p ~/FramingYou && curl -fsSL https://github.com/homeofself/framing-you/archive/refs/heads/main.tar.gz | tar xz --strip-components 1 -C ~/FramingYou`
   (Windows: the PowerShell line in `AGENTS.md`, step 2).
3. In `~/FramingYou`, read `AGENTS.md` and `CLAUDE.md` before running anything.
4. Run `./setup/install.sh --what ro` (or `en`; Windows: `setup\install.ps1 -What ro`): it prints what each program does. Tell the person **all of it and
   wait for their yes**. Then on a Mac run `./setup/homebrew.sh --yes` and follow what it prints (the person types their password in the window it opens), then
   `./setup/install.sh --yes` (Windows: only `setup\install.ps1 -Yes`). It brings the programs that are missing.
5. Run `./fyem materials` and ask the person for **the one thing it names**. Repeat until it says everything is in, tell them what it prints about the
   visuals, wait for their yes, and run `./fyem materials --yes`.
6. Run `./fyem strategy`, study what it lists and write the two short files it asks for.
7. **Only then** start `./fyem onboard` in the background and guide the person through the page.

Never ask the person to log in, to use a terminal, or to write a password in the chat.

---

## What is here

```
engine/            the engine (the same for everyone)
  onboard/         the onboarding page, its server, the example videos
profiles/_template the starter profile (open-source fonts, synthesised sounds)
docs/              USER_GUIDE.md (for the creator), ENGINE.md (how it works), ONBOARDING.md (the process), ROUGH_CUT.md,
                   LOOKS.md, LIBRARY.md (backgrounds, marks, sounds), ELEMENTS.md, WINDOWS.md, HANDMADE_LIBRARY.md, an example edit.py
setup/             install.sh, the pinned requirements, self-checks
AGENTS.md          the guide for any AI assistant (first run, rules)
CLAUDE.md          the engine notes for the assistant
skills/            one creator's finished style, as a skill (see skills/README.md); not your default
```

## Make a video (after the onboarding)

Put your video in a folder and tell your assistant what you want. With raw footage it first makes the rough cut and you approve it in
your browser. Then it creates the edit: writes what appears when (always tied to the
words you say), renders, and checks the result frame by frame. The finished files land next to your video; your original is never
changed.

## A finished style, as a skill

[`skills/framing-reality-shorts`](skills/README.md) is the founder's own editing style, written down so an AI assistant can repeat it. It shows
what a finished style looks like. It is never applied to your videos by itself: yours comes from the onboarding.

## Update

Ask your assistant: *"Update my Framing You editor."* (It runs `./fyem update` in `~/FramingYou`. Your style, your files and your videos are kept.)

## Licence

MIT (`LICENSE`). Some parts are under their own licences: the fonts (OFL), the example videos, the Framing You name,
and one model downloaded at first use, the word-timing model, which is **non-commercial** (CC-BY-NC 4.0). Details: `NOTICE.md`.
