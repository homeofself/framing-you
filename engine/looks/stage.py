"""Where a graphic of a look stands: in the room, above the moved-down picture, or (rarely) over the whole frame."""
from dataclasses import dataclass
import config, layout
import timeline as TL
from . import kit

W, H = kit.W, kit.H


@dataclass
class Zone:
    x0: float; y0: float; x1: float; y1: float      # the free box (y1 = the top of the hair when it is above the head)
    mode: str                                       # room | above | full
    hair: float; face_x: float; chin: float; face_h: float; tuck: float = 0.0      # tuck: how far below y1 a drawing may go, behind the hair
    @property
    def w(self): return self.x1 - self.x0
    @property
    def h(self): return self.y1 - self.y0
    @property
    def cx(self): return (self.x0 + self.x1) / 2
    @property
    def cy(self): return (self.y0 + self.y1) / 2


def zone(t0, t1, surface=None, need=330, place="auto", light=False, edge="fade", fade=170, lowest=None, **extra):
    """find or make the room for a graphic of about `need` px high. surface = the backdrop (look_surfaces.py) that opens above when there
    is not enough; None: their own room is continued upwards"""
    M = 60 if config.PORTRAIT else config.S("photos.side_margin", 60)
    if place == "full":
        _bg(t0, t1, "full", surface or "paper", 0, H, light=light, ease=None, **extra)
        return Zone(M, 0.13 * H, W - M, 0.60 * H if config.PORTRAIT else 0.80 * H, "full", H, W / 2, H, 0.4 * H)
    _, hair, _, chin, fx, fh = kit.speaker(t0, t1); up = kit.top()
    if not config.PORTRAIT:                                                         # 16:9: beside the speaker (or above), wherever it is widest
        a = max(layout.areas(t0, t1), key=lambda a: max(0, min(a[3] - a[1], 620)) * max(0, a[4] - a[2]))
        if a[3] - a[1] < 240: a = ("left", M, up, 0.42 * W, 0.8 * H)
        return Zone(a[1], max(up, a[2]), a[3], a[4], "room", hair, fx, chin, fh)
    if TL.bg_at(TL.f(t0 + 0.05)) is not None: return Zone(M, up, W - M, hair, "above", hair, fx, chin, fh, 0.22 * fh)       # a surface is already open
    if place == "room" or (place == "auto" and hair - up >= need): return Zone(M, up, W - M, hair, "room", hair, fx, chin, fh, 0.22 * fh)
    drop = int(max(0, min(up + need + 30 - hair, (lowest or config.S("graphics.lowest_chin", 1470)) - chin)))      # the chin and the words under it stay clear of the app's buttons
    if drop < 40 and surface is None: return Zone(M, up, W - M, hair, "room", hair, fx, chin, fh, 0.3 * fh)
    hair += drop; chin += drop; cut = hair + 0.30 * fh
    if "horizon" in extra: cut = hair + 0.36 * fh + 110
    _bg(t0, t1, "split", surface or "room", drop, int(cut), light=light, edge=edge, fade=fade, ease=0.36, **{k: (v(hair, fx, fh) if callable(v) else v) for k, v in extra.items()})
    return Zone(M, up, W - M, hair, "above", hair, fx, chin, fh, 0.22 * fh)


def _bg(t0, t1, mode, name, dy, cut, **kw):
    w = dict(t0=round(t0, 3), t1=round(t1, 3), mode=mode, bg="look:" + name, dy=dy, cut=cut, note=f"look: {name}" + (" (full screen)" if mode == "full" else ""), **kw)
    TL.WIN.setdefault("bg", []).append(w); print(f"  surface      {t0:6.2f} -> {t1:6.2f}  {name}, {'full screen' if mode == 'full' else f'the picture moves down {dy} px'}")
