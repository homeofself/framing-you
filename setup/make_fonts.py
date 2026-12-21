"""The starter fonts of the onboarding (step C2) as static files in profiles/_template/fonts/: the OFL variable fonts from the official
Google Fonts repository (github.com/google/fonts, ofl/<family>/) cut into the weights the engine asks for (onboard/compile.py FONTS).
The licences (OFL-<family>.txt) are copied next to the fonts; the fonts are distributed unmodified apart from this instancing, which keeps
each family's own name.

usage: .venv/bin/python setup/make_fonts.py [download folder]     (needs `gh` for the download, or a folder that already has the files)"""
import os, sys, subprocess, shutil
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(R, "profiles", "_template", "fonts")
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(R, "setup", ".fonts_download")
# repo folder, file in the repo, local name, static files: (output name, axis values)
FAMILIES = [
    ("fraunces", "Fraunces[SOFT,WONK,opsz,wght].ttf", "Fraunces.ttf", [("Fraunces-Regular", dict(wght=400, opsz=72, SOFT=0, WONK=0)), ("Fraunces-Bold", dict(wght=700, opsz=72, SOFT=0, WONK=0))]),
    ("fraunces", "Fraunces-Italic[SOFT,WONK,opsz,wght].ttf", "Fraunces-Italic.ttf", [("Fraunces-Italic", dict(wght=400, opsz=72, SOFT=0, WONK=0))]),
    ("inter", "Inter[opsz,wght].ttf", "Inter.ttf", [("Inter-Bold", dict(wght=700, opsz=28)), ("Inter-ExtraBold", dict(wght=800, opsz=28))]),
    ("manrope", "Manrope[wght].ttf", "Manrope.ttf", [("Manrope-Bold", dict(wght=700)), ("Manrope-ExtraBold", dict(wght=800))]),
    ("caveat", "Caveat[wght].ttf", "Caveat.ttf", [("Caveat-Bold", dict(wght=700))]),
    ("geistmono", "GeistMono[wght].ttf", "GeistMono.ttf", [("GeistMono-Bold", dict(wght=700))]),
    ("plusjakartasans", "PlusJakartaSans[wght].ttf", "PlusJakartaSans.ttf", [("PlusJakartaSans-ExtraBold", dict(wght=800))]),
]


def download():
    os.makedirs(SRC, exist_ok=True)
    for folder, remote, local, _ in FAMILIES:
        if os.path.exists(os.path.join(SRC, local)): continue
        url = subprocess.run(["gh", "api", f"repos/google/fonts/contents/ofl/{folder}/{remote}", "--jq", ".download_url"], capture_output=True, text=True, check=True).stdout.strip()
        subprocess.run(["curl", "-sSL", "-o", os.path.join(SRC, local), url], check=True)
        lic = os.path.join(SRC, f"OFL-{local.split('.')[0].split('-')[0]}.txt")
        if not os.path.exists(lic):
            u = subprocess.run(["gh", "api", f"repos/google/fonts/contents/ofl/{folder}/OFL.txt", "--jq", ".download_url"], capture_output=True, text=True, check=True).stdout.strip()
            subprocess.run(["curl", "-sSL", "-o", lic, u], check=True)


if __name__ == "__main__":
    if not all(os.path.exists(os.path.join(SRC, f[2])) for f in FAMILIES): download()
    os.makedirs(OUT, exist_ok=True)
    for _f, _r, local, outs in FAMILIES:
        for name, axes in outs:
            vf = TTFont(os.path.join(SRC, local)); st = instancer.instantiateVariableFont(vf, axes, inplace=False)
            st.save(os.path.join(OUT, name + ".ttf")); print("wrote", name + ".ttf")
    for f in sorted(os.listdir(SRC)):
        if f.startswith("OFL-"): shutil.copy(os.path.join(SRC, f), os.path.join(OUT, f))
