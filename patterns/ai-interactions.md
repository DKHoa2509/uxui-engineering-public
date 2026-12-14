# AI UX · Copilot và Agent

Quy tắc nội bộ cho sản phẩm có AI; không phải tiêu chuẩn chứng nhận. Phân biệt nội dung AI tạo, dữ liệu hệ thống và hành động đã commit.

### AIU-001 — MUST — Minh bạch và kiểm soát

Thông báo đúng khi nội dung/gợi ý do AI tạo; không giả người hoặc xác nhận dữ liệu chưa kiểm chứng. Nêu nguồn/timestamp khi có, thiếu nguồn nói rõ; uncertainty không tạo % confidence tùy tiện. User có thể sửa, bỏ, regenerate và báo lỗi.

**Verify:** Test hallucination, missing/stale source, sensitive topic; không hiển thị fake citations.

### AIU-002 — MUST — Generation lifecycle

State queued/generating/partial/done/failed/cancelled; stop khi hỗ trợ, nêu rõ stop có hủy backend hay chỉ dừng hiển thị. Draft chưa gửi, giữ nội dung người dùng, retry không gửi trùng. Streaming không flood AT; announce trạng thái phù hợp.

**Verify:** Test stop, disconnect, timeout, regenerate, keyboard và screen reader.

### AIU-003 — MUST — Action authorization và approval

Tool/action chỉ theo quyền server của actor, tenant, policy và allowlist; high-impact action (gửi hàng loạt, tiền, xóa, thay đổi quyền) có preview đối tượng/payload, confirm hoặc policy pre-approval có giới hạn, audit và recovery. Prompt/output/untrusted retrieved content không được cấp quyền hoặc thực thi lệnh tự động.

**Verify:** Test prompt injection, unauthorized tool call, changed permission, stale confirmation, replay, partial result.

### AIU-004 — MUST — Human handoff và audit

Có cách chuyển cho người, dừng automation và xem trạng thái/runs/actions; phân biệt draft, approved, executing, committed, failed. Lưu audit tối thiểu với actor, approval, outcome, correlation, version; tránh log PII hoặc chain-of-thought không cần.

**Verify:** Test escalation, pause, human override, task conflict, failure và audit permission.

### AIU-005 — SHOULD — Quality và evaluation

Eval theo task: correctness, groundedness, action success, harmful/incorrect suggestions, correction rate, latency/cost, handoff. Tập test synthetic hoặc có quyền, red-team theo threat model, regression khi model/prompt/tool đổi; không tối ưu acceptance rate bằng ép user tin AI.

**Verify:** Ghi dataset/version, rubric, baseline, threshold, failure slices và rollout/rollback.

_Illustration withheld pending provenance review: AI draft và human approval._

[Quay về Rulebook](../RULEBOOK.md)
