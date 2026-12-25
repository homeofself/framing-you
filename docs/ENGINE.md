# How the engine works

## Three layers of settings

1. `engine/defaults.yaml`: every style key the engine reads, with its baseline value.
2. `<profile>/style.yaml`: the creator's style. Paths in it are relative to the profile folder.
3. `<project>/project.yaml`: one video. The `style:` key in it overrides the profile for that video only.

Each step reads these through `engine/config.py`, using `config.S("captions.size")`, `config.col(...)` and `config.font(...)`.

## A project folder

```
project.yaml      source, assets, output, profile, language, accents, fixes, spoken, faces
<video>_1080x1920_25fps.mov   only when the source isn't 1080x1920 / 1920x1080 at 25 fps: the copy `new` makes (engine/conform.py)
edit.py           what appears when (written per video, see docs/example_edit_procesul.py)
work/             intermediate files (transcript, words, cuts, faces, mattes, graphics frames, captions), logs/
stems/            voice (untouched), sfx, riser, music
Media/            layer clips for the XML (graphics, captions, audio, half screens); keep it where it is: the XML points to it
<output>/         <name>_final.mp4, <name>_final_no-captions.mp4, <name>.xml, <name>.srt
```

## Before the steps: raw footage, and after them: review

`new --raw` + `cut` + `review` make and approve a rough cut ([ROUGH_CUT.md](ROUGH_CUT.md)); `run` refuses while `cut.status` is
`pending`. With `storyboard:` in `project.yaml`, `run` draws one frame per scene and stops before rendering until the creator
approves them on `review` ([STORYBOARD.md](STORYBOARD.md)). `review` on a finished video saves reactions to `<profile>/taste/log.yaml`. `doctor` checks the computer.

## The steps (`./fyem steps`)

| step | script(s) | makes |
|---|---|---|
| audio | prep_audio.py | work/clean48.wav, clean16.wav |
| transcribe | transcribe.py, asr.py | tx_clean.json (Whisper large-v3: mlx-whisper on Apple Silicon, faster-whisper on Windows) |
| align | align_auto.py | words_src.json: every word timed by CTC alignment, with `fixes` and spoken forms applied |
| cuts | detect_cuts.py, union_cuts.py | cuts_final.json: the creator's own picture cuts |
| edl | make_edl.py, voice_stem.py | edl.json (identity EDL, one segment per shot), words_final.json, stems/voice.wav |
| faces | faces_src.py (+ fix_faces.py, fix_faces_global.py) | faces.json: face box + landmarks for every frame |
| plan | edit.py --dry | matte_runs.txt: the shots that carry graphics and need a cutout |
| matte-inputs | make_matte_inputs.py | matte/<RID>_in.mov |
| matte | run_mattes.py | matte/<RID>_alpha.mov (HyperFrames remove-background: CoreML on Apple Silicon, else CUDA or the processor) |
| refine | refine_matte.py | matte/<RID>_alpha.npy: the matte limited to a head shape from the face boxes; in very close videos also checked against the background (matte_plate.py) |
| graphics | edit.py (→ layers.render) | gfx/<RID>_back/*.png, sfx_events.json |
| captions | captions.py | cap/*.png, captions.json, <name>.srt |
| music | music_lib.py | stems/music.wav (with `music.steady`, steady.py leaves out the silent parts of the track) |
| sfx | sfx.py | stems/sfx.wav, riser.wav |
| master | master.py, aac_peaks.py | master.wav (−14 LUFS, true-peak safe after AAC) |
| render | compose.py | the two MP4s (16-bit float pipeline, BT.709, TPDF dither, x264 CRF 16) |
| export | export_layers.py, export_half.py, export_xml.py | Media/ + FCP7 XML (V1 footage, V2 the moved picture, the graphics, the captions on top; A1 voice, A3 sfx, A5 music). With `X.half`, between V2 and the graphics: the paper, the B-roll and photos (a clip each), what is drawn on them, the head, full-screen footage |
| qa | qa.py | qa/ contact and safe-zone sheets, frame count, loudness |

**Exporting from the XML.** The XML holds the parts as they were mixed; only the MP4 gets the last step, the lift to −14 LUFS. An export from Premiere is
therefore quieter: turn on *Loudness Normalization*, −14 LUFS, in the Effects part of the export settings (`export` prints by how much it differs). The same
goes for `output.deeper`: it is in the MP4, not in the clips.

## The looks

`import looks as L`: titles, lists, numbers, photos and endings in the creator's look, behind and above the person ([LOOKS.md](LOOKS.md)). Use these
first when the style has `graphics.look`; the blocks below are for what they don't cover. `./fyem photos` finds free photographs with credits. `L.zoom(t, 1.4)` is
the one camera move of a shot: it holds to the next cut and is heard with a zoom sound of the same length. Backgrounds, marks and sounds: [LIBRARY.md](LIBRARY.md).

## Building blocks for edit.py

| block | use |
|---|---|
| `S.shot(t0, t1, name, left=None, marks=())` | a photo card above the head, cut in on a word with one pop. `left=(x, y_centre, w)` puts it beside the head instead. |
| `S.clip_shot(t0, t1, file, name, start=, crop=, left=)` | a B-roll clip as a card (anamorphic files are unsqueezed). |
| `X.browser(t0, t1, file, name, start=)` | a screen recording in a browser window. |
| `X.round_clip(...)` | a clip cut out as a circle (e.g. a clock). |
| `X.phone(t0, t1, script)` | a phone mockup: a comment typed and posted, then a DM conversation. |
| `X.alpha_clip(t0, t1, mov, name, x, y)` | a transparent clip rendered elsewhere (e.g. a HyperFrames message card, ProRes 4444). |
| `X.element(t0, "elements/<name>.html", {"title": "…"}, front=False)` | one of the creator's own approved graphics (`preferences.custom_elements`): use these first. Rendered once per set of words. See [ELEMENTS.md](ELEMENTS.md). |
| `X.card(t0, t1, "elements/<name>.html", {"episode": "…"}, vignette=0.6, caption_base=1270)` | a page over the whole frame, without the speaker, with a card designed for this creator on it: only the name of a series or one very important idea, once in a video, and only when they said yes to it (`graphics.extras`). In and out as a cut. See [LIBRARY.md](LIBRARY.md). |
| `X.background(t0, t1, bg="theirs")` | the upper part becomes one of the backgrounds the creator approved, dark and light in turn: the place for an illustration when there is no room above the head. |
| `gx.click(t)` · `L.part(t)` | a soft click on a picture · a whoosh with a low hit where a new part begins. Silent unless they chose *More often* (`sound.pictures`, `sound.parts`). |
| `gx.flow(t_end, [(icon, label, t_spoken), ...])` | hand-drawn icons with curved arrows in the band above the head. |
| `gx.scene / gx._line / gx._text / gx._draw_icon` | custom doodle scenes; `boil=1` makes a scene boil; `col=1` draws it in the accent ink. |
| `gx.snd(t, "ticktock", note, d=)` | extra sound events: pop, click, marker, ticks, ticktock, whoosh, zoom, chime. |
| `H.marks.put(t0, t1, *marks)` | handmade arrows, circles, underlines behind the speaker, with the marker or pen sound (`import handmade as H`, [HANDMADE_LIBRARY.md](HANDMADE_LIBRARY.md)). |
| `H.sound(name, t, gain_db=)` | a paper, pen, tape or whoosh sound (level: `sound.handmade_db`). |
| `rhythm.idea(t0, t1, note)` | marks a key idea for the zoom (style `rhythm.key_zoom`: none / push_in / punch_in / push_return). A handful per video, chosen from the transcript. Dropped where a picture or doodle is on screen. See `engine/rhythm.py`. |
| `T("word", after=s)`, `T(..., end=True)` | the time of a spoken word. |

## Text people can read

- **Caption lines.** `captions.mode: words` = 1–2 words at a time; `phrase` = lines. With `break_by: meaning` a line never ends on a word
  that leans on the next one ("de", "și", "the"), never leaves a lonely word, and stays up long enough (`engine/phrases.py`; the word
  lists are `glue:` in `engine/lang/`). For 9:16 a good start is `{mode: phrase, break_by: meaning, max_chars: 24, max_words: 5, size: 72, max_width: 940}`.
  `break_at_marks: true` never leaves a comma or a full stop inside a line; with `max_words: 2` the captions come two words at a time, and a word
  stands alone where a clause has an odd number of them.
- **The key word alone.** `captions.key_word: alone` takes the accent words out of the line and shows each by itself, `captions.key_scale` times larger, in
  the accent font and the captions' own colour; it rises into place in six frames. The `.srt` keeps the sentence whole. In the onboarding: "One big word".
- **TEXT CHECK.** After the graphics and captions steps the engine names every text that is too small for a phone, gone before it can be
  read, or under the app's header and buttons (`engine/legible.py`, limits in `legibility:`). It changes nothing: fix `edit.py` or the
  style before showing the video. HEAD CHECK does the same for the face.
- **Diacritics.** Whisper sometimes drops all Romanian diacritics in a short stretch; `engine/asr.py` hears it again and puts them back. If it
  says it could not, correct the words with `fixes:` in `project.yaml`.

## Validation

The engine was checked against "procesul de lucru" (4 Nov 2026), re-rendered from the source with the framing-reality
profile. Every intermediate file and the final frames were compared with the original edit.
