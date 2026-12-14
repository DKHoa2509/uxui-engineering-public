# Notification & activity

Áp dụng theo profile và feature scope, không ép mọi repo triển khai pattern này.

### NTF-001 — MUST — Thông báo có nguồn và quyền

Mỗi event có type, time, actor/source, state và deep link được kiểm quyền; read/unread không đồng nghĩa nghiệp vụ completed. Dedup theo event ID; thông báo quan trọng tồn tại đến khi xử lý.

**Verify:** Test retry/duplicate, permission revoked, stale/deleted target, read/unread nhiều tab và screen reader.

### NTF-002 — SHOULD — Preferences và mức ưu tiên

Phân biệt operational critical, action required, FYI; tùy chọn kênh, quiet hours và tần suất khi áp dụng; không ẩn cảnh báo an toàn bắt buộc.

**Verify:** Test mute/category preferences, timezone quiet hours và không gửi trùng; review notification volume.

[Quay về Rulebook](../RULEBOOK.md)
