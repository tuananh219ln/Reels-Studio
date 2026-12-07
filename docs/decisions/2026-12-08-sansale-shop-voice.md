# Review đơn nói tên shop (chỉ lời đọc và phụ đề)

**Quyết định.** Phần "SĂN TẠI" của spec được làm trước ở mức chữ: `episode.shop` (từ `shop_name` của sản phẩm, sửa được ở khối
"Sản phẩm và giá") làm câu mặc định (khi tích ô tên shop) của cảnh Kết (phụ đề và lời đọc) nhắc tên shop và giá deal đọc lóng ("một củ ba mốt").
Thẻ hình "SĂN TẠI", cảnh "Chốt deal" và thứ tự cảnh cuối vẫn là #512.

**Chỉ khi là nhà tài trợ.** Nói tên shop nghĩa là đã có booking với shop, nên câu chỉ nhắc shop khi người dùng tích ô
mang tên shop (`episode.say_shop`, mặc định tắt; shop tài trợ, đã booking). Tên shop vẫn giữ trong ô để tích một lần là xong; bỏ tích thì
câu quay lại "Link mua ở bình luận ghim nhé!" và video không nhắc shop.

**Không nói tên sàn.** Video đăng cả TikTok nên câu chỉ nói "săn ở shop <tên>", không có "Shopee".

**Không ghi đè chữ người viết.** Câu mặc định đổi theo shop, giá deal và tên ngắn chỉ khi câu hiện tại còn đúng bằng câu mặc định
cũ (hoặc trống). `shop` không nằm trong `RENDER_FIELDS`: đổi shop chỉ làm MP4 "chưa render lại" qua phụ đề và lời đọc.

**Chưa làm.** Build PC (cảnh Kết của nó là lời mời tập sau), bình luận ghim và caption đăng (người hoặc Claude viết qua MCP).
