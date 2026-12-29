"""Xu hướng giá của từng thẻ (tăng / giảm / đi ngang), tính lại mỗi ngày từ data/YYYY-MM-DD.json.

Với từng nguồn (SNKR PSA10, SNKR A, Cardrush A, đều quy ra yên):
    thay đổi = trung vị 7 ngày gần nhất / trung vị 7 ngày liền trước - 1   (mỗi tuần cần ít nhất 4 ngày có giá)
Mức của thẻ = mức mà ít nhất 2 nguồn cùng đạt (nguồn mạnh thứ hai); thẻ chỉ có 1 nguồn thì lấy nguồn đó.
Đang tăng khi: mức >= +5%, không nguồn nào ngược chiều quá 3%, giá hôm nay vẫn cao hơn tuần trước ít nhất 2.5%,
và có nguồn đổi từ ¥300 trở lên (bỏ thẻ vài trăm yên, nhích nhẹ đã thành vài chục %).
Đang giảm: tương tự, chiều ngược lại. Còn lại là đi ngang. Thiếu lịch sử thì để trống.
"""
import json
from statistics import median

TH, CONTRA, NOW, YEN = .05, .03, .025, 300
SRC = ("p", "a", "cr")


def load(files):
    """{id: {nguồn: [giá yên theo ngày]}}, số ngày."""
    H, n = {}, len(files)
    for i, f in enumerate(files):
        d = json.loads(f.read_text(encoding="utf-8"))
        rate = d.get("usd_jpy")
        for c in d["cards"]:
            h = H.setdefault(str(c["id"]), {k: [None] * n for k in SRC})
            if rate:
                for k in ("p", "a"):
                    if c.get(k):
                        h[k][i] = c[k] * rate
            h["cr"][i] = c.get("cr")
    return H, n


def _med(s, a, b):
    v = [x for x in s[max(a, 0):b] if x]
    return median(v) if len(v) >= 4 else None


def trend(h, t):
    """(chiều 1/-1/0, mức, {nguồn: thay đổi}) tại ngày thứ t; None nếu chưa đủ lịch sử."""
    ch, now, mv = {}, [], []
    for k in SRC:
        a, b = _med(h[k], t - 6, t + 1), _med(h[k], t - 13, t - 6)
        if a and b:
            ch[k] = a / b - 1
            mv.append(a - b)
            if h[k][t]:
                now.append(h[k][t] / b - 1)
    if not ch:
        return None
    for s in (1, -1):
        v = sorted((x * s for x in ch.values()), reverse=True)
        lv = v[1] if len(v) > 1 else v[0]
        if lv >= TH - 1e-9 and v[-1] > -CONTRA and now and sum(now) / len(now) * s >= NOW \
                and max(x * s for x in mv) >= YEN:
            return s, lv * s, ch
    return 0, 0, ch


def attach(cards, files):
    """Gắn c["tr"] = [chiều, mức %, PSA10 %, SNKR A %, Cardrush %] (null = nguồn không đủ dữ liệu)."""
    H, n = load(sorted(files)[-14:])
    up = dn = 0
    for c in cards:
        c.pop("tr", None)
        r = trend(H[str(c["id"])], n - 1) if n >= 8 and str(c["id"]) in H else None
        if r:
            c["tr"] = [r[0], round(r[1] * 100)] + [round(r[2][k] * 100) if k in r[2] else None for k in SRC]
            up += r[0] > 0
            dn += r[0] < 0
    print(f"xu hướng: {up} tăng, {dn} giảm")
