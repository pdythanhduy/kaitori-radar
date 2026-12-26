# Lịch chạy khi Facebook TẠM DỪNG (user 18/11/2026)

User nói: "chỉ mỗi facebook là dừng thôi, còn lại hoạt động phân tích cải thiện web chạy mỗi ngày mỗi giờ".
Đang bật (prompt gốc trong crons.json, chạy theo cron cùng tên):
- 23 8 * * *     radar thị trường
- 33 13 * * *    radar Hồng Kông
- 13 9 * * 1,4   cập nhật Chuyển mạng 1円
- 47 8 * * *     CEO Kaizen hằng ngày (08:47 JST, mục tiêu 1.000 người/ngày, đọc playbook mới nhất; +bước 5 A8 từ 26/12, ID 43a52daa)
- 47 11,17 * * * săn trend (BỎ bước 2 đọc nhóm FB bằng Chrome)
- 52 9-22 * * *  kiểm tra + cải thiện web mỗi giờ (mới)
Không bật: bình luận, đăng nhóm, bài nhóm lớn, tin hot, Pokémon, trang cá nhân, canh Chrome.
Gia hạn: một lượt chạy một lần 24/11 tạo lại đúng danh sách này.
Facebook: KHÔNG mở Chrome/Facebook cho tới khi user nói tài khoản đã mở lại.

## Cập nhật 24/11/2026
- Thêm (user 22/11): 17 12 * * * PS5 Pro trên X (chỉ đọc); FB khởi động "Thảo Diệp" CHỈ Chrome Browser 1 — 23 10 xin vào nhóm, 7 11,14,17,20,22 bình luận (fb_warmup.md). Lịch FB cũ (Thành Duy) vẫn TẮT.
- 24/11: lịch lặp của CronCreate hết hạn sau 30 ngày (không phải 7) → giữ nguyên các lịch đang chạy, không xoá/tạo lại. Lượt gia hạn kế tiếp: 30/11 7:41 (đối chiếu CronList, tạo lại lịch nào thiếu).

## Cập nhật 25/11/2026 23:22
- Lịch kiểm tra mỗi giờ (d1b7be05, 52 9-22) hết hạn sau lượt 23:22 25/11: lịch lặp hết hạn sau 7 ngày (không phải 30 như ghi 24/11). Chưa tạo lại — chờ user. Các lịch khác tạo cùng đợt có thể cũng sắp hết.
- 26/11 08:23: radar thị trường (dd52e337, 23 8) cũng hết hạn sau lượt này. Chưa tạo lại — chờ user.
- 26/11 11:47: săn trend (434031cf, 47 11,17) hết hạn sau lượt này. Chưa tạo lại — chờ user.
- 26/11 13:33: radar Hồng Kông (e5c70d0a, 33 13) hết hạn sau lượt này. Chưa tạo lại — chờ user.

## Gia hạn 30/11/2026 07:41
- CronList trước khi gia hạn: còn PS5 Pro X (97484d51), FB xin vào nhóm (a90af724), FB bình luận (e45c9325), lịch săn hàng 抽選 (da5f55c6). Mất 6 lịch web (hết hạn 25–26/11).
- Đã tạo lại: radar thị trường a11c1b02 (23 8) · radar HK c43fdf06 (33 13) · Chuyển mạng 1円 4e8d4bba (13 9 T2,T5) · CEO 1724cfd2 (47 8, không phần FB) · săn trend 6223e1b0 (47 11,17, không mở nhóm FB) · kiểm tra web mỗi giờ 587c19a4 (52 9-22).
- Lịch FB cũ Thành Duy vẫn TẮT. Lượt gia hạn kế: 7db1f662 → 06/12 7:41.
- Prompt lịch kiểm tra mỗi giờ (không có trong crons.json): "[Kiểm tra + cải thiện web mỗi giờ] 1) git pull; sức khoẻ: index.json updated ≤1h, gh run list update-prices OK, mỗi tiệm có giá hôm nay, /vi/ = 200; hỏng → sửa nếu an toàn + Telegram ⚠️ Web (1 lần/vấn đề/ngày). 2) events_report.py hôm nay: từ khoá tìm không ra → thêm tiếng lóng app.js (nq) hoặc ghi journal. 3) Tối đa 1 việc nhỏ an toàn, kiểm thử, commit+push. 4) Ghi 1 dòng hourly.txt; chỉ báo khi lỗi/đã sửa. Không mở Chrome/Facebook."

## 01/12 — user DỪNG bình luận FB ("dừng comment đi vì bị chửi")
- Đã xoá: FB bình luận Thảo Diệp (e45c9325) và FB xin vào nhóm (a90af724). KHÔNG tạo lại khi gia hạn 06/12 (7db1f662). Không mở Facebook trong bất kỳ lịch nào cho tới khi user bảo.

## 01/12 23:15 — bot báo hàng (user yêu cầu, user tự mua)
- radar/stock_watch.py --loop (nền, mỗi 3 phút): 価格.com PS5 Pro ≤160k, gamenv Yodobashi (chỉ tin Kansai), 楽天ブックス box Pokémon. Chỉ đọc, không lách chặn (Yodobashi/Bic/Joshin chặn → không đọc thẳng).
- cron e9f43d95 · 4,19,34,49 9-21 · X Osaka PS5 Pro (Chrome 5dba7d37, chỉ đọc) → Telegram. Seen: marketing/ceo/x_osaka_seen.txt.
- Khi gia hạn 06/12: tạo lại cron này + chạy lại stock_watch --loop.
- cron e966194d · 27 10 · CEO săn món có lời: radar/deal_scan.py --send → Telegram, log marketing/ceo/deals_log.md. Tạo lại khi gia hạn 06/12.

## Gia hạn 06/12/2026 07:41
- Xoá + tạo lại (10 lịch, đều tạo 22/11–01/12): radar thị trường e349422c (23 8) · radar HK cc7ff919 (33 13) · Chuyển mạng 1円 5a80581b (13 9 T2,T5) · CEO 6b7c1f2b (47 8) · săn trend 309617a7 (47 11,17) · kiểm tra web mỗi giờ c078592f (52 9-22) · PS5 Pro X 34a742f7 (17 12) · lịch săn hàng 抽選 2795abce (13 8) · X Osaka PS5 Pro 3334f735 (4,19,34,49 9-21) · CEO săn món có lời fc39aec3 (27 10).
- Prompt mới: các lịch đọc X dừng ngay nếu gặp trang xác minh x.com/account/access (X bắt xác minh chống bot từ 05/12 ~12:35; bot không vượt, chờ user tự xác minh). CEO/săn trend bỏ hẳn phần FB.
- KHÔNG tạo lại FB Thảo Diệp (bình luận/xin vào nhóm) — user dừng 01/12. Lịch FB cũ Thành Duy vẫn TẮT.
- stock_watch --loop vẫn chạy (log 07:39 06/12).
- Lượt gia hạn kế: 3110f8ea → 12/12 7:41.
- 06/12 09:40: X Osaka đổi từ 15 phút → 1 giờ/lần (19 10-21), ID 3334f735 (user yêu cầu, X bắt xác minh).
- 06/12 09:50: user "quét X không ra kết quả, dừng đi, tập trung cái hút view" → XOÁ X Osaka (3334f735) + PS5 Pro X daily (34a742f7). Lịch săn hàng 抽選 giữ (nuôi trang /guide/lich-san-hang/), X chỉ là nguồn phụ, chủ yếu WebSearch. Lần gia hạn 12/12: KHÔNG tạo lại 2 lịch X này.
- 06/12 10:20: user "gửi tele tôi không xem, đưa lên web hết" (báo cáo nội bộ vẫn Telegram). Dừng stock_watch (bu455exm1). Tin thị trường + HK + món mua rẻ hơn kai → radar/daily_notes.json → hiện trong bản tin /tin/<ngày>/ (+ deals ở /news/). Tạo lại: Radar thị trường f77abadb (23 8), Radar HK 92a03b48 (33 13, không Telegram), Săn món có lời 982912d9 (27 10, không --send). Lần gia hạn 12/12: dùng prompt mới, KHÔNG chạy lại stock_watch.
- 06/12: + Giày bán lại 0dac8276 (43 10 * * *): python -m radar.sneakers → /guide/giay-san-loi/ (VI, công khai). Tái tạo khi gia hạn 12/12.

## CEO Kaizen — mục tiêu 1.000 người/ngày
- Giữ lịch 08:47 JST và dùng prompt `[CEO hằng ngày` trong `crons.json` khi gia hạn. Lượt đang chạy đọc `playbook.md` mới nhất trước khi chọn việc để áp dụng ngay mục Kaizen.
- Facebook và hai lịch đọc X đã dừng vẫn tắt khi khôi phục. Lịch Kaizen dùng dữ liệu website, học từ nguồn chính thức và triển khai một cải tiến có số đo mỗi ngày khi có đủ căn cứ.

## Gia hạn 12/12/2026 07:41
- Xoá + tạo lại 10 lịch (prompt nguyên văn lượt chạy gần nhất; CEO dùng prompt "Kaizen tới 1.000" trong crons.json theo commit e58f7d6a của user): Chuyển mạng 1円 9b971079 (13 9 T2,T5) · CEO d845495b (47 8) · săn trend 41b72e32 (47 11,17) · kiểm tra web mỗi giờ 160bece7 (52 9-22) · lịch săn hàng 抽選 2f3e44fd (13 8) · radar thị trường 9686ef36 (23 8) · radar HK fa55cc60 (33 13, không Telegram) · săn món có lời afce0004 (27 10, không --send) · giày bán lại ca400cd3 (43 10) · nghiên cứu đồ cũ Linx 5d908578 (17 11 T2,T5, nội bộ).
- KHÔNG tạo lại: FB (Thảo Diệp/Thành Duy), 2 lịch X (X Osaka, PS5 Pro X), stock_watch (dừng 06/12).
- Lượt gia hạn kế: 5564d76d → 18/12 7:41.

## Cố vấn GPT 12/12
- 45ce8d07 (7 9 * * *) — báo số ngày hôm qua cho ChatGPT project Kaitoi, ghi journal, làm ≤1 việc an toàn
- a2eda5f3 (4 12 * * *) bản nháp X trưa; 8a5ef3a1 (19 20 * * *) bản nháp X tối so sánh tiệm — user tự đăng

### Gia hạn 19/12 08:45
- Máy/phiên ngủ từ ~17/12 21:00 tới 19/12 08:43 → các lượt 18/12 dồn lại chạy một lần; CI update-prices vẫn chạy bình thường (index 18/12 22:41).
- CronList: đủ 13 lịch lặp (MNP 9b971079, CEO d845495b, trend 41b72e32, hourly 160bece7, 抽選 2f3e44fd, radar 9686ef36, HK fa55cc60, deals afce0004, giày ca400cd3, Linx 5d908578, GPT 45ce8d07, X trưa a2eda5f3, X tối 8a5ef3a1) — còn sống, không tạo lại (CronCreate: lịch lặp hết hạn sau 30 ngày → ~11/01).
- Lượt gia hạn kế: fe5bf926 (25/12 07:41, một lần). Không tạo lại FB / X Osaka / PS5 Pro X / stock_watch.

### Giảm token 19/12 (user: "nên chạy ít lại để giảm token đi")
| Lịch | Trước | Sau | ID mới |
|---|---|---|---|
| Kiểm tra web | 52 9-22 (14/ngày) | 52 10,14,18,22 (4/ngày) | 625bba55 |
| Săn trend | 47 11,17 | 47 17 | 22e512d2 |
| Radar HK | hằng ngày 13:33 | T2/T5 | 1ebeff67 |
| Cố vấn GPT | hằng ngày 9:07 | T2/T5 | 2c95e691 |
| Săn món có lời | hằng ngày 10:27 | T2/T4/T6 (bỏ WebSearch) | 17470783 |
| Giày | hằng ngày 10:43 | T3/T6 | 27ab0453 |
| Bản nháp X trưa/tối | hằng ngày | TẠM DỪNG (chưa có tài khoản X) | — |
Giữ nguyên: radar thị trường 9686ef36, CEO d845495b, 抽選 2f3e44fd, MNP 9b971079 (T2/T5), Linx 5d908578 (T2/T5). Gia hạn kế: lượt một lần 25/12 07:41 (prompt mới, không tăng lại tần suất).
Ước tính: ~32 lượt/ngày → ~11 lượt/ngày.
- 19/12 (sau): user "Radar Hồng Kông bỏ đi … Săn món có lời, Giày bán lại, Bản nháp X trưa/tối bỏ luôn" → đã xoá 1ebeff67, 17470783, 27ab0453; X draft đã xoá trước đó. Còn 8 lịch: radar thị trường, CEO, 抽選, MNP T2/T5, Linx T2/T5, kiểm tra web 4/ngày, trend 17:47, GPT T2/T5 (~7 lượt/ngày). Gia hạn 25/12: 86d202b6 thay bằng lượt mới (không tạo lại lịch đã bỏ).

## Gia hạn 25/12/2026
- CronList: đủ 8 lịch (9686ef36, d845495b, 2f3e44fd, 9b971079, 5d908578, 625bba55, 22e512d2, 2c95e691) — không tạo lại lịch nào. Gia hạn một lần tiếp: ae84f3a6 (08/01 07:41).
- Lưu ý: lịch lặp tạo ~19/12 sẽ tự hết hạn ~18/01 → lượt 08/01 kiểm tra lại.
