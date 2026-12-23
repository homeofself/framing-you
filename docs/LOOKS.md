# The looks

Seven ways to put an idea on screen around a person who is talking. **The person is the video.** Everything follows from that:

1. Their real room stays visible.
2. Graphics stand **behind** them and **above** their head. In a wide video they stand beside them, in the room.
3. In a close shot there is no room above the head: the picture moves down and the look's own surface opens above it.
4. Key words and captions stand **in front**, under the chin, and never touch it.
5. A full screen is an exception: at most one per video, for at most 4 s, when a picture explains better than they do. The look `cards` is made of them:
   there, pages last 2–4 s, never more than two in a row, at most about a quarter of the video, and the person comes back after each.
6. How much there is was their choice: none (a whole video of only them talking, with captions, is a complete video), about 20% or about
   40% of the time.
7. No invented figures, no made-up charts, no AI-generated realistic pictures or videos.

| Look | What it is | Fits |
|---|---|---|
| `cards` | them, then 2–4 s of a background (full or half a screen) with the idea written and marked on it ([LIBRARY.md](LIBRARY.md)) | teaching, ideas, most creators |
| `depth` | huge words in their room, half behind their head; key words in front, under the chin | direct, energetic speakers |
| `paper` | torn strips, tape, a highlighter, taped photos | stories, explaining, journalism |
| `scrapbook` | letters cut from magazines, index cards on a string, engraved photos | history, crafts, warm brands |
| `lines` | white hairlines on black: a growing tree, steps, a ring | calm, premium, reflective |
| `page` | a white page: heavy plain letters with an italic, progress lists, notes, a chat message | products, software, how-to |
| `world` | a warm horizon with the sun behind their head, a ship, a tree that grows an idea on each branch | coaching, growth, long views |

All of them take the creator's own fonts and accent colour. The creator picks one look on the storyboard step of the onboarding, where each
is a photo on their own clip (`engine/onboard/board.yaml`). It becomes `graphics.look` and `graphics.amount` in their style.
Keep to that look in their videos: consistency is what makes it theirs. The depth effects go with any look.

## In edit.py

```python
import looks as L

L.title(T("idea"), T("idea", end=True) + 2.5, "O idee clară", sub="partea unu")
L.points(T("primul"), T("gata"), [("plan", T("primul")), ("filmare", T("apoi")), ("montaj", T("gata"))])      # each on its word, up to 4
L.number(T("trei"), T("trei") + 3, "3x", "mai repede")                       # only a figure they say
L.photo(T("lună"), T("lună") + 3, "photos/02_moon.jpg", "Luna, 1969")        # theirs, or from ./fyem photos
L.ending(T("începe"), TL.N / TL.FPS, "Începe azi")

# the depth effects, with any look
L.word(t0, t1, "DISCIPLINĂ")                   # one huge word behind them
L.letters(t0, t1, "AZI")                       # the same, letter by letter
L.kinetic(t0, t1, "nu mai", "amâna")           # a small lead-in behind the head, then the word that matters in front, under the chin
L.push(t0, t1)                                 # a slow move towards them, the room a little slower than they are

# from the clean page, with any look
L.compare(t0, t1, ("Da", ["pește", "ouă"]), ("Mai rar", ["zahăr"]))          # ticks / crosses; 16:9: one list on each side
L.bubble(t0, t1, "Scrie-mi START")
L.note(t0, t1, "Ce îmi doresc", ["o casă", "un nou job"])
```

Every one takes `look="paper"` (another look, for once) and `place="auto"`: `room` (in their room), `above` (the picture moves down),
`full` (the whole frame, rare) or `auto` (the room when there is enough of it, else above).

**Which moment gets one:** the sentence the video is about, a list of steps, a number, a real thing you can show. Not every sentence. Between two
graphics leave them alone with the viewer for a few seconds. A graphic shows the idea; it doesn't repeat the caption word for word.

**Pictures.** Theirs first; ask for one, or for a screenshot, when the sentence is about something you can see. For public things:

```
./fyem photos "apollo 11 moon" --project projects/<video>
```

searches NASA, Wikimedia Commons (public domain, CC0 and CC BY only) and museum collections, writes the pictures, `sheet.jpg` and `CREDITS.txt` into
the project's `photos/`. Look at the sheet: is it really that thing, that year, that person? Search in English. Put the credit lines under
the post. Google Images is not a source: most of what it finds belongs to somebody.

## The checks

Printed after the `graphics` and `captions` steps. Fix every line, then look at the frames.

| Line | Means |
|---|---|
| `BUDGET CHECK` | more graphics than the creator chose, or a full screen too many or too long |
| `CHIN CHECK` | a caption touches the chin while the picture is moved down: keep the picture where it is, or a shorter title |
| `TEXT CHECK` | too small, gone too soon, or under the app's buttons |
| `HEAD CHECK` | something covers the face |
| `CAMERA CHECK` | the picture moves more than once between two cuts, or a zoom shorter than 1 s or longer than 2 s |

## Settings (`graphics:` in the style)

`look` (null: the engine's older graphics only), `amount` (0, 0.2, 0.4; null: not checked), `full_screen_max` 1, `full_screen_len` 4,
`lowest_chin` 1470 (how far the picture may move down), `push` 0.10, `display_font` (the heavy font behind the head; null: Anton).

## Adding a look

A module in `engine/looks/` with `title`, `points`, `number`, `ending` (and `photo` if it has its own), registered in `LOOKS`; its surface in
`engine/look_surfaces.py`; an option with `look:` in `engine/onboard/board.yaml`. `kit.py` has the type, colours, easing and drawing, `stage.py`
decides where it stands. Check: `.venv/bin/python setup/test_looks.py`.
