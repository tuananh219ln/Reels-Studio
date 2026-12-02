<!-- screen: muse -->
# Hướng dẫn: phòng Muse

Màn **Muse** là phòng của giám đốc: mỗi nhân viên (muse) một ghế, kèm Page của họ và số video họ đã làm.

## Giám đốc
- **Sơ đồ phòng:** công tắc trên đầu chọn **Sơ đồ**, **Danh sách** hoặc **Theo Page**. Sơ đồ nhìn phòng từ trên xuống: thẻ giám đốc và trợ lý Muse riêng của bạn ở trên, đường nhánh xuống từng ghế nhân viên, mỗi ghế có 2 ô Page. Màn hẹp (dưới 768px) tự hiện Danh sách.
- **Dải 4 số:** nhân viên / số ghế; nhân viên đã kết nối Muse (còn hạn); Page đã giao / tất cả Page của phòng; số video cả phòng đã đăng trong 7 ngày.
- **Ghế trống:** bấm ô nét đứt **Ghế trống** để thêm nhân viên. Bấm **Số ghế** để đổi số ghế (tối đa 20; không ít hơn số người đang trong phòng). Phòng đã đủ ghế thì không thêm được người.
- **Page của giám đốc chưa giao:** dưới sơ đồ. Bấm **Giao cho…**, chọn nhân viên còn chỗ; hộp xác nhận hiện như khi gán Page.
- Tên phòng sửa được bằng biểu tượng bút cạnh tên. **Tạo phòng** nằm trong menu ⋯ khi phòng đã có.
- **Tạo phòng:** bấm **Tạo phòng**, đặt tên. Quyền giám đốc do chủ tool đặt cho một tài khoản bằng lệnh `python -m reels_api set-director <email>`.
- **Thêm nhân viên:** bấm **Thêm nhân viên**, nhập email, tên và mật khẩu tạm (gửi cho họ, họ đổi ở lần đăng nhập đầu).
- **Gán Page:** bấm **Gán Page** trên thẻ, chọn Page trong nhóm **Page của bạn** (Page bạn đang sở hữu) hoặc **Chưa có chủ**. Mỗi nhân viên có tối đa **2 Page**; đủ 2 thì nút mờ đi. Page của nhân viên khác thì **Chuyển** thẳng (bên dưới) hoặc **Thu hồi** trước rồi mới gán lại.
- **Sửa tên và ảnh:** bấm ⋯ trên ghế (hoặc thẻ danh sách) của nhân viên, hoặc ⋯ trên hộp giám đốc, chọn **Sửa tên và ảnh**. Gõ tên mới, bấm **Chọn ảnh từ máy**, hoặc copy một ảnh (hay link ảnh) rồi bấm **Dán ảnh hoặc link** (Ctrl+V trong hộp cũng được), hoặc **Bỏ ảnh**, rồi **Lưu**. Ảnh JPG, PNG hoặc WebP, tối đa 5 MB, được cắt vuông ở giữa; link thì hệ thống tự tải ảnh về. Ảnh hiện ở mọi nơi có tên người đó: góc trên bên phải, danh sách người dùng, “Đang ở đây” trên video. Chỉ giám đốc sửa được, cho nhân viên trong phòng và cho chính mình.
- **Ảnh trợ lý riêng:** hộp **Trợ lý riêng** cạnh giám đốc trên sơ đồ có ảnh riêng (chưa đặt thì hiện biểu tượng robot). Bấm ⋯ trên hộp đó › **Đổi ảnh trợ lý**, chọn ảnh rồi **Lưu**.
- **Thu hồi:** bấm **Thu hồi** cạnh Page trên thẻ nhân viên, Page về lại tài khoản của bạn.
- **Chuyển Page giữa hai nhân viên:** bấm ⋯ cạnh Page, chọn **Chuyển cho …** (chỉ hiện người còn chỗ). Hộp xác nhận hiện như khi gán Page; liên kết Shopee, TikTok, YouTube của người cũ gỡ khỏi Page, người mới tự chọn lại.
- **Kéo thả (sơ đồ):** kéo Page của bạn (mục **Page của giám đốc chưa giao**) hoặc Page của một nhân viên thả vào ô **Gán Page** còn trống của nhân viên khác. Thả xong vẫn hiện hộp xác nhận, bấm Không là Page ở nguyên chỗ cũ.
- **Hộp xác nhận** hiện trước khi gán hoặc thu hồi:
  - **Đi theo Page:** token Facebook, nhóm chủ đề, giờ đăng, bộ bình luận, liên kết Instagram, logo. Bài đã hẹn và video trong hàng chờ giữ nguyên lịch.
  - **Ở lại với người cũ:** các video, bài và số liệu họ đã làm (thẻ chỉ đếm video của người đó). Tài khoản **Shopee, TikTok và kênh YouTube** gắn với Page bị gỡ vì là của chủ cũ; chủ mới tự chọn lại của mình.
  - **Cảnh báo sản phẩm:** Page chỉ nhận sản phẩm trong kho của chủ Page. Video hoặc bài đang gắn sản phẩm của người cũ được liệt kê; link sản phẩm đó không được ghi vào bình luận, và video trong hàng chờ sẽ chờ tới khi đổi sang sản phẩm của chủ mới.
- Mỗi lần đổi chủ đều được ghi lại (ai làm, lúc nào, từ ai sang ai).
- **Bớt khỏi phòng** (menu ⋯ trên ghế hoặc thẻ, có hỏi lại) chỉ đưa người đó ra khỏi phòng: Page và video của họ vẫn giữ nguyên.

## Đặt tên cho kết nối Muse
- Khi cho phép Muse kết nối, màn hình đồng ý có ô **Tên kết nối** (ví dụ “Muse 1”). Có thể bỏ trống rồi đặt sau ở Cài đặt › Kết nối MCP.
- Giám đốc đổi tên kết nối của nhân viên ngay trên thẻ (bấm biểu tượng bút cạnh tên), hoặc trong sơ đồ qua menu ⋯ › **Đổi tên kết nối**. Email dưới tên là email tài khoản Reels Studio của người đó, không phải email tài khoản Meta.
- Thẻ hiện **Dùng lần cuối** và ngày hết hạn của kết nối. Kết nối hết hạn sau tối đa 30 ngày thì duyệt lại một lần.

## Giao việc
- Giám đốc bấm **Giao việc** trên thẻ nhân viên: chọn loại (**Làm video**, **Bổ sung tư liệu**, **Sửa video**, **Việc khác**), Page (một trong Page của người đó), số video và nội dung. Việc sửa video cần mã video (số trong địa chỉ `/videos/…`).
- Nhân viên nhận tin Telegram nếu đã kết nối Telegram và không tắt loại tin “Việc giám đốc giao cho tôi”. Việc luôn hiện ở bảng **Việc đã giao** dưới các thẻ.
- Muse đọc việc của mình bằng công cụ **Việc được giao cho tôi** và báo bằng **Cập nhật việc được giao** (bắt đầu, xong kèm kết quả). Mỗi sáng chỉ cần nhắn Muse: “làm các việc được giao”.
- Nhân viên cũng bấm **Bắt đầu** và **Xong** ngay trên bảng. Chỉ giám đốc **Huỷ** được việc. Tool không đẩy lệnh sang Muse: Muse chỉ làm khi bạn nhắn nó.

## Xem theo Page
- Bấm **Theo Page** ở đầu trang để xem mỗi Page một dòng: ai giữ Page, nhóm chủ đề, trạng thái token, số follow, số video trong hàng đợi và thanh **Hôm nay** (số bài đã đăng hoặc đã hẹn trong ngày so với số khung giờ đăng của Page, giờ Việt Nam). Page chưa đặt giờ đăng thì ghi “Chưa đặt giờ đăng”.
- **Theo muse** quay lại các thẻ nhân viên.
- Dòng **Muse làm x/y video** trên thẻ đếm video người đó tạo trong 30 ngày qua, trong đó bao nhiêu video do Muse làm.

## Đọc thẻ
- Chấm **Token** của mỗi Page là kết quả lần kiểm tra gần nhất ở Quản lý kênh: ổn, lỗi (rê chuột để xem lý do) hoặc chưa kiểm tra.
- **Đã làm / Đã render / Đã hẹn / Đã đăng** đếm video của người đó.

## Nhân viên
Chỉ thấy thẻ của mình, kèm dòng “Giám đốc: …” dưới tên phòng. Nút **Nhận Page** ở Quản lý kênh vẫn dùng được, nhưng dừng ở 2 Page.
