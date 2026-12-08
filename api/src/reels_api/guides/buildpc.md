<!-- screen: buildpc -->
# Hướng dẫn: Cấu hình Build PC

Màn **Cấu hình Build PC** lên kế hoạch cho một bộ PC tám món của series “Săn Sale Build PC”: mỗi món là một tập, mỗi ngày một tập, theo thứ tự.

## Tạo một cấu hình
Bấm **Tạo cấu hình** rồi nhập:
1. **Tên cấu hình** (ví dụ “Cấu hình 1”).
2. **Nhóm chủ đề**: nhóm có kho sản phẩm Shopee của bộ PC (mặc định là nhóm có chữ “PC” trong tên). Cấu hình chỉ chọn được sản phẩm của nhóm này.
3. **Nền tảng** (ví dụ AMD AM5, DDR5, ATX) và **nhu cầu chính** (ví dụ game và edit video). Hai ô này để bạn nhớ cấu hình hướng tới đâu.
4. **Ngân sách cả bộ**. App chia sẵn cho tám món theo kế hoạch của sổ tay series: VGA nhiều nhất (khoảng 38%), rồi CPU (16%), RAM (11%), mainboard (10%), SSD (7%), nguồn (6%), case và tản nhiệt (4% mỗi món). Phần còn lại, khoảng 4%, là dự phòng. Cột **Dự kiến** cho thấy số tiền từng món.

Tám món xếp theo thứ tự tập: mainboard, CPU, RAM, SSD, case, VGA, nguồn, tản nhiệt.

## Món tiếp theo
Dưới bốn ô tổng quan (**Ngân sách**, **Đã chi**, **Tiết kiệm so với giá tham khảo**, **Tiến độ**) (**Đã chi** và **Tiết kiệm** chỉ cộng các món đã bấm **Tạo tập**, nên khớp với **Tiến độ**; sản phẩm mới chọn ở **Món tiếp theo** chưa tính) là khung viền cam **Món tiếp theo**: món có số thứ tự nhỏ nhất chưa có video.
1. **Sản phẩm đã duyệt trong kho**: chọn sản phẩm Shopee đã duyệt của nhóm. Ô này ưu tiên sản phẩm có tên đúng loại linh kiện (mainboard, CPU, RAM…); kho chưa có thì hiện cả kho, hoặc bấm **Hiện cả kho**. Mỗi sản phẩm chỉ nằm ở một món trong cùng một cấu hình. Sản phẩm còn là bản nháp hoặc chưa đạt tiêu chí thì chưa hiện, hãy duyệt nó ở màn **Affiliate** trước.

   Mỗi dòng trong danh sách có một dấu: **✓** hợp với các món đã chọn và trong ngân sách của món, **?** chưa đủ thông số để kiểm, **⚠** có cảnh báo. Món ✓ xếp trước, rồi ?, rồi ⚠; cùng dấu thì giá gần ngân sách dự kiến đứng trước. Chọn xong, kết quả từng mục hiện ngay dưới ô: socket CPU và main, loại RAM (DDR4/DDR5), socket tản hỗ trợ, nhắc cập nhật BIOS, vượt ngân sách. Thông số được đọc từ **tên sản phẩm**, nên có thể thiếu hoặc sai: app chỉ cảnh báo, không chặn.

   Có số đo thì app kiểm thêm: cỡ main với case, VGA dài bao nhiêu so với case (dư dưới 10 mm cũng cảnh báo), tản khí cao hay radiator của tản nước, công suất nguồn, số khe RAM. Số đo không có trong tên sản phẩm: nhập ở **Affiliate → Sửa → Thông số linh kiện PC**, hoặc nhờ Claude tra trang hãng.

   Trong danh sách **Cả bộ 8 món**, mỗi món đã săn có huy hiệu **✓ Hợp**, **⚠ Cảnh báo** hoặc **? Chưa đủ thông số**, tính lại khi thêm món; bấm để xem từng mục. Trang video của tập cũng nhắc trong **Cần xem lại** khi món của tập không lắp được với món khác.

   Link bán nhiều phân loại (ví dụ nhiều đời CPU, nguồn 650W và 750W) hiện thêm ô **Phân loại (bắt buộc)**: ghi đúng loại bạn chọn. App kiểm theo phân loại đó, dùng nó làm tên hiển thị trong video (sửa được), và nhắc bạn kiểm giá đúng phân loại trên Shopee vì giá trong kho có thể là của loại khác.
   **Không có sản phẩm trong kho, hoặc giá trong kho đã cũ?** Bấm **Tự điền** (cạnh **Chọn từ kho**) rồi nhập **Tên sản phẩm** và **Giá deal** của bạn. Giá nhập tay thay cho giá trong kho, nên bạn cập nhật theo giá Shopee hôm nay. Ô **Link affiliate** (không bắt buộc) nhận link của bạn: bình luận ghim dưới bài đăng sẽ có dòng **Săn tại đây: link**, và trang video không còn báo thiếu link. Sản phẩm tự điền không có ảnh sẵn và không được kiểm tương thích với các món khác; dán ảnh ở cảnh Sản phẩm của trang video sau khi tạo tập. Sửa link sau đó ở ô **Link affiliate** của khối **Khi đăng** trên trang video; bình luận đã đăng sẽ được cập nhật theo. Bấm lại **Chọn từ kho** thì sản phẩm tự điền bị bỏ.
2. **Giá deal**: chọn từ kho thì lấy từ kho, không sửa ở đây (muốn sửa, dùng **Tự điền**); tự điền thì là giá bạn nhập.
3. **Giá tham khảo sàn khác**: nhập tay, vì kho chỉ có một giá. Phải cao hơn giá deal.
4. **Mẫu video**: mặc định **Giống tập trước**, cả bộ một mẫu (tập đầu dùng Mẫu 01). Bấm **Khác tập trước** để tập này đổi bộ màu và kiểu chuyển động, hoặc **Chọn mẫu khác** để chọn một trong 10 mẫu.

Trong danh sách tám món, mỗi tập đã làm có các thẻ trạng thái: **Đã render** hay **Chưa render**, **MP4 cũ** (dữ liệu đã đổi sau lần render), **Giá quá 24 giờ**, **Thiếu tiêu đề** và **Đã đăng**. Thẻ cam là chỗ nên xem trước khi đăng.

Mọi người đều xem được cấu hình, chỉ người tạo mới sửa, chọn sản phẩm hoặc tạo tập.

## Tạo tập
Ô **Tên hiển thị trong video** là tên sản phẩm hiện trong video: để trống thì dùng tên sản phẩm, nhưng **bắt buộc** khi tên có dấu | hoặc dài quá 40 ký tự (ghi rõ phiên bản ứng với giá deal). Bấm **Tạo tập N**. Còn cảnh báo ⚠ thì app liệt kê và hỏi lại: **Vẫn tạo** hoặc **Chọn món khác**. Nút bị khoá khi chưa chọn hoặc nhập sản phẩm, chưa ghi phân loại (khi link có nhiều phân loại), chưa nhập giá tham khảo hoặc giá deal chưa thấp hơn giá tham khảo; lý do ghi ngay bên cạnh nút. App tạo video kiểu “Săn Sale” với dữ liệu điền sẵn: số tập, linh kiện, tên sản phẩm, hai giá, các món đã săn ở những tập trước, mẫu video. **Hook, thông số và phụ đề chỉ là bản nháp ghép từ tên và giá sản phẩm**; bạn đọc lại và sửa ở trang video. Tạo xong app chuyển thẳng sang trang video. Link affiliate của sản phẩm được gắn vào video. Dòng trong danh sách **Cả bộ 8 món** đổi thành tên sản phẩm, giá, trạng thái và **Mở video**. Món chưa có hình vẽ trong khuôn video (VGA, case, nguồn, tản nhiệt) hiện khung trung tính ghi tên linh kiện. Nếu sản phẩm có ảnh trong kho Shopee, video dùng **ảnh thật của sản phẩm** thay cho hình vẽ. Bấm **Render** ở trang video để tạo MP4. **Tập 1** có sẵn cảnh **Intro** trước Hook: cấu hình đầu tiên của nhóm chủ đề dùng bản dài, các cấu hình sau dùng bản ngắn; đổi hoặc tắt ở trang video.

### Lời đọc do Claude viết (tập Build PC kiểu cũ)
Trong hộp thoại **Tạo tập** của video “Săn Sale Build PC” kiểu cũ (từ **Tạo video**), công tắc **Để Claude viết lời đọc** mặc định bật. Sau khi tạo video, Claude viết lời đọc của các cảnh, caption và hashtag theo sổ tay series (8 nhịp, giá nói theo kiểu “hai củ bảy”, một điểm trừ thật). Claude chỉ dùng thông tin bạn đã nhập, nên hãy điền ba ô gợi ý để lời đọc có hồn hơn: **lý do chọn món này**, **một điểm kỹ thuật muốn giải thích**, **nhược điểm thật**. Ô nào để trống thì Claude bỏ ý đó, không bịa. Chữ trên màn hình, ảnh và thời gian các cảnh không đổi. Nếu Claude lỗi, lời đọc mẫu điền sẵn vẫn còn và bạn sửa tay ở trang video. Tắt công tắc nếu muốn dùng lời đọc mẫu và không tốn lượt AI.

Mỗi món có một tập. Muốn làm lại, xoá video của nó rồi bấm **Tạo tập** lần nữa.
