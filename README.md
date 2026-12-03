# SNKRDUNK One Piece – Rank A vs PSA 10

Trang so sánh **giá thấp nhất đang bán** của hạng **Rank A** và **PSA 10** cho thẻ One Piece **bản tiếng Nhật** trên [SNKRDUNK](https://snkrdunk.com/en/), gồm 3 nhóm:

| Nhóm | Cách lấy |
|---|---|
| SPC | tên có "SPC" |
| Manga | `(Manga Alt Art)` + `(Comic Parallel)` |
| Promo | mọi thẻ không thuộc booster/deck thường: "Promotional Card", quà giải đấu (Flagship Battle souvenir, Prize…), tạp chí Jump, Premium Card Collection, thẻ mã P-xxx… |

- Giá SNKRDUNK EN trả về USD, được quy đổi sang yên theo tỷ giá USD/JPY lấy lúc chạy (open.er-api.com).
- Thẻ có giá A cao hơn PSA 10 thì giá A được để trống.
- **Cardrush A**: giá bán Rank A trên [cardrush-op.jp](https://www.cardrush-op.jp/) (bỏ 〔状態A-〕/〔状態B〕/bản giám định/bản nước ngoài), ghép theo mã thẻ + so khớp ảnh (perceptual hash). Không đủ chắc chắn thì để trống.
- GitHub Actions chạy mỗi ngày lúc 06:13 giờ Việt Nam (`.github/workflows/update.yml`), có thể bấm **Run workflow** để chạy tay.
- Mỗi lần chạy lưu một bản dữ liệu vào `data/YYYY-MM-DD.json` để theo dõi giá theo thời gian.

Chạy thử trên máy: `pip install requests && python scripts/scrape.py` rồi mở `site/index.html`.
- **PSA Pop**: số PSA 10 / tổng số thẻ đã chấm và tỷ lệ PSA 10, lấy từ PSA Population Report (cần đăng nhập nên lấy thủ công qua trình duyệt, lưu ở `data/psa_pop.json`, ngày lấy ghi trong file). Ghép theo số thẻ + tên nhân vật + tên bộ/variety; không chắc chắn thì để trống.
