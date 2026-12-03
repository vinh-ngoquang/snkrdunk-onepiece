# Quy tắc ghép dữ liệu

Tài liệu này ghi lại mọi quy tắc và các trường hợp sửa tay, để lần cập nhật sau chạy đúng.

## 0. Lịch cập nhật
- **Giá** (Cardrush A, SNKR A, SNKR PSA10): GitHub Actions chạy mỗi ngày lúc 7:00 giờ Việt Nam (mất khoảng 35 phút; giờ chạy của GitHub có thể trễ).
- **PSA Pop**: tác vụ định kỳ lúc 7:00 sáng Chủ nhật, chạy `scripts/psa_refresh.js` trong trình duyệt tích hợp của Claude desktop trên máy người dùng (đã đăng nhập PSA), gộp bằng `scripts/psa_merge.py`, rồi đẩy lên repo. Cần máy tính bật và Claude desktop mở.

## 1. Chạy tự động mỗi ngày (GitHub Actions, `scripts/scrape.py`)

### SNKRDUNK
- Chỉ giữ bản tiếng Nhật: bỏ tên có `[EN] [CN] [CHN] [FR] [ZH] [KR]`, "Asia ver.", "for Asia", "English/China/Chinese Version".
- Phân nhóm: tên có `SPC` thì là SPC. Tên có `Manga Alt Art` hoặc `Comic Parallel` thì là Manga. Promo gồm tên có `Promotional Card`/`[P-###]`, hoặc thẻ thuộc bộ không phải booster/deck thường.
- Giá từ IP Mỹ bị cộng thêm $10 (giá sàn từ $17 trở lên), script tự trừ lại.
- Giá A > giá PSA 10 thì để trống ô A.

### Cardrush (`scripts/cardrush.py`)
- Rank A = sản phẩm không có tiền tố 〔…〕 (không tính 状態A-/B/C hay bản đã giám định), không phải bản nước ngoài, và đúng mã thẻ.
- Ghép bằng so ảnh (dHash): khoảng cách ≤ 80, và thẻ khớp nhất phải gần hơn thẻ khác ảnh tiếp theo ít nhất 25. Không chắc thì để trống.
- **Nền vàng / nền bạc:** tên SNKRDUNK có "Gold" thì chỉ ghép với sản phẩm có 金, có "Silver" thì chỉ ghép với 銀. Thẻ không có Gold/Silver thì không ghép với sản phẩm 金背景/銀背景.
- **Anime 25th Collection:** chỉ ghép với sản phẩm Cardrush có chữ アニメ (bản 金文字/アニメイラスト), không ghép với bản thường.
- **Ghép tay:** `data/cardrush_overrides.json` = `{SNKRDUNK id: Cardrush product id}`. Giá trị rỗng `""` nghĩa là ép để trống. Giá và tồn kho vẫn lấy mới mỗi ngày, chỉ cố định sản phẩm được ghép.
- **Dùng chung giá:** với SPC/Manga, các thẻ cùng tên và cùng mã (chỉ khác bộ phát hành, ví dụ OP06 và PRB01) dùng chung giá Cardrush nếu cả nhóm chỉ ghép được một sản phẩm. Không áp dụng cho Promo.

### PSA Pop
- Mỗi ngày chỉ **đọc** `data/psa_pop.json` (SNKRDUNK id → số PSA10, tổng số, bộ · loại, link PSA). File này không tự cập nhật, vì PSA bắt đăng nhập.
- Mọi ghép Pop đã kiểm tra (kể cả các trường hợp sửa tay bên dưới) đều nằm sẵn trong file này, nên vẫn còn sau mỗi lần cập nhật.
- Thẻ SNKRDUNK **mới** xuất hiện sau ngày lấy Pop sẽ chưa có Pop cho tới lần lấy Pop tiếp theo.
- Mỗi thẻ đã ghép có `spec` = `[[headingID, SpecID], …]` (mã thẻ của PSA). Để lấy số Pop mới: đăng nhập psacard.com, chạy `scripts/psa_refresh.js` trong trình duyệt, rồi lưu `window.__psaPopNew` thành `data/psa_pop.json`. Không cần ghép lại.

## 2. Quy tắc ghép PSA Pop (dùng khi lấy lại Pop)

Chỉ dùng các bộ "One Piece Japanese …". Bỏ các bộ English, Simplified Chinese, French, Korean và các loại (variety) có đuôi "-Asia".

1. **Khớp chính:** số thẻ (PSA chỉ ghi phần số, ví dụ "119") + tên nhân vật + loại art + tên bộ.
2. **SPC/Manga in lại ở bộ mới:** khớp theo số thẻ + tên + loại art, không cần tên bộ.
   - SPC ↔ Special / Wanted / Haki Special Alternate Art. Riêng thẻ 3rd Anniversary ↔ "3rd Anniversary-Gold/Silver", và Gold phải khớp Gold, Silver phải khớp Silver.
   - Manga / Comic Parallel ↔ "Manga Alternate Art".
   - Thẻ bộ Premium Booster chỉ khớp với bộ PRB01/PRB02. Thẻ các bộ khác không khớp với PRB.
   - Tên SPC không có chữ "Anniversary" thì không khớp với loại "1st Anniversary".
3. **Flagship Battle:** Victory / Winner / Champion's Prize / 1st place ↔ "Official Event Top Prize". Best/Top 4·8·16, Top Ranking ↔ "Official Event Prize".
4. **Tên sự kiện Promo khác nhau:**
   - Meetup Souvenir / Exchange Meeting Souvenirs ↔ Meetup Event Participation
   - Seven-Eleven Collaboration ↔ 7-Eleven Campaign
   - Standard Battle Trophy ↔ Standard Battle Winner
   - Championship Set Privilege/Benefits ↔ Championship Set … Purchase Bonus
   - ONE PIECE Card Game Encore Pack ↔ Film Red: Encore Pack
   - Pirate Flag Foil ↔ Jolly Roger Foil. Full Art (PRB01) ↔ Holofoil
   - Serial Numbered … Prize (Nhật) ↔ Official Event Serialized Top Prize-Japan
   - Sikyo/Saikyo JUMP ↔ Saikyo Jump. V JUMP ↔ V Jump. Hai tạp chí này không được ghép lẫn nhau.
5. **1st / 2nd / 3rd Anniversary Set:** PSA tách cùng một thẻ thành 2 trang theo năm in, nên cộng cả hai.
6. **Tên viết khác:** Eneru = Enel, Eustace = Eustass, Trafalger = Trafalgar, Onami = O-Nami, **Calgara = Kalgara**, Kouzuki = Kozuki.
7. Không chắc thì để trống. Không gán Pop của một thẻ khác chỉ vì trùng phần số (ví dụ OP05-119 và OP09-119).

## 3. Các trường hợp đã sửa tay

| Thẻ | Quyết định | Lưu ở |
|---|---|---|
| Zoro Manga OP06-118 (OP06 & PRB01) | dùng chung Cardrush 2485 | cardrush_overrides.json |
| Luffy / Teach / Shanks / Buggy 3rd Anniversary Gold & Silver | Cardrush 7539/7540, 8325/8326, 9490/9491, 10633/10634 | cardrush_overrides.json |
| Calgara L-SPC EB02 | Cardrush 7148 (アニメイラスト). Pop = "Kalgara" EB02 Special | cardrush_overrides.json, psa_pop.json |
| Luffy ST01-001 Serial (Flagship Victory) | Pop nằm trong bộ Starter Deck ST01 · Official Event Serialized Top Prize | psa_pop.json |
| Queen ST04-005 Flagship | Pop Promos · Official Event Prize (PSA chỉ có một trang) | psa_pop.json |
| Reiju SPC EB03-031 | Pop EB03, không phải EB05 (Heroines Vol.2) | psa_pop.json |
| Luffy ST30-012 Extra Grand Battle | bỏ Pop đã ghép nhầm sang ST01-012 | psa_pop.json |
| Koby / Nami P PRB01 bản thường | bỏ Pop Holofoil (thuộc về bản Full Art) | psa_pop.json |
| Luffy / Zoro / Kid / Law Manga PRB01 | để trống: PSA chưa có trang cho bản này | — |
