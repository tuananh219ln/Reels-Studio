# Review đơn: những gì chặn render

**Quyết định.** SPEC Review nhanh 1.2 (mục 4) gọi là "chặn render bản đăng". Trong app mọi lần render ra chính MP4 sẽ được đăng
(không có render xem thử; xem thử là trình phát trên trang video, không qua render), nên chặn nằm ở `sansale.BLOCKING`, cùng chỗ với
"còn ô trống". Chỉ với `sansale-review`, trong `sansale_review_checks.blockers`:
- `review_no_feature`: chưa có tính năng nào;
- `feature_no_photo`: một tính năng chưa có ảnh/clip (`photo_media`); cảnh chỉ chữ chỉ còn ở trình phát xem thử;
- `review_few_pros`: dưới 3 ưu điểm có chữ; `review_no_con`: chưa có nhược điểm có chữ;
- `review_over`: video từ 60 giây trở lên.

**Bản nháp không mất gì.** Luật lưu không đổi (ưu 1–3, nhược 1–2, nháp được để trống); chỉ lúc render mới chặn, và trang vẫn liệt kê
từng mục trong "Cần xem lại" theo cảnh. Nút Render trên trang không khoá theo các mục này; bấm thì api trả 409 `sansale_blocked`
kèm mục đầu tiên.

**Giới hạn đã biết.** Lúc kiểm tra trước khi render, độ dài là độ dài ước tính theo cảnh cố định (chưa có giây giọng); trang video
dùng độ dài thật khi có giọng. Với 5 tính năng, 2 cảnh ăn tiền, độ dài ước tính khoảng 33 giây, nên ngưỡng 60 giây khó chạm tới.
Test render dùng `REVIEW_READY` (3 ưu điểm, một tính năng có ảnh); `REVIEW` vẫn là bản nháp thiếu.
