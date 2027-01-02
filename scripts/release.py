"""Thời điểm ra mắt tại Nhật của từng thẻ: "YYYY-MM" nếu biết tháng, "YYYY" nếu chỉ biết năm, None nếu chưa rõ.

Thứ tự ưu tiên:
1. DATES: ngày phát hành của đợt (tcgkakaku.e-starbox.com, tcg-portal.jp, cardrush.media, onehappy.co.jp).
2. Tạp chí: tính theo ngày bán, không theo số in trên bìa (V Jump bán trước 2 tháng, Saikyo Jump trước 1 tháng).
3. Tháng/năm ghi trong tên thẻ trên SNKRDUNK.
4. Năm trong đường dẫn PSA (năm in, có thể lệch 1 năm ở thẻ ra cuối năm).
"""
import re

M = "jan feb mar apr may jun jul aug sep oct nov dec".split()

DATES = [  # xét từ trên xuống, khớp đợt phát hành đầu tiên
    (r"Judge Promotion Pack Vol\.1", "2025"), (r"Judge Promotion Pack Vol\.2", "2025"),
    (r"Judge Promotion Pack Vol\.[34]", "2026"),
    # giải lớn: theo ngày thi đấu, không theo tên mùa giải
    (r"2023 World Final", "2024-03"), (r"2024 World Final", "2025-03"), (r"25-26 Japan Finals", "2026-02"),
    (r"25-26 Season 1", "2025"),
    # SNKRDUNK ghi nhầm "2023": thẻ OP06/OP07 của số 35-37 năm 2024
    (r"OP07-019.*2023 No\.35|OP06-022.*2023 No\.36", "2024"),
    (r"Junior Exchange Event on Amazon", "2025-09"), (r"One Year Anniversary POP UP", "2023-08"),
    (r"Netflix Series Live-Action", "2026-03"), (r"Playmat&Card Set -Luffy&Bonney", "2026-10"),
    (r"29th Edition", "2026"), (r"P-063\] \(V Jump", "2023-11"),
    # quà giao lưu không ghi ngày: theo số thứ tự P- nằm giữa các thẻ đã biết ngày
    (r"P-024\]\s+\(Meetup", "2022"), (r"P-0(68|69|77)\] \(Meetup|P-078\].*Exchange Meeting", "2024"),
    (r"\[P-033\] \(Promotion Card Seven", "2023"), (r"Promotion Card Set 2\)", "2023"),
    (r"Pre-errata.*8 Pack Battle\)", "2023"),
    # suy từ thời điểm SNKRDUNK mở trang (nằm giữa các thẻ đã biết ngày) và thông tin đợt phát
    (r"Ukiyo-e Set", "2024"), (r"Torejan Hunt.*Part 4", "2025"), (r"DON!! Card Pack Vol\.1", "2025"), (r"P-117\]", "2025"),
    (r"Extra Booster.*Memorial", "2024-01"), (r"Extra Booster.*Anime 25th", "2025-01"),
    (r"Extra Booster.*Heroines Edition Vol\.2", "2026-10"), (r"Extra Booster.*Heroines", "2025-10"),
    (r"Extra Booster.*EGGHEAD", "2026-01"),
    (r"The Best Storage Box", "2024-12"), (r"The Best vol\.2", "2025-07"), (r"Premium Booster.*The Best", "2024-07"),
    (r"THE TIME OF BATTLE \[OP-16\] Release Event", "2026-05"),
    (r"Booster.*ROMANCE DAWN", "2022-07"), (r"Booster.*Paramount War", "2022-11"),
    (r"Booster.*(Pillars Of Strength|Formidable Enemy)", "2023-02"),
    (r"Booster.*(Kingdoms Of Intrigue|Kingdom Of Conspiracy)", "2023-05"),
    (r"Booster.*Awakening of the New Era", "2023-08"), (r"Booster.*Wings of (the )?Captain", "2023-11"),
    (r"Booster.*(in the Future|After 500 years)", "2024-02"), (r"Booster.*Two Legends", "2024-05"),
    (r"Booster.*Emperors in the New World", "2024-08"), (r"Booster.*Royal Blood", "2024-11"),
    (r"Booster.*Fist of Divine Speed", "2025-03"), (r"Booster.*LEGACY OF THE MASTER", "2025-05"),
    (r"Booster.*CARRYING ON HIS WILL", "2025-08"), (r"Booster.*AZURE SEA'S SEVEN", "2025-11"),
    (r"Booster.*KAMI's Island", "2026-02"), (r"Booster.*TIME OF BATTLE", "2026-05"),
    (r"Booster.*STRONGEST WARRIORS", "2026-08"), (r"Booster.*DOMINANCE OF GOD", "2026-11"),
    (r"Start Deck .(Green Uta|Blue Donq|Purple Monkey)", "2024-07"), (r"Start Deck .Blue Buggy", "2025-06"),
    (r"Start Deck.*Ace&Sabo&Luffy", "2026-10"),
    # bộ thẻ
    (r"Best Selection vol\.1", "2023-10"), (r"Best Selection vol\.2", "2024-05"), (r"Best Selection vol\.3", "2024-10"),
    (r"Best Selection vol\.4", "2025-05"), (r"Best Selection vol\.5", "2025-10"), (r"Best Selection vol\.6", "2026-03"),
    (r"Best Selection vol\.7", "2026-10"), (r"6 assort vol\.1", "2025-09"), (r"6 assort vol\.2", "2026-10"),
    (r"Flame-Flame Fruit", "2026-10"), (r"Live Action Edition vol\.2", "2026-07"), (r"Live Action Edition", "2024-02"),
    (r"Kumamoto", "2026-02"), (r"Leader Collection", "2024-11"), (r"Premium Card Collection.*FILM RED", "2023-05"),
    (r"Premium Card Collection.*Uta", "2023-10"), (r"Premium Card Collection.*Girls", "2023-10"),
    (r"Premium Card Collection.*25th Anniversary", "2022-07"), (r"Premium Card Collection.*Fest 23-24", "2024-03"),
    (r"ONE PIECE DAY'24", "2024-08"), (r"ONE PIECE DAY'25", "2025-08"), (r"Collection.*ONE PIECE DAY'26", "2026-11"),
    (r"ONEPIECE Day23", "2023-07"), (r"Nike Collaboration", "2026-09"), (r"vol\.1 Vinsmoke Reiju", "2026-01"),
    (r"BASE SHOP vol\.1", "2025-12"), (r"BASE SHOP vol\.2", "2026-12"), (r"BASE SHOP Limited Playmat vol\.2", "2026-07"),
    (r"China 2nd ANNIV", "2025-06"), (r"English 2nd ANNIV", "2025-09"), (r"Goods Set .2nd ANNIV", "2024-12"),
    (r"3rd ANNIVERSARY SET", "2025-12"), (r"\(1st ANNIVERSARY SET", "2023-10"),
    (r"FILM RED Finale", "2023-01"), (r"Encore Pack", "2023-11"), (r"FILM RED.*Tutorial Deck", "2022-08"),
    # phụ kiện
    (r"Playmat Limited Edition vol\.3", "2025-05"), (r"Playmat Limited Edition vol\.4", "2025-10"),
    (r"Playmat Limited Edition vol\.5", "2026-03"), (r"Playmat Limited Edition vol\.6", "2026-10"),
    (r"Whole Cake Island", "2026-03"), (r"Playmat Nami & Robin", "2026-11"), (r"Playmat Nefeltari Vivi", "2025-10"),
    (r"Official Card Case Limited", "2023-11"), (r"SOUND LOADER Volume", "2024-08"),
    # gói quà
    (r"Standard Battle Pack Vol\.1\"?\)", "2022-09"), (r"Standard Battle Pack Vol\.2\"?\)", "2022-12"),
    (r"Standard Battle Pack Vol\.3\"?\)", "2023-03"), (r"Standard Battle Pack Vol\.4\"?\)", "2023-06"),
    (r"Standard Battle Pack Vol\.5\"?\)", "2023-10"), (r"Standard Battle Pack Vol\.6\"?\)", "2023-12"),
    (r"Standard Battle Pack Vol\.7\"?\)", "2024-03"), (r"Standard Battle Pack Vol\.8\"?\)", "2024-06"),
    (r"Standard Battle Pack Vol\.9\"?\)", "2024-09"), (r"Standard Battle Pack Vol\.10", "2024-11"),
    (r"Standard Battle Pack Vol\.11", "2025-03"), (r"Standard Battle Pack Vol\.12", "2025-06"),
    (r"Standard Battle Pack Vol\.13", "2025-09"), (r"Standard Battle Pack Vol\.14", "2025-12"),
    (r"Standard Battle Pack Vol\.15", "2026-03"), (r"Standard Battle Pack Vol\.16", "2026-06"),
    (r"Standard Battle Pack Vol\.17", "2026-09"), (r"Standard Battle Pack Vol\.18", "2026-12"),
    (r"Promotion Pack EX Vol\.1", "2024-05"), (r"Promotion Pack EX Vol\.3", "2025-10"),
    (r"Promotion Pack EX Vol\.4", "2026-05"), (r"Promotion Pack EX Vol\.5", "2026-10"),
    (r"Promotion Pack 2022 Vol\.2", "2022-12"), (r"Promotion Pack 2022", "2022-07"),
    (r"Promotion Pack Vol\.4", "2023-10"), (r"Promotion Pack Vol\.5", "2024-04"),
    (r"\bPromotion Pack Vol\.6", "2024-09"), (r"\bPromotion Pack Vol\.7", "2025-03"), (r"\bPromotion Pack Vol\.8", "2025-10"),
    (r"\bPromotion Pack Vol\.9", "2026-03"), (r"\bPromotion Pack Vol\.10", "2026-10"),
    (r"Promotion Card Set 2026 Vol\.2", "2026-10"), (r"Promotion Card Set 2026", "2026-03"),
    (r"Let's Get Started", "2025-01"), (r"New Four Emperors\"", "2025-07"), (r"3th ! ONE PIECE", "2025-08"),
    (r"4th ! ONE PIECE", "2026-08"), (r"ROUND1", "2026-07"), (r"Strongest Three Brothers", "2024-07"),
    (r"Ultimate Warriors Pack", "2026-04"), (r"Ichibansho", "2026-02"), (r"CHOPPER's 1 Issue", "2026-04"),
    (r"Seven-Eleven Collaboration\"", "2024-08"), (r"ONE PIECE EMOTION", "2024-08"), (r"magazine Vol\.17", "2023-09"),
    (r"Heroines 021", "2026-12"), (r"1st ANNIVERSARY COMPLETE GUIDE", "2023-08"), (r"Friend Tag Meetup", "2026-04"),
    (r"Fest 25-26 in Tokyo", "2026-03"), (r"25-26 World Final", "2026-03"), (r"25-26 Season 2 Finals", "2026-01"),
    (r"Fest 26-27", "2026-10"), (r"26-27 Season 1 BCGFest", "2026-03"),
    (r"Season 2 Regionals|26-27 Season 2\"", "2026-10"),
]


def _shift(y, m, back):
    m -= back
    return f"{y - 1}-{m + 12:02d}" if m < 1 else f"{y}-{m:02d}"


# Pokemon: mã bộ -> tháng phát hành
PKM = {"M1L": "2025-08", "M1S": "2025-08", "M2": "2025-09", "M2a": "2025-11", "MC": "2025-12", "M3": "2026-01",
       "M4": "2026-03", "M5": "2026-05", "M6": "2026-07", "M7": "2026-11"}


def release(name, url=""):
    pk = re.search(r"\[([A-Za-z0-9-]+) \d{3}/\d{3}\]", name)
    if pk and pk.group(1) in PKM:
        return PKM[pk.group(1)], "bang"
    n = name.replace("’", "'")
    for rx, d in DATES:
        if re.search(rx, n, re.I):
            return d, "bang"
    s = n[n.rfind("](") + 1:] if "](" in n else n[n.rfind("] (") + 1:]
    psa = re.search(r"/tcg-cards/(\d{4})/", url or "")
    # tạp chí
    mag = re.search(r"(V\s*Jump|S[ia]i?kyo\s*Jump)", s, re.I)
    y = re.search(r"(?<!\d)(20\d\d)(?!\d)", s)
    mo = re.search(r"\b(" + "|".join(M) + r")[a-z]*\b", s, re.I)
    dot = re.search(r"(20\d\d)\.(\d{1,2})\b", s)
    if mag:
        back = 2 if mag[1][0] in "Vv" else 1
        if dot:
            return _shift(int(dot[1]), int(dot[2]), back), "tapchi"
        if y and mo:
            return _shift(int(y[1]), M.index(mo[1].lower()[:3]) + 1, back), "tapchi"
    # Weekly Shonen Jump: số 1 đến 5 bán từ tháng 12 năm trước
    w = re.search(r"Weekly Shonen\s+Jump (20\d\d) (?:No\.|Issue #?)?\s*(\d+)", s, re.I)
    if w:
        return (str(int(w[1]) - 1) + "-12" if int(w[2]) <= 5 else w[1]), "tapchi"
    if y and mo and not mag:
        return f"{y[1]}-{M.index(mo[1].lower()[:3]) + 1:02d}", "ten"
    if psa:
        return psa[1], "psa"
    if y and not mag:
        return y[1], "ten"
    return None, ""


def attach(cards):
    """Gắn c["y"] = "YYYY-MM" / "YYYY" (bỏ trống nếu chưa rõ)."""
    miss = 0
    for c in cards:
        c.pop("y", None)
        d = release(c["n"], c.get("purl"))[0]
        if d:
            c["y"] = d
        else:
            miss += 1
    print(f"năm ra mắt: {len(cards) - miss} thẻ có, {miss} chưa rõ")
