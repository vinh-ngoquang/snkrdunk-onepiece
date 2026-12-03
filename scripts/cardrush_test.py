import json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import cardrush
ROOT = Path(__file__).resolve().parent.parent
snap = json.loads(sorted((ROOT / "data").glob("*.json"))[-1].read_text(encoding="utf-8"))
cards = snap["cards"]
random.seed(7)
pick = [c for c in cards if c["id"] == "106779"]
for g, n in [("SPC", 15), ("Manga", 10), ("Promo", 25)]:
    pick += random.sample([c for c in cards if c["g"] == g], n)
cardrush.attach(pick)
for c in pick:
    print(f'{c["g"]:5s} | {c["n"][:70]:70s} | {c.get("crd")} | {c.get("cr")} | {c.get("crs")} | {c.get("crn")}')
