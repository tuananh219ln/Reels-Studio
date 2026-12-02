<!-- screen: competitors -->
# Hướng dẫn: Clone video đối thủ, lời đọc Whisper và đánh dấu đã làm

Ở trang **Phân tích đối thủ**, nút **Clone** của mỗi video mở hộp "Clone video" và tạo một video "Tự viết" của bạn. Bình thường kịch bản dựng từ **caption**. Bấm **Whisper** thì kịch bản dựng từ **lời đọc** trong video, giữ nguyên từng chữ. Cả hai cách đều không dùng AI của nhóm và không tốn phí.

## Các bước
1. Mở rộng một kênh, bấm nút **Clone** ở video muốn làm lại (video phải có caption).
2. Bấm **Whisper** cạnh ô Kịch bản. Máy bạn tải phần âm thanh, chép lời rồi xóa file âm thanh. Thường mất khoảng một phút; giữ hộp mở.
3. Đọc lại **Tiêu đề** và **Kịch bản**, sửa chỗ nghe sai. Tiêu đề là câu đầu của **caption gốc** (video không có caption thì là câu nói đầu tiên), mỗi câu hoặc mỗi mục "1, 2, 3…" được đọc là một cảnh, tối đa 12 cảnh.
   Whisper chép xong là **tự lưu nháp**. Sửa gì thêm thì bấm **Lưu nháp**; mở lại hộp Clone của video đó sẽ thấy bản đã lưu, cả nhóm dùng chung (người lưu sau ghi đè). Muốn bỏ bản nháp để xem lại bản theo caption thì bấm **Dùng bản theo caption**.
4. Chọn **Nhóm chủ đề**, bấm **Tạo video**. Ảnh, clip và giọng đọc làm ở trang video.

Video nói tiếng nước ngoài thì kịch bản ra đúng tiếng đó: app không dịch.

## Bản Whisper để đưa cho Claude, Muse
Chép lời xong, hộp Clone có mục **Bản Whisper**: Link, Tiêu đề, Kênh, Thời lượng, Lượt xem, Ngôn ngữ, Caption, Lời đọc và Lời đọc theo mốc thời gian. Bấm **Sao chép** để dán cho trợ lý, hoặc **Tải .txt**. Claude kết nối Reels Studio cũng tự đọc được khi xem chi tiết video đối thủ, để viết kịch bản hoặc prompt dựng video.

## Dựng bằng Muse
Trong hộp Clone, dòng **Cách dựng** chọn **Dựng trong tool** (chia cảnh, dựng như thường) hoặc **Dựng bằng Muse**. Mỗi nhóm chủ đề nhớ cách dùng lần gần nhất.

1. Chọn nhóm, **Dựng bằng Muse**, bấm **Whisper**, rồi **Lưu**. Video hiện nhãn **Chờ Muse** (tích ô **Chờ Muse** để chỉ xem các video này).
2. Nhắn Claude: "Viết prompt Muse cho các video đang chờ Muse." Claude đọc Bản Whisper và lưu prompt. Bạn cũng tự dán vào ô **Prompt Muse** được.
3. Nhắn Muse: "Dựng các video đang chờ và tải lên." Muse tải MP4 kèm mã video đối thủ, app tạo video đúng nhóm và gắn nhãn **Đã clone**.
4. Xem video, **Duyệt**, rồi hẹn giờ đăng. App không đăng khi chưa duyệt.

Mốc thời gian trong Bản Whisper chỉ để tham khảo nhịp. Dặn trong prompt: tạo giọng đọc từng câu trước, mỗi cảnh dài đúng bằng câu giọng của cảnh đó, chữ và hình hiện cùng lúc câu bắt đầu.

## Biết video nào đã làm
- Video nhóm đã làm có nhãn **Đã clone**. Rê chuột để xem ai làm, ngày nào, cho nhóm nào; bấm nhãn để mở video mới nhất.
- App tự nhận video tạo bằng nút **Clone**, và video tạo cách khác nếu **nguồn kịch bản** có link Facebook của video gốc. Nhờ Claude tạo video thì dặn "ghi link video gốc vào source_note".
- Không tự nhận được (làm ngoài app, quên ghi link) thì bấm nút **dấu tích** ở video đó: nhãn **Đã làm** hiện ra. Bấm lại để bỏ.
- Tích **Chưa làm** để chỉ xem video chưa ai làm.
- Cả nhóm thấy chung. Xóa video đã clone thì nhãn của video đó cũng mất.

## Caption của kênh tiếng nước ngoài
Facebook có thể tự dịch caption sang tiếng của tài khoản phụ. Từ tiện ích **1.9.1**, lúc quét tiện ích chuyển về bản gốc trước khi đọc. Video đã quét trước đó chỉ đổi khi **quét lại**. Vẫn thấy bản dịch thì tắt tự dịch ở tài khoản phụ, hoặc bấm **Whisper** khi clone để lấy lời đọc.

## Cài đặt trên máy (một lần)
Nút Whisper chỉ hiện trên máy có tiện ích Reels Studio **từ phiên bản 1.9.0**, và chỉ chạy được khi máy đó đã cài Whisper.

1. Máy cần một thư mục Whisper (ví dụ `E:\whisper`) có môi trường Python `.venv` đã cài `openai-whisper`, `torch`, `yt-dlp`, và đã cài FFmpeg.
2. Trong thư mục mã nguồn Reels Studio, chạy trong PowerShell:
   `powershell -ExecutionPolicy Bypass -File api\scripts\install-whisper-host.ps1 -WhisperDir E:\whisper`
3. Vào `chrome://extensions`, bấm tải lại tiện ích Reels Studio, rồi tải lại trang.

Không cần mở cửa sổ Whisper: Chrome tự gọi mỗi khi bạn bấm.

Chương trình Whisper được cập nhật (như lần thêm tiêu đề theo caption) thì cập nhật mã nguồn rồi **chạy lại bước 2**.

## Khi có lỗi
| Thông báo | Cách xử lý |
| --- | --- |
| "Máy này chưa cài Whisper cho tiện ích" | Làm bước 2 và 3 ở phần Cài đặt. |
| "Không tải được âm thanh từ Facebook" | Mở link xem video còn công khai không. Nếu còn, cập nhật `yt-dlp` trong thư mục Whisper. |
| "Whisper đang chép một video khác" | Đợi video trước xong. |
| "Whisper không chép được lời video này" | Thử lại; nếu vẫn lỗi thì clone theo caption. |
| "Lời đọc quá dài để tạo một video" | Chọn video ngắn hơn, hoặc tự dán một phần lời vào ô Kịch bản. |
