"""Free photographs for a video, with their credits:  ./fyem photos "apollo 11 moon" [--project projects/x] [--n 8] [--source nasa,commons,archive]

Only places that say who made a picture and allow its use, and none that needs a login: NASA's image library, Wikimedia Commons (public
domain, CC0 and CC BY only) and, on the Internet Archive, the collections of NASA and of museums. Google Images is not one of them: most of what it
finds belongs to somebody. Only the search words are sent. Pictures go to <project>/photos/ (numbered), with sheet.jpg to look at,
and photos.json + CREDITS.txt (the lines to put under the post). `use` in edit.py: L.photo(t0, t1, "<path>", "label")."""
import argparse, html, io, json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

AGENT = {"User-Agent": "video-editor-photo-search/1.0"}
LEAST = 700                                    # px on the longer side: smaller looks soft on a phone
MOST = 25 * 2 ** 20


def _get(url, timeout=25, most=MOST):
    if not url.startswith("https://"): raise ValueError("only https")
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=timeout) as r:
        b = r.read(most + 1)
    if len(b) > most: raise ValueError("too large")
    return b


def _json(base, **q): return json.loads(_get(base + "?" + urllib.parse.urlencode(q, doseq=True)))
def _plain(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(s or "")))).strip()


def allowed(lic):
    """is this licence one we use? public domain, CC0, CC BY (any version); never NC, ND, SA or an unknown one"""
    s = re.sub(r"[\s_/-]+", " ", str(lic or "").lower())
    if re.search(r"\b(nc|nd|sa)\b|noncommercial|sharealike|noderiv|fair use|copyright", s): return False
    return bool(re.search(r"public ?domain|\bpdm?\b|^pd|\bcc ?0\b|\bcc by\b|creativecommons.org (publicdomain|licenses by )", s)) or s.startswith("cc by")


def nasa(q, n):
    out = []
    for it in _json("https://images-api.nasa.gov/search", q=q, media_type="image", page_size=n)["collection"]["items"][:n]:
        d = it["data"][0]; prev = next((l["href"] for l in it.get("links", []) if l.get("render") == "image"), None)
        if not prev: continue
        big = re.sub(r"~(thumb|small|medium)\.", "~large.", prev); who = d.get("photographer") or "NASA"
        out.append(dict(source="NASA", title=_plain(d.get("title")), by=who if "NASA" in who else f"NASA / {who}", licence="public domain (NASA)", page="https://images.nasa.gov/details/" + urllib.parse.quote(d["nasa_id"]),
                        date=(d.get("date_created") or "")[:10], urls=[big, re.sub(r"~(thumb|small)\.", "~medium.", prev), prev]))
    return out


def _wiki(url, **q):
    """the wiki sometimes answers "too busy, try again": wait and do so, up to three times"""
    for i in range(4):
        r = _json(url, **q)
        if "error" not in r: return r
        if i < 3: time.sleep(1.5 * (i + 1))
    raise OSError(r["error"].get("code", "busy"))


def commons(q, n):
    r = _wiki("https://commons.wikimedia.org/w/api.php", action="query", format="json", generator="search", gsrsearch=f"{q} filetype:bitmap", gsrnamespace=6, gsrlimit=min(50, n * 4),
              prop="imageinfo", iiprop="url|size|mime|extmetadata", iiurlwidth=1600)
    out = []
    for p in sorted((r.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
        i = p["imageinfo"][0]; m = i.get("extmetadata") or {}; g = lambda k: _plain((m.get(k) or {}).get("value"))
        if i.get("mime") not in ("image/jpeg", "image/png") or max(i["width"], i["height"]) < LEAST or not allowed(g("LicenseShortName")): continue
        out.append(dict(source="Wikimedia Commons", title=re.sub(r"\.\w+$", "", p["title"].split(":", 1)[-1]), by=g("Artist")[:120] or "unknown", licence=g("LicenseShortName"), page=i.get("descriptionurl"),
                        date=g("DateTimeOriginal")[:20], urls=[i.get("thumburl") or i["url"]]))
    return out[:n]


def archive(q, n):
    r = _json("https://archive.org/advancedsearch.php", **{"q": f"title:({q}) AND mediatype:image AND collection:({' OR '.join(ARCHIVE)})", "fl[]": ["identifier", "title", "creator", "date", "licenseurl"], "rows": n, "output": "json"}); out = []
    for d in r["response"]["docs"]:
        try: files = _json("https://archive.org/metadata/" + urllib.parse.quote(d["identifier"])).get("files", [])
        except (OSError, ValueError): continue
        f = [x for x in files if x.get("name", "").lower().endswith((".jpg", ".jpeg", ".png")) and "thumb" not in x["name"].lower() and 40e3 < float(x.get("size") or 0) < MOST]
        if not f: continue
        who = d.get("creator") or "unknown"; who = ", ".join(who) if isinstance(who, list) else who
        out.append(dict(source="Internet Archive", title=_plain(d.get("title")), by=_plain(who)[:120], licence="public domain (museum / NASA collection)", page="https://archive.org/details/" + d["identifier"], date=str(d.get("date") or "")[:10],
                        urls=[f"https://archive.org/download/{urllib.parse.quote(d['identifier'])}/{urllib.parse.quote(max(f, key=lambda x: float(x['size']))['name'])}"]))
    return out


# anybody can upload to the Internet Archive and call a picture "public domain" (a phone brochure was): only the collections of institutions
ARCHIVE = ("nasa", "metropolitanmuseumofart-gallery", "clevelandart", "brooklynmuseum")


SOURCES = {"nasa": nasa, "commons": commons, "archive": archive}


def credit(p): return f"{p['title']}, {p['by']}, {p['licence']}, {p['source']}: {p['page']}"


def find(q, n=8, sources=tuple(SOURCES)):
    """-> (candidates taken in turn from every source, [what did not answer])"""
    lists, bad = [], []
    def one(s):
        try: return SOURCES[s](q, n)
        except Exception as e: bad.append(f"{s} ({e or type(e).__name__})"); return []
    with ThreadPoolExecutor(len(sources)) as ex: lists = list(ex.map(one, sources))
    out, seen = [], set()
    for p in (l[i] for i in range(n) for l in lists if i < len(l)):          # the same event photographed five times is one picture here
        k = re.sub(r"\W+", " ", p["title"].lower())[:45]
        if k not in seen: seen.add(k); out.append(p)
    return out, bad


def fetch(cands, d, n, start=0):
    """download until n pictures are good enough -> the entries, with `file`"""
    from PIL import Image, ImageOps
    os.makedirs(d, exist_ok=True); got = []
    def one(p):
        for u in p["urls"]:
            try: im = ImageOps.exif_transpose(Image.open(io.BytesIO(_get(u)))).convert("RGB")
            except Exception: continue
            if max(im.size) >= LEAST: im.thumbnail((2000, 2000)); return p, im
        return p, None
    with ThreadPoolExecutor(4) as ex:
        for p, im in ex.map(one, cands[:n * 2]):
            if im is None or len(got) >= n: continue
            slug = re.sub(r"[^a-z0-9]+", "-", p["title"].lower())[:40].strip("-") or "photo"; f = f"{start + len(got) + 1:02d}_{slug}.jpg"; im.save(os.path.join(d, f), quality=92)
            got.append(dict({k: v for k, v in p.items() if k != "urls"}, file=f, size=list(im.size)))
    return got


def sheet(d, items, path):
    from PIL import Image, ImageDraw
    cols = 4; rows = (len(items) + cols - 1) // cols; im = Image.new("RGB", (cols * 400, max(1, rows) * 330), (24, 24, 24)); dr = ImageDraw.Draw(im)
    for i, p in enumerate(items):
        t = Image.open(os.path.join(d, p["file"])).convert("RGB"); t.thumbnail((390, 290)); im.paste(t, (i % cols * 400 + 5, i // cols * 330 + 5)); dr.text((i % cols * 400 + 8, i // cols * 330 + 302), f"{p['file'][:2]}  {p['title'][:52]}", fill=(230, 230, 230))
    im.save(path, quality=88)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="fyem photos"); ap.add_argument("query"); ap.add_argument("--project"); ap.add_argument("--n", type=int, default=8); ap.add_argument("--source", default=",".join(SOURCES)); a = ap.parse_args(argv)
    src = [s for s in a.source.split(",") if s in SOURCES] or list(SOURCES); d = os.path.join(os.path.abspath(a.project or "."), "photos"); idx = os.path.join(d, "photos.json"); old = json.load(open(idx, encoding="utf-8")) if os.path.exists(idx) else []
    cands, bad = find(a.query, a.n, src); seen = {p["page"] for p in old}; got = fetch([c for c in cands if c["page"] not in seen], d, a.n, len(old))
    for b in bad: print(f"!  no answer from {b}")
    if not got: print(f"Nothing free was found for \"{a.query}\". Try the English words, or ask the creator for a photo or a screenshot of their own."); return 1
    items = old + [dict(p, query=a.query) for p in got]
    with open(idx, "w", encoding="utf-8") as f: json.dump(items, f, ensure_ascii=False, indent=1)
    with open(os.path.join(d, "CREDITS.txt"), "w", encoding="utf-8") as f: f.write("\n".join(credit(p) for p in items) + "\n")
    sheet(d, got, os.path.join(d, "sheet.jpg"))
    for p in got: print(f"{p['file']}  {p['size'][0]}x{p['size'][1]}  {credit(p)}")
    print(f"\nLook at {os.path.join(d, 'sheet.jpg')} before using any: is it really that thing, that year, that person? Credits: {os.path.join(d, 'CREDITS.txt')}")
    return 0


if __name__ == "__main__": sys.exit(main())
