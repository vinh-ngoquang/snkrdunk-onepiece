"""Xu hướng giá PSA10 của từng thẻ (tăng / giảm / đi ngang), tính lại mỗi ngày từ data/YYYY-MM-DD.json.

Chỉ dùng giá SNKR PSA10 (quy ra yên), theo yêu cầu 29/12/2026:
    mức = trung vị 7 ngày gần nhất / trung vị 7 ngày liền trước - 1   (mỗi tuần cần ít nhất 4 ngày có giá)
Đang tăng khi: mức >= +5%, giá đổi từ ¥300 trở lên, giá hôm nay vẫn cao hơn tuần trước ít nhất 2.5%,
và hôm nay có ít nhất 2 tin rao (1 tin thì giá là của một người, tin rẻ bán hết là nhảy vọt).
Đang giảm: tương tự, chiều ngược lại. Còn lại là đi ngang. Thiếu lịch sử thì để trống.
"""
import json
from statistics import median

TH, NOW, YEN, MIN_N = .05, .025, 300, 2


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


def _med(s, a, b):
    v = [x[0] for x in s[max(a, 0):b] if x]
    return median(v) if len(v) >= 4 else None


def trend(h, t):
    """(chiều 1/-1/0, mức, giá giữa tuần trước, giá giữa tuần này) tại ngày thứ t; None nếu chưa đủ lịch sử."""
    a, b = _med(h, t - 6, t + 1), _med(h, t - 13, t - 6)
    if not a or not b:
        return None
    lv = a / b - 1
    s = 1 if lv > 0 else -1
    ok = abs(lv) >= TH - 1e-9 and abs(a - b) >= YEN and h[t] \
        and h[t][1] >= MIN_N and (h[t][0] / b - 1) * s >= NOW
    return (s if ok else 0), lv, b, a


def attach(cards, files):
    """Gắn c["tr"] = [chiều, mức %, giá giữa tuần trước (yên), giá giữa tuần này (yên)]."""
    H, n = load(sorted(files)[-14:])
    up = dn = 0
    for c in cards:
        c.pop("tr", None)
        r = trend(H[str(c["id"])], n - 1) if n >= 8 and str(c["id"]) in H else None
        if r:
            c["tr"] = [r[0], round(r[1] * 100), round(r[2]), round(r[3])]
            up += r[0] > 0
            dn += r[0] < 0
    print(f"xu hướng PSA10: {up} tăng, {dn} giảm")
