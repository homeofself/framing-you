"""Very close shots: take the background above the head back out of the matte (called by refine_matte.py).

With the face filling the frame, u2net can take what hangs behind the hair (a dark painting) for part of the head, and the
head ellipse reaches the top of the frame, so it survives refine. It comes and goes: in other frames of the same shot
u2net does leave it out. Those frames give a picture of the empty background (the "plate"); matte pixels above the face
that match the plate, and are not part of the head's own shape, are removed. Alpha is only ever lowered.

Which videos: only those with a shot where the matte reaches the top edge above the face while the face box sits well
below that edge (MIN_HEADROOM): hair does not stand that high above a face. In such a video, every shot whose matte
stands higher than hair can (HIGH) is cleaned, with background frames borrowed from the shots around it."""
import os
import subprocess
import cv2
import numpy as np
from scipy.ndimage import binary_fill_holes

MIN_HEADROOM = 0.3      # face box top, in face heights below the frame's top edge
MIN_FRAMES = 3          # frames of the shot that must show it
HIGH = 0.45             # in a very close video, a matte this far above the face box (face heights) is not hair
NEIGHBOURS = 4          # shots around a shot that also lend it background frames (a short shot may show none itself)
ZONE = 0.45             # cleaned above this line, in face heights below the face box top
SAMPLES = 60            # frames of the shot the plate is made from
MATCH = 10              # largest channel difference (0-255) that still counts as "same as the background"
FAINT = 5               # dark hair over a dark picture differs less: the head grows into this much difference ...
GROW = 14               # ... up to this many half-size pixels from its sure shape


def _over_head(alpha_k, box, rows):
    """True when the matte of one frame has something above the head in these rows"""
    x, _, w, _ = box
    cols = alpha_k[rows, max(0, int(x - 0.18 * w)):max(0, int(x + 1.18 * w))]
    return bool(cols.size and (cols.max(0) > 128).sum() >= 20)


def needed(alpha, boxes):
    """True when the refined matte of a shot reaches the top edge although the head cannot."""
    return sum(b[1] > MIN_HEADROOM * b[3] and _over_head(alpha[k], b, slice(0, 4)) for k, b in enumerate(boxes)) >= MIN_FRAMES


def too_high(alpha, boxes):
    """True when the matte of a shot stands higher above the face than hair can"""
    hits = sum(_over_head(alpha[k], b, slice(0, max(0, int(b[1] - HIGH * b[3])))) for k, b in enumerate(boxes))
    return hits >= min(MIN_FRAMES, len(boxes))


def _stream(path, vf, pix, shape):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", vf, "-f", "rawvideo", "-pix_fmt", pix, "-"], stdout=subprocess.PIPE)
    size = int(np.prod(shape))
    while True:
        b = p.stdout.read(size)
        if len(b) < size: break
        yield np.frombuffer(b, np.uint8).reshape(shape)
    p.wait()


def _frames(rid, W, H):
    """(colour, u2net's own alpha) of every frame of the shot, at half size"""
    scale = f"scale={W}:{H}:flags=area"
    return zip(_stream(f"matte/{rid}_in.mov", scale, "bgr24", (H, W, 3)),
               _stream(f"matte/{rid}_alpha.mov", f"alphaextract,format=gray,{scale}", "gray", (H, W)))


def _ell(n):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))


class _Plate:
    """The empty background of a shot in the coordinates of one reference frame. The camera may be hand held: frames are
    lined up by a homography fitted to background features above `limit` (the whole frame, or only the upper part where
    the cleaning happens: each fits better in different places)."""

    def __init__(self, orb, samples, limit, reference):
        self.orb, self.limit = orb, limit
        H, W = samples[0][1].shape
        self.last = np.eye(3)                       # a frame that matches nothing keeps the alignment of the one before
        pad = W // 4
        self.shift = np.array([[1, 0, pad], [0, 1, pad], [0, 0, 1.0]])
        size = (W + 2 * pad, H + 2 * pad)
        self.ref = self._features(*reference)
        warped, masks = [], []
        for rgb, raw in samples:
            m = self._match(rgb, raw)
            if m is None: continue
            warped.append(cv2.warpPerspective(rgb, self.shift @ m, size))
            masks.append(cv2.warpPerspective(self._empty(raw), self.shift @ m, size, flags=cv2.INTER_NEAREST))
        self.picture = np.zeros((size[1], size[0], 3), np.uint8)
        self.known = np.zeros((size[1], size[0]), np.uint8)
        if not warped: return
        warped, masks = np.stack(warped), np.stack(masks)
        self.known = (masks.sum(0) >= min(2, len(warped))).astype(np.uint8)
        for y in range(0, size[1], 64):             # in strips: the median of all samples at once needs gigabytes
            v = np.ma.masked_array(warped[:, y:y + 64], np.repeat(masks[:, y:y + 64, :, None] == 0, 3, 3))
            self.picture[y:y + 64] = np.ma.median(v, 0).filled(0)

    @staticmethod
    def _empty(raw):
        """pixels well away from anything u2net took for the speaker"""
        return (cv2.dilate((raw > 12).astype(np.uint8), np.ones((15, 15), np.uint8)) == 0).astype(np.uint8)

    def _features(self, rgb, raw):
        mask = self._empty(raw) * 255; mask[self.limit:] = 0
        return self.orb.detectAndCompute(cv2.cvtColor(rgb, cv2.COLOR_BGR2GRAY), mask)

    def _match(self, rgb, raw):
        """homography frame -> reference, or None"""
        (ka, da), (kb, db) = self._features(rgb, raw), self.ref
        if da is None or db is None: return None
        pairs = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(da, db)
        if len(pairs) < 20: return None
        m, inliers = cv2.findHomography(np.float32([ka[p.queryIdx].pt for p in pairs]),
                                        np.float32([kb[p.trainIdx].pt for p in pairs]), cv2.RANSAC, 2.0)
        return m if m is not None and inliers.sum() >= 20 else None

    def seen_from(self, rgb, raw):
        """(background picture, where it is known) as this frame sees it, or None"""
        m = self._match(rgb, raw)
        if m is None: m = self.last
        if m is None or not self.known.any(): return None
        self.last = m
        size = (raw.shape[1], raw.shape[0]); flags = cv2.WARP_INVERSE_MAP
        return (cv2.warpPerspective(self.picture, self.shift @ m, size, flags=flags | cv2.INTER_LINEAR),
                cv2.warpPerspective(self.known, self.shift @ m, size, flags=flags | cv2.INTER_NEAREST) > 0)


def _difference(frame, raw, plates):
    """per pixel, how far the frame is from the background (255 where no plate knows it); None when no plate fits it"""
    H, W = raw.shape
    sharp, frame = frame, cv2.GaussianBlur(frame, (0, 0), 1.2)
    best = np.full((H, W), 255, np.uint8); fitted = False
    for plate in plates:
        seen = plate.seen_from(sharp, raw)                      # lined up on the sharp frame: a soft one has too few features
        if seen is None: continue
        bg, known = seen; fitted = True
        bg = cv2.GaussianBlur(bg, (0, 0), 1.2)
        ref = (raw < 12) & known                    # the camera's exposure drifts: match brightness on what is surely background
        if ref.sum() > 500:
            gain = np.median(frame[ref] / np.maximum(bg[ref], 4.0), 0)
            bg = np.clip(bg * gain, 0, 255).astype(np.uint8)
        around = cv2.copyMakeBorder(bg, 2, 2, 2, 2, cv2.BORDER_REPLICATE)
        for dy in range(5):                         # up to 2 px of misalignment (4 px at full size)
            for dx in range(5):
                b, g, r = cv2.split(cv2.absdiff(frame, around[dy:dy + H, dx:dx + W]))
                d = cv2.max(cv2.max(b, g), r); d[~known] = 255
                best = cv2.min(best, d)
    return cv2.medianBlur(best, 5) if fitted else None


def _head(frame, matte, diff, zone, box):
    """the speaker's shape (half size, 0/1): the matte without what matches the background"""
    x, y, w, h = box
    fg = ((matte > 100) & ~((diff < MATCH) & zone)).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, _ell(7))
    ycc = cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb)
    Y, Cr, Cb = ycc[..., 0], ycc[..., 1], ycc[..., 2]
    skin = ((Cr > 135) & (Cr < 180) & (Cb > 80) & (Cb < 130) & (Y > 50)).astype(np.uint8)
    skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, _ell(7)) & fg
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg, connectivity=4)
    face = lab[max(0, int(y + 0.3 * h)):max(0, int(y + 0.8 * h)), max(0, int(x + 0.25 * w)):max(0, int(x + 0.75 * w))]
    count = np.bincount(face.ravel(), minlength=n); count[0] = 0
    if not count.any(): return None
    solid = np.bincount(lab[cv2.morphologyEx(fg, cv2.MORPH_OPEN, _ell(17)) > 0], minlength=n)    # a hand has some thickness
    hands = [i for i in range(1, n) if solid[i] and st[i, cv2.CC_STAT_AREA] > 500 and skin[lab == i].mean() > 0.4]
    head = np.isin(lab, [int(count.argmax()), *hands]).astype(np.uint8)
    head = cv2.morphologyEx(head, cv2.MORPH_CLOSE, _ell(9))
    head = binary_fill_holes(head).astype(np.uint8)          # dark hair over a dark background matches it, inside the head
    faint = ((matte > 100) & (diff >= FAINT)).astype(np.uint8)
    step = np.ones((3, 3), np.uint8)
    for _ in range(GROW):
        head |= cv2.dilate(head, step) & faint
    head = cv2.morphologyEx(head, cv2.MORPH_CLOSE, _ell(9))
    head = (cv2.GaussianBlur(head.astype(np.float32), (0, 0), 2.5) > 0.5).astype(np.uint8)
    head = cv2.morphologyEx(head, cv2.MORPH_OPEN, _ell(21))         # slivers where a picture edge meets the hair
    n, lab, st, _ = cv2.connectedComponentsWithStats(head, connectivity=8)
    return np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 1500]).astype(np.uint8)    # no loose specks


def _sample(rid, half, n, count):
    """`count` or so (colour, raw alpha) pairs spread over a shot of n frames"""
    step = max(1, n // count)
    return [(rgb.copy(), raw.copy()) for k, (rgb, raw) in enumerate(_frames(rid, *half)) if k % step == 0]


def clean(rid, alpha, boxes, others=()):
    """Clean the refined matte `alpha` (frames x H x W, changed in place) of one shot; `others`: (shot id, frames) of the
    shots that lend background frames. Returns the frames changed."""
    n, H, W = alpha.shape
    half = (W // 2, H // 2)
    own = _sample(rid, half, n, SAMPLES)
    samples = own + [s for other, m in others for s in _sample(other, half, m, SAMPLES // NEIGHBOURS)]
    orb = cv2.ORB_create(3000, fastThreshold=5)
    upper = int(np.median(boxes[:, 1] + ZONE * boxes[:, 3])) // 2
    plates = [_Plate(orb, samples, half[1], own[len(own) // 2]), _Plate(orb, samples, upper, own[len(own) // 2])]
    changed = 0
    for k, (rgb, raw) in enumerate(_frames(rid, *half)):
        x, y, w, h = boxes[k]
        limit = y + ZONE * h
        matte = cv2.resize(alpha[k], half, interpolation=cv2.INTER_AREA)
        zone = np.arange(half[1])[:, None] < limit / 2
        diff = _difference(rgb, raw, plates)
        head = None if diff is None else _head(rgb, matte, diff, zone, boxes[k] / 2)
        if head is None: continue                       # nothing to compare with, or no face: the frame stays as it was
        keep = cv2.GaussianBlur(cv2.dilate(head, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.5)
        keep = cv2.resize(keep, (W, H), interpolation=cv2.INTER_LINEAR)
        below = np.clip((np.arange(H, dtype=np.float32)[:, None] - (limit - 40)) / 40.0, 0, 1)
        new = np.clip(alpha[k] * np.maximum(keep, below) + 0.5, 0, 255).astype(np.uint8)
        changed += bool((np.abs(new.astype(np.int16) - alpha[k]) > 128).any())
        alpha[k] = new
    return changed


def run(refined, shots, boxes, on=True):
    """After refine: `refined` = the shots just refined, `shots` = all shot ids in timeline order, `boxes` = smoothed face
    boxes per shot. Cleans the refined shots that need it, if this is a very close video."""
    if not on or not refined: return
    have = {r: np.load(f"matte/{r}_alpha.npy", mmap_mode="r+") for r in shots if os.path.exists(f"matte/{r}_alpha.npy")}
    mark = "matte/very_close.txt"                   # remembered: a cleaned shot no longer shows why it was cleaned
    close = os.path.exists(mark) or any(needed(a, boxes[r][:len(a)]) for r, a in have.items())
    if not close: return
    open(mark, "w").write("this video is filmed very close: cutouts are checked against the background\n")
    for rid in refined:
        alpha = have[rid]
        if not too_high(alpha, boxes[rid][:len(alpha)]): continue
        i = shots.index(rid)
        near = sorted((r for r in shots if r != rid and os.path.exists(f"matte/{r}_in.mov")
                       and os.path.exists(f"matte/{r}_alpha.mov")), key=lambda r: abs(shots.index(r) - i))[:NEIGHBOURS]
        print(rid, "very close shot: checking the cutout against the background", flush=True)
        count = clean(rid, alpha, boxes[rid], [(r, len(boxes[r])) for r in near])
        alpha.flush()
        print(rid, count, "frames cleaned", flush=True)
