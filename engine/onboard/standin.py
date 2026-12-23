"""A drawn landscape that stands in for the creator's own footage and pictures in the photos of the onboarding (board.py, `extras`): nothing filmed, nothing
that belongs to somebody, and plainly not theirs yet."""
import os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def picture(w=1080, h=960, play=False):
    s = 2; W, H = w * s, h * s; y = np.linspace(0, 1, H)[:, None, None]
    sky = np.array([236, 170, 118]) * y + np.array([92, 128, 150]) * (1 - y); im = Image.fromarray(np.broadcast_to(sky, (H, W, 3)).astype(np.uint8).copy()); d = ImageDraw.Draw(im)
    r = 0.105 * W; cx, cy = 0.66 * W, 0.42 * H; d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(252, 226, 178))
    for base, amp, ph, col in ((0.60, 0.085, 0.4, (124, 128, 132)), (0.71, 0.070, 2.1, (82, 98, 100)), (0.84, 0.055, 4.0, (44, 60, 60))):
        xs = np.linspace(0, 1, 160); ys = base + amp * (np.sin(6.2 * xs + ph) * 0.6 + np.sin(13.1 * xs + 2 * ph) * 0.28)
        d.polygon([(0, H)] + [(float(a * W), float(b * H)) for a, b in zip(xs, ys)] + [(W, H)], fill=col)
    if play:
        r = 0.075 * W; cx, cy = W / 2, H * 0.40; veil = Image.new("RGBA", im.size, (0, 0, 0, 0)); v = ImageDraw.Draw(veil); v.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(12, 12, 12, 150))
        t = r * 0.46; v.polygon([(cx - t * 0.7, cy - t), (cx - t * 0.7, cy + t), (cx + t, cy)], fill=(255, 255, 255, 235)); im = Image.alpha_composite(im.convert("RGBA"), veil).convert("RGB")
    return im.resize((w, h), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1, 40))


def files(folder):
    """<folder>/standin.jpg (a picture) and standin.mp4 (B-roll for half a screen, 1.6 s), made once"""
    jpg, mp4 = os.path.join(folder, "standin.jpg"), os.path.join(folder, "standin.mp4")
    if not os.path.exists(jpg): picture(1200, 900).save(jpg, quality=92)
    if not os.path.exists(mp4):
        png = os.path.join(folder, "standin.png"); picture(540, 480, True).save(png)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", png, "-t", "1.6", "-r", "25", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-f", "mp4", mp4 + ".part"], check=True); os.replace(mp4 + ".part", mp4); os.remove(png)
    return jpg, mp4
