# Exceptions · Xung đột · Severity

MUST là điều kiện gate trong phạm vi áp dụng; SHOULD là default có thể thay đổi với lý do; MAY tự chọn. Profile không được hạ MUST của Core hoặc chuẩn/pháp luật áp dụng.

### EXC-001 — MUST — Thứ tự ưu tiên

Luật/chính sách bảo mật và accessibility bắt buộc áp dụng (sàn bắt buộc: luật, chính sách của Host, Rule `SEC-*`, mọi Rule `A11Y-*` và mọi Rule có ánh xạ WCAG) > Luật dự án (`projectRules` trong `design.config.json`; không đổi kết quả verify) > các Rule còn lại của Framework: Core MUST > Profile/Pattern MUST tương thích > default SHOULD theo profile > MAY. Nếu MUST xung đột, dừng phần liên quan và yêu cầu owner quyết định; không tự chọn. WCAG exception đúng criterion khác exception nội bộ.

**Verify:** Ghi rule ID, scope, lý do, nguồn và phê duyệt; không tự tuyên bố conformance khi vi phạm.

### EXC-002 — MUST — Ngoại lệ có hạn

MUST nội bộ chỉ exception có owner, lý do, tác động, mitigation, test, deadline và tracking; không được miễn nghĩa vụ luật/contract/WCAG đã cam kết. SHOULD lệch ghi trong PR khi có ảnh hưởng; MAY không cần duyệt riêng nếu trong policy.

**Verify:** Audit exception register, expiry, reviewer, ticket và retest; expired không hợp lệ.

#### Sổ ngoại lệ mà `uxui verify` đọc

File JSON ở `paths.exceptions` của `design.config.json` (mặc định `governance/exceptions.json`), là một mảng. Mỗi mục có một trong hai dạng, ví dụ:

```json
[
  {
    "id": "EX-001",
    "ruleId": "FND-001",
    "checkId": "css-design-values",
    "glob": "src/legacy/*.css",
    "value": ["13px", "#ff0000"],
    "reason": "Legacy checkout, rewritten in Q3",
    "owner": "Checkout lead",
    "reviewer": "Design lead",
    "expires": "2027-03-31",
    "mitigation": "No new use; contrast checked by hand",
    "ticket": "UX-123"
  },
  {
    "id": "EX-002",
    "ruleId": "FND-001",
    "file": "src/app.css",
    "property": "padding",
    "value": "13px",
    "reason": "Optical alignment of the hero",
    "owner": "Web lead",
    "reviewer": "Design lead",
    "expires": "2027-03-31",
    "mitigation": "Reviewed at 320 and 1440 px"
  }
]
```

- **Theo Check** (`checkId`, `glob`): nhận Issue của Check và Rule đó trên các file khớp `glob`. `ticket` bắt buộc; `value` (chuỗi hoặc mảng) bắt buộc với `css-design-values` và `raw-literal-sweep`.
- **Theo khai báo** (`file`, `property`, `value`): chỉ nhận giá trị độ dài thô của đúng khai báo CSS đó; `ticket` không bắt buộc.

Điều kiện; vi phạm là `EXCEPTION_INVALID` (exit 2, `invalidException` nêu mục và điều kiện):

- Không trộn hai dạng, không có trường lạ, `id` không trùng; mọi trường của dạng đó là chuỗi không rỗng.
- `reviewer` khác `owner`.
- `expires` là ngày `YYYY-MM-DD`, tối đa 365 ngày kể từ ngày chạy, tính theo ngày UTC trên mọi máy. Hết hạn: mục không còn hiệu lực và run là `FAIL` (`EXCEPTION_EXPIRED`).
- `ruleId` không thuộc sàn bắt buộc (EXC-001) và phải là Rule mà một Check tĩnh kiểm; `checkId` phải là Check của Rule đó.
- `glob` không được khớp toàn bộ file UI của một App scope; `file` phải nằm trong phần được kiểm.

Còn mục có hiệu lực thì run cao nhất là `NO_NEW_ISSUES` (`EXCEPTIONS_ACTIVE`), không phải `PASS`.

### EXC-003 — MUST — Release gate và severity

P0: mất dữ liệu, unauthorized disclosure, giao dịch sai nghiêm trọng, critical path không thể dùng; stop release. P1: task quan trọng bị cản trở hoặc requirement MUST fail; fix trước release trừ exception hợp lệ cho nội bộ. P2: vấn đề nhỏ/SHOULD; backlog theo risk. NOT RUN không được đánh PASS; N/A có lý do.

**Verify:** Triage bằng reproduction, scope, evidence, owner; release decision ghi rõ remaining risk.



[Quay về Rulebook](../RULEBOOK.md)
