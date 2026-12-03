"""Lấy giá thẻ One Piece (SPC / Manga / Promo, bản tiếng Nhật) trên SNKRDUNK
và dựng trang site/index.html so sánh giá thấp nhất Rank A vs PSA 10 (yên).

Chạy:  python scripts/scrape.py
"""
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

BASE = "https://snkrdunk.com/en"
ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
DATA = ROOT / "data"
VN = timezone(timedelta(hours=7))
FALLBACK_RATE = 156.8

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://snkrdunk.com/en/",
}

# (nhóm, từ khóa, chỉ lọc One Piece qua tham số brandIds?, regex tên bắt buộc)
GROUPS = [
    ("SPC", "spc", False, re.compile(r"SPC")),
    ("Manga", "Manga Alt Art", True, re.compile(r"Manga Alt Art|Comic Parallel", re.I)),
    ("Manga", "Comic Parallel", True, re.compile(r"Manga Alt Art|Comic Parallel", re.I)),
    ("Promo", "Promotional Card", True, None),
]
NON_JP = re.compile(r"\[(EN|CN|FR|ZH|KR|Aisa ver\.|Asia ver\.)\]|for Asia|\[English Ver\.\]", re.I)

session = requests.Session()
session.headers.update(HEADERS)


def get_json(path, params, tries=4):
    for i in range(tries):
        try:
            r = session.get(BASE + path, params=params, timeout=30)
            if r.status_code == 200:
                return r.json()
            print(f"  HTTP {r.status_code} {path} {params}", file=sys.stderr)
        except requests.RequestException as e:
            print(f"  lỗi {e} {path}", file=sys.stderr)
        time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"Không lấy được {path} {params}")


def list_cards():
    items = {}
    for group, kw, brand_only, must in GROUPS:
        for page in range(1, 60):
            params = {
                "keyword": kw, "page": page, "perPage": 100, "stock": "any",
                "itemConditions": "brand_new,brand_new_sealed",
            }
            if brand_only:
                params["brandIds"] = "onepiece"
            prods = get_json("/v2/search", params)["search"].get("products") or []
            if not prods:
                break
            for x in prods:
                if x.get("productTypeGB") != "tradingCardSingle":
                    continue
                if (x.get("supershipLog") or {}).get("brandId") != "onepiece":
                    continue
                name = x["name"]
                if must and not must.search(name):
                    continue
                if NON_JP.search(name):
                    continue
                m = re.search(r"trading-cards/(\d+)", x.get("link", ""))
                if not m:
                    continue
                pid = m.group(1)
                items.setdefault(pid, {"id": pid, "g": group, "n": name, "img": x.get("thumbnailUrl", "")})
        print(f"{group:6s} '{kw}': tổng {len(items)} thẻ")
    return list(items.values())


def lowest(pid, cond):
    j = get_json(f"/v2/products/SW---{pid}/used-listings",
                 {"page": 1, "perPage": 1, "condition": cond, "isOnlyOnSale": "true"})
    lst = j.get("usedListings") or []
    if not lst:
        return None, 0
    try:
        cnt = int(j.get("listingCount") or 0)
    except (TypeError, ValueError):
        cnt = 0
    return lst[0]["price"]["value"], cnt


def add_prices(card):
    card["a"], card["ac"] = lowest(card["id"], "like_new")
    card["p"], card["pc"] = lowest(card["id"], "psa_10")
    card["en"] = False
    return card


def usd_jpy():
    for url, pick in [
        ("https://open.er-api.com/v6/latest/USD", lambda j: j["rates"]["JPY"]),
        ("https://api.frankfurter.app/latest?from=USD&to=JPY", lambda j: j["rates"]["JPY"]),
    ]:
        try:
            return round(float(pick(requests.get(url, timeout=20).json())), 2)
        except Exception as e:  # noqa: BLE001
            print(f"  tỷ giá lỗi {url}: {e}", file=sys.stderr)
    return FALLBACK_RATE


def main():
    cards = list_cards()
    if len(cards) < 50:
        sys.exit(f"Chỉ lấy được {len(cards)} thẻ – có thể SNKRDUNK chặn, dừng để giữ trang cũ.")
    with ThreadPoolExecutor(max_workers=6) as ex:
        cards = list(ex.map(add_prices, cards))
    cards.sort(key=lambda c: int(c["id"]))

    rate = usd_jpy()
    now = datetime.now(VN)
    SITE.mkdir(exist_ok=True)
    DATA.mkdir(exist_ok=True)

    data_js = json.dumps(cards, ensure_ascii=False).replace("<", "\\x3c")
    html = (ROOT / "scripts" / "template.html").read_text(encoding="utf-8")
    html = (html.replace("__DATA__", data_js)
                .replace("__RATE_TXT__", f"{rate:,.2f}".replace(",", " ").replace(".", ","))
                .replace("__RATE__", str(rate))
                .replace("__UPDATED_DATE__", now.strftime("%d/%m/%Y"))
                .replace("__UPDATED__", now.strftime("%H:%M %d/%m/%Y")))
    (SITE / "index.html").write_text(html, encoding="utf-8")

    snapshot = {"updated": now.isoformat(), "usd_jpy": rate, "cards": cards}
    (SITE / "data.json").write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")
    (DATA / f"{now:%Y-%m-%d}.json").write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")

    both = sum(1 for c in cards if c["a"] and c["p"])
    print(f"Xong: {len(cards)} thẻ, {both} có cả A và PSA 10, USD/JPY {rate}")


if __name__ == "__main__":
    main()
