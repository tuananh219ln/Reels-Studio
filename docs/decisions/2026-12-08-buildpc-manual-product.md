# Một ô của Cấu hình có thể dùng sản phẩm tự điền

**Quyết định.** Giá trong kho affiliate không cập nhật theo Shopee từng lúc, nên khó dùng khi giá deal đổi trong ngày. Mỗi ô
của Cấu hình Build PC có hai cách có sản phẩm: **Chọn từ kho** (như cũ) hoặc **Tự điền** (tên sản phẩm và giá deal do người dùng
nhập). Ô giữ một trong hai: chọn sản phẩm kho thì bỏ bản tự điền, và ngược lại.

- **Dữ liệu.** `buildpc_slots.manual_name` và `manual_price` (migration 0165). `PUT /api/buildpc-configs/{id}/slots/{n}` nhận
  `manual: {name, price}` (null để bỏ); payload của ô có `manual` cạnh `product`.
- **Tạo tập.** `episode_for_slot` lấy tên và giá từ sản phẩm kho hoặc từ bản tự điền; giá deal vẫn phải thấp hơn giá tham khảo
  của ô. Các món đã săn (`owned`) của tập sau tính cả món tự điền. Tên có dấu | hoặc dài quá 40 ký tự vẫn đòi "Tên hiển thị".
- **Không có ở bản tự điền:** ảnh và link affiliate có sẵn, và phần kiểm tương thích (`buildpc_compat` chỉ kiểm sản phẩm kho,
  nên món tự điền không bị cảnh báo). Video không có `VideoAffiliateProduct`: người dùng dán ảnh ở hàng "Ảnh" của cảnh Sản phẩm; chưa có ảnh thì
  video dùng hình vẽ của khuôn. Trang video báo "Chưa gắn link affiliate" và "Sản phẩm chưa có ảnh" (cả hai không chặn render).
- **Link affiliate tự dán.** Ô "Link affiliate" của form tự điền (`buildpc_slots.manual_url`, migration 0165) và của khối "Khi đăng"
  trên trang video (`episode.buy_link`, chỉ là chữ nghĩa nên không vào dấu vân tay render). Phải là địa chỉ `http(s)://`. Bình luận
  ghim (`affiliate.comment_text`) có thêm dòng `Săn tại đây: <link>` sau phần link của sản phẩm kho; trang video không còn báo
  "Chưa gắn link affiliate" khi có link này. Đổi link thì bình luận đã đăng được cập nhật (`post_comments.ask_after_edit`).
  Link này là của người dùng nên không qua tài khoản Shopee của Page (không tạo link ngắn theo Page).
- **Không làm.** Không thêm vào kho affiliate, không tự lấy giá từ Shopee.
