# Skills

A skill is a folder an AI assistant reads to work in one particular way. Nothing here is loaded by itself and nothing here is a default: the editor works from your own style in `profiles/`.

## framing-reality-shorts

The founder's own editing style for short vertical videos, measured on nine finished episodes: the rules, the timeline of each episode, fonts, sounds, backgrounds, and scripts that check a new edit against the rules. Start at [`framing-reality-shorts/SKILL.md`](framing-reality-shorts/SKILL.md).

**Using it.** It is for Framing Reality's videos. To add it to Claude, zip the `framing-reality-shorts` folder and upload it where you manage your skills, or give the folder to your assistant and ask it to start at `SKILL.md`. To put the style into a Framing You folder: `python skills/framing-reality-shorts/scripts/install_profile.py .`

**Not in this copy:**
- the film burn before the series card, `assets/profile/serie_ai/film_burn.mp4` (3 frames), and its whip sound, `assets/profile/sfx/handmade/card_whip_01.wav`: they come from other people's packs. Put your own at those paths (`scripts/film_burn.py` works without them: it draws its own burn and uses the whoosh);
- the music of the series;
- the creator's videos, photos, b-roll and the words they spoke.

**Want your own?** Don't copy this one. Do the onboarding (`./fyem onboard`): your style comes from your clips and your choices.
