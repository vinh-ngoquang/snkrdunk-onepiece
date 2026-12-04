"""Thử nghiệm: lấy giá từ SNKRDUNK bản Nhật cho vài thẻ, so với bản tiếng Anh. Chỉ in kết quả, không ghi gì."""
import json
import re
import sys
import time

import requests

IDS = ["764615", "766293"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
      "Accept-Language": "ja-JP,ja;q=0.9"}
s = requests.Session()
s.headers.update(UA)
COND = {"trading_card_single_nearly_unused": "A", "trading_card_single_psa10": "PSA10", "trading_card_single_psa9": "PSA9"}


def chips(html):
    i = html.find('"chips":[')
    if i < 0:
        return None
    i += len('"chips":')
    depth, j = 0, i
    for j in range(i, len(html)):          # tìm dấu ] đóng mảng (đếm ngoặc)
        ch = html[j]
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                break
    try:
        arr = json.loads(html[i:j + 1])
    except ValueError as e:
        return f"parse-error {e} {html[i:i+120]!r}"
    for c in arr:
        if c.get("conditionCode") == "trading_card_single_psa10":
            print("  RAW PSA10 chip:", json.dumps(c, ensure_ascii=False)[:400])
    return {COND[c["conditionCode"]]: (c.get("usedMinPrice"), c.get("listingCount", 0))
            for c in arr if c.get("conditionCode") in COND}


def en(pid, cond):
    r = s.get(f"https://snkrdunk.com/en/v2/products/SW---{pid}/used-listings",
              params={"page": 1, "perPage": 1, "condition": cond, "isOnlyOnSale": "true"}, timeout=30)
    j = r.json()
    u = j.get("usedListings") or []
    return (u[0]["price"]["value"] if u else None, j.get("listingCount"))


for pid in IDS:
    print("=" * 70)
    t0 = time.time()
    r = s.get(f"https://snkrdunk.com/apparels/{pid}", timeout=30, allow_redirects=True)
    html = r.text
    cat = re.search(r'productCatalogId\\?"\s*:\s*(\d+)', html)
    title = re.search(r"<title>(.*?)</title>", html)
    print(f"{pid}: HTTP {r.status_code} final={r.url} {len(html)//1024}KB {time.time()-t0:.1f}s")
    print("  title:", title.group(1)[:90] if title else None)
    print("  JP chips:", chips(html))
    print("  catalogId:", cat.group(1) if cat else None)
    try:
        print("  EN A:", en(pid, "like_new"), " EN PSA10:", en(pid, "psa_10"))
    except Exception as e:
        print("  EN error", e)
    if cat:
        h = s.get(f"https://snkrdunk.com/v3/products/{cat.group(1)}/trading-history", params={"range": "all"}, timeout=30)
        try:
            tr = h.json().get("trades", [])
            by = {}
            for x in tr:
                by[x["title"]] = by.get(x["title"], 0) + 1
            print(f"  history: HTTP {h.status_code} {len(tr)} trades, {by}, newest={tr[0]['soldAt'] if tr else None}, oldest={tr[-1]['soldAt'] if tr else None}")
        except ValueError:
            print(f"  history: HTTP {h.status_code} not JSON: {h.text[:120]!r}")
    time.sleep(1.5)
sys.exit(0)
