"""Split layout (user rule: the talking head takes at least the bottom half): rounded camera card 1210x1040 at x -65, y 940,
squircle radius 200, showing the graded footage (x1.32 at x -787, y 494), plus the matted head above the card edge (feathered 40 px),
card and head always use the same source frame and the same offset."""
import numpy as np, cv2

W, H = 1080, 1920
CARD_X, CARD_Y, CARD_W, CARD_H, RAD = -65, 940, 1210, 1040, 200
FEATHER = 40
Y0 = 494          # footage offset used for the matte inputs (src.py split mode)

def squircle_mask(ss=4, n=5.0):
    """anti-aliased superellipse-cornered rect mask in canvas coords (float32 HxW)"""
    Hs, Ws = H * ss, W * ss
    ys, xs = np.mgrid[0:Hs, 0:Ws].astype(np.float32)
    x = (xs + 0.5) / ss; y = (ys + 0.5) / ss
    x0, y0, x1, y1 = CARD_X, CARD_Y, CARD_X + CARD_W, CARD_Y + CARD_H
    inside = (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)
    # corner regions
    cx = np.where(x < x0 + RAD, x0 + RAD, np.where(x > x1 - RAD, x1 - RAD, x))
    cy = np.where(y < y0 + RAD, y0 + RAD, np.where(y > y1 - RAD, y1 - RAD, y))
    dx = np.abs(x - cx) / RAD; dy = np.abs(y - cy) / RAD
    corner = (dx ** n + dy ** n) <= 1.0
    m = (inside & corner).astype(np.float32)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA)

def top_boundary(mask):
    """per column: first row where the card mask reaches 0.5 (card top edge incl. squircle corners)"""
    tb = np.full(W, H, np.float32)
    for xx in range(W):
        col = mask[:, xx]
        idx = np.where(col >= 0.5)[0]
        if len(idx):
            tb[xx] = idx[0]
    return tb

CARD = squircle_mask()
TB = top_boundary(CARD)
_yy = np.arange(H, dtype=np.float32)[:, None]
# head layer weight: 1 at/above the card's top boundary, linear to 0 at FEATHER px inside the card
HEADW = np.clip((TB[None, :] + FEATHER - _yy) / FEATHER, 0, 1).astype(np.float32)

def card_shadow():
    m = CARD
    def sh(off, blur, a):
        s = np.zeros_like(m); s[off:] = m[:H - off]
        k = int(blur * 3) | 1
        return cv2.GaussianBlur(s, (k, k), blur / 2) * a
    a = sh(4, 8, 0.06) + sh(36, 96, 0.115)
    return np.clip(a * (1 - m), 0, 1)
SHADOW = card_shadow()
SHCOL = np.array([24, 20, 14], np.float32) / 255.0

def guided(I, p, r=8, eps=1e-4):
    k = (2 * r + 1, 2 * r + 1)
    mI = cv2.blur(I, k); mp = cv2.blur(p, k)
    cIp = cv2.blur(I * p, k) - mI * mp
    vI = cv2.blur(I * I, k) - mI * mI
    a = cIp / (vI + eps); b = mp - a * mI
    return cv2.blur(a, k) * I + cv2.blur(b, k)

def refine_alpha(alpha, rgb):
    g = (0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]).astype(np.float32)
    a = guided(g, alpha.astype(np.float32), r=6, eps=2e-4)
    return np.clip(a, 0, 1)

def shift(img, dy):
    out = np.zeros_like(img)
    if dy >= 0:
        out[dy:] = img[:H - dy]
    else:
        out[:H + dy] = img[-dy:]
    return out

def compose_split(graphic, footage, alpha):
    """graphic, footage: float32 HxWx3 on the canvas; alpha HxW from the same canvas frame (same source frame)"""
    F = footage
    A = refine_alpha(alpha, footage)
    out = graphic * (1 - SHADOW[..., None]) + SHCOL * SHADOW[..., None]
    out = out * (1 - CARD[..., None]) + F * CARD[..., None]
    ha = (A * HEADW)[..., None]
    out = out * (1 - ha) + F * ha
    return out
