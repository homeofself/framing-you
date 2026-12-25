"""The accent words as printed ink: the corners of the letters a little rounder and a worn, grainy surface (style captions.accent_round,
captions.accent_wear). `./ink.py <out.png>` writes the same surface as a mask for a graphic of the creator (mask-image). The same words always look the same."""
import sys, zlib
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont


def wear(w, h, strength=0.6, seed=7, scale=1.0):
    """0..1 per pixel: how much ink is left; strength 0 = a flat colour, 1 = very worn; scale = the size of the grain"""
    r = np.random.default_rng(seed)
    def n(s):
        s = max(0.5, s * scale); g = cv2.GaussianBlur(r.standard_normal((h, w)).astype(np.float32), (0, 0), s); return (g - g.mean()) / (g.std() + 1e-6)
    fine, mid, wide = n(1.0), n(2.6), n(22)
    tone = 1 - strength * np.clip(0.20 + 0.13 * fine + 0.11 * mid, 0, 0.6)                       # uneven ink
    v = 0.62 * fine + 0.62 * mid + 0.48 * wide; u = np.clip((v - (2.0 - 0.75 * strength)) / 0.45, 0, 1); u = u * u * (3 - 2 * u)      # small spots the ink missed
    return np.clip(tone * (1 - 0.9 * u), 0, 1).astype(np.float32)


def word(size, xy, text, font_path, px, colour, round_px=0.0, strength=0.0, grain=None):
    """an RGBA layer of `size` with the word at xy (as ImageDraw.text would draw it); grain = the size of the worn spots (by the letters)"""
    SS = 4; w, h = size; m = Image.new("L", (w * SS, h * SS), 0); f = ImageFont.truetype(font_path, px * SS)
    ImageDraw.Draw(m).text((xy[0] * SS, xy[1] * SS), text, font=f, fill=255, stroke_width=int(round(round_px * SS / 4)), stroke_fill=255)      # a stroke with round joins
    a = np.asarray(m, np.float32) / 255
    if round_px > 0: a = np.clip((cv2.GaussianBlur(a, (0, 0), round_px * SS * 0.6) - 0.5) * 5 + 0.5, 0, 1)                                    # and the inner corners
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
    if strength > 0:
        deep = np.clip(cv2.distanceTransform((a > 0.5).astype(np.uint8), cv2.DIST_L2, 3) / 4.0, 0.35, 1)          # thin strokes keep more of their ink, so the word stays easy to read
        a = a * (1 - (1 - wear(w, h, strength, zlib.crc32(text.encode()) % 9973, grain or px / 170)) * deep)
    out = np.zeros((h, w, 4), np.uint8); out[..., :3] = colour[:3]; out[..., 3] = np.round(a * 255); return Image.fromarray(out, "RGBA")


if __name__ == "__main__":
    a = wear(1080, 520, float(sys.argv[2]) if len(sys.argv) > 2 else 0.6, 7); im = np.full((520, 1080, 4), 255, np.uint8); im[..., 3] = np.round(a * 255); Image.fromarray(im, "RGBA").save(sys.argv[1])
