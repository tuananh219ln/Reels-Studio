<!-- screen: muse -->
# Hướng dẫn: phòng Muse

Màn **Muse** là phòng của giám đốc: mỗi nhân viên (muse) một thẻ, kèm Page của họ và số video họ đã làm.

## Giám đốc
- **Tạo phòng:** bấm **Tạo phòng**, đặt tên. Quyền giám đốc do chủ tool đặt cho một tài khoản bằng lệnh `python -m reels_api set-director <email>`.
- **Thêm nhân viên:** bấm **Thêm nhân viên**, nhập email, tên và mật khẩu tạm (gửi cho họ, họ đổi ở lần đăng nhập đầu).
- **Gán Page:** bấm **Gán Page** trên thẻ. Mỗi nhân viên có tối đa **2 Page**; đủ 2 thì nút mờ đi. Chỉ gán được Page chưa có chủ; Page đã có chủ thì chủ cũ nhả ra trước.
- **Bớt khỏi phòng** chỉ đưa người đó ra khỏi phòng: Page và video của họ vẫn giữ nguyên.

## Đọc thẻ
- Chấm **Token** của mỗi Page là kết quả lần kiểm tra gần nhất ở Quản lý kênh: ổn, lỗi (rê chuột để xem lý do) hoặc chưa kiểm tra.
- **Đã làm / Đã render / Đã hẹn / Đã đăng** đếm video của người đó.

## Nhân viên
Chỉ thấy thẻ của mình. Nút **Nhận Page** ở Quản lý kênh vẫn dùng được, nhưng dừng ở 2 Page.
