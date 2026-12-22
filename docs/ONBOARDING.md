# Onboarding v4: "understands your style better than you"

`./fyem onboard` opens the v4 page; the v3 page with the example cards stays at `/v3` on the same server. Everything runs on the
creator's computer (the server listens on 127.0.0.1 only, no account, nothing is uploaded). Every answer is saved at once, so the page can
be closed and reopened at any step.

v3 asked people to describe themselves. v4 asks them to **show** (their clip, their writing, images they love and hate, screenshots of
graphics), reads their taste from that, checks the reading with them, predicts their choices before they make them, and writes the taste as
rules any AI can apply.

| Session | What the creator does | What the AI does |
|---|---|---|
| 1 | gives evidence (no style questions) | hand-off 1: hypotheses + three directions |
| 2 | the mirror, the directions, the eye test | hand-off 2: the pairs; hand-off 3: the rules |
| 3 | the pilot video, then the review page | edits it, writes `decisions.md`, learns from corrections |

The AI never needs a new command: `./fyem strategy --profile <p>` prints the bundle for the hand-off that is due (it says which), and
`./fyem strategy --check --profile <p>` validates every file it wrote. At each hand-off the page shows the sentence to say to the assistant
and moves on by itself when the files are valid.

## Session 1: the evidence

| Step | What is asked | Saved in |
|---|---|---|
| A1–A2 | language, format (9:16, 16:9, both) | `onboarding.json` |
| A3 | a 20–60 s clip per format (**required**: every preview runs on it) | `test/` |
| V1 | 2–5 texts they wrote: pasted, or .txt .md .pdf .docx | `taste/evidence/writing/` |
| V2 | 5–10 images of anything they love | `taste/evidence/love/` |
| V3 | 2–3 images or screenshots they can't stand (the never list starts here) | `taste/evidence/dislike/` |
| V4 | 3–30 screenshots of graphics they like (**the main reference path**); video links optional | `taste/evidence/screenshots/`, `refs/` |
| A4 | logo and brand book (optional; colours come from here) | `brand/` |
| A5 | name, handle, language, website, text and accent colour | `onboarding.json` |
| B9 | their own best videos (optional) | `viral/` |
| V5 | short business facts (business, domain, mission, audience, problem, objection, platforms, content types, length, final action), saved under their v3 ids B1–B8 | `onboarding.json` |
| V6 | hand-off 1 | |

While the creator goes on, the clip is prepared in the background (transcript, faces) and a 10–15 s window that starts and ends on a pause
is picked and cut out as its own project, with its cutout computed once (about 10 minutes on an M-series Mac for a 3-minute 4K clip).

`taste/evidence/index.json` gives every item a stable id (`C01` clip, `W01` writing, `L01` loved, `D01` disliked, `S01` screenshot, `B01`
brand file, `V01` own video, `R01` reference video). A removed file's id is never reused. Images get a palette and plain measures
(brightness, saturation, contrast, warmth, busy), and two contact sheets (`screenshots_sheet.jpg`, `images_sheet.jpg`) the AI reads.

## Hand-off 1

The bundle holds the v3 document (every answer with its question, the transcript, the pace), then the evidence with ids, the pauses, the
words of the preview window, the fonts and music in the profile, the schemas below and a **draft** of three directions compiled from the
recipes in [`engine/matching_rules.yaml`](../engine/matching_rules.yaml) (`axes:`, `recipes:`).

- `taste/hypotheses.yaml`: 10–15 statements about the creator, specific and checkable, each with evidence (a quote and its source, a
  clip timestamp, an image id, a fact). `contradicts: [H07]` flags two statements the page asks the creator to settle.
- `taste/directions.yaml`: exactly 3 directions that differ on at least 3 of the 5 axes (type, density, motion, sound, colour), in the
  labels **and** in the style. Each has `built_from` (one line), `style` keyed by axis (real keys of `engine/defaults.yaml`;
  `preferences:` is free) and one `graphic` (`none | banner | title | bigstat | flow | icon_list | search | layout`).

## Session 2

**The mirror (V7).** One card per statement with its evidence (the image, the quote, the second in the clip). The creator answers *true*,
*false* or *true, but I want to change it* (with a note), then settles the contradictions. Answers are written into `hypotheses.yaml`.

**The directions (V8).** The three directions render on the creator's own window in the background while they answer the mirror: captions,
the graphic, cutout, pops, their own music. They pick one, or take parts of two (by axis) and preview the mix. The choice is written to
`directions.yaml`.

**Hand-off 2** writes `taste/pairs.yaml`: 15–20 pairs inside the chosen direction, mostly testing judgment (this accent or that one, a
graphic here or nothing, pop or silence, tap the word that matters). Each has `predict` (and may have `because`).

**The eye test (V10).** The page never receives a prediction before the pick. It asks *why?* only when the pick differs from the
prediction. After 3 correct predictions in a row on one axis it stops asking about that axis (those pairs are recorded as skipped). It ends
with "I predicted N of your M choices". Everything goes to `taste/choices.yaml`: pick, prediction, hit, seconds, reason, score.

**Hand-off 3** writes `taste/rules.yaml`: 2–3 `signature` moves, the `never` list and `rules` (`when` / `do` / `because`, `status:
confirmed | inferred | testing`, `evidence: [eye_test:P07, mirror:H03, image:L02, quote:W01, ...]`). A rule is `confirmed` only when the
creator's own confirmation is in its evidence. Optional `style:` holds plain values.

**Hand-off 3, part 2: their own graphics** (only when they gave screenshots or videos they like). The AI studies them (`references.md`, with a
"do not copy" list), designs 3–5 original elements (`elements/*.html`, listed in `proposal/proposal.json` with what each comes from and what
is different), and renders them on the creator's clip with `./fyem elements`. See [ELEMENTS.md](ELEMENTS.md). On this computer nothing renders?
`"skip": "<why>"` in `proposal.json` moves on without them.

**Your graphics (V14).** The creator keeps, changes (with a note) or drops each one. "Something else" goes back to the AI, and a new version asks
again. What they keep goes into `preferences.custom_elements` and is used in every video with `X.element`.

**The constitution (V12).** The page shows it and "Finish" writes the style.

## What gets written

`style.yaml`, in this order (later wins): the cards' defaults, the chosen direction (or the mix), the style of the sides picked in the eye
test, the `style:` of `confirmed` and `inferred` rules. A `testing` rule never changes the style. `brief.yaml` gets `taste:` (direction,
mirror counts, score, signature, never, rule statuses) and `style_priority: taste_first`. `identitatea-mea-video.md` /
`my-video-identity.md` gets the constitution right after the AI brief, then the writing, the images, and the mirror; the .zip also holds
the taste files and the contact sheets.

A profile without a `taste/` folder is a v3 profile: none of the above runs, and `compile.py` writes what it wrote before.

## Session 3: the pilot video

The AI edits the creator's first real video with the taste and writes `<project>/decisions.md` (every choice with the rule it comes from),
then the creator reviews it with `./fyem review <project>`. That page saves each reaction to `taste/log.yaml` as a candidate, and
`./fyem strategy` shows the candidates to the AI: one repeated 3 times, or accepted by the creator, becomes a `confirmed` rule in
`rules.yaml` (evidence `review:<project>@<seconds>`); a `testing` rule becomes `confirmed` or is dropped. Pressing Finalize again writes
the new rules into `style.yaml` and the document.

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
| `engine/onboard/taste.py` | the evidence index, the schemas and their checks, the mirror, the directions, the eye test, what goes into style and brief, the hand-off bundle |
| `engine/onboard/previews.py` | the clip preparation, the light v3 previews, the full v4 previews |
| `engine/onboard/steps.py` | `STEPS` (v3) and `V4_STEPS` / `SESSIONS` (v4) |
| `engine/onboard/server.py`, `web/` | the page and its API (`/api/taste/*`, `/api/full`) |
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
