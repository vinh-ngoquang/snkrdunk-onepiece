"""Cách có được từng thẻ, suy từ nguồn phát hành SNKRDUNK ghi trong tên thẻ.

how(tên, nhóm) -> (loại, mô tả). Chỉ ghi giá / ngày / nơi bán khi đã tra được nguồn (xem RULES.md, "Cách có được từng thẻ");
còn lại chỉ nói đúng những gì tên nguồn cho biết.
"""
import re

PCC = [  # Premium Card Collection và bộ tương tự: (regex, mô tả)
    (r"25th Anniversary", "Bộ 10 thẻ Premium Card Collection 25th Anniversary, bán lần đầu tại sự kiện Meet the ONE PIECE (07/2022). Giá gốc ¥2,200."),
    (r"FILM RED", "Bộ 12 thẻ Premium Card Collection FILM RED, bán lần đầu tại các điểm thi Championship 2023. Giá gốc ¥2,640."),
    (r"Girls Edition", "Bộ 6 thẻ Girls Edition, đăng ký qua tạp chí Jump GIGA 2023 Spring (05/2023). Phí ¥980, chưa gồm tiền tạp chí."),
    (r"- Uta -", "Bộ 6 thẻ Uta, bán tại Mugiwara Store, Jump Shop và Premium Bandai (10/2023). Giá gốc ¥1,980."),
    (r"Live Action Edition-", "Bộ 9 thẻ Live Action Edition, đặt trước trên Premium Bandai. Giá gốc ¥2,640."),
    (r"Fest 23-24 Edition", "Bộ 12 thẻ, bán lần đầu tại sự kiện BANDAI CARD GAMES Fest 23-24. Giá gốc ¥2,640."),
    (r"Best Selection vol\.1", "Bộ 12 thẻ Best Selection vol.1, bán lần đầu tại các điểm thi Championship 2023. Giá gốc ¥2,640."),
    (r"Best Selection vol\.2", "Bộ 12 thẻ Best Selection vol.2, bán tại các điểm thi Championship 2024. Giá gốc ¥2,640."),
    (r"Best Selection vol\.3", "Bộ 12 thẻ Best Selection vol.3, bán tại các điểm thi Championship 2024 đợt 2. Giá gốc ¥2,640."),
    (r"Best Selection vol\.4", "Bộ 12 thẻ Best Selection vol.4, bán tại các điểm thi Championship 25-26 Season 1, sau đó mở đặt trên Premium Bandai (01/2026). Giá gốc ¥2,640."),
    (r"Best Selection vol\.5", "Bộ 12 thẻ Best Selection vol.5, bán tại các điểm thi Championship 25-26 Season 2. Giá gốc ¥2,640."),
    (r"Best Selection vol\.6", "Bộ 12 thẻ Best Selection vol.6, bán tại các điểm thi Championship 26-27 Season 1. Giá gốc ¥2,640."),
    (r"Best Selection vol\.7", "Bộ 12 thẻ Best Selection vol.7, bán tại các điểm thi Championship 26-27 Season 2. Giá gốc ¥2,640."),
    (r"6 assort vol\.1", "Bộ 6 thẻ, bán tại BANDAI CARD GAMES Fest 25-26, sau đó mở đặt trên Premium Bandai. Giá gốc ¥1,650."),
    (r"6 assort vol\.2", "Bộ 6 thẻ, bán tại BANDAI CARD GAMES Fest 26-27. Giá gốc ¥1,650."),
    (r"Leader Collection", "Bộ 6 thẻ Leader, bán tại BANDAI CARD GAMES Fest 24-25, sau đó mở đặt trên Premium Bandai. Giá gốc ¥1,500."),
    (r"ONE PIECE DAY'24", "Bộ 2 thẻ, bán trước tại sự kiện ONE PIECE DAY'24. Giá gốc ¥990."),
    (r"ONE PIECE DAY'25", "Bộ 2 thẻ, bán trước tại sự kiện ONE PIECE DAY'25. Giá gốc ¥990."),
    (r"ONE PIECE DAY'26", "Bộ 2 thẻ, bán bằng hình thức quay số trên Premium Bandai (08-09/2026). Giá gốc ¥990."),
    (r"Flame-Flame Fruit Coliseum Edition", "Bộ 3 thẻ, bán tại sự kiện Flame-Flame Fruit Coliseum (10/2026). Giá gốc ¥660."),
    (r"Kumamoto", "Bộ 10 thẻ Kumamoto Special, bán tại Kumamoto: giải Flagship Battle Special, rồi quay số ở cửa hàng chính thức (2026). Giá gốc ¥2,200."),
    (r"29th Edition", "Bộ kỷ niệm 29 năm, nhận đặt trên Premium Bandai cho khách ngoài Nhật (từ 07/2026)."),
]
CAMP = [  # khuyến mãi mua hàng, hợp tác
    (r"Let's Get Started", "Quà khuyến mãi", "Mua đủ ¥2,000 sản phẩm One Piece Card tại cửa hàng ở Nhật (từ 18/01/2025) thì nhận 1 pack, mỗi pack 1 thẻ ngẫu nhiên."),
    (r"3th ! ONE PIECE", "Quà khuyến mãi", "Mua đủ ¥2,000 sản phẩm One Piece Card tại cửa hàng ở Nhật (từ 23/08/2025) thì nhận 1 pack."),
    (r"4th ! ONE PIECE", "Quà khuyến mãi", "Mua đủ ¥2,000 sản phẩm One Piece Card tại cửa hàng ở Nhật (từ 22/08/2026) thì nhận 1 pack, mỗi pack 1 thẻ ngẫu nhiên."),
    (r"Promotion Card Set 2025", "Quà khuyến mãi", "Mua đủ ¥1,500 booster One Piece Card tại cửa hàng ở Nhật (từ 17/10/2025) thì nhận 1 bộ."),
    (r"ROUND1", "Quà khuyến mãi", "Mua món trong thực đơn hợp tác tại khu giải trí ROUND1 ở Nhật (từ 18/07/2026), mỗi món nhận 1 thẻ."),
    (r"Promotional Card \"Seven-Eleven", "Quà khuyến mãi", "Mua 2 món chiên hoặc xúc xích theo chương trình tại Seven-Eleven Nhật (từ 16/08/2024) thì nhận 1 thẻ."),
    (r"Seven-Eleven", "Quà khuyến mãi", "Quà trong chương trình hợp tác với Seven-Eleven ở Nhật."),
    (r"Luffy Get Campaign", "Quay số", "Quay số tặng 1,000 người, dành cho người đã dự ít nhất 3 giải hoặc sự kiện chính thức (2024). Thẻ có số serial."),
    (r"Nami Get Campaign", "Quay số", "Tặng qua chương trình \"Nami Get Campaign\". Thẻ có số serial."),
    (r"Netflix", "Quà khuyến mãi", "Tặng khách mua hàng tại cửa hàng One Piece Card chính thức."),
    (r"Mos Burger", "Quà khuyến mãi", "Có trong túi may mắn Mos Burger hợp tác với One Piece Card."),
    (r"Ichibansho", "Quà khuyến mãi", "Quà khi mua sản phẩm Ichibansho ONE PIECE CARD GAME."),
    (r"ODYSSEY", "Kèm sản phẩm", "Quà mua sớm game ONE PIECE ODYSSEY bản Deluxe (bản đĩa)."),
]
_MAG = re.compile(r"JUMP|magazine|CHOPPER|Gakuen", re.I)


def _q(s):
    m = re.search(r"[\"“「](.+?)[\"”」]\s*\)?\s*$", s) or re.search(r"\((.+?)\)\s*$", s)
    return (m.group(1) if m else s).strip(" ()\"")


def _place(t):
    """Điều kiện nhận theo hạng, đọc từ hậu tố tên thẻ và tên nguồn."""
    r = [(r"1st Prize|Champion's Prize", "dành cho nhà vô địch"), (r"2nd Prize|Runner-Up", "dành cho á quân"), (r"3rd Prize", "dành cho hạng 3"),
         (r"Best 32", "dành cho top 32"), (r"Best 16", "dành cho top 16"), (r"(?:Best|Top) 8", "dành cho top 8"),
         (r"Top Ranking|Top Prize|Top-?\s?(?:Tier|Placement)", "dành cho nhóm thứ hạng cao"),
         (r"Winner|Victory|Championship Commemorative", "dành cho người thắng giải"),
         (r"Participa|Participant|Attendee|Visitor", "tặng người tham dự")]
    for rx, v in r:
        if re.search(rx, t, re.I):
            return v
    m = re.search(r"(?:Best|Top) (\d+)", t, re.I)
    return f"dành cho top {m.group(1)}" if m else ""


def how(n, g=""):
    m = re.match(r"^(.*?)\[[A-Z0-9-]+\]\s*(.*)$", n)
    head, s = (m.group(1), m.group(2)) if m else (n, n)
    if not m:  # thẻ DON!! không có mã: nguồn là cụm ngoặc cuối
        k = max(n.rfind("(Promotional"), n.rfind("(Premium Card"), n.rfind("(ONE PIECE Card Game"), n.rfind('("'))
        head, s = (n[:k], n[k:]) if k > 0 else (n, n)
    s = s.replace("’", "'").strip()
    t, pl = _q(s), _place(head + " " + s)
    I = re.I

    def ev(name, extra=""):
        return f"Phần thưởng {name}{', ' + pl if pl else ''}.{extra}"

    if re.search(r"Storage Box Set", s, I):
        return "Mua theo bộ", f"Có trong bộ \"{t}\"."
    if re.search(r"(Booster|Extra Booster|Premium Booster)\b", s) and not re.search(r"Promotional", s):
        k = "bản Super Parallel, rất hiếm" if "Super Parallel" in head else "bản Manga, rất hiếm" if g == "Manga" else "bản SP, hiếm" if re.search(r"-SP", head) else "bản Parallel của thẻ Event" if g == "Event Manga" else "bản Parallel" if re.search(r"-P\b", head) else ""
        ti = re.sub(r"^\(?(Extra |Premium )?Booster( Pack)?\s*", "", t).strip(' "').replace("500 Yeas", "500 Years")
        return "Mở booster", f"Rút ngẫu nhiên khi mở booster \"{ti}\"" + (f". Đây là {k}." if k else ".")
    for rx, ty, d in CAMP:
        if re.search(rx, s, I):
            return ty, d
    if re.search(r"Premium Card Collection|BASE SHOP|Admirable|Special Goods Set", s, I) and not re.search(r"Playmat", s, I):
        if re.search(r"BASE SHOP", s, I):
            return "Mua theo bộ", f"Bộ 6 thẻ {t.replace('Limited Card Collection', '').strip()}, bán tại cửa hàng ONE PIECE BASE SHOP. Giá gốc ¥1,650."
        for rx, d in PCC:
            if re.search(rx, s, I):
                return "Mua theo bộ", d
        return "Mua theo bộ", f"Có trong bộ \"{t}\"."
    if re.search(r"FILM RED|Encore Pack", s, I):
        w = "Encore Pack" if "Encore" in s else "Finale Set" if "Finale" in s else "Tutorial Deck"
        return "Quà xem phim", f"Quà tặng khán giả xem phim ONE PIECE FILM RED tại rạp ở Nhật (từ 08/2022), đợt {w}."
    if re.search(r"COMPLETE GUIDE", s, I):
        return "Kèm sách", f"Tặng kèm sách \"{t}\"."
    if re.search(r"OWAZABAKO", s, I):
        return "Kèm sách", "Có trong bộ sách hướng dẫn và DVD \"Monsters: 103 Mercies Dragon Damnation\"."
    if re.search(r"Three Brothers", s, I):
        return "Đăng ký qua tạp chí", "Mua tạp chí Saikyo Jump (số ra 04/07/2024), dùng mã trong tạp chí để đăng ký nhận."
    if _MAG.search(s):
        ti = re.sub(r"Sikyo", "Saikyo", t)
        if re.search(r"applicant|LECAFIG|Recafig", s, I):
            fig = " Thẻ đi cùng mô hình LECAFIG, phí khoảng ¥3,300." if re.search(r"LECAFIG|Recafig", s, I) else ""
            ti = re.sub(r"\s*(Service for |Supplement for )?All Applicants?.*$|\s*All applicants.*$", "", ti, flags=I).strip(" :")
            return "Đăng ký qua tạp chí", f"Mua tạp chí {ti} rồi đăng ký trong thời hạn, ai đăng ký cũng nhận được{'' if fig else ' (thường mất phí)'}.{fig}"
        ti = re.sub(r"\s*(special )?(issue )?(Freebie|Supplement|Appendix)\b", "", ti, flags=I).strip()
        return "Kèm tạp chí", f"Tặng kèm tạp chí {ti}."
    if re.search(r"ANNIVERSARY SET", s, I):
        if re.search(r"^\(?1st", t, I):
            return "Mua theo bộ", "Có trong bộ kỷ niệm 1st ANNIVERSARY SET, bán bằng hình thức quay số trên Premium Bandai."
        return "Mua theo bộ", f"Có trong bộ kỷ niệm \"{t}\"."
    if re.search(r"Playmat|Card Case|SOUND LOADER|Binder", s, I):
        return "Kèm sản phẩm", f"Tặng kèm khi mua \"{t}\"."
    if re.search(r"Start(er)? Deck", s, I):
        return "Mua theo bộ", f"Có trong bộ bài dựng sẵn Start Deck \"{t}\"."
    if re.search(r"Judge", s, I):
        return "Dành cho trọng tài", "Phát cho trọng tài chính thức của One Piece Card Game."
    if re.search(r"Standard Battle Pack", s, I):
        v = re.search(r"Vol\.\d+", s)
        return "Dự giải cửa hàng", f"Dự giải Standard Battle tại cửa hàng ở Nhật, mỗi người nhận 1 pack ({v.group(0) if v else ''}), trong đó có 1 thẻ ngẫu nhiên."
    if re.search(r"Standard Battle", s, I):
        if re.search(r"Trophy|Winner|Victory|Championship Commemorative", head + s, I):
            return "Thắng giải cửa hàng", "Dành cho người vô địch giải Standard Battle tại cửa hàng ở Nhật. Nhiều nơi bốc thăm tặng thêm 1 người dự giải."
        return "Dự giải cửa hàng", ev("tại giải Standard Battle ở cửa hàng tại Nhật")
    if re.search(r"Flagship Battle", s, I):
        return "Thắng giải cửa hàng", (ev("giải Flagship Battle tại cửa hàng ở Nhật") if pl else "Phần thưởng giải Flagship Battle tại cửa hàng ở Nhật, dành cho người vô địch hoặc nhóm thứ hạng cao.")
    if re.search(r"8 Pack Battle", s, I):
        return "Dự giải cửa hàng", ev("giải 8 Pack Battle", " Giải này mua 8 booster tại chỗ, dựng bài rồi thi đấu.")
    if re.search(r"Promotion Pack EX", s, I):
        return "Dự giải lớn", "Phát tại giải Championship ở Nhật, cho người đạt đủ số trận thắng hoặc thi đấu hết vòng loại."
    if re.search(r"Championship|Champion Ship|Area Finals", s, I) and not re.search(r"Fruit", s):
        if re.search(r"Set (Privilege|Benefits)", s, I):
            return "Kèm sản phẩm", "Quà khi mua Championship Set 2022 tại điểm thi Championship 2022."
        return "Dự giải lớn", ev("tại giải " + re.sub(r"\s*(Commemorative Item|Participation.*|Souvenirs?|\d\w\w Prize|Prize|Best \d+|Tournament Top-Tier)\b.*$", "", t, flags=I).strip())
    if re.search(r"Theme Promotion Pack", s, I):
        return "Dự sự kiện", "Quà cho người chơi đấu giao hữu tại One Piece Card Game Festa 2025, mỗi pack 1 thẻ ngẫu nhiên."
    if re.search(r"Promotion Card Set 2026 Vol\.2", s, I):
        return "Dự sự kiện", "Phát tại các sự kiện phụ của Flame-Flame Fruit Coliseum và một số sự kiện khác ở Nhật (từ 10/2026)."
    if re.search(r"Promotion Card Set 2026", s, I):
        return "Dự sự kiện", "Quà cho người dự buổi giao lưu One Piece Card ở Nhật (từ 04/2026) và một số giải chính thức."
    if re.search(r"Promotion Card Set [123]", s, I):
        return "Dự sự kiện", "Phần thưởng khi thắng 3 trận đấu giao hữu (Matching Battle) tại sự kiện chính thức ở Nhật."
    if re.search(r"Promotion Pack", s, I):
        return "Dự sự kiện", f"Quà tham dự buổi giao lưu, giải Flagship Battle hoặc Championship ở Nhật ({t})."
    if re.search(r"Meet-?up|Exchange (Meeting|Event)", s, I):
        return "Dự sự kiện", "Quà cho người dự buổi giao lưu One Piece Card (交流会) ở Nhật."
    if re.search(r"DAY'?2\d|Day23", s, I):
        y = re.search(r"2\d", s)
        return "Dự sự kiện", f"Quà cho khách đến sự kiện ONE PIECE DAY'{y.group(0)}."
    if re.search(r"EMOTION", s):
        return "Dự sự kiện", "Quà cho khách xem triển lãm ONE PIECE EMOTION ở Shinjuku (08/2024)."
    if re.search(r"Release Event", s, I):
        return "Dự sự kiện", "Quà cho người dự sự kiện ra mắt booster \"THE TIME OF BATTLE\" (OP-16)."
    if re.search(r"Fest|Festa|Coliseum|Grand Battle|Crew Battle|Treasure Cup|Learn to Play|Release Event|POP ?UP", s, I):
        return "Dự sự kiện", ev(f"hoặc quà tại sự kiện {t}")
    return "Thẻ khuyến mãi", "SNKRDUNK chỉ ghi là thẻ khuyến mãi, chưa rõ đợt phát." if t in ("New Text", "Promotional Card") else f"Phát trong đợt \"{t}\"."


def attach(cards):
    """Gắn c['hw'] = chỉ số vào bảng HOW (mỗi mô tả lưu một lần)."""
    tab, idx = [], {}
    for c in cards:
        h = how(c["n"], c["g"])
        if h not in idx:
            idx[h] = len(tab)
            tab.append(h)
        c["hw"] = idx[h]
    return tab
