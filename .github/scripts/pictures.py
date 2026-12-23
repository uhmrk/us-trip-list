import io, json, os, re, time, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageOps

UA = {"User-Agent": "us-trip-list/1.0 (https://github.com/uhmrk/us-trip-list)"}
slug = lambda t: re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")   # the widget makes the same name

def get(url):
    for wait in (10, 30, 60, 0):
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
# The first picture of an article is often the wrong thing (a red T-shirt for a white one). So things to buy never use "wiki".
for a in areas:
    for i in a["items"]:
        if a["id"] == "buy":
            i.pop("wiki", None)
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
    if f.endswith(".jpg") and f[:-4] not in keep:
        os.remove("pics/" + f)
have = sorted(f[:-4] for f in os.listdir("pics") if f.endswith(".jpg"))
json.dump(have, open("pics/index.json", "w"))
print(len(have), "of", len(keep), "pictures")

# "look" says in plain words what the picture must show. The search only offers choices, numbered, in pics/choose/<item id>.jpg, with the file names in <item id>.json.
# Somebody looks at them and writes the right name into "photo". Until then the item has no picture: none is better than a wrong one.
os.makedirs("pics/choose", exist_ok=True)
open_ids = {i["id"]: i["look"] for i in items if i.get("look") and not i.get("photo")}
for i, look in open_ids.items():
    note = f"pics/choose/{i}.json"
    if os.path.exists(note) and json.load(open(note))["look"] == look:
        continue
    url = "https://commons.wikimedia.org/w/api.php?action=query&format=json&formatversion=2&generator=search&gsrnamespace=6&gsrlimit=12&prop=imageinfo&iiprop=url&iiurlwidth=330&gsrsearch=" + urllib.parse.quote(look + " filetype:bitmap")
    pages = []
    for wait in (5, 20, 45, 0):   # the search is often "too busy", and then it answers with no pages
        raw = get(url)
        pages = sorted(json.loads(raw).get("query", {}).get("pages", []), key=lambda p: p["index"]) if raw else []
        if pages:
            break
        print("no choices yet:", look, (raw or b"")[:200])
        time.sleep(wait)
    if not pages:
        continue
    sheet, names = Image.new("RGB", (4 * 230, 3 * 250), "white"), {}
    for p in pages:
        data = get(p["imageinfo"][0]["thumburl"])
        time.sleep(1)
        if not data:
            continue
        n = len(names); x, y = n % 4 * 230, n // 4 * 250
        sheet.paste(ImageOps.fit(Image.open(io.BytesIO(data)).convert("RGB"), (216, 216), Image.LANCZOS, centering=(0.5, 0.4)), (x + 7, y + 4))
        ImageDraw.Draw(sheet).text((x + 10, y + 222), str(n + 1), fill="black", font=ImageFont.load_default(20))
        names[str(n + 1)] = p["title"].split(":", 1)[1]
    sheet.save(f"pics/choose/{i}.jpg", quality=80)
    json.dump({"look": look, "photo": names}, open(note, "w"), ensure_ascii=False, indent=1)
for f in os.listdir("pics/choose"):
    if f.rsplit(".", 1)[0] not in open_ids:
        os.remove("pics/choose/" + f)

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
    if f.endswith(".jpg") and "w/" + f not in small:
        os.remove("w/" + f)
