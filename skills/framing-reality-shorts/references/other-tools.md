# Without the Framing You editor

Two ways. Suggest the first when they want finished videos on a new computer; use the second for a plan, or when they ask for another program.

## 1. Bring the editor and the style to a new computer

The editor is free: https://github.com/homeofself/framing-you. Its `AGENTS.md` has the install steps. Installing needs the creator's yes, and about 12 GB. Then:

```bash
python3 scripts/install_profile.py <the editor's folder>
```

It puts the style in `profiles/me/` and never replaces a file that is already there. It also says what the package doesn't carry: the music track. Go on with `editor.md`.

## 2. Build it in another tool

Any tool will do (Remotion, HyperFrames, After Effects, Premiere or DaVinci through XML), as long as it can place clips on exact frames at 25 fps, cut the person out of the background, and mix sound.

1. Transcribe with word times. Every time in the timeline comes from a word or a cut.
2. Write the timeline as JSON, in the shape below, following `style.md`.
3. Run `python3 scripts/check.py timeline.json` and fix what it names.
4. Build the layers in the order at the end of `style.md`, section 11, with the equations of section 6.

Without a tool that can render, deliver the timeline and a table (time, what is said, what is seen, what is heard) that a person can edit from, and say plainly that no video was made.

### The shape of a timeline (a shortened example)

All times in seconds, on whole frames (multiples of 0.04).

```json
{"fps": 25, "episodes": [{
  "episode": "name or number",
  "duration": 43.16,
  "shots": [[0.0, 4.88], [4.88, 8.36]],
  "pictures": [{"t0": 1.56, "t1": 4.76, "layout": "half_screen", "kind": "photo", "what": "the BrainGate sensor"}],
  "series_card": [4.88, 8.36],
  "film_burn": [4.76, 4.88],
  "big_words": [{"t0": 29.92, "t1": 32.12, "text": "2 ANI ACASĂ"}],
  "camera": [{"t0": 0.0, "t1": 1.44, "scale": [1.0, 1.1], "hold_to": 1.56}],
  "flash": [14.36],
  "sounds": [{"t": 1.56, "sound": "click"}],
  "captions": [[0.08, 0.52, "Inteligența artificială"]],
  "yellow_words": ["voce"]
}]}
```

A sound of writing (`marker_line`, `pen_line`, `pen_scribble`, `typing`, `paper_slide`) also has its length and the length of its drawing in seconds, and how far under the voice it is in LU: `{"t": 22.84, "sound": "marker_line", "d": 0.2, "drawn": 0.2, "under": 28}` (`style.md`, section 9).

`layout`: `half_screen` or `card_on_paper`. `kind`: `photo`, `photo_pan` (a clip that only pans over a photo), `broll`, `dark_page`. `series_card` and `film_burn`: leave them out when the video is not an episode.

### What is in assets/

| What | File |
|---|---|
| Caption fonts, big words | `profile/elements/assets/fonts/` (Instrument Serif, Anton; free, licences next to them) |
| The worn ink of everything yellow | `profile/elements/assets/ink_wear.png` (a mask over the letters) |
| Paper behind picture cards | `backgrounds/light_paper.jpg` |
| Dark page for a drawing | `backgrounds/dark_grain.jpg` |
| Click 1, 2, 3 | `profile/sfx/handmade/click_01.wav` to `click_03.wav` |
| Whoosh of the flash | `sounds/whoosh.flac` |
| Series only: paper, lettering, whip, film burn | `backgrounds/light_paper_warm.jpg`, `profile/elements/assets/serie/`, `profile/sfx/handmade/card_whip_01.wav`, `profile/serie_ai/film_burn.mp4` |
| The graphics as HTML animations | `profile/elements/*.html` (they load GSAP from the internet) |

`profile/serie_ai/kit.py` is the code that drew the pictures of episodes 2 to 9. Read it when an equation in `style.md` leaves a question open.
