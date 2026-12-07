# Review đơn nói tên shop (chỉ lời đọc và phụ đề)

**Quyết định.** Phần "SĂN TẠI" của spec được làm trước ở mức chữ: `episode.shop` (từ `shop_name` của sản phẩm, sửa được ở khối
"Sản phẩm và giá") làm câu mặc định của cảnh Kết (phụ đề và lời đọc) nhắc tên shop và giá deal đọc lóng ("một củ ba mốt").
Thẻ hình "SĂN TẠI", cảnh "Chốt deal" và thứ tự cảnh cuối vẫn là #512.

**Không nói tên sàn.** Video đăng cả TikTok nên câu chỉ nói "săn ở shop <tên>", không có "Shopee".

**Không ghi đè chữ người viết.** Câu mặc định đổi theo shop, giá deal và tên ngắn chỉ khi câu hiện tại còn đúng bằng câu mặc định
cũ (hoặc trống). `shop` không nằm trong `RENDER_FIELDS`: đổi shop chỉ làm MP4 "chưa render lại" qua phụ đề và lời đọc.

**Chưa làm.** Build PC (cảnh Kết của nó là lời mời tập sau), bình luận ghim và caption đăng (người hoặc Claude viết qua MCP).
