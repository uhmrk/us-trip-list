import io, json, os, re, time, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageOps

UA = {"User-Agent": "us-trip-list/1.0 (https://github.com/uhmrk/us-trip-list)"}
slug = lambda t: re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")   # the widget makes the same name

def get(url):
    for wait in (5, 15, 30, 0):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
        except Exception as e:
            print("retry", url[:90], e)
            time.sleep(wait)

def save(data, name):
    im = ImageOps.fit(Image.open(io.BytesIO(data)).convert("RGB"), (216, 216), Image.LANCZOS, centering=(0.5, 0.4))
    im.save(f"pics/{name}.jpg", quality=80, optimize=True)

os.makedirs("pics", exist_ok=True)
areas = json.load(open("list.json"))["areas"]
items = [i for a in areas for i in a["items"]]

def current(i):
    """The picture that the item has now, or None."""
    if i.get("photo"):
        name = slug(re.sub(r"\.[a-z]+$", "", i["photo"], flags=re.I))
        url = "https://commons.wikimedia.org/w/api.php?action=query&format=json&formatversion=2&prop=imageinfo&iiprop=url&iiurlwidth=330&titles=" + urllib.parse.quote("File:" + i["photo"])
        pick = lambda p: (p.get("imageinfo") or [{}])[0].get("thumburl")
    elif i.get("wiki"):
        name = slug(i["wiki"])
        url = "https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&redirects=1&prop=pageimages&piprop=thumbnail&pithumbsize=330&titles=" + urllib.parse.quote(i["wiki"])
        pick = lambda p: p.get("thumbnail", {}).get("source")
    else:
        return None
    try:
        if os.path.exists(f"pics/{name}.jpg"):
            return Image.open(f"pics/{name}.jpg").convert("RGB")
        return Image.open(io.BytesIO(get(pick(json.loads(get(url))["query"]["pages"][0])))).convert("RGB")
    except Exception as e:
        print("no picture:", i["id"], e)

# Every new or changed item is LOOKED AT once. A wrong picture, or none, is replaced by one that passes, and if there is none, by a neutral drawing.
# pics/seen.json remembers what was looked at. The choices go to $PICKS, and the workflow writes them into list.json.
seen = json.load(open("pics/seen.json")) if os.path.exists("pics/seen.json") else {}
key = lambda i: [i.get("look") or i["name"], i.get("photo") or i.get("wiki") or ""]
picks = {}
tries = json.load(open("pics/tries.json")) if os.path.exists("pics/tries.json") else {}
for a in areas:
    buy = a["id"] == "buy"
    for i in a["items"]:
        if buy:   # the first picture of an article is often the wrong thing, a red T-shirt for a white one
            i.pop("wiki", None)
        neutral = i.get("photo") in ("own-bag.jpg", "own-pin.jpg")   # nothing was found before: try again, 6 times at most
        n = tries.get(i["id"], 0) if neutral else 0
        if i.get("sure") or neutral and n >= 6 or not neutral and (i.get("photo", "").startswith("own-") or seen.get(i["id"]) == key(i)):
            continue
        import eye
        look, im = key(i)[0], None if neutral else current(i)
        if im:
            sure, close, other = eye.score([eye.square(im)], look, buy)[0]
            print(i["id"], "|", look, "|", sure, close, other)
            # A picture that somebody chose may be unusual, so only a clearly wrong one goes.
            if sure >= 0.3 or not i.get("photo") and close >= 0.25 and other not in eye.JUNK:
                seen[i["id"]] = key(i)
                continue
        best = eye.find(get, look, buy, f"the front of a {look} store or restaurant" if a["id"] == "nearby" and not i.get("look") else None)
        if not best:
            tries[i["id"]] = n + 1
        print(i["id"], "->", best)
        i.pop("wiki", None)
        i["photo"] = picks[i["id"]] = best[0] if best else ("own-bag.jpg" if buy else "own-pin.jpg")
        seen[i["id"]] = key(i)
ids = {i["id"] for i in items}
json.dump({k: v for k, v in seen.items() if k in ids}, open("pics/seen.json", "w"), ensure_ascii=False, indent=0)
json.dump({k: v for k, v in tries.items() if k in ids}, open("pics/tries.json", "w"))
json.dump(picks, open(os.environ.get("PICKS", "/tmp/picks.json"), "w"), ensure_ascii=False)

photos = {slug(re.sub(r"\.[a-z]+$", "", i["photo"], flags=re.I)): i["photo"] for i in items if i.get("photo")}
titles = sorted({i["wiki"] for i in items if i.get("wiki") and not i.get("photo")})
missing = [t for t in titles if not os.path.exists(f"pics/{slug(t)}.jpg")]
for k in range(0, len(missing), 50):
    part = missing[k:k + 50]
    raw = get("https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&redirects=1&prop=pageimages&piprop=thumbnail&pithumbsize=330&pilimit=50&titles=" + urllib.parse.quote("|".join(part)))
    if not raw:
        continue
    q = json.loads(raw)["query"]
    to = {r["from"]: r["to"] for r in q.get("redirects", [])}
    src = {p["title"]: p.get("thumbnail", {}).get("source") for p in q["pages"]}
    for t in part:
        url = src.get(to.get(t, t))
        data = get(url) if url else None
        if not data:
            print("no picture:", t)
            continue
        save(data, slug(t))
        time.sleep(1)

# A "photo" is the name of a file on Wikimedia Commons.
for name, file in photos.items():
    if name.startswith("own-"):   # drawn for this list, it is already in pics/
        continue
    if os.path.exists(f"pics/{name}.jpg"):
        continue
    raw = get("https://commons.wikimedia.org/w/api.php?action=query&format=json&formatversion=2&prop=imageinfo&iiprop=url&iiurlwidth=330&titles=" + urllib.parse.quote("File:" + file))
    info = json.loads(raw)["query"]["pages"][0].get("imageinfo") if raw else None
    data = get(info[0]["thumburl"]) if info else None
    if data:
        save(data, name)
    else:
        print("no picture:", file)
    time.sleep(2)
keep = {slug(t) for t in titles} | set(photos)
for f in os.listdir("pics"):
    if f.endswith(".jpg") and f[:-4] not in keep and not f.startswith("own-"):
        os.remove("pics/" + f)
have = sorted(f[:-4] for f in os.listdir("pics") if f.endswith(".jpg"))
json.dump(have, open("pics/index.json", "w"))
print(len(have), "of", len(keep), "pictures")

# The wide picture of an area comes from its "cover". To change one, change the name and delete covers/<area id>.jpg.
for a in json.load(open("list.json"))["areas"]:
    out = f"covers/{a['id']}.jpg"
    if not a.get("cover") or os.path.exists(out):
        continue
    raw = get("https://commons.wikimedia.org/w/api.php?action=query&format=json&formatversion=2&prop=imageinfo&iiprop=url&iiurlwidth=1920&titles=" + urllib.parse.quote("File:" + a["cover"]))
    info = json.loads(raw)["query"]["pages"][0].get("imageinfo") if raw else None
    data = get(info[0]["thumburl"]) if info else None
    if data:
        ImageOps.fit(Image.open(io.BytesIO(data)).convert("RGB"), (1026, 450), Image.LANCZOS, centering=(0.5, 0.4)).save(out, quality=82, optimize=True)
    else:
        print("no cover:", a["cover"])

# The tiles of the widget are larger, so they get their own copy, w/tile-<name>.jpg, from a larger original.
os.makedirs("w", exist_ok=True)
def tile(name, title, wiki):
    out = f"w/tile-{name}.jpg"
    if name not in have or os.path.exists(out):
        return
    data = None
    if not name.startswith("own-"):
        host, what = ("en.wikipedia", "&redirects=1&prop=pageimages&piprop=thumbnail&pithumbsize=500&titles=" + urllib.parse.quote(title)) if wiki else ("commons.wikimedia", "&prop=imageinfo&iiprop=url&iiurlwidth=500&titles=" + urllib.parse.quote("File:" + title))
        raw = get(f"https://{host}.org/w/api.php?action=query&format=json&formatversion=2" + what)
        p = json.loads(raw)["query"]["pages"][0] if raw else {}
        url = p.get("thumbnail", {}).get("source") if wiki else (p.get("imageinfo") or [{}])[0].get("thumburl")
        data = get(url) if url else None
        time.sleep(1)
    im = Image.open(io.BytesIO(data) if data else f"pics/{name}.jpg").convert("RGB")
    ImageOps.fit(im, (330, 330), Image.LANCZOS, centering=(0.5, 0.4)).save(out, quality=62, optimize=True, progressive=True)
for name, file in photos.items():
    tile(name, file, False)
for t in titles:
    tile(slug(t), t, True)

# w/ holds the light copies for the widget: just the pixels that it shows, so that a tap is quick.
os.makedirs("w", exist_ok=True)
small = {f"w/{n}.jpg": (f"pics/{n}.jpg", (120, 120), 72) for n in have}
small |= {f"w/cover-{f[:-4]}.jpg": ("covers/" + f, (684, 220), 60) for f in os.listdir("covers") if f.endswith(".jpg")}
for out, (src, size, q) in small.items():
    if not os.path.exists(out) or os.environ.get("REDO") or "cover-" in out:
        im = Image.open(src).convert("RGB")
        if "cover-" in out:   # the widget shows only the upper part, the rest is behind the fade
            im = im.crop((0, 0, im.width, im.height * 11 // 15))
        im.resize(size, Image.LANCZOS).save(out, quality=q, optimize=True)
for f in os.listdir("w"):
    if f.endswith(".jpg") and "w/" + f not in small and not (f.startswith("tile-") and f[5:-4] in have):
        os.remove("w/" + f)
