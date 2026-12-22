import io,json,time,urllib.parse,urllib.request
from PIL import Image,ImageOps,ImageDraw
UA={"User-Agent":"us-trip-list/1.0 (https://github.com/uhmrk/us-trip-list)"}
Q={"dc":["Washington Monument Lincoln Memorial Capitol aerial skyline","Washington DC skyline sunset","United States Capitol dusk"],"philly":["Philadelphia skyline","Philadelphia skyline dusk","Center City Philadelphia skyline Schuylkill"],"snow":["Pocono Mountains winter snow","snowy forest mountains Pennsylvania winter","ski resort snow trees"],"niagara":["Niagara Falls panorama American Falls","Horseshoe Falls Niagara","Niagara Falls winter"],"nyc":["Manhattan skyline Empire State Building","New York City skyline dusk","Midtown Manhattan skyline"],"nearby":["shopping mall interior Christmas","shopping mall atrium","American strip mall dusk"],"buy":["Christmas market lights stalls","Christmas presents wrapped","Fifth Avenue Christmas shop windows"]}
def get(u):
    time.sleep(2.5)
    for w in (30,60,90,120):
        try:return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read()
        except Exception as e:print(e,u[:110],flush=True);time.sleep(w)
out={}
for k,qs in Q.items():
    c=[]
    for q in qs:
        r=get("https://commons.wikimedia.org/w/api.php?action=query&format=json&formatversion=2&generator=search&gsrnamespace=6&gsrlimit=12&gsrsearch="+urllib.parse.quote(q+" filetype:bitmap")+"&prop=imageinfo&iiprop=url|size|extmetadata&iiextmetadatafilter=LicenseShortName&iiurlwidth=500")
        n=0
        for p in sorted(json.loads(r).get("query",{}).get("pages",[]),key=lambda p:p["index"]) if r else []:
            i=p["imageinfo"][0]
            if n<4 and i["width"]>1500 and 1.2<i["width"]/i["height"]<3.2 and p["title"] not in [x[0] for x in c]: c.append((p["title"],i["thumburl"],i["extmetadata"].get("LicenseShortName",{}).get("value")));n+=1
    if not c:
        print("nothing",k);out[k]=c;continue
    row=Image.new("RGB",(4*300,((len(c)+3)//4)*170),"white");d=ImageDraw.Draw(row)
    for n,(t,u,l) in enumerate(c):
        b=get(u)
        if b:row.paste(ImageOps.fit(Image.open(io.BytesIO(b)).convert("RGB"),(296,152)),(n%4*300,n//4*170+16))
        d.text((n%4*300+4,n//4*170+2),f"{k} {n}",fill="red")
    row.save(f"search/cover-{k}.jpg",quality=82);out[k]=c
json.dump(out,open("search/covers.json","w"),indent=0,ensure_ascii=False)
