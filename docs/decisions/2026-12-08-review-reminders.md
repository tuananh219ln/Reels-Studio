# Review đơn: nhắc trong "Cần xem lại" theo SPEC 1.2

**Quyết định.** Từ SPEC "Review nhanh" 1.2 (mục 4), phần chỉ nhắc được làm trước, trong `sansale_review_checks.py`, nối vào
`sansale.problems` cho `sansale-review`: hook quá 12 từ (`hook_words`), hook có mã sản phẩm (`hook_model`, mã là chữ giữa hai
dấu `*` của tên), ưu điểm chép nguyên văn một thông số hoặc nhãn tính năng (`pro_repeats_spec`), "Hợp với" có "mọi người / tất
cả / ai cũng" (`fit_everyone`), phụ đề nêu giá khác ô giá (`price_caption`: "1,4 triệu" cho 1.399.000đ bị nhắc, "gần 1,4 triệu"
hoặc số đầy đủ thì không).

**Chỉ nhắc, không chặn.** Không đưa vào `BLOCKING`. Hook nháp tạo từ sản phẩm vẫn mang mã nên mọi bản nháp mới sẽ có nhắc
`hook_model` (đúng ý spec: người dựng viết lại hook).

**Chưa làm, và vì sao.**
- Các mục "Chặn render" (tính năng thiếu ảnh/clip, chưa có tính năng, dưới 3 ưu hoặc không có nhược, video từ 60 giây): đổi
  luật lưu (`pros` hiện 1–3, `cons` 1–2) và vỡ nhiều bản nháp đang có; cần chủ sản phẩm chốt cách chuyển.
- Nhắc "lời đọc đoạn Sản phẩm > 6 giây" (cần giây giọng thật) và "ảnh/clip chưa ghi nguồn" (chưa có ô Nguồn).
- Tối đa 5 tính năng, video ngắn trong ô ảnh, cảnh Đánh giá tách riêng, đoạn giọng "Đánh giá": đụng khoá giọng `f1`–`f3`, mốc
  frame của render và MCP; mỗi cái một PR riêng.
- Số "1.400.0000": code format ở api và Remotion đều ra đúng "1.400.000đ"; nghi do glyph "đ" của Bungee trong video render,
  cần xem một MP4 mới xác nhận.

**Thêm sau:** nhắc `product_voice_long`: lời đọc cảnh Sản phẩm của Review dài hơn 6 giây (giây giọng thật đã tạo; chưa có giọng thì không nhắc). Chỉ nhắc, không chặn.
