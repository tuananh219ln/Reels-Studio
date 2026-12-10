# Tính năng của Review có ô Nguồn và tích "ăn tiền"

**Quyết định.** SPEC Review nhanh 1.2 (mục 2.1). Mỗi tính năng có thêm:
- `source` (tối đa 60 ký tự): nguồn ảnh/clip (tự chụp, shop, hãng) cho người duyệt kiểm tra. Chỉ là sổ sách của app, **không vào
  dấu vân tay render** (như `id`, `photo_query`), nên sửa nguồn không đòi render lại. Nhắc `feature_no_source` khi tính năng có ảnh mà
  chưa ghi nguồn.
- `star` ("Tính năng ăn tiền", tối đa 2 mỗi video, 422 nếu quá): cảnh dài ít nhất 4,0 giây (`FEATURE_LONG_FRAMES`, ở cả `sansale.extra_frames`
  và `episodes.ts`) và chữ lớn hơn 1,2 lần (tối đa 150 px). `star` vào dấu vân tay vì đổi hình.

Cả hai lưu được cho Build PC (cùng khối `features`), giao diện chỉ có ở form Review; MCP `update_sansale_features` nhận cả hai.
Người xem một MP4 có tính năng ăn tiền trước khi coi là xong (AGENTS.md).
