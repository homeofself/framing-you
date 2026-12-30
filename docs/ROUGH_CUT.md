# The rough cut: from raw footage to an approved cut

Most creators film raw: false starts, retakes, "ăăă", long pauses. The editor cuts that first, the creator approves the cut, and only
then come the graphics, captions and sound. Nothing about a video that was already cut changes: `./fyem new --source` works as before.

## The flow

1. **New project from raw footage**
   ```bash
   ./fyem new <project> --raw <file, several files or a folder> --profile profiles/<name> [--script script.txt] [--language en]
   ```
   - The files are used in name order (filming order on a phone). A file that isn't 1080x1920 / 1920x1080 at 25 fps gets a
     converted copy in `<project>/raw/`; the originals are never touched.
   - `project.yaml` gets `raw: [...]`, `cut: {status: pending}`, and `script:` when given.
   - The language comes from the profile (`style.yaml: language`) unless `--language` says otherwise.
2. **The proposal**
   ```bash
   ./fyem cut <project>
   ```
   - Every raw file is transcribed **word for word**: Whisper's verbatim pass, which keeps the fillers. Then every word is timed by
     the CTC aligner. Numbers in digits are turned into words for the aligner ("23.08" → "douăzeci și trei zero opt"). Anything else
     it can't pronounce gets a wildcard token, trimmed to the part that has sound.
   - The words are cached in `work/cut/src<n>/` and redone only when the file changes.
   - It writes `work/cut/proposal.json` and, the first time, `work/cut/cuts.json` (the cut you edit). `--fresh` replaces
     `cuts.json` with a new proposal.
   - It prints a summary: raw length → cut length, and what was removed and why.
3. **The assistant judges** (see below), then renders:
   ```bash
   ./fyem cut <project> --render
   ```
   - It writes `<project>/<name>_roughcut.mov` (H.264 near lossless, 24-bit sound) and a light copy for the page,
     `work/cut/preview.mp4`.
   - It also writes `work/cut/words_cut.json` (the kept words on the cut's clock) and `work/cut/render.json`.
   - Cuts fall on whole frames, with an equal-power sound crossfade at every join (`cut.crossfade`, 10 ms), so there are no
     clicks. Picture and sound stay exactly in sync: each join borrows the fade from outside the two pieces.
4. **The creator approves**
   ```bash
   ./fyem review <project>
   ```
   - The page runs on this computer only (127.0.0.1). The cut plays next to everything that was filmed. Removed pieces are
     crossed out with their reason; ▶ plays the piece from the raw file; **Bring back** restores it.
   - Every word can be chosen, cut or not: click it, drag over several, or Shift + click. Then **Cut the chosen words** or
     **Bring back the chosen words** (so one word of a removed piece can come back without the rest).
   - From the keyboard: arrows move word by word and line by line, Shift + arrows choose more, Delete or Backspace cuts and goes
     to the next or previous word, Enter brings back, Space plays the choice, Esc lets go, Ctrl/Cmd + Z undoes the last action
     (with Shift, or Ctrl + Y: does it again).
   - A note can be left at any moment.
   - **Apply my changes** re-renders. **Approve the cut** sets `source:` to the rough cut and `cut: {status: approved}`.
   - Everything is saved in `work/cut/review.json`. The notes are there for the assistant.
5. **The video:** `./fyem run <project>`. Until the cut is approved, `run` stops with one line saying so. If the cut is
   re-rendered after approval, it goes back to `pending` and the creator approves it again. Then run from the start, since the
   source changed.

## What the proposal cuts (and keeps)

The cutting policy:
- **Cut:** filler sounds, dead air and long pauses, false starts and restarts, and repeated takes. Keep the **last** take: it's
  the one they meant.
- **Keep:** personality, humour, the way the creator talks, and a beat of air after a sentence.

| reason (`why`) | what | how it is found |
|---|---|---|
| `filler` | "ăăă", "îîî", "um", "uh" | the word's letters match the `fillers:` patterns of `engine/lang/<language>.yaml` |
| `outtake` | "stai, o iau de la capăt", "wait, let me start again" said on its own | a phrase made only of `restarts:` words, holding one of them whole |
| `restart` | "… nu mai știu data, stai." and then more speech | a phrase that ends with an `abandon:` expression; also an attempt said again, from its start and longer, soon after |
| `retake` | the same sentence said twice or more | an earlier phrase said again (85% of its words, from its start) within the next 6 phrases: the earlier one goes. When a later phrase starts again from the middle of this one, only that tail goes |
| `repeat` | "vreau să vă vor- vreau să vă vorbesc", "și și" | a run of words (up to a whole sentence) repeated right after itself inside one breath: the first attempt goes (single words only when short) |
| `offscript` | talk that isn't in the script | with `--script`: a phrase that matches no line of the script |
| `you` | removed on the review page or by the assistant | |

- **Pauses.** Between two kept words a silence up to `cut.max_pause` stays whole. A longer one is shortened, keeping
  `cut.pad_after` after the word (or `cut.pad_sentence` after the end of a sentence) and `cut.pad_before` before the next one. A
  cut never reaches into a removed neighbour word.
- **Script mode.** Each line keeps its last take; a later take that redid only the end of a line keeps the beginning of the earlier
  one. Parallel sentences ("Nu e despre bani. Nu e despre timp.") aren't taken for retakes: a retake must repeat at least 85% of
  the earlier attempt from its first word, and a short attempt (1–3 words) must match completely.

## The assistant's part: judge like an editor

`work/cut/cuts.json`:
```json
{"files": ["raw/IMG_0001.mov"], "fps": 25,
 "keep":    [{"file": 0, "t0": 7.16, "t1": 8.44, "text": "Ora 23.08,"}, ...],
 "removed": [{"file": 0, "t0": 1.68, "t1": 2.85, "text": "Ora 23.08,", "why": "retake"}, ...],
 "stats": {"raw": 28.0, "cut": 4.9, "removed": {"retake": 2, "filler": 2}, "pauses_shortened": 2}}
```
- **Read the kept text in order, as the viewer will hear it.** Check every `retake` and `restart`: was the earlier take better?
  Is it really the same sentence? A rhetorical repetition stays.
- **Cut what doesn't earn its place:** rambling, a point said twice in different words, a tangent. Delete the item from `keep`,
  or trim its `t0` / `t1` to a word's `s` / `e` (from `work/cut/src<n>/words.json`).
- **Keep the personality:** a joke, a laugh, a reaction. To bring something back, add an item to `keep` (in time order).
- **Listen to every join.** Nothing of what was cut may be left: no breath, no half syllable before the first word or after the last one. Two frames
  (0.08 s) are enough to be heard; move `t0` or `t1` past them. No cut inside a sentence when one whole take exists.
- **`"hold": 0.6`** on an item keeps more air after it, for a punchline. It never runs into the next word.
- **Order:** items render in list order. Reordering is possible, but say so to the creator.
- Then `./fyem cut <project> --render`, and give the creator `./fyem review <project>`. Tell them in one sentence what you cut and
  why, for example: *"I took out two false starts, the repeated intro and the long pauses: 6:40 of raw became 2:15."*
- **Don't approve for the creator.** The approval is their click. After it, run `./fyem run <project>` as for any video.

## The review page on a finished video (the learning loop)

`./fyem review <project>` on a project whose final video exists (or `--mode final`):
- The page plays `<output>/<name>_final.mp4`. The creator stops at a moment and picks a reaction: remove, too much, too little,
  wrong word, too fast, keep this, more like this. They can also write a note.
- Each note is tied to what's on screen then: the caption, the picture (`cards.json`), the sound (`sfx_events.json`), the zoom
  (`key_ideas.json`) and the layout (`windows.json`).
- Notes are saved in `work/review.json` and appended to `<profile>/taste/log.yaml` as `status: candidate`, never to
  `profiles/_template`. The assistant reads them before the next video, turns repeated ones into rules (`taste/rules.yaml`)
  and changes this video where the note asks for it.

## Style keys (`cut:` in style.yaml or a project's `style:`)

| key | default | meaning |
|---|---|---|
| `cut.max_pause` | 0.35 | seconds of silence between two kept words that stay whole |
| `cut.pad_before` | 0.06 | air kept before a word at a cut |
| `cut.pad_after` | 0.12 | air kept after a word at a cut |
| `cut.pad_sentence` | 0.25 | air kept after the last word of a sentence |
| `cut.phrase_gap` | 0.6 | a silence this long starts a new phrase (for finding takes) |
| `cut.take_match` | 0.85 | share of an earlier attempt said again that makes it a retake |
| `cut.take_window` | 6 | how many phrases ahead a retake is looked for |
| `cut.crossfade` | 0.010 | seconds of sound crossfade at every join |

The word lists are per language in `engine/lang/<language>.yaml`: `fillers` (patterns), `restarts`, `abandon`. Edit them there,
not in the code.

## Files

| file | what |
|---|---|
| `raw/` | converted copies of raw files that needed it |
| `work/cut/src<n>/` | one hidden sub-project per raw file: `clean16.wav`, `audio48.wav`, `listen.wav` (for the page), `tx_verbatim.json`, `words.json`, `stamp.json` |
| `work/cut/proposal.json` | the machine's proposal, rewritten by every `./fyem cut` |
| `work/cut/cuts.json` | the cut: edited by the assistant and the page |
| `work/cut/review.json` | the page's changes (pending, applied) and notes |
| `work/cut/words_cut.json`, `render.json` | the kept words on the cut's clock; what was rendered last |
| `<name>_roughcut.mov` | the rough cut; after approval, the video's `source:` |

Self-check: `.venv/bin/python setup/test_roughcut.py`. It needs no models: the test writes the words of a generated clip.
`./fyem doctor` checks the computer: packages, ffmpeg, node, the models, disk, folder, and where transcription runs.
