"""The onboarding's hand-offs to the assistant: everything the creator gave, in one place, and a check of what the assistant wrote.

    ./fyem strategy [--profile profiles/me]            prints the input bundle: the files they gave, the clip's transcript and pace, the
                                                       hand-off that is due and the shape of what to write (engine/onboard/taste.py)
    ./fyem strategy [--profile ...] --check            checks the taste files; when the onboarding is finished it also writes new rules and
                                                       graphics into style.yaml, brief.yaml and the creator's document

The onboarding (v4) is only about the video: it never asks about the creator's business. A personal-brand strategy (docs/STRATEGY.md:
strategy.md + strategy.yaml) is optional: checked when the file exists, and for the v3 page, whose cards collect what it needs."""
import os, sys, json, shutil
import yaml

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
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
    if TS.is_v4(profile): return out
    have = os.path.exists(os.path.join(profile, "strategy.yaml")) and os.path.exists(os.path.join(profile, "strategy.md"))
    return out + ("\n## Output\n- " + ("strategy.md + strategy.yaml are written" if have else
                  f"write {os.path.join(profile, 'strategy.md')} and {os.path.join(profile, 'strategy.yaml')} following docs/STRATEGY.md")
                  + f"\n- then run ./fyem strategy --check --profile {profile}\n")


def check(profile):
    p = os.path.join(profile, "strategy.yaml")
    if TS.is_v4(profile): return TS.check(profile)
    if not os.path.exists(p): return [f"missing: {p}"]
    s = yaml.safe_load(open(p, encoding="utf-8")) or {}; bad = [f"missing key: {k} ({v})" for k, v in SHAPE.items() if not s.get(k)]
    if isinstance(s.get("pillars"), list) and not 3 <= len(s["pillars"]) <= 5: bad.append("pillars: 3 to 5")
    if isinstance(s.get("hooks"), list) and len(s["hooks"]) < 8: bad.append("hooks: at least 8")
    if not os.path.exists(os.path.join(profile, "strategy.md")): bad.append("missing: strategy.md")
    return bad


def _prepare(profile):
    """the clip's transcript, before the first hand-off is printed (the storyboard's words come from it); its cutout goes on in the background"""
    import materials as MA, previews as PV
    MA.save_answers(profile)
    if any(not (it.get("prepared")) for it in TS.index(profile)["items"] if it["kind"] == "clip"):
        print("preparing the clip (words, pauses, faces): a minute or two, more the first time ...", file=sys.stderr, flush=True)
        for e in PV.prepare(profile, window=False): print("the clip could not be prepared: " + e, file=sys.stderr)
        MA.save_answers(profile)
    if MA.state(profile): MA.prepare_in_background(profile)


def _apply(profile):
    """after Finish: the rules and the graphics they kept go into style.yaml, brief.yaml and the document"""
    import compile as CP
    a = TS.answers_of(profile); lang = TS.lang_of(profile, a); sy = os.path.join(profile, "style.yaml")
    src = [f for f in (TS.tfile(profile, "rules.yaml"), os.path.join(profile, "proposal", "proposal.json")) if os.path.exists(f)]
    if not src or (os.path.exists(sy) and os.path.getmtime(sy) >= max(map(os.path.getmtime, src))): return False
    if os.path.exists(sy): shutil.copy2(sy, os.path.join(profile, "style.previous.yaml"))       # hand-made changes are not lost
    CP.write(profile, a); DOC.write(profile, lang); return True


def cli(profile, do_check=False):
    v4 = TS.is_v4(profile)
    if do_check:
        bad = check(profile); print("\n".join(bad) if bad else "strategy OK")
        if bad or not v4: return 1 if bad else 0
        if TS.finished(profile) and TS.rules(profile) and _apply(profile): print("style.yaml, brief.yaml and their document are up to date with the rules")
        st = TS.stage(profile)["id"]
        print({"look": "NEXT: open the page, in the background:  ./fyem onboard", "elements": "NEXT: show them their graphics:  ./fyem onboard",
               "done": "NEXT: their first video."}.get(st, ""))
        return 0
    if v4 and TS.stage(profile)["id"] == "handoff1":
        import materials as MA
        if MA.ready(profile) and not MA.agreed(profile): print(MA.ask_visuals(profile)); return 3        # first they hear what will be drawn on their clip
        _prepare(profile)
    print(bundle(profile)); return 0
