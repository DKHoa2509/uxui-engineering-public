# Authentication, onboarding và account lifecycle

Áp dụng theo profile và feature scope, không ép mọi repo triển khai pattern này.

### AUT-001 — MUST — Xác thực và recovery an toàn

Cho password manager/autofill/paste; khi áp dụng MFA/passkey/SSO phải có recovery và xác minh lại hành động nhạy cảm. Server thực thi session, rate limit, tenant membership và permission; UI không tiết lộ tài khoản tồn tại qua lỗi không phù hợp.

**Verify:** Test login sai, expired session, recovery, keyboard, password manager và server deny; dữ liệu nhạy cảm không xuất hiện trong log.

### AUT-002 — MUST — Tenant và vòng đời tài khoản

Invitation có expiry, role rõ; khi đổi workspace reset selection/cache và tránh cross-tenant leak. Hủy gói, export, xóa tài khoản hiển thị phạm vi, hậu quả, retention và status; không hứa xóa tức thời nếu còn nghĩa vụ lưu trữ.

**Verify:** Test invitation hết hạn, tenant switch với stale request, cancel/delete authorization, export scope và confirm receipt.

### AUT-003 — SHOULD — Onboarding theo tác vụ

Progressive setup, skip bước không thiết yếu, lưu tiến độ; chỉ yêu cầu dữ liệu cần thiết, cho người dùng biết giá trị trước upsell.

**Verify:** Test người mới hoàn thành tác vụ chính, quay lại onboarding và khôi phục phiên.

[Quay về Rulebook](../RULEBOOK.md)
