import re, json, sys, requests
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36","Accept-Language":"en-US,en;q=0.9"}
s=requests.Session();s.headers.update(H)
LID="01M93BH3NGYXKFSFHBSGERPW6C"
def show(t,x,n=1500): print(f"\n===== {t}\n{x[:n] if isinstance(x,str) else json.dumps(x,ensure_ascii=False)[:n]}")
r=s.get(f"https://snkrdunk.com/en/trading-cards/used/listings/{LID}",timeout=30)
h=r.text; show("listing status",str(r.status_code))
show("product links",str(sorted(set(re.findall(r"trading-cards/(\d+)",h)))))
for k in ["productId","productName","\"name\"","categor","tag","series","event","Event","manga","Manga"]:
    for m in list(re.finditer(re.escape(k),h))[:3]:
        show("ctx "+k,h[max(0,m.start()-200):m.start()+300],600)
for path in [f"/en/v1/used-listings/{LID}",f"/en/v2/used-listings/{LID}",f"/en/v1/trading-cards/used/listings/{LID}"]:
    r=s.get("https://snkrdunk.com"+path,headers={"Accept":"application/json"},timeout=30); show(path,f"{r.status_code} {r.text}",2500)
pids=sorted(set(re.findall(r"trading-cards/(\d+)",h)))
open("/tmp/pids","w").write(" ".join(pids))
