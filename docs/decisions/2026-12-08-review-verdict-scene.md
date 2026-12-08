# Review đơn: cảnh Đánh giá có giọng riêng, cảnh Kết tách ra

**Quyết định.** SPEC Review nhanh 1.2 (mục 2.3, 2.4, câu hỏi mở số 2): chọn **gộp** ưu/nhược/hợp với/điểm vào **một cảnh Đánh giá**, rồi một cảnh Kết ngắn. 150 frame
cuối của Review (một `Sequence` `ReviewVerdict`) chia thành `VERDICT` 118 + `CTA` 32 frame; mỗi cảnh một câu đọc (`verdict`, `outro`).
Không giọng thì tổng vẫn 150 frame và hình y hệt trước; có giọng thì mỗi cảnh dài `max(118 | 32, giọng + 0,4 giây)`.
- **Câu `verdict`** (chỉ Review, nhãn "Đánh giá", không phụ đề vì màn hình đã hiện chữ): lời đọc mặc định ghép từ ưu điểm, nhược điểm, "Hợp với" và
  điểm ("Mình chấm tám rưỡi trên mười."); gõ lời đọc riêng thì thay. Đổi ưu/nhược/điểm làm câu này tạo lại như mọi câu khác.
- **Template**: `timing.verdict` (mới, chỉ Review); `layout().verdict`; các mốc hiện ra trong cảnh Đánh giá (ưu, nhược, Hợp với, điểm, tiếng click/boom/ting,
  tia sáng) giãn theo `verdict / 118` để khớp câu đọc dài; cảnh Kết bắt đầu đúng lúc cảnh Đánh giá hết. Phụ đề kết chỉ dời sang cảnh Kết khi câu Đánh giá có giọng
  (video không giọng vẫn hiện phụ đề suốt 150 frame như trước).
- **Tính năng ăn tiền có giọng**: cảnh đọc của tính năng `star` cũng dài tối thiểu 4,0 giây (sót ở PR trước).
- **Lỗi "1.400.0000"**: nguyên nhân là chữ "đ" của font Bungee trông như một chữ số 0 (tái hiện bằng mẫu Hổ Phách/Tokyo Night). Ba hàm `vnd` của template nay viết
  "₫" (U+20AB, có trong font), hiện rõ là ký hiệu đồng ở mọi mẫu.
- **Còn lại**: Review vẫn dùng trang sửa 4 đoạn giọng (không dải cảnh của Build PC); video ngắn trong ô ảnh; "Không hợp với", mức nhược điểm.
