---
name: framing-reality-shorts
description: Edits short vertical videos (Reels, TikTok, Shorts) in Framing Reality's own finished style - tight cuts on speech, a real picture in the first 3 seconds, b-roll on the upper half or as a card on paper, two-word serif captions with a textured yellow word, soft clicks, quiet music, and the card of the series "Părțile bune ale AI-ului". Use it whenever Framing Reality asks to edit, cut, caption, storyboard, plan, review or fix a talking-head short, drops a raw clip, says "the usual style", "ca de obicei", "același stil", "episodul nou" or "editează video-ul", or asks where pictures, sounds or words should go in one of their videos - even when they do not name the style. It is one creator's personal style; do not use it for other people's videos.
---

# Framing Reality: edit a short in their style

The goal is a short that looks like the nine episodes this creator finished themselves. Everything needed is in this folder: the rules, the measurements, the sounds, fonts and backgrounds, and scripts that check the result.

What the creator says now comes before anything written here. After that: the rules, then the measured averages. An average is a place to land near, not a quota.

**Read `references/style.md` before you plan a timeline.** It holds the constants, the rules, the equations and the procedure. The rest you open when you need it:

| File | When |
|---|---|
| `references/editor.md` | You work in the creator's Framing You folder (it holds `fyem` and `profiles/`). The usual case |
| `references/other-tools.md` | There is no Framing You editor here: another program, another computer, or only a plan is wanted |
| `references/timelines.json` | You want to see how a finished episode is laid out, second by second. Read one episode, not all |
| `assets/edit_template.py` | You start the `edit.py` of a new video |

## 1. Collect what the video needs

Look first at what is already there, then ask only for what is missing, in one short message:

- the raw clip (or a clip already cut);
- b-roll, photos or screenshots they have for it;
- whether it is an episode of "Părțile bune ale AI-ului", and its number. Usually they say it in the clip.

Answer in the language they write in. They are a creator, not a programmer: plain words, no file paths unless they must open something.

## 2. Work in this order

1. **Cut.** Whole takes, joined on speech. Listen to every join: nothing of a removed sentence may be heard. Then the creator approves the cut.
2. **Plan.** Go through it sentence by sentence and give every sentence one of: pictures, the person alone, a big word, a slow push-in. Use `source(idea)` in `style.md` to decide where each picture comes from.
3. **Get the pictures.** The creator's own first, then free ones with credits. For a named person, a real photo or a screenshot of the article. When you can't find the right one, say which sentence it is for and ask.
4. **Storyboard.** One still frame per scene. Look at every frame yourself first, then the creator approves.
5. **Build, check, deliver.** Run the check below, fix what it names, look at the frames, then hand over.

The two approvals belong to the creator. Wait for a clear yes, and never mark a cut or a storyboard as approved for them: they catch things no check can see, such as a wrong photo of a person or a sentence said twice.

## 3. What makes it theirs

The full list is in `style.md`, section 4. These are the ones that get lost most easily, with the reason the creator gave:

- **A picture of the subject within the first 3 seconds**, not a title. It is what stops the scroll.
- **A picture comes in on its word and leaves on a cut of the person talking.** Ending it a few frames before the cut looks like a mistake; they corrected this in five videos.
- **At least 1 second per picture.** If the sentence is too short for three pictures, use two.
- **One camera move at most until the next cut**, slowly inwards, then it holds. Words move, the picture does not.
- **Captions of at most 2 words**, without punctuation between them.
- **A click on still pictures only.** B-roll and words are silent, and there are no pops.
- **Writing is barely heard, and a sound stops with its movement.** Marker, pen and keyboard were "mult prea tari" in three videos, and went on after the line was drawn. Use `fit` from the kit, in every video.
- **Different neighbours.** Two views of the same object in a row read as one long picture.
- **Pictures until the end**, at least 2 in the last 15 seconds.

## 4. Only for the series

The full-screen card, the number of the next episode beside them and the track "Echo Sax Feeling Blue" belong to "Părțile bune ale AI-ului". Leave them out of every other video. If the creator starts another series, design a new card with them.

**The card comes in with a film burn and its whip sound**: 3 frames of orange light, full screen, on the cut before "Bine ai venit". The creator chose it for every new episode. In episodes 2 to 9 only the whip was left, because the burn lay under the pictures in the Premiere file. So look at those 3 frames before you hand over, in the MP4 and in the XML: the burn covers everything, and no caption lies on it.

**On a video that is already finished**, `scripts/film_burn.py video.mp4` puts the burn right after the hook: before "Bine ai venit", else after the first sentence, on the cut of the picture. Run it with the Framing You editor's `.venv/bin/python` (it has the speech model); `--at SECONDS` names the moment yourself. It writes `<name>_burn.mp4` next to the video, never over it, and adds the sound only when it is not there yet. The effect is 3 frames (0.12 s), full screen, above everything: warm orange light that blooms to white, then a straight cut. Without the creator's clip and whip the script draws its own burn and uses `assets/sounds/whoosh.flac`.

## 5. Check before you show it

```bash
python3 scripts/check.py timeline.json
```

It lists every broken rule it can measure, then notes about what is unusual next to the nine episodes. Fix the rules; judge the notes. In the Framing You editor, `scripts/make.py` writes `timeline.json` and runs the check for you. In other tools, write the timeline yourself in the shape of one episode of `references/timelines.json`.

The check can't see pictures. Look at the frames too: the face is clear, the hair is cut out cleanly, no caption lies on a mouth, each picture shows what is being said.

## 6. Hand over

- the MP4 with captions and the MP4 without;
- the XML for Premiere, where every picture, drawing, caption and sound is its own clip, because the creator always goes on editing there;
- the SRT, and the picture credits when there are any.

A corrected version gets a new name (`_v2`, `_v3`) and its own media folder. Never write over an earlier version, their source files, or anything their Premiere project uses.

Tell them in two or three sentences what you cut and why, and where the files are.

## 7. Let the style grow

When they correct something, fix it in the video first. If it is a wish for every video ("de acum", "mereu", "as a rule"), write it into `references/style.md` and into `profiles/me/taste/rules.yaml` with their reason, and say that you did. One correction in one video is not a rule yet.

## Private

This is one creator's personal style. Never apply it, or any part of it, to another person's videos unless they ask for it by name. The series card and its lettering belong to their series; anyone else designs their own.

Two files are not in the published copy, because they come from other people's packs: the film burn (`assets/profile/serie_ai/film_burn.mp4`, 3 frames of orange light) and its whip (`assets/profile/sfx/handmade/card_whip_01.wav`). Put your own there before an episode with the series card; `scripts/film_burn.py` works without them. Music is not included.
