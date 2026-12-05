import re, json, requests
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36","Accept-Language":"en-US,en;q=0.9"}
s=requests.Session();s.headers.update(H)
def listing(lid):
    h=s.get(f"https://snkrdunk.com/en/trading-cards/used/listings/{lid}",timeout=30).text
    i=h.find('"initialListing"')
    if i<0: return None
    j=i+len('"initialListing":'); d=0
    for k in range(j,len(h)):
        if h[k]=='{': d+=1
        elif h[k]=='}':
            d-=1
            if d==0: return json.loads(h[j:k+1])
for lid in ["01M93BH3NGYXKFSFHBSGERPW6C","01M905MCWRDVS0YRA3A0DY4DF7"]:
    L=listing(lid); L2=dict(L or {}); L2.pop("product",None)
    print("\n===== listing",lid); print(json.dumps(L2,ensure_ascii=False,indent=1)[:4000])
