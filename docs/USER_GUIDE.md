# Framing You Editing Machine: the complete guide

Your own AI video editor for talking-head videos. You film yourself and cut your takes; your AI assistant does the rest, in **your**
style: captions, photos and clips that appear on the word you say, hand-drawn marks, interface graphics, sound, a subtle zoom on
your key ideas. Your face is never covered. You get a finished MP4, with and without captions, plus subtitles and a project file
for Premiere or DaVinci.

This guide is for you, the creator. You never need to type a command: your assistant does that. The commands are here so you know
what it is doing, and so any assistant can follow along.

**Contents**

1. [How it works](#1-how-it-works)
2. [What you need](#2-what-you-need)
3. [Install (once, 10–20 minutes)](#3-install-once-1020-minutes)
4. [The onboarding: your style (once, about 30 minutes)](#4-the-onboarding-your-style-once-about-30-minutes)
5. [After the onboarding: your strategy and your document](#5-after-the-onboarding-your-strategy-and-your-document)
6. [Making a video](#6-making-a-video)
7. [Asking for changes](#7-asking-for-changes)
8. [What can appear on screen](#8-what-can-appear-on-screen)
9. [Changing your style later](#9-changing-your-style-later)
10. [Your files](#10-your-files)
11. [When something goes wrong](#11-when-something-goes-wrong)
12. [Privacy, rights and safety](#12-privacy-rights-and-safety)
13. [Updating, backing up, removing](#13-updating-backing-up-removing)
14. [Questions people ask](#14-questions-people-ask)
15. [Words used in this guide](#15-words-used-in-this-guide)
16. [Command reference (for your assistant)](#16-command-reference-for-your-assistant)

---

## 1. How it works

```
 you                 your AI assistant              the editor, on your computer          you get
 ───                 ─────────────────              ────────────────────────────          ───────
 film + cut     ──▶  reads what you say,      ──▶   transcribes, times every word,  ──▶   MP4 with captions
 your video          decides what appears           cuts you out, draws, mixes,           MP4 without captions
 + photos            on which word                  renders                               SRT subtitles
                                                                                          XML for Premiere / DaVinci
```

- **The editor** (this repository) does the heavy work on your computer: transcription, word timing, face tracking, the cutout that
  keeps you in front of the graphics, captions, sound and the final render.
- **Your AI assistant** (Claude Code, Codex, Cursor or Gemini CLI) is the editor's hands and judgment. It reads your transcript,
  decides what appears on which word, writes it down, runs the editor and checks every frame before you see the result.
- **Your style** is set once, in the onboarding, and kept in a folder of yours (`profiles/me`). Every video follows it. You can
  change it whenever you like.

Every edit is tied to a **spoken word**, never to a hand-typed second. So the photo of your invoice appears exactly when you say
"invoice", and it still does after you re-cut a sentence.

---

## 2. What you need

| | |
|---|---|
| **Computer** | A Mac with Apple Silicon (M1 or newer), or a Windows 10/11 PC with an Intel or AMD processor (**beta**). Not yet: Intel Macs, Linux, Windows on ARM (Snapdragon laptops). |
| **Memory** | 16 GB recommended. Minimum requirements are still being measured. |
| **Free disk space** | About 8 GB for the install (the tools about 2 GB, the transcription model about 3 GB, the word-timing model about 1.5 GB, the animation tools under 1 GB), plus a few GB per video while it renders. Keep 20 GB free to be comfortable. |
| **Internet** | For the install and your first video (the models download once). |
| **An AI assistant that works in a terminal** | Claude Code, Codex, Cursor (agent) or Gemini CLI, on your own plan with that company. |
| **Accounts** | None. No GitHub account, no Hugging Face account, no login anywhere. |
| **Languages** | Romanian and English (the onboarding page, the captions, the transcription). |
| **Formats** | 9:16 vertical (Reels, TikTok, Shorts) and 16:9 landscape (YouTube, LinkedIn). |

**Have ready for the onboarding:**
- a 20–60 second clip of you talking to the camera, in each format you use. A phone video is fine. With it, you see every choice
  on your own face;
- your logo, and your brand book if you have one (a PDF or images);
- optional: links to your best-performing videos, and to 5–20 videos whose style you like (anyone's).

---

## 3. Install (once, 10–20 minutes)

Open your AI assistant and write one sentence, with the link you were given:

> Set this up on my computer and start my Framing You onboarding: https://github.com/…

That's it. Your assistant reads the instructions in the repository (`AGENTS.md`), checks your computer, downloads the editor into a
folder called `FramingYou` in your home folder, installs everything and opens the onboarding in your browser.

### What you'll be asked to do yourself

Your assistant never types a password and never accepts licence terms for you. A few times, it will ask you to do one small thing,
and tell you exactly what you'll see:

**On a Mac**, only if a tool is missing:
1. It asks you to open **Terminal** and paste one line (it installs Homebrew, the standard Mac tool installer).
2. Terminal asks for your **Mac password**. Type it and press Enter. Nothing shows while you type; that's normal.
3. You tell the assistant "done", and it continues.

**On Windows**, only if a tool is missing:
1. It asks you to open **PowerShell** (Start menu → type *PowerShell* → Enter) and paste this line:
   ```powershell
   winget install -e --id Python.Python.3.11; winget install -e --id OpenJS.NodeJS.LTS; winget install -e --id Gyan.FFmpeg; winget install -e --id Git.Git
   ```
2. It asks whether you agree to the source agreement terms: type **Y** and press Enter.
3. Windows asks "Do you want to allow this app to make changes?": click **Yes**. This can happen a few times, once per tool.
4. You tell the assistant "done", and it continues.

Where you put the folder matters. `FramingYou` goes in your home folder (`~/FramingYou` on a Mac, `C:\Users\<you>\FramingYou` on
Windows), **not** on the Desktop or in Documents: those are often synced to iCloud or OneDrive, which breaks large video files.

### What a finished install looks like

The installer ends with a few self-checks, then your assistant tells you something like:

> Everything is installed (12 minutes). I'm opening your onboarding in the browser now.

---

## 4. The onboarding: your style (once, about 30 minutes)

A page opens in your browser. It runs only on your computer (its address starts with `http://127.0.0.1`). Every click is saved, so
you can close it at any time and continue later: ask your assistant to *"continue my onboarding"*, or double-click **Start
Onboarding Process** in the `FramingYou` folder.

The page has four parts.

### A. Start
| Step | What it asks | Tip |
|---|---|---|
| A1 Welcome | | |
| A2 Format | 9:16 vertical, 16:9 landscape, or both | In 16:9 the graphics place themselves in the free part of the frame. |
| A3 Your clip | 20–60 s of you talking to the camera | **Upload it.** Then "See it on my clip" shows the captions, fonts, emphasis and zoom on your own face. If you make both formats, upload one clip for each. |
| A4 Brand book | A PDF, images or a link | Its colours (and, without reference videos, its fonts) pre-fill the next steps. |
| A5 Your brand | Your name or brand, handle, the language you speak in your videos, website, text colour, accent colour | |

### B. About you
These answers are what make the assistant edit like you, not like everyone else.

| Step | What it asks |
|---|---|
| B1 What you do | Your business, in your words. |
| B2 Mission | Why you do it. |
| B3 Your audience | Who you talk to: a real person, with their problem. |
| B4 Where you publish | Instagram, TikTok, YouTube Shorts, YouTube, LinkedIn, Facebook. |
| B5 Kind of content | Educational, personal stories, opinion, behind the scenes, case studies, industry news, sales. Tick all that apply. |
| B6 How you want to come across | Sliders between opposites: drag each towards what fits you. |
| B7 Rhythm | How long your videos are, and how often something should appear on screen. |
| B8 The final action | What people should do after watching: follow, DM, join your list, visit your site, buy, or nothing. |
| B9 Your best-performing videos | Optional links. They are downloaded to your computer and transcribed; your assistant studies their hooks and structure (not their topics) to write your scripting guide. |
| B10 What the engine understood | A summary sentence of you. Correct it if it's wrong. |

**Example answer (B3, your audience):**
> Women aged 30–45 who run a small service business alone, work 60 hours a week and feel guilty about raising their prices.

The more specific, the better the edits: your assistant uses this to decide which ideas deserve a graphic.

### C. Your style
First, **C0** asks how to choose your style:
- **From videos I like** (recommended): paste 5–20 videos you admire. Your assistant studies them as design (type, colours,
  animations, pace), then proposes a style **inspired** by them, never copied, rendered on your own clip. You skip C1–C16 and go
  straight to the proposal (C17).
- **I pick from examples:** you go through the cards C1–C16 and choose what you like, with a video example for each option.

| Step | What you choose |
|---|---|
| C1 Font family | Serif, sans-serif, monospace or handwritten. |
| C2 The exact font | Free, open-licence fonts, or your own. |
| C3 Captions | 1–2 words at a time under your chin, or whole phrases; size and place. |
| C4 Emphasis | How key words stand out: italic, bold, colour, a highlight box, or a hand-drawn marker (underline, swipe, circle, box, wave). |
| C5 Photos and B-roll | What may be used: a photo that pops in above your head, a photo beside your head, B-roll in a card, a round clip, full-screen B-roll. |
| C6 How elements enter | A straight pop, slide + blur, fade + blur, or zoom + blur. |
| C7 Backgrounds and layout | Layouts that may be used: your footage moved down over an animated background (black, white or a video of yours), a background on the top third, green screen, full-screen B-roll. |
| C8 Interface graphics | Glass notifications, search bars, alerts, cards (original designs). |
| C9 Doodles and annotations | Icon flows with arrows, free shapes, icon lists with a counter, box diagrams, speech bubbles, handwritten titles, marker circles, annotations. |
| C10 Mockups and social | Your site in a browser, a client's message, a phone comment then DM, a phone conversation, notifications, comments, a post, a follow button. |
| C11 Titles | A title and subtitle above your head, no graphics. |
| C12 Charts and maps | A map with a route, a chart. |
| C13 Custom effects | Effects with texture and motion blur. |
| C14 Cutout | Whether cards sit behind your head or beside it. |
| C15 Zoom on key ideas | None, a slow push-in, a punch-in, or a push-in that returns. |
| C16 Sound | The pop sound and the music mood. Press ▶ to hear each; "My own" lets you upload a sound. |
| C17 Your assistant's proposal | (with "From videos I like") Every proposed choice and original element, rendered on your clip. Approve what you like; for the rest, write briefly what you'd want instead and your assistant redoes it. |

"See it on my clip" works on C1, C2, C3, C4 and C15. The first time, the page prepares your clip in the background (a few minutes,
once per clip); after that each preview is quick.

### D. Delivery
| Step | What it asks |
|---|---|
| D1 Delivery | What you get with each video: MP4 with captions, MP4 without captions, XML, SRT. |
| D2 Final test | (coming in a later version) 15 seconds with your whole style. |
| D3 Done | Click **Finish** ("Finalizează"). Your style files are written and your assistant gets the summary. |

---

## 5. After the onboarding: your strategy and your document

When you click Finish, your assistant takes over:

1. **Your reference videos** (if you gave any): it writes `references.md` (what makes each one distinctive, the shared design
   language, and what must *not* be copied), then designs 3–5 **original** elements in that spirit, in your colours, and shows each
   on your clip. You keep the ones you like.
2. **Your personal-brand strategy:** it reads all your answers, your clip and your brand book as a strategist would, and writes
   `strategy.md` for you: your positioning, your audience and how aware they are of their problem, 3–5 content pillars, your
   voice, your offers, your call to action, hook patterns, key messages, and open questions. **Read it and correct it.** Every
   video is planned against it: which pillar it serves, which idea deserves a graphic or a zoom, the end card.
3. **Your video identity document** (`identitatea-mea-video.md` in Romanian, `my-video-identity.md` in English): everything you
   chose, in words, with a brief for any AI assistant on top. Download it from the page (.md, or .zip with your frame sheets and
   brand book) if you want to use it with another assistant.

---

## 6. Making a video

### 6.1 Film and cut

The editor adds everything **on top of** your video; it does not yet cut your raw footage. Before you hand it over:

- **Cut it yourself** (CapCut, Premiere, DaVinci, iMovie, your phone's editor): remove the pauses, the retakes and the mistakes.
  Keep it as you want it to play.
- **Don't add** captions, text, music or effects: the editor adds them, in your style.
- **Colour:** grade it as you like. The editor never changes your colours.
- **Format:** 9:16 or 16:9. Any size and frame rate works: if your video isn't already 1080×1920 (or 1920×1080) at 25 fps, the
  editor makes a converted **copy** in the project folder and edits that; your original is never changed. A clip that isn't 9:16 or
  16:9 (for example 4:5) is filled to the frame, so a little of the top and bottom is cropped.
- **HDR:** turn it off on your phone (or export in SDR). HDR footage looks washed out after editing.
- **Sound:** a clip-on or phone mic close to you beats any camera mic. The transcription, and so the timing of every graphic, depends
  on clear speech.

### 6.2 Gather what should appear

Put your video and everything you want on screen in one folder. Name the files after what you say when they should appear:

```
Videos/raising-prices/
  raising-prices.mp4        ← your cut video
  invoice.jpg               ← "…then the invoice came…"
  empty-calendar.png        ← "…my calendar was empty…"
  team-meeting.mp4          ← a B-roll clip (silent is fine)
  pricing-page.mov          ← a screen recording of your website
```

No pictures? That's fine. Your assistant can build the video from captions, doodles, interface graphics and zooms alone.

### 6.3 Tell your assistant

Open your assistant **inside the `FramingYou` folder**, so it reads its notes. Then say what the video is about. Examples:

**The short version**
> New video: Videos/raising-prices/raising-prices.mp4. It's about why I raised my prices. The photos are in the same folder.

**With your intentions**
> Edit Videos/raising-prices/raising-prices.mp4. It's for my "pricing confidence" pillar. The key moment is when I say "you don't
> sell hours". Put the invoice photo on "invoice" and the calendar on "empty". At the end, people should get my free guide.

**Only captions**
> Just my captions on Videos/quick-tip.mp4, nothing else on screen.

**In Romanian** (it works in your language)
> Video nou: Videos/preturi/preturi.mp4. E despre de ce mi-am crescut prețurile. Pozele sunt în același folder.

### 6.4 What your assistant does

1. **Creates a project** for the video (in `FramingYou/projects/`), converting a copy of the video if needed.
2. **Transcribes** and times every word, then **reads** the transcript with your strategy in mind.
3. **Proposes a plan** in plain words, for example:
   > I'll put the invoice on "invoice" (0:12) and the calendar on "empty" (0:19), a doodle flow for "cost → value → price" while you
   > explain it, accent words *price* and *value*, and a push-in on "you don't sell hours". OK?
4. **Renders** the video. It finds your face in every frame, cuts you out so the cards sit behind your head, draws the graphics,
   writes the captions, mixes the sound and masters the loudness for social platforms.
5. **Checks** the result frame by frame: that your face is never covered, captions stay inside the safe zone, and the sound levels
   are right. It fixes what it finds before showing you.
6. **Delivers** the files.

How long it takes depends on the length of the video and your computer. On a recent Mac, transcribing a minute of speech takes
seconds; the cutout and the final render take longest. On Windows without an NVIDIA graphics card, everything runs on the processor
and is slower.

### 6.5 What you get

The files go into the same folder as your video (unless you ask for another):

| File | What it is |
|---|---|
| `raising-prices_editat_final.mp4` | The finished video, with captions. Ready to post. |
| `raising-prices_editat_final_no-captions.mp4` | The same without captions, for platforms that add their own, or to re-caption elsewhere. |
| `raising-prices_editat.srt` | Subtitles, to upload separately (YouTube, LinkedIn). |
| `raising-prices_editat.xml` | A project for Premiere Pro or DaVinci Resolve: your footage, the graphics, the captions, the voice, the effects and the music on separate tracks, so an editor can adjust anything. |

The MP4s are mastered at −14 LUFS, the loudness the platforms expect, and checked so the sound doesn't clip after upload.

---

## 7. Asking for changes

Say what you want in your own words. Your assistant changes only what you asked and renders again (usually only the last steps).

| You say | What changes |
|---|---|
| "The invoice photo comes too early, put it on 'I opened the invoice'." | That photo's moment. |
| "The caption says *mă puc*, it should be *mă apuc*." | A transcript fix; the captions and timing follow. |
| "Remove the doodle in the middle." | That doodle. |
| "Highlight *value* too." | An extra accent word. |
| "No zoom in this one." | This video only. |
| "Bigger captions, just for this video." | A setting for this video only (`project.yaml`). |
| "From now on, always bigger captions." | Your style (`style.yaml`): every future video. |
| "Put my website on screen when I mention it." | Your assistant asks you for a screen recording, or uses a browser mockup. |
| "The card covers my head at 0:34." | It checks the cutout and the face tracking first (that's almost always the cause), then fixes it. |

The difference between **this video** and **always** matters: say "always" or "from now on" when you mean your style.

---

## 8. What can appear on screen

Everything below follows your style (fonts, colours, accent, sound) and appears on a spoken word.

**Captions**
- 1–2 words at a time on one fixed line under your chin (9:16), or whole phrases centred at the bottom (16:9);
- key words in your accent: italic, bold, colour, a highlight box, or one of five hand-drawn markers;
- a "punch" word: one big word in capitals.

**Pictures**
- photo cards that pop in above your head (9:16) or in the free part of the frame (16:9), with you in front;
- a card beside your head instead of above it;
- B-roll clips playing inside a card;
- a hand-drawn underline or circle on a photo, drawn on the word;
- a clip cut out as a circle (a clock, a face).

**Hand-drawn**
- doodle flows: 1–4 hand-drawn icons joined by curved arrows, each arriving on its word;
- custom drawings and handwriting, still or gently "boiling" like an animation drawn by hand.

**Screens and interfaces**
- a screen recording inside a browser window (your website, a tool);
- a phone: a comment typed and posted, then the private conversation;
- glass notifications, search bars, widgets, alerts and cards (original designs, with the moment's footage blurred behind);
- the original elements designed for you from your reference videos.

**Movement**
- a subtle zoom on a handful of key ideas (none, push-in, punch-in, or push-in and return), never while a picture or doodle is on
  screen.

**Sound**
- a pop on each new picture (your own sound, or the built-in one);
- tick-tock, marker, typing, chime and whoosh where they fit;
- your music quietly under your voice (if your profile has a track; music packs are coming).

**Rules the editor always keeps**
- Your face is never covered.
- Every element is tied to a spoken word.
- Your source video is never changed.

---

## 9. Changing your style later

- **Ask your assistant:** *"I want my accent words in yellow from now on"*, *"Switch my captions to whole phrases"*, *"Use a calmer
  pop."*
- **Redo one step of the onboarding:** *"Reopen the captions step of my onboarding"*. Your assistant runs
  `./fyem onboard --step C3`, you choose again, click Finish, and your style is updated.
- **For one video only:** say "only for this video".
- **New reference videos:** *"Here are 5 more videos I like, update my proposal."*

---

## 10. Your files

```
FramingYou/
  profiles/me/                       ← YOU: keep a backup of this folder
    onboarding.json                  every answer you gave
    style.yaml                       your style, as the editor reads it
    brief.yaml                       who you are, for your assistant
    strategy.md / strategy.yaml      your personal-brand strategy
    identitatea-mea-video.md         your video identity document (my-video-identity.md in English)
    references.md                    the study of your reference videos (if any)
    elements/                        the original elements designed for you
    fonts/  sfx/  music/             your fonts, sounds and music
    refs/  viral/                    downloaded reference videos and your best videos (study material)
    test/                            your onboarding clip(s)
  projects/<video>/                  one folder per video
    project.yaml                     this video's settings
    edit.py                          what appears when, written by your assistant
    work/                            the editor's working files (can be rebuilt)
  engine/  docs/  setup/             the editor itself (replaced at each update; don't edit)
```

`profiles` and `projects` are yours: an update never touches them.

---

## 11. When something goes wrong

**Your assistant repairs it.** When a step fails, it reads the error, finds the cause, chooses the fix and applies it, then tells you
in one sentence what happened. You don't have to choose between technical options. Examples of what you might read:

> Windows didn't know yet where the video tool was installed; I fixed that, continuing.

> Your graphics card isn't set up for this, so I'm transcribing on the processor; it's a bit slower, nothing else changes.

It only asks you for what is yours to do: a password, the Windows **Yes** prompt, accepting licence terms, or restarting the computer.
It never switches off your antivirus, Windows Defender, the firewall or other security checks to make something work, and never
deletes your files without asking.

If three different fixes don't solve a problem, it stops, tells you plainly what works and what doesn't, and writes a
`support-report.txt` in the `FramingYou` folder that you can send to whoever gave you the editor.

**Things you can check yourself**

| What happens | What to do |
|---|---|
| The onboarding page didn't open | Ask your assistant for the address, or double-click **Start Onboarding Process** in `FramingYou`. |
| "Preparing your clip" takes a while | Normal the first time (a minute or two); it happens once per clip. |
| A word is wrong in the captions | Tell your assistant the right word; it's fixed in the transcript, so it stays fixed. |
| A card covers your face | Tell your assistant the time; it checks the cutout. |
| A reference video from Instagram didn't download | Tick "use my browser's login" on the page, or drop the video file instead of the link. |
| Your disk is almost full | Ask your assistant how much each video uses; it can remove the working files of finished videos (it asks first). |
| Your assistant doesn't seem to know your style | Make sure you opened it **inside the `FramingYou` folder**. |

**Windows (beta)** is new: if something odd happens, your assistant handles it the same way, and the report helps us fix it for
everyone.

---

## 12. Privacy, rights and safety

- **The editor runs on your computer.** Your videos, your photos and your answers stay there. The onboarding page runs only on your
  computer (`127.0.0.1`), not on a website.
- **Your AI assistant is an online service.** What it reads (your transcripts, the frames it checks, your answers, your strategy)
  goes to the company behind it (Anthropic, OpenAI, Google, Cursor), under your plan's terms with them.
- **Nothing else leaves your computer**, except downloading the tools and models, and the videos you paste links to.
- **"Use my browser's login"** (for Instagram links) lets the downloader use the login your own browser already has, on your computer
  only. It's off unless you tick it.
- **Reference videos are study material.** They are downloaded only to your computer, studied for their design and pace, and never
  put into your videos: no frames, no audio, no graphics. What's designed for you is inspired by them, never a copy. Ask your
  assistant to delete them whenever you want.
- **Fonts:** the built-in fonts are free, open-licence fonts. If you add your own, make sure your licence allows video use.
- **Music, photos and B-roll:** use only what you have the rights to.
- **No accounts, no passwords:** nothing here needs a login, and your assistant never types a password for you.

---

## 13. Updating, backing up, removing

**Update:** ask *"Update my Framing You editor."* Your assistant downloads the latest version and re-runs the installer. Your profile
and projects are kept.

**Back up:** copy `FramingYou/profiles/me` somewhere safe (a USB drive, your cloud storage). It holds your whole style, strategy and
document, and is small. Videos you finished are already next to their originals.

**Move to a new computer:** install as in [section 3](#3-install-once-1020-minutes), then copy your `profiles/me` folder into the new
`FramingYou/profiles/`.

**Remove:** delete the `FramingYou` folder (keep your `profiles/me` backup first). The downloaded models live in your home folder's
hidden cache folders (`.cache/huggingface`, `.cache/torch`, and the npm cache); delete those too to free the space, if no other
program uses them.

---

## 14. Questions people ask

**Do I need to know how to code?** No. You talk to your assistant in plain words.

**Which AI assistant is best?** Any of Claude Code, Codex, Cursor or Gemini CLI can do it. Use the one you already pay for.

**Does it cut my pauses and retakes?** Not yet. Cut your video first (section 6.1); the editor does everything after that.

**Can I edit the result myself?** Yes. Open the XML in Premiere Pro or DaVinci Resolve: every graphic, caption and sound is on its
own track.

**Can it make a 16:9 version of my 9:16 video?** No. Film each format for its platform; the editor edits both.

**Which languages?** Romanian and English, for the page, the captions and the transcription.

**Does it post for me?** No. You get the files and post them yourself.

**Can two people or two brands use it on one computer?** Yes: each gets their own profile folder (`profiles/<name>`). Tell your
assistant which profile a video is for.

**Does it work without the internet?** Stay connected: the install, the first video (the models download then), updates and
reference downloads need the internet. The editing itself runs on your computer.

**Will my videos look like everyone else's?** No. Your style comes from your answers, your brand and the videos you like, and your
assistant plans each video against your own strategy.

**I'm on Windows. Is it safe to try?** Yes. It's labelled beta because it's new, not because it's risky: it installs only standard
tools (Python, Node, ffmpeg, Git), keeps the editor in the `FramingYou` folder (the models go to the usual cache folders), and
your assistant never turns off a security protection to make it work.

---

## 15. Words used in this guide

| Word | Meaning |
|---|---|
| **Accent** | A key word shown differently in the captions (colour, italic, a marker). |
| **B-roll** | Extra footage shown over your talking (a clip of your hands working, a place). |
| **Boil** | The gentle wobble of a hand-drawn line, like a drawn animation. |
| **Card** | A photo or clip shown in a rounded frame, above or beside your head. |
| **Cutout** | The editor separating you from your background, so graphics can sit behind your head. |
| **Doodle** | A hand-drawn icon, arrow, underline or note. |
| **LUFS** | The unit of loudness the platforms use; −14 LUFS is their standard. |
| **Onboarding** | The one-time page where you set your style. |
| **Profile** | Your folder of style, strategy and document (`profiles/me`). |
| **Project** | One video's folder, with its settings and working files. |
| **Render** | Making the final video file. |
| **Safe zone** | The part of the screen not hidden by the platform's buttons and text. |
| **SRT** | A subtitle file you can upload next to your video. |
| **XML** | A project file that video editing programs can open. |

---

## 16. Command reference (for your assistant)

You never need these, but here they are. On Windows, write `.\fyem.cmd` instead of `./fyem`.

| Command | What it does |
|---|---|
| `./setup/install.sh` (Windows: `powershell -NoProfile -ExecutionPolicy Bypass -File setup\install.ps1`) | Install or repair. Safe to run again. |
| `./fyem onboard` | Open the onboarding (continues where you left off). |
| `./fyem onboard --step C3` | Reopen one step. |
| `./fyem strategy --profile profiles/me` | Gather everything for the strategy; `--check` validates `strategy.yaml`. |
| `./fyem refs --profile profiles/me` | Finish downloading and measuring reference videos; `--add <link>` adds one. |
| `./fyem new projects/raising-prices --source ~/Videos/raising-prices/raising-prices.mp4 --profile profiles/me` | Create a project for a video (a converted copy is made if it isn't 1080×1920 / 1920×1080 at 25 fps). |
| `./fyem run projects/raising-prices` | Run every step. |
| `./fyem run projects/raising-prices --from graphics` | Re-run after a change to what appears on screen. |
| `./fyem run projects/raising-prices --only captions,render` | Re-run some steps only. |
| `./fyem steps` | List the steps. |

The steps, in order: `audio`, `transcribe`, `align`, `cuts`, `edl`, `faces`, `plan`, `matte-inputs`, `matte`, `refine`,
`graphics`, `captions`, `music`, `sfx`, `master`, `render`, `export`, `qa`. Each writes a log in `<project>/work/logs/<step>.log`.

For how the editor works inside, see [ENGINE.md](ENGINE.md). For how the assistant runs the onboarding, see
[ONBOARDING.md](ONBOARDING.md). For the strategy, see [STRATEGY.md](STRATEGY.md). Windows details: [WINDOWS.md](WINDOWS.md).
