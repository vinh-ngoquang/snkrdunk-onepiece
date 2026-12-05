import re, json, os, sys, collections, requests
sys.path.insert(0,"scripts")
import scrape as S
items={}
for kw in [""]+S.EXTRA_KEYWORDS+["R-P","UC-P","C-P","-P [","Parallel","Event","Manga"]:
    for x in S.crawl(kw):
        if x.get("productTypeGB")!="tradingCardSingle": continue
        if (x.get("supershipLog") or {}).get("brandId")!="onepiece": continue
        m=re.search(r"trading-cards/(\d+)",x.get("link",""))
        if m: items.setdefault(m.group(1),{"id":m.group(1),"n":x["name"],"img":x.get("thumbnailUrl",""),"min":(x.get("minPrice") or {}).get("value")})
print("tổng sản phẩm OP:",len(items))
rar=collections.Counter()
for v in items.values():
    m=re.search(r"\s([A-Z]{1,3}(?:-[A-Z0-9]+)*) \[",v["n"]); rar[m.group(1) if m else "?"]+=1
print("độ hiếm:",rar.most_common(40))
cand=[v for v in items.values() if re.search(r"\s(C|UC|R)-P \[",v["n"]) and not S.NON_JP.search(v["n"])]
cand.sort(key=lambda v:v["n"].split("[")[1])
print("\n===== ỨNG VIÊN C/UC/R-P:",len(cand))
for v in cand: print(v["id"],"|",v["min"],"|",v["n"],"|",S.classify(v["n"]))
os.makedirs("out",exist_ok=True)
json.dump(cand,open("out/cand.json","w"),ensure_ascii=False)
for v in cand[:60]:
    try:
        r=S.session.get(v["img"].split("?")[0]+"?size=m",timeout=30); open(f"out/{v['id']}.webp","wb").write(r.content)
    except Exception as e: print("img lỗi",v["id"],e)
from PIL import Image, ImageDraw
import io
def setkey(n):
    s=S.set_name(n); return re.sub(r'"[^"]*"','',s).strip() or s
groups=collections.defaultdict(list)
for v in cand: groups[setkey(v["n"])+" | "+(re.search(r'"([^"]*)"',v["n"]) or [None,""])[1]].append(v)
os.makedirs("sheets",exist_ok=True)
idx=[]
k=0
allv=[]
for g,vs in sorted(groups.items()): allv+= [(g,v) for v in vs]
W,Hh,cols=110,170,10
for start in range(0,len(allv),50):
    chunk=allv[start:start+50]; rows=(len(chunk)+cols-1)//cols
    sheet=Image.new("RGB",(W*cols,Hh*rows),"white"); d=ImageDraw.Draw(sheet)
    for i,(g,v) in enumerate(chunk):
        x,y=(i%cols)*W,(i//cols)*Hh
        try:
            r=S.session.get(v["img"].split("?")[0]+"?size=s",timeout=30)
            im=Image.open(io.BytesIO(r.content)).convert("RGB"); im.thumbnail((W-6,Hh-26)); sheet.paste(im,(x+3,y+2))
        except Exception as e: pass
        d.text((x+3,y+Hh-22),f"{start+i} {v['id']}",fill="black")
        idx.append(f"{start+i}\t{v['id']}\t{v['min']}\t{v['n']}")
    sheet.save(f"sheets/s{start//50:02d}.jpg",quality=80)
open("sheets/index.tsv","w").write("\n".join(idx))
