# Security, Privacy và Data Integrity UX

UI chỉ trình bày quyền và trạng thái; bảo mật, giao dịch và phân quyền phải được server/service cưỡng chế. Đây không thay threat model hay review pháp lý.

### SEC-001 — MUST — Authorization thực

Deny-by-default, least privilege, kiểm tra quyền server cho từng object/action/tenant, kể cả export/search/AI. Không xem hidden/disabled UI là security. Không lộ tên, số lượng hoặc dữ liệu hạn chế qua lỗi và cache.

**Verify:** Test direct URL/API, quyền ngang/dọc, tenant khác, revoked permission và session hết hạn.

### SEC-002 — MUST — Validation và idempotency

Client validation hỗ trợ UX; server validation là nguồn quyết định. Mutations nhạy cảm dùng idempotency/dedup theo contract, kiểm tra giá/stock/quyền/version tại commit; request timeout có reconcile trước retry, không double charge/send.

**Verify:** Test click lặp, retry, replay, race, timeout-after-commit và lỗi validation server.

### SEC-003 — MUST — Privacy by design

Chỉ thu thập dữ liệu cần; mask PII phù hợp, log tối thiểu, retention và deletion có owner. Session recording/analytics không ghi password, token, nội dung nhạy cảm; consent và quyền theo yêu cầu pháp lý/sản phẩm. Không đưa PII thật vào prompt/test/screenshot.

**Verify:** Kiểm tra telemetry, URL, logs, local storage, exports, screenshots, third parties; dùng synthetic fixtures.

### SEC-004 — MUST — Session và recovery

Giải thích session expired và re-auth; giữ bản nháp an toàn khi có thể, không giữ secrets trên shared device. Không hiển thị chi tiết kỹ thuật nhạy cảm. Hành động high-risk cần xác nhận/re-auth theo threat model, audit server.

**Verify:** Test logout, timeout, browser back, shared POS, stale permission, reauth và audit correlation.

### SEC-005 — MUST — Integrity và concurrency

Optimistic UI chỉ khi rollback/reconcile được; giao dịch quan trọng hiển thị pending/confirmed/unknown đúng trạng thái. Phát hiện write conflict bằng version/ETag hoặc cơ chế tương đương; cho reload/merge, không silently overwrite. Phiên bản gửi đi là phiên bản lúc mở hoặc nạp lại biểu mẫu, không lấy từ dữ liệu tự tải nền. Audit bất biến phù hợp nghiệp vụ.

**Verify:** Test hai người sửa, dữ liệu tải nền đổi khi biểu mẫu đang mở, out-of-order events, reconnect, rollback, partial batch, reconciliation.



[Quay về Rulebook](../RULEBOOK.md)
