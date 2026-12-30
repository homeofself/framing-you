"""After the export: the XML as this creator edits it (they go on in Premiere from it).
    .venv/bin/python profiles/me/serie_ai/xml_clean.py projects/video6
1. A camera push is one clip with its keyframes, not one clip for every step. A clip that does not begin at the first frame of its source gets a file of its
   own (zoom/ in the media folder of the project), so the keyframes mean the same in every program.
2. The empty riser track goes. The music is the creator's own file at the level they asked for (muzica.py), a clip for every part of it, to trim, change or delete."""
import os, re, subprocess, sys, urllib.parse
import xml.etree.ElementTree as ET
import yaml
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); FPS, TAIL = 25, 25
P = os.path.abspath(sys.argv[1]); C = yaml.safe_load(open(os.path.join(P, "project.yaml"), encoding="utf-8"))
XML = os.path.normpath(os.path.join(P, os.path.expanduser(C["output"]), C["name"] + ".xml"))
num = lambda c, k: int(c.findtext(k))


def path_of(files, c): return urllib.parse.unquote(urllib.parse.urlparse(files[c.find("file").get("id")].findtext("pathurl")).path)
def scale(c): return next(p for p in c.iter("parameter") if p.findtext("parameterid") == "scale")
def steps(c):
    s = scale(c); k = [(num(c, "start") + int(x.findtext("when")), float(x.findtext("value"))) for x in s.findall("keyframe")]
    return k or [(num(c, "start"), float(s.findtext("value"))), (num(c, "end") - 1, float(s.findtext("value")))]


def silent(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    return "max_volume: -91.0 dB" in r or "max_volume: -inf" in r


def own_music(c, n, track):
    """music.wav of the mix -> their own file, turned down; a clip for every part of it (muzica.py), the last one with the fade at the end as two keyframes. A
    part from later in the song that fades gets a file of its own (music/ in the media folder), so the keyframes mean the same in every program"""
    import copy, json, muzica as M
    f = os.path.join(P, "work", "music_parts.json"); ps = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else [(0.0, n / FPS, 0.0)]; v = 10 ** (M.DB / 20); known = {}; at_ = list(track).index(c); track.remove(c)
    rate = "<rate><timebase>25</timebase><ntsc>FALSE</ntsc></rate>"
    for i, (t0, t1, src) in enumerate(ps):
        k = copy.deepcopy(c); f0, f1, i0 = round(t0 * FPS), min(n, round(t1 * FPS)), round(src * FPS); last = i == len(ps) - 1; path = M.TRACK
        if last and i0:
            d = os.path.join(P, C.get("media", "Media"), "music"); os.makedirs(d, exist_ok=True); path = os.path.join(d, f"music_{i + 1:02d}.wav"); i0 = 0
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", M.TRACK, "-af", f"atrim=start={src:.3f},asetpts=PTS-STARTPTS", "-ar", str(M.SR), "-ac", "2", "-c:a", "pcm_s24le", path], check=True)
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate,channels:format=duration", "-of", "default=nw=1:nk=1", path], capture_output=True, text=True, check=True).stdout.split()
        sr, ch, dur = int(r[0]), int(r[1]), int(float(r[2]) * FPS); fid = f"file-music-own-{i + 1}"
        new = ET.fromstring(f'<file id="{known[path]}"/>' if path in known else f'<file id="{fid}"><name></name><pathurl>file://{urllib.parse.quote(path)}</pathurl>{rate}<duration>{dur}</duration><timecode>{rate}<string>00:00:00:00</string>'
                            f'<frame>0</frame><displayformat>NDF</displayformat></timecode><media><audio><samplecharacteristics><depth>{16 if path == M.TRACK else 24}</depth><samplerate>{sr}</samplerate></samplecharacteristics><channelcount>{ch}</channelcount></audio></media></file>')
        if path not in known: new.find("name").text = os.path.basename(path)
        known.setdefault(path, fid); k.set("id", f"{c.get('id')}-music-{i + 1}"); k.find("name").text = os.path.basename(M.TRACK); old = k.find("file"); at = list(k).index(old); k.remove(old); k.insert(at, new)
        for key, x in (("start", f0), ("end", f1), ("in", i0), ("out", i0 + f1 - f0), ("duration", dur)): k.find(key).text = str(x)
        p = next(p for p in k.iter("parameter") if p.findtext("parameterid") == "level"); p.find("value").text = f"{v:.5f}"
        for t, x in ((0, v), (f1 - f0 - int(M.FADE * FPS), v), (f1 - f0 - 1, 0.0)) if last else (): q = ET.SubElement(p, "keyframe"); ET.SubElement(q, "when").text = str(t); ET.SubElement(q, "value").text = f"{x:.5f}"
        track.insert(at_ + i, k)
    return len(ps)


def main():
    x = ET.parse(XML); root = x.getroot(); files = {f.get("id"): f for f in root.iter("file") if f.find("pathurl") is not None}
    seq = root.find(".//sequence"); track = seq.find("media/video/track"); clips = track.findall("clipitem"); made = 0
    groups = []
    for c in clips:                                        # the pieces of one shot: each begins where the last one ends, on the timeline and in the source
        g = groups[-1] if groups else None
        if g and num(g[-1], "end") == num(c, "start") and num(g[-1], "out") == num(c, "in") and g[0].find("file").get("id") == c.find("file").get("id") and \
           g[0].findtext("name").split(" zoom")[0] == c.findtext("name").split(" zoom")[0]: g.append(c)
        else: groups.append([c])
    for n, g in enumerate(groups):
        if len(g) == 1: continue
        a = g[0]; t0, t1 = num(a, "start"), num(g[-1], "end"); keys = []
        for c in g:
            for k in steps(c):
                if not keys or k[0] > keys[-1][0]: keys.append(k)
        keys = [k for i, k in enumerate(keys) if i in (0, len(keys) - 1) or not abs(keys[i - 1][1] - k[1]) + abs(keys[i + 1][1] - k[1]) < 1e-6]      # a held part needs no keys in between
        s = scale(a); [s.remove(k) for k in s.findall("keyframe")]; s.find("value").text = f"{keys[0][1]:.3f}"
        for t, v in keys: k = ET.SubElement(s, "keyframe"); ET.SubElement(k, "when").text = str(t - t0); ET.SubElement(k, "value").text = f"{v:.3f}"
        src, i0 = path_of(files, a), num(a, "in"); a.find("name").text = a.findtext("name").split(" zoom")[0] + f" zoom {min(v for _, v in keys):.0f}-{max(v for _, v in keys):.0f}%"
        a.find("end").text = str(t1); a.find("out").text = str(i0 + t1 - t0)
        if i0:
            d = os.path.join(P, C.get("media", "Media"), "zoom"); os.makedirs(d, exist_ok=True); out = os.path.join(d, f"zoom_{n + 1:02d}.mov")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", f"trim=start_frame={i0}:end_frame={i0 + t1 - t0 + TAIL},setpts=PTS-STARTPTS", "-an", "-c:v", "prores_ks", "-profile:v", "3",
                            "-pix_fmt", "yuv422p10le", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-r", str(FPS), out], check=True)
            r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames,width,height", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip().split(",")
            w, h, nf = map(int, r); old = a.find("file"); at = list(a).index(old); fid = f"file-zoom-{n + 1}"
            rate = "<rate><timebase>25</timebase><ntsc>FALSE</ntsc></rate>"
            new = ET.fromstring(f'<file id="{fid}"><name>{os.path.basename(out)}</name><pathurl>file://{urllib.parse.quote(out)}</pathurl>{rate}<duration>{nf}</duration><timecode>{rate}<string>00:00:00:00</string>'
                                f'<frame>0</frame><displayformat>NDF</displayformat></timecode><media><video><samplecharacteristics>{rate}<width>{w}</width><height>{h}</height><anamorphic>FALSE</anamorphic>'
                                '<pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance></samplecharacteristics></video></media></file>')
            assert old.find("pathurl") is None, "the first use of a file defines it"
            a.remove(old); a.insert(at, new); a.find("in").text = "0"; a.find("out").text = str(t1 - t0); a.find("duration").text = str(nf)
        for c in g[1:]: assert c.find("file").find("pathurl") is None; track.remove(c)
        made += 1
    V = [[(num(c, "start"), num(c, "end"), c.findtext("name")) for c in t.findall("clipitem")] for t in seq.findall("media/video/track")]      # the film burn lies above the pictures, or nobody sees it (episodes 2-9)
    for i, t in enumerate(V):
        for a, b, name in t:
            if re.match(r"B-roll \d+$", name or "") and any(x < b and y > a and re.match("PAGE|SPEAKER|PAPER|B-ROLL|DRAWING|HEAD", m or "") for u in V[i + 1:] for x, y, m in u): raise SystemExit(f"XML CHECK: „{name}” (the film burn) at frame {a} lies under the pictures, on V{i + 1}: update the editor (./fyem update) and export again")
    au = seq.find("media/audio"); gone = []
    for t in au.findall("track"):
        cs = t.findall("clipitem")
        if not cs or (len(cs) == 1 and cs[0].findtext("name") in ("riser.wav", "music.wav") and silent(path_of(files, cs[0]))): gone.append(cs[0].findtext("name") if cs else "goală"); au.remove(t)
    music = [(t, c) for t in au.findall("track") for c in t.findall("clipitem") if c.findtext("name") == "music.wav"]; songs = sum(own_music(c, num(c, "end"), t) for t, c in music)
    body = ET.tostring(root, encoding="unicode"); open(XML + ".tmp", "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n' + body + "\n"); os.replace(XML + ".tmp", XML)
    print(f"{os.path.basename(XML)}: {made} zoom-uri unite, V1 {len(clips)} -> {len(track.findall('clipitem'))} clipuri, piste scoase: {gone}, muzica: {songs}")
main()
