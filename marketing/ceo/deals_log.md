# Nhật ký săn món có lời (deal_scan)

### 01/12
- Bản đầu: so giá rẻ nhất 価格.com với giá kai cao nhất (món có mã máy, ≥3 tiệm, ≥15.000円; bỏ iPhone/thẻ). Top 60 (máy ảnh đắt): 0 món lời. Đang chạy quét đủ.
- Quét đủ 23:39: kiểm 147 món (có mã máy + tìm thấy trên 価格.com), 4 món mua < kai: Tamron 25-200 G2 +19.200 (27%), Insta360 X5 +10.001 (23%), WH-1000XM4 +8.986 (24%), Tamron 150-500 +9.318 (8%). Gần hoà: PS5 Pro 7000B01 +5.000 (dưới ngưỡng 5%), Nikkor Z 28-75 +2.420.
- Bài học: chênh >20% đáng ngờ — cần kiểm đúng ngàm (Sony E / Nikon Z), hàng mới hay cũ, kai có điều kiện (tem bảo hành, mua trong n tháng). Việc tiếp: lọc theo ngàm cho ống kính; đánh dấu deal >20% "cần kiểm".

### 02/12
- **Sửa trước khi quét:** 2/4 deal hôm qua là SAI MÁY — Tamron 25-200 (A075) bị so với trang 価格.com 28-200 (A071) vì mã "28-200MM" quá chung; Insta360 X5 so với X4 (mã "INSTA360"). Đã thêm: bỏ mã chỉ là tiêu cự/tên hãng, mã trong tên tiệm (A075, X5, 25-200MM) phải có trong tiêu đề 価格.com, cờ ⚠️ khi chênh >20%. Kiểm tra quá chặt với PS5 (tiêu đề ghi プレイステーション5) và FZ55RD2A → đã nới.
- **Kết quả (11:04):** kiểm 123 món, **1 deal**: WH-1000XM4 mua 36.814円 (携帯空間) → kai 45.800 = +8.986 (24%, ⚠️ trang 価格.com là màu ミッドナイトブルー (LM) — tiệm kai có thể chỉ giá đó cho màu đen). Telegram đã gửi.
- Gần hoà vốn: PS5 Pro 7000B01 228k vs 233k (+5.000, dưới 5%), WH-ULT900N −3, Technics AZ100 −203, Switch 2 JP −980.
- **Bài học:** giá mới trên 価格.com hầu như không thấp hơn giá kai đa số món (thị trường hiệu quả); deal thật hiếm và thường là màu/biến thể lạ hoặc lỗi ghép. Nguồn khác cần thêm: giá sale 楽天/Yahoo (cần API ID của user), Amazon タイムセール (bị chặn script). Ngưỡng giữ nguyên.

### 03/12
- **Kết quả (11:02):** kiểm 123 món, **1 deal** (giống 02/12): WH-1000XM4 36.814円 (携帯空間) → kai 45.800 = +8.986 (24%, ⚠️). Trang 価格.com là bản màu ミッドナイトブルー (LM) riêng — giá kai tiệm có thể chỉ cho màu đen → coi là "cần hỏi tiệm", chưa phải deal chắc.
- Bộ lọc mới chạy đúng: chỉ còn 1 món bị loại (CFI-ZCP1J30 → trang DualSense Edge, đúng là khác máy); PS5 không còn bị loại nhầm.
- Gần hoà vốn: Xbox Series S +1.015, PS5 Slim CFI-2200B01 +700 (dưới ngưỡng), WH-ULT900N 0, Switch 2 JP −980, Switch 2 Zelda −1.300.
- WebSearch "定価超え 新品 買取 12月" không ra món cụ thể có nguồn 48h.
- **Bài học:** 2 ngày liền chỉ 1 deal và cùng 1 món → nguồn 価格.com đã cạn; cần nguồn giá sale theo giờ (楽天/Yahoo API cần ID của user, hoặc ニンテンドー/ソニー store khi có đợt bán). Lần sau: nếu tiêu đề 価格.com có màu (LM/[色]) mà tên tiệm kai không ghi màu → thêm cờ "khác màu?".

## 04/12 — Bài học: báo nhầm 楽天ブックス
- Bot báo "có thể đặt" 5 box Pokémon nhưng trạng thái là 販売期間外 (không mua được). Nguyên nhân: logic "không thấy chữ xấu = mua được". User: "Chán ghê, bot CEO vụng về quá".
- Sửa: chỉ báo khi có tín hiệu TÍCH CỰC rõ (かごに入れる/在庫あり/予約受付中); gamenv bỏ tin phủ định. Quy tắc: alert mua hàng phải dựa trên whitelist, không dựa trên blacklist.

### 04/12
- **Kết quả (11:02):** kiểm 123 món, **1 deal** (ngày thứ 3 liên tiếp cùng món): WH-1000XM4 36.355円 (測定の森, 在庫あり) → kai 45.800 (ゲストモバイル) = +9.445 (26%). Trang 価格.com vẫn là màu ミッドナイトブルー (LM) → "hỏi tiệm", chưa chắc.
- Gần hoà vốn: PS5 Slim CFI-2200B01 +1.100, WH-ULT900N +168, ATH-TWX9MK2 −539, Switch 2 JP −700, WF-1000XM6 −982.
- WebSearch "定価以上 買取 12月" không ra món cụ thể có nguồn 48h (box デュエマ DM26-RP3 còn dưới giá gốc — price-base).
- **Cải tiến code:** (1) cờ màu: tiêu đề 価格.com có [màu] mà tên tiệm kai không ghi → Telegram ghi "⚠️ màu X — hỏi tiệm"; (2) không gửi lại Telegram deal y hệt lần trước (cùng link, giá không rẻ hơn) để bớt tin lặp.
- **Bài học:** 価格.com đã cạn deal; cần nguồn sale theo giờ (楽天/Yahoo API — chờ ID user).

### 05/12
- **Kết quả (11:02):** kiểm 123 món, **2 deal**: (1) **Xbox Series X Digital EP2-00708** 109.980円 (Amazon.co.jp, 在庫あり) → kai 116.700 (ルデヤ; 1丁目 116.500, 森森 116.300) = **+6.720 (6,1%)** — món mới, 5 tiệm kai có giá, màu duy nhất (ロボット ホワイト) nên cờ màu là báo thừa; (2) WH-1000XM4 36.077円 (携帯空間) → kai 45.800 = +9.723 — ngày thứ 4, vẫn màu ミッドナイトブルー (hỏi tiệm).
- Gần hoà vốn: WH-ULT900N +200, PS5 Slim CFI-2200B01 +1, ATH-TWX9MK2 −539, Switch 2 JP −700.
- WebSearch "定価超え 新品 12月" không ra món cụ thể có nguồn 48h (price-base Switch 2 JP 44–52,5k, khớp kai 54,5k).
- **Sửa code:** deal_scan đọc nhầm người bán = "無料" khi dòng 最安 có điểm thưởng ("1,100 円相当") → bỏ qua phần điểm; kiểm thử Xbox → Amazon.co.jp / 在庫あり.
- **Bài học:** máy game (Xbox) bắt đầu có chênh khi Amazon giảm giá; lần sau cờ màu nên bỏ qua khi [..] chỉ là dung lượng + màu duy nhất. Vẫn cần nguồn sale theo giờ (楽天/Yahoo API — chờ ID user).

### 06/12
- **Kết quả (11:02):** kiểm 122 món, quét ra 2 deal nhưng **cả 2 là giả** do 1 tiệm trả cao vượt hẳn: Xbox Series S RRS-00015 kai 89.600 chỉ ở 森森 (4 tiệm khác ≤80.600 — 森森 ghép giá bản 1TB) vs 価格.com 85.000; **WH-1000XM4 kai 45.800 chỉ 1 tiệm, tiệm thứ 2 30.000** → deal "4 ngày liền" 02–05/12 thực ra không có lời. Web hôm nay: không hiện deal nào.
- Gần hoà vốn: WH-ULT900N +200, ATH-TWX9MK2 −539, Switch 2 JP −700, XF16-55mm −1.000.
- WebSearch "定価以上 買取 新品 12月" chỉ ra price-base (giá cũ 8–10/2026), không có món cụ thể 48h.
- **Sửa code:** candidates(): giá tiệm cao nhất > 1,08 × tiệm thứ 2 → dùng giá tiệm thứ 2 (kiểm thử: RRS-00015 → 80.600, WH-1000XM4 → 30.000).
- **Bài học:** deal chỉ dựa trên 1 tiệm là rủi ro; luôn nhìn tiệm thứ 2 trước khi đăng lên web.

### 07/12
- **Kết quả (11:02):** kiểm 123 món, **0 deal** → web không hiện mục mua rẻ hôm nay. Lưu ý: 森森 timeout từ GitHub lượt 10:07 (giá 森森 còn của 06/12 22:38).
- Gần hoà vốn: ATH-TWX9MK2 −539, PS5 Slim CFI-2200B01 −770, Switch 2 ゼルダ40周年 −800, XF16-55mm −1.000, RX100M7 −2.999.
- **Sửa code:** bộ lọc "không phải hàng mới" bỏ nhầm 6 món vì câu quảng cáo chung của らいぶshop 「箱傷等の訳アリ商品も格安販売中！」 → xoá câu kiểu "…商品も…販売中" trước khi lọc; hàng ghi 箱潰れ thật vẫn bị lọc. Kiểm lại 3 món bị loại nhầm: đều lỗ (WH-ULT900N 18.483 vs kai 18.000; CFI-2200B02S 61.992 vs 53.100; CFIJ-18001 37.868 vs 34.600) → không có deal bị bỏ sót.
- WebSearch "買取 価格 逆転 新品" / "定価 以上 買取 12月" không ra món cụ thể có nguồn 48h.
- **Bài học:** câu mô tả tiệm trên 価格.com hay là quảng cáo chung — lọc theo tình trạng phải phân biệt "món này" với "tiệm cũng bán…".

### 08/12
- **Kết quả (11:02):** kiểm 124 món, **0 deal** (ngày thứ 2 liền) → web không hiện mục mua rẻ hôm nay. 9 tiệm đều có giá hôm nay (森森 hết timeout).
- Gần hoà vốn: ATH-TWX9MK2 −539, Switch 2 ゼルダ40周年 −800, PS5 Slim CFI-2200B01 −997, XF16-55mm −1.000; máy ảnh Sony body lỗ 6–20k.
- PS5 Pro (CFI-7100B01, kai 241.500) đã được quét: 価格.com rẻ nhất không thấp hơn kai quá 3% → không vào danh sách gần hoà vốn.
- WebSearch "定価 以上 買取 新品 12月" chỉ ra trang ước tính price-base / aucfan cũ, không có món cụ thể 48h.
- **Bài học:** sau khi lọc tiệm trả vượt (06/12) và lọc hàng không mới (07/12), hàng mới bán trên 価格.com gần như không còn chênh với giá kai → cơ hội thật nằm ở đợt bốc thăm/giá gốc (lịch săn hàng), không ở 価格.com.

### 09/12
- Kiểm 124 món, **1 món**: PS5 デジタル 30周年 [CFI-2000B30], 価格.com 108.468円 (電子問屋Kaago店, 在庫あり) → 1丁目 thu 120.000 = **+11.532 (10,6%)**. Các tiệm khác: ルデヤ 112.500, 森森 111.000, パンダ 106.000, tức là chỉ 1丁目 có lời rõ (tiệm Osaka).
- Sửa lỗi: món bị ẩn khỏi web vì "[1TB]" trên 価格.com bị coi là màu khác → bộ lọc màu bỏ qua dung lượng (\d+GB/TB). Đã đưa món lên bản tin hôm nay.
- Gần hoà vốn: ATH-TWX9MK2 −539, PS5 Slim CFI-2200B01 −880, Switch 2 Zelda 40周年 −900, XF16-55 −1.000.
- WebSearch "定価以上 買取 12月": không có món cụ thể có nguồn 48h.
- Bài học: nhóm PS5 bản giới hạn (30周年) có lúc giá bán lẻ thấp hơn giá kai, nhưng chênh chỉ nằm ở 1 tiệm; nên hỏi 1丁目 trước khi mua.

### 10/12
- Kiểm 124 món, **0 món**. Gần hoà vốn: PS5 Slim CFI-2200B01 +301 (価格.com 53.999 → kai 54.300, quá ít để tính), ATH-TWX9MK2 −539, Switch 2 Zelda 40周年 −900, WF-1000XM6 −972, Switch 2 国内専用 −1.296.
- PS5 30周年 デジタル (deal hôm qua +11.532) đã biến mất: người bán 108.468円 không còn, 価格.com giờ thấp nhất 403.312円. Trang K0001654607 là **「特別セット」**, có thể là bộ khác với món tiệm kai thu → deal hôm qua có thể là 1 tin rao lẻ hoặc khác bộ. Giá kai hôm nay 120.000 ở 3 tiệm (1丁目, 森森, パンダ).
- WebSearch "定価以上 買取": không có món cụ thể có nguồn 48h.
- Bài học: với bản giới hạn (30周年…), trang 価格.com có thể gộp "特別セット" và giá dao động rất mạnh → chênh lớn chỉ kéo dài 1 ngày; trên bản tin cần nhắc "kiểm tra đúng bộ trước khi mua".

### 11/12
- Kiểm 125 món, **0 món**. Gần hoà vốn: PS5 Slim CFI-2200B01 +500 (価格.com 54.000 → kai 54.500, quá ít sau phí đi lại), ATH-TWX9MK2 −539, WF-1000XM6 −998, PS5 デジタル ダブルパック CFIJ-10032 −1.000, Switch 2 Zelda 40周年 −1.000, Switch 2 国内専用 −1.100.
- Bộ lọc vẫn chặn đúng: DualSense Edge 30周年 không bị ghép với máy PS5; RF70-200 / Z6III bị bỏ vì tiệm rẻ nhất là hàng outlet.
- WebSearch "定価以上 買取 12月": không có món cụ thể có nguồn 48h.
- Bài học: 3 ngày liền nhóm PS5/Switch 2 nằm sát hoà vốn (±1.000円) → giá bán lẻ và giá kai đã cân bằng; deal thật chỉ xuất hiện ở bản giới hạn hoặc tin rao lẻ, nên chỉ cần quét 1 lần/ngày như hiện tại.

### 12/12
- Kiểm 125 món, **0 món** (đã 3/4 ngày gần nhất không có món nào) → web không hiện mục mua rẻ hôm nay. Gần hoà vốn: PS5 Slim CFI-2200B01 +200 (価格.com 55.000 → kai 55.200), Xbox Series S 512GB −300, ATH-TWX9MK2 −439, Switch 2 国内専用 −758, WF-1000XM6 −1.000, Switch 2 Zelda 40周年 −1.200, PS5 デジタル ダブルパック −1.550.
- Bộ lọc chặn đúng: DualSense Edge 30周年 không bị ghép với máy PS5; RF70-200 / FZ55 bị bỏ vì tiệm rẻ nhất là hàng outlet/cũ.
- WebSearch "定価以上 買取 新品 12月": chỉ có trang ước tính price-base, không có món cụ thể có nguồn trong 48h.
- Bài học: PS5 Slim nằm sát hoà vốn 4 ngày liền (+200 đến +500), giá kai Slim nhích từ 54.300 lên 55.200 nhưng giá bán lẻ cũng tăng theo; cơ hội thật vẫn chỉ đến từ bốc thăm hoặc giá gốc.

### 13/12
- Kiểm 125 món, **0 món** đạt ngưỡng (4/5 ngày gần nhất không có) → web không hiện mục mua rẻ. Gần hoà vốn: Xbox Series S 512GB +400 (dưới ngưỡng), PS5 Slim CFI-2200B01 −100 (hôm qua +200), ATH-TWX9MK2 −439, Switch 2 国内専用 −600, WF-1000XM6 −1.000, Switch 2 Zelda 40周年 −1.100.
- Bộ lọc chặn đúng: DualSense Edge 30周年 không ghép với máy PS5; RF70-200 bỏ vì tiệm rẻ nhất là outlet.
- WebSearch "買取 価格 逆転 新品 今日": không có món cụ thể có nguồn 48h.
- Bài học: Xbox Series S chuyển từ −300 lên +400 trong 1 ngày (kai nhích), PS5 Slim quay lại âm → biên quanh 0 dao động ±500 hằng ngày, không đủ trừ phí đi lại/thời gian. Đề xuất (chờ user): giảm quét xuống cách ngày.

### 14/12
- Kiểm 125 món, **0 món** đạt ngưỡng (5/6 ngày gần nhất không có) → web không hiện mục mua rẻ. Gần hoà vốn giữ nguyên như 13/12: Xbox Series S 512GB +400 (dưới ngưỡng), PS5 Slim CFI-2200B01 −100, ATH-TWX9MK2 −439, Switch 2 国内専用 −980 (hôm qua −600), WF-1000XM6 −1.000, Switch 2 Zelda 40周年 −1.100.
- Bộ lọc chặn đúng: DualSense Edge 30周年 không ghép với máy PS5; RF70-200 bỏ vì tiệm rẻ nhất là outlet.
- WebSearch "定価 以上 買取 12月 新品 逆転": chỉ có trang ước tính chung (price-base, hikakaku), không có món cụ thể có nguồn 48h.
- Bài học: danh sách gần hoà vốn gần như không đổi 2 ngày → thị trường đứng; quét hằng ngày ít thêm thông tin. Vẫn đề xuất (chờ user) quét cách ngày.

### 15/12
- Kiểm 125 món, **0 món** đạt ngưỡng (6/7 ngày gần nhất không có) → web không hiện mục mua rẻ. Gần hoà vốn: Xbox Series S 512GB +600 (14/12 +400, dưới ngưỡng), Switch 2 国内専用 −377 (14/12 −980, kai/giá bán xích lại), ATH-TWX9MK2 −439, PS5 Ghost of Yotei ゴールド −550 (mới vào danh sách), Switch 2 Zelda 40周年 −1.299.
- Bộ lọc chặn đúng: DualSense Edge 30周年 (CFI-ZCP1J30) không ghép với máy PS5.
- WebSearch "定価以上 買取 新品 12月": chỉ có bảng ước tính chung (price-base), không có món cụ thể có nguồn 48h.
- Bài học: Switch 2 国内専用 chênh thu hẹp còn −377 — nếu kai lên thêm ~1.000円 có thể thành món lời đầu tiên của tuần; vẫn không đủ trừ phí đi lại. Vẫn đề xuất (chờ user) quét cách ngày.

### 16/12
- Kiểm 126 món (価格.com 最安 vs giá kai cao nhất), **0 món mua < kai**; web không có mục 💰 hôm nay (deals: []).
- Gần hoà vốn: PS5 Slim 日本語専用 CFI-2200B01 55.000 → kai 56.100 (+1.100, quá mỏng sau phí ship/thời gian); Xbox Series S 512GB +500 (15/12: +600); Switch 2 国内 −1.388 (15/12: −377, kai giảm); ゼルダ40周年 Switch 2 −1.490; PS5 CFI-2000A01 −3.000.
- Mới so 15/12: PS5 Slim 日本語専用 vào nhóm gần hoà vốn (+1.100). Bộ lọc vẫn loại đúng DualSense Edge 30周年 (tên tiệm có "PS5").
- WebSearch ("買取 価格 逆転 新品 今日", "定価 以上 買取 12月"): không có món cụ thể có nguồn 48h.
- Bài học: nhóm game là nơi duy nhất còn sát/vượt giá kai; mức lời ≤1.100円 không đáng đưa lên web — giữ ngưỡng hiện tại.

### 17/12
- Kiểm 126 món (価格.com 最安 vs giá kai cao nhất), **0 món mua < kai**; web không có mục 💰 hôm nay (deals: []).
- Gần hoà vốn: PS5 Slim 日本語専用 CFI-2200B01 55.000 → kai 56.800 (**+1.800**, 16/12: +1.100 — kai tăng 700); Xbox Series S 512GB +800 (16/12: +500); ATH-TWX9MK2 −539; Switch 2 ゼルダ40周年 −1.474; α7R V −3.448; PS5 Ghost of Yotei −3.700.
- Ra khỏi nhóm gần: Switch 2 国内 (16/12 −1.388). Bộ lọc vẫn loại đúng DualSense Edge 30周年 và RF70-200 hàng outlet.
- WebSearch ("買取 価格 逆転 新品 今日", "定価 以上 買取 12月"): không có món cụ thể có nguồn 48h.
- Bài học: PS5 Slim 日本語専用 tăng 2 ngày liền (+1.100 → +1.800) nhưng vẫn mỏng sau ship; nếu vượt +3.000 thì mới đáng hiện trên web.
