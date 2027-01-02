# In the Framing You editor

The editor's folder holds `fyem`, `engine/` and `profiles/me/`. Run everything from there. `SKILL` below is this skill's folder. On Windows, `./fyem` is `.\fyem.cmd` and `.venv/bin/python` is `.venv\Scripts\python`.

If `profiles/me/serie_ai/kit.py` is missing, run `.venv/bin/python SKILL/scripts/install_profile.py .` first.

## Steps

```bash
# 1. project and rough cut
./fyem new projects/<name> --raw <clip> --profile profiles/me        # already cut: --source <clip>, then go to step 2
./fyem cut projects/<name>                                           # then judge work/cut/cuts.json like an editor
./fyem cut projects/<name> --render
./fyem review projects/<name>                                        # in the background; the creator approves the cut

# 2. words, shots, faces
./fyem run projects/<name> --to faces

# 3. write projects/<name>/edit.py from SKILL/assets/edit_template.py (in place of the one `new` made); pictures go in photos/, clips in broll/
.venv/bin/python SKILL/scripts/make.py board projects/<name>         # cutouts, graphics, captions, one frame per scene
./fyem review projects/<name>                                        # in the background; the creator approves the storyboard

# 4. after their yes
.venv/bin/python SKILL/scripts/make.py render projects/<name>        # MP4s, XML, SRT, music, checks
```

`make.py` runs the graphics twice, because pictures snap to the captions of the run before. It lays the music at -19 dB without silent parts, exports clean layers, ends the last caption before the film burn, tidies the XML for Premiere, and runs the check. It refuses to render before the storyboard is approved, or over a version that already exists.

Run both in the background, and never two at once on the same project (they would write over each other's cutouts): for a 43 s video on the creator's Mac, the cutouts took about 6 minutes and the render with its layers about 6 more. The layers take 2 to 3 GB per version in the project folder.

Fix every `TEXT CHECK`, `HEAD CHECK`, `CHIN CHECK`, `CAMERA CHECK`, `BUDGET CHECK`, `LOOK CHECK`, `LIGHT CHECK` and `MUSIC CHECK` line. One is normal in this style: "captions stay up less than 0.3 s", because two words at a time are quick.

In `project.yaml` fill in:
- `accents`: the yellow words, about 1 caption in 7: the subject, names, figures;
- `groups`: words that stay in one caption, such as a first and last name;
- `fixes`: words the transcript got wrong, as `["heard", "meant"]`;
- `style: {graphics: {full_screen_max: 2}}` only in an episode of the series: its card and film burn both count as a full screen;
- `music:` a track for this video, unless it is an episode of the series (then the kit takes "Echo Sax Feeling Blue" from `profiles/me/music/`).

Write `decisions.md` in the project: each choice, and the rule it comes from.

## The moves (`profiles/me/serie_ai/kit.py`)

Times come from words and cuts, never typed by hand:

| Call | Gives |
|---|---|
| `T("word", n=1, after=0, end=False)` | when a word is said (accents and capitals don't matter); `n` = which time it is said, `after` = look only after this second |
| `J(t)` | the cut nearest to `t` (within 0.6 s) |
| `start(t)`, `stop(t)` | the cut before and the cut after `t` |
| `END` | the end of the video |

What goes on screen:

| Call | Does |
|---|---|
| `hook(t)` | slow push-in from 0 until the first picture |
| `show(t0, t1, [items], paper=False, draw=[...])` | half a screen of pictures above the person; `paper=True` makes it a card on paper. It stays until the next cut by itself. `then=True` when another `show` takes over at `t1` |
| `push(t0, t1, 1.12)` | slow push-in on one shot |
| `word(t0, t1, "2 ani acasă")` | one big word behind the head |
| `light(t)` | the flash, on a cut |
| `card(t0, t1, 10)` | series only: the film burn with its whip, then the card with the episode number; end the hook's `show` at `t0 - BURN` |
| `next_episode(T("follow"), END, 11)` | series only: the number of the next episode |
| `fit(t0, t1, "marker_line", "underlined")` | the sound of writing: very quiet, exactly as long as its drawing. Also `pen_line`, `pen_scribble`, `paper_slide` (`best=True`), `"typing"` (`library_=True`); another effect: `peak=-14`. Never `gx.snd` for these |
| `finish()` | the last line, always |

Items of `show`. The first one comes in with the half screen, each of the others needs `at=T("word")`:

| Item | Is |
|---|---|
| `photo("01_*", (0.5, 0.4, 1.2), at=..., name="...")` | a file in `photos/`; the crop is centre x, centre y, zoom |
| `shot("street", 3.0, 5.4, at=..., name="...")` | seconds 3.0 to 5.4 of `broll/street*.mp4`; `box=(x, y, w, h)` cuts out a part, in pixels; `pic=True` when it only pans over a photo, so it clicks |
| `still("street", 4.2, name="...")` | one frame of a clip, used as a photo |
| `surface("dark_grain", name)` | an empty dark page to draw on |

Drawings (`draw=`), in pixels of the picture (1080 x 960, or 940 x 808 on paper): `number("256", T("256") - 0.05, (40, 70), 210)`, `big("text", t)`, `wave(t, seconds, x0, x1, y, height, turns)`, `ring(t, cx, cy, rx, ry)`.

A clip that shows another person talking, or another creator's captions, is cropped with `box` so that neither is seen.

Free pictures: `./fyem photos "topic in English" --project projects/<name>`. It writes the credits.

## Corrections

Change `edit.py`. If the creator has already seen or used the last version, set `name:` to the next one (`_v2`) and `media:` to a new folder (`"Media 2"`) in `project.yaml`. Then `make.py board` (they approve again if the pictures changed) and `make.py render`. A new cut needs `./fyem run projects/<name> --to faces` first.
