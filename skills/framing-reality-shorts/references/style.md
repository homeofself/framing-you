# Framing Reality: short-video editing style, for an AI agent

You are editing a vertical talking-head short for this one creator. This file tells you what to put on the timeline, when, where, how loud and how it moves. Everything here was measured on nine finished episodes (434 s in total) or stated by the creator as a rule. `timelines.json`, next to this file, holds those timelines as data.

Sections: 1 constants, 2 notation, 3 shape of a video, 4 rules, 5 where pictures come from, 6 motion, 7 placing the person, 8 captions, 9 sound, 10 the series only, 11 procedure, 12 check, 13 how sure each part is.

**Order of authority:** what the creator says now > `MUST` > `SHOULD` > a measured average. An average is a target to land near, not a quota: never add a picture only to reach a number.

**Scope:** this style belongs to one creator. Items marked `series_only` belong to one series of theirs. Never carry them into another video, another series or another person's work.

## 1. Constants

```yaml
canvas: {w: 1080, h: 1920, fps: 25, scan: progressive}
duration_s: {target: [45, 60], seen: [34.1, 61.8]}
fonts:
  captions: Instrument Serif Regular
  accent: Instrument Serif Italic
  numbers_and_big_words: Anton
colour:
  caption: [255, 255, 255]
  yellow: [255, 214, 0]        # captions' key word, numbers, drawings
  card_yellow: "#fcc80c"       # series_only
  card_ink: "#2d2a22"          # series_only
  yellow_surface: {wear: 0.6, corner_rounding_px_at_96: 2}   # printed ink, never flat
backgrounds: {paper: light_paper, series_card: light_paper_warm, abstract_idea: dark_grain}
layout:
  person: "full frame, as filmed"
  half_screen: {picture: [0, 0, 1080, 960], person: "below y=960, moved down by dy, hair in front of the picture"}
  card_on_paper: {picture: [70, 91, 1010, 898], radius: 26, shadow: {blur: 16, dy: 10, opacity: 0.38}, person: "as half_screen"}
```

## 2. Notation

```
f(t)    = round(25 t)                      frame of a time
on(w)   = second at which word w starts    (from a word-level transcript, never typed by hand)
off(w)  = second at which word w ends
J       = {j0 = 0 < j1 < ... < jn = T}     the cuts of the person talking; T = length of the video
next(t) = min { j in J : j > t }
clip(x) = min(1, max(0, x))
out3(u) = 1 - (1 - clip(u))^3              fast start, soft landing
S(u)    = 3u^2 - 2u^3,  u in [0,1]         soft start and soft landing
back(u) = 1 + 1.9 (u-1)^3 + 0.9 (u-1)^2    lands with a very small overshoot
dB(x)   = 20 log10(x)
```

## 3. The shape of a video

```ebnf
video   = hook , [ series_card ] , body , ending ;
hook    = person(push_in) , picture , { picture } ;          (* one sentence *)
body    = { part } ;
part    = picture_group | person | person(big_word) | person(push_in) ;
ending  = [ picture_group ] , person(follow_line) ;           (* 8 of 9; episode 1 ends on a picture *)
picture_group = half_screen{1..n pictures} | card_on_paper{1..n pictures} ;
```

```yaml
beats:                                  # seconds, nine episodes
  person_alone_first: {from: 0, to: {median: 1.56, seen: [1.20, 2.20]}}
  first_picture:      {from: "on(subject word)", to: "end of the hook sentence"}
  series_card:        {series_only: true, start: {median: 4.24, seen: [2.88, 5.48]}, length: {median: 3.20, seen: [2.84, 3.48]}}
  first_proof:        "a picture on the very next cut after the card (7 of 9), or a plain sentence first"
  body:               "pictures and person by turns"
  last_picture_ends:  {before_the_end: {median: 1.88, seen: [0, 7.56]}}
  follow_line:        "the person alone; in the series, the number of the next episode beside them"
screen_time_share:                      # of T; all = all nine together
  half_screen:       {all: 0.362, seen: [0.214, 0.523]}
  card_on_paper:     {all: 0.229, seen: [0.096, 0.431]}
  series_card:       {all: 0.067, seen: [0.049, 0.094]}
  person_full_frame: {all: 0.342, seen: [0.274, 0.463]}
  big_word:          {all: 0.041, seen: [0, 0.076], max: 0.20}   # inside person_full_frame
rhythm:                                 # episodes 2-9 unless noted
  person_shot_s:      {median: 3.40, p10: 1.92, p90: 4.96}
  picture_s:          {median: 1.80, p10: 1.22, p90: 3.14, min: 1.00}     # 127 pictures, 9 episodes
  picture_group_s:    {median: 3.04, p10: 1.82, p90: 4.77}
  person_between_s:   {median: 1.88, p90: 4.41}                           # 9 episodes
  something_changes_every_s: {median: 1.60, mean: 1.82, p90: 3.20}
  pictures_per_min:   [12.5, 24.6]
  speech_wpm:         [197, 223]
```

## 4. Rules

### MUST
1. **Cut on speech.** `pad_before = 0.10 s`, `pad_after = 0.02 s`. Pauses inside a sentence stay up to 0.40 s; longer ones become 0.14 s. No cut inside a sentence, no repeated words, no leftover breath or syllable, not even 2 frames. Result: about 0.14 s of silence across a cut.
2. **A picture of the subject inside the first 3 s.** Not a title, not a big word.
3. **A picture starts on its word and leaves on a cut.** `t0 = on(word)` (snapped to a cut within 0.1 s, or to the nearest caption start within 0.3 s), `t1 = next(...)`. Measured: 64 of 65 groups end on a cut, the other hands over to the next group; 41 of 65 start in the middle of a shot.
4. **Every picture is on screen for at least 1 s.** If there is no time, take one out.
5. **A named person or company is shown:** a real photo or a screenshot of the article for a person, the logo for a company, from the name on.
6. **A new subject gets a picture in its first sentence.**
7. **Neighbouring pictures differ** in subject, size or light. Never two views of the same object in a row.
8. **At most one camera move between two cuts,** always inwards, then it holds until the cut. Never in and back, never sideways or up and down.
9. **Captions: at most 2 words,** no punctuation between them, at most 24 characters.
10. **Words that are graphics stand behind the person,** never over the face.
11. **A soft click on every still picture,** on its first frame. Moving b-roll is silent. No pops, and no sound on words.
12. **Music from the first second to the last,** never silent in between.
13. **Real pictures only.** No AI-made realistic images. Free or press pictures keep author and page in a credits file.
14. **Writing is barely heard.** When something is written, typed, underlined, crossed out or circled on screen and makes a sound, or a handwritten note is put down, that sound is 28 LU under the voice (the keyboard 36): the quietest effects of the video. The creator found them "mult prea tari" at 10 to 18.
15. **A sound never lasts longer than its movement.** A line drawn in 0.26 s has 0.26 s of pen, with a soft end; a bell fades out with what it accompanies. A click belongs to its picture, which stays.

### SHOULD
- Use the two picture layouts by turns: over the whole upper half, then as a card on paper (seen at 53 of 65 changes).
- Two or more pictures in the last 15 s (seen: 4 to 6).
- No more than 4.5 s of the person alone without a big word or a push-in (longest seen: 4.44 s).
- 0 to 2 big words per video, at least 12 s apart (3 of 9 episodes have none).
- About 1 caption in 7 has a yellow word: the word that names the subject, a name or a figure.

### NEVER
Boxes behind words, emojis, progress bars, stock transitions between pictures, a picture that slides the person up or down, logos or layouts copied from other creators.

## 5. Where pictures come from, in this order

```python
def source(idea):
    if idea.names_person:   return real_photo(idea) or article_screenshot(idea)       # + credit
    if idea.names_company:  return logo(idea)
    if creator_broll.shows(idea): return creator_broll.shot(idea, crop="without the talking man and his captions")
    if idea.is_a_real_thing: return free_photo(idea, ["Wikimedia Commons", "NASA", "museums"])   # + credit
    if idea.is_abstract:    return dark_page(draw=sound_wave(idea) or big_text(idea))
    ask_creator(f"Do you have a clip or a screenshot for: {idea.sentence}?")
```

```yaml
mix_seen: {pictures: 108, moving_broll: 43, photos_and_screenshots: 48, slow_pans_over_photos: 12, drawn_dark_pages: 5}   # episodes 2-9
crop: "fill the box; put the thing being said at the optical centre; keep the lower quarter calm, the captions lie there"
broll: "muted, 1 source frame = 1 timeline frame at 25 fps"
```

## 6. Motion, as equations

| Element | Equation |
|---|---|
| Push-in on the person | `s(t) = 1 + (z-1) S((t-t0)/d)` about the frame centre; hook `z = 1.10` (1.06 in episode 4), after the card or first proof `z` 1.10 to 1.12, at most 1.15; `d <= 2.4 s`, whole frames in 12 equal steps; then `s = z` until the cut |
| First picture of a group | 9 frames, `u = out3((i+1)/9)`: `scale = 1 + 0.09(1-u)`, `brightness = 1 + 0.22(1-u)`; then still |
| Photo to photo | 8 frames, the new one pushes the old one out to the left: `x_i = 1080 out3(i/8)`, horizontal motion blur `(x_i - x_{i-1})/3` px (940 instead of 1080 on paper) |
| B-roll to b-roll | hard cut |
| Group in and out | hard cut, no fade |
| Number on a picture | Anton, 150 to 300 px, `t0 = on(number) - 0.05`; `v = out3((t-t0)/0.36)`: rises `34(1-v)` px, `opacity = min(1, 1.4v)`; bottom edge above y = 730 |
| Ring around a detail | drawn in 0.5 s, `angle(p) = -2.2 + 2.12 pi p`, `p = out3((t-t0)/0.5)` in 12 steps, stroke 11 px, slightly open like a hand would |
| Sound wave | `y(x) = y0 + A E(u) sin(2 pi n u)`, `u = (x-x0)/(x1-x0)`, `E(u) = sin(pi u)^0.8 (0.62 + 0.38 sin(4.6 pi u + 1))`, `A` 120 to 250 px, `n` 6 to 11, stroke 12 to 14 px, revealed left to right in 1.1 to 1.5 s; crossed out in 0.16 s when the sentence says it stops |
| Big word behind the head | Anton capitals, near white, as wide as fits; `u = (t-t0)/0.62`: rises from `(1-back(u))(1.15 cap + 60)` px below its place, `opacity = clip(4u)`, drifts up 7 px/s, leaves with a 0.28 s fade; 1.4 to 2.5 s in all |
| Flash of light | once per video, on the cut where the explanation starts; 7 frames, strength `[1, .86, .62, .40, .22, .10, .03]`, warm, from one corner |

## 7. Placing the person under a picture

```
hair = percentile_1 ( face_y - 0.29 face_h )     over the frames of the group
chin = percentile_97( face_y + face_h )
dy   = max(0, min(960 - 80 - hair, 1920 - 90 - chin))      seen: 462 to 610 px
```

The top of the head stands about 80 px in front of the picture, cut out from the room. `dy` is constant during a group, so the person never slides.

## 8. Captions

```python
def captions(words):                       # words: [(text, start, end)]
    out, i = [], 0
    while i < len(words):
        pair = words[i:i+2]
        if len(pair) == 2 and (ends_with_mark(pair[0]) or cut_between(*pair) or chars(pair) > 24 or meaning_breaks(*pair)):
            pair = pair[:1]
        out.append(pair); i += len(pair)
    return out                             # each stays until the next one starts, or the last frame before a cut
```

```yaml
size_px: 96                      # shrink to fit width 940, never under 60
shadow: {opacity: 0.7, blur: 10, dy: 5}
baseline_y: {person_full_frame: 1337, picture_above: 845}       # seen 1337-1367 and 774-845
baseline_rule: "below the chin; with a picture above: min(900, hair + dy - 34), so on the picture, just over the head"
length_s: {median: 0.48, p90: 0.84}
words: {two: 0.88, one: 0.12}
yellow_word_share: 0.13
entrance: none                   # hard on, hard off
off_during: [series_card]
```

## 9. Sound

```yaml
voice: {role: reference, treatment: untouched}
music: {under_voice_db: 17, from: 0, to: T, fade_out_s: 0.8, holes: "cut around them, on a cut of the person"}
  # the series track is turned down by 19 dB; measured in the exports, music plus effects sit 16.6 to 17.9 dB (RMS) under the voice
click: {takes: 3, order: "1, 2, 3, 1, ...", on: "first frame of a photo, screenshot, logo or pan over a photo", peak_under_voice_peak_db: [17, 20]}
whip:  {series_only: true, at: "3 frames before the card", peak_under_voice_peak_db: [15, 17]}
whoosh: {at: flash, peak_under_voice_peak_db: [15, 18]}
writing: {sounds: [marker, pen, typing, handwritten notes], loudest_200ms_under_voice_LU: {pen_and_paper: 28, typing: 36}, length: "the drawing it goes with, never longer; last third fades out"}
real_sound_of_the_subject: "short and quiet, 2 or 3 times, while its picture is on screen"
events_per_min: {mean: 12.5, seen: [6.5, 17.6]}
loudness: {ready_to_post: -14 LUFS, true_peak: -1.3 dBTP, creators_exports_seen: [-19.9, -16.2]}
```

## 10. Only for the series "Părțile bune ale AI-ului"

```yaml
series_card:
  when: "from the cut before 'Bine ai venit' to the cut after the episode number"
  background: light_paper_warm, vignette 0.62, full screen, no captions, person not visible
  lettering:                      # t = seconds since the card came in
    size: "t < 0.20: 0.10 + 0.94 out3(t/0.20);  then 1 + 0.04 e^(-9(t-0.2)) cos(17(t-0.2))"
    tail_written_through_the_word: [0.52, 1.08]
    "ale AI-ului": {t0: 0.95, d: 0.32, rises_px: 26}
    "episodul N":  {t0: 1.15, d: 0.32, rises_px: 26}
  entrance: {picture: "film burn, 3 frames, full screen, above everything", sound: "whip, on its first frame", captions: "the last one leaves when the burn begins", then: "the card, on the cut before 'Bine'"}
  exit: hard cut
next_episode:
  when: "from on('follow') to T"
  what: "small italic 'episodul', a yellow line, the number in Anton 330 px, upper left, behind the person"
  timing: {label: [0, 0.45], line: [0.15, 0.70], number: [0.30, 1.00]}
music_track: "the creator's own file for the series"   # in other videos: one calm track; for a funny or different part another track may take over, exactly on the cut
```

## 11. Procedure

```python
def edit(raw, script=None):
    words  = transcribe(raw, word_level=True)
    takes  = best_whole_takes(words)                      # MUST 1
    J      = joins(takes);  creator.approves_cut()        # wait for a yes
    hook, body, ending = split_by_meaning(words)
    plan   = []
    plan  += push_in(0, on(hook.subject), z=1.10)
    plan  += pictures(on(hook.subject), end_of(hook), source(hook.subject))
    if video.is_series_episode: plan += whip() + series_card(end_of(hook))
    for s in body.sentences:
        ideas = [i for i in s.ideas if can_be_shown(i)]
        ideas = ideas[: int(length(s) // 1.0)]            # MUST 4
        if ideas:
            layout = other_than(last_layout(plan))
            plan  += group(layout, [(on(i.word), source(i)) for i in ideas], until=next(on(ideas[-1].word)))
            if s.has_figure: plan += number(s.figure)
        elif s.is_main_idea: plan += big_word(s.main_word)
        elif first_plain_sentence(s): plan += push_in(s.start, s.end, z=1.12)
    plan  += flash(first_cut_of("how it works"))
    plan  += captions(words) + clicks(plan) + music(0, T)
    creator.approves_storyboard(one_frame_per_scene(plan))      # wait for a yes
    assert not failures(plan)                             # section 12
    return render(plan)
```

Layers, bottom to top: person, person lowered, paper, picture, drawing, cut-out head, full-screen card, graphics, captions. Audio: voice, effects, music. Deliver each picture, drawing, caption and sound as its own clip, so the creator can change any of them in Premiere. A new version gets a new name (`_v2`), never the old one.

## 12. Check your timeline before showing it

Run `python3 scripts/check.py timeline.json` (the shape: `other-tools.md`). It names every broken rule it can measure, then what is unusual next to the nine episodes. The finished episodes in `timelines.json` pass it.

## 13. How sure each part is

```yaml
exact:     "episodes 2-9: every picture edge was compared with the exports, 120 of 120 on the same frame"
measured:  "episode 1: read from the export's picture; its shots, captions and sounds are not listed"
two_frame_differences: "the creator removed 2 frames in episode 7 (after 32.9 s) and changed 2 in episode 8; the data shows the timeline before that"
estimated: "music level in the exports: what is left after taking the voice out, so it includes the effects"
decided_2: "2027-01-02, by the creator, for all their videos: rules 14 and 15 (the nine episodes have no writing sounds, so nothing was measured there)"
decided:   "2026-12-30, by the creator: film burn with its whip before the card in every new episode. Episodes 2-9 only have the whip: in their Premiere files the burn lay under the pictures"
```
