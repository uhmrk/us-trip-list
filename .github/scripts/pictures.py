import io, json, os, re, time, urllib.parse, urllib.request
from PIL import Image, ImageOps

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
items = [i for a in json.load(open("list.json"))["areas"] for i in a["items"]]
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
