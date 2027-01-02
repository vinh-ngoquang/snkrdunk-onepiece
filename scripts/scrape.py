"""Lấy giá thẻ One Piece (SPC / Manga / Promo, bản tiếng Nhật) trên SNKRDUNK
và dựng trang site/index.html so sánh giá thấp nhất Rank A vs PSA 10 (yên).

Chạy:  python scripts/scrape.py
"""
import json
import os
import re
import sys
import threading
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

NON_JP = re.compile(r"\[(EN|CN|CHN|FR|ZH|KR|Aisa ver\.|Asia ver\.)\]|for Asia|\[English Ver\.\]|(China|Chinese|English) Version", re.I)
SPC_RE = re.compile(r"SPC")
MANGA_RE = re.compile(r"Manga Alt Art|Comic Parallel", re.I)
# Bộ phát hành thường (không phải promo): booster, deck...
REGULAR_SET = re.compile(
    r"^(Booster Pack|Extra Booster|Premium Booster|Starter Deck|Start Deck|Start Dacks|"
    r"Ultimate Deck|Ultra Deck|Family Deck|Booster|Deck)\b", re.I)
PROMO_HINT = re.compile(r"Promotional Card|\[P-\d+|\bP-\d{3}\b|Storage Box Set", re.I)
# Từ khóa phụ để bắt thẻ promo nằm ngoài giới hạn phân trang của tìm kiếm tổng
EXTRA_KEYWORDS = [
    "Storage Box Set", "spc", "Manga Alt Art", "Comic Parallel", "Promotional Card", "souvenir", "Prize",
    "Campaign", "Jump", "Victory", "Winner", "Tournament", "Event", "Flagship",
    "Championship", "Champion Ship", "Premium Card Collection", "Promotion", "Anniversary",
    "Battle", "Collection", "Set", "Pack", "Gift", "Benefits", "Meetup", "Trophy",
]

session = requests.Session()
session.headers.update(HEADERS)

# Giới hạn tốc độ chung cho mọi luồng để không bị SNKRDUNK trả 429
_lock = threading.Lock()
_next_at = [0.0]
MIN_INTERVAL = 0.3  # giây giữa 2 request


def _throttle():
    with _lock:
        now = time.monotonic()
        wait = _next_at[0] - now
        _next_at[0] = max(now, _next_at[0]) + MIN_INTERVAL
    if wait > 0:
        time.sleep(wait)


def get_json(path, params, tries=8):
    for i in range(tries):
        _throttle()
        try:
            r = session.get(BASE + path, params=params, timeout=30)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 429:
                pause = int(r.headers.get("Retry-After") or 0) or min(30 * (i + 1), 180)
                print(f"  429 – nghỉ {pause}s", file=sys.stderr)
                with _lock:
                    _next_at[0] = max(_next_at[0], time.monotonic() + pause)
                continue
            if r.status_code in (400, 404):
                return None
            print(f"  HTTP {r.status_code} {path} {params}", file=sys.stderr)
        except requests.RequestException as e:
            print(f"  lỗi {e} {path}", file=sys.stderr)
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"Không lấy được {path} {params}")


def set_name(name):
    m = re.search(r"\(([^()]*(?:\([^()]*\)[^()]*)*)\)\s*(?:for Asia)?\s*$", name, re.I)
    return m.group(1).replace('"', "").strip() if m else ""


def classify(name):
    if SPC_RE.search(name):
        return "SPC"
    if MANGA_RE.search(name):
        return "Manga"
    s = set_name(name)
    if PROMO_HINT.search(name) or (s and not REGULAR_SET.search(s)):
        return "Promo"
    return None


def crawl(keyword, max_pages=100, brand="onepiece"):
    out = []
    for page in range(1, max_pages + 1):
        j = get_json("/v2/search", {
            "keyword": keyword, "page": page, "perPage": 100, "stock": "any",
            "itemConditions": "brand_new,brand_new_sealed", "brandIds": brand,
        })
        prods = ((j or {}).get("search") or {}).get("products") or []
        if not prods:
            break
        out.extend(prods)
    return out


def list_cards():
    items = {}
    for kw in [""] + EXTRA_KEYWORDS:
        before = len(items)
        for x in crawl(kw):
            if x.get("productTypeGB") != "tradingCardSingle":
                continue
            if (x.get("supershipLog") or {}).get("brandId") != "onepiece":
                continue
            name = x["name"]
            if NON_JP.search(name):
                continue
            g = classify(name)
            if not g or excluded(g, name):
                continue
            m = re.search(r"trading-cards/(\d+)", x.get("link", ""))
            if m:
                pid = m.group(1)
                items.setdefault(pid, {"id": pid, "g": g, "n": name, "img": x.get("thumbnailUrl", "")})
        print(f"'{kw or '(tất cả)'}': +{len(items) - before} → {len(items)} thẻ")
    # Tìm kiếm SNKRDUNK trả kết quả không ổn định: thẻ hôm qua có, hôm nay có thể không hiện.
    # Giữ lại mọi thẻ của bản lưu gần nhất (lấy giá trực tiếp theo id) để lịch sử không bị đứt.
    snaps = sorted(DATA.glob("20*.json"))
    if snaps:
        try:
            prev = json.loads(snaps[-1].read_text(encoding="utf-8"))["cards"]
            kept = 0
            for c in prev:
                if str(c["id"]) not in items and not excluded(c["g"], c["n"]):
                    items[str(c["id"])] = {"id": str(c["id"]), "g": c["g"], "n": c["n"], "img": c.get("img", "")}
                    kept += 1
            print(f"Giữ lại {kept} thẻ có trong bản lưu {snaps[-1].stem} nhưng hôm nay tìm kiếm không trả về")
        except Exception as e:  # noqa: BLE001
            print(f"Không đọc được bản lưu trước: {e}", file=sys.stderr)
    try:
        for c in event_manga_cards():
            items.setdefault(c["id"], c)["g"] = EM
    except Exception as e:  # noqa: BLE001 – lỗi thì vẫn chạy các nhóm khác
        print(f"Event Manga lỗi, bỏ qua: {e}", file=sys.stderr)
    try:
        for c in pokemon_cards():
            items.setdefault(c["id"], c)
    except Exception as e:  # noqa: BLE001 – lỗi thì vẫn chạy các nhóm khác
        print(f"Pokemon lỗi, bỏ qua: {e}", file=sys.stderr)
    return list(items.values())


PK = "Pokemon"


PK_NON_JP = re.compile(r"\[(EN|CN|CHN|FR|ZH|KR|TW|TH|ID|IDN)\b[^\]]*\]|\[CSV", re.I)   # CSV… = bộ tiếng Trung


def pokemon_ok(name):
    """Thẻ Pokemon theo dõi: MUR hoặc VMAX bản SA (độ hiếm nằm trước ngoặc vuông). Xem RULES.md mục 7."""
    if NON_JP.search(name) or PK_NON_JP.search(name):
        return False
    head = name.split("[")[0]
    return bool(re.search(r"\bMUR\b", head) or (re.search(r"VMAX", head) and re.search(r"\bSA\b", head)))


def pokemon_cards():
    """Thẻ lẻ Pokemon bản Nhật theo từ khoá MUR, VMAX SA."""
    out = {}
    for kw in ("MUR", "VMAX SA"):
        for x in crawl(kw, max_pages=30, brand="pokemon"):
            name = x.get("name") or ""
            if (x.get("productTypeGB") != "tradingCardSingle"
                    or (x.get("supershipLog") or {}).get("brandId") != "pokemon" or not pokemon_ok(name)):
                continue
            m = re.search(r"trading-cards/(\d+)", x.get("link", ""))
            if m:
                out.setdefault(m.group(1), {"id": m.group(1), "g": PK, "n": name, "img": x.get("thumbnailUrl", "")})
    print(f"Pokemon: {len(out)} thẻ")
    return list(out.values())


EM = "Event Manga"


def event_manga_cards():
    """Thẻ Event tranh manga: SNKRDUNK chỉ ghi "R-P" nên không lọc được theo tên.
    Lấy danh sách mã từ Cardrush (nhãn パラレル/漫画絵 và 【R/P】, không phải 漫画背景),
    rồi tìm sản phẩm SNKRDUNK cùng mã có độ hiếm R-P. Xem RULES.md mục 6."""
    import cardrush
    codes = set()
    for it in cardrush.search("漫画絵"):
        n = it["name"]
        if "漫画絵" in n and "漫画背景" not in n and "【R/P】" in n:
            m = re.search(r"[{｛]([A-Z]{1,4}\d{0,2}-\d{3})", n)
            if m:
                codes.add(m.group(1))
    out = {}
    for code in sorted(codes):
        for x in crawl(code, max_pages=3):
            if x.get("productTypeGB") != "tradingCardSingle":
                continue
            if (x.get("supershipLog") or {}).get("brandId") != "onepiece":
                continue
            name = x["name"]
            if NON_JP.search(name) or not re.search(rf"\sR-P \[{re.escape(code)}\]", name):
                continue
            m = re.search(r"trading-cards/(\d+)", x.get("link", ""))
            if m:
                out.setdefault(m.group(1), {"id": m.group(1), "g": EM, "n": name, "img": x.get("thumbnailUrl", "")})
    print(f"Event Manga: {len(codes)} mã trên Cardrush -> {len(out)} thẻ SNKRDUNK")
    return list(out.values())


def lowest(pid, cond):
    j = get_json(f"/v2/products/SW---{pid}/used-listings",
                 {"page": 1, "perPage": 1, "condition": cond, "isOnlyOnSale": "true"})
    lst = j.get("usedListings") or []
    if not lst:
        return None, 0
    cnt = 0
    for key in ("listingCount", "totalCount", "total", "count"):
        try:
            cnt = int(j.get(key) or 0)
        except (TypeError, ValueError):
            cnt = 0
        if cnt:
            break
    if not cnt:
        # Một số thẻ (chủ yếu Promo) API trả listingCount = 0 dù vẫn có tin rao:
        # đếm trực tiếp bằng cách lấy danh sách (tối đa 5 trang x 100 tin).
        cnt = 0
        for page in range(1, 6):
            jj = get_json(f"/v2/products/SW---{pid}/used-listings",
                          {"page": page, "perPage": 100, "condition": cond, "isOnlyOnSale": "true"})
            got = len(jj.get("usedListings") or [])
            cnt += got
            if got < 100:
                break
        cnt = max(cnt, 1)
    return lst[0]["price"]["value"], cnt


# SNKRDUNK cộng sẵn US$10 vào mọi giá khi người xem ở Mỹ (máy chủ GitHub Actions đặt ở Mỹ).
# Giá thấp nhất trên sàn là US$7 khi xem từ châu Á; nếu giá thấp nhất cả lượt chạy >= 17
# thì coi như đang bị cộng 10 và trừ đi để ra giá thẻ thật.
US_SURCHARGE = 10
MIN_LISTING = 7


def remove_us_surcharge(cards):
    vals = [c[k] for c in cards for k in ("a", "p") if c.get(k)]
    if not vals:
        return
    lo = min(vals)
    if lo >= MIN_LISTING + US_SURCHARGE:
        for c in cards:
            for k in ("a", "p"):
                if c.get(k):
                    c[k] -= US_SURCHARGE
        print(f"Giá thấp nhất {lo} USD -> phát hiện phụ phí Mỹ, đã trừ {US_SURCHARGE} USD mỗi giá")
    else:
        print(f"Giá thấp nhất {lo} USD -> không có phụ phí, giữ nguyên")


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


def jpy_vnd():
    """Số đồng cho 1 yên, dùng cho ô nhập giá mua bằng VNĐ trong tab Bộ sưu tập."""
    for url, pick in [
        ("https://open.er-api.com/v6/latest/JPY", lambda j: j["rates"]["VND"]),
        ("https://api.frankfurter.app/latest?from=JPY&to=VND", lambda j: j["rates"]["VND"]),
    ]:
        try:
            v = float(pick(requests.get(url, timeout=20).json()))
            if 50 < v < 500:
                return round(v, 2)
        except Exception as e:  # noqa: BLE001
            print(f"  tỷ giá JPY/VND lỗi {url}: {e}", file=sys.stderr)
    return 170.0


def main():
    if os.environ.get("REBUILD_ONLY") == "1":
        # Chỉ dựng lại trang từ bản dữ liệu mới nhất, không gọi SNKRDUNK
        latest = sorted(DATA.glob("20*.json"))[-1]
        snap = json.loads(latest.read_text(encoding="utf-8"))
        build_site(snap["cards"], snap["usd_jpy"], datetime.fromisoformat(snap["updated"]), save=False)
        print(f"Dựng lại trang từ {latest.name}")
        return
    if os.environ.get("ADD_EVENT_MANGA") == "1":
        # Chỉ thêm thẻ Event Manga mới vào bản dữ liệu mới nhất, không tải lại các thẻ cũ
        latest = sorted(DATA.glob("20*.json"))[-1]
        snap = json.loads(latest.read_text(encoding="utf-8"))
        old = snap["cards"]
        have = {str(c["id"]) for c in old}
        em = event_manga_cards()
        ids = {c["id"] for c in em}
        new = [c for c in em if c["id"] not in have]
        for c in old:
            if str(c["id"]) in ids:
                c["g"] = EM
        with ThreadPoolExecutor(max_workers=4) as ex:
            new = list(ex.map(add_prices, new))
        remove_us_surcharge(new)
        import cardrush, snkr_trades
        cardrush.attach(new)
        snkr_trades.attach(new)
        cards = sorted(old + new, key=lambda c: int(c["id"]))
        build_site(cards, snap["usd_jpy"], datetime.fromisoformat(snap["updated"]), save=True)
        print(f"Đã thêm {len(new)} thẻ Event Manga vào {latest.name}")
        return
    if os.environ.get("ADD_NEW") == "1" or os.environ.get("ADD_POKEMON") == "1":
        only_pk = os.environ.get("ADD_POKEMON") == "1"  # chỉ nhóm Pokemon, không quét lại One Piece
        # Chỉ thêm thẻ mới (theo quy tắc nhóm hiện tại) vào bản dữ liệu mới nhất, không tải lại giá thẻ cũ
        latest = sorted(DATA.glob("20*.json"))[-1]
        snap = json.loads(latest.read_text(encoding="utf-8"))
        old = snap["cards"]
        have = {str(c["id"]) for c in old}
        new = [c for c in (pokemon_cards() if only_pk else list_cards()) if str(c["id"]) not in have]
        with ThreadPoolExecutor(max_workers=4) as ex:
            new = list(ex.map(add_prices, new))
        remove_us_surcharge(new)
        import cardrush, snkr_trades
        cardrush.attach(new)
        snkr_trades.attach(new)
        cards = sorted(old + new, key=lambda c: int(c["id"]))
        build_site(cards, snap["usd_jpy"], datetime.fromisoformat(snap["updated"]), save=True)
        print(f"Đã thêm {len(new)} thẻ mới vào {latest.name}: " + "; ".join(c["n"][:60] for c in new[:30]))
        return
    cards = list_cards()
    if len(cards) < 50:
        sys.exit(f"Chỉ lấy được {len(cards)} thẻ – có thể SNKRDUNK chặn, dừng để giữ trang cũ.")
    with ThreadPoolExecutor(max_workers=4) as ex:
        cards = list(ex.map(add_prices, cards))
    cards.sort(key=lambda c: int(c["id"]))
    remove_us_surcharge(cards)

    try:
        import cardrush
        cardrush.attach(cards)
    except Exception as e:  # noqa: BLE001 – Cardrush lỗi thì vẫn đăng trang với giá SNKRDUNK
        print(f"Cardrush lỗi, bỏ qua: {e}", file=sys.stderr)

    try:
        import snkr_trades
        snkr_trades.attach(cards)
    except Exception as e:  # noqa: BLE001 – lỗi lịch sử giao dịch thì vẫn đăng trang
        print(f"Lịch sử giao dịch lỗi, bỏ qua: {e}", file=sys.stderr)

    build_site(cards, usd_jpy(), datetime.now(VN), save=True)


def attach_psa(cards):
    """Gắn Pop PSA (lấy thủ công qua trình duyệt đã đăng nhập, lưu ở data/psa_pop.json)."""
    f = DATA / "psa_pop.json"
    if not f.exists():
        return
    pop = json.loads(f.read_text(encoding="utf-8"))
    for c in cards:
        x = pop.get("cards", {}).get(c["id"])
        if x:
            c["p10"], c["ptot"], c["pset"], c["purl"] = x["g10"], x["tot"], x["set"], x.get("url")
        else:
            for k in ("p10", "ptot", "pset", "purl"):
                c.pop(k, None)


HIST_COLS = ["Ngày", "SNKRDUNK ID", "Nhóm", "Mã thẻ", "Tên thẻ", "Bộ phát hành",
             "SNKR A (¥)", "SNKR A số tin", "SNKR PSA10 (¥)", "SNKR PSA10 số tin",
             "Cardrush A (¥)", "Cardrush A tồn kho", "PSA10 Pop", "PSA tổng Pop", "Tỷ lệ PSA10 (%)",
             "USD/JPY", "PSA bộ · loại", "Link SNKRDUNK", "Link Cardrush", "Nhân vật (WT100)", "Hạng yêu thích (WT100)",
             "Giao dịch 7 ngày", "Giao dịch 7 ngày trước đó"]


def _wt(c):
    import wt100
    r, n = wt100.rank(c["n"])
    return [n or "", r or ""]


def _tc(n, partial):
    return "" if n is None else (f">={n}" if partial else n)


def write_history():
    """site/history.csv: mỗi thẻ mỗi ngày một dòng, dựng lại từ mọi snapshot data/YYYY-MM-DD.json."""
    import csv
    out = SITE / "history.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(HIST_COLS)
        n = 0
        for snap in sorted(DATA.glob("20*.json")):
            d = json.loads(snap.read_text(encoding="utf-8"))
            day, rate = snap.stem, d.get("usd_jpy")
            for c in sorted(d["cards"], key=lambda x: int(x["id"])):
                m = re.match(r"^(.*?)\s*\[([A-Z]{1,4}\d{0,2}-\d{3}|[A-Za-z0-9-]+ \d{3}(?:/\d{3})?)\s*\]\s*(.*)$", c["n"])
                t, code, st = (m.group(1).strip(), m.group(2), m.group(3).strip("() ")) if m else (c["n"], "", "")
                y = (lambda v: round(v * rate) if v is not None and rate else "")
                has_cr = c.get("cr") is not None
                w.writerow([day, c["id"], c.get("g", ""), code, t, st,
                            y(c.get("a")), c.get("ac") or 0, y(c.get("p")), c.get("pc") or 0,
                            c["cr"] if has_cr else "", c.get("crs", "") if has_cr else "",
                            c.get("p10", ""), c.get("ptot", ""),
                            round(c["p10"] / c["ptot"] * 100, 1) if c.get("ptot") else "",
                            rate, c.get("pset") or "",
                            f"https://snkrdunk.com/en/trading-cards/{c['id']}", c.get("cru") or "",
                            *_wt(c),
                            _tc(c.get("t7"), c.get("t7m")), _tc(c.get("t7p"), c.get("t7pm"))])
                n += 1
    print(f"history.csv: {n} dòng")
    write_psa_hist()
    write_a_hist()
    write_cr_hist()
    write_pop_hist()


def write_psa_hist():
    """site/psa_hist.json: giá PSA10 thấp nhất (¥) và số tin theo ngày của từng thẻ, cho nút "Lịch sử giá PSA10".
    Dạng {"d": ["2026-12-03", ...], "c": {id: [[chỉ số ngày, giá, số tin], ...]}}; trang chỉ tải khi bấm nút."""
    days, ser = [], {}
    for snap in sorted(DATA.glob("20*.json")):
        d = json.loads(snap.read_text(encoding="utf-8"))
        rate = d.get("usd_jpy")
        if not rate:
            continue
        di = len(days)
        days.append(snap.stem)
        for c in d["cards"]:
            if c.get("p") is not None:
                ser.setdefault(str(c["id"]), []).append([di, round(c["p"] * rate), c.get("pc") or 0])
    (SITE / "psa_hist.json").write_text(json.dumps({"d": days, "c": ser}, separators=(",", ":")), encoding="utf-8")
    print(f"psa_hist.json: {len(ser)} thẻ, {len(days)} ngày")


def write_a_hist():
    """site/a_hist.json: giá Raw A (¥) theo ngày của từng thẻ, cho biểu đồ giá trị bộ sưu tập.
    Giá A = SNKR A, không có thì Cardrush A (giống trang). Chỉ ghi ngày giá đổi để file nhỏ:
    {"d": [ngày...], "c": {id: [[chỉ số ngày, giá], ...]}}; trang tự giữ giá cũ cho các ngày ở giữa."""
    days, ser, last = [], {}, {}
    for snap in sorted(DATA.glob("20*.json")):
        d = json.loads(snap.read_text(encoding="utf-8"))
        rate = d.get("usd_jpy")
        if not rate:
            continue
        di = len(days)
        days.append(snap.stem)
        for c in d["cards"]:
            v = round(c["a"] * rate) if c.get("a") else (c.get("cr") if c.get("cr") is not None else None)
            if v is None:
                continue
            k = str(c["id"])
            if last.get(k) != v:
                ser.setdefault(k, []).append([di, v])
                last[k] = v
    (SITE / "a_hist.json").write_text(json.dumps({"d": days, "c": ser}, separators=(",", ":")), encoding="utf-8")
    print(f"a_hist.json: {len(ser)} thẻ, {len(days)} ngày")


def write_cr_hist():
    """site/cr_hist.json: giá Cardrush A (¥) theo ngày, cho đường Cardrush trong biểu đồ "Lịch sử giá".
    Chỉ ghi ngày giá đổi (null = ngày đó không có giá): {"d": [ngày...], "c": {id: [[chỉ số ngày, giá|null], ...]}}."""
    days, ser, last = [], {}, {}
    for snap in sorted(DATA.glob("20*.json")):
        d = json.loads(snap.read_text(encoding="utf-8"))
        if not d.get("usd_jpy"):
            continue
        di = len(days)
        days.append(snap.stem)
        seen = set()
        for c in d["cards"]:
            k = str(c["id"])
            seen.add(k)
            v = c.get("cr")
            if k not in last and v is None:
                continue
            if last.get(k, "x") != v:
                ser.setdefault(k, []).append([di, v])
                last[k] = v
        for k in list(last):
            if k not in seen and last[k] is not None:
                ser[k].append([di, None])
                last[k] = None
    (SITE / "cr_hist.json").write_text(json.dumps({"d": days, "c": ser}, separators=(",", ":")), encoding="utf-8")
    print(f"cr_hist.json: {len(ser)} thẻ, {len(days)} ngày")


# Bộ không theo dõi (theo yêu cầu 09/12/2026): thẻ Manga của Premium Booster "One Piece Card The Best" (PRB-01).
# The Best vol.2 vẫn giữ.
def excluded(g, name):
    if g == PK:
        return not pokemon_ok(name)  # đã bỏ SAR theo yêu cầu 02/01/2027
    return g == "Manga" and re.search(r"One Piece Card The Best(?!\s*(vol|Storage))", name, re.I) is not None


def write_pop_hist():
    """data/pop_hist.json: Pop PSA (PSA10, tổng) theo từng lần lấy hằng tuần, cho biểu đồ Pop theo tuần.
    {"d": [ngày lấy...], "c": {id: [[chỉ số ngày, PSA10, tổng], ...]}}; thêm một mốc mỗi khi psa_pop.json có ngày lấy mới."""
    src = DATA / "psa_pop.json"
    if not src.exists():
        return
    pop = json.loads(src.read_text(encoding="utf-8"))
    f = pop.get("fetched")
    hp = DATA / "pop_hist.json"
    h = json.loads(hp.read_text(encoding="utf-8")) if hp.exists() else {"d": [], "c": {}}
    if f and f not in h["d"]:
        h["d"].append(f)
        di = len(h["d"]) - 1
        for k, v in pop["cards"].items():
            if v.get("tot"):
                h["c"].setdefault(k, []).append([di, v["g10"], v["tot"]])
        hp.write_text(json.dumps(h, separators=(",", ":")), encoding="utf-8")
        print(f"pop_hist.json: thêm mốc {f}")
    (SITE / "pop_hist.json").write_text(json.dumps(h, separators=(",", ":")), encoding="utf-8")


def build_site(cards, rate, now, save):
    cards[:] = [c for c in cards if not excluded(c["g"], c["n"])]
    attach_psa(cards)
    import wt100
    wt100.attach(cards)
    import how_to_get
    how_tab = how_to_get.attach(cards)
    SITE.mkdir(exist_ok=True)
    DATA.mkdir(exist_ok=True)

    if save:  # ghi trước khi tính xu hướng, để hôm nay nằm trong lịch sử
        (DATA / f"{now:%Y-%m-%d}.json").write_text(
            json.dumps({"updated": now.isoformat(), "usd_jpy": rate, "cards": cards}, ensure_ascii=False), encoding="utf-8")
    import trend
    trend.attach(cards, DATA.glob("20*.json"))
    import release
    release.attach(cards)

    data_js = json.dumps(cards, ensure_ascii=False).replace("<", "\\x3c")
    html = (ROOT / "scripts" / "template.html").read_text(encoding="utf-8")
    html = (html.replace("__DATA__", data_js)
            .replace("__HOW__", json.dumps(how_tab, ensure_ascii=False).replace("<", "\\x3c"))
                .replace("__RATE_TXT__", f"{rate:,.2f}".replace(",", " ").replace(".", ","))
                .replace("__RATE__", str(rate))
                .replace("__VND__", str(jpy_vnd()))
                .replace("__FIREBASE__", (ROOT / "firebase.json").read_text(encoding="utf-8").strip()
                         if (ROOT / "firebase.json").exists() else "null")
                .replace("__UPDATED_DATE__", now.strftime("%d/%m/%Y"))
                .replace("__UPDATED__", now.strftime("%H:%M %d/%m/%Y"))
                .replace("__BUILD__", str(int(time.time()))))
    (SITE / "index.html").write_text(html, encoding="utf-8")
    import shutil
    for f in (ROOT / "static").glob("*"):
        if f.is_file():
            shutil.copy2(f, SITE / f.name)
    if save:  # thẻ vừa thêm trong lượt này cần có ảnh ngay cho "Ảnh chào hàng"
        try:
            import thumbs
            thumbs.main()
        except Exception as e:  # noqa: BLE001 – thiếu ảnh thì vẫn đăng trang
            print(f"Ảnh thu nhỏ lỗi, bỏ qua: {e}", file=sys.stderr)
    if (ROOT / "thumbs").is_dir():
        shutil.copytree(ROOT / "thumbs", SITE / "thumbs", dirs_exist_ok=True)

    snapshot = {"updated": now.isoformat(), "usd_jpy": rate, "cards": cards}
    (SITE / "data.json").write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")
    write_history()

    both = sum(1 for c in cards if c["a"] and c["p"])
    print(f"Xong: {len(cards)} thẻ, {both} có cả A và PSA 10, USD/JPY {rate}")


if __name__ == "__main__":
    main()
