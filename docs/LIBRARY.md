# The library: backgrounds, marks, sounds

Things every creator can use in a video, on top of their own pictures and graphics. [`engine/library.yaml`](../engine/library.yaml) names them,
`library/` holds the files.

| | How many | What for |
|---|---|---|
| Backgrounds | 24: dark (black grid, crumpled black paper, black newspaper, grain), light (maths paper, crumpled white paper, newspaper, canvas), surfaces (blueprint, cardboard, cutting mat) | a full screen or half a screen for 2–4 seconds, while an idea is written on it |
| Marks | 33: arrows, circles, highlighters, underlines, a cross, tape; each one draws itself on | point at a word or a thing, circle it, underline it, cross it out |
| Sounds | 33: zoom, whooshes, pops, hits, risers, paper, typing, bells | what the picture does, heard |

```
./fyem library                     what is there, and how much space it takes
./fyem library --add <folder>      make it from a kit you have the right to use: small copies, the kit itself is only read
```

**Every id always works.** Without its file the editor draws the background or the mark itself, and plays one of its own sounds. So a video never
fails because a file is missing; with the files it looks and sounds richer.

The files come with the editor (about 80 MB) and `./fyem update` keeps them up to date. They are there for the videos you make with it: they are not under
the editor's MIT licence, so don't pass them on or sell them on their own ([NOTICE.md](../NOTICE.md)).

**Only add what you may use.** A kit you bought is usually yours to use in videos, not to pass on.

## The look that uses it: `cards`

You, then a page with the idea on it, then you again. The person is about 75% of the video.

| Rule | Number |
|---|---|
| a page lasts | 2–4 s |
| pages one after another | at most 2, then back to the person |
| tone | dark and light by turns |
| words | 2–6, the key ones larger and in italic, in the upper half; the caption keeps its place |
| accent | one colour, on one thing per page |

```python
import looks as L

L.title(T("idea"), T("gata", end=True), "Totul începe cu *o idee clară*")                   # *the words that matter*
L.points(t0, t1, [("plan", T("planul")), ("filmare", T("filmezi")), ("montaj", T("montezi"))])  # ticked as they are said
L.number(t0, t1, "3x", "mai repede")                                                       # only a figure they say
L.headline(t0, t1, "Oamenii *citesc* înainte să asculte", source="de unde e")              # a clipping, the highlighter on the *words*
L.hub(t0, t1, "tu", ["poveste", "claritate", "ritm"])                                       # one word, and what belongs to it around it
L.versus(t0, t1, "mai mult", "mai clar", at=T("clar"))                                     # crossed out, then circled
L.photo(t0, t1, "photos/02.jpg", "1969")
L.strike(t0, t1, "PERFECT", at=T("perfect"))                                               # a word behind them, crossed out when they say so
L.mark("arrow", t0, t1, tail=(300, 500), head=(560, 700))                                  # one mark, anywhere; box=(x0, y0, x1, y1) for a circle
```

More pages that move once (a number on a slider, a ring of names, two voices, dots that join, digits that turn) are in [LOOKS.md](LOOKS.md), "Small moments".

Every one takes `place="full"`, `"split"` (half a screen, with them under it) or `"auto"`, and `bg="dark_grid"` (an id). Without `bg` the pages
follow the surface the creator chose, dark and light by turns. A clipping quotes only what is really written somewhere: name the source, never invent one.

## The camera: one move until the next cut

`L.zoom(T("important"), 1.4)` moves in once, for 1–2 s, then **holds to the next cut**. A second move in the same shot is refused with a note, and
`CAMERA CHECK` names any other. `out=True` moves out. The creator's choice is `camera.move` (push | none) in their style.

**The zoom sound follows the zoom**: it lasts exactly as long as the move, slow where the picture is slow and fast where it is fast
(`library.zoom`). A page that comes in on a cut gets a whoosh whose peak is on the cut. `sound.moves: false` turns both off;
`preferences.pop_density: none` keeps them and silences what appears on words (pops, pens, paper).

## Style keys

`graphics.look: cards` · `graphics.backgrounds` (the ids taken by turns, set by the surface the creator chose) · `graphics.marks` (marker | pen | chalk) ·
`camera: {move, per_shot, push, sound}` · `sound: {moves, zoom_db, whoosh_db}`. The defaults and their notes are in `engine/defaults.yaml`.

## Adding something

A line in `engine/library.yaml` (an ascii id, a label in Romanian and in English, for a background its tone) and its file in `library/backgrounds`,
`library/graphics` or `library/sounds`. Check: `.venv/bin/python setup/test_library.py`.

## Half a screen of B-roll, and the accent words as printed ink

`X.half(t0, t1, "broll/clip.mp4")` (9:16): the B-roll fills the upper half, the speaker the lower one, the top of the head a little in front; `paper="light_paper"` puts the
B-roll as a card on a background of the library. Best from one cut to the next; the clip is about 9:8, muted, at least as long as the moment. The captions stand on the B-roll.
`captions.accent_round` (px at size 96) and `captions.accent_wear` (0–1) give the accent words of phrase captions rounder corners and a worn surface; `engine/ink.py <out.png>`
writes the same surface as a mask for the creator's own graphics. Check: `.venv/bin/python setup/test_half.py`.
