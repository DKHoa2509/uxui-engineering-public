# Offline, undo và định dạng dữ liệu

Áp dụng theo profile và feature scope, không ép mọi repo triển khai pattern này.

### REC-001 — MUST — Offline và trạng thái commit

Không coi queued/offline là committed; hiển thị last sync, conflict, retry idempotent, hạn chế thao tác không thể bảo đảm an toàn khi offline. Giữ draft theo policy dữ liệu.

**Verify:** Test mất mạng trước/sau commit, resume, concurrent update; không tạo transaction trùng.

### REC-002 — SHOULD — Undo và lịch sử

Undo cho hành động đảo ngược được, xác nhận rủi ro cho irreversible. Audit log không thể bị xóa bởi undo giao diện; phân biệt undo local draft với compensation server.

**Verify:** Test undo hết hạn, quyền thay đổi, server failure và history.

### REC-003 — MUST — Ngày, giờ, số và tiền

Lưu instant/timezone và currency code theo contract; hiển thị Intl/localization, không parse chuỗi hiển thị làm nguồn chính thức. Đơn vị, làm tròn, kỳ và thời gian dữ liệu phải rõ.

**Verify:** Test midnight/timezone, locale vi-VN, rounding, số âm, empty/zero và tổng server.

[Quay về Rulebook](../RULEBOOK.md)
