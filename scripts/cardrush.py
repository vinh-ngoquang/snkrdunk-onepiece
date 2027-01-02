"""Ghép giá Rank A từ Cardrush (cardrush-op.jp) cho các thẻ SNKRDUNK.

Cách ghép: lấy mã thẻ (OP01-025, P-084...) từ tên SNKRDUNK, tìm mã đó trên Cardrush,
giữ các sản phẩm "Rank A" (không có tiền tố 〔状態A-〕〔状態B〕〔PSA10鑑定済〕..., không phải bản
tiếng Anh/Trung/Hàn), rồi chọn sản phẩm có ảnh giống ảnh SNKRDUNK nhất (perceptual hash).
"""
import html as htmllib
import io
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from PIL import Image

CR = "https://www.cardrush-op.jp"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
CODE_RE = re.compile(r"\[\s*((?:OP|ST|EB|PRB)\d{2}-\d{3}|P-\d{3})")
NOT_JP = re.compile(r"英語版|中国版|韓国版|繁体字|簡体字|フランス語|海外|Asia|アジア")
MATCH_MAX = 80      # khoảng cách hash tối đa (256 bit): đúng thẻ ~15-60, khác thẻ ~110-140
MARGIN = 25         # thẻ khớp nhất phải gần hơn thẻ khác ảnh tiếp theo ít nhất chừng này

s = requests.Session()
s.headers.update({"User-Agent": UA, "Accept-Language": "ja,en;q=0.8"})
_lock = threading.Lock()
_next = [0.0]


def _throttle(gap):
    with _lock:
        now = time.monotonic()
        wait = _next[0] - now
        _next[0] = max(now, _next[0]) + gap
    if wait > 0:
        time.sleep(wait)


def _get(url, params=None, gap=0.5, tries=5):
    for i in range(tries):
        _throttle(gap)
        try:
            r = s.get(url, params=params, timeout=30)
            if r.status_code == 200:
                return r
            if r.status_code == 429:
                time.sleep(30 * (i + 1))
                continue
            if r.status_code == 404:
                return None
        except requests.RequestException as e:
            print(f"  cardrush lỗi {e}", file=sys.stderr)
        time.sleep(2 * (i + 1))
    return None


RE_ID = re.compile(r'data-product-id="(\d+)"')
RE_IMG = re.compile(r'<img src="([^"]+)"')
RE_NAME = re.compile(r'class="goods_name">(.*?)</span>\s*<wbr', re.S)
RE_PRICE = re.compile(r'class="figure">([\d,]+)円')
RE_STOCK = re.compile(r'class="stock">([^<]*)<')


def parse(html):
    out = []
    for chunk in html.split('<div class="item_data"')[1:]:
        chunk = chunk[:6000]
        i, im, nm, pr, st = (RE_ID.search(chunk), RE_IMG.search(chunk), RE_NAME.search(chunk),
                             RE_PRICE.search(chunk), RE_STOCK.search(chunk))
        if i and im and nm and pr:
            out.append((i.group(1), im.group(1), nm.group(1), pr.group(1), st.group(1) if st else ""))
    return out


SOLD = "534f4c44204f5554"   # "SOLD OUT" (hex) trong link ảnh thu nhỏ của sản phẩm hết hàng


def clean_img(url):
    """Ảnh thu nhỏ của sản phẩm hết hàng có chữ SOLD OUT đè lên -> so ảnh bị lệch.
    Link dạng .../_/<hex>.jpg, đoạn hex đầu (tới byte 00) là đường dẫn ảnh gốc không có dấu."""
    m = re.search(r"/_/([0-9a-f]+)\.\w+$", url)
    if not m or SOLD not in m.group(1):
        return url
    try:
        path = bytes.fromhex(m.group(1)).split(b"\x00")[0].decode()
    except ValueError:
        return url
    return f"{CR}/data/cardrush-op/{path}"


class Pool(list):
    strong = False


def narrow(sn, pool):
    """Lọc ứng viên Cardrush theo chữ, cho các loại mà so ảnh dễ nhầm. Xem RULES.md.
    Trả về Pool; .strong = True khi chữ đã đủ xác định loại thẻ (Manga/SPC/Championship),
    lúc đó nếu chỉ còn 1 sản phẩm thì ghép luôn dù ảnh lệch (ảnh SNKRDUNK và Cardrush chụp khác nhau)."""
    out = _narrow(sn, pool)
    return out if isinstance(out, Pool) else Pool(out)


def _strong(lst):
    p = Pool(lst)
    p.strong = True
    return p


def _narrow(sn, pool):
    n = sn["n"]
    g = sn.get("g")
    has = lambda it, w: w in it["name"]

    # Manga / Comic Parallel = 漫画背景 (không phải 海賊旗背景, 赤背景...)
    if g == "Manga" or re.search(r"Comic Parallel|Manga Alt", n, re.I):
        # Super Parallel có nền riêng: Pirate Crew = 海賊団背景, Knights of God = 神の騎士団背景
        if re.search(r"Pirate Crew", n, re.I):
            return _strong([it for it in pool if has(it, "海賊団背景")])
        if re.search(r"Knights Of God", n, re.I):
            return _strong([it for it in pool if has(it, "神の騎士団背景")])
        if re.search(r"Super Parallel", n, re.I):
            return pool
        pool = [it for it in pool if has(it, "漫画背景")]
        if re.search(r"Red Comic", n, re.I):
            pool = [it for it in pool if has(it, "レッド")]
        else:
            pool = [it for it in pool if not has(it, "レッド")]
        logo = [it for it in pool if "ロゴ" in it["name"]]
        if logo:   # bản in lại PRB01 có logo góc trái dưới, bản gốc không có
            want = "ロゴ有" if re.search(r"Premium Booster", n, re.I) else "ロゴ無"
            pool = [it for it in pool if has(it, want)]
        return _strong(pool)

    # Event Manga = thẻ Event bản Parallel tranh manga: (パラレル/漫画絵)【R/P】, không phải 漫画背景
    if g == "Event Manga":
        return _strong([it for it in pool if has(it, "漫画絵") and not has(it, "漫画背景") and "【R/P】" in it["name"]])

    # SPC = bản 【SP】 trên Cardrush (和柄, タロット柄, 白黒, 手配書, 金/銀背景, アニメ...)
    if g == "SPC":
        if re.search(r"Wanted", n, re.I):
            return _strong([it for it in pool if has(it, "手配書")])
        sp = [it for it in pool if "【SP】" in it["name"] or "/SP】" in it["name"] or "アニメ" in it["name"]]
        if True:
            sp = [it for it in sp if not has(it, "手配書") and not has(it, "漫画背景")]
        return _strong(sp)

    # Thẻ giải Championship = (CS…) trên Cardrush, đúng mùa giải
    if re.search(r"Champion\s*ship|\bCS\d", n, re.I):
        cs = [it for it in pool if re.search(r"[(/]CS", it["name"])]
        if cs:
            tags = []
            for a, b in re.findall(r"\b(\d{2})-(\d{2})\b", n):
                tags.append(f"CS{a}-{b}")
            for y in re.findall(r"\b20(\d{2})\b", n):
                tags += [f"CS20{y}", f"CS{y}-"]
            if tags:   # mùa giải phải khớp, không khớp thì để trống
                cs = [it for it in cs if any(t in it["name"] for t in tags)]
            pool = cs
            strong = bool(tags)
        else:
            strong = False
    else:
        strong = False

    # Đã bóc / chưa bóc: mặc định là bản đã bóc (không lấy 未開封) nếu có lựa chọn khác
    if re.search(r"Unopened", n, re.I):
        un = [it for it in pool if has(it, "未開封")]
        pool = un or pool
    elif re.search(r"\bOpened\b", n, re.I):     # ghi rõ đã bóc -> không bao giờ lấy bản chưa bóc
        pool = [it for it in pool if not has(it, "未開封")]
    else:
        op = [it for it in pool if not has(it, "未開封")]
        pool = op or pool
    return _strong(pool) if strong else Pool(pool)


def search(code, base=CR):
    items, page = [], 1
    while True:
        r = _get(f"{base}/product-list", {"keyword": code, "num": 100, "page": page})
        if r is None:
            break
        found = parse(r.text)
        for pid, img, name, price, stock in found:
            name = htmllib.unescape(re.sub(r"<[^>]+>", "", name)).strip()
            m = re.search(r"(\d+)", stock)
            items.append({
                "id": pid, "img": clean_img(img), "name": name,
                "price": int(price.replace(",", "")),
                "stock": int(m.group(1)) if m and "在庫数" in stock else 0,
            })
        if len(found) < 100 or page >= 5:
            break
        page += 1
    return items


def rank_a(items, code):
    out = []
    for it in items:
        n = it["name"]
        if n.startswith("〔") or n.startswith("【") or n.startswith("《"):
            continue          # 〔状態A-〕〔状態B〕〔PSA10鑑定済〕... hoặc pack/box
        if NOT_JP.search(n):
            continue
        if "{" + code not in n.replace("｛", "{"):
            continue
        out.append(it)
    return out


# ---------- so sánh ảnh ----------
_img_cache = {}


def _load(url, gap):
    if url in _img_cache:
        return _img_cache[url]
    h = None
    r = _get(url, gap=gap, tries=3)
    if r is not None:
        try:
            h = phash(Image.open(io.BytesIO(r.content)))
        except Exception as e:  # noqa: BLE001
            print(f"  ảnh lỗi {url}: {e}", file=sys.stderr)
    _img_cache[url] = h
    return h


def phash(im):
    im = im.convert("RGBA")
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
    im = Image.alpha_composite(bg, im).convert("L")
    # cắt phần nền trắng xung quanh lá bài
    box = im.point(lambda v: 255 if v < 235 else 0).getbbox()
    if box:
        im = im.crop(box)
    w, h = im.size
    # bỏ 8% viền để giảm ảnh hưởng khung/bo góc
    im = im.crop((int(w * .08), int(h * .08), int(w * .92), int(h * .92)))
    im = im.resize((17, 16), Image.LANCZOS)
    px = list(im.getdata())
    bits = 0
    for y in range(16):
        for x in range(16):
            bits = (bits << 1) | (px[y * 17 + x] > px[y * 17 + x + 1])
    return bits


def dist(a, b):
    return bin(a ^ b).count("1")


# ---------- gợi ý bằng chữ để phân xử khi ảnh giống nhau ----------
HINTS = [
    (re.compile(r"Opened", re.I), "開封"),
    (re.compile(r"Serial", re.I), "シリアル"),
    (re.compile(r"Manga|Comic", re.I), "漫画"),
    (re.compile(r"Wanted", re.I), "手配書"),
    (re.compile(r"-P\b|SP\b|Parallel", re.I), "パラレル"),
]


def text_score(sn_name, cr_name):
    sc = 0
    for pat, jp in HINTS:
        a, b = bool(pat.search(sn_name)), jp in cr_name
        sc += 1 if a == b else -1
    if "未開封" in cr_name and re.search(r"Opened", sn_name, re.I):
        sc -= 2
    return sc


CR_PK = "https://www.cardrush-pokemon.jp"


def pk_code(name):
    """(bộ, số thẻ) của thẻ Pokemon: "[M2a 250/193]" -> ("m2a", "250/193"); "[S-P 189]" -> ("s-p", "189/S-P")."""
    m = re.search(r"\[\s*([A-Za-z0-9-]+) (\d{3}/\d{3})\s*\]", name)
    if m:
        return m.group(1).lower(), m.group(2)
    m = re.search(r"\[\s*([A-Z]{1,2}-P) (\d{3})\s*\]", name)
    return (m.group(1).lower(), f"{m.group(2)}/{m.group(1)}") if m else None


def _pk_search(num):
    """Sản phẩm Rank A (không 状態…, không giám định, không 未開封) có đúng số thẻ: {bộ: sản phẩm}."""
    out = {}
    r = _get(f"{CR_PK}/product-list", {"keyword": num, "num": 100})
    for ch in (r.text.split('<div class="item_data"')[1:] if r is not None else []):
        ch = ch[:6000]
        i, nm, pr, st = RE_ID.search(ch), RE_NAME.search(ch), RE_PRICE.search(ch), RE_STOCK.search(ch)
        md = re.search(r'model_number_value">([^<]+)<', ch)
        if not (i and nm and pr and md):
            continue
        name = htmllib.unescape(re.sub(r"<[^>]+>", "", nm.group(1))).strip()
        if (name[:1] in "〔【《" or NOT_JP.search(name) or "未開封" in name or "エラー" in name
                or "{" + num + "}" not in name or not re.search(r"MUR|SAR|SA", name)):
            continue
        q = re.search(r"(\d+)", st.group(1)) if st and "在庫数" in st.group(1) else None
        out.setdefault(md.group(1).strip().lower(), {
            "id": i.group(1), "name": name, "price": int(pr.group(1).replace(",", "")), "stock": int(q.group(1)) if q else 0})
    return out


def attach_pokemon(cards):
    """Nhóm Pokemon: giá Rank A trên cardrush-pokemon.jp, ghép theo bộ + số thẻ (M1L và M1S cùng số 092/063)."""
    pk = [c for c in cards if c.get("g") == "Pokemon"]
    if not pk:
        return
    nums = sorted({k[1] for c in pk if (k := pk_code(c["n"]))})
    with ThreadPoolExecutor(max_workers=3) as ex:
        found = dict(zip(nums, ex.map(_pk_search, nums)))
    n, miss = 0, []
    for c in pk:
        c["cr"] = c["crs"] = c["cru"] = c["crn"] = c["crd"] = None
        k = pk_code(c["n"])
        it = k and found[k[1]].get(k[0])
        if it:
            c.update(cr=it["price"], crs=it["stock"], cru=f"{CR_PK}/product/{it['id']}", crn=it["name"])
            n += 1
        else:
            miss.append(c["n"][:50] + (" ~ có " + ",".join(found[k[1]]) if k else ""))
    print(f"Cardrush Pokemon: ghép được {n}/{len(pk)} thẻ" + (": thiếu " + "; ".join(miss) if miss else ""))


def attach(cards, workers=6):
    """Thêm trường cr (giá yên), crs (tồn kho), cru (link), crn (tên Cardrush) vào cards."""
    by_code = {}
    for c in cards:
        m = CODE_RE.search(c["n"])
        if m:
            by_code.setdefault(m.group(1), []).append(c)
    print(f"Cardrush: {len(by_code)} mã thẻ cần tra")

    def do_code(code):
        return code, search(code)

    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=3) as ex:
        raw = dict(ex.map(do_code, list(by_code)))
    results = {code: rank_a(items, code) for code, items in raw.items()}
    print(f"Cardrush: tra xong {len(results)} mã trong {time.monotonic() - t0:.0f}s, "
          f"{sum(len(v) for v in results.values())} sản phẩm Rank A")

    # tải & băm ảnh (CDN, cho phép nhanh hơn)
    urls = {c["img"] + "?size=m" for code in by_code for c in by_code[code]}
    urls |= {it["img"] for v in results.values() for it in v}
    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(lambda u: _load(u, 0.05), urls))
    print(f"Cardrush: băm {len(urls)} ảnh trong {time.monotonic() - t0:.0f}s")

    matched = 0
    for code, cs in by_code.items():
        cands = results.get(code) or []
        for c in cs:
            c["cr"] = c["crs"] = c["cru"] = c["crn"] = None
            hs = _img_cache.get(c["img"] + "?size=m")
            if hs is None or not cands:
                continue
            pool = cands
            # nền vàng / nền bạc: cùng tranh, ảnh xám gần như trùng -> phân bằng chữ
            # chỉ "Gold/Silver Background" (không bắt nhầm tên "Silvers Rayleigh" hay "Gold Text")
            for pat, jp in ((r"Gold Background", "金"), (r"Silver Background", "銀")):
                if re.search(pat, c["n"], re.I):
                    pool = [it for it in pool if jp in it["name"]]
            # bản SPC "Anime 25th Collection" = tranh anime (アニメイラスト) trên Cardrush
            if re.search(r"Anime 25th", c["n"], re.I) and c.get("g") == "SPC":
                pool = [it for it in pool if "アニメ" in it["name"]]
            if re.search(r"(Gold|Silver) Background", c["n"], re.I) is None:
                pool = [it for it in pool if not re.search(r"[金銀]背景", it["name"])] or pool
            pool = narrow(c, pool)
            if pool.strong and len(pool) == 1:
                it = pool[0]
                hc = _img_cache.get(it["img"])
                c.update(cr=it["price"], crs=it["stock"], cru=f"{CR}/product/{it['id']}", crn=it["name"],
                         crd=dist(hs, hc) if hc is not None else None)
                matched += 1
                continue
            scored = []
            for it in pool:
                hc = _img_cache.get(it["img"])
                if hc is None:
                    continue
                scored.append((dist(hs, hc), -text_score(c["n"], it["name"]), -it["stock"], it["price"], it))
            if not scored:
                continue
            scored.sort(key=lambda x: x[:4])
            best_d = scored[0][0]
            if best_d > MATCH_MAX:
                continue
            # trong nhóm ảnh gần như trùng nhau (±4 bit), ưu tiên khớp chữ rồi còn hàng
            near = [x for x in scored if x[0] <= best_d + 4]
            others = [x for x in scored if x[0] > best_d + 4]
            if others and others[0][0] < best_d + MARGIN:
                continue      # không đủ chắc chắn -> để trống
            near.sort(key=lambda x: (x[1], x[2] == 0, x[3]))
            it = near[0][4]
            c.update(cr=it["price"], crs=it["stock"], cru=f"{CR}/product/{it['id']}", crn=it["name"], crd=best_d)
            matched += 1
    print(f"Cardrush: ghép được {matched}/{len(cards)} thẻ")
    apply_overrides(cards, raw)
    share(cards)
    attach_pokemon(cards)
    return cards


OVERRIDES = Path(__file__).resolve().parent.parent / "data" / "cardrush_overrides.json"


def apply_overrides(cards, raw):
    """Ghép tay đã kiểm tra: data/cardrush_overrides.json = {snkrdunk_id: cardrush_product_id}.
    Giá và tồn kho vẫn lấy mới mỗi ngày từ kết quả tìm kiếm của mã thẻ đó."""
    if not OVERRIDES.exists():
        return
    ov = json.loads(OVERRIDES.read_text(encoding="utf-8")).get("cards", {})
    items = {it["id"]: it for v in raw.values() for it in v}
    n = 0
    for c in cards:
        pid = ov.get(c["id"])
        if pid is None:
            continue
        if pid == "":                      # ép để trống
            for k in ("cr", "crs", "cru", "crn", "crd"):
                c[k] = None
            n += 1
            continue
        it = items.get(str(pid))
        if it:
            c.update(cr=it["price"], crs=it["stock"], cru=f"{CR}/product/{it['id']}", crn=it["name"], crd=None)
            n += 1
        else:
            print(f"  override {c['id']} -> {pid}: không thấy sản phẩm trên Cardrush", file=sys.stderr)
    print(f"Cardrush: áp {n} ghép tay")


def share(cards):
    """Chỉ SPC/Manga: thẻ cùng tên + cùng mã (chỉ khác bộ phát hành, vd OP06 vs PRB01) dùng chung giá Cardrush
    nếu trong nhóm chỉ ghép được đúng 1 sản phẩm Cardrush."""
    groups = {}
    for c in cards:
        m = re.match(r"(.*?\[[A-Z]{1,4}\d{0,2}-\d{3}\s*\])", c["n"])
        if m and c.get("g") in ("SPC", "Manga"):
            key = re.sub(r"[^a-z0-9]+", "", m.group(1).lower())
            groups.setdefault(key, []).append(c)
    n = 0
    for cs in groups.values():
        hit = {c["cru"]: c for c in cs if c.get("cru")}
        if len(hit) != 1:
            continue
        src = next(iter(hit.values()))
        for c in cs:
            if not c.get("cru"):
                for k in ("cr", "crs", "cru", "crn", "crd"):
                    c[k] = src.get(k)
                c["crshared"] = True
                n += 1
    print(f"Cardrush: dùng chung giá cho {n} thẻ cùng mã")
    return cards
