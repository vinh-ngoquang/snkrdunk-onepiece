# Quy tắc ghép dữ liệu

Tài liệu này ghi lại mọi quy tắc và các trường hợp sửa tay, để lần cập nhật sau chạy đúng.

## 0. Lịch cập nhật
- **Giá** (Cardrush A, SNKR A, SNKR PSA10): mỗi sáng, có số mới khoảng 7:15. Ba lớp: (1) lịch GitHub Actions 6:37; (2) tác vụ hẹn giờ của Claude lúc 6:41 kiểm tra, nếu sáng nay GitHub chưa chạy hoặc chạy lỗi thì tự bấm chạy (workflow_dispatch) và báo người dùng; (3) lịch GitHub dự phòng 8:23. Lịch của GitHub hay trễ hàng giờ hoặc bị bỏ (04/12/2026: lịch 6:37 không chạy, lịch 8:23 trễ tới 20:34), nên mọi lần chạy theo lịch đều tự bỏ qua nếu từ 06:00 sáng nay (giờ VN) đã có commit dữ liệu mới. Bấm chạy tay thì luôn chạy.
- **Thứ tự các lần chạy:** mọi lần chạy (cập nhật giá, dựng lại trang sau khi đổi Pop/sửa giao diện) xếp hàng chung, mỗi lúc chỉ một lần. Bước đầu tiên của mỗi lần luôn lấy bản main mới nhất (không dùng bản lúc bấm chạy), để lần dựng lại trang chạy sau không ghi đè trang bằng dữ liệu ngày hôm trước (lỗi 06/12/2026).
- **Kiểm tra dữ liệu đầy đủ (scripts/check_data.py):** sau khi lấy giá, so bản lưu hôm nay với hôm trước: số thẻ ≥97%, số thẻ có giá SNKR A / SNKR PSA10 / Cardrush A ≥85%, có số đã bán 7 ngày ≥90%, tỷ giá USD/JPY trong khoảng 100–250. Không đạt thì lượt chạy báo lỗi, KHÔNG lưu và KHÔNG đăng trang (trang giữ số hôm trước); tác vụ bảo đảm của Claude (06:41) thấy lỗi sẽ bấm chạy lại và nhắn người dùng.
- **Không để thẻ biến mất giữa chừng:** tìm kiếm SNKRDUNK trả kết quả không ổn định (khoảng 30 thẻ Promo lúc có lúc không). Mỗi lượt chạy giữ lại mọi thẻ của bản lưu hôm trước mà hôm nay tìm kiếm không trả về, rồi lấy giá trực tiếp theo mã, nên lịch sử từng thẻ không bị đứt ngày.
- **Giao dịch đã bán (data/trades.json) giữ toàn bộ,** không xoá sau 30 ngày nữa (từ 08/12/2026), để có lịch sử giá bán thật dài hạn.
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
- **Nền vàng / nền bạc:** chỉ xét cụm "Gold Background" / "Silver Background" (không bắt nhầm tên nhân vật "Silvers Rayleigh" hay "Gold Text"). Gold Background chỉ ghép với sản phẩm có 金, Silver Background chỉ ghép với 銀. Thẻ không có cụm này thì không ghép với sản phẩm 金背景/銀背景.
- **Anime 25th Collection (chỉ thẻ SPC):** chỉ ghép với sản phẩm Cardrush có chữ アニメ (bản 金文字/アニメイラスト), không ghép với bản thường.
- **Ảnh hết hàng:** ảnh thu nhỏ của sản phẩm hết hàng bị đóng dấu "SOLD OUT" làm so ảnh trượt. Script giải mã link ảnh (đoạn hex) để lấy ảnh gốc không có dấu (`/data/cardrush-op/product/…`).
- **Lọc theo chữ trước khi so ảnh (`narrow()`):**
  - Manga / Comic Parallel → chỉ sản phẩm 漫画背景. Red Comic Parallel → レッドパラレル, bản thường thì loại レッド. Có cả bản 左下ロゴ無 và ロゴ有 → bộ Premium Booster lấy ロゴ有 (bản in lại PRB01), bộ gốc lấy ロゴ無.
  - Super Parallel: Pirate Crew → 海賊団背景, Knights of God → 神の騎士団背景.
  - SPC → chỉ bản 【SP】/…/SP】 hoặc アニメ (和柄, タロット柄, 白黒/赤背景, 金/銀背景…), loại 手配書 và 漫画背景. SPC Wanted → 手配書.
  - Thẻ giải Championship (SNKRDUNK ghi "Championship"/"Champion Ship") → sản phẩm có (CS…), đúng mùa: "26-27" → CS26-27, "2024" → CS2024, "2025" → CS25-… Không khớp mùa thì để trống.
  - Khi lọc chữ đã đủ chắc (Manga, Super Parallel, SPC, Wanted, Championship có mùa giải) và chỉ còn **đúng 1** sản phẩm → ghép luôn, không cần ảnh khớp (ảnh SNKRDUNK và Cardrush thường chụp khác nhau). Còn nhiều hơn 1 thì so ảnh để chọn.
  - Đã bóc / chưa bóc: SNKRDUNK ghi "Unopened" → 未開封. Ghi rõ "Opened" → không bao giờ lấy 未開封. Không ghi gì → ưu tiên bản đã bóc, chỉ lấy 未開封 khi Cardrush không có bản nào khác.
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
7. **Event Manga** (nhóm thẻ Event tranh manga, tên SNKRDUNK là "R-P [mã]"): khớp số thẻ + tên thẻ Event + loại art **"Alternate Art"** (hoặc "Manga Alternate Art" nếu PSA ghi vậy) trong đúng bộ Booster của mã (OP14-118 ↔ bộ OP14, số 118, ví dụ nhãn PSA "YOU'LL FRIGHTEN ME... ALTERNATE ART"). Thẻ Premium Booster "The Best vol.2" (OP09-020/057/078/096) ↔ bộ PRB02. Tên Event trên PSA có thể dịch khác SNKRDUNK (vd "I'm scared..." ↔ "You'll Frighten Me..."), nên dựa vào số thẻ + bộ + loại art, rồi đối chiếu tên. Một số thẻ thường (không Parallel) cùng số không có chữ Alternate Art — không được lấy.
8. Không chắc thì để trống. Không gán Pop của một thẻ khác chỉ vì trùng phần số (ví dụ OP05-119 và OP09-119).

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
| Hancock OP14-112 / Crocodile Top Prize CS26-27 | trước trống do ảnh SOLD OUT; nay ghép bản CS26-27 đã bóc | quy tắc trong cardrush.py |
| Ace OP13-119 Red Comic Parallel | trước ghép nhầm bản Manga thường; nay レッドパラレル | quy tắc trong cardrush.py |
| Mihawk / Benn Beckman / Luffy / Nami / Robin ":Opened" | trước ghép nhầm bản 未開封; nay chỉ lấy bản đã bóc hoặc để trống | quy tắc trong cardrush.py |
| Event Manga (17 thẻ, 06/12/2026) | ghép PSA loại Alternate Art cùng số trong bộ Booster/PRB02. Tên PSA khác: OP12-037 Asura ↔ "Demon Aura Nine-Sword Style Asura Blades Drawn Dead Man's Game", OP15-077 Jamboule ↔ "Lightning Dragon", OP11-080 Gear 2 ↔ "Gear Two", OP09-078 ↔ "Gum-Gum Giant", OP09-096 ↔ "My ERA...Begins!!". OP18-096 "I'll Make the Call": ban đầu PSA chưa có dòng Alternate Art, đã ghép 20/12/2026 (OP18, SpecID 18242096) | psa_pop.json |

## 4. Hạng nhân vật yêu thích (WT100)

- Nguồn: bình chọn chính thức ONE PIECE WORLD TOP 100 lần 2, kết quả công bố 23/08/2026 (1,567 nhân vật), đã đối chiếu lại đủ 100 hạng ngày 22/12/2026. Danh sách 100 hạng và cách nhận tên nằm trong `scripts/wt100.py`.
- Chỉ đọc phần tên nhân vật của thẻ (trước độ hiếm, mã thẻ, dấu ":" hoặc "("), không đọc tên sự kiện. Thẻ nhiều nhân vật (vd "Ace & Sabo & Luffy") lấy hạng cao nhất.
- Tên viết khác: Jimbei/Jimbe = Jinbe, Brooke = Brook, Ms. Wednesday = Vivi, Ms. All Sunday = Robin, Sogeking = Usopp, Eneru = Enel, King = Alber, Coby = Koby, Luffy Taro = Luffy, Ms. All-Sunday = Robin, Uso-Hachi = Usopp, Okiku = Kikunojo, Kamazo = Killer. Lucy OP15-002 = Sabo (theo id). Miss Buckingham Stussy là người khác, không tính là Stussy. O-Nami không tính là Nami.
- Dash: nhãn "♥ #hạng" trên ảnh, ô lọc "Nhân vật" (Top 10/30/100), sắp xếp "Hạng yêu thích nhân vật". history.csv có thêm 2 cột "Nhân vật (WT100)", "Hạng yêu thích (WT100)".
- Khi có bình chọn mới, chỉ cần sửa danh sách trong `scripts/wt100.py`.

## 5. Số giao dịch đã bán (SNKRDUNK bản Nhật)

- `scripts/snkr_trades.py`, chạy trong lần cập nhật hằng ngày (sau Cardrush).
- Trang thẻ bản Nhật `https://snkrdunk.com/apparels/{id}` (cùng mã với bản Anh) chứa `productCatalogId`, là mã dùng cho lịch sử giao dịch. Mã này được lưu ở `data/jp_catalog.json`, mỗi thẻ chỉ tải trang một lần.
- `/v3/products/{catalogId}/trading-history` luôn trả **20 giao dịch gần nhất** (không phân trang, không lọc theo thời gian được). Mỗi ngày gộp giao dịch mới vào `data/trades.json` (giữ 30 ngày), nên sau 14 ngày chạy liên tục số đếm đủ cho mọi thẻ bán dưới 20 giao dịch/ngày.
- Đếm mọi hạng (A, B, PSA10, PSA9...). Dash hiện "Đã bán 7 ngày" (7 ngày gần nhất), "tuần trước" (7 ngày trước đó) và ▲/▼ chênh lệch. Dấu "≥" = chưa đủ dữ liệu (thẻ bán nhiều hơn 20 giao dịch trong khoảng đó và chưa có đủ ngày tích luỹ), con số là ít nhất.
- history.csv thêm 2 cột "Giao dịch 7 ngày", "Giao dịch 7 ngày trước đó".
- Gọi từ GitHub Actions (máy chủ Mỹ) vẫn được, 3 luồng, nghỉ 0.4 giây mỗi lượt.

## 6. Nhóm Event Manga
- Là thẻ loại Event bản Parallel vẽ tranh manga (Cardrush ghi `(パラレル/漫画絵)【R/P】`, ví dụ わらわ こわい… OP14-118, 雷龍 OP15-077). Khác nhóm Manga (漫画背景).
- SNKRDUNK chỉ ghi "R-P [mã]" (Booster Pack…), không có chữ manga, nên không lọc theo tên được. Cách lọc (`event_manga_cards()` trong scrape.py), chạy mỗi ngày:
  1. Tìm Cardrush từ khoá 漫画絵, giữ sản phẩm có 漫画絵 + 【R/P】 và không có 漫画背景 → danh sách mã.
  2. Với mỗi mã, tìm SNKRDUNK sản phẩm bản Nhật có đúng `R-P [mã]` → nhóm "Event Manga" (ghi đè nhóm khác nếu trùng).
- Ghép giá Cardrush: chỉ xét sản phẩm 漫画絵 + 【R/P】, không 漫画背景.
- Lần đầu (05/12/2026): 18 thẻ, từ The Best vol.2 (OP09-020/057/078/096) và OP10 trở đi. Thêm vào dữ liệu ngày bằng workflow_dispatch `add_event_manga=true` (biến ADD_EVENT_MANGA=1), không tải lại thẻ cũ.

## 7. Lịch sử giá PSA10 trên thẻ
- Mỗi lần dựng trang tạo `site/psa_hist.json` từ mọi snapshot `data/20*.json`: giá PSA10 thấp nhất (¥, theo tỷ giá ngày đó) và số tin PSA10 theo ngày. Bắt đầu từ 03/12/2026 (ngày đầu có snapshot).
- Trang chỉ tải file này khi bấm nút "Lịch sử giá PSA10" trên thẻ. Biểu đồ 1 khung, 2 trục: giá PSA10 trục trái (đường liền), số tin trục phải (đường đứt); biên độ tối thiểu 8% giá / 6 tin để dao động nhỏ không bị phóng đại; không có bảng; chạm hoặc rê chuột vào biểu đồ để xem giá và số tin từng ngày.

## Bộ không theo dõi
- Thẻ **Manga** của Premium Booster "One Piece Card The Best" (PRB-01) bị loại khỏi bảng giá (yêu cầu 09/12/2026), hàm `excluded()` trong scripts/scrape.py. The Best vol.2 vẫn giữ.
- Thẻ của Premium Booster "One Piece Card The Best Storage Box Set" (vd. Boa Hancock SR-P ST17-004) xếp vào nhóm **Promo** (thêm 14/12/2026, PROMO_HINT + từ khóa tìm "Storage Box Set").

## Cách có được từng thẻ

- `scripts/how_to_get.py` suy từ nguồn phát hành ghi trong tên thẻ SNKRDUNK (phần trong ngoặc cuối tên), cộng hậu tố hạng (Champion's Prize, Best 16, Participation...). Hiện trong khung chi tiết, mục "Cách có thẻ này".
- Giá gốc, ngày và nơi bán chỉ ghi khi đã tra được nguồn (tra 22/12/2026): tierone-media-op.com (Premium Card Collection, Promotion Card Set, các đợt khuyến mãi, Standard / Flagship Battle), onehappy.co.jp (danh sách promo), p-bandai.jp, one-piece.com, snkrdunk.com. Nguồn không rõ thì chỉ ghi tên đợt phát.
- Có bộ mới: thêm một dòng vào `PCC` hoặc `CAMP`. Không thêm thì thẻ vẫn có mô tả chung theo tên bộ.
- Giá gốc: `PRICE` (booster OP01-03 ¥198, OP04-16 và EB01-04 ¥220, từ OP17 ¥240, The Best ¥550...). Không tra được thì để trống, không ước lượng.
- Độ khó 1-5 (`_level`): theo cách phát hành ban đầu, không xét giá hay số tin đang bán. 1 mua/tặng là có; 2 phải đăng ký, dự sự kiện hoặc ra ngẫu nhiên; 3 bộ giới hạn, quay số, thắng vài trận, bản Parallel; 4 bản SP, Flagship Battle, giải lớn; 5 bản Manga / Super Parallel, thứ hạng cao giải lớn. Tỷ lệ ra thẻ là ước tính của cửa hàng Nhật, Bandai không công bố.
- Thẻ quan tâm: danh sách id ở `op_watch` (máy) và trường `watch` trong `users/{uid}` (tài khoản). Mọi lần ghi `users/{uid}` phải dùng `{merge:true}` để bộ sưu tập và danh sách quan tâm không xoá nhau.
- Xu hướng giá PSA10 (`scripts/trend.py`, trường `tr`): giá hôm nay so với trung bình 14 ngày trước, công thức ghi ở đầu file. Kiểm chứng 29/12/2026 trên 3 mốc quá khứ, ngưỡng 5%: 158 tín hiệu tăng, 7 ngày sau 82% vẫn cao hơn trung bình cũ, 62% không quay đầu (mọi thẻ: 60%); 734 tín hiệu giảm, 93% và 82% (mọi thẻ: 86%). Báo sớm hơn cách so 7 ngày với 7 ngày khoảng 2.5-3 ngày (trung vị). Mẫu mới 27 ngày, nên thử lại khi có 2-3 tháng.
- Ngày ra mắt (`scripts/release.py`, trường `y`): đợt mới thì thêm một dòng vào `DATES`; tên có sẵn tháng/năm thì tự nhận. Nguồn và thứ tự ưu tiên ghi ở đầu file. Không chắc thì để trống.

## 7. Nhóm Pokemon (từ 02/01/2027)

- Lấy mọi thẻ lẻ Pokemon bản Nhật trên SNKRDUNK có độ hiếm (phần trước ngoặc vuông) là `MUR` hoặc `VMAX … SA` (`pokemon_ok` trong scrape.py). Thẻ mới tự thêm ở lần chạy sáng. Không lấy bản CN/IDN/CSV…, thẻ sự kiện "SAR Get Battle", Yu-Gi-Oh.
- Cardrush A: cardrush-pokemon.jp, tìm theo số thẻ rồi ghép đúng bộ (`attach_pokemon`), vì M1L và M1S cùng số 092/063.
- Đã bỏ `SAR` theo yêu cầu 02/01/2027, không thêm lại.
- PSA Pop: 25 thẻ đã ghép theo bộ + số thẻ, đã đối chiếu tên. Thẻ mới phải ghép tay vào `data/psa_pop.json` (dòng "Mega Ultra Rare"; bộ S để trống loại; không lấy "Missing Texture").
- Bộ mới: thêm ngày vào `PKM` trong release.py và giá gốc vào `PKM` trong how_to_get.py (mã bộ viết thường).
- Thêm nhanh không tải lại thẻ cũ: chạy workflow với `add_pokemon`.
