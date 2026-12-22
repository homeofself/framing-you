# The personal-brand strategy (optional: only when a creator asks for it)

**The onboarding no longer asks about the business** and no video needs this file. It is kept for creators who already have a
`strategy.yaml` (the v3 page still collects those answers) and for the ones who ask their assistant for one.

The onboarding collects what the creator says about themselves. This step turns it into a strategy, the way a personal-brand strategist
would: who they are for, what they stand for, what every video should reinforce, and how that shows on screen. It is done once after the
onboarding, refreshed whenever the creator adds information, and **read before every video**.

Write everything for the creator in **their language** (A5: `ro`, `en`, or both: Romanian first).

## 1. Gather

```bash
./fyem strategy --profile profiles/<name>
```

prints the bundle: the same document the creator downloads at the end of the onboarding (every answer with its question in words, their
own words from the clip they uploaded with the speaking pace, **the scripts of their best-performing videos** (B9: transcript, hook, views,
words per minute), the videos they like), plus the local paths of the brand-book files and the frame sheets. Then **read the brand-book files themselves** (PDF, images) and, if there are references, their
`references.md` (or do the reference analysis first: CLAUDE.md, *Reference videos*).

## 2. Analyse (as a strategist, not a form-filler)

Work from evidence. Quote the creator's own words (answers, transcript, brand book) for every claim; mark what you infer as an inference.
No generic advice that would fit anyone: if a line would be true for every coach, cut it or make it specific.

1. **Positioning.** Category (what people would search for), for whom, the problem, the promise (the result, in the audience's words), the
   difference (why them and not the next one: method, story, proof, angle), the proof they already have (results, years, clients, numbers).
   One positioning statement: *"For [who] who [problem], [name] is the [category] that [promise], because [difference]."*
2. **Audience.** Primary persona: situation, pains (functional and emotional), desires, the objection before buying, and their **awareness
   level** (unaware / problem-aware / solution-aware / product-aware / most aware): it decides what the videos must do (name the problem,
   teach, compare, prove, or just invite). A secondary audience only if the answers point to one.
3. **Pillars.** 3–5 content pillars that connect what the audience needs with what the creator can prove. For each: why it matters to the
   audience, 5+ concrete topics, the formats that fit (B5), the share of the videos. At least one pillar builds trust (story, behind the
   scenes, results), at least one sells.
4. **Voice.** 3–5 adjectives that match B6 (the sliders) and the mission; do / don't lines; the creator's own vocabulary (words they really
   use in the transcript); banned words and clichés. Note where B6 and the way they actually speak disagree.
5. **Offers and CTA.** What they sell (B1), for whom, the next step in the funnel; the primary call to action (B8) and how it reads per
   platform (B4); the line for the end card (≤ 7 words).
6. **Hooks and key messages.** 8–12 opening lines in the creator's voice, tied to the pillars and the persona's pains; 3–7 key messages
   every video should reinforce (the beliefs the audience must hold to buy).
7. **Scripting guide** (from the scripts of their best videos, B9; if there are none, from the transcript of their test clip and say so).
   The hook patterns that worked (the first sentence of each: question, bold claim, story, number, "you" address...), next to their
   numbers (views): what the best ones share; the structure (hook → tension → value → proof → call to action, or theirs); length and pace
   (words per minute) of the videos that worked; **their own words and phrases** (expressions they repeat, the way they address the viewer,
   regionalisms, English words they mix in: keep them); words to avoid; how they phrase the call to action. Then 10–15 new hooks in their
   voice tied to the pillars, and 3 script templates with one written example each (in their language, at their pace).
8. **Visual implications.** How the strategy maps to the style chosen in phase C: what to emphasise on screen (accent words, the kind of
   graphics that prove a point for this audience: numbers, client messages, checklists, before/after), what to keep, what to avoid.
   If the creator gave reference videos, **they lead the look** (visuals, motion graphics, fonts, captions, pace); the brand book gives only the colours.
   Use the reference videos' numbers for pace (`refs/summary.json`) and say where they differ from the creator's own videos.
9. **Risks and questions.** Contradictions (premium positioning with a "cheap" tone, an audience that is busy but videos of 3 minutes, a
   CTA that does not fit the platform), gaps (no proof, no offer, no clear audience) and the questions to ask the creator next.

## 3. Write

**`profiles/<name>/strategy.md`**, for the creator: one page they can read in five minutes. The positioning statement first, then each
section as short paragraphs and lists, quotes from them in «», the risks and questions at the end. It must read like a strategist who
listened, not a template.

**`profiles/<name>/strategy.yaml`**, for the assistant (read before every video):

```yaml
positioning:
  statement: "Pentru antreprenorii la început care nu știu să-și prezinte oferta, Ana este ..."
  category: "consultanță pentru ofertă"
  for_whom: "antreprenori la început, 28–40 de ani"
  problem: "nu știu cum să-și prezinte oferta"
  promise: "clienți constanți, fără frica de a vinde"
  difference: "..."
  proof: ["..."]
audience:
  primary: {who: "...", situation: "...", pains: ["..."], desires: ["..."], objections: ["nu am timp"], awareness: problem-aware}
pillars:
  - {name: "Oferta clară", why: "...", topics: ["...", "..."], formats: [educational], share: 40}
voice: {adjectives: [calm, direct, cald], do: ["..."], dont: ["..."], vocabulary: ["..."], banned: ["..."], language: ro}
offers: [{name: "...", for: "...", cta: "..."}]
cta: {primary: "Scrie-mi «OFERTA» în DM", per_platform: {instagram: "...", linkedin: "..."}, end_card: "Scrie-mi «OFERTA»"}
hooks: ["...", "...", "...", "...", "...", "...", "...", "..."]
key_messages: ["...", "...", "..."]
accent_words: ["ofertă", "clienți", "frică"]
scripts:
  hook_patterns: [{pattern: "întrebare care numește durerea", examples: ["..."], evidence: "clipul X, 120.000 vizualizări"}]
  structures: [{name: "...", steps: ["hook", "...", "CTA"]}]
  length: "30–45 s"
  words_per_minute: 190
  personal_words: ["băi", "chestii", "over and over again"]
  phrases: ["..."]
  avoid: ["..."]
  cta_phrasing: ["..."]
  new_hooks: ["...", "..."]
  templates: [{name: "...", outline: ["..."], example: "..."}]
visual: {implications: ["..."], keep: ["..."], avoid: ["..."]}
risks: ["..."]
questions: ["..."]
```

Then check the shape:

```bash
./fyem strategy --profile profiles/<name> --check
```

## 4. Review with the creator

In the v4 onboarding the strategy is written **first**, from the business facts and their website, before any evidence about taste:
the page shows the audience part and the creator corrects it. Come back to it after the onboarding, when there is more to add.

Show the positioning statement, the pillars and the risks; ask the questions. Update both files with what they correct. The strategy is
theirs: never present an inference as a fact.

## 5. Use it on every video

Before planning a video, read `strategy.yaml` with `brief.yaml`:
- which pillar the video belongs to, and the key message it reinforces;
- the accents: words from `accent_words` that the creator actually says in this video, plus the video's own key words (`accents` in
  project.yaml), a handful, never every sentence;
- which ideas get a picture, a graphic or a key-idea zoom: the ones that carry a key message or answer an objection;
- the end card: `cta.end_card` (or the per-platform line);
- on-screen text in the creator's voice, never a banned word; when the creator asks for a script or a hook, write it with `scripts`
  (their patterns, their words, their pace);
- if the script contradicts the strategy (another audience, a different promise), say so before editing.
