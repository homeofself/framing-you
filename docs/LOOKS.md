# The looks

Seven ways to put an idea on screen around a person who is talking. **The person is the video.** Everything follows from that:

1. Their real room stays visible.
2. Graphics stand **behind** them and **above** their head. In a wide video they stand beside them, in the room.
3. In a close shot there is no room above the head: the picture moves down and the look's own surface opens above it. A picture or an illustration that
   needs more room goes on one of the backgrounds they approved, dark or light (below), when they said yes to *Pictures on a background*.
4. Key words and captions stand **in front**, under the chin, and never touch it.
5. A full screen is an exception: at most one per video, for at most 4 s, when a picture explains better than they do. The look `cards` is made of them:
   there, pages last 2–4 s, never more than two in a row, at most about a quarter of the video, and the person comes back after each.
   A **card over the whole screen** (`X.card`) is rarer still: the name of a series, or the one very important idea of the video, for a creator who said yes to it.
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

# the small moments, with any look (below)
L.tags(T("parola"), T("SMS", end=True) + 1, [("parola", T("parola")), ("SMS", T("SMS"), "x")])      # ticked as they are said; "x" = crossed out
L.flash(T("acum"))                             # a flash of light on the nearest cut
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

## Small moments

One idea shown while they talk, or one page that moves once. Rare: one at a time, two or three in a video, only where the sentence asks for it.

| Call | What it is | Say it with |
|---|---|---|
| `L.tags(t0, t1, [(text, when), (text, when, "x")])` | up to 4 dark labels above the head, ticked or crossed out as they are said | a short list |
| `L.corners(t0, t1)` | four corners around the face; they follow it | one strong line |
| `L.call(t0, t1, "Ana", "te sună")` | an incoming call beside or above them, with its sound | somebody contacts you |
| `L.send(t0, t1, "photo", "disk", at=T("trimit"))` | dots travel from one icon to another (any icon of `gx.py`: photo, disk, cloud, phone, lock, mail …) | something is sent, saved, copied |
| `L.fill(t0, t1, 0.75, "din spațiu")` | 36 squares fill up to that share | a share they say |
| `L.roll(t0, t1, 2026, 2027, at=…)` | the digits turn, behind the head (`place="full"`: a page) | a year or a figure that changes |
| `L.slider(t0, t1, "10.000", "500", "mașini", at=…)` | a page: the number moves with a slider | from … to … |
| `L.ring(t0, t1, "același sistem", ["Ana", "Mihai", "Ioana"])` | a page: 3–6 names joined in a circle, one thing in the middle | they all belong together |
| `L.waves(t0, t1, "vocea ta", "copia ei", at=…)` | a page: two voices; the first is drawn from their own recording | sound, a voice, a copy |
| `L.network(t0, t1, "1.200", "de oameni")` | a page: dots that join around a number | a number made of many people |
| `L.flash(t, "edge")` | `edge`, `soft` or `white` light for a few frames on the cut nearest to `t`, with a whoosh | a new part begins |

The figures are ones they say. The light goes only on a cut, and at most once in ten seconds. What the creator took out in the onboarding is in
`graphics.moments` (a list of the ones they keep; null = all): `LOOK CHECK` names a call that uses another one. The drawings are in `looks/around.py`,
`looks/moving.py` and `light.py`; `.venv/bin/python setup/test_moments.py` checks them.

## Only if they like it

Some things are never a default, however good they look in somebody else's video. The creator sees each one as a photo of their own clip, under
*Only if you like them*, where **nothing is ticked before they tick it**; what the AI recommends there only gets a small "recommended".

| Option | What the video may then use | When |
|---|---|---|
| `series` | `X.card`: a card over the whole screen | they announce a series, or say the one very important idea; at most once in a video. **Always designed from that creator's own image** ([ELEMENTS.md](ELEMENTS.md), "The card of a series"), shown to them, used only after their yes |
| `broll` | `X.half`: their footage above, them below | there is footage of what they say |
| `until_cut` | footage that ends exactly where the shot of them is cut, never half a second before; every shot up for at least 1 s | every time there is footage. Two shots in a row show clearly different things |
| `illustrations` | `L.photo(…, look="cards", place="split")`, or `X.background(t0, t1, bg="theirs")` and any drawing on it | above all when there is no room above the head |
| `names` | a real photo of the person they name, a screenshot of the page about them, or a company's logo, from the name on | every name that matters. Theirs first, then `./fyem photos "<name>"`; for a screenshot, the source goes with the credits |
| `tall_title` | `L.tall(t0, t1, "primii pași", lead="astăzi despre")`: a small line, then heavy printed letters that rise from behind them | the title of a part or of the series, in up to three words; once or twice in a video |
| `side_number` | `L.beside(t0, t1, "6", "episodul")`: a large number beside the head, under a small word and a thin line; `side="left"` or `"right"` to choose | an episode, a step, a point. Only a number they say. A number too wide for that place rises behind them instead, and a line says so |
| `passing_word` | `L.passing(t0, t1, "disciplină")`: one word in their accent letters glides in from a side and drifts slowly behind them | one word that carries the sentence, never two in a row |
| `two_words` | captions of at most 2 words, with no mark between them | always, once chosen |
| `worn` | the accent word as printed ink | always, once chosen |
| `deeper` | `output.deeper`: the finished MP4s a little darker (curve 2.4 / 1.96) | always, once chosen: for players that show video washed out (QuickTime, Safari). Everywhere else it is darker too. Never together with a gamma correction in Premiere's export: it would be applied twice |
| `steady_music` | `music.steady`: the parts where their track is almost silent are skipped, on a cut when one is near; a short track starts again | always, once chosen (offered only when there is a track in their `music/`) |

The three in the middle (`engine/looks/behind.py`) go with any look, in the creator's own accent colour and fonts (letters of the room's ink when that colour can't be read there), silent, and
the picture stays where it is when there is room enough. In 16:9 they stand beside the speaker. `.venv/bin/python setup/test_behind.py` checks them.

`series`, `broll`, `until_cut`, `illustrations`, `names`, `tall_title`, `side_number` and `passing_word` are kept in `graphics.extras` (a list; `null` = never asked). A video that uses a card, footage on half the screen, one of these three or a background
which is not there gets a `LOOK CHECK`; so does, for who chose `until_cut` or `names`, footage that ends too early and a name with nothing on screen (`engine/pictures.py`). For a
creator who was never asked: show them one frame, and write their answer as a rule (`style: {graphics: {extras: [...]}}` in `taste/rules.yaml`), or
open the page again with `./fyem onboard --step V8`. The dark and light backgrounds (and whether only the dark or only the light ones) and the sounds are chosen
on the same page.

## The checks

Printed after the `graphics` and `captions` steps. Fix every line, then look at the frames.

| Line | Means |
|---|---|
| `BUDGET CHECK` | more graphics than the creator chose, or a full screen too many or too long |
| `CHIN CHECK` | a caption touches the chin while the picture is moved down: keep the picture where it is, or a shorter title |
| `TEXT CHECK` | too small, gone too soon, or under the app's buttons |
| `HEAD CHECK` | something covers the face |
| `LOOK CHECK` | a small moment the creator took out, or no room for it above the head; something of *Only if they like it* that they did not choose, or that they chose and is missing (footage until the cut, a photo of who is named); a second full-screen card |
| `MUSIC CHECK` | the track is almost silent somewhere in the video, and they were never asked about it (`music.steady`) |
| `LIGHT CHECK` | a flash in the middle of a shot, two flashes close together, or too many |
| `CAMERA CHECK` | the picture moves more than once between two cuts, or a zoom shorter than 1 s or longer than 2 s |

## Settings (`graphics:` in the style)

`look` (null: the engine's older graphics only), `moments` (null: all of the small moments; a list: only those), `extras` (above; null: never asked), `backgrounds` and `tone` (both, dark, light), `amount` (0, 0.2, 0.4; null: not checked), `full_screen_max` 1, `full_screen_len` 4,
`lowest_chin` 1470 (how far the picture may move down), `push` 0.10, `display_font` (the heavy font behind the head; null: Anton).

## Adding a look

A module in `engine/looks/` with `title`, `points`, `number`, `ending` (and `photo` if it has its own), registered in `LOOKS`; its surface in
`engine/look_surfaces.py`; an option with `look:` in `engine/onboard/board.yaml`. `kit.py` has the type, colours, easing and drawing, `stage.py`
decides where it stands. Check: `.venv/bin/python setup/test_looks.py`.
