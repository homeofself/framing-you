# Recording checklist: the handmade sounds

The files in `profiles/_template/sfx/handmade/` are **synthesised stand-ins**. Recording the real actions makes them better; a recording
replaces the file of the same name, one at a time, so nothing else has to change.

## Before you start

- A phone or a USB microphone. **A quiet room with soft furnishings** (sofa, curtains, carpet): no fridge, fan, traffic or air
  conditioning. Put the phone on a folded towel on the table so it doesn't pick up knocks.
- **48 kHz** (on an iPhone: Voice Memos, Settings → Voice Memos → Audio Quality → Lossless, or any recorder app set to 48 kHz).
- Phone 15–30 cm from the action. Loud actions (crumple, tear, rip) a little farther.
- **10 takes of each action**, a second of silence between them, then keep the best 3–4.
- Trim the silence at both ends. No music, no talking.
- Name by action: `<name>_01.wav`, `<name>_02.wav`, … exactly the names below. Each stand-in has two takes (`_01`, `_02`).

## What to record

| Name | Action | About |
|---|---|---|
| `paper_crumple` | squeeze a sheet of paper into a ball, a few pushes | 1 s |
| `paper_slide` | slide a sheet across the table | 0.6 s |
| `paper_tear` | tear a sheet in one pull, slow at first, then fast | 0.6 s |
| `page_flip` | flip a page of a book or a notebook | 0.4 s |
| `paper_tap` | tap a small stack of paper on the table | 0.2 s |
| `pen_tap` | tap a pen once on the paper | 0.1 s |
| `pen_line` | draw one straight line with a ballpoint, quickly | 0.5 s |
| `pen_scribble` | scribble back and forth over a word | 1 s |
| `marker_line` | draw one line with a felt marker (let it squeak) | 0.6 s |
| `marker_cap_off` | pull the cap off a marker | 0.2 s |
| `marker_cap_on` | click the cap back on | 0.1 s |
| `tape_rip` | pull a length of tape off the roll | 0.6 s |
| `tape_stick` | press the tape down with a finger | 0.2 s |
| `paper_whoosh` | swing a sheet of paper past the microphone | 0.5 s |

The library spec also lists pencil, clicks and keys, and mechanical sounds (camera shutter, switch, projector). Nothing uses them yet;
record them too if you like, with the same rules.

## After recording

Put the files in `profiles/_template/sfx/handmade/` over the stand-ins (same names). `setup/make_handmade_sounds.py` only writes files
that are missing, so it never replaces a recording (`--force` rewrites everything, recordings included).

The recordings are Framing You's own: record them yourself, in your own room, with your own things. Nothing from a sound library, a
video or a kit.
