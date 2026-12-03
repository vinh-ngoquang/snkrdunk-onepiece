"""Gộp kết quả psa_refresh.js (dạng gọn "id=g10/tot ...") vào data/psa_pop.json.

Cách dùng: python3 scripts/psa_merge.py duong_dan_file_compact.txt
"""
import datetime
import json
import sys
from pathlib import Path

POP = Path(__file__).resolve().parent.parent / "data" / "psa_pop.json"


def main(path):
    d = json.loads(POP.read_text(encoding="utf-8"))
    cards = d["cards"]
    changed = unknown = 0
    for tok in Path(path).read_text(encoding="utf-8").split():
        cid, val = tok.split("=")
        g10, tot = (int(x) for x in val.split("/"))
        e = cards.get(cid)
        if e is None:
            unknown += 1
            continue
        if (e["g10"], e["tot"]) != (g10, tot):
            changed += 1
        e["g10"], e["tot"] = g10, tot
    d["fetched"] = datetime.date.today().isoformat()
    POP.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"PSA Pop: {len(cards)} thẻ, {changed} thẻ đổi số, {unknown} id không có trong file")


if __name__ == "__main__":
    main(sys.argv[1])
