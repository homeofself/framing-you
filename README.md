# Framing You Editing Machine

Your own AI video editor for talking-head videos. You film yourself, raw is fine; your AI assistant cuts the pauses and retakes (you
approve the cut), then edits with **your** style: captions, graphics that appear on the word you say, hand-drawn marks, sound, a subtle zoom on your key ideas. Your face is never covered. You get a
finished MP4, with and without captions, plus subtitles (SRT).

**9:16 and 16:9.** **Languages:** Romanian and English. **Computer:** a Mac with Apple Silicon (M1 or newer), or Windows 10/11 on an Intel or AMD processor (**beta**).

## Start: one sentence to your AI assistant

Open your AI assistant (Claude Code, Codex, Cursor or Gemini CLI) and write:

> Set this up on my computer and start my Framing You onboarding: https://github.com/homeofself/framing-you

You don't need a GitHub account, and you never have to log in anywhere. Your assistant installs everything (10–20 minutes the
first time), then opens the onboarding in your browser and tells you exactly what to do at each step. The onboarding takes about
40 minutes, once, in two sittings. You can stop at any time and continue later.

**Have ready:** a 20–60 s clip of you talking to the camera (a phone video is fine), a few texts you wrote, images you love and
screenshots of graphics you like, your logo, and your brand book if you have one.

Everything stays on your computer. The onboarding page only runs locally.

**The complete guide** (what you need, the onboarding step by step, making a video, asking for changes, privacy, questions):
[docs/USER_GUIDE.md](docs/USER_GUIDE.md).

---

## For AI assistants: start here

The person who gave you this link wants their editor installed and their onboarding started. **Read `AGENTS.md` in this
repository and follow "First run" step by step.** In short:

1. Check the computer: a Mac with Apple Silicon, or Windows 10/11 on Intel or AMD (beta; `AGENTS.md` has its steps). Anything else:
   say kindly that it isn't supported yet and stop.
2. Clone, no account needed: `git clone --depth 1 https://github.com/homeofself/framing-you.git ~/FramingYou`
   (no git: download `https://github.com/homeofself/framing-you/archive/refs/heads/main.zip` and unzip it to `~/FramingYou`).
3. In `~/FramingYou`, read `AGENTS.md` and `CLAUDE.md` before running anything.
4. Run `./setup/install.sh` (Windows: `setup\install.ps1`), then start `./fyem onboard` (Windows: `.\fyem.cmd onboard`) in the
   background and guide the person through it.

Never ask the person to log in to GitHub or any other service, and never type a password for them.

---

## What is here

```
engine/            the engine (the same for everyone)
  onboard/         the onboarding page, its server, the example videos
profiles/_template the starter profile (open-source fonts, synthesised sounds)
docs/              USER_GUIDE.md (for the creator), ENGINE.md (how it works), ONBOARDING.md (the process), STRATEGY.md,
                   ROUGH_CUT.md, ELEMENTS.md, WINDOWS.md, HANDMADE_LIBRARY.md, an example edit.py
setup/             install.sh, the pinned requirements, self-checks
AGENTS.md          the guide for any AI assistant (first run, rules)
CLAUDE.md          the engine notes for the assistant
```

## Make a video (after the onboarding)

Put your video in a folder and tell your assistant what you want. With raw footage it first makes the rough cut and you approve it in
your browser. Then it creates the edit: writes what appears when (always tied to the
words you say), renders, and checks the result frame by frame. The finished files land next to your video; your original is never
changed.

## Update

Ask your assistant: *"Update my Framing You editor."* (It runs `git pull` in `~/FramingYou`. Your profile and projects are kept.)

## Licence

MIT (`LICENSE`). Some parts are under their own licences: the fonts (OFL), the example videos, the Framing You name,
and one model downloaded at first use, the word-timing model, which is **non-commercial** (CC-BY-NC 4.0). Details: `NOTICE.md`.
