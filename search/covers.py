import io,json,time,urllib.parse,urllib.request
from PIL import Image,ImageOps,ImageDraw
UA={"User-Agent":"us-trip-list/1.0 (https://github.com/uhmrk/us-trip-list)"}
def get(u):
    time.sleep(2.5)
    for w in (30,60,90,120):
        try:return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read()
        except Exception as e:print(e,u[:110],flush=True);time.sleep(w)
P=json.load(open("search/pick.json"));src={}
for w in ("National Mall","Washington Monument","United States Capitol","Lincoln Memorial","Washington, D.C."):
    r=get("https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&redirects=1&prop=pageimages&piprop=name&titles="+urllib.parse.quote(w))
    p=json.loads(r)["query"]["pages"][0] if r else {}
    if p.get("pageimage"):P["dc-"+w.split()[-1].strip(".,").lower()]="File:"+p["pageimage"].replace("_"," ")
for k,t in P.items():
    r=get("https://commons.wikimedia.org/w/api.php?action=query&format=json&formatversion=2&prop=imageinfo&iiprop=url|extmetadata&iiextmetadatafilter=LicenseShortName|Artist&iiurlwidth=1280&titles="+urllib.parse.quote(t))
    i=(json.loads(r)["query"]["pages"][0].get("imageinfo") or [None])[0] if r else None
    b=get(i["thumburl"]) if i else None
    if not b:print("no",k,t);continue
    im=Image.open(io.BytesIO(b)).convert("RGB");im.thumbnail((1280,1280));im.save(f"search/big-{k}.jpg",quality=88);src[k]=[t,i["extmetadata"].get("LicenseShortName",{}).get("value")]
json.dump(src,open("search/src.json","w"),ensure_ascii=False,indent=0)
