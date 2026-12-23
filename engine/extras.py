"""Extra visuals (4 Nov) on top of the copilotul way of working.
- browser(): the Framing You landing-page screen recording, scrolling inside a browser window above his head while he talks
  about the offer (the lower part may pass behind his head; his cutout stays in front).
- round_clip(): the time-clock video cut out as a circle (its black background removed), above his head.
- phone(): the closing call to action: a phone mockup left of his head; the comment "Băi, sunt interesat!" is typed and
  posted, then the private conversation opens and Cristi answers. Everything is added to shots_lib.POPS (one pop at its start)."""
import os, subprocess, io, math, zlib, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import timeline as TL
import layout
import shots_lib as S
import config
import legible
FD = config.font_dir()
UI = config.LANG["ui"]          # interface words of the phone mockup, in the video's language
_f = {}
def font(sz, w="Regular"):
    if (sz, w) not in _f: _f[(sz, w)] = ImageFont.truetype(FD + config.S("fonts.ui").format(weight=w), sz)
    return _f[(sz, w)]
def ease(x): x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3
def back(x):
    x = min(1.0, max(0.0, x)); c = 1.6; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def _decode(fn, w, h, t_len, speed=1.0, start=0.0, vf_extra=""):
    """decode a clip to w x h RGB frames at 25 fps into a memmap (keeps RAM low)"""
    os.makedirs("assets", exist_ok=True)          # decode cache inside work/
    cache = f"assets/{os.path.basename(fn)}_{w}x{h}_{speed:.3f}_{start:.2f}_{zlib.crc32(vf_extra.encode()) % 10**6}.rgb"
    if not os.path.exists(cache):
        vf = f"setpts=PTS/{speed},fps=25{vf_extra},scale={w}:{h},format=rgb24"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-i", S.A + fn, "-t", str((t_len + 0.3) * speed), "-vf", vf, "-f", "rawvideo", cache], check=True)
    return np.memmap(cache, np.uint8, "r").reshape(-1, h, w, 3)

# ---- browser window with the screen recording ---------------------------------------------------------------------------
def browser(t0, t1, fn, name, w=900, top=118, url=config.S("ui.browser_url"), note=None, start=4.5):
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", S.A + fn], capture_output=True, text=True).stdout) - start
    if not config.PORTRAIT: w = int(layout.place(t0, t1, w, round(w * 9 / 16) + 42, max_w=w, max_h=config.H)[2]) // 2 * 2   # 16:9: biggest free area
    speed = max(0.75, dur / (t1 - t0))     # the scroll fits the time he talks about the offer; user 4 Nov: skip the jerky first ~4.5 s
    bar = 42; R = 18; ch = round(w * 9 / 16 / 2) * 2; crop = ""     # user 4 Nov: the size was right; his cutout passes in front
    fr = _decode(fn, w, ch, t1 - t0, speed, start, crop)
    chrome = Image.new("RGBA", (w, ch + bar), (0, 0, 0, 0)); d = ImageDraw.Draw(chrome)
    d.rounded_rectangle((0, 0, w - 1, ch + bar - 1), R, fill=(36, 36, 38, 255))
    for i, c in enumerate([(214, 98, 88), (214, 170, 72), (98, 178, 96)]): d.ellipse((18 + i * 22, 15, 30 + i * 22, 27), fill=c + (255,))
    pw = 380; d.rounded_rectangle((w / 2 - pw / 2, 9, w / 2 + pw / 2, 33), 9, fill=(58, 58, 62, 255))
    d.text((w / 2, 21), url, font=font(15, "Medium"), fill=(200, 200, 204, 255), anchor="mm")
    mask = Image.new("L", (w, ch + bar), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, ch + bar - 1), R, fill=255)
    x0 = 540 - w // 2
    if not config.PORTRAIT: x0, top = layout.centre_in(t0, t1, w, ch + bar, max_w=w, max_h=config.H)
    def items(k):
        i = min(len(fr) - 1, int((k / TL.FPS - t0) * 25)); im = chrome.copy(); im.paste(Image.fromarray(np.asarray(fr[i])), (0, bar))
        im.putalpha(mask); ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, ch + bar - 1), R, outline=(255, 255, 255, 60), width=2)
        c, pad = S.with_shadow(im); return [(c, x0 - pad, top - pad)]
    S.POPS.append((t0, t1, items)); S.SOUNDS.append(dict(t=t0, type="pop", note=note or name))
    S.CARDS.append(dict(name=name, t0=t0, t1=t1, x0=x0, x1=x0 + w, top=top, bottom=top + ch + bar, text_bottom=top + ch + bar, behind=True))
    print(f"  {name:8s} {t0:6.2f} -> {t1:6.2f}  browser {w}x{ch + bar} at y {top}, recording x{speed:.2f}")

# ---- a round cut-out clip (the clock) -----------------------------------------------------------------------------------
def round_clip(t0, t1, fn, name, size=300, cx=540, top=128, start=0.0, speed=1.0, note=None):
    if not config.PORTRAIT: x_, top = layout.centre_in(t0, t1, size, size, max_w=size, max_h=size); cx = x_ + size // 2
    one = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-i", S.A + fn, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, check=True).stdout
    g = np.asarray(Image.open(io.BytesIO(one)).convert("L")); ys, xs = np.where(g > 60)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); c = ((x0 + x1) / 2, (y0 + y1) / 2); r = max(x1 - x0, y1 - y0) / 2 + 2
    crop = f",crop={int(2 * r)}:{int(2 * r)}:{int(c[0] - r)}:{int(c[1] - r)}"
    fr = _decode(fn, size, size, t1 - t0, speed, start, crop)
    m = Image.new("L", (size * 4, size * 4), 0); ImageDraw.Draw(m).ellipse((2, 2, size * 4 - 3, size * 4 - 3), fill=255); m = m.resize((size, size), Image.LANCZOS)
    def items(k):
        i = min(len(fr) - 1, int((k / TL.FPS - t0) * 25)); im = Image.fromarray(np.asarray(fr[i])).convert("RGBA"); im.putalpha(m)
        s = 0.86 + 0.14 * back((k / TL.FPS - t0) / 0.3); e = im.resize((int(size * s), int(size * s)), Image.LANCZOS)
        c_, pad = S.with_shadow(e, blur=16, op=0.6); return [(c_, cx - e.width // 2 - pad, top + (size - e.height) // 2 - pad)]
    S.POPS.append((t0, t1, items)); S.SOUNDS.append(dict(t=t0, type="pop", note=note or name))
    S.CARDS.append(dict(name=name, t0=t0, t1=t1, x0=cx - size // 2, x1=cx + size // 2, top=top, bottom=top + size, text_bottom=top + size, behind=False))
    print(f"  {name:8s} {t0:6.2f} -> {t1:6.2f}  round clip {size}px at y {top}")

# ---- the phone: comment, then the private conversation --------------------------------------------------------------------
SS = 2
PW, PH = 310, 640              # phone size on screen (px)
BLUE = config.col("ui.dm_bubble")   # the viewer's bubble (baseline: a calm violet-blue, no intense colours)
def _avatar_img(face, size):
    im = face.resize((size, size), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (size * 4, size * 4), 0); ImageDraw.Draw(m).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255); im.putalpha(m.resize((size, size), Image.LANCZOS)); return im
def _avatar(src_frame, size):
    """his face from the source footage as a round avatar"""
    im = src_frame.crop((330, 380, 750, 800)).resize((size, size), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (size * 4, size * 4), 0); ImageDraw.Draw(m).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255); im.putalpha(m.resize((size, size), Image.LANCZOS)); return im
def _wrap(txt, f, maxw):
    out, cur = [], ""
    for w in txt.split(" "):
        nx = (cur + " " + w).strip()
        if f.getlength(nx) <= maxw or not cur: cur = nx
        else: out.append(cur); cur = w
    return out + [cur]
def phone(t0, t1, script, name="telefon", x0=48, top=316, note=None):
    """script: dict(type=(t_start, t_end, text), send=t, dm=t, replies=[(t, text)], dots=t)"""
    if not config.PORTRAIT: x0, top = layout.centre_in(t0, t1, PW, PH, max_w=PW, max_h=PH)
    W2, H2 = PW * SS, PH * SS; bez = 11 * SS; Rr = 46 * SS; sw, sh = W2 - 2 * bez, H2 - 2 * bez
    import cv2
    from src import SRC
    cap = cv2.VideoCapture(SRC); cap.set(cv2.CAP_PROP_POS_MSEC, (t0 + 0.5) * 1000); ok, bgr = cap.read(); cap.release()
    src = Image.fromarray(bgr[..., ::-1])
    if not config.PORTRAIT:                      # 16:9: the avatar from the face box, the blurred reel from a 9:16 crop around the face
        fb = layout.face_at(TL.f(t0 + 0.5)); fcx, fcy, fs = fb[0] + fb[2] / 2, fb[1] + fb[3] / 2, fb[3] * 0.9
        av_src = src.crop((int(fcx - fs), int(fcy - fs), int(fcx + fs), int(fcy + fs))).resize((420, 420), Image.LANCZOS)
        cw = int(src.height * 9 / 16); cx0 = int(min(max(fcx - cw / 2, 0), src.width - cw))
        src = src.crop((cx0, 0, cx0 + cw, src.height)).resize((1080, 1920), Image.LANCZOS)
        av, av_s = _avatar_img(av_src, 40 * SS), _avatar_img(av_src, 30 * SS)
    else:
        av = _avatar(src, 40 * SS); av_s = _avatar(src, 30 * SS)
    Z = 1.4; swv, shv = int(sw / Z), int(sh / Z)          # the UI is laid out on a smaller screen and scaled up: big, readable type
    reel = src.resize((swv, int(swv * 1920 / 1080)), Image.LANCZOS).crop((0, 0, swv, int(shv * 0.42))).filter(ImageFilter.GaussianBlur(2)).point(lambda v: int(v * 0.55))
    F = lambda s, w="Regular": font(int(s * SS), w)
    def screen_comments(t):
        im = Image.new("RGB", (swv, shv), (0, 0, 0)); im.paste(reel, (0, 0)); d = ImageDraw.Draw(im, "RGBA")
        y0 = int(shv * 0.36); d.rounded_rectangle((0, y0, swv, shv + 40), 22 * SS, fill=(28, 28, 30))
        d.rounded_rectangle((swv / 2 - 18 * SS, y0 + 8 * SS, swv / 2 + 18 * SS, y0 + 12 * SS), 3 * SS, fill=(90, 90, 94))
        d.text((swv / 2, y0 + 30 * SS), UI["comments"], font=F(15, "Bold"), fill=(240, 240, 240), anchor="mm")
        d.line((0, y0 + 46 * SS, swv, y0 + 46 * SS), fill=(48, 48, 52), width=SS)
        ty0, ty1, txt = script["type"]; posted = t >= script["send"]
        y = y0 + 60 * SS
        rows = ([(UI["you"], txt, True)] if posted else []) + [(None, None, False)] * 3
        for who, tx, mine in rows:
            if who:
                u = ease((t - script["send"]) / 0.3); yy = y - int((1 - u) * 10 * SS); g = int(255 * u)
                d.ellipse((14 * SS, yy, 44 * SS, yy + 30 * SS), fill=(70, 70, 76, g)); d.text((29 * SS, yy + 15 * SS), UI["you_initial"], font=F(13, "Bold"), fill=(230, 230, 230, g), anchor="mm")
                d.text((54 * SS, yy + 1 * SS), UI["you_now"], font=F(12, "Medium"), fill=(150, 150, 156, g))
                for i, l in enumerate(_wrap(tx, F(15), swv - 90 * SS)): d.text((54 * SS, yy + 16 * SS + i * 19 * SS), l, font=F(15), fill=(244, 244, 244, g))
                hx, hy = swv - 22 * SS, yy + 16 * SS
                hp = [(hx + 6 * SS * 16 * math.sin(a) ** 3 / 16, hy - 6 * SS * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16) for a in np.linspace(0, 2 * math.pi, 40)]
                d.line(hp + [hp[0]], fill=(150, 150, 156, g), width=SS, joint="curve")
                y += 62 * SS
            else:
                d.ellipse((14 * SS, y, 44 * SS, y + 30 * SS), fill=(52, 52, 56)); d.rounded_rectangle((54 * SS, y + 3 * SS, 54 * SS + 70 * SS, y + 10 * SS), 3 * SS, fill=(62, 62, 66))
                d.rounded_rectangle((54 * SS, y + 17 * SS, swv - 40 * SS, y + 25 * SS), 3 * SS, fill=(52, 52, 56)); y += 50 * SS
        # input bar
        by = shv - 64 * SS; d.rectangle((0, by - 10 * SS, swv, shv), fill=(28, 28, 30)); d.line((0, by - 10 * SS, swv, by - 10 * SS), fill=(48, 48, 52), width=SS)
        d.ellipse((12 * SS, by, 42 * SS, by + 30 * SS), fill=(70, 70, 76)); d.text((27 * SS, by + 15 * SS), UI["you_initial"], font=F(13, "Bold"), fill=(230, 230, 230), anchor="mm")
        fx0, fx1 = 50 * SS, swv - 12 * SS; d.rounded_rectangle((fx0, by, fx1, by + 30 * SS), 15 * SS, outline=(70, 70, 76), width=SS)
        n = 0 if t < ty0 else len(txt) if t >= ty1 else int(len(txt) * (t - ty0) / (ty1 - ty0))
        if posted: n = 0
        if n == 0 and not (ty0 <= t < script["send"]):
            d.text((fx0 + 12 * SS, by + 15 * SS), UI["comment_placeholder"], font=F(13), fill=(130, 130, 136), anchor="lm")
        else:
            s_ = txt[:n]; fnt = F(14); d.text((fx0 + 12 * SS, by + 15 * SS), s_, font=fnt, fill=(245, 245, 245), anchor="lm")
            if int(t * 2.4) % 2 == 0 or t < ty1: cx_ = fx0 + 12 * SS + fnt.getlength(s_) + 2 * SS; d.line((cx_, by + 8 * SS, cx_, by + 22 * SS), fill=(120, 140, 255), width=SS)
            if n == len(txt): d.text((fx1 - 12 * SS, by + 15 * SS), UI["post"], font=F(12.5, "Bold"), fill=(120, 140, 255), anchor="rm")
        return im.resize((sw, sh), Image.LANCZOS)
    def screen_dm(t):
        im = Image.new("RGB", (swv, shv), (0, 0, 0)); d = ImageDraw.Draw(im, "RGBA")
        hy = 44 * SS; d.text((16 * SS, hy + 20 * SS), "‹", font=F(26), fill=(240, 240, 240), anchor="lm")
        im.paste(av, (36 * SS, hy), av); d.text((84 * SS, hy + 11 * SS), config.S("handle"), font=F(14, "Bold"), fill=(244, 244, 244), anchor="lm")
        d.text((84 * SS, hy + 28 * SS), UI["active_now"], font=F(11), fill=(140, 140, 146), anchor="lm")
        d.line((0, hy + 52 * SS, swv, hy + 52 * SS), fill=(38, 38, 40), width=SS)
        y = hy + 74 * SS; ty0, ty1, txt = script["type"]
        def bubble(text, mine, ta, y):
            u = back((t - ta) / 0.28);
            if u <= 0: return y
            fnt = F(15.5); ls = _wrap(text, fnt, swv * 0.66); bw = max(fnt.getlength(l) for l in ls) + 26 * SS; bh = len(ls) * 20 * SS + 18 * SS
            b = Image.new("RGBA", (int(bw), int(bh)), (0, 0, 0, 0)); bd = ImageDraw.Draw(b)
            bd.rounded_rectangle((0, 0, bw - 1, bh - 1), 18 * SS, fill=(BLUE if mine else (38, 38, 42)) + (255,))
            for i, l in enumerate(ls): bd.text((13 * SS, 8 * SS + i * 20 * SS), l, font=fnt, fill=(250, 250, 250))
            s = max(0.05, u); b2 = b.resize((max(1, int(bw * s)), max(1, int(bh * s))), Image.LANCZOS)
            bx = swv - 12 * SS - bw if mine else 48 * SS
            ox = bx + (bw - b2.width if mine else 0); im.paste(b2, (int(ox), int(y + bh - b2.height)), b2)
            if not mine: im.paste(av_s, (12 * SS, int(y + bh - 30 * SS)), av_s)
            return y + bh + 8 * SS
        y = bubble(txt, True, script["dm"] + 0.25, y)
        if t >= script["dm"] + 0.25: d.text((swv - 14 * SS, y), UI["seen"], font=F(11), fill=(130, 130, 136), anchor="ra"); y += 20 * SS
        reps = script["replies"]
        if script.get("dots") and script["dots"] <= t < reps[0][0]:
            dy = y; d.rounded_rectangle((48 * SS, dy, 48 * SS + 56 * SS, dy + 30 * SS), 15 * SS, fill=(38, 38, 42)); im.paste(av_s, (12 * SS, int(dy)), av_s)
            for i in range(3):
                a = 0.4 + 0.6 * max(0, math.sin((t * 6 - i * 0.9))); c = int(170 * a); d.ellipse((60 * SS + i * 12 * SS, dy + 12 * SS, 66 * SS + i * 12 * SS, dy + 18 * SS), fill=(c, c, c + 4))
        for ta, text in reps: y = bubble(text, False, ta, y)
        by = shv - 52 * SS; d.rounded_rectangle((12 * SS, by, swv - 12 * SS, by + 34 * SS), 17 * SS, fill=(30, 30, 33))
        d.text((28 * SS, by + 17 * SS), UI["message_placeholder"], font=F(13), fill=(130, 130, 136), anchor="lm")
        return im.resize((sw, sh), Image.LANCZOS)
    def status(im):
        d = ImageDraw.Draw(im); d.text((26 * SS, 18 * SS), "9:41", font=F(12, "Bold"), fill=(245, 245, 245), anchor="lm")
        for i in range(4): d.rectangle((sw - 64 * SS + i * 5 * SS, 22 * SS - (i + 1) * 2.4 * SS, sw - 61 * SS + i * 5 * SS, 22 * SS), fill=(240, 240, 240))
        d.rounded_rectangle((sw - 40 * SS, 13 * SS, sw - 18 * SS, 23 * SS), 3 * SS, outline=(240, 240, 240), width=SS); d.rectangle((sw - 38 * SS, 15 * SS, sw - 24 * SS, 21 * SS), fill=(240, 240, 240))
        d.rounded_rectangle((sw / 2 - 40 * SS, 8 * SS, sw / 2 + 40 * SS, 30 * SS), 11 * SS, fill=(0, 0, 0)); return im
    body = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); bd = ImageDraw.Draw(body)
    bd.rounded_rectangle((0, 0, W2 - 1, H2 - 1), Rr, fill=(22, 22, 24, 255)); bd.rounded_rectangle((2, 2, W2 - 3, H2 - 3), Rr - 2, outline=(92, 92, 98, 255), width=3 * SS)
    for yb, hb in ((150, 50), (215, 50)): bd.rounded_rectangle((W2 - 3, yb * SS, W2 + 1, (yb + hb) * SS), 2, fill=(70, 70, 74, 255))
    smask = Image.new("L", (sw, sh), 0); ImageDraw.Draw(smask).rounded_rectangle((0, 0, sw - 1, sh - 1), Rr - bez, fill=255)
    def items(k):
        t = k / TL.FPS
        if t < script["dm"]: scr = screen_comments(t)
        else:
            u = ease((t - script["dm"]) / 0.35); a, b = screen_comments(t), screen_dm(t)
            scr = a.copy(); scr.paste(b, (int(sw * (1 - u)), 0)) if u < 1 else None
            if u >= 1: scr = b
        scr = status(scr.convert("RGBA")); ph = body.copy(); ph.paste(scr, (bez, bez), smask)
        u = back((t - t0) / 0.35); uo = ease((t1 - t) / 0.3); s = (0.9 + 0.1 * u) * 1.0
        e = ph.resize((max(1, int(PW * s)), max(1, int(PH * s))), Image.LANCZOS)
        if uo < 1: e.putalpha(e.split()[3].point(lambda v: int(v * uo)))
        c, pad = S.with_shadow(e, blur=22, op=0.6, dy=14); return [(c, x0 + (PW - e.width) // 2 - pad, top + (PH - e.height) // 2 - pad)]
    S.POPS.append((t0, t1, items)); S.SOUNDS.append(dict(t=t0, type="pop", note=note or name))
    S.CARDS.append(dict(name=name, t0=t0, t1=t1, x0=x0, x1=x0 + PW, top=top, bottom=top + PH, text_bottom=top + PH, behind=False))
    print(f"  {name:8s} {t0:6.2f} -> {t1:6.2f}  phone {PW}x{PH} at x {x0} y {top}")

# ---- a transparent clip rendered elsewhere (HyperFrames, ProRes 4444) -----------------------------------------------------
def alpha_clip(t0, t1, path, name, x, y, note=None, pop=True, front=False):
    """user 4 Nov: the client's message rebuilt with HyperFrames (bigger, longer on screen), composited as it was rendered"""
    w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(","))
    cache = path + ".rgba"
    if not os.path.exists(cache) or os.path.getmtime(cache) < os.path.getmtime(path):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", "fps=25,format=rgba", "-f", "rawvideo", cache], check=True)
    fr = np.memmap(cache, np.uint8, "r").reshape(-1, h, w, 4)
    def items(k):
        i = min(len(fr) - 1, int(round((k / TL.FPS - t0) * 25))); return [(Image.fromarray(np.asarray(fr[i]), "RGBA"), x, y)]
    (S.FRONT if front else S.POPS).append((t0, t1, items))      # front=True: in front of the speaker (not cut by the matte)
    if pop: S.SOUNDS.append(dict(t=t0, type="pop", note=note or name))
    S.CARDS.append(dict(name=name, t0=t0, t1=t1, x0=x, x1=x + w, top=y, bottom=y + h, text_bottom=y + h, behind=False))
    print(f"  {name:8s} {t0:6.2f} -> {t1:6.2f}  HyperFrames clip {w}x{h} at x {x} y {y} ({len(fr)} frames)")

def element(t0, file, variables=None, front=False, name=None, note=None, pop=False):
    """one of the client's own approved graphics (style preferences.custom_elements): file = "elements/<name>.html" in their profile,
    variables = the words of this video. front=True puts it in front of the speaker (below the chin). Returns the time it ends."""
    import hf
    path = file if os.path.isabs(file) else os.path.join(config.PROFILE_DIR, file); bad = hf.problems(path, config.W, config.H)
    if bad: raise SystemExit("\n".join(bad))
    m = hf.render(path, variables, "elements"); t1 = min(t0 + m["dur"], TL.N / TL.FPS); n = name or os.path.splitext(os.path.basename(path))[0]
    alpha_clip(t0, t1, m["mov"], n, m["x"], m["y"], note=note, pop=pop, front=front)
    legible.note(n, 999, t0, t0 + 99, tuple(m["solid"]))      # its place on the screen is checked; its letters are the designer's job
    return t1

# ---- background layouts and full-screen B-roll (user 5 Nov) ---------------------------------------------------------------
def _approved(what, t0, name):
    """LOOK CHECK: these come into a video only when the creator saw them and said yes (style graphics.extras, chosen on the onboarding page)"""
    keep = config.S("graphics.extras", "")
    if isinstance(keep, (list, tuple)) and what in keep: return
    print(f"LOOK CHECK: {name} at {t0:.1f} s: " + ("the creator did not choose this one" if isinstance(keep, (list, tuple)) else "the creator was never asked about this one") + f" (graphics.extras, {what}): show them one frame and use it only if they say yes", flush=True)

_turn = [0]
def background(t0, t1, mode="split", bg="dark", drop=None, cut=None, note=None):
    """mode split: the speaker's picture moves down (drop px, style backgrounds.split_drop), the background fills the frame above
    `cut` (just under the top of the head by default) and the top of the head stays in front of it (cutout);
    mode top: no move, the background above `cut` (style backgrounds.top_cut x H, a third by default);
    mode green: the background behind the whole speaker. bg: 'dark' | 'light' | a video (e.g. the creator's backgrounds folder);
    split and top also take 'theirs' (the backgrounds the creator approved, in turn) or 'lib:<id>' (one of the library): the place for an
    illustration when there is no room above the head.
    Pictures and doodles at the same time sit on the background, behind the head: call this before them, so they are
    placed for the moved picture."""
    import numpy as _np
    ks = range(TL.f(t0), max(TL.f(t0) + 1, TL.f(t1)), 3)
    fb = _np.array([layout.face_at(k)[:4] for k in ks], _np.float32)
    if mode == "split":
        dy = int(drop if drop is not None else config.S("backgrounds.split_drop"))
        c = cut if cut is not None else int(_np.percentile(fb[:, 1], 50) + dy + config.S("backgrounds.split_cut_face") * _np.median(fb[:, 3]))
    elif mode == "top": dy = 0; c = cut if cut is not None else int(config.S("backgrounds.top_cut") * config.H)
    else: dy = 0; c = config.H
    w = dict(t0=round(t0, 3), t1=round(t1, 3), mode=mode, bg=bg, dy=dy, cut=int(c), note=note or mode)
    if bg == "theirs" or str(bg).startswith("lib:"):
        import library
        if mode == "green": raise SystemExit("X.background: a background of the library goes with mode split or top")
        if bg == "theirs": names = library.theirs(); bg = "lib:" + names[_turn[0] % len(names)]; _turn[0] += 1
        _approved("illustrations", t0, "a background of the library") if config.S("graphics.look", "") != "cards" else None
        w.update(bg="look:" + bg, mode="split", light=library.light(bg[4:]), edge="sheet", ease=None)
    TL.WIN.setdefault("bg", []).append(w)                      # live: layout / captions in this run already see it
    print(f"  background {mode:6s} {t0:6.2f} -> {t1:6.2f}  bg {os.path.basename(str(bg))}, drop {dy}, cut {c}")
    return w

def card(t0, t1, file, variables=None, surface=None, light=None, vignette=0.0, caption_base=None, name=None, note=None, sound=None):
    """a page over the whole frame (without the speaker) with one of the client's own graphics on it, from t0 to t1, both as a cut. Rare: the name of a series
    or one very important idea, only for a creator who approved it (graphics.extras: series), and always a card designed for them (docs/ELEMENTS.md, "The
    card of a series"), never one made for somebody else. file, variables: as in X.element; the graphic must last at least t1 - t0. surface: "lib:<id>" = a
    background of the library, or a name of look_surfaces; None: the first of the backgrounds they approved. light: dark captions (None: as the background
    is); vignette 0..1: darker edges that slowly close in; caption_base: the baseline of the captions meanwhile. sound: {"whoosh": dB, "hit": dB} against
    the voice peak: a whoosh whose loudest moment is on the cut, a low hit on the same frame; None: as they chose (sound.parts), {}: silent."""
    import hf, library, look_surfaces
    import gx as _gx
    _approved("series", t0, "a full-screen card"); surface = surface or "lib:" + library.theirs()[0]; before = [w for w in TL.WIN.get("bg", []) if w.get("card")]
    if light is None: light = library.light(surface[4:]) if surface.startswith("lib:") else surface in look_surfaces.LIGHT
    if before: print(f"LOOK CHECK: a second full-screen card at {t0:.1f} s (the first at {before[0]['t0']:.1f} s): the name of a series or one very important idea, once in a video", flush=True)
    path = file if os.path.isabs(file) else os.path.join(config.PROFILE_DIR, file); m = hf.render(path, variables, "elements"); n = name or os.path.splitext(os.path.basename(path))[0]
    if m["dur"] < t1 - t0 - 0.02: raise SystemExit(f"{os.path.basename(path)}: {m['dur']} s long, X.card needs {t1 - t0:.2f} s")
    w = dict(t0=round(t0, 3), t1=round(t1, 3), mode="full", bg="look:" + surface, dy=0, cut=config.H, light=bool(light), ease=None, vignette=float(vignette), card=True, note=note or n)
    if caption_base: w["caption_base"] = int(caption_base)
    TL.WIN.setdefault("bg", []).append(w); alpha_clip(t0, t1, m["mov"], n, m["x"], m["y"], note=note, pop=False); legible.note(n, 999, t0, t1, tuple(m["solid"]))
    if sound is None: _gx.part(t0, n)
    if (sound or {}).get("whoosh") is not None: _gx.snd(t0, "lib", f"whoosh: {n}", name="whoosh_1", gain_db=sound["whoosh"], align="peak")
    if (sound or {}).get("hit") is not None: _gx.snd(t0, "lib", f"low hit: {n}", name="hit_1", gain_db=sound["hit"], align="start", hold=1.1)
    return w

def half(t0, t1, fn, paper=None, note=None, parts=None, clean=None, drawing=None):
    """half a screen of B-roll above, the speaker below: the picture is cut lower (it never slides), the top of the head stands a little in
    front of the B-roll, and the captions stand on the B-roll, just above the head. Only for a creator who approved it (graphics.extras: broll). fn: a clip at least t1 - t0 long, muted, about 9:8.
    paper: the id of a light or dark background of the library: the B-roll is then a card on it. Best from one cut to the next. 9:16 only.
    For the XML only: parts = [(second, name)] where each picture of the clip begins (a clip each), clean = the same clip without what is drawn on
    it (it may be longer: something to trim), drawing = the drawing by itself, a clip with alpha."""
    import numpy as _np
    import backgrounds as _bg
    if not config.PORTRAIT: raise SystemExit("X.half is for 9:16 videos")
    path = os.path.abspath(fn if os.path.isabs(fn) else S.A + fn); a, b = TL.f(t0), TL.f(t1); n = len(_bg.clip(path)); cut = config.H // 2
    _approved("broll", t0, "half a screen of B-roll")
    if n < b - a: raise SystemExit(f"{os.path.basename(path)}: {n} frames, X.half needs {b - a} ({(b - a) / TL.FPS:.2f} s)")
    fb = _np.array([layout.face_at(k)[:14] for k in range(a, b)], _np.float32); hair = float(_np.percentile(fb[:, 1] - 0.29 * fb[:, 3], 1)); chin = float(_np.percentile(fb[:, 1] + fb[:, 3], 97))
    dy = int(max(0, min(cut - 80 - hair, config.H - 90 - chin)))
    w = dict(t0=round(t0, 3), t1=round(t1, 3), mode="split", bg=path, half=True, paper=paper, dy=dy, cut=cut, caption_base=int(min(cut - 60, hair + dy - 34)), note=note or "half")
    if parts: w["parts"] = [[round(float(t), 3), str(x)] for t, x in parts]
    for key, x in (("clean", clean), ("drawing", drawing)):
        if x: w[key] = os.path.abspath(x if os.path.isabs(x) else S.A + x)
    TL.WIN.setdefault("bg", []).append(w); print(f"  half         {t0:6.2f} -> {t1:6.2f}  {os.path.basename(path)}{' on ' + paper if paper else ''}, picture {dy} px lower"); return w

def broll_full(t0, t1, fn, start=0.0, note=None):
    """a B-roll clip over the whole frame (hard cut in and out, muted); captions stay on top"""
    path = fn if os.path.isabs(fn) else S.A + fn
    TL.WIN.setdefault("broll", []).append([round(t0, 3), round(t1, 3), path, float(start)]); TL.BROLL.append((t0, t1, path, float(start)))
    print(f"  broll    {t0:6.2f} -> {t1:6.2f}  full screen {os.path.basename(path)}")

# ---- a simple title + subtitle (fade in / out with a little blur, no graphics) ----------------------------------------------
def title(t0, t1, text, sub=None, where="below", name="titlu", note=None, pop=False):
    """where: 'below' = under the chin, in front of the speaker (allowed below the chin); 'above' = above the head, behind it"""
    ft = ImageFont.truetype(config.font("caption_regular"), int(config.S("titles.size"))); fs = ImageFont.truetype(FD + config.S("fonts.ui").format(weight="Medium"), int(config.S("titles.sub_size")))
    legible.note(text, int(config.S("titles.size")), t0 + 0.45, t1)
    if sub: legible.note(sub, int(config.S("titles.sub_size")), t0 + 0.6, t1)
    tw = int(max(ft.getlength(text), fs.getlength(sub) if sub else 0)) + 120; th = int(config.S("titles.size") * 1.3 + (config.S("titles.sub_size") * 1.6 if sub else 0)) + 60
    def layer(u_title, u_sub):
        im = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        a = Image.new("L", (tw, th), 0); da = ImageDraw.Draw(a); da.text((tw / 2, 30 + config.S("titles.size") * 0.6), text, font=ft, fill=255, anchor="mm")
        b = Image.new("L", (tw, th), 0)
        if sub: ImageDraw.Draw(b).text((tw / 2, 30 + config.S("titles.size") * 1.3 + config.S("titles.sub_size") * 0.6), sub, font=fs, fill=255, anchor="mm")
        out = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        for m, u, colr in ((a, u_title, config.col("captions.color")), (b, u_sub, tuple(config.S("titles.sub_color")))):
            if u <= 0: continue
            e = 1 - (1 - min(u, 1.0)) ** 3; r = 10 * (1 - e)
            mm = m.filter(ImageFilter.GaussianBlur(r)) if r > 0.3 else m
            sh = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); sh.putalpha(mm.point(lambda v: int(v * 0.55 * e)).filter(ImageFilter.GaussianBlur(9)))
            out.alpha_composite(sh, (0, 4)); ink = Image.new("RGBA", (tw, th), colr + (0,)); ink.putalpha(mm.point(lambda v: int(v * e))); out.alpha_composite(ink)
        return out
    def items(k):
        t = k / TL.FPS; uo = (t1 - t) / 0.35
        im = layer(min((t - t0) / 0.45, uo), min((t - t0 - 0.15) / 0.45, uo))
        if where == "below":
            fb = layout.face_at(k); y = fb[1] + fb[3] * (1 + config.S("captions.below_chin_faces")) + TL.shift(k) - 20
            y = min(y, config.H - th - 280)
        else: y = config.S("photos.top") + 40
        return [(im, config.CX - tw // 2, int(y))]
    (S.FRONT if where == "below" else S.POPS).append((t0, t1, items))
    if pop: S.SOUNDS.append(dict(t=t0, type="pop", note=note or name))
    print(f"  {name:8s} {t0:6.2f} -> {t1:6.2f}  title «{text}»" + (f" / «{sub}»" if sub else "") + f" {where}")

# ---- UI motion graphics: a search bar that types, a row of app icons (macOS-style) -------------------------------------------
def searchbar(t0, t1, text, name="search", y=None, w=880, note=None, front=False):
    """a white search pill above the head: the query is typed letter by letter with a caret, a magnifier on the right"""
    Hh = 112; SSs = 2; fnt = ImageFont.truetype(FD + config.S("fonts.ui").format(weight="Medium"), 40 * SSs)
    ty0, ty1 = t0 + 0.35, min(t1 - 0.3, t0 + 0.35 + 0.075 * len(text))
    def draw(t):
        im = Image.new("RGBA", (w * SSs, Hh * SSs), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w * SSs - 1, Hh * SSs - 1), Hh * SSs // 2, fill=(255, 255, 255, 250))
        n = 0 if t < ty0 else len(text) if t >= ty1 else int(len(text) * (t - ty0) / (ty1 - ty0)); s_ = text[:n]
        d.text((44 * SSs, Hh * SSs / 2), s_, font=fnt, fill=(28, 28, 30, 255), anchor="lm")
        if int(t * 2.2) % 2 == 0 or t < ty1:
            cx = 44 * SSs + fnt.getlength(s_) + 3 * SSs; d.line((cx, 32 * SSs, cx, (Hh - 32) * SSs), fill=(28, 28, 30, 255), width=3 * SSs)
        mx, my, r = (w - 64) * SSs, Hh * SSs / 2 - 4 * SSs, 15 * SSs
        d.ellipse((mx - r, my - r, mx + r, my + r), outline=(110, 110, 116, 255), width=3 * SSs); d.line((mx + r * 0.7, my + r * 0.7, mx + r * 1.5, my + r * 1.5), fill=(110, 110, 116, 255), width=3 * SSs)
        return im.resize((w, Hh), Image.LANCZOS)
    def items(k):
        t = k / TL.FPS; u = back((t - t0) / 0.32); s = 0.9 + 0.1 * u; e = draw(t)
        e = e.resize((max(1, int(w * s)), max(1, int(Hh * s))), Image.LANCZOS); c, pad = S.with_shadow(e, blur=20, op=0.35, dy=10)
        yy = y if y is not None else config.S("photos.top") + 60
        return [(c, config.CX - e.width // 2 - pad, yy + (Hh - e.height) // 2 - pad)]
    (S.FRONT if front else S.POPS).append((t0, t1, items)); S.SOUNDS.append(dict(t=t0, type="pop", note=note or name))
    S.CARDS.append(dict(name=name, t0=t0, t1=t1, x0=config.CX - w // 2, x1=config.CX + w // 2, top=y or 190, bottom=(y or 190) + Hh, text_bottom=(y or 190) + Hh, behind=not front))
    print(f"  {name:8s} {t0:6.2f} -> {t1:6.2f}  search bar «{text}»")

APP_COLORS = [((255, 120, 80), (230, 60, 90)), ((90, 170, 255), (60, 100, 240)), ((120, 220, 140), (40, 170, 110)),
              ((255, 200, 80), (250, 140, 40)), ((190, 130, 255), (120, 80, 230)), ((80, 210, 220), (30, 150, 190))]
def app_icons(t0, t1, icons, name="aplicatii", y=None, size=150, gap=34, note=None):
    """a row of macOS-style app icons (rounded squares with a soft gradient and a white line glyph from the doodle set), popping
    in one after another; icons = [(glyph, t_appear), ...] or glyph names"""
    import gx as _gx
    icons = [(i, t0 + 0.12 * j) if isinstance(i, str) else i for j, i in enumerate(icons)]
    n = len(icons); total = n * size + (n - 1) * gap; SSs = 3
    def tile(glyph, ci):
        T = size * SSs; im = Image.new("RGBA", (T, T), (0, 0, 0, 0)); c0, c1 = APP_COLORS[ci % len(APP_COLORS)]
        grad = Image.new("RGBA", (T, T)); gd = ImageDraw.Draw(grad)
        for yy in range(T): u = yy / T; gd.line((0, yy, T, yy), fill=tuple(int(c0[q] + (c1[q] - c0[q]) * u) for q in range(3)) + (255,))
        m = Image.new("L", (T, T), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, T - 1, T - 1), int(T * 0.225), fill=255); im.paste(grad, (0, 0), m)
        d = ImageDraw.Draw(im); k_ = T * 0.55 / 24; o = T * 0.225
        for it in _gx._icon(glyph):
            if it[0] == "T": continue
            pts, _sm = it; d.line([(o + x * k_, o + y_ * k_) for x, y_ in pts], fill=(255, 255, 255, 255), width=int(T * 0.045), joint="curve")
        hl = Image.new("RGBA", (T, T), (0, 0, 0, 0)); ImageDraw.Draw(hl).rounded_rectangle((2, 2, T - 3, T - 3), int(T * 0.225), outline=(255, 255, 255, 90), width=SSs * 2)
        im.alpha_composite(hl); return im.resize((size, size), Image.LANCZOS)
    tiles = [tile(g, j) for j, (g, _) in enumerate(icons)]
    def items(k):
        t = k / TL.FPS; out = []; x0 = config.CX - total // 2; yy = y if y is not None else config.S("photos.top") + 70
        for j, ((g, ta), tl) in enumerate(zip(icons, tiles)):
            if t < ta: continue
            u = back((t - ta) / 0.3); uo = min(1.0, (t1 - t) / 0.3); s = max(0.05, (0.6 + 0.4 * u) * uo)
            e = tl.resize((max(1, int(size * s)), max(1, int(size * s))), Image.LANCZOS); c, pad = S.with_shadow(e, blur=14, op=0.45, dy=8)
            out.append((c, x0 + j * (size + gap) + (size - e.width) // 2 - pad, yy + (size - e.height) // 2 - pad))
        return out
    S.POPS.append((t0, t1, items)); S.SOUNDS.append(dict(t=t0, type="pop", note=note or name))
    print(f"  {name:8s} {t0:6.2f} -> {t1:6.2f}  {n} app icons")
