#!/usr/bin/env python3
"""The timeline of a Framing You project, as data:  python timeline_of.py projects/<name>   -> projects/<name>/timeline.json
Read from what the editor wrote in work/ (after the graphics, captions and sfx steps), in the shape of references/timelines.json, so check.py can judge it."""
import json, os, sys
F = 25


def timeline(project):
    work = os.path.join(project, "work"); sn = lambda t: round(max(0, round(t * F)) / F, 2)
    def load(name, empty=None):
        p = os.path.join(work, name + ".json")
        if not os.path.exists(p):
            if empty is None: raise SystemExit(f"{p} is missing: run the board step of make.py first (an edit.py made with the kit writes it)")
            return empty
        with open(p, encoding="utf-8") as fh: return json.load(fh)
    edl, win = load("edl"), load("windows"); card = next(([sn(w["t0"]), sn(w["t1"])] for w in win.get("bg", []) if w.get("card")), None)
    d = dict(episode=os.path.basename(os.path.abspath(project)), duration=edl["END"], shots=[[round(s["P"], 2), round(s["P_end"], 2)] for s in edl["segments"]],
             pictures=[dict(p, t0=sn(p["t0"]), t1=sn(p["t1"])) for p in load("pictures")])
    if card: d["series_card"] = card; d["film_burn"] = next(([sn(b[0]), sn(b[1])] for b in win.get("broll", []) if os.path.basename(b[2]) == "film_burn.mp4"), None)
    d["big_words"] = [dict(t0=sn(w["t0"]), t1=sn(w["t1"]), text=w["text"]) for w in load("onscreen", [])]
    d["camera"] = [dict(t0=sn(k["t0"]), t1=sn(k["t1"]), scale=[1.0, k["to"]], hold_to=sn(k["shot"][1])) for k in load("key_ideas", []) if k.get("move")]
    d["flash"] = [sn(x["t"]) for x in win.get("flash", [])]
    d["sounds"] = [dict(t=sn(s["t"]), sound={"card_whip": "whip", "whoosh_4": "whoosh"}.get(s.get("name"), s.get("name") or s.get("type")), **({"d": round(float(s.get("d") or s["hold"]), 2)} if s.get("d") or s.get("hold") else {}), **{k: s[k] for k in ("drawn", "under") if k in s}) for s in sorted(load("sfx_events", []), key=lambda s: s["t"])]
    d["captions"] = [[round(c["f0"] / F, 2), round(c["f1"] / F, 2), c["text"]] for c in load("captions", [])]
    return d


def write(project):
    out = os.path.join(project, "timeline.json"); d = timeline(project)
    with open(out, "w", encoding="utf-8") as fh: json.dump(dict(fps=F, unit="seconds", episodes=[d]), fh, ensure_ascii=False, indent=1)
    return out, d


if __name__ == "__main__":
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    print(write(sys.argv[1])[0])
