"""Kiểm tra dữ liệu ngày hôm nay trước khi lưu và đăng trang.

So bản lưu mới nhất với bản ngay trước đó. Nếu thiếu nhiều (lượt lấy giá bị chặn, lỗi mạng...)
thì thoát mã 1: workflow dừng, KHÔNG lưu dữ liệu xấu và KHÔNG đăng trang; tác vụ bảo đảm lúc 06:41
và lịch dự phòng 08:23 sẽ chạy lại. Xem RULES.md mục 0.
"""
import glob, json, sys

fs = sorted(glob.glob("data/20*.json"))
if len(fs) < 2:
    print("Chưa đủ 2 bản lưu để so, bỏ qua kiểm tra"); sys.exit(0)
cur, prev = (json.load(open(f, encoding="utf-8")) for f in (fs[-1], fs[-2]))


def stats(d):
    c = d["cards"]
    return {
        "thẻ": len(c),
        "có giá SNKR A": sum(1 for x in c if x.get("a")),
        "có giá SNKR PSA10": sum(1 for x in c if x.get("p")),
        "có giá Cardrush A": sum(1 for x in c if x.get("cr") is not None),
        "có số đã bán 7 ngày": sum(1 for x in c if "t7" in x),
    }


s, p = stats(cur), stats(prev)
MIN = {"thẻ": 0.97, "có giá SNKR A": 0.85, "có giá SNKR PSA10": 0.85, "có giá Cardrush A": 0.85, "có số đã bán 7 ngày": 0.90}
bad = []
print(f"So {fs[-1][5:15]} với {fs[-2][5:15]}:")
for k, lim in MIN.items():
    r = s[k] / p[k] if p[k] else 1
    flag = "OK" if r >= lim else "THIẾU"
    print(f"  {k:22s} {s[k]:5d} / {p[k]:5d}  ({r:.0%}, tối thiểu {lim:.0%})  {flag}")
    if r < lim:
        bad.append(k)
rate = cur.get("usd_jpy") or 0
print(f"  tỷ giá USD/JPY {rate}")
if not 100 < rate < 250:
    bad.append("tỷ giá")
if bad:
    print("::error::Dữ liệu hôm nay thiếu bất thường: " + ", ".join(bad) + ". Không lưu và không đăng trang.")
    sys.exit(1)
print("Dữ liệu đầy đủ.")
