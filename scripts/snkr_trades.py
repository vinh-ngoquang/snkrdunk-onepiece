"""Số giao dịch đã bán trên SNKRDUNK (bản Nhật): 7 ngày gần nhất và 7 ngày trước đó.

- Trang thẻ bản Nhật https://snkrdunk.com/apparels/{id} chứa "productCatalogId" (mã dùng cho lịch sử giao dịch).
  Mã này cố định nên được lưu vào data/jp_catalog.json, mỗi thẻ chỉ tải trang một lần.
- /v3/products/{catalogId}/trading-history luôn trả 20 giao dịch gần nhất (không phân trang, không lọc được).
  Vì vậy mỗi ngày gộp giao dịch mới vào data/trades.json (giữ toàn bộ) để đếm đủ cho thẻ bán chạy.
- Đếm mọi hạng (A, B, PSA10, PSA9...). Trường trên thẻ:
    t7  = số giao dịch 7 ngày gần nhất,  t7p = 7 ngày trước đó,
    t7m / t7pm = True nếu dữ liệu chưa đủ để chắc chắn (con số là "ít nhất").
"""
import datetime as dt
import json
import re
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
CAT_FILE = ROOT / "data" / "jp_catalog.json"
TRADES_FILE = ROOT / "data" / "trades.json"
KEEP_DAYS = None  # giữ toàn bộ giao dịch (lịch sử giá bán thật), không xoá
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
      "Accept-Language": "ja-JP,ja;q=0.9"}

_local = threading.local()


def _session():
    if not hasattr(_local, "s"):
        _local.s = requests.Session()
        _local.s.headers.update(UA)
    return _local.s


def _get(url, **kw):
    for attempt in range(4):
        try:
            r = _session().get(url, timeout=30, **kw)
            if r.status_code == 429:
                time.sleep(30 * (attempt + 1))
                continue
            return r
        except requests.RequestException:
            time.sleep(5 * (attempt + 1))
    return None


def catalog_id(card_id):
    r = _get(f"https://snkrdunk.com/apparels/{card_id}")
    if r is None or r.status_code != 200:
        return None
    m = re.search(r'productCatalogId\\?"\s*:\s*(\d+)', r.text)
    return int(m.group(1)) if m else None


def history(cat):
    r = _get(f"https://snkrdunk.com/v3/products/{cat}/trading-history", params={"range": "all"})
    if r is None or r.status_code != 200:
        return None
    try:
        return [[t["soldAt"], t.get("title", ""), t.get("price")] for t in r.json().get("trades", [])]
    except ValueError:
        return None


def _load(p, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _merge(old, new):
    """Gộp hai danh sách giao dịch, giữ đúng số lần lặp (2 giao dịch giống hệt nhau vẫn là 2)."""
    co, cn = Counter(map(tuple, old)), Counter(map(tuple, new))
    out = []
    for k in set(co) | set(cn):
        out += [list(k)] * max(co[k], cn[k])
    return sorted(out, key=lambda t: t[0], reverse=True)


def _ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def attach(cards, workers=3, pause=0.4):
    cats = _load(CAT_FILE, {})
    store = _load(TRADES_FILE, {"cards": {}})
    st = store.setdefault("cards", {})
    now = dt.datetime.now(dt.timezone.utc)
    w1, w2 = now - dt.timedelta(days=7), now - dt.timedelta(days=14)

    todo = [c for c in cards if str(c["id"]) not in cats]

    def get_cat(c):
        time.sleep(pause)
        return str(c["id"]), catalog_id(c["id"])

    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for cid, cat in ex.map(get_cat, todo):
            if cat:
                cats[cid] = cat
    print(f"SNKRDUNK JP: thêm mã giao dịch cho {sum(1 for c in todo if str(c['id']) in cats)}/{len(todo)} thẻ mới ({time.monotonic()-t0:.0f}s)")

    def get_hist(c):
        time.sleep(pause)
        cat = cats.get(str(c["id"]))
        return str(c["id"]), (history(cat) if cat else None)

    t0, ok = time.monotonic(), 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for cid, tr in ex.map(get_hist, cards):
            rec = st.setdefault(cid, {"since": None, "trades": []})
            if tr is None:
                continue
            ok += 1
            # "since": từ thời điểm này trở về sau đã thấy đủ mọi giao dịch
            oldest = tr[-1][0] if len(tr) >= 20 else "1970-01-01T00:00:00Z"
            if rec["since"] is None or rec.get("last_fetch") is None:
                rec["since"] = oldest
            else:
                # lần trước đã đủ tới last_fetch; lần này đủ từ oldest -> liên tục nếu oldest <= last_fetch
                rec["since"] = rec["since"] if oldest <= rec["last_fetch"] else oldest
            rec["last_fetch"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
            keep = (now - dt.timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ") if KEEP_DAYS else ""
            rec["trades"] = [t for t in _merge(rec["trades"], tr) if t[0] >= keep]
    print(f"SNKRDUNK JP: lịch sử giao dịch {ok}/{len(cards)} thẻ ({time.monotonic()-t0:.0f}s)")

    for c in cards:
        rec = st.get(str(c["id"]))
        if not rec or rec.get("last_fetch") is None:
            c["t7"] = c["t7p"] = None
            continue
        ts = [_ts(t[0]) for t in rec["trades"]]
        since = _ts(rec["since"])
        c["t7"] = sum(1 for x in ts if x > w1)
        c["t7p"] = sum(1 for x in ts if w2 < x <= w1)
        c["t7m"] = since > w1          # chưa đủ dữ liệu cho cả 7 ngày gần nhất
        c["t7pm"] = since > w2         # chưa đủ cho 7 ngày trước đó

    CAT_FILE.write_text(json.dumps(cats, separators=(",", ":")), encoding="utf-8")
    store["updated"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    TRADES_FILE.write_text(json.dumps(store, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return cards


if __name__ == "__main__":
    # thử nhanh: python scripts/snkr_trades.py 764615 93520
    cs = [{"id": i} for i in sys.argv[1:]]
    attach(cs)
    print(cs)
