# AI-ready design system · Handoff

Khác với UX sản phẩm AI. Tài liệu cho người và agent dùng chung; không bắt buộc MCP, registry, Figma hay llms.txt khi không có consumer.

### AGR-001 — MUST — Agent đọc đúng nguồn

AGENTS.md và DESIGN.md trỏ tới RULEBOOK, repo profile và component contract; agent phải đọc phạm vi liên quan, phân biệt MUST/SHOULD/MAY, không copy ví dụ giả làm dữ liệu thật, không tạo component/token tùy tiện.

**Verify:** Kiểm tra link, profile và registry; reviewer đối chiếu rule ID trong PR.

### AGR-002 — MUST — Verification trung thực

Agent chạy test liên quan, ghi command, kết quả, môi trường và `NOT_RUN`; không tự tuyên bố đạt accessibility, deploy, review hoặc test người dùng nếu chưa thực hiện.

**Verify:** Review test log/artifact và diff; fail CI nếu validator fail; approval do owner thực hiện.

### AGR-003 — SHOULD — Machine-readable contract

Duy trì token typed, rule-index, component registry/contract và ví dụ. Handoff design-code có mapping component/state/token; version hóa source và generated output.

**Verify:** Build reproducible, kiểm tra drift, review visual diff và compatibility.

### AGR-004 — MAY — Distribution tùy nhu cầu

Package, component registry, Figma Code Connect, MCP read-only hoặc llms.txt dùng khi consumer cần; MCP phải giới hạn quyền và nguồn, không expose secrets hoặc tenant data; không tạo để chạy theo điểm.

**Verify:** Kiểm tra consumer, auth/scope, version pin, docs và fallback nếu tool không có.



[Quay về Rulebook](../RULEBOOK.md)
