# Cảnh Intro cho tập 1 của Săn Sale Build PC

**Quyết định.** Tập 1 của mỗi cấu hình có cảnh Intro trước Hook, render trong khuôn Remotion (`remotion/sansale/src/Intro.tsx`),
theo spec và demo đã duyệt ngày 08/12/2026. Dữ liệu ở `episode.intro` (`on`, `variant` long/short, `header`, `captions`); lời đọc
đi cùng cơ chế `voice.lines` với các khoá `intro1`, `intro2`, `intro3`, `intro`. Không nhắc tên sàn (video đăng cả TikTok).

**Ai có intro.** Chỉ `tap == 1` và `on`. Tạo tập 1 từ cấu hình thì bật sẵn: cấu hình đầu tiên của nhóm chủ đề (id nhỏ nhất) dùng
bản dài, cấu hình sau dùng bản ngắn. Video cũ không có khối `intro` thì không đổi gì, kể cả dấu vân tay render.

**Không có intro thì video giống hệt trước.** Trong khuôn, intro chỉ là một độ lệch cộng vào mọi mốc từ Hook trở đi; lệch bằng 0
thì hình và tiếng trùng từng byte với bản trước (đã so `Mau01` và `Features-TufB760M`).

**Nhạc cài sẵn vào Hook đúng pha.** Intro làm Hook lệch khỏi lưới nhịp, các cú đập cũ chồng lên đỉnh nhạc khác và bản dài ra
−0,4 dBTP (QC cần ≤ −1). Vòng đầu của bài cài sẵn bắt đầu trước 0 để từ Hook trở đi nhạc giống video không intro: −1,7 dBTP.
`postfx.sh` giữ nguyên ([đỉnh tiếng](2026-12-07-sansale-audio-peak.md)).

**Theo mẫu và không theo mẫu.** Màu lấy từ mẫu của tập; chữ lớn luôn là Bungee; gạch ngang "MUA CẢ BỘ?" luôn đỏ. Phụ đề dùng
đúng component của các cảnh khác. Mốc giờ, cỡ chữ, vị trí và độ nảy lấy từ nguồn demo `intro10.html` (nhận sau lần làm đầu);
chuyển cảnh sọc sang Hook cũng theo demo (màu chủ đạo và tím đen), các cảnh sau giữ chuyển cảnh của mẫu. Mũi tên và ngôi sao vẽ
bằng SVG vì image worker không có ký tự đó. Ảnh thu nhỏ của video vẫn lấy ở Hook, không lấy ở intro.

**MCP.** Không thêm công cụ mới: `update_sansale_features` nhận `intro`, `update_sansale_voice` nhận các khoá `intro*`; tập khác
tập 1 trả `intro_only_episode_1`.
