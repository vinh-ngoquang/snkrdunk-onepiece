import re, json, html as H_, requests
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36","Accept-Language":"ja,en;q=0.8"}
s=requests.Session();s.headers.update(H)
def show(t,x,n=2000): print(f"\n===== {t}\n{x[:n] if isinstance(x,str) else json.dumps(x,ensure_ascii=False)[:n]}")
def title(u):
    r=s.get(u,timeout=30); m=re.search(r"<title>(.*?)</title>",r.text,re.S); return r.status_code,H_.unescape(m.group(1).strip()) if m else "",r.text
c,t,h=title("https://snkrdunk.com/apparels/728157"); show("JP 728157",f"{c} {t}")
for k in ["漫画","コミ","イベント","パラレル","productCatalogId","\"tags\"","category"]:
    i=h.find(k)
    if i>=0: show("ctx "+k,h[max(0,i-300):i+300],600)
r=s.get("https://snkrdunk.com/en/v2/search",params={"keyword":"OP14-118","page":1,"perPage":100,"stock":"any","brandIds":"onepiece"},headers={"Accept":"application/json"},timeout=30)
ps=(r.json().get("search") or {}).get("products") or []
show("EN search OP14-118",str(len(ps)))
for p in ps: print(p.get("link"),"|",p.get("name"),"|",p.get("productTypeGB"))
show("sample product keys",list(ps[0].keys()) if ps else "")
show("search top keys",list(r.json().get("search",{}).keys()))
show("search other",{k:v for k,v in r.json().get("search",{}).items() if k!="products"},3000)
for p in ps:
    m=re.search(r"trading-cards/(\d+)",p.get("link",""))
    if m:
        c,t,_=title("https://snkrdunk.com/apparels/"+m.group(1)); print("JP",m.group(1),c,t)
