# Profile · Booking & Services

[Commerce & booking](../patterns/commerce-booking.md) là contract canonical cho slot/giá/xác nhận.

Chọn khi đặt lịch, tư vấn, dịch vụ. Mobile/comfortable mặc định; ba bước là mẫu không phải giới hạn. Đọc [Commerce & booking](../patterns/commerce-booking.md), [Forms](../patterns/forms.md).

### BKG-001 — MUST — Lịch thật và thời gian

Chọn service/provider/location/date/slot theo năng lực, timezone rõ. Availability backend, hold expiration nếu có, waitlist/walk-in chỉ nếu thật, tránh lời hứa xác nhận sai.

**Verify:** Test no slots, slot contention, timezone, cancellation/reschedule, receipt và reminders opt-in theo quy định.

### BKG-002 — SHOULD — Đo booking completion

Đo completed/attempted, time-to-book, no-show, lỗi và số lần hỏi lại; không dùng 3 bước làm KPI. Chỉ hỏi thông tin cần cho dịch vụ.

**Verify:** Quan sát người mới/cũ, long labels, mobile và offline recovery.



[Quay về Rulebook](../RULEBOOK.md)
