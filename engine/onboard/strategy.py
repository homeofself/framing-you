"""The personal-brand strategy of a creator: everything they told the onboarding, in one place, for the assistant to analyse as a
personal-brand strategist (docs/STRATEGY.md), and a check of the result.

    ./fyem strategy [--profile profiles/me]            prints the full input bundle (every answer with its question, the brand book files,
                                                       the creator's own words from their clip, the speaking pace, the reference videos)
    ./fyem strategy [--profile ...] --check            checks profiles/<name>/strategy.yaml against the shape in docs/STRATEGY.md
                                                       and, for an onboarding v4 profile (taste/), every taste file (taste.check)

Onboarding v4: the bundle also holds the taste evidence and the hand-off that is due (the audience profile first, then hypotheses + storyboard, then the eye-test pairs,
then the rules), with its schema (engine/onboard/taste.py, docs/ONBOARDING.md).

The analysis itself is the assistant's work: it reads the bundle (and the brand book files and reference sheets it points to) and writes
strategy.md (for the creator) + strategy.yaml (read before every video)."""
import os, sys, json
import yaml

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import steps as ST
import document as DOC
import taste as TS

# the shape of strategy.yaml: key -> what it holds (the check needs every key; docs/STRATEGY.md explains each)
SHAPE = {
    "positioning": "statement, category, for_whom, problem, promise, difference, proof",
    "audience": "primary {who, situation, pains, desires, objections, awareness}, secondary (optional)",
    "pillars": "3-5 content pillars: name, why, topics, formats, share",
    "voice": "adjectives, do, dont, vocabulary, banned, language",
    "offers": "what they sell: name, for, cta",
    "cta": "primary, per_platform, end_card",
    "hooks": "at least 8 opening lines in the creator's voice",
    "key_messages": "the 3-7 things every video should reinforce",
    "accent_words": "words worth a caption accent",
    "visual": "implications, keep, avoid: how the strategy maps to the style",
    "scripts": "hook_patterns, structures, length, words_per_minute, personal_words, phrases, avoid, cta_phrasing, new_hooks, templates",
    "risks": "contradictions or gaps in what they said",
    "questions": "what to ask the creator next",
}


def _t(x, lang="ro"):
    if isinstance(x, dict): return x.get(lang) or x.get("ro") or ""
    return x or ""


def bundle(profile):
    """everything the creator gave, as the downloadable document plus the local paths (brand book, sheets) and the output to write"""
    f = os.path.join(profile, "onboarding.json"); a = json.load(open(f, encoding="utf-8"))["answers"] if os.path.exists(f) else {}
    lang = a.get("A1") if a.get("A1") in ("ro", "en") else "ro"
    out = DOC.build(profile, lang, local=True)
    out += TS.bundle(profile, lang)                # v4: the taste; any profile: the reactions on finished videos
    have = os.path.exists(os.path.join(profile, "strategy.yaml")) and os.path.exists(os.path.join(profile, "strategy.md"))
    return out + (f"\n## Output\n- " + ("strategy.md + strategy.yaml are written; update them if the taste changes what you know" if have else
                  f"write {os.path.join(profile, 'strategy.md')} and {os.path.join(profile, 'strategy.yaml')} following docs/STRATEGY.md")
                  + (f"\n- write the taste files of the hand-off that is due (above) in {os.path.join(profile, 'taste')}" if TS.is_v4(profile) else "")
                  + f"\n- then run ./fyem strategy --check --profile {profile}\n")


def check(profile):
    p = os.path.join(profile, "strategy.yaml")
    if TS.is_v4(profile) and TS.stage(profile)["id"] == "audience":        # early on only the audience part is asked for
        return TS.audience_problems(profile) + ([] if os.path.exists(os.path.join(profile, "strategy.md")) else ["missing: strategy.md"])
    if not os.path.exists(p): return [f"missing: {p}"] + TS.check(profile)
    s = yaml.safe_load(open(p, encoding="utf-8")) or {}; bad = [f"missing key: {k} ({v})" for k, v in SHAPE.items() if not s.get(k)]
    if isinstance(s.get("pillars"), list) and not 3 <= len(s["pillars"]) <= 5: bad.append("pillars: 3 to 5")
    if isinstance(s.get("hooks"), list) and len(s["hooks"]) < 8: bad.append("hooks: at least 8")
    if not os.path.exists(os.path.join(profile, "strategy.md")): bad.append("missing: strategy.md")
    return bad + TS.check(profile)


def cli(profile, do_check=False):
    if do_check:
        bad = check(profile); print("\n".join(bad) if bad else "strategy OK"); return 1 if bad else 0
    print(bundle(profile)); return 0
