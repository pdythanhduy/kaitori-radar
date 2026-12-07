# Lịch tự động (khôi phục khi mở phiên Claude mới)

Lịch tạo bằng CronCreate chỉ sống trong 1 phiên Claude Code (tắt phiên là mất, tối đa 7 ngày).
`marketing/ceo/crons.json` lưu giờ chạy và prompt. Kiểm tra `marketing/ceo/crons_web.md` để xác định các lịch đang bật theo cập nhật mới nhất.

Mở phiên mới trong thư mục kaitori-radar rồi gõ:

    khôi phục lịch tự động từ marketing/ceo/crons.json

Khôi phục các lịch đang bật trong `crons_web.md` bằng CronCreate (giờ local, recurring). Giữ lịch CEO Kaizen lúc 08:47 JST và dùng prompt mới nhất trong `crons.json`. Facebook và các lịch X đã dừng giữ tắt. Khi sửa prompt một lịch, cập nhật luôn file json.
Không gồm các lịch X えにし神社 một lần (②④⑤).
