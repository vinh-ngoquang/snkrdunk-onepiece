"""Thử nghiệm: lịch sử giao dịch SNKRDUNK bản Nhật theo khoảng thời gian. Chỉ in kết quả."""
import re, time, requests
s = requests.Session()
s.headers.update({"User-Agent": "Mozilla/5.0 Chrome/124", "Accept-Language": "ja-JP"})
for pid in ["93520", "764615"]:
    html = s.get(f"https://snkrdunk.com/apparels/{pid}", timeout=30).text
    cat = re.search(r'productCatalogId\\?"\s*:\s*(\d+)', html).group(1)
    for rng in ["all", "oneMonth", "oneWeek"]:
        for extra in [{}, {"page": 2}, {"perPage": 100}]:
            r = s.get(f"https://snkrdunk.com/v3/products/{cat}/trading-history", params={"range": rng, **extra}, timeout=30)
            tr = r.json().get("trades", [])
            print(pid, cat, rng, extra, r.status_code, len(tr), tr[0]["soldAt"] if tr else None, tr[-1]["soldAt"] if tr else None)
            time.sleep(1)
