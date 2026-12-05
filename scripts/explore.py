import re, json, os, sys, io
sys.path.insert(0,"scripts")
import scrape as S
from PIL import Image, ImageDraw
os.makedirs("sheets",exist_ok=True)
L=[]
for p in range(1,4):
    j=S.get_json("/v2/products/SW---728157/used-listings",{"page":p,"perPage":100,"isOnlyOnSale":"true"})
    l=(j or {}).get("usedListings") or []
    if not l: break
    L+=l
print("số tin:",len(L)); print(json.dumps(L[0],ensure_ascii=False)[:1500])
L.sort(key=lambda x:(x.get("condition",""),(x.get("price") or {}).get("value",0)))
W,Hh,cols=110,175,10
sheet=Image.new("RGB",(W*cols,Hh*((len(L)+cols-1)//cols)),"white");d=ImageDraw.Draw(sheet)
idx=[]
for i,x in enumerate(L):
    u=x.get("thumbnailUrl") or (x.get("imageUrls") or [""])[0]
    try:
        im=Image.open(io.BytesIO(S.session.get(u,timeout=30).content)).convert("RGB");im.thumbnail((W-6,Hh-30));sheet.paste(im,(i%cols*W+3,i//cols*Hh+2))
    except Exception as e: pass
    pr=x.get("price"); pv=pr.get("value") if isinstance(pr,dict) else pr
    d.text((i%cols*W+3,i//cols*Hh+Hh-26),f"{i} {x.get('condition','')}\n${pv}",fill="black")
    idx.append(f"{i}\t{x.get('uid') or x.get('id')}\t{x.get('condition')}\t{pv}")
sheet.save("sheets/l728157.jpg",quality=82); open("sheets/index.tsv","w").write("\n".join(idx))
