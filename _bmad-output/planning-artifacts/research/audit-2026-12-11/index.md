# Audit uxui-engineering v4.0.0-alpha.1 — chỉ mục và phát hiện đầu-cuối

- Ngày: 2026-12-11 · Commit: `a1e18fb` · Nhánh: `main`
- Cách làm: 5 agent audit độc lập theo domain (chạy thử trên bản sao / thư mục tạm) + một lượt đầu-cuối do agent điều phối tự chạy.
- Quy ước ID: mỗi phát hiện có ID ổn định, PRD/kiến trúc/epics trích theo ID này.

## Tệp trong thư mục này

| Tệp | Domain | ID |
|---|---|---|
| `lifecycle.md` | Giao dịch ghi file: init/install/update/rollback/uninstall, khoá, journal, ZIP | `LC-01..LC-19`, `LC-U1..U5` |
| `mcp-verifier-release.md` | MCP server, verifier, context resolver, release builder | `MV-01..MV-20`, `MV-U1..U5` |
| `tests-ci-packaging.md` | Test, build tools, CI/CD, đóng gói, vệ sinh repo | `TP-01..TP-20`, `TP-U1..U5` |
| `skills-adapters.md` | 18 skill, workflow contracts, adapter Claude/Codex/Gemini/Antigravity | `SA-01..SA-20`, `SA-U1..U5` |
| `content-tokens.md` | Rulebook, metadata rule, token, contrast, consumer mẫu | `CT-01..CT-23`, `CT-U1..U5` |
| `index.md` (tệp này) | Đầu-cuối trên project Next.js tạm + tài liệu lệch thực tế | `E2E-01..E2E-08`, `DOC-01..DOC-07` |

Nguồn bổ sung cho PRD: `../target-repo.md` (khảo sát repo consumer thật, ID `TR-*`).

## Số liệu nền (đã chạy 2026-12-11)

- `pytest tests/test_v4_suite.py`: 12/12 pass, 18 giây (macOS arm64, CPython 3.13.17).
- `uxui verify --package --json`: PASS, exit 0 — 127 rule (77 MUST / 49 SHOULD / 1 MAY), 359 token nền, 12 mode, 1.092 phép kiểm contrast (thấp nhất 3,6222), 55 hàng WCAG, không drift.
- Kích thước: `uxui_cli/lifecycle.py` 1.146 dòng, `tests/test_v4_suite.py` 645, `uxui_cli/mcp_server.py` 384, `tools/build_skills.py` 368, `uxui_cli/main.py` 344.

## Phát hiện đầu-cuối (project tạm: Next 16 + React 19 + Tailwind 4, `src/app/page.tsx` + `src/app/globals.css`)

### E2E-01 — `verify` trả NOT_RUN cho cả project khi có một file TypeScript/JSX
- Mức: critical (giá trị cốt lõi) · Vị trí: `tools/lint_consumer.py:19` (`UNSUPPORTED_EXT`), `:128`
- Lỗi: gặp `.jsx/.tsx/.vue/.svelte/.scss/.sass/.less/.styl/.ts` trong `sourceRoots` là ném `Unavailable`, dừng cả lượt; file CSS bên cạnh có lỗi rõ ràng cũng không được kiểm.
- Bằng chứng (đã chạy): `uxui verify --scope full --json` → `status NOT_RUN`, `exitCode 3`, `error "Unsupported source adapter: src/app/page.tsx"`, `checkedFiles []`.
- Cách sửa: adapter theo từng đuôi file; đuôi chưa hỗ trợ báo `UNSUPPORTED` cho riêng file đó, phần còn lại vẫn kiểm. Công sức: L (gồm adapter JSX/TSX + Tailwind).

### E2E-02 — Project chỉ có CSS thì FAIL vì bắt buộc có cả HTML
- Mức: high · Vị trí: `tools/lint_consumer.py:157` (`require(count_css and count_html, …)`)
- Bằng chứng (đã chạy): bỏ `page.tsx`, giữ `globals.css` có `#ff0000`, `13px`, `outline:none` → `FAIL`, `"Required CSS/HTML adapter scanned zero files; cannot PASS"`, 0 issue được liệt kê.
- Cách sửa: yêu cầu «ít nhất một file thuộc adapter đã cấu hình», không ép cặp CSS+HTML. Công sức: S.

### E2E-03 — `init` và `doctor` không cảnh báo khi adapter không dùng được
- Mức: high · Vị trí: `uxui_cli/lifecycle.py` (init), `uxui_cli/context.py:81-95` (detect_stack)
- Bằng chứng (đã chạy): `detectedStack.frameworks = [next, react, tailwindcss]`, `unsupportedExtensionsForCssHtmlAdapter = [.tsx]`, nhưng config vẫn ghi `adapters: ["css-html"]`; `doctor` trả `status HEALTHY`, `findings []`. Host `gemini` được cấu hình nhưng không có trên máy cũng không thành finding.
- Cách sửa: `init` chọn adapter theo stack phát hiện hoặc dừng với lý do; `doctor` báo `ADAPTER_UNUSABLE`, `HOST_NOT_AVAILABLE`. Công sức: S.

### E2E-04 — Lọc rule theo `--task` hỏng với tiếng Việt và khớp chuỗi con
- Mức: high · Vị trí: `uxui_cli/context.py:155-177`
- Bằng chứng (đã chạy, profile `saas-erp-crm`): task `nút` → 0 rule; `thiết kế bảng dữ liệu` → 17 rule, không có `TBL-*`; `sửa nút bấm form đăng nhập` → 16 rule gồm `PERF-001..004`, `OPS-001`, `TBL-004` (do `form` ⊂ `performance`/`format`); `button` → 3 rule.
- Cách sửa: khớp theo token nguyên từ có chuẩn hoá Unicode + bảng từ khoá Việt/Anh theo nhóm rule; task không khớp gì thì trả lỗi rõ. Trùng với `MV-10`, `SA-01`, `CT-12`. Công sức: S–M.

### E2E-05 — Không rule nào được đánh dấu kiểm tự động
- Mức: high · Vị trí: `rule-index.json`, `governance/rule-metadata.json`
- Bằng chứng (đã đếm): `method`: 69 `manual`, 58 `mixed`, 0 `automated`. Linter chỉ phát ra `FND-001` và `A11Y-005` (`tools/lint_consumer.py:66,162`). Chi tiết ở `CT-03`.

### E2E-06 — Context trả cho agent quá nặng, nhiều văn mẫu
- Mức: medium · Vị trí: `uxui_cli/context.py:248-271`
- Bằng chứng (đã đo): `uxui context --json` không truyền task = 114.821 byte; có task = 20–26 KB; trường `evidence` chỉ có 1 giá trị duy nhất trên mọi rule. Trùng `MV-09`, `CT-04`.

### E2E-07 — `init` chép 289 file (2,8 MB) và ba bản sao skill giống hệt
- Mức: medium · Bằng chứng (đã chạy): `vendor/` 2,8 MB; `.claude/skills`, `.agents/skills`, `.gemini/skills` mỗi nơi 18 `SKILL.md` giống nhau. Trùng `SA-12`, `SA-13`.

### E2E-08 — Luồng tốt đã xác nhận
- Dry-run ghi 0 file; `init --apply` lần hai không tạo diff; `uninstall --apply` giữ file skill khách đã sửa, gỡ đúng managed block trong `CLAUDE.md`, để lại thư mục rỗng (`LC-10`).

## Tài liệu lệch thực tế

- **DOC-01** `docs/v4-verification-report.md` ghi «L-01..L-16 PASS»; `LC-01..LC-04` là phản ví dụ cho L-02, L-03, L-10, L-11, L-12.
- **DOC-02** `docs/compatibility.md` ghi Claude `MANIFEST_PASS`, Codex `ADAPTER_GENERATED`, Antigravity `ADAPTER_VALIDATED`; thực tế hai marketplace không cài được (`SA-03`, `SA-04`), manifest Antigravity không có code nào đọc (`SA-05`).
- **DOC-03** README và `adapters/mcp/README.md` gọi MCP là «strictly read-only»; `MV-01` cho thấy `uxui_verify` chạy mã của project được kiểm.
- **DOC-04** 112 check trình duyệt và 52 case `V-01..V-20` không chạy trong CI (`TP-08`); `tools/mutation_tests.py` là hồi quy âm, không phải mutation testing (`TP-09`).
- **DOC-05** `docs/SPEC.md` ghi «Proposed for review; not implemented», «No MCP service in MVP», thư mục `cli/`; `docs/PLAN.md` để `AG-01..AG-08` là `NOT_RUN`. Code thật đã có CLI ở `uxui_cli/` và MCP server.
- **DOC-06** Phiên bản v3 còn ở `package.json:3`, `RELEASE.md:1`, `RULEBOOK.md:1`, `tokens/README.md:1`, 11 SVG trong `images/`, footer hai consumer (`TP-05`, `CT-13`).
- **DOC-07** `governance/audit-register.md` còn 1 `OPEN` (AUD-53 license) và nhiều `PARTIAL` của v3 chưa được đối chiếu lại ở v4.

## Chưa kiểm

- Hành vi thật trên Windows (chỉ suy từ code: `LC-19`, `MV-14`, `TP-17`).
- Gemini CLI (không có trên máy); kích hoạt skill trên host thật (live eval `NOT_RUN`).
- Các link `w3.org` (trả 403 cho bot).
