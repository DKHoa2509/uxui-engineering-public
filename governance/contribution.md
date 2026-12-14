# Governance · Contribution · Distribution

Design system là sản phẩm nội bộ có owner, người dùng và lifecycle.

### GOV-001 — MUST — Ownership và quyết định

Repo chỉ định owner (design/engineering), reviewer accessibility/security theo phạm vi; RFC nêu problem, alternatives, contract, impact, test, migration và rollback. Không thay shared token/component âm thầm.

**Verify:** Review RFC, owner approval, change record và release notes.

### GOV-002 — MUST — Versioning theo compatibility

SemVer theo public API và contract đã công bố: breaking → major; backward-compatible addition → minor; compatible fix → patch. Đổi giá trị token có thể breaking nếu làm vỡ layout/contrast/contract; đánh giá visual/behavior impact, không mặc định patch. Deprecation có replacement, thời hạn/alias khi khả thi.

**Verify:** Diff API/tokens, visual regression, consumer test, migration notes, version pin và rollback.

### GOV-003 — SHOULD — Adoption và phân phối

Chọn package/registry hoặc vendored theo repo; pin version, generated assets reproducible, mapping Figma-code nếu dùng. Đo coverage, violations, duplicate, adoption và time-to-ship; không đo số component đơn thuần.

**Verify:** Audit import/dependency, CI drift, consumer feedback, baseline và migration milestones.

### GOV-004 — SHOULD — Review dựa bằng chứng

Feedback nêu điểm mạnh cụ thể, vấn đề/tác động, rule ID hoặc test evidence, đề xuất và quyết định. Severity P0/P1/P2 theo tác động chứ không mặc định mọi lỗi visual P0.

**Verify:** Review artifact và acceptance criteria; ghi unresolved findings.



[Quay về Rulebook](../RULEBOOK.md)
