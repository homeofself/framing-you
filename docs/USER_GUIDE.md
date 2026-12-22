# Framing You Editing Machine: the complete guide

Your own AI video editor for talking-head videos. You film yourself; your AI assistant cuts your pauses and retakes (you approve
the cut), then does the rest in **your** style: captions, photos and clips that appear on the word you say, hand-drawn marks,
interface graphics, sound, a subtle zoom on your key ideas. Your face is never covered. You get a finished MP4, with and without
captions, plus subtitles and a project file for Premiere or DaVinci.

This guide is for you, the creator. You never need to type a command: your assistant does that. The commands are here so you know
what it is doing, and so any assistant can follow along.

**Contents**

1. [How it works](#1-how-it-works)
2. [What you need](#2-what-you-need)
3. [Install (once, 10–20 minutes)](#3-install-once-1020-minutes)
4. [The onboarding: your taste (once, about 40 minutes)](#4-the-onboarding-your-taste-once-about-40-minutes)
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
 film (raw is   ──▶  decides what to cut       ──▶  transcribes and times every word ──▶  a rough cut you approve
 fine)               and what appears on            cuts, keeps you in front of the       MP4 with and without captions
 + photos            which word                     graphics, draws, mixes, renders       SRT + XML for Premiere / DaVinci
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
| **Computer** | A Mac with Apple Silicon (M1 or newer) and macOS 14 or newer, or a Windows 10/11 PC with an Intel or AMD processor (**beta**). Not yet: Intel Macs, Linux, Windows on ARM (Snapdragon laptops). |
| **Memory** | 16 GB recommended. Minimum requirements are still being measured. |
| **Free disk space** | About 8 GB for the install (the tools about 2 GB, the transcription model about 3 GB, the word-timing model about 1.5 GB, the animation tools under 1 GB), plus a few GB per video while it renders. Keep 20 GB free to be comfortable. |
| **Internet** | For the install and your first video (the models download once). |
| **An AI assistant that works in a terminal** | Claude Code, Codex, Cursor (agent) or Gemini CLI, on your own plan with that company. |
| **Accounts** | None. No GitHub account, no Hugging Face account, no login anywhere. |
| **Languages** | Romanian and English (the onboarding page, the captions, the transcription). |
| **Formats** | 9:16 vertical (Reels, TikTok, Shorts) and 16:9 landscape (YouTube, LinkedIn). |

**What you will be asked for** (one thing at a time, before the page opens; none of it has to be polished):
- a 20–60 second clip of you talking to the camera, in each format you use. A phone video is fine. **This one is required:** every
  choice is shown on your own face;
- 5 screenshots of **captions you love** and 5 of **graphics you love** (from anyone's videos or posts). You don't need reference videos;
- 2–5 texts you wrote: posts, emails to clients, the page that describes your offer;
- 5–10 images of anything you love, and 2–3 you can't stand;
- your logo, and your brand book if you have one (a PDF or images);
- optional: links to your best-performing videos.

---

## 3. Install (once, 10–20 minutes)

Open your AI assistant and write one sentence, with the link you were given:

> Set this up on my computer and start my Framing You onboarding: https://github.com/…

That's it. Your assistant reads the instructions in the repository (`AGENTS.md`), checks your computer, downloads the editor into a
folder called `FramingYou` in your home folder, installs everything. Then it asks for your files, and only then opens the onboarding in your browser.

### What you'll be asked to do yourself

**On a Mac: one window, about 3 minutes.** Your assistant opens the installer of **Homebrew**, a free tool that installs the video programs
the editor needs and keeps them up to date. If you already have it, this step is skipped.

1. Click **Continue**, then **Install**. If it shows a licence, read it and click **Agree** if you accept it.
2. A small window asks for your password: the one you unlock your Mac with (or Touch ID). Type it **there, never in the chat**.
3. When it says it was successful, click **Close** and tell your assistant "done".

You'd rather not, or it's a work computer where you can't? Tell your assistant to skip it. The editor then keeps its own copies of those
programs in its own folder and works the same.

**On Windows: nothing.** Whatever is missing is downloaded into the editor's own folder, and each download is checked before it is used.

If anything else asks for your password while your assistant installs this, say no and tell your assistant.

### Where the editor sits

In one folder, `FramingYou`, in your home folder (on a Mac: Finder > Go > Home > `FramingYou`; on Windows: `C:\Users\<you>\FramingYou`). The
program, your style and your projects are all there; the large speech models go in your computer's usual cache folder. It is **not** on
the Desktop or in Documents, because those are often synced to iCloud or OneDrive, which breaks large video files.

You never have to open that folder. On your Desktop you get a shortcut called **Framing You** with the only folders you need:

```
Framing You/
  1 Your clip … 7 Images you can't stand     what I ask you for, once
  Raw videos/                                put a new video here
  Finished videos/                           and find it here
```

### What a finished install looks like

The installer ends with a few self-checks, then your assistant tells you something like:

> Everything is installed (12 minutes). Now I need a few things from you, one at a time. First: film yourself for 20–60 seconds.

---

## 4. The onboarding: your taste (once, about 40 minutes)

Most people can't describe their style, so the onboarding doesn't ask you to. You **show** what you love and what you can't stand,
the assistant tells you what it sees, you correct it, and then you choose between pairs of versions of your own clip.

**First your files, then the page.** Your assistant asks for one thing, tells you how to get it and which folder it goes in, and waits:
a clip, captions you love, graphics you love, your brand, a few texts, images you love, images you can't stand. Only the clip is required;
for the others "I don't have any" is a fine answer.

It tells you how many of the seven are done. When everything is in, a page opens in your browser. A bar at the top shows the step you are
on and how many are left. It runs only on your computer (its address starts with `http://127.0.0.1`). Every click is saved, so
you can close it at any time and continue later: ask your assistant to *"continue my onboarding"*, or double-click **Start
Onboarding Process** in the `FramingYou` folder.

Four times the page waits for your assistant to think. It shows you the sentence to say to it, and moves on by itself when it's ready.

### Session 1: what you show (about 15 minutes)

| What you do | Tip |
|---|---|
| Choose your language and format (9:16, 16:9 or both) | |
| Answer a few facts: what you do, who you talk to, their problem, where you publish, how long, what people should do at the end, your website | The more specific, the better. *"Women aged 30–45 who run a service business alone and feel guilty about raising their prices."* |
| **Check your customer profile** | Your assistant writes what it understood about your business and your customer. Correct anything that isn't so, then confirm. Everything else is built on it. |
| Check your name and colours | What you already gave in your files is filled in and not asked again. |
| Add your best videos | Optional links, downloaded to your computer and studied for their hooks and structure. |

Then tell your assistant: **"I finished session 1."** While you wait, your clip is prepared in the background (about 10 minutes for a
3-minute 4K clip).

### Session 2: the mirror, your eye and your graphics (about 20 minutes, plus the waiting)

1. **The mirror.** 10–15 statements about you, each with its proof (something you wrote, an image, a moment in your clip). Answer
   *true*, *false*, or *true, but I want to change it*.
2. **Your storyboard:** four moments from your own clip (opening, main point, example, ending). Choose the text, the
   motion and the colour, and one of **six looks for the graphics**, each drawn on your own clip with a demo to play: big words behind
   you, torn paper, a scrapbook, thin lines, a clean page, a drawn world. Then choose **how much**: only you and the captions, a few moments
   (about 20%) or more (about 40%). You always stay in front. What your assistant recommends is already picked.
3. **The eye test.** 15–20 pairs: which one is more you? Before you choose, the assistant has already written down what it thinks
   you'll pick. When it guesses wrong, it asks why. At the end it tells you how many it got right.
4. **Your graphics.** From your screenshots your assistant designs 3–5 graphics that are only yours: inspired by what you liked, never
   copied, shown on your own clip. Keep them, ask for something else, or drop them. Drawing them takes your assistant 10–30 minutes.
5. **Your taste constitution.** The rules it learned (when, what, why), your signature moves and your **never** list. Click
   **Finish**.

### Session 3: your first video

Your assistant edits your first real video and writes down every decision with the rule it comes from. You watch it on the review
page and say what isn't you; the rules get corrected (section 7).

### The layout and effect cards

The page with video examples of every option (captions, layouts, interface graphics, mockups, textured effects, zoom, sound) is
still there: ask your assistant to *"open the style cards"*, or to reopen one of them.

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
   showed and chose, in words, with your taste constitution and a brief for any AI assistant on top. Download it from the page (.md, or .zip with your frame sheets and
   brand book) if you want to use it with another assistant.

---

## 6. Making a video

### 6.1 Film

**Raw footage is fine.** Leave the false starts, the retakes and the long pauses in: your assistant makes the rough cut and you
approve it before anything else happens. If you prefer to cut yourself (CapCut, Premiere, DaVinci, iMovie), that works too.

- **Don't add** captions, text, music or effects: the editor adds them, in your style.
- **Retakes:** just say the sentence again. The last complete take is the one kept.
- **Colour:** grade it as you like. The editor never changes your colours.
- **Format:** 9:16 or 16:9. Any size and frame rate works: if your video isn't already 1080×1920 (or 1920×1080) at 25 fps, the
  editor makes a converted **copy** in the project folder and edits that; your original is never changed. A clip that isn't 9:16 or
  16:9 (for example 4:5) is filled to the frame, so a little of the top and bottom is cropped.
- **HDR:** turn it off on your phone (or export in SDR). HDR footage looks washed out after editing.
- **Sound:** a clip-on or phone mic close to you beats any camera mic. The transcription, and so the timing of every graphic, depends
  on clear speech.

### 6.1b The rough cut (raw footage)

1. Give your assistant the raw file, several files, or a folder. If you wrote a script, give it that too.
2. It transcribes every word, then cuts the fillers ("um", "ăăă"), the false starts, the repeated takes and the long pauses, and
   reads the result like an editor would.
3. **The review page opens.** The cut plays next to everything you filmed. Removed pieces are crossed out with the reason. You can
   play any of them, **bring it back**, cut more, or leave a note.
4. Click **Approve the cut**. Only then are graphics, captions and sound added.

### 6.2 Gather what should appear

Put your video and everything you want on screen in one folder (inside **Raw videos** in your Framing You folder). Name the files after what you say when they should appear:

```
Videos/raising-prices/
  raising-prices.mp4        ← your cut video
  invoice.jpg               ← "…then the invoice came…"
  empty-calendar.png        ← "…my calendar was empty…"
  team-meeting.mp4          ← a B-roll clip (silent is fine)
  pricing-page.mov          ← a screen recording of your website
```

No pictures? That's fine. Your assistant can build the video from captions and your graphics alone, and it asks you for a photo or a
screenshot when a sentence deserves one. For public things (a historic moment, a place, a planet) it can find free photographs from NASA,
Wikimedia Commons and museums, with the credit line to put under your post. It never makes AI-generated realistic pictures or videos.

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

With raw footage, the rough cut and your approval come first (6.1b). Then:

1. **Creates a project** for the video (in `FramingYou/projects/`), converting a copy of the video if needed.
2. **Transcribes** and times every word, then **reads** the transcript with your strategy in mind.
3. **Proposes a plan** in plain words, for example:
   > I'll put the invoice on "invoice" (0:12) and the calendar on "empty" (0:19), a doodle flow for "cost → value → price" while you
   > explain it, accent words *price* and *value*, and a push-in on "you don't sell hours". OK?
4. **Shows you the storyboard** before making the video: one frame per scene, with what you say and what appears. On the review
   page, press a frame to see it move; keep, change or remove each scene; then **approve**. Nothing is rendered until you do.
5. **Renders** the video. It finds your face in every frame, cuts you out so the cards sit behind your head, draws the graphics,
   writes the captions, mixes the sound and masters the loudness for social platforms.
6. **Checks** the result frame by frame: that your face is never covered, the text is big enough, stays up long enough and isn't hidden by the app's buttons, and the sound levels
   are right. It fixes what it finds before showing you.
7. **Delivers** the files.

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
| "The captions go by too fast." | Longer lines that break where the meaning does, instead of one or two words at a time. |
| "Don't caption the words already written on screen." | Those captions are left out of the video; the subtitle file keeps every word. |
| "Bigger captions, just for this video." | A setting for this video only (`project.yaml`). |
| "From now on, always bigger captions." | Your style (`style.yaml`): every future video. |
| "Put my website on screen when I mention it." | Your assistant asks you for a screen recording, or uses a browser mockup. |
| "The card covers my head at 0:34." | It checks the cutout and the face tracking first (that's almost always the cause), then fixes it. |

The difference between **this video** and **always** matters: say "always" or "from now on" when you mean your style.

**Or show it on the video.** Ask to *"open the review page"*: stop the video at a moment and click a reaction (remove, too much,
too little, wrong word, too fast, keep this, more like this), or type a note. Your assistant changes this video, and a reaction you
repeat becomes one of your rules.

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

**Texture and handmade (only if you want it)**
- a photo on torn paper with tape, a paper title, a wall of words, a scrap-paper checklist;
- hand-drawn arrows, circles, underlines, ticks and boxes that are heard as they're drawn;
- paper and grain backgrounds, a paper tear between two moments;
- a handmade motion (graphics move like stop-motion while your footage stays smooth), at strength 1, 2 or 3. It's off unless you
  ask.

**Sound**
- a pop on each new picture (your own sound, or one of the built-in ones);
- tick-tock, marker, typing, chime, paper, tape and whoosh sounds where they fit;
- your own music quietly under your voice, if you put a track in your profile. There is no built-in music, so what plays is music
  you have the rights to.

**Rules the editor always keeps**
- Your face is never covered.
- Every element is tied to a spoken word.
- Your source video is never changed.

---

## 9. Changing your style later

- **Ask your assistant:** *"I want my accent words in yellow from now on"*, *"Switch my captions to whole phrases"*, *"Use a calmer
  pop."*
- **Choose from the cards:** *"Open the captions card"*. Your assistant runs `./fyem onboard --step C3`, you choose, click
  Finish, and your style is updated.
- **Redo part of your taste:** *"Continue my onboarding, I want to change my storyboard"*.
- **For one video only:** say "only for this video".
- **New things you like:** *"Here are more screenshots of graphics I like, update my taste."*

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
    taste/                           your evidence, your rules (rules.yaml) and your reactions (log.yaml)
    handmade/                        your own paper, tape, marks and transitions (if you use the handmade look)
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

**Your assistant repairs it.** It starts with a check of your computer (`./fyem doctor`). When a step fails, it reads the error, finds the cause, chooses the fix and applies it, then tells you
in one sentence what happened. You don't have to choose between technical options. Examples of what you might read:

> Windows didn't know yet where the video tool was installed; I fixed that, continuing.

> Your graphics card isn't set up for this, so I'm transcribing on the processor; it's a bit slower, nothing else changes.

It almost never needs you; if it does (updating macOS, restarting the computer), it tells you exactly what you will see.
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
| The rough cut removed something you wanted | On the review page, click **Bring back** next to it. |
| "The rough cut isn't approved yet" | Open the review page and click **Approve the cut**. |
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
- **Licence:** the editor is free and open source (MIT). One model it downloads, the one that times each word, is for
  **non-commercial** use (CC-BY-NC 4.0). The details are in `NOTICE.md`.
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

**Does it cut my pauses and retakes?** Yes, and you approve the cut before anything is added (section 6.1b).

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
| **Rough cut** | Your footage with the pauses, retakes and mistakes taken out, before any graphics. |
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
| `./fyem onboard --step C3` | Open one of the style cards. |
| `./fyem doctor` | Check the computer and say how to fix what's missing. |
| `./fyem new projects/raising-prices --raw ~/Videos/raising-prices --profile profiles/me` | Create a project from raw footage (add `--script script.txt` if there is one). |
| `./fyem cut projects/raising-prices` | Propose the rough cut; add `--render` to make it. |
| `./fyem review projects/raising-prices` | The review page: the rough cut or the storyboard to approve, or the finished video to react to. |
| `./fyem handmade` | Make your own paper, tape, marks and transitions in your profile. |
| `./fyem strategy --profile profiles/me` | Gather everything for the taste hand-off that is due and for the strategy; `--check` validates the files written. |
| `./fyem refs --profile profiles/me` | Finish downloading and measuring reference videos; `--add <link>` adds one. |
| `./fyem new projects/raising-prices --source ~/Videos/raising-prices/raising-prices.mp4 --profile profiles/me` | Create a project for a video (a converted copy is made if it isn't 1080×1920 / 1920×1080 at 25 fps). |
| `./fyem run projects/raising-prices` | Run every step. |
| `./fyem run projects/raising-prices --from graphics` | Re-run after a change to what appears on screen. |
| `./fyem run projects/raising-prices --only captions,render` | Re-run some steps only. |
| `./fyem steps` | List the steps. |

The steps, in order: `audio`, `transcribe`, `align`, `cuts`, `edl`, `faces`, `plan`, `matte-inputs`, `matte`, `refine`,
`graphics`, `captions`, `music`, `sfx`, `master`, `render`, `export`, `qa`. Each writes a log in `<project>/work/logs/<step>.log`.

For how the editor works inside, see [ENGINE.md](ENGINE.md). The rough cut: [ROUGH_CUT.md](ROUGH_CUT.md). For how the assistant runs the onboarding, see
[ONBOARDING.md](ONBOARDING.md). For the strategy, see [STRATEGY.md](STRATEGY.md). Windows details: [WINDOWS.md](WINDOWS.md).
