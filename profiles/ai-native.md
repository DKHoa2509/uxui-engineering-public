# Profile · AI-native / Copilot

[AI interactions](../patterns/ai-interactions.md) là nguồn canonical cho draft/approval; profile chỉ thêm mục tiêu và bối cảnh.

Bổ sung cho mọi profile khi có chat, AI draft, automation hoặc agent. Đọc [AI Interactions](../patterns/ai-interactions.md), [AI-ready design system](../core/ai-readiness.md).

### AIP-001 — MUST — AI trong tác vụ

Draft/suggestion khác dữ liệu confirmed; action policy phân loại read/draft/commit/high-impact, permission per tool, approval/handoff theo rủi ro. Hiện run status và source khi có; cho stop và retry an toàn.

**Verify:** Test prompt injection, missing source, stale quote, unsafe action, permission change, stop, audit.

### AIP-002 — SHOULD — Evaluation và rollout

Đánh giá task success, correction, human takeover, latency/cost, harmful/incorrect outputs; rollout theo feature flag và rollback khi fail threshold. Không khẳng định AI chính xác dựa demo.

**Verify:** Ghi eval run, model/prompt/tool versions, sample, failure slices và release decision.



[Quay về Rulebook](../RULEBOOK.md)
