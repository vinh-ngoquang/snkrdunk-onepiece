"""Ảnh thẻ nét từ trang chính thức onepiece-cardgame.com.

Với mỗi thẻ trong snapshot mới nhất:
  1. lấy mã thẻ (OP05-119, P-057...) trong tên SNKRDUNK,
  2. tìm mã đó trên trang chính thức -> các bản (OP05-119, _p1, _p2, ...),
  3. so ảnh SNKRDUNK với từng bản (ảnh thu nhỏ, tương quan màu) và chọn bản giống nhất,
  4. chỉ nhận khi đủ giống và hơn hẳn bản đứng thứ hai; không chắc thì giữ ảnh SNKRDUNK.
Ảnh nhận được lưu ở img/<mã chính thức>.webp (rộng 480px), bảng ghép ở data/official_img.json.
Chạy tăng dần: thẻ đã ghép thì bỏ qua; thẻ chưa ghép được thì 14 ngày thử lại một lần.

Biến môi trường: OI_LIMIT (số thẻ tối đa mỗi lần, mặc định không giới hạn), OI_QA=1 (xuất qa_official.jpg).
"""
import io
import json
import os
import random
import re
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import requests
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
IMG = ROOT / "img"
MAP = DATA / "official_img.json"
BASE = "https://www.onepiece-cardgame.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
MIN_SIM = 0.80      # tương quan tối thiểu với bản giống nhất
MIN_GAP = 0.04      # bản giống nhất phải hơn bản thứ hai ít nhất chừng này
RETRY_DAYS = 14

S = requests.Session()
S.headers.update({"User-Agent": UA, "Accept-Language": "ja,en;q=0.8"})


def get(url, **kw):
    for i in range(3):
        try:
            r = S.get(url, timeout=30, **kw)
            if r.status_code == 200:
                return r
            if r.status_code == 404:
                return None
        except requests.RequestException:
            pass
        time.sleep(2 * (i + 1))
    return None


def code_of(name):
    m = re.search(r"\[([A-Z]+\d*-\d{3})\]", name)
    return m.group(1) if m else None


_variants = {}


def variants(code):
    """Các mã bản thẻ trên trang chính thức cho một mã thẻ, ví dụ OP05-119 -> [OP05-119, OP05-119_p1, ...]."""
    if code in _variants:
        return _variants[code]
    r = get(f"{BASE}/cardlist/", params={"freewords": code})
    ids = []
    if r is not None:
        for v in re.findall(r'id="(' + re.escape(code) + r'(?:_[a-z]+\d+)?)"', r.text):
            if v not in ids:
                ids.append(v)
    _variants[code] = ids
    time.sleep(0.4)
    return ids


def _run(vals, thr):
    """Đoạn liên tiếp dài nhất có giá trị >= thr."""
    best, cur, start = (0, 0), 0, 0
    for k, v in enumerate(vals + [0]):
        if v >= thr:
            if cur == 0:
                start = k
            cur += 1
        else:
            if cur > best[1] - best[0]:
                best = (start, start + cur)
            cur = 0
    return best


def crop_card(im):
    """Cắt đúng lá thẻ khỏi ảnh SNKRDUNK: nền trong suốt/nền trơn, bỏ cả huy hiệu tròn nhỏ đặt cạnh thẻ."""
    im = im.convert("RGBA")
    w, h = im.size
    a = im.getchannel("A")
    if a.getextrema()[0] > 200:  # không có nền trong suốt -> coi điểm khác màu góc là thẻ
        rgb = im.convert("RGB")
        bg = rgb.getpixel((2, 2))
        a = rgb.point(lambda v: v).convert("L")
        px, mp = rgb.load(), Image.new("L", (w, h))
        mpx = mp.load()
        for y in range(h):
            for x in range(w):
                p = px[x, y]
                mpx[x, y] = 255 if abs(p[0] - bg[0]) + abs(p[1] - bg[1]) + abs(p[2] - bg[2]) > 40 else 0
        a = mp
    m = a.point(lambda v: 1 if v > 24 else 0)
    d = list(m.getdata())
    cols = [sum(d[y * w + x] for y in range(h)) for x in range(w)]
    rows = [sum(d[y * w:(y + 1) * w]) for y in range(h)]
    x0, x1 = _run(cols, max(cols) * 0.6)
    y0, y1 = _run(rows, max(rows) * 0.6)
    if x1 - x0 < 20 or y1 - y0 < 20:
        return im.convert("RGB")
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
    return Image.alpha_composite(bg, im).convert("RGB").crop((x0, y0, x1, y1))


def fp(im):
    """Dấu vân tay: ảnh 20x28, bỏ 6% viền, chuẩn hoá từng kênh màu."""
    w, h = im.size
    im = im.crop((int(w * .06), int(h * .06), int(w * .94), int(h * .94))).resize((20, 28), Image.BILINEAR)
    vals = []
    for ch in im.split():
        d = list(ch.getdata())
        m = sum(d) / len(d)
        sd = (sum((v - m) ** 2 for v in d) / len(d)) ** 0.5 or 1
        vals += [(v - m) / sd for v in d]
    return vals


def sim(a, b):
    return sum(x * y for x, y in zip(a, b)) / len(a)


_off = {}


def official(vid):
    """(ảnh PIL, dấu vân tay) của một bản thẻ chính thức."""
    if vid in _off:
        return _off[vid]
    r = get(f"{BASE}/images/cardlist/card/{vid}.png")
    out = None
    if r is not None:
        try:
            im = Image.open(io.BytesIO(r.content)).convert("RGBA")
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            rgb = Image.alpha_composite(bg, im).convert("RGB")
            out = (rgb, fp(rgb))
        except Exception:
            out = None
    _off[vid] = out
    time.sleep(0.15)
    return out


def main():
    snaps = sorted(DATA.glob("20*.json"))
    cards = json.loads(snaps[-1].read_text(encoding="utf-8"))["cards"]
    mp = json.loads(MAP.read_text(encoding="utf-8")) if MAP.exists() else {}
    IMG.mkdir(exist_ok=True)
    today = date.today()
    limit = int(os.environ.get("OI_LIMIT") or 0)
    todo = []
    for c in cards:
        e = mp.get(str(c["id"]))
        if e and e.get("o") and (IMG / f"{e['o']}.webp").exists():
            continue
        if e and not e.get("o") and e.get("t") and date.fromisoformat(e["t"]) > today - timedelta(days=RETRY_DAYS):
            continue
        todo.append(c)
    if limit:
        todo = todo[:limit]
    print(f"Ảnh chính thức: {len(todo)} thẻ cần xử lý / {len(cards)} thẻ")
    qa = []
    ok = miss = 0
    t0 = time.time()
    for i, c in enumerate(todo):
        cid = str(c["id"])
        code = code_of(c["n"])
        vs = variants(code) if code else []
        best = None
        mine = None
        scores = []
        if vs and c.get("img"):
            r = get(c["img"] + "?size=m")
            if r is not None:
                try:
                    mine = crop_card(Image.open(io.BytesIO(r.content)))
                    f0 = fp(mine)
                    for v in vs:
                        o = official(v)
                        if o:
                            scores.append((sim(f0, o[1]), v))
                    scores.sort(reverse=True)
                except Exception as ex:
                    print("  lỗi ảnh", cid, ex)
                    mine = None
        if scores:
            s1, v1 = scores[0]
            s2 = scores[1][0] if len(scores) > 1 else -1
            twin = len(scores) > 1 and sim(_off[v1][1], _off[scores[1][1]][1]) >= 0.97  # bản in lại cùng hình
            if s1 >= MIN_SIM and (s1 - s2 >= MIN_GAP or twin):
                best = v1
        if best:
            dst = IMG / f"{best}.webp"
            if not dst.exists():
                im = _off[best][0]
                im = im.resize((480, round(480 * im.height / im.width)), Image.LANCZOS)
                im.save(dst, "WEBP", quality=80, method=6)
            mp[cid] = {"o": best, "s": round(scores[0][0], 3)}
            ok += 1
        else:
            mp[cid] = {"o": None, "s": round(scores[0][0], 3) if scores else None,
                       "c": [v for _, v in scores[:3]], "t": today.isoformat()}
            miss += 1
        if os.environ.get("OI_QA") and scores and (len(qa) < 400):
            qa.append((c, mine, scores[:3], best))
        if (i + 1) % 50 == 0:
            print(f"  {i + 1}/{len(todo)}  ghép được {ok}, chưa ghép {miss}  ({time.time() - t0:.0f}s)")
            MAP.write_text(json.dumps(mp, ensure_ascii=False, sort_keys=True, indent=0), encoding="utf-8")
    MAP.write_text(json.dumps(mp, ensure_ascii=False, sort_keys=True, indent=0), encoding="utf-8")
    tot = sum(1 for c in cards if (mp.get(str(c["id"])) or {}).get("o"))
    print(f"Xong: lần này ghép {ok}, chưa ghép {miss}. Tổng {tot}/{len(cards)} thẻ có ảnh chính thức.")
    if os.environ.get("OI_QA") and qa:
        qa_sheet(qa)


def qa_sheet(qa):
    """Tấm ảnh kiểm tra: mỗi dòng = ảnh SNKRDUNK | 3 bản chính thức giống nhất (bản được chọn viền xanh)."""
    random.seed(1)
    pick = [q for q in qa if not q[3]][:40] + random.sample([q for q in qa if q[3]], min(60, sum(1 for q in qa if q[3])))
    W, H = 90, 126
    sheet = Image.new("RGB", (4 * (W + 6) + 260, len(pick) * (H + 8)), "white")
    d = ImageDraw.Draw(sheet)
    for r, (c, mine, sc, best) in enumerate(pick):
        y = r * (H + 8)
        if mine:
            sheet.paste(mine.resize((W, H)), (0, y))
        for k, (s, v) in enumerate(sc):
            x = (k + 1) * (W + 6)
            sheet.paste(_off[v][0].resize((W, H)), (x, y))
            if v == best:
                d.rectangle([x - 2, y - 2, x + W + 1, y + H + 1], outline=(0, 160, 0), width=3)
            d.text((x + 2, y + H - 12), f"{v[-6:]} {s:.2f}", fill=(255, 0, 0))
        d.text((4 * (W + 6) + 4, y + 4), f"{c['g']} {c['id']}", fill=(0, 0, 0))
        d.text((4 * (W + 6) + 4, y + 18), c["n"][:40], fill=(80, 80, 80))
        d.text((4 * (W + 6) + 4, y + 32), "OK" if best else "KHONG GHEP", fill=(0, 140, 0) if best else (200, 0, 0))
    sheet.save(ROOT / "qa_official.jpg", quality=85)
    print("Đã lưu qa_official.jpg")


if __name__ == "__main__":
    sys.exit(main())
