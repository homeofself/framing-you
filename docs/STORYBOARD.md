# The storyboard

Two storyboards, both on the creator's own computer: one chooses their look, once; one shows each video before it is rendered.

## 1. In the onboarding: choosing the look (step V8)

Their next video as eight photos of their own clip, in order, made from four scenes: `hook`, `point`, `example`, `ending`, with them alone in
between. Nine categories, defined in [`engine/onboard/board.yaml`](../engine/onboard/board.yaml):

| Category | Options |
|---|---|
| graphics (how ideas look) | the looks: cards, depth, paper, scrapbook, lines, page, world ([LOOKS.md](LOOKS.md)) |
| text | serif, editorial, bold, clean, hand, mono, keyword (1–2 words; the key one alone and large) |
| colour | brand, images, warm, white, fresh, strong |
| amount | none (only them and the captions), few (about 20% of a video), more (about 40%) |
| moments (small ones; several can be chosen) | tags, corners, call, send, fill, roll, slider, ring, waves, network, flash ([LOOKS.md](LOOKS.md)) |
| extras (*Only if you like them*: nothing is chosen until they choose) | series, broll, until_cut, illustrations, names, tall_title, side_number, passing_word, two_words, worn, deeper, steady_music ([LOOKS.md](LOOKS.md), "Only if they like it") |
| surface (for `cards`, and for illustrations and cards in the other looks) | grid, crumpled, plain, newspaper, desk, blueprint ([LIBRARY.md](LIBRARY.md)) |
| tone | both (in turn), dark, light |
| marks | marker, pen, chalk |
| motion | push (moves in once, then holds to the cut), still, punchy (nearer on the cut) |
| sound | moves (zoom and page changes), often (and a click on every picture, a low hit where a new part begins), full (words too), none |

Options of older profiles (quiet, words, titles, drawn, interface, layout; soft, calm, slide, cinematic) stay valid for those who chose them.

`images` (the accent of the images they love) is shown only when there is one. The AI writes `<profile>/taste/storyboard.yaml`
before the page opens (hand-off 1); the page adds `choice`:

```yaml
scenes:
  - {role: hook, at: "procrastinez", title: "Tot amân", points: ["azi", "mâine"]}
  - {role: point, at: "dificil", title: "De ce e greu", points: ["frica", "graba"]}
  - {role: example, at: "trebuie", title: "Primul pas", points: ["mic", "azi"], number: "5 min"}
  - {role: ending, at: "treaba", title: "Începe azi", points: ["scrie", "fă"]}
recommend: {graphics: cards, surface: grid, tone: both, text: serif, colour: brand, amount: few, marks: marker, motion: push, sound: often, extras: [illustrations]}
fixes: [["iutub", "YouTube"]]     # optional: a word the transcript misheard, so that the photos spell it right
why: {text: "one line, in their language", graphics: "…", motion: "…", colour: "…"}
```

`at` is a word said inside the preview window, in order. Titles are short enough to read on a phone. `moments` may be left out: all of them are
then offered as chosen, and the creator taps what they don't want. `extras` is only a hint: the page marks those as recommended and leaves them unchosen. The numbers in those photos are true ones (this year, how many words they say
in the clip). The chosen looks become style
values (`board.style_of`), the look and the amount as `graphics.look` and `graphics.amount`. The page shows photos, never
videos: a beginner decides faster on a photo, and nothing plays at the same time as something else.

## 2. For every video: approval before the render

A project whose `project.yaml` has `storyboard: {status: pending}` is not rendered. `./fyem new` adds the line for creators who chose a
storyboard in the onboarding; add it by hand to turn it on for anyone else, delete it to turn it off.

```
./fyem run <project>                    runs up to the sound, draws one frame per scene, stops
./fyem review <project>                 the creator sees the scenes and approves, or asks for changes
./fyem run <project> --from graphics    after changes: a new storyboard; after approval: the video
```

A **scene** is a stretch of speech: it ends at the end of a sentence or a pause once it is 3 s long, earlier when something new appears
on screen, and never lasts more than 7 s. A background is always a
scene of its own. On the page each scene has its photo, its number and time, what kind of shot it is (**you**, **text behind you**, **half a screen**, **full
screen**, **footage**), its background, its small moments, the flash of light that opens it, its camera move and its sounds, then the words said and what appears. The creator can:

- tap the photo to see it large, or press *See it move* to play that one scene with its sound (drawn then: about 50 s for a 7 s scene);
- mark it **good**, ask for a **change** (with a note) or **remove** what is on it;
- write a note about the whole video;
- **approve** (not while a change is asked for), or **send the changes**.

`status` is `pending` (waiting for the creator), `changes` (they asked: the assistant edits `edit.py` and runs from `graphics` again) or
`approved`. A redrawn storyboard is judged afresh. What they turn down is also logged to `<profile>/taste/log.yaml` as a candidate rule.

| File in `work/` | Holds |
|---|---|
| `storyboard.json` | the scenes: id, times, words, the frame shown, what appears, `shot: {kind, background, camera, sounds}` |
| `storyboard/` | the frames (`s01.jpg`) and the scenes that were played |
| `storyboard_review.json` | the creator's decisions and notes |

The code is [`engine/storyboard.py`](../engine/storyboard.py); the check is `setup/test_storyboard.py`.
