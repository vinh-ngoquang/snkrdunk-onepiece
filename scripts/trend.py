"""Biến động giá PSA10 của từng thẻ (tăng / giảm / đi ngang), tính lại mỗi ngày từ data/YYYY-MM-DD.json.

Chỉ dùng giá SNKR PSA10 (quy ra yên). Công thức theo yêu cầu 29/12/2026, để phát hiện sớm:
    mức = giá hôm nay / trung bình 14 ngày liền trước (không gồm hôm nay) - 1   (cần ít nhất 7 ngày có giá)
Đang tăng khi mức >= +TH, đang giảm khi mức <= -TH; kèm điều kiện giá lệch từ ¥300 trở lên
và hôm nay có ít nhất 2 tin rao (1 tin thì giá là của một người, tin rẻ bán hết là nhảy vọt).
Còn lại là đi ngang. Thiếu lịch sử hoặc hôm nay không có giá thì để trống.
"""
import json
from statistics import mean

TH, YEN, MIN_N, DAYS, MIN_D = .05, 300, 2, 14, 7


def load(files):
    """{id: [(giá PSA10 yên, số tin) theo ngày]}, số ngày."""
    H, n = {}, len(files)
    for i, f in enumerate(files):
        d = json.loads(f.read_text(encoding="utf-8"))
        rate = d.get("usd_jpy")
        for c in d["cards"]:
            h = H.setdefault(str(c["id"]), [None] * n)
            if rate and c.get("p"):
                h[i] = (c["p"] * rate, c.get("pc") or 0)
    return H, n


def trend(h, t):
    """(chiều 1/-1/0, mức, trung bình 14 ngày trước, giá hôm nay) tại ngày thứ t; None nếu thiếu dữ liệu."""
    v = [x[0] for x in h[max(t - DAYS, 0):t] if x]
    if not h[t] or len(v) < MIN_D:
        return None
    b, a = mean(v), h[t][0]
    lv = a / b - 1
    ok = abs(lv) >= TH - 1e-9 and abs(a - b) >= YEN and h[t][1] >= MIN_N
    return ((1 if lv > 0 else -1) if ok else 0), lv, b, a


def attach(cards, files):
    """Gắn c["tr"] = [chiều, mức %, trung bình 14 ngày trước (yên), giá hôm nay (yên)]."""
    H, n = load(sorted(files)[-(DAYS + 1):])
    up = dn = 0
    for c in cards:
        c.pop("tr", None)
        r = trend(H[str(c["id"])], n - 1) if str(c["id"]) in H else None
        if r:
            c["tr"] = [r[0], round(r[1] * 100), round(r[2]), round(r[3])]
            up += r[0] > 0
            dn += r[0] < 0
    print(f"xu hướng PSA10: {up} tăng, {dn} giảm")
