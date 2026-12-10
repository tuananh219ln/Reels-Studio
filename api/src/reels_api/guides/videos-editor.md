<!-- screen: videos -->
# Hướng dẫn: chỉnh sửa, render và đăng video

Trang một video (`/videos/<số>`) tự cập nhật khi có job chạy và khi đồng đội sửa cùng lúc.

## Video kiểu “Săn Sale” (Build PC hoặc Review đơn)
Video tạo từ một **tập** (không chia cảnh) có trang gọn riêng, không có danh sách cảnh:
- **Một nút cam theo bước.** **Render** tạo MP4 (tập Build PC và Review đơn) (thường vài phút, nút ghi **Đang render…**); sau khi sửa dữ liệu nút thành **Render lại**, và **Đã render** khi MP4 đã khớp dữ liệu. Nếu lần render lỗi, dòng bên cạnh nút ghi lỗi gì. Trong lúc render không sửa được dữ liệu.
- **Tự lưu nháp:** sửa xong khoảng nửa giây thì app lưu, ghi **Đang lưu…** rồi **Đã lưu**. Ô còn trống hoặc giá deal chưa thấp hơn giá tham khảo vẫn được lưu, nhưng khối **Cần xem lại** sẽ nhắc.
- **Cần xem lại:** mỗi dòng nói rõ lỗi gì (giá quá 24 giờ, hook hoặc thông số quá dài, thiếu tiêu đề khi đăng, thiếu link affiliate…). Bấm vào dòng để nhảy tới đúng ô cần sửa.
- **Mẫu đang dùng:** bấm **Đổi mẫu** để chọn một trong 10 mẫu (bộ màu và kiểu chuyển động). Khung xem trước ghi **Chưa render** cho tới khi có MP4.
- **Intro (chỉ tập 1 Build PC):** khối **Intro** nằm trên cảnh Hook, giới thiệu series “săn sale từng món, tự ráp”. Bật/tắt được, chọn **Dài (khoảng 10 giây)** cho video đầu của kênh hoặc **Ngắn (3–5 giây)**, sửa dòng chữ trên cùng. Mỗi nhịp là một cảnh trong danh sách, có ô **Phụ đề**, **Lời đọc** và nút **Nghe** như cảnh khác. Tập 1 mới tạo được bật sẵn; tập 1 làm trước đó thì bật tay. Sửa intro xong phải **Render lại**.
- **Link affiliate (Build PC):** ô **Link affiliate** trong khối **Khi đăng** là link của bạn cho sản phẩm; bình luận ghim dưới bài đăng ghi **Săn tại đây: link**. Để trống thì bình luận chỉ có link của sản phẩm đã gắn trong kho (nếu có). Sửa link thì bình luận đã đăng được cập nhật theo.
- **Giá đổi thì con số trong lời theo (Build PC và Review đơn):** khi bạn sửa **Giá deal** hoặc **Giá tham khảo**, app tự đổi phần trăm giảm, số tiền giảm và hai giá ở dòng nhấn của Hook, thông số, phụ đề và lời đọc. Nó chỉ thay đúng con số cũ (ví dụ 25% thành 30%) và để nguyên phần chữ còn lại bạn đã viết. Ô **Dòng nhấn nói về** dưới ba dòng Hook chọn dòng nhấn là **Phần trăm giảm** (ví dụ 25%) hay **Số tiền giảm** (ví dụ 920K); bấm đổi thì dòng nhấn được làm lại. Dòng nhấn bạn tự gõ thì giữ nguyên khi đổi giá. Nếu còn chỗ nhắc con số không khớp với hai giá, mục cảnh báo của video báo để bạn đọc lại.
- **Đăng bài:** khi đã có MP4 khớp dữ liệu, nút **Đăng bài** hiện cạnh nút Render (đăng ngay hoặc hẹn giờ lên Fanpage của bạn, như video thường); bài đã đăng hiện ngay trong khối **Khi đăng**. Còn mục trong khối **Cần xem lại** (giá quá 24 giờ, thiếu tiêu đề, thiếu link affiliate…) thì bấm Đăng bài sẽ hiện hộp hỏi lại, có thể **Vẫn đăng** hoặc **Quay lại sửa**. Sửa dữ liệu sau khi render thì nút mờ đi cho tới khi bạn **Render lại**, vì MP4 cũ không còn đúng với trang.
- **Tiêu đề khi đăng** khác với **Tên nội bộ** ở đầu trang: tên nội bộ chỉ để bạn tìm video trong danh sách. Tập Build PC tạo từ cấu hình được đặt tên sẵn, ví dụ “Intel · Game · 30tr · Tập 2/8 · CPU i5 14400F”; đổi tên ngắn của sản phẩm thì tên đổi theo, còn tên bạn tự gõ được giữ nguyên.

- **Build PC và Review đơn sửa theo từng cảnh.** Bên phải là thẻ **Chung** (tên hiển thị, giá, giọng, mẫu, tiêu đề khi đăng, nhạc) và danh sách **Các cảnh** theo đúng thứ tự video. Mỗi lúc một cảnh mở; các cảnh khác thu một dòng gồm chữ chính, độ dài và ảnh nhỏ. Bấm một dòng (hoặc ô trong dải cảnh, hoặc phím ↑ ↓) để chuyển cảnh. Bên trái hiện cảnh đang mở; đã render thì trình phát nhảy tới đúng giây của cảnh. Review đơn có thêm cảnh **Đánh giá** (ưu điểm, nhược điểm và mức độ, Dành cho, Không hợp với, điểm) và cảnh **Kết** có hai dòng chữ kêu gọi; mục **Cần xem lại** về ưu, nhược điểm hay điểm đánh dấu chấm vàng ngay trên cảnh Đánh giá.
- **Cần xem lại theo cảnh:** cảnh có vấn đề có chấm vàng trên dải cảnh và trên dòng của nó (chưa tạo giọng, ảnh nhỏ hoặc có thể có watermark, giá quá 24 giờ…).
- **Ảnh cho cảnh Sản phẩm và Tính năng:** bấm **Tìm Google** (từ khoá gợi ý sẵn, sửa bằng ✎; với ảnh sản phẩm chính, Google chỉ hiện ảnh nền trong suốt, nên đỡ phải tách nền), trên trang ảnh chuột phải › **Sao chép hình ảnh**, quay lại bấm **Dán** (hoặc Ctrl+V, kéo thả, **Chọn từ máy**). Link ảnh cũng dán được. Ảnh cạnh ngắn dưới 400 px bị từ chối, dưới 800 px có cảnh báo mờ; tối đa 10 MB. PNG nền trong suốt đặt thẳng lên nền video. Ảnh được lưu thêm vào Kho tư liệu, thư mục tên sản phẩm; ảnh trong kho Shopee không đổi.
- **Shop (Review đơn):** ô **Shop** trong thẻ **Chung** lấy từ sản phẩm lúc tạo video, kèm ô tích mang tên shop. Chỉ khi tích (shop tài trợ, đã booking) cảnh Kết mới có câu “… mình săn được <giá đọc lóng> ở shop <tên shop>, link mình để ở bình luận ghim nhé anh em” (không nói tên sàn vì video đăng cả TikTok); bỏ tích thì video không nhắc shop. Sửa tên shop hoặc giá deal thì câu này đổi theo; câu bạn đã tự viết thì giữ nguyên.
- **Tính năng (cả Build PC và Review đơn):** Build PC tối đa 3, Review đơn tối đa 5; mỗi cảnh một chữ lớn, dòng phụ, phụ đề, lời đọc và một ảnh. Ảnh hoặc clip: nút **Clip (2–4 giây)** mở cửa sổ chọn đoạn (Review đơn: copy **link video TikTok** rồi bấm **Dán**, hoặc Ctrl+V, app tải video về và mở cùng cửa sổ chọn đoạn; link chỉ nhận video công khai, tối đa 50 MB), kéo hai tay của thanh kéo (luôn cách nhau 2–4 giây) và xem đoạn đang chọn chạy lặp, bấm **Cắt và dùng**; clip được cắt, bỏ tiếng, rồi lặp trong cảnh (cảnh Sản phẩm chỉ nhận ảnh). Không có ảnh hoặc clip thì cảnh chỉ có chữ lớn giữa màn; riêng Review đơn thì không render được (xem **Review đơn: viết sao cho đủ** bên dưới). Mũi tên đổi thứ tự: giọng, ảnh và từ khoá đi theo đúng tính năng. Tập làm trước đây vẫn dựng như cũ; thêm ảnh cho một tính năng thì app hỏi rồi chuyển cả tập sang kiểu mới. Review đơn: các cảnh này nằm sau cảnh Giá, trước cảnh **Đánh giá**; Review không có biểu tượng, vùng nhấn hay cảnh “Dành cho” riêng (ô **Hợp với** trong Đánh giá nhanh là phần đó). Video Review nên dài 25–50 giây, ngoài khoảng đó có nhắc trong **Cần xem lại**; từ 60 giây trở lên thì không render.
- **Điểm chỉ (đường chỉ vào bộ phận):** cảnh đã có ảnh thì bên dưới hiện ảnh đó, **bấm vào socket, khe RAM, khối tản…** để đặt chấm; video sẽ kéo đường chỉ tới đúng chỗ. **Bỏ điểm chỉ** để bỏ. Đổi ảnh thì điểm cũ tự mất. Cảnh Sản phẩm chỉ vẽ đường chỉ ở vài mẫu (trang báo khi mẫu đang chọn không vẽ). Cũng nhờ Claude đặt được qua kết nối Reels Studio: “đặt điểm chỉ cho tập này” (Claude xem ảnh rồi đặt, bạn kiểm lại).
- **Dành cho:** mở cảnh, bật công tắc, gõ chip rồi Enter (1–3), thêm dòng lưu ý và phụ đề. Tắt thì video không có cảnh này.
- **Gợi ý footage (Review đơn):** nếu tên sản phẩm thuộc ngành hàng app biết (hiện có bàn phím cơ), đầu khối **Tính năng** có một dòng gợi ý nên quay gì (gõ thử có tiếng switch, rút/cắm switch, vặn núm, đèn RGB trong phòng tối…). Chỉ là nhắc, không chặn render.
- **Review đơn: viết sao cho đủ.** Render bị chặn (mục đỏ trong **Cần xem lại**, bấm Render thì app nói mục đầu tiên) khi: chưa có tính năng nào, một tính năng chưa có ảnh hoặc clip, dưới 3 ưu điểm, chưa có nhược điểm, hoặc video từ 60 giây. Gợi ý viết: **Hook** một điểm gây tò mò kèm giá, tối đa 12 từ, chưa nêu mã sản phẩm; mỗi thông số muốn nói phải có ảnh hoặc clip riêng (không có thì bỏ); **ưu điểm** nói lợi ích ("Pin trâu, cả tuần mới sạc") chứ không chép lại thông số; luôn có ít nhất một **nhược điểm**, chọn **mức độ** nhẹ / vừa / đáng cân nhắc; **Hợp với** và **Không hợp với** (tối đa 2) là nhóm người cụ thể, không viết "mọi người"; phụ đề nói đúng số trong ô giá (1.399.000đ thì viết số đầy đủ hoặc "gần 1,4 triệu"). Những điểm này có nhắc (vàng) trong **Cần xem lại**.
- **Tính năng của Review đơn:** ô **Nguồn ảnh** (tự chụp, shop, hãng) để người duyệt kiểm tra, có ảnh mà chưa ghi nguồn thì được nhắc; tích **Tính năng ăn tiền** (tối đa 2) làm cảnh dài hơn (ít nhất 4 giây) và chữ lớn hơn.
- **Đánh giá và Kết (Review đơn):** cảnh **Đánh giá** (ưu điểm, nhược điểm có mức độ, Hợp với, Không hợp với, điểm) và cảnh **Kết** có giọng riêng. Câu **Đánh giá** tự ghép từ các ô đó nếu bạn không gõ lời đọc riêng; có giọng thì cảnh dài theo giọng và các mục hiện chậm lại cho khớp. Lời đọc cảnh Sản phẩm nên ngắn (tối đa khoảng 6 giây, dài hơn có nhắc: chuyển thông số sang mục Tính năng).
- **Giọng đọc:** bật **Có giọng đọc** ở đầu danh sách **Các cảnh**. Giọng mặc định của series là **Trí Phương** (VieNeu, nam miền Bắc); đổi giọng và tốc độ ở thẻ **Chung**. Mỗi cảnh có hai ô: **Phụ đề** viết chuẩn (“2,9 triệu”, “DDR4”) và **Lời đọc** viết như đọc (“hai củ chín”, “đê đê rê bốn”); để trống ô lời đọc thì đọc đúng phụ đề.
- **Tạo giọng:** bấm **Tạo giọng (n câu)** (Review đơn: **Tạo giọng đọc**) để tạo những câu chưa có; app ghi chi phí ngay dưới (ElevenLabs tính số ký tự; VieNeu không tính). Sửa một câu thì chỉ câu đó được tạo lại. Bấm **Nghe** để nghe thử. Render cũng tự tạo các câu còn thiếu. Giọng ElevenLabs lỗi hoặc hết ký tự thì app đọc bằng Trí Phương và nhắc trong **Cần xem lại**.
- **Độ dài theo giọng:** mỗi cảnh dài bằng độ dài giọng + 0,4 giây (không ngắn hơn độ dài cũ của cảnh), phụ đề sáng dần theo từ đang đọc. Khối ghi độ dài thật của cả video khi mọi câu đã có giọng. Không bật giọng đọc thì video y hệt trước đây.
- **Nhạc nền:** khối **Nhạc nền** chọn bài từ thư viện hoặc tải lên, chỉnh âm lượng; không chọn thì dùng nhạc cài sẵn của mẫu. Có giọng đọc thì nhạc tự nhỏ đi khi đang đọc và lên lại giữa các câu; nhạc ngắn hơn video thì lặp lại, nối mượt, và nhỏ dần 0,8 giây cuối video.
- **Ảnh bìa:** mỗi lần render, app dựng thêm một **ảnh bìa** dọc 9:16: ảnh sản phẩm lớn, dòng hook, giá deal, nhãn Review hoặc Build PC. Ảnh này là thumbnail của video. Hộp **Đăng bài** hiện ảnh bìa ở đầu: Facebook và YouTube dùng đúng ảnh đó; TikTok và Instagram chỉ nhận một mốc thời gian nên lấy khung hook trong video; muốn ảnh bìa này trên TikTok, bấm **Tải ảnh bìa** rồi chọn ảnh đó khi đăng trong app TikTok. Bấm **Đổi ảnh khác** để dùng ảnh của bạn (JPG, PNG hoặc WebP, tối đa 10 MB, app cắt vừa 9:16 từ giữa ảnh). Render lại thì app dựng lại ảnh bìa tự động, ảnh bạn đổi sẽ mất. Không dựng được ảnh bìa thì thumbnail là một khung của hook và video vẫn render bình thường.

## Video “Săn Sale Build PC”: Dựng cảnh
Video Build PC kiểu cũ (tạo trước khi có màn **Cấu hình Build PC** mới) có nút **Dựng cảnh** ở đầu trang. Trước khi bấm:
- Chỉ ba cảnh **sản phẩm**, **tính năng** và **dành cho** cần ảnh; các cảnh còn lại (giá, bảng linh kiện, tiến độ…) là đồ họa thuần, không cần tìm ảnh. Thanh trạng thái “Ảnh” và nút “Lấy ảnh Google” chỉ tính ba cảnh đó.
- Gắn **ảnh sản phẩm** cho các cảnh **sản phẩm**, **tính năng** và **dành cho** (ảnh nền trong càng đẹp); cảnh thiếu ảnh vẫn dựng nhưng khung ảnh để trống.
- Ảnh **PNG tách nền** (nền trong suốt) tìm trên Google rồi dán vào cảnh sẽ được dùng đúng như vậy: ở cảnh **sản phẩm** nó đứng trên bệ hologram và có viền sáng màu nhấn quanh hình. Ảnh có nền (JPG) vẫn dùng được nhưng không có viền sáng.
- Sửa lời đọc nếu cần. Lời đọc được điền sẵn từ dữ liệu của tập.
- Ô **Chữ trên màn hình** của cảnh Build PC chỉ để bạn nhận ra cảnh: video **không vẽ** chữ đó lên hình vì mỗi cảnh đã có chữ đồ họa riêng (giá, tên model, tính năng…). Muốn đổi chữ trong cảnh thì sửa dữ liệu của tập.

Bấm **Dựng cảnh**: app tạo giọng đọc trước (nếu còn thiếu, tốn tiền giọng một lần cho mỗi đoạn), rồi dựng từng cảnh thành cảnh động, lần lượt cảnh này sau cảnh kia. Nút ghi “Đang dựng, còn N cảnh”; trong lúc đó video có một việc đang chạy nên chưa lưu được chỗ khác. Mỗi cảnh dài theo lời đọc của nó, và âm thanh hiệu ứng của mẫu được đặt sẵn lên cảnh (âm thanh bạn tự thêm vẫn giữ).

Nếu một cảnh không dựng được (ví dụ cảnh **tính năng** quá ngắn cho số tính năng), việc dựng dừng lại và báo lý do; sửa rồi bấm **Dựng cảnh** lần nữa, app dựng lại từ cảnh đầu. Sau khi dựng xong, render và đăng như video khác.

## Vị trí chữ, phụ đề và logo
Mọi video dùng chung các mốc này khi bạn chưa tự kéo: **tiêu đề và chữ cảnh** bắt đầu cách mép trên 290 px, **phụ đề** nằm gần mép dưới, **logo** ở góc trên bên phải, phía trên chữ. Cỡ chữ, phông và kiểu chữ vẫn theo cài đặt của video và của nhóm chủ đề.
- **Vùng an toàn** (tab Thiết lập): **TikTok, Facebook** (mặc định) cho bài đăng thường; **Mọi nền tảng** khi đăng cả YouTube Shorts, Instagram hoặc chạy quảng cáo (phụ đề cao hơn, lề phải rộng hơn).
- **Dời logo:** ở thẻ **Logo**, bấm **Vị trí & cỡ**, kéo logo, chỉnh **Cỡ** rồi **Lưu**. **Đặt lại vị trí** đưa về chỗ mặc định. Một vị trí dùng cho cả video; cảnh tiêu đề không có logo. QC nhắc khi logo đè lên chữ.
- **Kéo chữ** như trước (**Vị trí chữ**); chữ luôn được giữ trong vùng an toàn.
- Video đã render giữ nguyên MP4. Render lại thì chữ, phụ đề và logo theo chỗ mới.

## Ảnh chèn full ngang (Video xuyên suốt)
Bật **Ảnh chèn** ở thẻ cảnh: ảnh của cảnh nằm **hết bề ngang khung, ngay dưới chữ**, khoảng trống phía trên bằng phía dưới. Chữ dài thêm dòng thì ảnh tự dịch xuống.
- **Cỡ ảnh** (30–100%): bấm **Full ngang** để về 100%. Ảnh hẹp hơn video thì được bo góc.
- **Khung ảnh:** **Tự động** cắt trên dưới khi ảnh hơi cao hơn chỗ trống (nhiều nhất 20%); ảnh cao hơn nữa thì thu nhỏ cho vừa. **Không cắt** thì luôn thu nhỏ.
- Khi ảnh bị cắt, chọn phần giữ lại bằng thanh **Vị trí cắt** (Trên … Dưới) hoặc **Chỉnh khung**.
- **Lề trên/dưới** mặc định 86 px. Đặt cho cả video ở tab **Thiết lập** › **Hình ảnh**, cho video mới ở **Cài đặt › Thiết lập mặc định**.
- Muốn đặt tay: bấm **Chỉnh vị trí chữ & ảnh chèn** rồi kéo ảnh, hoặc sửa **Mép trên**. Đã đặt tay thì đổi chữ ảnh không nhảy; **Vị trí gốc** đưa về tự căn.
- Cảnh báo vàng hiện khi chữ đặt quá thấp (ảnh không đủ chỗ) hoặc ảnh quá nhỏ (phóng to hơn 2 lần sẽ mờ).
- **Cảnh cuối** cũng nằm full ngang như các cảnh khác. **Ảnh chèn đã bật từ trước** giữ hình vuông; muốn đổi, bấm **Dùng bố cục full ngang**.

## Hiệu ứng (mẫu màu, hạt phim, tự cân sáng)
Mục **Hiệu ứng** nằm dưới **Nhạc nền** (tab **Thiết lập** của video dựng từ cảnh, cột giữa của video MP4 tải lên); mặc định tắt hết, video cũ không đổi.
- **Mẫu màu:** **Chuẩn màu SP** (màu vải đúng, hợp video bán hàng), **Lookbook ấm** (áo dài, đồ truyền thống), **Editorial trong** (đồ công sở, váy sáng), **Vintage film** (hoài cổ, không nên dùng cho clip chốt đơn vì lệch màu sản phẩm). Chọn một mẫu thì **Tự cân sáng** tự bật theo.
- **Tự cân sáng:** đưa từng cảnh tối hoặc sáng về cùng một độ sáng chuẩn, nên các cảnh ra đồng đều. **Làm đều sáng giữa các cảnh** dùng khi một cảnh có chỗ sáng chỗ tối chênh nhiều.
- **Hạt phim** (Nhẹ, Vừa, Rõ) và **Viền tối nhẹ** làm hình bớt "nhựa". Hạt phim làm file xuất nặng hơn một chút.
- Hiệu ứng chỉ phủ lên hình, **chữ giữ nguyên màu**. Bản xem trước trong trình sửa chưa hiện hiệu ứng; xem trên file MP4 xuất ra.
- **Lưu thành kiểu của đội:** lưu bộ hiệu ứng đang dùng với một tên (ví dụ "Áo dài – Hồ Gươm"); video khác chọn kiểu đó là điền sẵn cả bộ. Sửa hoặc xoá kiểu không làm đổi video đã dùng.
- Đổi hiệu ứng thì video báo cần xuất lại.

## Phông chữ của hộp chữ
Tab **Thiết lập** có ô **Phông chữ**: **Be Vietnam Pro** (chữ gốc) hoặc **Bungee** (chữ to, vuông, kiểu game). Áp cho chữ tiêu đề và chữ các cảnh. Muốn cả nhóm (như Sức khỏe) dùng Bungee, chọn ở thẻ **Chữ & phụ đề** của nhóm đó trong Kho kiến thức; video mới của nhóm sẽ bắt đầu bằng phông đó.

## Cỡ chữ gọn của PC Shopee
Chữ gọn (tiêu đề 3 tầng, cảnh 2 tầng) theo mục **Cỡ chữ** ở tab Thiết lập: **Lớn** như cũ, **Vừa** nhỏ khoảng 80%, **Nhỏ** khoảng 65%. Chữ thu nhỏ vẫn giữ mép trên, căn giữa.

## Chữ gọn và kiểu chữ tiêu đề
Mọi nhóm đều chọn được **Chữ cảnh gọn** (2 tầng) và **Bố cục tiêu đề** (3 tầng) ở tab **Thiết lập**, mặc định vẫn là hộp chữ; nhóm PC Shopee bắt đầu bằng chữ gọn. Muốn cả nhóm (như Sức khỏe) dùng chữ gọn, chọn ở thẻ **Chữ & phụ đề** của nhóm. Khi bật, có ô **Kiểu chữ cảnh gọn** và **Kiểu chữ tiêu đề**. Ngoài Neon game và Thương hiệu, có thêm 4 kiểu cụm 2–3 dòng: **Giá neon viền**, **Vàng kim loại**, **Grunge cầu vồng** và **Esports xanh**.
- Chọn kiểu rồi chỉ nhập chữ cho từng dòng (Dòng nhỏ, Dòng chính, Dòng phụ). Dòng dài tự co để không tràn khung.
- Chữ có dấu tiếng Việt vẫn đủ dấu: kiểu dùng phông không có tiếng Việt sẽ tự đổi sang phông thay thế cho cả dòng.
- **Grunge cầu vồng** có thêm hiệu ứng glitch và tối viền trên cảnh tiêu đề; **Vàng kim loại** có thêm ngôi sao lấp lánh. Bỏ tick ô bên dưới ô kiểu chữ tiêu đề nếu không muốn.
- Mở ô chọn kiểu chữ, 4 kiểu mới có ảnh mẫu bên dưới tên. Dòng quá dài tự xuống dòng thay vì thu nhỏ quá mức.
- Đổi kiểu thì bấm **Dựng lại tiêu đề** để video dùng kiểu mới.

## Video "MP4 tải lên": thêm chữ và nhạc
Video dựng sẵn (Muse tải lên, hoặc **Import MP4**) không có cảnh hay thiết lập; trang chỉ có hai việc:
- **Chữ trên video:** bấm **Thêm chữ**, gõ chữ, chọn **Trên / Giữa / Dưới**, giây bắt đầu và **Tắt sau** (mặc định 3 giây; để trống là ở tới hết video). Tối đa 10 dòng. Bọc `*từ*` để tô màu nổi.
- **Xem trước:** chữ hiện ngay trên video đúng như lúc xuất, đúng giây của nó. **Kéo chữ** trên video để đặt chỗ (ô vị trí đổi thành *Đã kéo*; bấm Trên, Giữa hay Dưới để bỏ chỗ đã kéo).
- **Thiết lập chữ:** kiểu hộp chữ, màu chữ, chữ đánh dấu, nền, độ trong, cỡ, dạng chữ, phông và vùng an toàn, như cảnh tiêu đề. Áp dụng cho mọi chữ của video đó.
- **Nhạc nền:** chọn từ thư viện hoặc tải MP3, chỉnh âm lượng và giây bắt đầu của bài. Tiếng có sẵn trong video được giữ, nhạc phát bên dưới.
- **Hiệu ứng** (dưới Nhạc nền): mẫu màu, tự cân sáng, hạt phim, viền tối, như mục “Hiệu ứng” bên dưới. Hiệu ứng chỉ phủ lên hình, chữ thêm vào vẫn giữ màu kiểu; bấm **Xuất video** để áp. Bản xem trước bên cạnh chưa hiện hiệu ứng.
- Bấm **Xuất video**, đợi xong rồi xem ở **Bản đã xuất** (nghe được nhạc ở đây) và **Duyệt**. Sửa chữ, kiểu chữ hoặc nhạc sau đó thì phải xuất và duyệt lại.
- Bỏ hết chữ và nhạc rồi xuất: video trở về đúng file gốc. **Thay MP4** giữ nguyên chữ và nhạc, bạn chỉ cần xuất lại.

## Đầu trang cố định
- Hàng trên: nút **←** (về danh sách video), tiêu đề, trạng thái, ai đang chỉnh sửa; các nút **Chỉnh sửa / Xong**, **⋯**, **Xem trước**, **Render** (nút chính).
- Hàng dưới là **thanh tiến độ**: Kịch bản → Ảnh (số cảnh đã có ảnh hoặc clip) → Render → Đăng → Affiliate → 48 giờ. Dấu xanh là xong, dấu cam là cần xem, đồng hồ xám là chưa tới. Bấm một bước để nhảy tới tab liên quan.
- **QC:** sau khi có MP4, chip QC cho biết video đạt hay còn mục chưa đạt; bấm để xem chi tiết.
- Nút ⌃ thu đầu trang gọn lại; một nhãn nhỏ vẫn cho biết việc cần xem.

## Thẻ ngữ cảnh
Ngay dưới đầu trang: chủ đề, nhóm, người tạo, **Loại nội dung**, cách làm và nơi đã đăng. Video làm từ kế hoạch 30 ngày thì thẻ chỉ hiện một dòng ý tưởng (ngày, nhóm nỗi đau, hook, nỗi đau); bấm **Chi tiết** để xem phần còn lại.

## Video này được làm như thế nào
Thẻ gấp dưới thẻ ngữ cảnh. Khi đóng, một dòng tóm tắt đã cho biết ai viết kịch bản, nguồn giọng đọc và nhạc. Mở ra có hai tab:
- **Cách làm:** ai tạo, lúc nào, bằng cách nào (Muse qua MCP, AI của nhóm, tự viết, nhân bản…), nhóm, **giọng từng cảnh** kèm nguồn (VieNeu, ElevenLabs, Gemini, Google, MP3 tải lên; trộn nhiều nguồn thì có nhãn cam), nhạc, thời gian từ lúc tạo tới lúc render xong, và **dòng thời gian** các job, các bước duyệt và các lần sửa. **Sao chép hồ sơ video** copy cả thẻ thành chữ để dán vào báo cáo hoặc chat.
- **Lịch sử sửa:** mỗi lần sửa video hoặc cảnh (trên web hay qua Claude/Muse): ai sửa, lúc nào, mục nào, cũ → mới. **Hoàn tác** đưa lần sửa đó về giá trị cũ thành một lần sửa mới, không xoá gì. Nếu sau đó đã có người sửa cùng mục, app báo và không đè lên. Giọng đã tạo và MP4 không hoàn tác được: hoàn tác xong thì render lại như mọi lần sửa. Lịch sử bắt đầu từ 26/11/2026; thay ảnh/clip và thêm, xoá, đổi thứ tự cảnh chưa được ghi.

## Tiêu đề
Ô **Tiêu đề** trên danh sách cảnh mở một bảng nhỏ:
- **Chọn 1 tiêu đề gợi ý** của kịch bản, hoặc **tự nhập** rồi bấm **Lưu**: cả hai ghi vào chữ cảnh tiêu đề (5 gợi ý không đổi).
- **Không dùng tiêu đề:** xoá chữ cảnh tiêu đề (chữ cũ được cất lại) và cho duyệt video dù nhóm bắt tiêu đề. Bỏ tick thì chữ cũ quay lại; gõ một tiêu đề mới thì ô này tự bỏ tick.
- Dòng **Trên màn hình sẽ hiện: …** cho biết chữ sẽ hiện. Đổi tiêu đề sau khi render thì cần render lại trước khi duyệt.

## Các cảnh (cột trái)
- Đầu danh sách: số cảnh (**Cảnh tiêu đề + N cảnh**), tổng số giây, số cảnh báo, một nút **Mở tất cả** (đổi thành **Thu gọn tất cả** khi mọi cảnh đã mở) và **Thêm cảnh**. Mỗi dòng cảnh có ảnh nhỏ đánh số (**T** là cảnh tiêu đề), chữ trên màn hình (cảnh không có chữ thì hiện **Lời đọc: …**) và trạng thái ở cuối dòng, chỉ hiện khi cảnh có lỗi hoặc cảnh báo.
- Mỗi cảnh có ảnh hoặc clip, chữ trên màn hình, lời đọc và chuyển động. **Cảnh chưa có ảnh sẽ chặn việc render.**
- Cách có ảnh cho cảnh: tải lên, dán link, lấy từ Kho tư liệu, tìm ảnh kho miễn phí (Pexels, Unsplash, Pixabay…) hoặc ảnh AI.
- Bấm **Chỉnh sửa** để sửa chữ, thứ tự, hiệu ứng và chuyển động của từng cảnh.
- **Cảnh báo của cảnh** nằm gọn trong một hộp vàng, chia theo chỗ cần sửa (Chữ trên màn hình, Lời đọc, Ảnh, Clip…), mỗi nhóm một nút sửa đưa con trỏ tới đúng ô. Từ cấm được gộp trên một dòng **Từ cấm:**. Có từ 3 cảnh báo trở lên thì hộp tự thu gọn thành một dòng "N cảnh báo ở …", bấm vào để mở. Lỗi màu đỏ (chặn render) luôn hiện riêng. Các cảnh báo vàng khác (tổng độ dài, caption, bài viết, Xáo cảnh…) cũng gom vào một hộp như vậy.
- Key giọng đọc có vấn đề (ví dụ key Google không được gọi Text-to-Speech) chỉ báo một lần ở đầu danh sách cảnh, kèm link **Mở AI và nguồn tư liệu**.

## Bảng bên phải: ba tab
1. **Đăng bài:** thẻ trạng thái, xem và tải MP4, **Render lại**, chọn nền tảng (Facebook, Instagram, TikTok, YouTube Shorts) rồi **Đăng ngay** hoặc **Hẹn giờ**. Bên dưới là **Nội dung đăng** (caption có nút "Copy caption + hashtag") và **Hashtag**. Chỉ đăng lên Page của chính bạn.
2. **Bình luận & Sản phẩm:** **Bình luận** ghim (có "Copy ghim", dòng khảo sát), **Bình luận thêm** (tối đa 5), **Bình luận aff tự động** và **Sản phẩm Shopee** (gợi ý của AI, tìm từ Shopee, sản phẩm đã duyệt, hoặc dán link). Link sản phẩm nằm sau bình luận ghim. Facebook không cho app tự ghim bình luận, nên bạn ghim tay.
3. **Thiết lập:** các cài đặt riêng của video này (như giọng đọc, nhạc, chữ và phụ đề), bắt đầu theo cài đặt của nhóm. Đầu tab có công tắc **Giữ media** (xem "Dọn media" bên dưới).

## Nháp TikTok không thấy trong app TikTok
- Nháp nằm ở **Hộp thư** của app TikTok (thông báo hệ thống), không nằm ở mục Bản nháp trên trang cá nhân. Bấm vào thông báo để làm tiếp.
- Ở dòng TikTok của thẻ **Đăng bài**, người đã gửi bấm **Kiểm tra TikTok** để hỏi lại TikTok: đã tới Hộp thư, đã đăng, đang xử lý hay bị lỗi. Bài bị lỗi chuyển sang đỏ và chọn đăng lại được.
- Hộp thư vẫn không có video thì bấm **Gửi lại**. Xem Hộp thư trước để khỏi đăng trùng; TikTok chỉ giữ khoảng 5 nháp đang chờ.

## Cảnh đọc bằng file MP3 tải lên
File MP3 bạn (hoặc Muse qua MCP) tải lên cho cảnh được dùng nguyên: đổi dịch vụ, giọng hay tốc độ không đụng tới nó, chữ lời đọc của cảnh chỉ làm phụ đề, còn **Nghỉ sau lời đọc** vẫn áp dụng.
- Ở tab Thiết lập › **Âm thanh**, app báo video đang đọc bằng file tải lên, hoặc **trộn 2 nguồn giọng** (khi đó dòng cảnh có file mang nhãn "MP3 tải lên"). Mọi cảnh đều dùng file thì ô chọn giọng và tốc độ được ẩn.
- Muốn dịch vụ đọc lại: bấm **Bỏ file** ở cảnh, hoặc người tạo video bấm **Bỏ tất cả file, dùng giọng dịch vụ**.
- Đổi giọng hay tốc độ sau khi đã tạo giọng, app báo số cảnh sẽ đọc lại ở lần render sau (tốn ký tự), kèm nút **Hoàn tác**.

## Render và đăng
1. Đủ ảnh cho mọi cảnh → **Render** (có thể **Xem trước** trước). App dựng MP4 9:16. Thanh **Âm lượng nghe** chỉ chỉnh độ to trên máy bạn; bấm vào thanh rồi dùng phím mũi tên để chỉnh từng 1%.
2. Xem lại MP4 → chọn nền tảng → **Đăng**. Nếu QC đỏ, app hỏi lại trước khi cho đăng.
3. Video Facebook xong thì Page tự viết bình luận ghim và link sản phẩm; bạn ghim tay.
4. Sau 48 giờ, app đọc view, share và so với trung vị của Page.

## Dọn media sau khi đăng
Ổ lưu file của app có hạn, nên khi bật tính năng này, vài ngày (mặc định 30) sau lần đăng cuối, app tự **xoá ảnh, clip, lời đọc và nhạc riêng** của video đã đăng. **MP4, ảnh thu nhỏ và mọi số liệu vẫn giữ**, nên danh sách, thống kê và việc đăng thêm nền tảng không đổi.
- **Không dọn** video chưa đăng, video còn bài hẹn giờ hoặc trong hàng chờ, video đang có người sửa, video thắng (từ 3 lần trung vị của Page) và video vừa được nhân bản hoặc xáo cảnh.
- **Báo trước 3 ngày:** video sắp dọn có dòng "Media sẽ được dọn từ ngày …" ở tab Thiết lập, và bạn nhận nhắc việc 8:00 qua Telegram riêng.
- **Muốn giữ:** mở tab **Thiết lập**, bật **Giữ media**. Làm trước ngày dọn, vì file đã xoá không lấy lại được.
- **Video đã dọn** hiện "Đã dọn media" và không render, nhân bản y hệt, xáo cảnh hay làm bản TikTok được nữa (nhân bản bằng AI vẫn dùng được).

## Khi gặp trục trặc
- **Job lỗi:** nút **Thử lại** ở thẻ lỗi hoặc ở Nhật ký job.
- **"MP4 cũ hơn bản sửa":** bạn sửa cảnh sau lần render cuối, bấm **Render lại**.
- **Đăng thất bại:** hàng nền tảng hiện lý do màu đỏ và nút **Thử lại**.

## YouTube: riêng tư và claim bản quyền
- App tải video lên YouTube ở chế độ **riêng tư**. Hàng YouTube màu cam ghi **"Riêng tư, chưa công khai"** và chưa tính vào "Đã đăng lên X/Y nền tảng". Bấm **YouTube Studio ↗** để mở video và bật công khai.
- **Trước khi công khai**, xem mục Hạn chế / Bản quyền của video trong YouTube Studio. Nhạc nền có thể bị claim Content ID dù có giấy phép miễn phí.
- Gặp claim: ở thẻ Đăng bài bấm **Ghi claim YouTube**, ghi nhạc nào bị claim, ai claim, ngày. Hàng YouTube chuyển đỏ **"Bị chặn (claim)"** và bạn đăng lại YouTube được (ví dụ bản render với nhạc khác). Xử lý xong trong Studio (xoá bài hát, kháng nghị thắng, thay video) thì bấm **Đã xử lý claim**.
- Claim do nhạc nền: vào **Thư viện nhạc**, **Sửa** bài đó, bật **Đã bị claim trên YouTube**. Từ đó không video nào chọn được bài này, kể cả làm nhạc mặc định. Video đã có bài này giữ nguyên: đổi nhạc rồi render lại nếu cần.
