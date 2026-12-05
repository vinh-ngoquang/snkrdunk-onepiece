import re, json, os, sys, io
sys.path.insert(0,"scripts")
import scrape as S, cardrush as C
from PIL import Image, ImageDraw
os.makedirs("sheets",exist_ok=True)
cr=[]
for kw in ["漫画絵","パラレル/漫画絵"]:
    for it in C.search(kw):
        if "漫画絵" in it["name"] and it not in cr: cr.append(it)
print("Cardrush có 漫画絵:",len(cr))
codes={}
for it in cr:
    m=re.search(r"[{｛]([A-Z]+\d*-\d+)",it["name"])
    if not m: continue
    c=m.group(1); d=codes.setdefault(c,{"cr":[]}); d["cr"].append(it)
print("số mã:",len(codes))
rate=S.usd_jpy()
rows=[]
for code,d in sorted(codes.items()):
    seen={}
    for x in S.crawl(code,max_pages=3):
        if x.get("productTypeGB")!="tradingCardSingle": continue
        if (x.get("supershipLog") or {}).get("brandId")!="onepiece": continue
        n=x["name"]
        if S.NON_JP.search(n) or f"[{code}]" not in n: continue
        m=re.search(r"trading-cards/(\d+)",x.get("link",""))
        if m: seen[m.group(1)]={"id":m.group(1),"n":n,"img":x.get("thumbnailUrl","")}
    sn=[v for v in seen.values() if re.search(r"\s[A-Z]+-P \[",v["n"])]
    for v in sn: S.add_prices(v)
    crA=[i for i in d["cr"] if not i["name"].startswith(("〔","【","《"))]
    rows.append({"code":code,"cr":d["cr"],"crA":crA,"sn":sn,"other":[v["n"] for v in seen.values() if v not in sn]})
fx=lambda u:None if not u else round((u-10)*rate)
lines=[]
for r in rows:
    a=r["crA"][0] if r["crA"] else None
    lines.append(f"## {r['code']}  Cardrush: {a['name'] if a else r['cr'][0]['name']} ¥{a['price'] if a else '-'} tồn {a['stock'] if a else '-'}")
    for v in r["sn"]:
        lines.append(f"   SNKR {v['id']} | {v['n']} | A {fx(v['a'])} ({v['ac']}) | PSA10 {fx(v['p'])} ({v['pc']}) | nhóm hiện tại: {S.classify(v['n'])}")
    if not r["sn"]: lines.append("   SNKR: không có sản phẩm -P. Sản phẩm cùng mã: "+" / ".join(r["other"][:6]))
txt="\n".join(lines); print("\n===== KẾT QUẢ\n"+txt); open("sheets/result.txt","w").write(txt)
json.dump(rows,open("sheets/rows.json","w"),ensure_ascii=False)
W,Hh=120,190; cells=[]
for r in rows:
    a=r["crA"][0] if r["crA"] else r["cr"][0]; cells.append(("CR "+r["code"],a["img"]))
    for v in r["sn"]: cells.append(("SN "+v["id"],v["img"]))
cols=10; sheet=Image.new("RGB",(W*cols,Hh*((len(cells)+cols-1)//cols)),"white"); dr=ImageDraw.Draw(sheet)
for i,(lab,u) in enumerate(cells):
    try:
        ses=C.session if lab.startswith("CR") and hasattr(C,"session") else S.session
        im=Image.open(io.BytesIO(ses.get(u,timeout=30).content)).convert("RGB"); im.thumbnail((W-6,Hh-22)); sheet.paste(im,(i%cols*W+3,i//cols*Hh+2))
    except Exception as e: print("img",lab,e)
    dr.text((i%cols*W+3,i//cols*Hh+Hh-18),lab,fill="black")
sheet.save("sheets/sheet.jpg",quality=82)
