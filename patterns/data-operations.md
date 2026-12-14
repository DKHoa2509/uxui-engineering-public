# Import · Export · Workflow · Audit

Dành cho sản phẩm quản trị, dữ liệu nhạy cảm hoặc tác vụ nhiều bước.

### OPS-001 — MUST — Import có preview

Nêu format/schema/limit, sample file synthetic; validate mapping và preview, báo lỗi theo dòng/cột, quyết định all-or-nothing hay partial, dedup và idempotency. Không commit trước khi user biết phạm vi.

**Verify:** Test encoding/locale, invalid headers, duplicate rows, large file, partial failure/retry.

### OPS-002 — MUST — Export đúng quyền

Nêu scope/filters/cột/định dạng, thời gian tạo, queued/progress/download expiry; kiểm tra authorization tại generate và download, không log file contents; CSV injection được xử lý.

**Verify:** Test quyền đổi giữa request/download, large export, expiry, formula escaping.

### OPS-003 — MUST — Workflow và audit

Status transitions có role/guard, owner, next action; approval tách requester/approver khi yêu cầu, audit before/after phù hợp privacy; history có timezone và source. Không để client tự chuyển state ngoài contract.

**Verify:** Test invalid transition, approval reject, concurrent approval, revoked permission, audit visibility.



[Quay về Rulebook](../RULEBOOK.md)
