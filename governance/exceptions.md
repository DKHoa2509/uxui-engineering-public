# Exceptions · Xung đột · Severity

MUST là điều kiện gate trong phạm vi áp dụng; SHOULD là default có thể thay đổi với lý do; MAY tự chọn. Profile không được hạ MUST của Core hoặc chuẩn/pháp luật áp dụng.

### EXC-001 — MUST — Thứ tự ưu tiên

Luật/chính sách bảo mật và accessibility bắt buộc áp dụng (sàn bắt buộc: luật, chính sách của Host, Rule `SEC-*`, mọi Rule `A11Y-*` và mọi Rule có ánh xạ WCAG) > Luật dự án (`projectRules` trong `design.config.json`; không đổi kết quả verify) > các Rule còn lại của Framework: Core MUST > Profile/Pattern MUST tương thích > default SHOULD theo profile > MAY. Nếu MUST xung đột, dừng phần liên quan và yêu cầu owner quyết định; không tự chọn. WCAG exception đúng criterion khác exception nội bộ.

**Verify:** Ghi rule ID, scope, lý do, nguồn và phê duyệt; không tự tuyên bố conformance khi vi phạm.

### EXC-002 — MUST — Ngoại lệ có hạn

MUST nội bộ chỉ exception có owner, lý do, tác động, mitigation, test, deadline và tracking; không được miễn nghĩa vụ luật/contract/WCAG đã cam kết. SHOULD lệch ghi trong PR khi có ảnh hưởng; MAY không cần duyệt riêng nếu trong policy.

**Verify:** Audit exception register, expiry, reviewer, ticket và retest; expired không hợp lệ.

### EXC-003 — MUST — Release gate và severity

P0: mất dữ liệu, unauthorized disclosure, giao dịch sai nghiêm trọng, critical path không thể dùng; stop release. P1: task quan trọng bị cản trở hoặc requirement MUST fail; fix trước release trừ exception hợp lệ cho nội bộ. P2: vấn đề nhỏ/SHOULD; backlog theo risk. NOT RUN không được đánh PASS; N/A có lý do.

**Verify:** Triage bằng reproduction, scope, evidence, owner; release decision ghi rõ remaining risk.



[Quay về Rulebook](../RULEBOOK.md)
