# Playbook tăng trưởng & kiếm tiền (học từ các web lớn) — 05/11/2026

Cron "CEO hằng ngày" đọc file này trước khi chọn việc trong ngày.

## Kaizen mỗi ngày lúc 08:47 JST — mục tiêu 1.000 người/ngày

Ưu tiên phần này khi các ghi chú lịch sử bên dưới có đề xuất khác. Facebook và lịch đăng/bình luận vẫn dừng. Duy trì lịch đọc và cải thiện website.

1. **Đo hôm qua và xu hướng 7 ngày JST.** Dùng `python marketing/daily_traffic.py --dry` và `python marketing/events_report.py --days 7`. Lấy trung bình lượt truy cập, lượt xem, lượt vào từ Google/Yahoo, lượt bấm sang tiệm và tỷ trọng thiết bị quay lại trong 1–7 ngày. Theo dõi các mốc 100 → 300 → 1.000. Mục tiêu là người dùng, dùng số thiết bị được đo mỗi ngày làm chỉ báo gần đúng và ghi rõ phạm vi đo. Cloudflare `visits` là lượt truy cập, không phải người dùng duy nhất. Quốc gia và nguồn trực tiếp không xác định được người thật hay bot.
2. **Học một cách làm đã kiểm chứng.** Mở nguồn chính thức của một trang cùng ngành, ghi link, tính năng và lợi ích thực tế. Xoay vòng theo nút thắt: 価格.com để học trang so giá và lịch sử, Mercari và Keepa để học lưu theo dõi và báo theo ngưỡng, 買取X để học so sánh theo mã/dung lượng/màu. Ghi rõ đâu là quan sát và đâu là giả thuyết cho KaitoriPrice. Nếu đã có dữ liệu Search Console, dùng truy vấn và lượt hiển thị để chọn trang. Nếu chưa có, ghi rõ và dùng Cloudflare cùng lượt bấm sang tiệm.
3. **Áp dụng mỗi ngày một cải tiến nhỏ có số đo.** Ưu tiên trang đúng mẫu để kéo khách tìm kiếm, nút chọn mức giá sát giá thu mua để khách quay lại, hoặc ảnh biến động có link đúng sản phẩm để khách chia sẻ. Tận dụng ♥, biểu đồ và báo giá hiện có. Chọn đúng chỗ đang mất khách từ số liệu. Ghi mốc trước khi sửa, chỉ số cần tăng và ngày xem lại. Cập nhật tin hoặc lịch công khai khi có nguồn đáng tin và thông tin mới cho người dùng. Giữ ổn định 10 trang thuộc đợt đo 08–21/12, trừ lỗi dữ liệu hoặc chức năng.
4. **Kiểm tra và phát hành.** Sửa code hoặc nội dung tại repo theo thẩm quyền đã có. Kiểm tra bản Việt và bản Nhật khi dùng chung giao diện, thử luồng mobile và kiểm tra deploy nếu đưa lên `main`. Facebook, đăng bài ở kênh mới và liên hệ ngoài phạm vi website cần yêu cầu riêng. Khi tín hiệu yếu, ghi quan sát và tiếp tục đo thay vì thêm bài hoặc sửa cho đủ chỉ tiêu.
5. **Ghi kết quả.** Thêm một mục theo ngày vào `marketing/ceo/journal.md` gồm số đo, nguồn đã học, thay đổi hoặc lý do giữ nguyên, trạng thái deploy và ngày xem lại. Mỗi tuần so hai tuần liền kề, giữ các thay đổi có tín hiệu tốt và chọn bước tiếp theo. Đối chiếu đợt 14 ngày với báo cáo đã đặt lịch ngày 22/12 JST.

Nguồn khởi đầu cho lượt học hằng ngày: [Trang sản phẩm 価格.com](https://support.kakaku.com/%E5%90%84%E8%A3%BD%E5%93%81%E3%83%9A%E3%83%BC%E3%82%B8%E3%81%AE%E4%BD%BF%E3%81%84%E6%96%B9-684157a10817e654ed6fe53b), [thông báo Mercari](https://help.jp.mercari.com/guide/articles/239/), [Keepa](https://keepa.com/) và [FAQ 買取X](https://kaitorix.app/faq).

## Bài học 1: Kakaku.com (価格.com)
Năm 1997, Kakaku.com bắt đầu chỉ là bảng so giá các tiệm điện máy ở Akihabara, gần giống hệt mình bây giờ.
- **Kiếm tiền theo từng giai đoạn:**
  - Lúc đầu chỉ có quảng cáo.
  - Khi đạt hơn 5 triệu người dùng mỗi tháng thì mới bắt đầu thu phí của tiệm (phí đăng giá, phí đưa lên vị trí nổi bật).
  - Sau đó thu hoa hồng khi người dùng đăng ký dịch vụ qua trang (nhà mạng, bảo hiểm).
- **Tạo khác biệt:** có review gốc do chính người dùng viết.
- **→ Áp dụng cho mình:**
  - Bây giờ: dồn hết sức vào lượt vào.
  - Khi đủ số liệu: đem số lượt bấm sang từng tiệm đi đề nghị tiệm trả phí giới thiệu khách. Ví dụ 森森 nhận khoảng 23 lượt bấm/ngày, tức khoảng 700/tháng.
  - Thêm "báo giá thật": người dùng ghi "đã bán ở tiệm X giá Y". Cách này tạo nội dung riêng mà đối thủ không có.

## Bài học 2: Web so giá thu mua của Nhật (ウリドキ, các web tổng hợp 宅配買取)
- **Cách kiếm tiền:** dẫn người dùng đăng ký bán qua bưu điện (宅配買取) ở tiệm, rồi nhận hoa hồng theo kết quả qua ASP (A8…) hoặc chương trình riêng của tiệm.
- **→ Áp dụng cho mình:**
  - Xin tham gia nhiều chương trình affiliate 宅配買取 hơn: máy game, thẻ bài, điện thoại. Hiện mới có ふるいち.
  - Đặt link affiliate đúng chỗ: người ở xa tiệm, ví dụ ở Mie hay Hiroshima.
  - Giữ nhãn PR rõ ràng.

## Bài học 3: CamelCamelCamel / Keepa (theo dõi giá Amazon)
- **Thứ giữ chân người dùng:** biểu đồ lịch sử giá và thông báo khi giá về mức mong muốn.
- **Cách kiếm tiền:**
  - CamelCamelCamel: affiliate Amazon và quảng cáo. Doanh thu giảm mạnh khi Amazon cắt hoa hồng năm 2020, tức là phụ thuộc một nguồn thì rủi ro.
  - Keepa: gói trả phí và API cho người bán chuyên nghiệp.
- **→ Áp dụng cho mình:**
  - Nút chuông báo giá và biểu đồ chính là thứ giữ chân. Cần làm chúng nổi bật hơn.
  - Về sau có thể làm gói cho dân buôn: báo giá qua LINE/Telegram ngay khi giá đổi, lịch sử dài, xuất CSV.
  - Không phụ thuộc một nguồn tiền: kết hợp affiliate, phí giới thiệu từ tiệm và gói trả phí.

## Bài học 4: Programmatic SEO (Nomad List, Zapier)
- **Cách làm:** mỗi thành phố (Nomad List) hoặc mỗi cặp ứng dụng (Zapier) có 1 trang dựng từ mẫu, chứa dữ liệu thật và đầy đủ. Zapier có hàng nghìn trang như vậy.
- **Trang phải thật sự có ích.** Trang mỏng làm hàng loạt thì không lên Google.
- **Web còn yếu thì xây người dùng và backlink trước,** rồi mới mở rộng ra thật nhiều trang.
- **→ Áp dụng cho mình:**
  - Mỗi model hot có một trang "giá kai … hôm nay" bằng tiếng Việt, mỗi giờ tự cập nhật. Đã làm 3 trang: 18PM, Duo, box Pokémon.
  - Mở rộng dần lên khoảng 20 trang theo từ khoá người Việt hay tìm: 18 Pro, 17 Pro Max, Switch 2, PS5, AirPods Pro…
  - Kéo backlink và lượt bấm cho các trang này từ nhóm FB và bình luận.

## Bài học 5: Honey (bị phản đối năm 2025)
- Honey bị tố đánh tráo link affiliate của người khác lúc thanh toán (cáo buộc chưa được xác minh), và mất lòng tin của người dùng.
- **→ Áp dụng cho mình:** luôn minh bạch. Ghi rõ PR, mã giới thiệu là của mình, không nói quá. Lòng tin trong cộng đồng người Việt quan trọng hơn vài trăm yên tiền hoa hồng.

## Bài học 6: Cộng đồng / kênh báo giá
- Kênh đăng đều đặn về một chủ đề hẹp thường tăng trưởng tốt hơn kênh dựa vào một cá nhân (số liệu tham khảo chưa kiểm chứng, đa phần từ nhóm crypto).
- **→ Áp dụng cho mình:**
  - Nhóm "Săn Giá Kaitori" đăng 5 bài/ngày về đúng một chủ đề.
  - Sau này có thể làm kênh LINE/Telegram báo giá cho dân buôn.
  - Đo tỉ lệ quay lại trước khi mở kênh mới.

## Thứ tự ưu tiên (cập nhật khi có số liệu mới)
1. **Lượt vào:**
   - Bình luận có ích (đang làm).
   - Trang SEO tiếng Việt theo model, mở rộng mỗi tuần 2–3 trang.
   - Nhóm FB và trang cá nhân.
2. **Giữ chân:**
   - Dải "lần trước bạn xem" và nút chuông báo giá.
   - Sau đó mới tới kênh báo giá.
3. **Tiền:**
   - Affiliate 宅配買取 và chuyển mạng (đang chờ duyệt).
   - Mã giới thiệu 森森.
   - Khi đủ khoảng 3.000 lượt bấm/tháng sang một tiệm: soạn đề nghị phí giới thiệu khách, kèm số liệu thật.
4. **Lâu dài:** báo giá thật do người dùng gửi (nội dung riêng), gói cho dân buôn.

## Link trong bài viết tay (11/11)
- 10/11: 51% khách vào từ link rơi vào trang chủ, bấm tiệm chỉ 14%. Bài tin hot / trang cá nhân / bài nhóm viết tay: link cuối bài dùng trang guide đúng chủ đề (vd /guide/gia-kai-pokemon-box/, /guide/gia-kai-iphone-18-pro-max/) hoặc /vi/?q=<model>, chỉ dùng /vi/ trơn khi bài nói nhiều món khác loại.

## Bình luận: học mỗi ngày (user yêu cầu 07/11)
- Lượt CEO sáng: đọc comment_log.md hôm qua + lượt vào từ Facebook (daily_traffic) và land/shop_click (events_report), tính lượt FB / bình luận theo kiểu bình luận (dài vs [ngắn]).
- Ghi 1 dòng "Học được" mới nhất vào marketing/ceo/comment_style.md (kiểu nào kéo nhiều hơn, câu mở đầu nào tự nhiên, chỗ nào còn giống máy) và sửa phần Nguyên tắc/Ví dụ nếu cần.
- Mốc: 06/11 ≈ 3,7 lượt FB/bình luận (bình luận dài); sáng 07/11 ≈ 1,3.

## Bình luận có link trả lời đúng câu hỏi giá (01/12)
- 30/11 Thảo Diệp: 10 bình luận, 5 có link /vi/ → web 68 lượt truy cập (gấp 2,7 lần hôm trước), Facebook 20, /vi/ 56 lượt xem. Ngày 23–29/11 không link: Facebook 0–3/ngày.
- Cách làm hiệu quả: trả lời bài "bán 18PM 256 <màu> giá X" bằng giá tiệm + tên tiệm + giờ, link ở cuối. Chưa thấy bị xoá ở 32K/53K (vẫn hiện sau 2h). Theo dõi tiếp; nếu có checkpoint thì giảm ngay.

## Tự sửa thay vì sửa tay (10/11)
- Lượt nào phải sửa tay nội dung tự động (số sai, món lạ, so lệch) **2 lần trở lên** thì lượt CEO sáng hôm sau sửa luôn code tạo nội dung (group_posts.py, pokemon_insight.py, comment...), có kiểm thử, ghi vào bảng "Đang thử".
- Quy tắc số liệu đã học: so với **mức đa số tiệm** (trung vị), không so với 1 tiệm thấp lẻ; món đưa vào bài phải **≥3–4 tiệm**; biến động **>±40%** trong vài ngày gần như luôn là lỗi ghép mẫu; bài Pokémon không lẫn ONE PIECE.

## Nguồn
- Kakaku.com: asiajin.com/blog/?p=17, thebridge.jp/en/2013/05/kakaku-com-japan-price-comparison, porterprize.org (2013)
- Mô hình web so giá thu mua: thebridge.jp/2016/01/find-out-how-much-a-product-is-worth-at-uridoki, netshop.impress.co.jp/node/5833, batonz.jp/sell_cases/100381
- CamelCamelCamel/Keepa: entreresource.com (bài về CamelCamelCamel), blog.kurttomlinson.com/posts/don-t-donate-to-camelcamelcamel
- Honey: help.joinhoney.com/article/30-how-do-you-make-money, thinkinsights.net/strategy/honey-affiliate-backlash
- Programmatic SEO: ahrefs.com/blog/zapier-seo-case-study/, zapier.com/blog/programmatic-seo, upgrowth.in (bài về Nomad List)

Lưu ý: số liệu traffic, doanh thu trong các nguồn trên phần lớn là ước tính hoặc tự công bố. Chỉ dùng để tham khảo hướng đi.
- (04/12) Bot báo mua hàng: chỉ báo khi có tín hiệu TÍCH CỰC rõ (whitelist), không suy từ 'không thấy chữ xấu' — báo nhầm làm mất lòng tin user.

## Đọc số Cloudflare (06/12)
- Theo dõi lượt JP/VN để hiểu thị trường trọng tâm. Phân loại bot theo dữ liệu lọc sẵn và ghi nhận bất thường theo thiết bị, thời điểm, nguồn và trang đích.
- Khi FB dừng, Yahoo検索 là nguồn tìm kiếm chính → ưu tiên thêm trang **tiếng Nhật** 「〇〇 買取価格比較」 cho món đang có lượt xem /p/ cao (WF-1000XM5, iPhone 18 Pro Max, Galaxy A25).

## SEO JP theo dòng máy (07/12)
- Chọn trang mới từ **shop_click 14 ngày trên trang /p/** (khách Nhật đã có ý định bán): dòng nào bấm nhiều mà chưa có trang tổng hợp 「〇〇 買取価格比較」 → làm. 07/12: Switch 2, iPhone 17/16, iPad, チェキフィルム.
- Dữ liệu có giá bất thường (vd PS5 Slim 127.000円) → không làm trang cho tới khi sửa ghép mẫu; trang sai số làm mất lòng tin hơn là không có trang.
