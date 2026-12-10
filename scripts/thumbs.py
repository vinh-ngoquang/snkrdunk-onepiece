"""Tải sẵn ảnh thẻ SNKRDUNK (cỡ m) về thumbs/<id>.webp.

Trang cần ảnh cùng tên miền để nút "Ảnh chào hàng" ghép được file PNG
(trình duyệt chặn ghép ảnh lấy thẳng từ cdn.snkrdunk.com). Chỉ tải thẻ chưa có ảnh.
"""
import json
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "thumbs"


def main():
    snaps = sorted((ROOT / "data").glob("20*.json"))
    cards = json.loads(snaps[-1].read_text(encoding="utf-8"))["cards"]
    OUT.mkdir(exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0"
    new = fail = 0
    for c in cards:
        f = OUT / f"{c['id']}.webp"
        if f.exists() or not c.get("img"):
            continue
        try:
            r = s.get(c["img"] + "?size=m", timeout=20)
            if r.status_code == 200 and r.content[:4] == b"RIFF":
                f.write_bytes(r.content)
                new += 1
            else:
                fail += 1
        except requests.RequestException:
            fail += 1
        time.sleep(0.05)
    print(f"Ảnh thu nhỏ: tải mới {new}, lỗi {fail}, tổng {len(list(OUT.glob('*.webp')))}")


if __name__ == "__main__":
    main()
