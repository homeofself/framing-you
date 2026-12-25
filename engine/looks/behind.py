"""Three graphics that stand behind them, in their room: a tall title with a small line above it, a number beside the head, and one word that
passes by. In the creator's own colour and fonts, with any look, and only for who chose them (style graphics.extras: tall_title, side_number,
passing_word). Nothing bounces and nothing blurs: each comes in once, then it stands (or drifts), then it is gone."""
import numpy as np
import config, ink, layout
import timeline as TL
from . import depth, kit, stage
from .kit import K, W, H

OUT = 0.35                      # how long they take to go


def colour():
    """their accent colour when it can be told from their room, else the ink that can"""
    a = kit.accent(); i = kit.room_ink(); room = kit._ink[0]; strong = room < 0.45 and max(a) >= 180 and max(a) - min(a) >= 110      # a full red or blue can be read in a dark room
    return a if strong or abs(kit.lum(a) - room) >= 0.15 else i


def _printed(text, size, fill):
    """heavy letters as printed ink: round corners, a little worn (ink.py) -> (sprite, from its middle down to the baseline)"""
    size = int(size); f = kit.font("display", size); pad = 16; a, d = f.getmetrics()
    im = ink.word((int(f.getlength(text)) + 2 * pad, a + d + 2 * pad), (pad, pad), text, kit._path("display"), size, fill, 1.7 * size / 230, float(config.S("captions.accent_wear", 0) or 0.6), 1.0)
    return kit.shadow(im, 11, 0.4, 4), (a - d) / 2


def _soft(text, size):
    """their own accent letters, in the ink of the room -> (sprite, from its middle down to the baseline)"""
    f = kit.font("accent", size); a, d = f.getmetrics(); return kit.shadow(kit.text(text, "accent", size, kit.room_ink()), 11, 0.35, 4), (a - d) / 2


def _caps(kind, size):
    """how high the capitals are"""
    b = kit.font(kind, size).getbbox("H"); return b[3] - b[1]


def _gone(t, t1): return 1 - kit.clamp((t - t1 + OUT) / OUT) ** 2


def tall(t0, t1, text, lead="", place="auto"):
    """the lead-in, small; then heavy printed letters that rise from behind them and stay there"""
    text, lead = str(text).upper().strip(), str(lead).strip(); f1, s1 = kit.fit("accent", lead or "x", 0.8 * W, depth.LEAD * K, 44); over = int(depth.gap(lead, s1) + s1) if lead else 0
    if place == "auto" and config.PORTRAIT and kit.head_room(t0, t1) - over >= 95: place = "room"      # large enough as it is: the picture stays where it is
    if config.PORTRAIT: ls, s, cap, line, base, z = depth._lay(t0, t1, text, place, 300, above=over, least=120); x = W / 2
    else:                                                                    # 16:9: beside them, where the room is widest
        z = stage.zone(t0, t1, None, 330, place); ls, s = kit.block("display", text, 0.94 * z.w, 260, 3); n = len(ls); x = z.cx
        lf = kit.leading("display", ls)
        s = min(s, 0.9 * (z.h - over) / (0.86 + lf * (n - 1))); cap, line = 0.86 * s, lf * s; base = z.cy + (over + cap + (n - 1) * line) / 2
    s = int(s); n = len(ls); spr = [_printed(l, s, colour()) for l in ls]; ys = [base - (n - 1 - i) * line for i in range(n)]; wide = max(kit.font("display", s).getlength(l) for l in ls)
    y1 = ys[0] - _caps("display", s) - kit.hat("display", s, ls[0]) - depth.gap(lead, s1); top_ = _soft(lead, s1) if lead else None
    def draw(c, t):
        o = _gone(t, t1)
        if top_: c.put(top_[0], x, y1 - top_[1], 0, 1, o * kit.ease((t - t0) / 0.4))
        for i, (im, b) in enumerate(spr): e = kit.ease((t - t0 - 0.12 - 0.08 * i) / 0.7); c.put(im, x, ys[i] - b + (1 - e) * 200 * K, 0, 1, o * e)
    say = [(" ".join(ls), s, t0 + 0.8, (x - wide / 2, ys[0] - cap, x + wide / 2, base))]
    if lead: say.insert(0, (lead, s1, t0 + 0.4, (x - f1.getlength(lead) / 2, y1 - s1 * 0.8, x + f1.getlength(lead) / 2, y1)))
    return kit.act(t0, t1, draw, name="tall title", words=say)


def _sides(t0, t1, margin):
    """9:16: the room on each side of the head, from the edge of the frame -> {left: px, right: px}"""
    fb = np.array([layout.face_at(k)[:4] for k in range(TL.f(t0), max(TL.f(t0) + 1, min(TL.N, TL.f(t1))), 3)], np.float32); w = float(np.median(fb[:, 2]))
    return {"left": float(np.percentile(fb[:, 0], 10)) - 0.12 * w - 24 - margin, "right": W - margin - float(np.percentile(fb[:, 0] + fb[:, 2], 90)) - 0.12 * w - 24}


def beside(t0, t1, num, label="", side="auto"):
    """a large number beside the head, under a small word and one thin line: an episode, a step, a point. Only a number they say.
    side = left | right | auto (where there is more room)"""
    num, label = str(num).strip(), str(label).strip(); M = 90
    if config.PORTRAIT:
        free = _sides(t0, t1, M); side = side if side in free else max(free, key=free.get); room, most = free[side], 330
    else: z = stage.zone(t0, t1, None, 330, "room"); room, most = z.w, 380; side = "left" if z.cx < z.face_x else "right"
    f, s = kit.fit("display", num, max(40, room), most)
    if s < 120 or room < 120:
        print(f"  LOOK CHECK: side number at {t0:.1f} s: no room beside the head for {num!r}: it rises behind it instead, like L.tall"); return tall(t0, t1, num, label)
    f1, s1 = kit.fit("accent", label or "x", room, 92 * K, 44); cap = _caps("display", s); wl = f1.getlength(label) if label else 0; wn = f.getlength(num); bw = max(wl, wn)
    up = 1.22 * s1 if label else 0; high = up + 34 + cap
    if config.PORTRAIT: _, hair, _, chin, _, _ = kit.speaker(t0, t1); x = M if side == "left" else W - M - bw; y = max(kit.top(), min(hair - 0.5 * high, chin - high))
    else: x = z.cx - bw / 2; y = max(z.y0, z.cy - high / 2)
    fill = colour(); (im, b), sg = _printed(num, s, fill), 1 if side == "left" else -1; small = _soft(label, s1) if label else None; yl, yr, yn = y + 0.86 * s1, y + up + 6, y + high; rw = max(wl, min(wn, 160))
    def draw(c, t):
        o = _gone(t, t1); u = kit.ease((t - t0) / 0.45); e = kit.ease((t - t0 - 0.3) / 0.7); r = kit.smooth((t - t0 - 0.15) / 0.55)
        if small: c.put(small[0], x + wl / 2 - 30 * (1 - u), yl - small[1], 0, 1, o * u)
        if r > 0.01: q, qx, qy = kit.vector((x - 8, yr - 10, x + rw + 8, yr + 10), lambda m, P: kit.path(m, P, [(x, yr), (x + rw, yr)], r, 5), fill); c.put(q, qx, qy, 0, 1, o)
        c.put(im, x + wn / 2 + sg * 140 * K * (1 - e), yn - b, 0, 1, o * e)          # out from behind them, to its place
    say = ([(label, s1, t0 + 0.45, (x, y, x + wl, yl))] if label else []) + [(num, s, t0 + 1.0, (x, yn - cap, x + wn, yn))]
    return kit.act(t0, t1, draw, name="side number", words=say)


def passing(t0, t1, text, side="right", place="auto"):
    """one word, large, in their own accent letters: it glides in from a side, drifts slowly behind them and leaves the way it was going"""
    text = str(text).strip(); f, s = kit.fit("accent", text, (0.79 if config.PORTRAIT else 0.5) * W, 320); over = depth.OVER; cap = _caps("accent", s)
    if place == "auto" and kit.head_room(t0, t1) >= 0.7 * (1 - over) * cap: place = "room"
    z = stage.zone(t0, t1, None, int((1 - over) * cap + 30), place)
    if not config.PORTRAIT: z = stage.Zone(0, kit.top(), W, max(z.hair, kit.top() + 60), "room", z.hair, z.face_x, z.chin, z.face_h)
    if (1 - over) * cap > z.hair - z.y0: s = int(max(40, s * (z.hair - z.y0) / ((1 - over) * cap))); f = kit.font("accent", s); cap = _caps("accent", s)
    w = f.getlength(text); base = max(z.y0 + cap, z.hair + over * cap); x = W / 2 if config.PORTRAIT else min(W - 60 - w / 2, max(60 + w / 2, z.face_x)); drift = min(90.0, 22.0 * max(0.0, t1 - t0 - 1.2))      # px while it stands: slow, and never out of the frame
    if not config.PORTRAIT and cap < 110:                                      # 16:9 with the head near the top: beside them instead, in from that edge (when the word is larger there)
        zb = stage.zone(t0, t1, None, 330, "room"); fb, sb = kit.fit("accent", text, zb.w - 60, 320)
        if sb > s: s, w, cap, drift = sb, fb.getlength(text), _caps("accent", sb), min(40.0, drift); x = zb.cx; base = zb.cy + cap / 2; side = "left" if zb.cx < z.face_x else "right"
    im, b = _soft(text, s); sg = 1 if side == "right" else -1
    def draw(c, t):
        e = kit.ease((t - t0) / 0.8); d = kit.clamp((t - t0 - 0.8) / max(0.1, t1 - t0 - 1.2)); q = kit.clamp((t - t1 + 0.4) / 0.4) ** 2
        c.put(im, x + sg * (590 * (1 - e) + drift * (0.5 - d) - 196 * q), base - b, 0, 1, e * (1 - q))
    return kit.act(t0, t1, draw, name="passing word", words=[(text, s, t0 + 0.8, (x - w / 2 - drift / 2, base - cap, x + w / 2 + drift / 2, base))])
