# Đổi giá thì con số trong lời của tập Build PC đổi theo

**Quyết định.** Trong một tập Build PC, khi sửa giá deal hoặc giá tham khảo, `sansale_price.follow` làm lại các con số lặp lại
hai giá đó: phần trăm giảm, số tiền giảm và hai giá, trong dòng nhấn của Hook, thông số, phụ đề và lời đọc. Chỉ thay đúng con số cũ
bằng con số mới trong một lượt (không thay hai lần), phần chữ người dùng viết giữ nguyên. Phạm vi: chỉ kiểu `sansale-buildpc`;
Review không đổi (cảnh kết của Review vẫn theo `sansale_shop.follow`).

**Dòng nhấn.** Ô "Dòng nhấn nói về" chọn `hook_mode`: `percent` ("25%", không có "?!") hoặc `money` ("920K"); cả hai không có "?!", kể cả dòng nhấn của tập mới tạo.
Chưa chọn thì suy từ dòng đang có (có "%" là phần trăm). Bấm đổi kiểu thì dòng nhấn được làm lại; dòng nhấn đang đúng bằng bản mặc định
của giá cũ thì theo giá mới; dòng nhấn người dùng tự gõ thì giữ nguyên. Một lần sửa có cả dòng hook thì chữ người dùng gõ thắng.

**Cảnh báo.** Còn phần trăm (hoặc con số K ở dòng nhấn) không khớp hai giá hiện tại thì `problems` báo `figure_stale`, không chặn render:
có câu cố ý nhắc số khác.

**Không làm.** Không tự viết lại cả câu (cần AI, và chữ người dùng sẽ mất); không đổi video đã có, vì hai giá chưa đổi thì không có gì chạy.
