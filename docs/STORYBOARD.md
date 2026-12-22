# The storyboard

Two storyboards, both on the creator's own computer: one chooses their look, once; one shows each video before it is rendered.

## 1. In the onboarding: choosing the look (step V8)

One short board cut from the creator's clip, in four scenes: `hook`, `point`, `example`, `ending`. Five categories,
defined in [`engine/onboard/board.yaml`](../engine/onboard/board.yaml):

| Category | Options |
|---|---|
| text | serif, editorial, bold, clean, hand, mono |
| graphics | the looks: depth, paper, scrapbook, lines, page, world ([LOOKS.md](LOOKS.md)); quiet, words, titles, drawn, interface and layout stay valid for profiles that chose them |
| amount | none (only them and the captions), few (about 20% of a video), more (about 40%) |
| motion | still, soft, calm, slide, punchy, cinematic |
| colour | brand, images, warm, white, fresh, strong |

`images` (the accent of the images they love) is shown only when there is one. The AI writes `<profile>/taste/storyboard.yaml`
before the page opens (hand-off 1); the page adds `choice`:

```yaml
scenes:
  - {role: hook, at: "procrastinez", title: "Tot amân", points: ["azi", "mâine"]}
  - {role: point, at: "dificil", title: "De ce e greu", points: ["frica", "graba"]}
  - {role: example, at: "trebuie", title: "Primul pas", points: ["mic", "azi"], number: "5 min"}
  - {role: ending, at: "treaba", title: "Începe azi", points: ["scrie", "fă"]}
recommend: {text: serif, graphics: paper, amount: few, motion: calm, colour: brand}
why: {text: "one line, in their language", graphics: "…", motion: "…", colour: "…"}
```

`at` is a word said inside the preview window, in order. Titles are short enough to read on a phone. The chosen looks become style
values (`board.style_of`), the look and the amount as `graphics.look` and `graphics.amount`. On the page each look is a card with its four scenes on their
clip (drawn in the background, a few seconds each) and a demo with movement and sound; a demo they press goes first.

## 2. For every video: approval before the render

A project whose `project.yaml` has `storyboard: {status: pending}` is not rendered. `./fyem new` adds the line for creators who chose a
storyboard in the onboarding; add it by hand to turn it on for anyone else, delete it to turn it off.

```
./fyem run <project>                    runs up to the sound, draws one frame per scene, stops
./fyem review <project>                 the creator sees the scenes and approves, or asks for changes
./fyem run <project> --from graphics    after changes: a new storyboard; after approval: the video
```

A **scene** is a stretch of speech: it ends at the end of a sentence or a pause once it is 3 s long, earlier when something new appears
on screen, and never lasts more than 7 s. On the page each scene has its frame, the words said, and what appears. The creator can:

- press the frame to **play** the scene with sound (it is drawn then: about 50 s for a 7 s scene);
- mark it **good**, ask for a **change** (with a note) or **remove** what is on it;
- write a note about the whole video;
- **approve** (not while a change is asked for), or **send the changes**.

`status` is `pending` (waiting for the creator), `changes` (they asked: the assistant edits `edit.py` and runs from `graphics` again) or
`approved`. A redrawn storyboard is judged afresh. What they turn down is also logged to `<profile>/taste/log.yaml` as a candidate rule.

| File in `work/` | Holds |
|---|---|
| `storyboard.json` | the scenes: id, times, words, the frame shown, what appears |
| `storyboard/` | the frames (`s01.jpg`) and the scenes that were played |
| `storyboard_review.json` | the creator's decisions and notes |

The code is [`engine/storyboard.py`](../engine/storyboard.py); the check is `setup/test_storyboard.py`.
