# Review đơn nhận tối đa 5 tính năng

**Quyết định.** SPEC Review nhanh 1.2 (mục 2.1): một video Review có tối đa **5** cảnh Tính năng (`sansale.REVIEW_FEATURES_MAX`); Build PC
giữ 3 (`FEATURES_MAX`, [quyết định 2026-12-06](2026-12-06-sansale-features.md)). Giới hạn chọn theo loại video khi lưu; MCP
`update_sansale_features` khai báo giới hạn lớn hơn (5) trong schema, còn Build PC bị từ chối ở 4 bằng thông báo "Tối đa 3 tính năng".

**Không đổi.** Giọng của tính năng đi theo mã tính năng (`f:<id>`), nên không có khoá `f4`/`f5` mới; cảnh dài 3,2 giây (4,0 nếu phụ đề
trên 12 từ), nên 5 tính năng thêm tối đa 20 giây, vẫn trong ngưỡng `review_long` (50 giây). Chuyển động ảnh theo thứ tự lặp mỗi 3 cảnh.
Người xem một MP4 Review 5 tính năng trước khi coi là xong (AGENTS.md).
