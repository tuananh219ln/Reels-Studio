# Tải clip dài hơn 60 giây lên một cảnh

**Quyết định.** Clip tải lên cảnh dài hơn 60 giây không còn bị từ chối: app giữ **60 giây đầu** (cắt, không mã hoá lại), như clip
lấy từ link ([decision cũ](../decisions.md): "A linked clip over 60 s keeps its first minute"). Giới hạn 1–60 giây của một clip
(`MAX_CLIP_SECONDS`) và 50 MB không đổi; clip ngắn hơn 1 giây vẫn bị từ chối.

**Vì sao không nâng giới hạn.** Một cảnh chỉ dùng một đoạn ngắn của clip; nâng giới hạn đụng tới dung lượng, thời gian ffmpeg và
khoảng cắt 1–60 giây ở nhiều chỗ. Cần đoạn giữa hoặc cuối của clip dài thì cắt trước bằng "Cắt clip vào kho".
