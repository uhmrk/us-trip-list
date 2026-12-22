import io, json, os, re, time, urllib.parse, urllib.request
from PIL import Image, ImageOps

UA = {"User-Agent": "us-trip-list/1.0 (https://github.com/uhmrk/us-trip-list)"}
slug = lambda t: re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")   # the widget makes the same name

def get(url):
    for wait in (2, 10, 30, 0):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
        except Exception as e:
            print("retry", url[:90], e)
            time.sleep(wait)

os.makedirs("pics", exist_ok=True)
titles = sorted({i["wiki"] for a in json.load(open("list.json"))["areas"] for i in a["items"] if i.get("wiki")})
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
        im = ImageOps.fit(Image.open(io.BytesIO(data)).convert("RGB"), (144, 144), Image.LANCZOS, centering=(0.5, 0.4))
        im.save(f"pics/{slug(t)}.jpg", quality=82, optimize=True)
        time.sleep(1)
keep = {slug(t) for t in titles}
for f in os.listdir("pics"):
    if f.endswith(".jpg") and f[:-4] not in keep:
        os.remove("pics/" + f)
have = sorted(f[:-4] for f in os.listdir("pics") if f.endswith(".jpg"))
json.dump(have, open("pics/index.json", "w"))
print(len(have), "of", len(titles), "pictures")
