# Onboarding v4: a short one, only about the video

It is about how their videos look and sound: captions, titles, graphics, movement, colour, sound. It never asks about their business. The
creator **shows** (a clip, five screenshots, their brand), the AI reads their taste from that **before** the page opens, predicts their choices
before they make them, and writes the taste as rules any AI can apply. Everything runs on the creator's computer (the server listens on
127.0.0.1 only, no account, nothing is uploaded). Every answer is saved at once, so the page can be closed and reopened at any step. The v3 page
with the example cards stays at `/v3` on the same server.

| Stage | Who | What |
|---|---|---|
| `files` | creator | `./fyem materials` asks for three things, one at a time (`engine/onboard/materials.py`); then it prints what will be drawn on their clip, and `./fyem materials --yes` records that they agreed (exit code 4 = ask them; `./fyem strategy` waits for it) |
| `handoff1` | AI | `./fyem strategy` prints what to study; it writes `storyboard.yaml` and `pairs.yaml`. The page refuses to open before |
| `look`, `eyetest`, `finish` | creator | the page: details, the look, the eye test, Finish (about 10 minutes) |
| `handoff2` | AI | `rules.yaml`, then their own graphics |
| `elements`, `redo` | creator, AI | the page once more, with only their graphics |
| `done` | | videos; the review page keeps teaching it |

`./fyem strategy --profile <p>` always prints what is due (it says the stage), and `--check` validates every file and says what comes next.

## The three things

| Asked for | Saved in |
|---|---|
| a 20–60 s clip, one per format (**required**: every preview runs on it) | `test/` |
| 5 screenshots of videos they like: captions, titles, graphics | `taste/evidence/screenshots/` |
| logo, colours, brand book | `brand/` |

What they say in the chat goes in with `./fyem materials --set accent=#… name="…" speaks=ro|en|both format=9:16|16:9|both`. The format and the
spoken language are read from the clip.

As soon as the clip is in, it is prepared in the background (transcript, faces), and a 10–15 s window that starts and ends on a pause is cut out
as its own project, with its cutout computed once. Of a clip longer than 100 s only the first 90 are used. The log is `test/.prep/prepare.log`.

`taste/evidence/index.json` gives every item a stable id (`C01` clip, `S01` screenshot, `B01` brand file; older profiles also have `W` writing,
`L` loved, `D` disliked, `K` caption, `V` own video, `R` reference video). A removed file's id is never reused. Images get a palette and plain
measures (brightness, saturation, contrast, warmth, busy) and a contact sheet the AI reads.

## Hand-off 1, before the page

The bundle holds the evidence with ids, the transcript with its pauses, the words of the preview window, the fonts and music in the profile,
the options, and a **draft** of both files.

- `taste/storyboard.yaml`: four scenes (`hook`, `point`, `example`, `ending`), each with `at` (a word said in the preview window),
  `title`, 2–3 `points` and optionally `number`; `recommend` and `why` for the categories ([STORYBOARD.md](STORYBOARD.md)).
- `taste/pairs.yaml`: 4–8 pairs (6 is right) about what the screenshots don't tell: the accent, a graphic here or nothing, half or full
  screen, whole phrases or two words, size, and one "tap the word that matters". Only what a photo can show: the camera and the sounds are chosen on the look page. Each has `predict` (and may have `because`).

## The page

**Details (V5).** What was found is filled in: format, language, name, colour. They correct it.

**The look (V8).** Photos only, nothing plays. At the top, **their next video as eight photos** of their own clip, in order: them, then the idea on
half a screen, them, a full screen, them. Under it every option is a photo too: how ideas look (seven [looks](LOOKS.md)), the captions, the
colour, how much of it, the small moments (all chosen: they tap what they don't want), **Only if you like them** (nothing chosen: a full-screen card, footage on half the
screen that stays until the cut, pictures on a background, a photo of who they name, a tall title, a number beside them, a passing word, at most 2 words, letters like printed ink, a slightly darker picture; music with no gaps, when they gave a track), the backgrounds and whether they are dark, light or both, the camera, the sounds (with *Listen*);
behind "More options", the hand-drawn marks. [`board.yaml`](../engine/onboard/board.yaml) holds them. The recommended option of each is pre-picked, except in
*Only if you like them*: a new idea that worked for one creator is offered to the others there, never switched on for them ([LOOKS.md](LOOKS.md), "Only if they like it"); tapping another redraws the eight photos (a few seconds). A photo opens large. *Continue*
writes the choice to `storyboard.yaml`. Another look later starts the eye test again, because it was taken inside the old one; another camera move,
sound or extra does not. Later, `./fyem onboard --step V8` opens this page again.

**The eye test (V10).** Pairs of photos, drawn inside the look they chose; both show the moment where they differ (captions are shown from nearer). A pair
that makes no difference in that look is skipped, and so is one whose two photos come out the same on their clip (`Previews.looks_same`). The page never receives a prediction before the pick. After 3 correct predictions in a row on
one axis it stops asking about that axis. It ends with "I predicted N of your M choices". Everything goes to `taste/choices.yaml`.

**Finish (V12)** writes `style.yaml`, `brief.yaml` and their document. They can make videos from here on.

## Hand-off 2, after Finish

`taste/rules.yaml`: 2–3 `signature` moves, the `never` list and `rules` (`when` / `do` / `because`, `status: confirmed | inferred |
testing`, `evidence: [eye_test:P07, storyboard:graphics, image:S02, clip:C01@0:14, ...]`). A rule is `confirmed` only when the creator's
own choice is in its evidence. Optional `style:` holds plain values.

**Their own graphics** (only when they gave screenshots). The AI studies them (`references.md`, with a "do not copy" list), designs 3–5
original elements (`elements/*.html`, listed in `proposal/proposal.json` with what each comes from and what is different), and renders them
on the creator's clip with `./fyem elements`. See [ELEMENTS.md](ELEMENTS.md). On this computer nothing renders? `"skip": "<why>"` in
`proposal.json` moves on without them.

**Your graphics (V14).** `./fyem onboard` now shows only this step, each graphic as one photo of three moments (it comes in, it stands, it has said its thing): the creator keeps, changes (with a note) or drops each one. "Something else"
goes back to the AI, and a new version asks again. What they keep goes into `preferences.custom_elements` and is used in every video with
`X.element`.

## Older profiles

A profile made with the longer v4 (business facts, audience profile, texts, images they love or hate, the mirror) stays as it is: its files are
still read (`hypotheses.yaml` included) and nothing new is asked. The personal-brand strategy is optional ([STRATEGY.md](STRATEGY.md)).

## What gets written

`style.yaml`, in this order (later wins): the cards' defaults, the chosen storyboard looks (or, on older profiles, the direction), the
style of the sides picked in the eye test, the `style:` of `confirmed` and `inferred` rules. A `testing` rule never changes the style. `brief.yaml` gets `taste:` (storyboard or direction,
score, signature, never, rule statuses) and `style_priority: taste_first`. `identitatea-mea-video.md` /
`my-video-identity.md` gets the rules right after the AI brief, then what they showed; the .zip also holds
the taste files and the contact sheets.

A profile without a `taste/` folder is a v3 profile: none of the above runs, and `compile.py` writes what it wrote before.

## Their first video

The AI edits the creator's first real video with the taste and writes `<project>/decisions.md` (every choice with the rule it comes from),
then the creator reviews it with `./fyem review <project>`. That page saves each reaction to `taste/log.yaml` as a candidate, and
`./fyem strategy` shows the candidates to the AI: one repeated 3 times, or accepted by the creator, becomes a `confirmed` rule in
`rules.yaml` (evidence `review:<project>@<seconds>`); a `testing` rule becomes `confirmed` or is dropped. `./fyem strategy --check` writes
the new rules into `style.yaml` (the one before is kept as `style.previous.yaml`) and the document.

## Changes to the v3 cards (21 Dec 2026)

- **C7** lists only layouts the engine draws; each card has an `engine:` note (the "green screen" card is now *Background behind you
  (cutout)*).
- **C12** (maps and charts) is removed.
- **C13** lists the textured effects of `engine/effects/effects.yaml` (`id`, `label: {ro, en}`, `preview:` a path relative to
  `engine/effects/`); it is hidden while that file is missing. The chosen ones go to `preferences.effects`.
- **C16** music is *none* or *my own folder* (`<profile>/music/`); there is no built-in music. Old answers (`calm`, `warm`, `drive`)
  become *own* when the folder has tracks, else *none*, with a warning.
- **C0** and the reference path take screenshots.

## How it is built

| File | Holds |
|---|---|
| `engine/onboard/taste.py` | the stages, the evidence index, the schemas and their checks, the eye test, what goes into style and brief, the hand-off bundle |
| `engine/onboard/previews.py` | the clip preparation, the light v3 previews, the full v4 previews, the storyboard frames |
| `engine/onboard/board.py`, `board.yaml` | the onboarding storyboard: its looks, its checks, what each look sets |
| `engine/onboard/steps.py` | `STEPS` (v3) and `V4_STEPS` / `SESSIONS` (v4) |
| `engine/onboard/server.py`, `web/` | the page and its API (`/api/taste/*` and `/api/full`) |
| `engine/matching_rules.yaml` | `rules:` (v3 recommendations), `axes:` and `recipes:` (the direction starting points) |

**Full previews.** The window is its own project in `test/.prep/<clip>/full/`; the mattes are computed once. Each variant writes an
`edit.py` with its one graphic, runs `cli.py run --from graphics` (or `--from captions` when only captions or sound changed) with the
style in `FYEM_STYLE`, composes, and saves a 540×960 MP4 with sound in `test/.previews/<hash>.mp4`. Nothing renders twice. One worker
renders one job at a time.

## Test

```bash
.venv/bin/python setup/test_onboard.py
```

It walks v4 end to end on a copy of `profiles/me-test1` (without it, on a generated clip); previews are only queued. To render one
direction's full preview for real on a profile whose clip was prepared by the page:

```bash
.venv/bin/python engine/onboard/previews.py profiles/me-test1 D1
```

## Not built

- Pairs about two takes of one line or keeping / cutting a pause: they need the raw-footage cut.
- Windows: the code uses the portable paths, but the v4 page has not run on a Windows computer.
- 16:9 full previews: the window and graphics work the same way; only 9:16 has been rendered.
