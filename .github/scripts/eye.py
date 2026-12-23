"""Finds a picture for an item and LOOKS at it: an open image model (CLIP) scores how well each photo shows the words. Free, no key, runs in the Action."""
import io, json, re, time, urllib.parse
from PIL import Image

COLORS = "white black red blue green yellow orange pink purple brown gray grey silver gold beige navy".split()
JUNK = ["a map", "a chart or a diagram", "a logo or a sign with text", "a collage of several photos", "a scan of an old book page or an engraving", "a screenshot", "a blurry photo of something else", "an empty room"]
PEOPLE = ["a portrait of a person's face", "a woman wearing clothes", "a man wearing clothes", "a crowd of people"]
_m = None

def model():
    global _m
    if _m is None:
        import torch
        from transformers import CLIPModel, CLIPProcessor
        n = "openai/clip-vit-large-patch14"
        _m = (torch, CLIPModel.from_pretrained(n).eval(), CLIPProcessor.from_pretrained(n))
    return _m

def others(look, thing):
    """What the photo could wrongly be: junk, the same thing in another color, and for a thing to buy, people."""
    out = list(JUNK) + (PEOPLE if thing else [])
    words = look.lower().split()
    for c in COLORS:
        if c in words:
            out += [f"a photo of {' '.join(o if w == c else w for w in words)}" for o in COLORS if o != c and {o, c} != {"gray", "grey"}]
            break
    return out

def score(images, look, thing=False):
    """For each image: (how sure that it shows the words and nothing wrong, 0 to 1; how close it is to the words; what else it looks like)."""
    torch, m, p = model()
    texts = [f"a photo of {look}"] + others(look, thing)
    with torch.no_grad():
        x = p(text=texts, images=images, return_tensors="pt", padding=True, truncation=True)
        o = m(**x)
    out = []
    for row in o.logits_per_image:
        q = row.softmax(0)
        k = int(row[1:].argmax()) + 1
        out.append((round(float(q[0]), 3), round(float(row[0]) / 100, 3), texts[k]))
    return out

INFO = "&prop=imageinfo&iiprop=url%7Cmime&iiurlwidth=330"
API = "https://commons.wikimedia.org/w/api.php?action=query&format=json&formatversion=2"
quiet = False   # True when the search was too busy to answer, so it is worth trying again later

def pages(get, url):
    raw = get(url)
    d = json.loads(raw) if raw else {}
    p = sorted(d.get("query", {}).get("pages", []), key=lambda p: p.get("index", 0))
    return [x for x in p if (x.get("imageinfo") or [{}])[0].get("mime") in ("image/jpeg", "image/png", "image/webp")]

def search(get, words, n=20):
    """The search is often too busy, and then it answers with nothing. So it is asked twice, and it is never the only source."""
    global quiet
    for wait in (6, 0):
        p = pages(get, API + INFO + f"&generator=search&gsrnamespace=6&gsrlimit={n}&gsrsearch=" + urllib.parse.quote(words + " filetype:bitmap"))
        if p:
            return p
        time.sleep(wait)
    quiet = True
    return []

def category(get, words):
    """The files in the categories of that name, such as "Panera Bread" or "Snow globes"."""
    w = words[0].upper() + words[1:]
    names = [w] if w[-1] == "s" else [w, w + "s", w + "es"]
    out = []
    for n in names:
        out += pages(get, API + INFO + "&generator=categorymembers&gcmtype=file&gcmlimit=40&gcmtitle=" + urllib.parse.quote("Category:" + n))
    return out

def article(get, words):
    """The first picture of the Wikipedia article of that name. It is judged like all others."""
    raw = get("https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&redirects=1&prop=pageimages&piprop=name&titles=" + urllib.parse.quote(words))
    p = (json.loads(raw).get("query", {}).get("pages") or [{}])[0] if raw else {}
    return pages(get, API + INFO + "&titles=" + urllib.parse.quote("File:" + p["pageimage"].replace("_", " "))) if p.get("pageimage") else []

def named(get, words):
    return category(get, words) + article(get, words)

def good(sure, close):
    """Tried on 22 searches: a red T-shirt for a white one has 0.004, a map for a ski slope 0.03, right ones 1.0 and 0.25 or more."""
    return sure >= 0.9 and close >= 0.25 or sure >= 0.6 and close >= 0.28

def old(im, look):
    """A black and white photo, unless the thing itself has no color."""
    from PIL import ImageStat
    return ImageStat.Stat(im.convert("HSV")).mean[1] < 14 and not set(look.lower().split()) & {"white", "black", "gray", "grey", "silver"}

def find(get, look, thing=False, shows=None):
    """`look` is searched, `shows` (or `look`) is what the photo is judged by. The best picture that passes, as (file name, sure, close), or None. First all the words, then fewer. The photo is always judged by ALL the words."""
    seen, words = set(), look.split()
    fewer = [" ".join(words[1:]), " ".join(words[-2:])] if len(words) > 1 else []
    plan = [(f, q) for q in dict.fromkeys([look] + fewer) for f in (named, search)]
    for source, q in plan:
        names, ims = [], []
        for p in source(get, q):
            name = p["title"].split(":", 1)[1]
            if name in seen or not p.get("imageinfo"):
                continue
            seen.add(name)
            data = get(p["imageinfo"][0]["thumburl"])
            time.sleep(0.5)
            try:
                im = square(Image.open(io.BytesIO(data)).convert("RGB"))
                if not old(im, look):
                    ims.append(im)
                    names.append(name)
            except Exception:
                pass
        s = [x for k in range(0, len(ims), 16) for x in score(ims[k:k + 16], shows or look, thing)]
        for n, x in zip(names, s):
            print("   ", source.__name__, *x, n)
        ok = [(b, a, n) for (a, b, _), n in zip(s, names) if good(a, b)]
        if ok:
            b, a, n = max(ok)
            return n, a, b
    return None

def square(im, size=224):
    from PIL import ImageOps
    return ImageOps.fit(im, (size, size), Image.LANCZOS, centering=(0.5, 0.4))   # what the list really shows
