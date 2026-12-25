# Profile · SaaS / ERP / CRM

Chọn khi người dùng xử lý dữ liệu, nghiệp vụ, inbox nhiều lần. Desktop/compact 36px và body 14px có thể là mặc định; comfortable/touch khi thích hợp. Đọc [Table](../patterns/data-table.md), [Dashboard](../patterns/dashboard.md), [Realtime](../patterns/realtime.md), [Data operations](../patterns/data-operations.md).

### ENT-001 — MUST — Workspace theo vai trò

Tenant/branch/team context rõ, list/detail/draft, saved views và quyền theo action; route/refresh không lộ dữ liệu. Table/filter/bulk/export có scope, audit, server validation.

**Verify:** Test role/tenant switching, direct API, draft, multi-tab, filters, batch partial và latency.

### ENT-002 — MUST — CRM messaging

Conversation có channel, customer identity/scope, ownership, unread, sync status, draft, message delivery state (queued/sent/delivered/failed chỉ khi provider báo), retry an toàn. Không nhầm sent với read; channel policy/consent theo API hiện hành, không hard-code window ngoài integration contract.

**Verify:** Test simultaneous agents, handoff, retry, provider outage, revoked token, dedup, failed attachment và no permission.

### ENT-003 — MUST — ERP integration

Nguồn master record, mapping IDs, sync timestamp, pending/failed/conflict; giá/stock/customer không merge giả. Không cho AI hay CRM override ERP authority ngoài quy trình có quyền.

**Verify:** Test stale, partial sync, duplicate mapping, missing entity, conflict và reconciliation.

### ENT-004 — SHOULD — Đo năng suất

Đo time-to-task, error/rework, first response, resolution, batch latency và p95 nghiệp vụ theo baseline; không áp SEO cho private app. Mobile hỗ trợ tác vụ cam kết, không buộc toàn bộ power features giống desktop.

**Verify:** Test đại diện vai trò, keyboard shortcuts, 1000+ rows, mobile fallback và RUM.

### ENT-005 — SHOULD — Mục tiêu mật độ nhìn thấy

Màn xử lý danh sách nhiều giờ mỗi ngày khai số dòng thấy trọn mong muốn ở cỡ cửa sổ người dùng thật hay dùng, và đo lại khi đổi giao diện. Con số do sản phẩm chọn từ việc cần so sánh trên màn, không có mức chung. Muốn thêm dòng thì giảm khung, đệm và nút có nền trước; không giảm cỡ chữ hay vùng chạm (`CMP-007`, `A11Y-003`).

**Verify:** Đo `rowsWhole`, `rowHighest` và `firstRowAt` bằng `testing/density-probe.md` với dữ liệu có hàng cao nhất; ghi cỡ cửa sổ, số đo trước và sau cạnh mục tiêu.



[Quay về Rulebook](../RULEBOOK.md)
