# Phòng Muse: giám đốc, nhân viên và Page (bước 1)

Lịch sử thiết kế, không cập nhật theo code. Quyết định: [2026-12-02-departments](../../decisions/2026-12-02-departments.md).

**Mục tiêu:** giám đốc lập một phòng, thêm 5 muse làm nhân viên, gán mỗi muse tối đa 2 Page và xem 5 thẻ nhân viên.

## Dữ liệu (migration 0154)
- `departments` (`id`, `name`, `created_by_id`, `created_at`).
- `users.department_id` (một người một phòng, `ON DELETE SET NULL`), `users.is_director`.
- Không đổi `fanpages`: "muse có 2 Page" là `fanpages.owner_id`.

## Quyền
- Giám đốc: tạo, đổi tên, xoá phòng; thêm, bớt nhân viên; gán Page; xem mọi phòng. Cờ đặt bằng `python -m reels_api set-director <email>`.
- Nhân viên: chỉ thấy thẻ của mình.
- Thành viên trong phòng giữ tối đa 2 Page, kiểm tra khi giám đốc gán và khi bấm "Nhận Page này". Người ngoài phòng không bị giới hạn.
- Giám đốc chỉ gán Page chưa có chủ; Page đã có chủ thì chủ cũ nhả ra trước (Shopee và TikTok của Page gắn với chủ).

## API (`/api/departments`)
`GET`, `POST`, `PATCH /{id}`, `DELETE /{id}`, `POST /{id}/members` (người có sẵn hoặc tạo mới), `DELETE /{id}/members/{user}`, `POST /{id}/members/{user}/pages`. `/api/me` thêm `is_director`, `department_id`.

## Web
Trang `/muse`: mỗi nhân viên một thẻ (tên, email, 2 Page kèm chấm token, số video làm/render/hẹn/đăng), nút "+ Thêm nhân viên" và "Gán Page". Mục menu hiện cho giám đốc và thành viên có phòng.

## Các bước sau (chưa làm)
2. Tên tùy chỉnh và email của kết nối MCP (`mcp_connections.label`, `last_used_at`).
3. Giao việc: bảng việc, tool MCP "Liệt kê việc của tôi" và "Cập nhật việc", Telegram nhắc người, nút "Giao việc sửa".
4. Sơ đồ theo Page với trạng thái token và % sử dụng muse.

Cổng duyệt giữ nguyên là tắt ([2026-11-27](../../decisions/2026-11-27-review-gate-off.md)); không thêm người duyệt.
