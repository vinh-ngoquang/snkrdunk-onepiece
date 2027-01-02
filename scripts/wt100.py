"""Hạng độ yêu thích nhân vật: ONE PIECE WORLD TOP 100 lần 2 (WT100, kết quả công bố 23/08/2026).

Mỗi dòng: (hạng, tên hiển thị, regex khớp tên nhân vật trong tên thẻ SNKRDUNK).
Regex chỉ chạy trên phần tên nhân vật (trước độ hiếm / mã thẻ), không chạy trên tên sự kiện.
Thẻ có nhiều nhân vật (vd "Ace & Sabo & Luffy") lấy hạng cao nhất.
"""
import re

WT100 = [
    (1, "Monkey D. Luffy", r"\bLuffy\b"),
    (2, "Roronoa Zoro", r"\bZoro\b"),
    (3, "Sanji", r"\bSanji\b"),
    (4, "Nami", r"(?<![\w-])Nami\b"),
    (5, "Trafalgar Law", r"\bTrafalg[ae]r\b|\bLaw\b"),
    (6, "Nico Robin", r"\bRobin\b|M(?:is)?s[ .]*All[ -]?Sunday"),
    (7, "Portgas D. Ace", r"\bAce\b"),
    (8, "Shanks", r"\bShanks\b"),
    (9, "Dracule Mihawk", r"\bMihawk\b"),
    (10, "Crocodile", r"\bCrocodile\b|Mr\.? ?0\b"),
    (11, "Donquixote Rosinante (Corazon)", r"\bRosinante\b|\bCorazon\b"),
    (12, "Boa Hancock", r"\bHancock\b"),
    (13, "Tony Tony Chopper", r"\bChopper\b"),
    (14, "Sabo", r"\bSabo\b"),
    (15, "Uta", r"\bUta\b"),
    (16, "Carrot", r"\bCarrot\b"),
    (17, "Rocks D. Xebec", r"\bXebec\b|\bRocks\b"),
    (18, "Yamato", r"\bYamato\b"),
    (19, "Usopp", r"\bUsopp\b|\bSogeking\b|\bUso-?Hachi\b"),
    (20, "Loki", r"\bLoki\b"),
    (21, "Charlotte Cracker", r"\bCracker\b"),
    (22, "Donquixote Doflamingo", r"\bDoflamingo\b"),
    (23, "Eustass Kid", r"\bKid\b"),
    (24, "Perona", r"\bPerona\b"),
    (25, "Buggy", r"\bBuggy\b"),
    (26, "Marco", r"\bMarco\b"),
    (27, "Brook", r"\bBrooke?\b"),
    (28, "Nefertari Vivi", r"\bVivi\b|M(?:is)?s[ .]*Wednesday"),
    (29, "Franky", r"\bFrank(?:y|ie)\b"),
    (30, "Jinbe", r"\bJi[nm]bei?\b"),
    (31, "Charlotte Katakuri", r"\bKatakuri\b"),
    (32, "Bartholomew Kuma", r"\bKuma\b"),
    (33, "Smoker", r"\bSmoker\b"),
    (34, "Bentham (Mr. 2)", r"\bBentham\b|Mr\.? ?2\b|Bon ?(?:Clay|Kure)"),
    (35, "Rob Lucci", r"\bLucci\b"),
    (36, "Edward Newgate", r"\bNewgate\b|\bWhitebeard\b"),
    (37, "Koby", r"\b[KC]oby\b"),
    (38, "Kaku", r"\bKaku\b"),
    (39, "Cavendish", r"\bCavendish\b"),
    (40, "Monkey D. Garp", r"\bGarp\b"),
    (41, "Kuzan", r"\bKuzan\b|\bAokiji\b"),
    (42, "Izo", r"\bIzo\b"),
    (43, "Benn Beckman", r"\bBeckman\b"),
    (44, "Silvers Rayleigh", r"\bRayleigh\b"),
    (45, "Going Merry", r"\bGoing Merry\b|\bMerry Go\b"),
    (46, "Jewelry Bonney", r"\bBonney\b"),
    (47, "Alber (King)", r"\bAlber\b|^King\b"),
    (48, "Borsalino", r"\bBorsalino\b|\bKizaru\b"),
    (49, "Enel", r"\bEne(?:l|ru)\b"),
    (50, "Vegapunk Lilith", r"\bLilith\b"),
    (51, "Charlotte Perospero", r"\bPerospero\b"),
    (52, "Killer", r"\bKiller\b|\bKamazo\b"),
    (53, "Imu", r"\bImu\b"),
    (54, "Sakazuki", r"\bSakazuki\b|\bAkainu\b"),
    (55, "Kuro", r"\bKuro\b"),
    (56, "Bartolomeo", r"\bBartolomeo\b"),
    (57, "Namule", r"\bNamule\b"),
    (58, "Gol D. Roger", r"\bRoger\b"),
    (59, "Joyboy", r"\bJoy ?Boy\b"),
    (60, "Marshall D. Teach", r"\bTeach\b|\bBlackbeard\b"),
    (61, "Saint Gunko", r"\bGunko\b"),
    (62, "Bepo", r"\bBepo\b"),
    (63, "Charlotte Linlin", r"\bLinlin\b|\bBig Mom\b"),
    (64, "Charlotte Pudding", r"\bPudding\b"),
    (65, "Spandam", r"\bSpandam\b"),
    (66, "Kaido", r"\bKaido\b"),
    (67, "Gecko Moria", r"\bMoria\b"),
    (68, "Marianne", r"\bMarianne\b|Goldenweek"),
    (69, "Monkey D. Dragon", r"\bDragon\b"),
    (70, "Shirahoshi", r"\bShirahoshi\b"),
    (71, "St. Shamrock Figarland", r"\bShamrock\b|\bFigarland\b"),
    (72, "Basil Hawkins", r"\bHawkins\b"),
    (73, "Tashigi", r"\bTashigi\b"),
    (74, "Paulie", r"\bPaulie\b"),
    (75, "Ulti", r"\bUlti\b"),
    (76, "Helmeppo", r"\bHelmeppo\b"),
    (77, "X. Drake", r"\bDrake\b"),
    (78, "Koala", r"\bKoala\b"),
    (79, "Penguin", r"\bPenguin\b"),
    (80, "Monet", r"\bMonet\b"),
    (81, "Kung-Fu Dugong", r"Kung.?Fu Dugong"),
    (82, "Vinsmoke Reiju", r"\bReiju\b"),
    (83, "Kikunojo", r"\bKikunojo\b|\bO-?kiku\b"),
    (84, "Kawamatsu", r"\bKawamatsu\b"),
    (85, "Kozuki Oden", r"\bOden\b"),
    (86, "Pell", r"\bPell\b"),
    (87, "Hina", r"\bHina\b"),
    (88, "Caesar Clown", r"\bCaesar\b"),
    (89, "Iceburg", r"\bIceburg\b"),
    (90, "Thousand Sunny", r"\bThousand Sunny\b"),
    (91, "Karoo", r"\bKaroo\b"),
    (92, "Shushu", r"\bShu ?shu\b"),
    (93, "Hongo", r"\bHongo\b"),
    (94, "Rebecca", r"\bRebecca\b"),
    (95, "Issho", r"\bIssho\b|\bFujitora\b"),
    (96, "Shachi", r"\bShachi\b"),
    (97, "Marguerite", r"\bMarguerite\b"),
    (98, "Gaimon", r"\bGaimon\b"),
    (99, "Stussy", r"(?<!Buckingham )\bStussy\b"),
    (100, "Emporio Ivankov", r"\bIvankov\b"),
]
# sửa theo id thẻ: tên SNKRDUNK để trống hoặc dùng bí danh chung của nhiều người
NAME_FIX = {"676015": "Lilith"}   # SNKRDUNK không ghi tên (リリス OP07-111)
RANK_FIX = {"891287": 14}         # Lucy OP15-002 là Sabo (Quân cách mạng)
_RX = [(r, n, re.compile(p, re.I)) for r, n, p in WT100]
# phần tên nhân vật = trước độ hiếm (L, C, UC, R, SR, SEC, P, SP...), trước mã thẻ "[" và trước ":"/"("
_CUT = re.compile(r"\s(?:L|C|UC|R|SR|SEC|P|SP|SPC|TR)(?:-[A-Z]+)?(?=\s|\(|\[|$)|\s*\[|\s*\(|\s:|:\s")


def character_part(name):
    m = _CUT.search(name)
    return (name[:m.start()] if m else name).strip()


def rank(name):
    """(hạng, tên nhân vật) cao nhất khớp trong phần tên nhân vật, hoặc (None, None)."""
    part = character_part(name).replace(".", ". ")
    best = (None, None)
    for r, n, rx in _RX:
        if rx.search(part) and (best[0] is None or r < best[0]):
            best = (r, n)
    return best


def attach(cards):
    hit = 0
    names = {r: n for r, n, _ in WT100}
    for c in cards:
        if c.get("g") == "Pokemon":  # bảng xếp hạng chỉ có nhân vật One Piece
            c["wt"] = c["wtn"] = None
            continue
        fix = NAME_FIX.get(str(c["id"]))
        if fix and fix not in c["n"]:
            c["n"] = f"{fix} {c['n'].strip()}"
        r, n = rank(c["n"])
        if str(c["id"]) in RANK_FIX:
            r = RANK_FIX[str(c["id"])]
            n = names[r]
        c["wt"], c["wtn"] = r, n
        hit += r is not None
    print(f"WT100: {hit}/{len(cards)} thẻ có nhân vật trong top 100")
    return cards
