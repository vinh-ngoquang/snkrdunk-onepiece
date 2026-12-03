import json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import cardrush as cr
ROOT = Path(__file__).resolve().parent.parent
snap = json.loads(sorted((ROOT / "data").glob("*.json"))[-1].read_text(encoding="utf-8"))
cards = snap["cards"]
random.seed(7)
pick = [c for c in cards if c["id"] == "106779"]
for g, n in [("SPC", 12), ("Manga", 8), ("Promo", 15)]:
    pick += random.sample([c for c in cards if c["g"] == g], n)
cr.MATCH_MAX = 999
cr.attach(pick)
for c in pick:
    code = cr.CODE_RE.search(c["n"])
    print(f'### {c["g"]} | {c["n"][:80]} | snk img {c["img"][-45:]}')
    if not code:
        print("   (không có mã)"); continue
    allc = cr.search(code.group(1))
    print(f'   cardrush tổng {len(allc)}, rankA {len(cr.rank_a(allc, code.group(1)))}')
    hs = cr._img_cache.get(c["img"] + "?size=m")
    sc = []
    for it in cr.rank_a(allc, code.group(1)):
        hc = cr._load(it["img"], 0.05)
        sc.append((cr.dist(hs, hc) if hs is not None and hc is not None else 999, it["price"], it["stock"], it["name"]))
    for x in sorted(sc)[:4]:
        print("   ", x)
