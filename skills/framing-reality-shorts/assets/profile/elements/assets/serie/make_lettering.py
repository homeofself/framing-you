"""The lettering of the series card (card_serie.html): „părțile” in a round hand, its p running on as a long tail through the heavy BUNE.
The words are the same in every episode, so they are drawn once:  .venv/bin/python profiles/me/elements/assets/serie/make_lettering.py
Fonts: Snell Roundhand Black (macOS) and Bowlby One SC (open licence). Writes two masks with a printed-ink surface, the page gives them their colour: partile_bune_1.png
(before the tail is written) and partile_bune_2.png (with it)."""
import os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))); sys.path.insert(0, os.path.join(ROOT, "engine"))
W, H, K = 1080, 700, 3                       # the drawing, and how much larger it is made
SCRIPT, BLOCK = ("/System/Library/Fonts/Supplemental/SnellRoundhand.ttc", 2), (os.path.expanduser("~/Library/Fonts/BowlbyOneSC-Regular.ttf"), 0)


def text(font, s, px, x, base):
    """a word with its left edge at x and its baseline at `base` -> mask 0..1 at K times the size"""
    f = ImageFont.truetype(font[0], int(px * K), index=font[1]); im = Image.new("L", (W * K, H * K)); ImageDraw.Draw(im).text((x * K, base * K), s, font=f, fill=255, anchor="ls"); return np.asarray(im, np.float32) / 255


def stroke(points, thin, thick, taper=(0.0, 0.25), slant=52):
    """a pen stroke through the points (smooth curve), broad where it runs along the slant of the letters, thin across it"""
    p = np.array(points, np.float64); q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); c = []
    for i in range(1, len(q) - 2):                                              # Catmull-Rom, centripetal enough for a tail
        u = np.linspace(0, 1, 160, endpoint=False)[:, None]; a, b, d, e = q[i - 1], q[i], q[i + 1], q[i + 2]
        c.append(0.5 * (2 * b + (d - a) * u + (2 * a - 5 * b + 4 * d - e) * u ** 2 + (3 * b - a - 3 * d + e) * u ** 3))
    c = np.concatenate(c); g = np.gradient(c, axis=0); ang = np.degrees(np.arctan2(-g[:, 1], g[:, 0])); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))]); s /= s[-1]
    w = thin + (thick - thin) * np.abs(np.cos(np.radians(ang - slant))) ** 1.6; w = np.convolve(np.pad(w, 40, "edge"), np.ones(81) / 81, "valid")
    if taper[0]: w = w * np.clip(s / taper[0], 0.12, 1)
    w = w * np.clip((1 - s) / taper[1], 0.10, 1) ** 0.7
    m = np.zeros((H * K, W * K), np.uint8)
    for (x, y), r in zip(c, w * K / 2): cv2.circle(m, (int(round(x * K * 16)), int(round(y * K * 16))), int(round(r * 16)), 255, -1, cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255


grow = lambda m, r: np.clip((cv2.GaussianBlur(m, (0, 0), r * K * 0.62) - 0.16) * 6, 0, 1) if r else m
def main(with_tail):
    script = grow(text(SCRIPT, "părtile", 276, 157, 300), 1.4)                                                    # the comma of the ț is drawn below: small, close to its letter
    tail = stroke([(136, 330), (118, 360), (92, 404), (74, 446), (96, 474), (168, 468), (300, 436), (450, 424), (610, 446), (760, 478), (890, 474), (984, 424), (1008, 372), (990, 350), (972, 368)], 7, 33, (0, 0.13), 59)
    comma = stroke([(604, 315), (603, 320), (597, 332), (584, 342)], 5, 20, (0, 0.75), 80)
    # before it is written the p ends in a point: the first bit of the tail stays
    first = tail * np.clip((432 * K - np.arange(H * K, dtype=np.float32)[:, None]) / (40 * K), 0, 1) * (np.arange(W * K) < 170 * K)
    script = np.maximum.reduce([script, tail if with_tail else first, comma]); block = text(BLOCK, "BUNE", 292, 90, 572)
    gap = np.clip((cv2.GaussianBlur(script, (0, 0), 6.0 * K * 0.62) - 0.10) * 8, 0, 1); m = np.maximum(script, block * (1 - gap))
    m = np.clip((cv2.GaussianBlur(m, (0, 0), 1.7 * K) - 0.5) * 5 + 0.5, 0, 1)                                   # corners about 1 pt rounder, as on all their yellow words
    m = cv2.resize(m, (W * 2, H * 2), interpolation=cv2.INTER_AREA)
    import ink; worn = 1 - (1 - ink.wear(W * 2, H * 2, 0.6, 11, 2.0)) * 0.75; a = (np.clip(m * worn, 0, 1) * 255).round().astype(np.uint8)
    Image.merge("LA", (Image.new("L", (W * 2, H * 2), 255), Image.fromarray(a))).save(os.path.join(HERE, f"partile_bune_{1 + with_tail}.png")); return a


if __name__ == "__main__":
    for t in (False, True): a = main(t); print(f"partile_bune_{1 + t}.png", [int(v) for v in (np.where(a.max(0) > 60)[0][[0, -1]] / 2).tolist() + (np.where(a.max(1) > 60)[0][[0, -1]] / 2).tolist()])
