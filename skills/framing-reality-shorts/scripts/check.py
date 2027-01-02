#!/usr/bin/env python3
"""Checks a timeline against the creator's style:  python3 check.py timeline.json
The shape of a timeline: references/other-tools.md. Broken rules first (exit code 1), then notes: unusual next to the nine finished episodes, for you to judge."""
import json, re, sys
F = 1 / 25
WRITING = re.compile(r"(marker|pen|pencil|chalk|brush|highlighter)_(line|scribble|stroke)|typing")          # what is heard when something is written, typed, underlined or crossed out


def near(t, ts, k=1.6): return any(abs(t - x) <= k * F for x in ts)


def failures(e):
    """rules that can be measured (style.md, section 4)"""
    T, P, bad = e["duration"], sorted(e["pictures"], key=lambda p: p["t0"]), []
    card, burn = e.get("series_card"), e.get("film_burn")
    def need(ok, text):
        if not ok: bad.append(text)
    need(P and P[0]["t0"] <= 3.0, "no picture in the first 3 s")
    for p in P: need(p["t1"] - p["t0"] >= 0.98, f"{p['what']}: on screen for {p['t1'] - p['t0']:.2f} s, under 1 s")
    need(sum(p["t1"] > T - 15 for p in P) >= 2, "fewer than 2 pictures in the last 15 s")
    need(sum(w["t1"] - w["t0"] for w in e.get("big_words", [])) <= 0.20 * T, "big words over a fifth of the video")
    if card and "film_burn" in e: need(burn and abs(burn[1] - card[0]) <= F and 2 * F - 0.01 <= burn[1] - burn[0] <= 4 * F, "the card has no film burn right before it")
    if card and burn and e.get("sounds"): need(near(burn[0], [s["t"] for s in e["sounds"] if s["sound"] == "whip"]), "the film burn has no whip sound")
    if e.get("shots"):
        J = [0] + [b for _, b in e["shots"]]; ends = J + [p["t0"] for p in P]
        if card: ends.append(card[0] - 3 * F)
        for p in P: need(near(p["t1"], ends), f"{p['what']}: ends at {p['t1']:.2f} s, not on a cut")
        clicks = [s["t"] for s in e.get("sounds", []) if s["sound"] == "click"]
        for p in P: need(near(p["t0"], clicks) == (p["kind"] in ("photo", "photo_pan")), f"{p['what']}: " + ("its click is missing" if p["kind"] in ("photo", "photo_pan") else "it clicks, and only still pictures should"))
        for a, b in e["shots"]: need(sum(a - F <= m["t0"] < b - F for m in e.get("camera", [])) <= 1, f"two camera moves in the shot at {a:.2f} s")
        for m in e.get("camera", []): need(1.0 == m["scale"][0] < m["scale"][1] <= 1.15, f"camera at {m['t0']:.2f} s: only inwards, at most 1.15")
        for t in e.get("flash", []): need(near(t, J), f"the flash at {t:.2f} s is not on a cut")
        need(len(e.get("flash", [])) <= 1, "more than one flash")
    for s in e.get("sounds", []):
        where = f"{s['sound']} at {s['t']:.2f} s"
        if WRITING.fullmatch(s["sound"]):
            need("d" in s, f"{where}: as long as its drawing, no longer (kit: fit)")
            need(s.get("under", 0) >= (34 if s["sound"] == "typing" else 26), f"{where}: barely heard, 28 LU under the voice, the keyboard 36 (kit: fit)")
        if "d" in s and "drawn" in s: need(s["d"] <= s["drawn"] + F, f"{where}: heard for {s['d']:.2f} s, its movement takes {s['drawn']:.2f} s")
    for a, b, text in e.get("captions", []):
        need(len(text.split()) <= 2, f"caption of more than 2 words: {text}")
        need(len(text) <= 24, f"caption of more than 24 characters: {text}")
        need(not re.search(r"[.,;:!?] ", text), f"punctuation inside a caption: {text}")
        if burn: need(b <= burn[0] + F / 2 or a >= burn[1] - F / 2, f"caption over the film burn: {text}")
        if card: need(b <= card[0] + F or a >= card[1] - F, f"caption over the card: {text}")
    return bad


def notes(e):
    """not wrong, only unusual: outside what the nine episodes do"""
    T, P, out = e["duration"], sorted(e["pictures"], key=lambda p: p["t0"]), []
    def usual(x, lo, hi, text):
        if not lo <= x <= hi: out.append(f"{text} (the nine episodes: {lo:g} to {hi:g})")
    usual(T, 34, 62, f"{T:.0f} s long")
    if P: usual(len(P) / T * 60, 12, 25, f"{len(P) / T * 60:.1f} pictures a minute")
    busy = sorted([(p["t0"], p["t1"]) for p in P] + ([tuple(e["series_card"])] if e.get("series_card") else [])) + [(T, T)]
    held = [(w["t0"], w["t1"]) for w in e.get("big_words", [])] + [(m["t0"], m["t1"]) for m in e.get("camera", [])]; t = 0
    for a, b in busy:
        if a - t > 4.5 and not any(x < a and y > t for x, y in held): out.append(f"{t:.1f} to {a:.1f} s: the person alone for {a - t:.1f} s, with no picture, big word or push-in")
        t = max(t, b)
    groups = []
    for p in P:
        if groups and p["layout"] == groups[-1][1] and abs(p["t0"] - groups[-1][2]) <= 1.6 * F: groups[-1][2] = p["t1"]
        else: groups.append([p["t0"], p["layout"], p["t1"]])
    run = 1
    for a, b in zip(groups, groups[1:]):
        run = run + 1 if a[1] == b[1] else 1
        if run == 3: out.append(f"{b[0]:.1f} s: the third group in a row as {b[1].replace('_', ' ')}")
    W = sorted(e.get("big_words", []), key=lambda w: w["t0"])
    if len(W) > 2: out.append(f"{len(W)} big words (usually 0 to 2)")
    for a, b in zip(W, W[1:]):
        if b["t0"] - a["t0"] < 12: out.append(f"big words {b['t0'] - a['t0']:.1f} s apart (usually 12 s or more)")
    return out


def report(episodes):
    broken = 0
    for e in episodes:
        bad = failures(e); broken += len(bad); print(f"{e.get('episode', 'video')}: " + ("every rule holds" if not bad else f"{len(bad)} to fix"))
        for x in bad: print("  FIX   " + x)
        for x in notes(e): print("  note  " + x)
    return broken


if __name__ == "__main__":
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as fh: d = json.load(fh)
    raise SystemExit(1 if report(d["episodes"] if "episodes" in d else [d]) else 0)
