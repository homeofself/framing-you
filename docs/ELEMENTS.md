# The client's own graphics

The onboarding asks for screenshots of graphics the creator likes and promises original ones, inspired by them and never copied. This is
how the assistant keeps that promise: 3–5 **elements**, designed once after the creator clicks Finish (hand-off 2), approved on the page (step V14), then used in their videos.

| Step | Who | What |
|---|---|---|
| Study | assistant | opens every screenshot at full size, writes `profiles/<name>/references.md`, with a **do not copy** list |
| List | assistant | `profiles/<name>/proposal/proposal.json` (the shape is in the hand-off); `what` = one sentence a beginner understands |
| Ask | assistant, then the creator | `./fyem elements --plan --profile profiles/<name>` prints what to say; **nothing is drawn before their yes** |
| Design | assistant | `profiles/<name>/elements/<name>.html`, one page per element |
| Render | `./fyem elements --yes --profile profiles/<name>` (`--yes`: they agreed; needed once) | each one on the creator's clip, with their style, captions and cutout; `proposal/<name>.mp4` + a still |
| Look | assistant | reads every still, fixes what is weak, renders again (only what changed is rendered) |
| Choose | creator | step V14: "I like it", "something else" (with a note) or "drop it" |
| Use | assistant | in `edit.py`: `X.element(T("word"), "elements/<name>.html", {"title": "…"})` |

`./fyem strategy --check` refuses a missing preview, a page that breaks the contract, or an element that doesn't say what it comes from.
"Something else" brings it back to the assistant; a new version asks the creator again. Approved ones land in `style.yaml` under
`preferences.custom_elements`: **use these before the engine's ready-made graphics**.

## The contract

- One HTML page, a [HyperFrames](https://hyperframes.heygen.com) composition: 1080x1920 for 9:16, 1920x1080 for 16:9, 0.8–12 s long.
- **Transparent**: no background on `html`, `body` or `#root`, and no footage inside. The video goes underneath by itself.
- **Every text is a variable**, so the same element says something else in the next video.
- One paused GSAP timeline, registered under the page's `data-composition-id`. It brings the element in **and out** (the last 0.3–0.4 s).
- No randomness and no clock (`Math.random`, `Date`, `setTimeout`, endless repeats): each frame is drawn on its own.
- The creator's fonts are in `assets/fonts/<file>` (copied from their profile at the first render).
- Nothing is loaded from the web except GSAP from the address in the skeleton.

## Readable and in the right place (9:16)

- Text at least **40 px**, main words 64–120 px. At most 6 words at a time, up for at least 0.4 s + 0.25 s per word.
- Letters between y 200 and the top of the head, x 60–1020. The app covers what is above 200, and x over 900 between y 950 and 1600.
- Elements sit **behind the speaker** (their cutout is in front). A close shot has no room above the head: use `front: true` and put it
  below the chin and the captions (y 1330–1560, x 60–880), or move the picture down with `X.background` in the video.
- Light and dark footage both happen: give text a soft shadow or its own surface.
- The TEXT CHECK and HEAD CHECK lines the command prints are about exactly this. Fix them before the creator sees it.

## Inspired, not copied

Take the *reason* a screenshot works (one idea at a time, a lot of air, a hand-made edge, a label that names what you see) and find
another form for it: other shapes, the creator's type and colours, another motion, their own words. Never a logo, a character, a
recognisable layout or a sentence from the screenshot. If somebody who knows the original would say "that's theirs", start again.

## The card of a series

A card over the whole screen for the name of a series, or for one very important idea. Only for a creator who said yes to it on the look page
(*Only if you like them*); then the hand-off asks for exactly one, `"card": true` in `proposal.json`, and they approve it like any other graphic.

**It is drawn from their image, every time.** Two creators never get the same card, and a card made for one is never offered to another. Before
drawing, answer from their files: what does their look do (torn paper, thin lines, a clean page, big words)? Which font and which accent colour are theirs?
Which background did they approve, a dark one or a light one? What do their screenshots share: a hand-made mark, a lot of air, a rounded shape? Is there a
logo or an object that belongs to them? The card says it with those, not with the example in the onboarding photo.

- The name of the series is the largest thing, in two or three lines; the episode is small under it. Both are variables.
- One idea of movement: the words come in once, one mark is drawn, then it stands still until the cut. At least as long as the sentence that announces it.
- `surface` (`lib:<id>`, one of their backgrounds), `light` (dark captions on a light one), `vignette` 0–1 and `caption_base` say how it stands on the screen.
- In a video: `X.card(t0, t1, "elements/card_serie.html", {…})`, from the cut before they say it to the end of the sentence, **at most once**, only for the series or that one idea.

## Skeleton

Only the wiring: design everything between the two comments yourself.

```html
<!doctype html>
<html data-composition-variables='[{"id": "title", "type": "string", "label": "The words", "default": "o idee clară"}]'>
<head>
<meta charset="UTF-8" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
@font-face { font-family: "Own"; src: url(assets/fonts/InstrumentSerif-Regular.ttf); }
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { width: 1080px; height: 1920px; overflow: hidden; }
#root { position: relative; width: 1080px; height: 1920px; font-family: "Own", serif; }
/* your design */
</style>
</head>
<body>
<div id="root" data-composition-id="my_element" data-start="0" data-width="1080" data-height="1920" data-duration="3.2">
  <div id="t" style="position:absolute; left:90px; top:230px; font-size:96px; color:#fff"><span data-var-text="title">o idee clară</span></div>
</div>
<script>
window.__timelines = window.__timelines || {};
var tl = gsap.timeline({ paused: true });
/* your motion: in, hold, out */
tl.from("#t", { opacity: 0, y: 24, duration: 0.45, ease: "power3.out" }, 0);
tl.to("#t", { opacity: 0, duration: 0.3, ease: "power2.in" }, 2.9);
window.__timelines["my_element"] = tl;
</script>
</body>
</html>
```
