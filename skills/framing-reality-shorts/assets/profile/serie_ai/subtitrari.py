"""After the captions step: no caption lies on the film burn before the card of the series, like in their own Episode 1. The last caption leaves when the burn begins.
    .venv/bin/python profiles/me/serie_ai/subtitrari.py projects/video1        before the render; make.py of the skill runs it"""
import json, os, sys
def main(project):
    w = os.path.join(project, "work"); f = os.path.join(w, "captions.json")
    with open(os.path.join(w, "windows.json"), encoding="utf-8") as fh: burns = [(round(b[0] * 25), round(b[1] * 25)) for b in json.load(fh).get("broll", []) if os.path.basename(b[2]) == "film_burn.mp4"]
    with open(f, encoding="utf-8") as fh: caps = json.load(fh)
    out, cut = [], []
    for c in caps:
        for a, b in burns:
            if c["f0"] < b and c["f1"] > a: c["f1"] = a; cut.append(c["text"])
        if c["f1"] > c["f0"]: out.append(c)
    if cut:
        with open(f, "w", encoding="utf-8") as fh: json.dump(out, fh, ensure_ascii=False, indent=1)
    print(f"captions on the film burn: {len(cut)} shortened" + (f" ({', '.join(cut)})" if cut else ""))
if __name__ == "__main__": main(os.path.abspath(sys.argv[1]))
