# Review rubric — ARCHITECTURE-SPINE uxui-engineering v4 (2026-12-11)

Reviewer: rubric walker độc lập (Good-spine checklist trong `bmad-architecture/references/reviewer-gate.md`).
Đã đọc: `ARCHITECTURE-SPINE.md` (trọn), `prd.md` (trọn), `addendum.md` (trọn), `research/tech-verification-2026-12-11.md` (phần Host), mã `uxui_cli/constants.py`, `verifier.py`, `lifecycle.py` (khoá, journal, commit, hằng đường dẫn), `ownership.py` (đầu file), `mcp_server.py` (danh sách tool, import), `release_builder.py`, `context.py` (import, runtime root), `main.py` (lệnh, đường lỗi), `tools/verify.py`, `tools/lint_consumer.py`, `tools/common.py`, `tools/build_tokens.py`, `tools/mutation_tests.py` (đầu file, lời gọi), `templates/ci/uxui-verify.yml`, `schemas/design.config.v2.schema.json`, `schemas/lock.schema.json`, `pyproject.toml`.
Chưa kiểm: `lifecycle.py` phần init/update/rollback chi tiết (dòng 510–1146), `tests/test_v4_suite.py`, thư mục `adapters/`, các workflow CI.

## Verdict

Spine có xương sống đúng (paradigm rõ, đường ống ghi AD-6, mô hình tin cậy AD-4, dấu vân tay AD-12) nhưng **chưa an toàn để giao cho epic**: sơ đồ phụ thuộc AD-1 mâu thuẫn với mã hiện có (MCP/CLI không còn đường hợp lệ tới status, doctor, skills, tokens), quy tắc đọc Journal alpha.1 của AD-7 giữ nguyên lỗ `LC-05`, AD-13 khoá mọi lời gọi git vào `verify` trong khi `release` và `lifecycle` cũng cần git, và một loạt điểm phân kỳ mà người dùng nêu (định dạng file mới, hình dạng facts, registry Check↔Rule, chuyển `tools/` sang package mà không phá Bộ hồi quy âm, vị trí Runtime) chưa được cố định.

Tổng: 3 critical, 12 high, 14 medium, 9 low.

## Critical

### C1 — AD-1 + sơ đồ: MCP và CLI mất đường tới chức năng đang có
- **Vị trí:** AD-1, sơ đồ mermaid đầu tiên, AD-17.
- **Vấn đề:** Sơ đồ chỉ cho `mcp → verify, context` và `cli → lifecycle, verify, context, release`; AD-1 còn cấm `mcp` import `lifecycle`. Mã hiện có: `mcp_server.py` dòng 25–27 import `project_doctor`, `project_status` từ `lifecycle` và phục vụ tool `uxui_status`, `uxui_doctor`, `uxui_skills_list`, `uxui_skill_read`, `uxui_tokens`, resource `uxui://skills`, `uxui://config`. `main.py` có lệnh `skills list` (thuộc `hosts`), `rules` (thuộc `rules`), và FR-23 thêm lệnh xuất token (thuộc `tokens`), FR-52 thêm lệnh ghi Baseline. AD-17 lại đòi «mỗi tool MCP gọi đúng hàm dịch vụ mà lệnh CLI tương ứng gọi» — không thể khi cạnh không tồn tại. Hai epic (MCP R1 và lifecycle R1) sẽ chọn lệch: một bên thêm import trái luật, bên kia nhân đôi logic status/doctor vào `context`.
- **Đề xuất:** Tách phần chỉ đọc của vòng đời thành facade riêng và cập nhật sơ đồ. Rule đề xuất: «`lifecycle` công bố hai barrel: `lifecycle` (Lệnh ghi) và `lifecycle.inspect` (status, doctor, đọc Lock/Ownership manifest, không ghi). `mcp` được import `verify`, `context`, `lifecycle.inspect`, `hosts`, `rules`, `tokens`; không import `lifecycle` (barrel ghi) hay `release`. `cli` được import mọi package miền và miền nền. Test đồ thị import coi `lifecycle.inspect` là package riêng.» Thêm cạnh tương ứng vào mermaid.

### C2 — AD-7: đọc Journal không phiên bản «như alpha.1» giữ nguyên lỗ `LC-05`
- **Vị trí:** AD-7 câu «Journal không có trường phiên bản được đọc như định dạng alpha.1».
- **Vấn đề:** Journal alpha.1 (`lifecycle.py` dòng 141–182, 437–445) có `touchedFiles` gộp, không tách tạo mới/bị thay; phục hồi alpha.1 **xoá mọi đường dẫn trong `touchedFiles` không có preimage** (dòng 163–165). Kẻ tấn công chỉ cần ghi `.uxui/transactions/active.json` không có trường phiên bản, liệt kê `README.md` → bị đọc như alpha.1 → `README.md` bị xoá. Đây chính là hệ quả kiểm được của FR-5 («Journal giả liệt kê `README.md` → exit 4»), đồng thời FR-5 yêu cầu «Journal hợp lệ do alpha.1 để lại được phục hồi đúng». Spine không nói «hợp lệ» là gì. Thêm nữa, trạng thái alpha.1 có `VENDOR_SWAPPED`, `VENDOR_REMOVED` (uninstall) nhưng danh sách trạng thái v2 không có trạng thái gỡ Runtime nào.
- **Đề xuất:** Rule đề xuất: «Journal không có `journalVersion` chỉ được phục hồi theo chế độ hạn chế: khôi phục file có preimage; một đường dẫn không có preimage chỉ bị xoá khi nó nằm trong tập đường dẫn Framework sở hữu được suy độc lập với Journal (thư mục Runtime, `.uxui/`, thư mục Projection của Host trong cấu hình, file có trong Ownership manifest preimage hoặc hiện tại). Mọi đường dẫn khác → dừng, `BLOCKED`, Reason code `UNTRUSTED_JOURNAL`, chỉ tới `uxui repair`. Ánh xạ trạng thái alpha.1: `VENDOR_SWAPPED`, `VENDOR_REMOVED` ≡ `RUNTIME_SWAPPED`. Journal v2 thêm thao tác `RUNTIME_REMOVED` cho uninstall.» Thêm test hồi quy `LC-05` cho cả Journal không phiên bản.

### C3 — AD-13 khoá git vào `verify`, mâu thuẫn AD-18 và FR-55
- **Vị trí:** AD-13 «Một module trong `verify` sở hữu mọi lời gọi git»; AD-18; AD-2 «tiến trình con duy nhất là `git`».
- **Vấn đề:** `release` phải đọc `git ls-files`/`git archive` ở commit đang build (AD-18, FR-16), `lifecycle` phải biết đích có bị `.gitignore` phủ (FR-55 «Đích bị `.gitignore` phủ → kế hoạch cảnh báo» → `git check-ignore`), và FR-19 đòi `release build` ngoài checkout dừng rõ. Theo sơ đồ, `release` và `lifecycle` không được import `verify`. Ba epic sẽ tự gọi `subprocess` git theo ba cách (chính điều AD-13 muốn ngăn).
- **Đề xuất:** Tách «chạy git» khỏi «ngữ nghĩa Scope». Rule đề xuất: «`kernel.git` là nơi duy nhất khởi chạy tiến trình con: nhận danh sách tham số, luôn `-z`, `core.quotepath=false`, timeout từ cấu hình, trả bytes; đường dẫn giải mã UTF-8 rồi chuẩn hoá NFC. Ngữ nghĩa Scope `changed`/`staged` nằm trong `verify.scope`; `release` và `lifecycle` gọi `kernel.git` cho việc riêng. Test cấm `subprocess` ngoài `kernel.git`.»

## High

### H1 — AD-10: hình dạng facts và chỗ hiểu class Tailwind chưa cố định
- **Vị trí:** AD-10, AD-11, AD-14.
- **Vấn đề:** «facts chuẩn hoá: khai báo style, token class, phần tử kèm thuộc tính, vị trí» chỉ là danh sách loại, không phải hợp đồng. Epic CSS (tái cấu trúc `lint_consumer.py`, hiện trả Issue chuỗi cho HTML, dict cho CSS) và epic TSX (R2) sẽ chọn lệch: adapter TSX trả chuỗi class thô hay đã tách token? Ai hiểu `bg-[#123456]`, `/50`, `hsl(var(--x) / <alpha-value>)`: adapter, Check, hay `tokens`? Đọc tĩnh `tailwind.config.*` bằng tree-sitter (AD-11) nằm ở `verify/adapters`, nhưng theme của nó phải vào `tokens` (AD-14) — mà `tokens` không được import `verify`.
- **Đề xuất:** Rule đề xuất: «Facts là dataclass bất biến định nghĩa ở `verify.facts`, bốn loại cố định: `StyleDecl(property, value_raw, span)`, `ClassToken(token, origin: className|merge-call|apply, span)`, `Element(tag, attrs, span)`, `Unresolved(reason, span)`; `span` = (file, line, column, endLine, endColumn, text). Adapter chỉ tách token class, không diễn giải. Diễn giải class Tailwind thành (tiện ích, giá trị, độ mờ) nằm trong `tokens.tailwind`; đọc tĩnh cấu hình Tailwind nằm trong `tokens.tailwind_config`, dùng chung bộ parser cung cấp bởi `kernel` hoặc một package nền `parsing` được cả `tokens` và `verify` import.» Thêm package/cạnh vào sơ đồ.

### H2 — Registry Check↔Rule: hai nguồn và sai tầng
- **Vị trí:** Structural Seed (`rules/ … registry Check`), AD-10 («Check khai … danh sách Rule ID»), AD-15, FR-45.
- **Vấn đề:** Seed đặt registry Check trong `rules`, nhưng Check sống ở `verify/checks` và `rules` không được import `verify` → `rules` không liệt kê được Check. FR-45 đòi «mỗi Rule ghi rõ phần nào do máy kiểm bằng Check nào» → metadata Rule là nguồn thứ hai của cùng ánh xạ, trái AD-15 «một nguồn».
- **Đề xuất:** Rule đề xuất: «Nguồn duy nhất của ánh xạ Check↔Rule là khai báo trong module Check (`CHECK_ID`, `RULE_IDS`, `FACT_KINDS`). Registry là `verify.checks.REGISTRY`. Trường `checks` của chỉ mục Rule do generator sinh từ registry (`tools` → `verify`); sửa tay trường này trong nguồn rulebook bị CI từ chối. `rules` chỉ đọc chỉ mục đã sinh.» Bỏ «registry Check» khỏi seed của `rules`; thêm cạnh `tools → verify`.

### H3 — Verify gói và logic generator không có nhà
- **Vị trí:** AD-2, AD-15, Capability map (không có dòng Verify gói), FR-19, FR-38, FR-44, FR-47.
- **Vấn đề:** `tools/verify.py --mode package` hiện làm kiểm drift file sinh, contrast toàn bộ mode, SVG, WCAG worksheet bằng cách import `build_tokens`, `build_rule_index`, `lint_consumer`. FR-19 đòi `uxui verify --package` chạy trên wheel sạch; AD-2 nói `tools/` chỉ còn generator lúc build và package không import `tools/`. Vậy kiểm drift (phải tái dựng file sinh) chạy bằng gì trong wheel? Hai epic (R1 packaging, R1 verify) sẽ chọn lệch: chép lại logic generator vào `verify`, hoặc để Verify gói chỉ chạy trong checkout.
- **Đề xuất:** Rule đề xuất: «Logic sinh nằm trong package miền (`tokens.build`, `rules.build_index`, `hosts.build`); mỗi `tools/*.py` là lớp vỏ ≤ 40 dòng chỉ phân tích tham số và gọi hàm package. Verify gói nằm ở `verify.package`, gọi các hàm build ở chế độ so sánh (không ghi) trên dữ liệu `frameworkdata`. Kiểm drift so với git chỉ chạy khi có checkout; trên wheel nó so với digest trong Artifact manifest.» Thêm cạnh `verify → hosts` nếu Verify gói kiểm Skill.

### H4 — Chuyển `tools/*.py` sang package mà không phá Bộ hồi quy âm và consumer cũ
- **Vị trí:** AD-2, Deferred («Thứ tự tách `lifecycle.py`»), không có mục migration.
- **Vấn đề:** `tools/mutation_tests.py` import trực tiếp `build_tokens`, `verify`, `lint_consumer`, `install`, `release_gate`, gán đè `bt.TD`, `vf.TD`, và chạy `vendor/rulebook/tools/verify.py` (dòng 36, 80, 126). PRD §7.1 bắt FR-38 đi trước các FR sửa đường verify để Bộ hồi quy âm canh hành vi cũ. Khi logic chuyển vào package, toàn bộ bộ này vỡ import trước khi kịp canh. Ngoài ra `release_builder.py` đóng `CONSUMER_TOOLS` (verify.py, lint_consumer.py, install.py…) vào Runtime, và `templates/ci/uxui-verify.yml` chạy `python vendor/rulebook/tools/verify.py` — consumer alpha.1 có CI này sẽ hỏng ngay khi `update` gỡ `tools/` khỏi Runtime.
- **Đề xuất:** Rule đề xuất: «Bộ hồi quy âm gọi verifier qua một cổng ổn định duy nhất (`python -m uxui_cli verify … --json`, khẳng định trên `status`/`reasonCode`), không import module nội bộ; việc chuyển cổng này làm trước mọi thay đổi đường verify. Trong R1, `tools/verify.py` và `tools/lint_consumer.py` thành shim gọi package cho tới khi Bộ hồi quy âm đã chuyển. `update` lên alpha.2 gỡ `vendor/rulebook/tools/` như Managed file, thay mẫu CI managed bằng bản gọi Bản cài CLI; bản sao mẫu CI không managed được `doctor` báo `LEGACY_RUNTIME_EXEC`.»

### H5 — Vị trí và nội dung Runtime chưa quyết; AD-8 tự mâu thuẫn
- **Vị trí:** AD-8 («Trạng thái của Framework chỉ nằm dưới `.uxui/` và thư mục home do cấu hình chỉ định»), FR-31, FR-55, NFR-3, NFR-8.
- **Vấn đề:** Runtime hiện ở `vendor/rulebook` (`lifecycle.py` dòng 66, `context.py` dòng 125, `main.py` dòng 298) — không nằm dưới `.uxui/`. «Thư mục home» đọc được là thư mục home người dùng, trái NFR-3. FR-55 cho người dùng chọn chỗ đặt Baseline/Token bridge/sổ ngoại lệ nhưng spine không nói Runtime có di chuyển được không, và Runtime chứa gì (FR-31 bỏ Host adapter, file sinh lớn; AD-2 bỏ mã). Epic lifecycle và epic hosts/packaging sẽ chọn lệch.
- **Đề xuất:** Rule đề xuất: «Runtime nằm ở `paths.runtime` trong cấu hình, mặc định `vendor/rulebook` (giữ alpha.1); đổi giá trị đi qua đường ống AD-6 như một lần chuyển Runtime. Runtime chỉ chứa dữ liệu theo danh sách khai ở `frameworkdata` (rulebook, chỉ mục Rule, token đầu ra cần lúc chạy, schema, Skill nguồn); không `.py`, không Host adapter. Trạng thái Framework nằm dưới `.uxui/`, thư mục Runtime, thư mục Projection, và các đường dẫn khai trong `paths`; không gì ngoài gốc Consumer repo trừ thư mục tạm hệ thống.» Bỏ cụm «thư mục home».

### H6 — Định dạng các file lưu mới chưa có hợp đồng
- **Vị trí:** Consistency Conventions («File lưu trên đĩa»), AD-4, AD-8, AD-9, AD-12, AD-14; không AD nào.
- **Vấn đề:** Quy ước chỉ cố định mã hoá JSON. Chưa cố định: Baseline (FR-52), Token bridge (FR-51, do người dùng viết), Trust catalog (AD-4), Ownership manifest v2 (addendum LC-U4: thêm Host đã chiếu, thư mục do Framework tạo, số cặp marker; hiện `schemaVersion: 1`), Lock v2 (cần `runtimeTrust`? Kênh `dev`?), sổ ngoại lệ v2 (FR-25 mở cho mọi Rule + glob; hiện `lint_consumer.py` dòng 48–50 chỉ nhận `FND-001`, trường cố định). Hai epic (R2 Baseline, R3 SARIF; R1 lifecycle, R2 hosts) sẽ đặt tên trường, phiên bản và cách nâng cấp khác nhau.
- **Đề xuất:** Rule đề xuất: «Mỗi file lưu có trường `schemaVersion` số nguyên và JSON Schema ở `schemas/<tên>.v<n>.schema.json`, sở hữu bởi đúng một package: Lock, Ownership manifest, Journal → `lifecycle`; Trust catalog, Artifact manifest → `frameworkdata`; Baseline, sổ ngoại lệ → `verify`; Token bridge → `tokens`; cấu hình → `config`. Bộ đọc nhận mọi phiên bản trước; bộ ghi chỉ ghi bản mới nhất và chỉ trong đường ống AD-6 (hoặc lệnh ghi được khai ở H7). Trust catalog là JSON dòng-thêm: `{schemaVersion, entries:[{version, channel, manifestSha256, addedAt}]}`.»

### H7 — Lệnh ghi ngoài danh sách sáu lệnh không có quy tắc
- **Vị trí:** AD-6 («Mọi Lệnh ghi»), AD-16, PRD §3 (Lệnh ghi = init, install, update, rollback, uninstall, repair).
- **Vấn đề:** FR-52 (ghi/cập nhật Baseline, ghi lại toàn bộ), FR-23 (xuất token thành preset/`@theme`/module TS — nếu ghi vào repo), FR-35 (lệnh bật hook) đều ghi vào Consumer repo nhưng không phải «Lệnh ghi» theo từ vựng. AD-16 nói lệnh bật hook đi qua AD-6, còn Baseline và xuất token thì im lặng → epic verify sẽ ghi Baseline thẳng, epic tokens ghi thẳng, NFR-3 «lệnh chỉ đọc ghi 0 byte» bị mơ hồ.
- **Đề xuất:** Rule đề xuất: «Mọi lệnh ghi một byte vào Consumer repo hoặc là Lệnh ghi đi qua AD-6, hoặc là lệnh ghi-đơn-file khai trong bảng `kernel.WRITE_COMMANDS` (Baseline, xuất token) dùng ghi nguyên tử của `kernel`, có `--dry-run` mặc định và từ chối ghi đè Unmanaged file. Không lệnh nào khác được gọi hàm ghi.» Cập nhật PRD §3 nếu đổi từ vựng.

### H8 — AD-16 không giữ được FR-31 với Host đọc nhiều thư mục; file hướng dẫn chưa cố định
- **Vị trí:** AD-16, FR-31, FR-32, FR-35.
- **Vấn đề:** `research/tech-verification-2026-12-11.md` dòng 137–138 ghi Cursor đọc `.agents/skills` **và** `.claude/skills`; VS Code Copilot cũng đọc `.claude/skills` (thư mục Copilot còn «chưa kiểm trực tiếp»). Theo AD-16, cấu hình Claude + Cursor tạo hai bộ Projection mà Cursor thấy cả hai — đúng tình huống FR-31 hệ quả 2 cấm. Spine cũng không cố định file hướng dẫn mỗi Host (hiện `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`; R4 thêm `.github/copilot-instructions.md`, Cursor rules) → FR-32 «không nạp hai lần» không có luật. Consumer alpha.1 đã có `.gemini/skills` (`lifecycle.py` dòng 77, 1000); spine cấm tạo nhưng không nói gỡ.
- **Đề xuất:** Rule đề xuất: «Projection được chọn bằng một hàm thuần `hosts.plan_projection(hosts) → tập thư mục` sao cho mỗi Host đọc đúng một bộ: nếu một Host trong cấu hình đọc cả `.claude/skills` và `.agents/skills`, chỉ tạo `.claude/skills` và ghi lý do vào kế hoạch. Mỗi Host có đúng một file hướng dẫn mang Managed block, khai trong bảng của `hosts`; Host đọc nhiều file hướng dẫn nhận block ở đúng một file. `update` gỡ `.gemini/skills` cũ như Managed file theo FR-2.» Ghi thư mục Copilot là `[ASSUMPTION]` đến khi kiểm.

### H9 — Envelope của spine phá hình dạng alpha.1 mà không nói
- **Vị trí:** Consistency Conventions dòng Envelope, AD-5.
- **Vấn đề:** Envelope alpha.1 (`verifier.py` dòng 203–222) để `checkedFiles`, `issues`, `runtimeRoot`, `error`… ở cấp gốc, không có `envelopeVersion`, `command`; đường lỗi (`main.py` dòng 328, 335) trả `status: "ERROR"`. Spine đặt dữ liệu dưới `result` và nói «thêm trường là tương thích» — nhưng chuyển trường cũ vào `result` là thay đổi phá vỡ với script/CI đang đọc `issues`. Tập trạng thái PRD §3 chỉ định nghĩa cho verify; lệnh `init`/`update`/`status` trả trạng thái gì thì chưa ai quyết → mỗi epic lifecycle tự đặt.
- **Đề xuất:** Rule đề xuất: «`envelopeVersion: 2` là bản đầu tiên có số; thay đổi so với alpha.1 ghi trong changelog theo NFR-5. Trạng thái của lệnh không phải verify thuộc tập `OK`, `PLANNED` (dry-run), `NO_CHANGE`, `ERROR`, khai cạnh tập verify trong `kernel`. Payload riêng của lệnh nằm trong `result`; trường alpha.1 `issues`, `checkedFiles` được giữ ở cấp gốc như bí danh đánh dấu ngừng dùng trong một bản phát hành.» (Hoặc quyết bỏ ngay và ghi changelog — nhưng phải quyết.)

### H10 — AD-4: lệch phiên bản giữa mã CLI và dữ liệu Runtime
- **Vị trí:** AD-4, AD-3.
- **Vấn đề:** AD-4 cho phép CLI ≥ Runtime, tức mã verify mới đọc dữ liệu Runtime cũ (chỉ mục Rule, schema, token). Spine không nói verify đọc dữ liệu nào khi Runtime được tin (Runtime pin hay payload đi kèm CLI), và không nhắc cơ chế tương thích đã có trong mã: `RUNTIME_API_VERSION`, `SUPPORTED_API_RANGE` (`constants.py` dòng 17–18, `context.py` dòng 219–221, Lock trường `runtimeApiVersion`). Epic verify và epic context có thể chọn khác nhau (một bên đọc Runtime, bên kia đọc payload CLI), cho hai tập Rule khác nhau trên cùng repo.
- **Đề xuất:** Rule đề xuất: «Khi Runtime được tin (`catalog`/`local-dev`), mọi lệnh đọc dữ liệu từ Runtime đã pin; chỉ khi không có Lock mới dùng payload CLI. Bản cài CLI khai `SUPPORTED_API_RANGE`; `runtimeApiVersion` của Runtime ngoài khoảng → `NOT_RUN` `RUNTIME_API_UNSUPPORTED` kèm gợi ý `update`. Một hàm `frameworkdata.open_data(project)` là cổng duy nhất trả (nguồn dữ liệu, mức tin cậy) cho mọi miền.»

### H11 — AD-3: cơ chế lắp `_data` và chế độ editable chưa quyết
- **Vị trí:** AD-3, Structural Seed (`_data/ # lắp lúc build, không track`), sơ đồ triển khai («checkout phát triển (cài editable)»).
- **Vấn đề:** `_data` không track và chỉ có qua `importlib.resources` → trên checkout editable và khi chạy test, `_data` không tồn tại → `FRAMEWORK_DATA_MISSING` ngay, hoặc mỗi epic tự thêm đường dự phòng tới gốc repo (đúng điều AD-3 cấm). Spine không nói ai lắp (`setup.py`/build hook của setuptools, hay bước `tools/` chạy trước `uv build`), sdist có chứa nguồn ở gốc không, và wheel dựng từ sdist có tái lập được không (AD-18).
- **Đề xuất:** Rule đề xuất: «`_data` do một generator duy nhất (`tools/stage_data.py` gọi `frameworkdata.build`) lắp từ git tại commit; cả `uv build`, CI và `pip install -e` đều chạy nó trước (build hook `build_py` của setuptools gọi cùng hàm). Không có đường dự phòng đọc từ gốc repo lúc chạy. Test chạy trên cây đã lắp.»

### H12 — Thứ tự Journal, hậu điều kiện và hướng phục hồi chưa khớp nhau
- **Vị trí:** AD-6, AD-7, flowchart đường ống ghi.
- **Vấn đề:** AD-6: «Journal → cam kết → kiểm hậu điều kiện → chốt Backup slot», sai hậu điều kiện thì «Hoàn tác, exit 5». AD-7: Lock là dấu cam kết, trạng thái `LOCK_WRITTEN` rồi `COMMITTED`. Không nói hậu điều kiện chạy ở trạng thái nào, preimage bị xoá khi nào, và Journal ở `LOCK_WRITTEN` khi tiến trình chết thì phục hồi tiến (coi như đã cam kết) hay lùi. Backup slot: FR-4 đòi slot cho **phiên bản cũ** khi thay Runtime, còn «chốt Backup slot» sau cam kết dễ được hiểu là slot của bản mới. Hai người viết `commit` và `recover` sẽ chọn ngược nhau.
- **Đề xuất:** Rule đề xuất: «Hậu điều kiện chạy khi Journal ở `LOCK_WRITTEN`; đạt → ghi `COMMITTED` rồi mới xoá preimage. Phục hồi mọi trạng thái trước `COMMITTED` là lùi về preimage; ở `COMMITTED` chỉ dọn. Backup slot chứa Runtime và cấu hình của phiên bản **trước** Giao dịch, dựng từ preimage, và chỉ được đánh dấu hợp lệ sau `COMMITTED`.»

## Medium

### M1 — Sơ đồ phụ thuộc thiếu cạnh
- **Vị trí:** mermaid đầu tiên, bảng tầng.
- **Vấn đề:** (a) `verify → frameworkdata` thiếu, trong khi `runtimeTrust` (FR-10) cần gọi hàm tin cậy của AD-4 trực tiếp; tương tự `context → frameworkdata` (kiểm pin, `context.py` dòng 219) và `mcp → frameworkdata` cho resource. (b) `lifecycle → context` thiếu, trong khi `init` phải nhận diện stack và đề xuất App scope (FR-24) — nhận diện stack đặt ở `context` theo seed; hoặc chuyển nhận diện stack sang `config`. (c) `release → frameworkdata` (lắp `_data`, Artifact manifest) và `release → rules` (đóng dấu `rule-index.json`, `release_builder.py` dòng 128–133) thiếu. (d) `tools → release`, `tools → config`, `tools → verify` (H2, H3) thiếu; `tools/release.py`, `tools/install.py`, `tools/stage_consumers.py` không có chỗ. (e) `hosts → config` thiếu nếu `hosts` đọc danh sách Host. Không thấy cần `lifecycle → tokens/rules`; `verify → hosts` chỉ cần nếu Verify gói kiểm Skill (H3); `context → verify` không cần.
- **Đề xuất:** Thêm các cạnh trên (hoặc ghi rõ «được import mọi package tầng dưới» thay cho liệt kê từng cạnh) và chuyển nhận diện stack sang `config.detect` để `lifecycle` không phụ thuộc `context`.

### M2 — AD-11: grammar `tsx` cho file `.ts` là sai kỹ thuật
- **Vị trí:** AD-11.
- **Vấn đề:** `tree-sitter-typescript` có hai grammar; grammar `tsx` không parse được ép kiểu `<T>expr` hợp lệ trong `.ts`. FR-22 quét `.ts` có `cn()`/`cva()`; Chuẩn đích có 8.897 file `.ts`.
- **Đề xuất:** Rule: «`.tsx`, `.jsx`, `.js`, `.mjs` dùng grammar `tsx`; `.ts`, `.mts`, `.cts` và `tailwind.config.ts` dùng grammar `typescript`.»

### M3 — AD-12: dấu vân tay chưa chuẩn hoá Unicode và chưa định nghĩa cho Issue không có đoạn mã
- **Vị trí:** AD-12.
- **Vấn đề:** Đường dẫn tiếng Việt (FR-11) ở dạng NFD trên macOS, NFC trên Linux → Baseline ghi trên máy này không khớp trên CI. Issue contrast (FR-57) phát sinh từ cặp vai trò/Token bridge, không có «đoạn mã». «Đoạn mã» là dòng hay span của facts cũng chưa rõ.
- **Đề xuất:** Rule bổ sung: «Đường dẫn chuẩn hoá NFC; đoạn mã = `span.text` của facts gây Issue; Issue không gắn facts (contrast) dùng `appScope|theme|roleFg|roleBg` thay cho đường dẫn + đoạn mã.»

### M4 — NFR-1 hiệu năng không có quyết định nào
- **Vị trí:** cả spine (chỉ Deferred cache).
- **Vấn đề:** 7.000 File UI ≤ 60 giây cho phép đa tiến trình; spine không nói có song song không, đơn vị chia việc, và kết quả có tất định khi song song không. Hai epic (adapter TSX, engine) có thể chọn thread vs process, và thứ tự Issue thay đổi giữa lượt.
- **Đề xuất:** Rule: «Engine chia việc theo file qua `ProcessPoolExecutor` (adapter và Check là hàm thuần, picklable); Issue sắp theo (appScope, file, line, column, checkId) trước khi xuất; kết quả song song và tuần tự phải giống byte. CI có test ngân sách thời gian trên fixture kích thước cố định.»

### M5 — Đồng thời giữa lệnh chỉ đọc và Giao dịch
- **Vị trí:** AD-6, AD-4.
- **Vấn đề:** `verify`/`context`/MCP đọc Runtime trong lúc `update` đang hoán đổi → đọc Runtime nửa cũ nửa mới, có thể `UNTRUSTED_RUNTIME` giả hoặc PASS trên dữ liệu lẫn.
- **Đề xuất:** Rule: «Lệnh chỉ đọc thấy Journal chưa `COMMITTED` → `NOT_RUN` `TRANSACTION_IN_PROGRESS`; không lấy khoá ghi, không ghi.»

### M6 — AD-9: trường cấu hình cũ buộc phải đổi nghĩa mà spine nói «không đổi nghĩa»
- **Vị trí:** AD-9, AD-2, AD-16.
- **Vấn đề:** `packagePath` hiện là chỗ đặt **mã** verifier (`verifier.py` dòng 123–124) — AD-2 bắt đổi nghĩa. `agentIntegration.hooksEnabled` đã có trong schema v2; nghĩa của nó với AD-16 («`init` không bao giờ ghi hook») chưa rõ. `agentIntegration.hosts` là enum đóng (`claude`, `codex`, `gemini`, `antigravity`) với `additionalProperties: false` — thêm Cursor/Copilot là mở enum. Trường gốc `adapters` đã có (Source adapter?) chồng với `scopes[].adapters`. `rulebookVersion` trong cấu hình trùng phiên bản trong Lock (FR-17).
- **Đề xuất:** Rule bổ sung: «`packagePath` từ alpha.2 chỉ chỉ chỗ đọc dữ liệu, không bao giờ mã; `hooksEnabled` chỉ phản ánh hook đã được lệnh bật tường minh, `init` không đổi nó thành `true`; mở enum `hosts` là thay đổi cộng thêm; `adapters` gốc là mặc định cho App scope ngầm; `rulebookVersion` do Lệnh ghi đóng dấu, không ai đọc nó để quyết định.»

### M7 — NFR-2 (không mạng) không có Rule thi hành
- **Vị trí:** AD-2 (chỉ nói tiến trình con), Deferred `check-update`.
- **Đề xuất:** Rule: «Chỉ module `check_update` được mở socket; test chạy toàn bộ suite với socket bị chặn (trừ test của module đó).»

### M8 — Hook và launcher là file thực thi trong Consumer repo
- **Vị trí:** AD-2 («Runtime không chứa file nào được thực thi»), AD-16, FR-28, FR-35.
- **Vấn đề:** Launcher của Claude Code (FR-28) và script hook (FR-35) là mã chạy trên máy dev. Spine chưa nói chúng nằm đâu và được chứa gì → epic hosts có thể nhét logic lọc File UI vào script hook.
- **Đề xuất:** Rule: «Launcher và hook chỉ nằm trong Host adapter, chỉ gọi `uxui` theo thứ tự phân giải của Managed block với tham số cố định, không chứa logic quyết định; logic «file nào là File UI» nằm trong `verify`, hook gọi `uxui hook-filter`.»

### M9 — Deferred «resolver DTCG» có thể lệch với Token bridge
- **Vị trí:** Deferred (FR-48), AD-14, FR-51.
- **Vấn đề:** Token bridge (R2) phải khai trục theme/brand/density của repo (`.dark`, brand theo App scope); resolver DTCG (R4) định nghĩa cùng ba trục. Hoãn định dạng resolver được, nhưng **mô hình trục** phải cố định trước R2, nếu không R4 phải đổi định dạng Token bridge.
- **Đề xuất:** Thêm vào AD-14: «Ngữ cảnh phân giải là bộ (appScope, brand, theme, density, contrast); Token bridge và resolver DTCG đều khai giá trị theo đúng bộ này.»

### M10 — Deferred cache thiếu bất biến an toàn tối thiểu
- **Vị trí:** Deferred «Chiến lược cache của verify».
- **Vấn đề:** Khoá cache sai có thể cho PASS cũ — vấn đề tin cậy (R1), không chỉ hiệu năng.
- **Đề xuất:** Rule: «Khoá cache gồm phiên bản CLI, digest dữ liệu Framework đang dùng, digest cấu hình, Token bridge, nội dung file; cache chỉ lưu facts/Issue theo file, không lưu trạng thái gộp.»

### M11 — Schema Envelope và schema đầu ra MCP chưa có nguồn
- **Vị trí:** AD-5, AD-15, AD-17, FR-15 («schema đầu ra»).
- **Đề xuất:** Rule: «JSON Schema của Envelope mỗi lệnh sinh từ kiểu trong `kernel`/miền, công bố ở `schemas/envelope/<lệnh>.schema.json`; `outputSchema` của tool MCP là chính file đó.»

### M12 — Quan sát/log im lặng
- **Vị trí:** Consistency Conventions (chỉ «chẩn đoán ra stderr»).
- **Vấn đề:** Không có quyết định về mức log, cờ `--verbose`, định dạng stderr, có ghi log ra file không (NFR-3), và `runId` dùng sao cho FR-37 (dòng trạng thái mang mã lượt chạy).
- **Đề xuất:** Rule: «Không ghi log ra file; stderr là dòng văn bản `uxui: <level>: <msg>` có `runId`; `--verbose` bật mức debug; Envelope không chứa log.»

### M13 — Phân phối Bản cài CLI cho CI của Consumer repo chưa chốt
- **Vị trí:** sơ đồ triển khai («uv tool install hoặc pipx từ asset»), FR-10 (mẫu CI cài từ nguồn đã pin).
- **Vấn đề:** Hai đường cài, repo private (asset cần token), và phiên bản wheel là PEP 440 (`pyproject.toml` `4.0.0a1`) còn Lock/Trust catalog dùng SemVer (`4.0.0-alpha.1`). Epic CI template và epic release có thể chọn khác nhau.
- **Đề xuất:** Rule: «Mẫu CI cài bằng `uv tool install` từ URL asset kèm `--require-hashes`/SHA-256 đã ghi trong mẫu; phiên bản gốc là SemVer trong `kernel`, `pyproject` lấy động và chuẩn hoá PEP 440 bởi generator.»

### M14 — AD-5: ánh xạ exit code thiếu biến chế độ
- **Vị trí:** AD-5.
- **Vấn đề:** PRD §3: `PARTIAL` → 0, nhưng → 3 với `--release`. Hàm «(trạng thái, Reason code) → exit» không đủ đầu vào.
- **Đề xuất:** Rule: «hàm `exit_code(status, reason_code, *, release: bool)`».

## Low

- **L1 — AD-15:** liệt kê `_data` trong sản phẩm sinh mà «CI dựng lại và so với git», nhưng `_data` không track. Sửa: loại `_data` khỏi phép so git; so với Artifact manifest.
- **L2 — Stack:** `uv 0.13.x` không ghim chính xác; không nêu phiên bản đặc tả CycloneDX (1.6/1.7); «setuptools ghim trong lockfile» không phủ `build-system.requires`. Sửa: ghim `uv` đầy đủ, ghi CycloneDX 1.6, ghim setuptools trong `build-system.requires`.
- **L3 — AD-6:** «Chỉ bước cam kết được ghi đĩa» trái với việc ghi Journal, preimage và file khoá trước đó. Sửa: «Chỉ các bước sau khi lấy khoá được ghi đĩa; chỉ bước cam kết ghi ngoài `.uxui/transactions/`.»
- **L4 — AD-1:** «Một test kiểm đồ thị import» phải bắt cả import trong thân hàm (mã hiện có dùng import trễ, `verifier.py` dòng 129). Sửa: test duyệt AST mọi `Import`/`ImportFrom`.
- **L5 — Capability map:** thiếu dòng cho FR-24 (nhận diện stack), FR-25 (ngoại lệ), Verify gói, FR-20, FR-36, FR-41. Thêm dòng, ghi «nội dung, không AD» khi đúng.
- **L6 — AD-19:** «bảng mà CI kiểm đủ» chưa nói vị trí/định dạng (ví dụ `tests/regression-register.json` sinh/kiểm thế nào) — dễ lệch với FR-39/FR-41.
- **L7 — AD-9 vs MCP:** giới hạn dòng 4 MiB và 50 Rule/trang (FR-13, FR-14) là ngưỡng engine hay hằng giao thức? Ghi rõ là hằng có tên trong `mcp` (không phải cấu hình người dùng).
- **L8 — Conventions:** tên tool MCP hiện `snake_case` (`uxui_verify`) còn prompt là `kebab-case` (`uxui-audit`); chưa có quy ước. Thêm dòng.
- **L9 — MCP giao thức:** server hiện công bố `2024-11-05` (`mcp_server.py` dòng 29); spine bỏ bản này mà không nêu. Ghi rõ trong changelog hoặc giữ nhận `2024-11-05` qua cùng đường `initialize`.

## (d) Bảng phủ PRD

| FR/NFR | Chi phối bởi | Ghi chú |
|---|---|---|
| FR-1 | AD-6, AD-8 | đủ |
| FR-2 | AD-6, AD-8 | đủ |
| FR-3 | AD-6, AD-7 | thiếu thứ tự hậu điều kiện (H12) |
| FR-4 | AD-4, AD-6 | slot của phiên bản cũ chưa rõ (H12) |
| FR-5 | AD-7, AD-8 | lỗ alpha.1 (C2) |
| FR-6 | AD-6, AD-9 | slot (H12) |
| FR-7 | AD-4 | an toàn đường dẫn (tên Windows, Unicode) chỉ nằm trong seed `kernel`, không Rule — chấp nhận được |
| FR-8 | AD-8, AD-9 | `.gemini/skills` cũ (H8) |
| FR-9 | AD-5 | đủ |
| FR-10 | AD-2, AD-3, AD-4 | mẫu CI consumer (H4), lệch dữ liệu (H10) |
| FR-11 | AD-13 | xung đột git (C3), NFC (M3) |
| FR-12 | AD-5, AD-10, AD-12 | hình dạng Envelope (H9) |
| FR-13 | AD-17 | đủ |
| FR-14 | AD-17 (một phần) | phân giải `projectPath` không có Rule; nội dung, chấp nhận |
| FR-15 | AD-17 | schema đầu ra (M11) |
| FR-16 | AD-18 | git (C3) |
| FR-17 | AD-15 | PEP 440 vs SemVer (M13) |
| FR-18 | AD-18, Stack | đủ |
| FR-19 | AD-3 | editable/sdist (H11), Verify gói (H3) |
| FR-20 | Stack (SHA ghim) | không AD; CI là cấu hình — chấp nhận |
| FR-21 | AD-10 | đủ |
| FR-22 | AD-10, AD-11 | facts (H1), grammar (M2) |
| FR-23 | AD-11, AD-14 | chỗ đọc cấu hình Tailwind (H1); lệnh xuất (H7) |
| FR-24 | không | nhận diện stack: không AD, sai tầng với `init` (M1) |
| FR-25 | AD-10 (bind danh nghĩa) | định dạng sổ ngoại lệ v2 (H6) |
| FR-26 | AD-15 | thuật toán so khớp là nội dung — chấp nhận |
| FR-27 | AD-15 | chấp nhận |
| FR-28 | AD-16 | launcher (M8) |
| FR-29 | AD-19 | chấp nhận |
| FR-30 | AD-15, AD-16 | đủ |
| FR-31 | AD-16 | Host đọc hai thư mục (H8), nội dung Runtime (H5) |
| FR-32 | AD-16 | file hướng dẫn mỗi Host (H8) |
| FR-33 | AD-15 | đủ |
| FR-34 | Deferred | chấp nhận |
| FR-35 | AD-16 | hook (M8) |
| FR-36 | không | công cụ đo, không cần AD |
| FR-37 | AD-15 | `runId` (M12) |
| FR-38 | AD-15, AD-19 | chuyển Bộ hồi quy âm (H4) |
| FR-39 | AD-19 | định dạng bảng (L6) |
| FR-40 | Conventions, AD-19 | đủ |
| FR-41 | không | nội dung |
| FR-42…FR-47 | AD-14, AD-15 | nội dung; mô hình trục (M9) |
| FR-48 | Deferred | M9 |
| FR-49, FR-50 | không | nội dung |
| FR-51 | AD-14 | định dạng Token bridge (H6) |
| FR-52 | AD-12 | định dạng Baseline (H6), lệnh ghi (H7) |
| FR-53 | AD-9 | đủ |
| FR-54 | AD-9 | đủ |
| FR-55 | AD-8, AD-9 | vị trí Runtime (H5), cảnh báo gitignore cần git (C3) |
| FR-56 | AD-15 | đủ |
| FR-57 | AD-14 | dấu vân tay Issue contrast (M3) |
| FR-58 | không | nội dung |
| NFR-1 | không | M4 |
| NFR-2 | AD-2 (một phần) | M7 |
| NFR-3 | AD-8 | «thư mục home» (H5) |
| NFR-4 | Stack, AD-11 | đủ |
| NFR-5 | AD-7, AD-9 | Envelope (H9), Runtime (H5), `.gemini/skills` (H8), CI consumer (H4) |
| NFR-6 | AD-1, Conventions | đủ |
| NFR-7 | Conventions | đủ |
| NFR-8 | không | nội dung Runtime (H5) |

## (e) Chiều altitude initiative

| Chiều | Trạng thái | Finding |
|---|---|---|
| Bảo mật | Quyết (AD-2, AD-4, AD-7, AD-8, AD-17) | C2, M7, M8 |
| Dữ liệu/định dạng | Một phần (Conventions JSON, AD-7, AD-12) | H6, H9 |
| Đồng thời | Một phần (AD-6 cho ghi-ghi) | M5 |
| Hiệu năng | Im lặng (chỉ Deferred cache) | M4, M10 |
| Phân phối/môi trường/vận hành | Một phần (sơ đồ triển khai, CI matrix) | H11, M13 |
| Tương thích ngược & migration | Một phần (Journal, cấu hình) | C2, H4, H5, H8, H9, M6, L9 |
| Quan sát/log | Gần im lặng | M12 |
| Kiểm thử | Quyết (AD-19) | H4, L6 |
| i18n | Quyết (Conventions ngôn ngữ) | M3 (Unicode đường dẫn) |

## (f) Deferred

- **Cache verify** — có thể gây PASS sai; cần bất biến tối thiểu (M10).
- **Resolver DTCG** — mô hình trục phải chốt trước R2 (M9).
- **Thứ tự tách `lifecycle.py`** — chấp nhận, với điều kiện H12 cố định hình dạng đích.
- **SDK MCP, adapter SCSS/Vue, ký bản phát hành, `check-update`, danh mục Skill sau gộp** — chấp nhận; không epic nào lệch vì chúng.

## (g) Sơ đồ phụ thuộc so với bảng tầng và AD

- Cạnh thiếu: `mcp → lifecycle.inspect/hosts/tokens/rules` (C1); `cli → hosts/tokens/rules/config` (C1); `verify → frameworkdata`, `context → frameworkdata`, `mcp → frameworkdata` (M1); `lifecycle → context` hoặc chuyển nhận diện stack (M1); `release → frameworkdata/rules` (M1); `tools → verify/release/config` (H2, H3, M1); `release → git` qua `kernel` (C3).
- Cạnh có thể thừa: không thấy. `lifecycle → tokens/rules` không cần; `verify → hosts` chỉ cần nếu Verify gói kiểm Skill; `context → verify` không cần.
- Bảng tầng xếp `config` là «Miền nền» ngang `tokens`, `rules`; nếu `tokens` cần mô hình App scope (AD-14 «theo App scope») thì cần cạnh `tokens → config` hoặc truyền dữ liệu thuần — ghi rõ.
