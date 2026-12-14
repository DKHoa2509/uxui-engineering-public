# Interaction · Trạng thái, feedback, khôi phục

Mọi tác vụ có trạng thái và contract chuyển trạng thái. Pattern chuyên sâu: [feedback](../patterns/feedback-states.md), [forms](../patterns/forms.md).

### INT-001 — MUST — State machine

Xác định initial, loading, success, empty, error, unauthorized, offline/stale, pending và partial khi có thể xảy ra; không gọi timeout là thất bại chắc chắn khi server có thể đã commit. Chỉ báo success sau xác nhận thích hợp.

**Verify:** Test slow/failed network, empty thật, forbidden, duplicate, unknown outcome; mapping API → UI.

### INT-002 — MUST — Hành động rủi ro

Phân loại reversible/irreversible, phạm vi, quyền và chi phí. Hành động thấp rủi ro có thể dùng undo; rủi ro cao cần preview/confirm hậu quả, lựa chọn an toàn và audit. Không mô tả undo nếu server không hỗ trợ.

**Verify:** Test cancel, deny, partial, retry, undo sau commit, double-click và timeout.

### INT-003 — MUST — Không mất công việc

Giữ input/filter/draft khi retry hoặc quay lại, báo unsaved changes hoặc autosave phù hợp dữ liệu nhạy cảm. Không lưu bí mật vào local storage. Không tự động ghi đè dữ liệu người khác.

**Verify:** Test refresh/back/session expiry/concurrency; xem retention và shared-device logout.

### INT-004 — SHOULD — Feedback vừa đủ

Skeleton khi cấu trúc biết trước, spinner/progress có tên khi cần; không flicker hoặc chặn toàn màn hình nếu có thể làm việc khác. Feedback gần tác vụ, dùng status phù hợp; error nói điều gì xảy ra và bước tiếp theo, không lộ stack trace.

**Verify:** Thử mạng nhanh/chậm; kiểm tra live region, focus, copy lỗi và recovery.

### INT-005 — SHOULD — Navigation và phím tắt

Điều hướng theo kiến trúc thông tin và tác vụ; breadcrumb khi giúp định vị, back giữ context, deep link khi phù hợp. Global search/command palette và Ctrl/Cmd+K là tùy tính năng; không xung đột OS/browser/AT.

**Verify:** Test route, deep link, back/forward, keyboard, long labels và permission change.



[Quay về Rulebook](../RULEBOOK.md)
