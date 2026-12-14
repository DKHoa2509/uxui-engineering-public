# Audit lớp agent: skills, workflow contracts, host adapters

- Ngày: 2026-12-11
- Commit: `a1e18fb` (nhánh `main`, working tree sạch lúc bắt đầu)
- Chế độ: chỉ đọc. Mọi lệnh build/init chạy trên bản sao trong thư mục `mktemp -d`; bản sao đã xoá sau khi kiểm.

## Phạm vi đã soi

- `skills/*/SKILL.md` (18 skill), `workflows/workflow-contracts.json`, `tools/build_skills.py`, `tools/validate_skills.py`, `tools/build_adapters.py`.
- `adapters/` (claude, codex, gemini, antigravity, agent, README). Không soi `adapters/mcp`.
- `AGENTS.md`, `DESIGN.md`, `docs/compatibility.md`.
- Managed block mà `uxui init` chèn vào `CLAUDE.md` / `AGENTS.md` / `GEMINI.md` của consumer (`uxui_cli/lifecycle.py`, `uxui_cli/constants.py`), và phần `uxui_cli/context.py` mà skill gọi tới.

## Cách kiểm

1. Chép repo sang thư mục `mktemp -d` (bỏ `.venv`, `.git`), chạy `tools/build_skills.py` rồi `tools/build_adapters.py`, `diff -r` với repo gốc. Kết quả: không drift, `skills/` và `adapters/` khớp từng byte.
2. Tạo project thử (`git init`, một `index.html`, một `CLAUDE.md` có sẵn), chạy `<home>/github/uxui-engineering/.venv/bin/uxui init --project <dir> --agents claude,codex,gemini,antigravity --profile saas-erp-crm --tier standard --apply --json`. Xem file được cài, managed block, kích thước.
3. Chạy `uxui context --task <t> --json` với từng task mà skill truyền vào, đếm số rule trả về.
4. `claude plugin validate` trên `adapters/claude` và `adapters/claude/marketplace.json`; `claude plugin marketplace add adapters/claude` với HOME tạm; `codex plugin marketplace add adapters/codex` với CODEX_HOME tạm.
5. Đo độ giống nhau giữa 18 SKILL.md bằng `difflib`.
6. Đối chiếu tài liệu chính thức của từng host (URL ghi ở từng phát hiện).

## Phiên bản host đã thử

- Claude Code `2.1.334`
- Codex CLI `0.173.0`
- Gemini CLI: chưa có trên máy, phần Gemini chỉ đối chiếu tài liệu.
- Antigravity: không chạy, chỉ đối chiếu tài liệu.

## Ghi chú ngoài phạm vi

Trong lúc audit (khoảng 12:32) xuất hiện thư mục chưa track `<home>/github/uxui-engineering/build/` (`bdist.macosx-27.0-arm64`, `lib/uxui_cli`), là sản phẩm build của setuptools. Các lệnh của audit này không chạy setuptools, nhiều khả năng do agent khác chạy `pip install`. Audit không xoá thư mục này; chủ repo nên kiểm.

## Phát hiện

### SA-01. `--task <tên skill>` gần như không lọc được rule nào

- Mức: P0
- Vị trí: `skills/*/SKILL.md:19` (sinh từ `tools/build_skills.py:333`); `uxui_cli/context.py:155-177` (bảng `TASK_RULE_HINTS` ở `uxui_cli/context.py:21-42`).
- Lỗi: skill truyền tên skill làm task (`build`, `verify`, `fix`, `audit`…), nhưng `TASK_RULE_HINTS` không có các khoá này. Khi đó code chỉ khớp chuỗi con trên nội dung rule. Ngoài ra so khớp `k in task_norm` không theo ranh giới từ.
- Bằng chứng (đã chạy, project thử, profile saas-erp-crm, 103 rule áp dụng khi không truyền task):
  - `build` → 0 rule; `verify` → 1 (`FND-007`); `fix` → 2 (`EXC-003`, `GOV-002`); `design` → 4; `audit` → 7 (`ENT-001`, `INT-002`, `OPS-003`, `REC-002`, `SEC-004`, `SEC-005`, `TBL-003`, toàn rule lạc đề); `review` → 10.
  - Đối chứng: `accessibility` → 20, `enterprise` → 22.
  - `--task foo` vẫn exit 0, không cảnh báo.
  - Hậu quả: `uxui-build` nhận `mustIds: []`.
  - Lỗi chuỗi con (suy từ đọc code): "maintain" sẽ dính khoá `ai`, "performance" dính `form`, "blueprint" dính `print`.
- Cách sửa: thêm bảng skill→task hint cho cả 18 skill. Task lạ thì trả lỗi exit 2. Khớp theo token thay vì chuỗi con. Thêm test cho mỗi skill: số rule > 0.
- Công sức: M

### SA-02. Repo consumer không có lệnh `uxui`, mà skill nào cũng gọi `uxui …` trần

- Mức: P0
- Vị trí: `uxui_cli/lifecycle.py:305-316` (managed block); mọi `skills/*/SKILL.md` ở bước 1.
- Lỗi: skill gọi `uxui context`, `uxui verify`… như lệnh có sẵn trong PATH, nhưng `init` không cài CLI vào project, còn managed block không ghi đường dẫn CLI.
- Bằng chứng:
  - Đã chạy: sau `init`, `which uxui` → `uxui not found`.
  - Suy từ đọc tài liệu: README hướng dẫn dùng `UXUI=/path/to/uxui-engineering/.venv/bin/uxui`. Managed block không ghi đường dẫn này. MCP mặc định `"enabled": false` trong `design.config.json` sinh ra.
  - Hậu quả (suy luận): bước 1 của mọi skill fail; agent dễ tự suy ra kết quả hoặc bỏ qua bước kiểm.
- Cách sửa (chọn một hoặc nhiều):
  - Ghi đường dẫn tuyệt đối của CLI vào managed block và `.uxui/lock.json`.
  - Hướng dẫn cài bằng `pipx`/`uv tool`.
  - Với Claude: plugin ship thư mục `bin/` (theo plugins-reference, file trong `bin/` được thêm vào PATH của Bash). Nguồn: `https://code.claude.com/docs/en/plugins-reference`
- Công sức: S–M

### SA-03. Marketplace Codex sai schema, không cài được

- Mức: P1
- Vị trí: `tools/build_adapters.py:72-94`; sinh ra `adapters/codex/.agents/plugins/marketplace.json` và `adapters/codex/.codex-plugin/plugin.json`.
- Lỗi: file marketplace thiếu `name` và `plugins[].source`, dùng các trường không có trong tài liệu. `plugin.json` dùng `skillsDir` thay vì `skills`.
- Bằng chứng:
  - Đã chạy: `CODEX_HOME=<tạm> codex plugin marketplace add adapters/codex` → `Error: invalid marketplace file …/adapters/codex/.agents/plugins/marketplace.json: missing field 'source' at line 8 column 5`.
  - Suy từ tài liệu: file cần `name`, `plugins[].name`, `plugins[].source = {"source":"local","path":"./…"}` (path phải bắt đầu bằng `./`), kèm `policy` (`installation`, `authentication`) và `category`. Các trường `schemaVersion`, `path: "../../"`, `runtimeApiRange` không có trong tài liệu. Trong plugin.json, scaffold dùng `"skills": "./skills/"`.
  - Nguồn: `https://developers.openai.com/codex/plugins/build`
- Cách sửa: sinh marketplace theo schema trên; đổi `skillsDir` thành `skills`; bỏ `runtimeApiRange` (chuyển vào file compat riêng nếu cần).
- Công sức: S

### SA-04. `marketplace.json` của Claude đặt sai chỗ

- Mức: P1
- Vị trí: `tools/build_adapters.py:51-66` (ghi ra `adapters/claude/marketplace.json`).
- Lỗi: Claude Code tìm marketplace tại `<root>/.claude-plugin/marketplace.json`.
- Bằng chứng:
  - Đã chạy: `HOME=<tạm> claude plugin marketplace add adapters/claude` → `Failed to add marketplace: Marketplace file not found at …/adapters/claude/.claude-plugin/marketplace.json`.
  - Đã chạy: `claude plugin validate adapters/claude/marketplace.json` → `Validation passed`. Lệnh validate chỉ PASS khi trỏ thẳng vào file, nên không bắt được lỗi vị trí.
  - Đã chạy: `claude plugin validate adapters/claude` → PASS, 18 skill (không bị đếm đôi dù `"skills": "./skills"` cộng thêm vào thư mục mặc định), một cảnh báo `ICON_MISSING`.
  - Nguồn: `https://code.claude.com/docs/en/plugins/marketplace-reference.md`
- Cách sửa: chuyển file vào `adapters/claude/.claude-plugin/marketplace.json`, giữ `source: "./"`. Có thể bỏ `"skills": "./skills"` khỏi plugin.json vì `skills/` đã được quét mặc định.
- Công sức: S

### SA-05. `docs/compatibility.md` khẳng định quá mức

- Mức: P1
- Vị trí: `docs/compatibility.md:9-12`.
- Lỗi: trạng thái trong bảng không phản ánh việc cài thật.
- Bằng chứng:
  - Claude được ghi "MANIFEST_PASS" kể cả `marketplace.json`, nhưng marketplace không add được (đã chạy, xem SA-04).
  - Codex được ghi "ADAPTER_GENERATED", nhưng file sinh ra không hợp lệ (đã chạy, xem SA-03).
  - Antigravity được ghi "ADAPTER_VALIDATED", nhưng `adapters/antigravity/manifest.json` là định dạng tự đặt: không có trong tài liệu Antigravity đã đọc (`https://antigravity.google/docs/skills.md`, `https://antigravity.google/docs/rules-workflows`), và grep trong `uxui_cli`, `tools`, `tests`, `.github` không thấy code nào đọc file này (suy từ đọc code).
- Cách sửa: thêm job CI chạy thật `claude plugin marketplace add` và `codex plugin marketplace add` với HOME tạm. Trạng thái trong bảng phải lấy từ kết quả job đó.
- Công sức: S

### SA-06. `description` không nói khi nào dùng; phần "không dùng khi" nằm trong thân skill nên host không thấy

- Mức: P1
- Vị trí: frontmatter của 18 skill (`skills/*/SKILL.md:3`); `tools/validate_skills.py:46,57`.
- Lỗi: trước khi kích hoạt, host chỉ nạp `name` và `description`. Câu "Do NOT activate" trong thân không chặn được kích hoạt nhầm (ví dụ cho tác vụ backend). Validator lại chỉ kiểm điều đó trong thân.
- Bằng chứng:
  - Đã chạy (đếm bằng script): 0/18 description có chữ "when"; chỉ 11/18 có "do not" hoặc "never".
  - Suy từ tài liệu: spec agentskills yêu cầu description nêu cả việc skill làm và khi nào dùng; metadata (name + description) nạp lúc khởi động, thân chỉ nạp khi kích hoạt. Nguồn: `https://agentskills.io/specification`
- Cách sửa: viết theo mẫu "Use when … Do not use for backend/API/SQL/infra …". Validator bắt buộc mẫu này trong `description`.
- Công sức: S

### SA-07. Skill chồng lấn, không có hướng dẫn chọn

- Mức: P1
- Vị trí: `tools/build_skills.py` (`SKILL_SPECS`); `skills/uxui-audit`, `uxui-review`, `uxui-verify`, `uxui-accessibility`, `uxui-build`, `uxui-component`, `uxui-responsive`, `uxui-theme`, `uxui-enterprise`, `uxui-banner`, `uxui-ai`.
- Lỗi: hai cụm dễ nhầm:
  - `audit` / `review` / `verify` / `accessibility`.
  - `build` / `component` / `responsive` / `theme` / `enterprise` / `banner` / `ai`.
- Bằng chứng (suy từ đọc skill): câu mẫu của chính `uxui-build` ("Implement the responsive filter bar on the orders table using our compact density tokens") khớp cả 5 skill build/responsive/enterprise/theme/component. `diff` giữa `uxui-review` và `uxui-audit` chỉ khác ở description, 2 dòng activation và 4 bước workflow.
- Cách sửa: gộp còn khoảng 9 skill lõi; biến các skill chuyên miền thành file `references/` mà `uxui-build` và `uxui-audit` nạp theo profile. Hoặc ít nhất mỗi description ghi "prefer X when…".
- Công sức: M

### SA-08. Skill là khuôn sinh hàng loạt, không có ví dụ đầu ra, không chia tầng nạp

- Mức: P2
- Vị trí: `tools/build_skills.py:307-357` (`render_skill`).
- Lỗi: thân 18 skill phần lớn là cùng một khuôn; không tận dụng `references/`, `scripts/`, không có mẫu đầu ra.
- Bằng chứng (đã chạy, difflib):
  - 20/~33 dòng có nội dung giống hệt nhau ở cả 18 skill (trung bình 45 dòng mỗi file tính cả dòng trống).
  - Tỷ lệ dòng giống nhau theo cặp: thấp nhất 0.64, trung vị 0.67, cao nhất 0.75.
  - Thân trung bình khoảng 2.9 KB mỗi skill; tổng description khoảng 3.4k ký tự.
  - Không skill nào có `references/` hay `scripts/` (grep rỗng). Không có mẫu ledger điền sẵn.
- Cách sửa:
  - Tách phần chung (ledger, chính sách write, cách verify) ra một file tham chiếu dùng chung.
  - Mỗi skill thêm 1 ví dụ đầu ra thật (JSON hoặc Markdown).
  - Kèm script nhỏ, ví dụ `scripts/context.sh` gọi CLI đúng task.
- Công sức: M

### SA-09. Skill có quyền ghi vẫn cho agent tự kích hoạt

- Mức: P2
- Vị trí: `skills/uxui-setup`, `skills/uxui-migrate`, `skills/uxui-fix`, `skills/uxui-tokens` (`mode: explicit-write` trong `workflows/workflow-contracts.json`).
- Lỗi: các skill chỉ nên chạy khi user gọi rõ, nhưng không có cờ nào chặn host tự kích hoạt.
- Bằng chứng (suy từ đọc code/tài liệu): frontmatter chỉ có `name`, `description`, `metadata`.
- Cách sửa:
  - Codex: thêm `agents/openai.yaml` với `policy.allow_implicit_invocation: false`. Nguồn: `https://learn.chatgpt.com/docs/build-skills` (chuyển hướng từ `https://developers.openai.com/codex/skills`).
  - Claude: thêm `disable-model-invocation: true` vào frontmatter. Trường này chưa kiểm lại trên tài liệu Claude Code trong phiên này.
- Công sức: S

### SA-10. `workflow-contracts.json` gần như chỉ là tài liệu

- Mức: P2
- Vị trí: `workflows/workflow-contracts.json`; `tools/validate_skills.py:27`; `tools/build_adapters.py:26`; `tools/build_skills.py:8+`.
- Lỗi: phần lớn contract không được code nào đọc; dữ liệu bị khai lặp ở hai nơi.
- Bằng chứng (suy từ đọc code, grep `workflow-contracts`, `stateMachine`, `readOnlyPath`, `defaultProfile` trên `uxui_cli`, `tools`, `tests`, `.github`):
  - Code chỉ đọc `skills[].name`.
  - `stateMachine`, `invariants`, `mode`, `defaultProfile` không được đọc ở đâu.
  - `release`/`mode` khai lặp trong `SKILL_SPECS` mà không đối chiếu với contract. Hiện hai bên đang khớp, nhưng không có gì giữ cho chúng khớp.
- Cách sửa: `build_skills` đọc `mode`/`release` từ contract; validator assert frontmatter `metadata` khớp contract. Có thể expose `defaultProfile` qua `uxui skills list`.
- Công sức: S

### SA-11. Không có kiểm drift trong CI; "canonical" thực chất là file sinh

- Mức: P2
- Vị trí: `.github/workflows/verify.yml:31-36`; `tools/build_skills.py`; `tools/build_adapters.py`.
- Lỗi: không bước CI nào chạy lại builder rồi so với file đang track.
- Bằng chứng:
  - Suy từ đọc code: CI chỉ chạy `uxui verify --package --json` và `python tools/validate_skills.py`. `skills/*/SKILL.md` được sinh từ `SKILL_SPECS` trong Python, nên sửa tay sẽ bị ghi đè ở lần chạy builder sau mà không có cảnh báo.
  - Đã chạy: hiện tại rebuild trên bản sao không tạo drift (kết luận chỉ đúng tại commit `a1e18fb`).
- Cách sửa: CI chạy cả hai builder rồi `git diff --exit-code`. Thêm comment "GENERATED – edit tools/build_skills.py" vào file sinh.
- Công sức: S

### SA-12. Bản sao skill bị nhân lên nhiều lần

- Mức: P2
- Vị trí: `adapters/*/skills/`; `uxui_cli/release_builder.py:37` (`adapters` nằm trong danh sách thư mục của gói consumer).
- Lỗi: bản sao SKILL.md được track trong git và còn được ship xuống consumer dù consumer không dùng.
- Bằng chứng (đã chạy):
  - Repo gốc: `git ls-files adapters` → 95 file, trong đó 72 là SKILL.md sao chép (18 × 4 host); `adapters/` 380 KB.
  - Consumer sau `init`: 90 SKILL.md trong `vendor/rulebook`, cộng 54 trong `.claude/skills`, `.agents/skills`, `.gemini/skills`, tổng 144 bản. `vendor/` 2.8 MB, 221 file.
- Cách sửa: bỏ `adapters` khỏi gói consumer. Ngừng track `adapters/*/skills`, chỉ sinh khi build release (giữ manifest có hash).
- Công sức: M

### SA-13. Skill bị chiếu trùng giữa các thư mục host, và `doctor` không phát hiện được

- Mức: P2
- Vị trí: `uxui_cli/lifecycle.py:73-78` (`HOST_SKILL_DIRS`); `uxui_cli/lifecycle.py:994-1020` (`_detect_duplicate_skill_sources`).
- Lỗi: cùng một skill được chép vào nhiều thư mục mà một host đọc cùng lúc; kiểm trùng lại tìm sai chỗ.
- Bằng chứng:
  - Suy từ tài liệu: Gemini đọc `.agents/skills` như alias của `.gemini/skills` và ưu tiên `.agents/skills`, nên `.gemini/skills` thành thừa khi đã cài codex/antigravity. Nguồn: `https://geminicli.com/docs/cli/skills/`
  - Suy từ tài liệu: Copilot (VS Code) đọc `.github/skills`, `.claude/skills`, `.agents/skills`, nên thấy mỗi skill 2 lần khi cài cả claude và codex. Nguồn: `https://code.visualstudio.com/docs/agents/reference/agent-skills-reference`. Cursor đọc `.agents/skills` và `.cursor/skills` (nguồn: `https://cursor.com/docs/skills`); việc Cursor đọc thêm `.claude/skills` chỉ thấy ở nguồn bên thứ ba, chưa kiểm trên tài liệu Cursor.
  - Suy từ tài liệu: Codex "Skills with the same name are not merged, and both can appear". Nguồn: `https://learn.chatgpt.com/docs/build-skills`
  - Suy từ đọc code: `_detect_duplicate_skill_sources` tìm `.claude-plugin/skills` và `.codex-plugin/skills` trong project, nhưng plugin thật nằm ở `~/.claude/plugins`.
  - Đã chạy: `uxui doctor --json` trên project thử (có cả `.gemini/skills` và `.agents/skills`) → `duplicateSkillConflicts: []`.
- Cách sửa: chiếu một lần vào `.agents/skills` cho codex/gemini/antigravity, bỏ `.gemini/skills` khi đã có `.agents`. `doctor` kiểm thêm plugin cài ở cấp user và `~/.agents/skills`.
- Công sức: M

### SA-14. Managed block quá mỏng và bị nạp trùng

- Mức: P2
- Vị trí: `uxui_cli/lifecycle.py:305-316` (`_managed_instruction_body`); `uxui_cli/lifecycle.py:80-85` (`HOST_INSTRUCTION_FILES`).
- Lỗi: block không đủ để agent dùng framework đúng cách, và Antigravity nạp nó hai lần.
- Bằng chứng:
  - Đã chạy: block được chèn giống hệt vào `CLAUDE.md` (sau nội dung có sẵn, không ghi đè), `AGENTS.md`, `GEMINI.md`. Nội dung có 6 gạch đầu dòng: runtime version, profiles, hosts, đọc `design.config.json` và `vendor/rulebook/RULEBOOK.md`, chạy `uxui verify`, không sửa `vendor/rulebook/` và `.uxui/lock.json`. Không có danh sách skill, không có ràng buộc "backend/no-ui thì không dùng", không có đường dẫn CLI.
  - Suy từ tài liệu: Antigravity đọc cả `AGENTS.md` lẫn `GEMINI.md` ở workspace, nên block bị nạp 2 lần. Nguồn: `https://antigravity.google/docs/rules-workflows`
- Cách sửa: bổ sung bảng chọn skill, đường dẫn CLI và luật không kích hoạt cho tác vụ backend. Bỏ `GEMINI.md` khi đã có `AGENTS.md` và host chỉ gồm antigravity.
- Công sức: S

### SA-15. `gemini-extension.json` có trường ngoài spec; lệnh Gemini không đủ

- Mức: P3
- Vị trí: `tools/build_adapters.py:99-119`; `adapters/gemini/gemini-extension.json`; `adapters/gemini/commands/uxui/*.toml`.
- Lỗi: manifest có trường không được tài liệu công nhận; chỉ có lệnh cho 7/18 skill; chưa dùng `contextFileName` và hooks.
- Bằng chứng:
  - Suy từ tài liệu: các trường manifest gồm `name`, `version`, `description`, `migratedTo`, `mcpServers`, `contextFileName`, `excludeTools`, `plan`, `settings`, `themes`. `skills`, `commands`, `runtimeApiRange` không phải trường manifest; Gemini tự tìm `skills/` và `commands/` theo tên thư mục; hooks nằm ở `hooks/hooks.json`. Nguồn: `https://geminicli.com/docs/extensions/reference/`
  - Suy từ đọc code: vòng lặp lệnh chỉ gồm `audit`, `review`, `design`, `build`, `verify`, `context`, `setup`.
  - Chưa chạy được Gemini CLI (không có trên máy).
- Cách sửa: bỏ ba trường ngoài spec; sinh đủ lệnh hoặc nói rõ lý do chọn 7; thêm `contextFileName`, `hooks/hooks.json`.
- Công sức: S

### SA-16. Chưa dùng tính năng host; config `hooksEnabled` không làm gì

- Mức: P3
- Vị trí: `uxui_cli/migration.py:60,67,121` (`hooksEnabled`); `tools/build_adapters.py:33-42` (plugin.json Claude).
- Lỗi: cờ `hooksEnabled` chỉ được ghi vào config, không có code nào thực thi. Adapter chưa dùng các tính năng sẵn có của host.
- Bằng chứng:
  - Suy từ đọc code: grep `hooksEnabled` chỉ thấy trong `migration.py`.
  - Suy từ tài liệu: plugin Claude hỗ trợ hook `PostToolUse` với matcher `Write|Edit`, `agents/`, `bin/` (thêm vào PATH), `engines`. Nguồn: `https://code.claude.com/docs/en/plugins-reference`
  - Suy từ tài liệu: Codex plugin hỗ trợ `hooks/hooks.json` (cần user trust) (`https://developers.openai.com/codex/plugins/build`); Gemini extension hỗ trợ `hooks/hooks.json` (`https://geminicli.com/docs/extensions/reference/`).
- Cách sửa: plugin Claude thêm hook `PostToolUse` (matcher `Write|Edit`) chạy `uxui verify --scope changed --json`, một subagent reviewer chỉ đọc, `bin/` và `engines`. Nối `hooksEnabled` với việc sinh hook ở cả ba host.
- Công sức: M

### SA-17. Đường dẫn tham chiếu trong skill không nhất quán

- Mức: P3
- Vị trí: `skills/uxui-enterprise/SKILL.md:24`; `skills/uxui-banner/SKILL.md:24`.
- Lỗi: `uxui-enterprise` ghi `patterns/data-table.md`, `patterns/dashboard.md`…, còn `uxui-banner` ghi `vendor/rulebook/patterns/media-banner.md`. Trên repo consumer chỉ dạng thứ hai đúng.
- Bằng chứng: suy từ đọc skill, đối chiếu với cây `vendor/rulebook/patterns/` trong project thử (đã chạy `init`).
- Cách sửa: chuẩn hoá về `vendor/rulebook/…`, validator kiểm đường dẫn tồn tại.
- Công sức: S

### SA-18. Ngôn ngữ và nội dung lệch nhau

- Mức: P3
- Vị trí: `AGENTS.md:1-13`, đặc biệt `AGENTS.md:4`; `uxui_cli/lifecycle.py:305-316`; `skills/*/SKILL.md`.
- Lỗi: `AGENTS.md` viết tiếng Việt, trong khi skill và managed block viết tiếng Anh. `AGENTS.md:4` bảo chọn skill trong `skills/`, nhưng trên repo consumer skill nằm ở `.claude/skills` hoặc `.agents/skills`.
- Bằng chứng: suy từ đọc file; vị trí cài skill đã chạy `init` để xác nhận.
- Cách sửa: chọn một ngôn ngữ cho phần agent đọc (khuyên tiếng Anh) và sửa lại đường dẫn.
- Công sức: S

### SA-19. Stub Cursor/Copilot gần như không dùng được

- Mức: P3
- Vị trí: `adapters/agent/cursor-rules.mdc`; `adapters/agent/copilot-instructions.md`; `adapters/agent/CLAUDE.md`.
- Lỗi: ba file đều là cùng một đoạn 229 byte, không có danh sách skill hay lệnh. `cursor-rules.mdc` không có frontmatter.
- Bằng chứng: suy từ đọc file (`wc -c`). Việc Cursor cần frontmatter `description`/`globs`/`alwaysApply` là theo hiểu biết sẵn có, chưa kiểm tài liệu Cursor rules trong phiên này.
- Cách sửa: xem mục Cursor/Copilot/Windsurf bên dưới.
- Công sức: S

### SA-20. Validator yếu so với chính mục đích của nó

- Mức: P3
- Vị trí: `tools/validate_skills.py:24-63`.
- Lỗi: validator chỉ kiểm frontmatter, các heading bắt buộc, chuỗi "Do NOT activate"/"Negative" trong thân, và không có đường dẫn tuyệt đối.
- Bằng chứng (suy từ đọc code): không kiểm
  - tham chiếu `--task` có trong `TASK_RULE_HINTS` (xem SA-01);
  - lệnh CLI được nhắc tới có tồn tại;
  - đường dẫn pattern tồn tại (xem SA-17);
  - tổng ký tự description (hiện khoảng 3.4k ký tự, khoảng 850 token mỗi phiên mỗi host; đã đo bằng script).
- Cách sửa: thêm bốn kiểm trên, cộng kiểm mẫu "Use when / Do not use" trong description (SA-06).
- Công sức: S

## Cursor / Copilot / Windsurf / Cline

Nên thêm Cursor và Copilot; công sức nhỏ (S). Cursor và VS Code Copilot đã đọc `.agents/skills`, nên chỉ cần:

- thêm host `cursor` và `copilot` vào `HOST_SKILL_DIRS`, dùng chung `.agents/skills`;
- managed block cho `.github/copilot-instructions.md` và `.cursor/rules/uxui.mdc`;
- dedupe theo SA-13.

Windsurf/Cline: chưa kiểm.

Nguồn: `https://cursor.com/docs/skills`, `https://code.visualstudio.com/docs/agents/reference/agent-skills-reference`

## Đề xuất nâng cấp lớn cho lớp agent

### SA-U1. Một nguồn chiếu dùng chung `.agents/skills`, cộng plugin Claude

Bỏ `.gemini/skills` và bỏ `adapters/*/skills` khỏi git và khỏi gói consumer. Chỉ sinh khi build release; CI kiểm drift và cài thử thật vào từng host. Liên quan: SA-03, SA-04, SA-05, SA-11, SA-12, SA-13.

### SA-U2. Viết lại skill theo kiểu chia tầng nạp

Còn khoảng 9 skill lõi với description dạng "Use when / Do not use". Phần tri thức miền (enterprise, banner, ai, theme, responsive) chuyển thành `references/*.md` nạp theo profile. Thêm ví dụ ledger đầu ra và script gọi CLI. Liên quan: SA-06, SA-07, SA-08, SA-17.

### SA-U3. Hợp đồng sống

`workflow-contracts.json` là nguồn duy nhất cho mode, release, task hint, profile mặc định và quyền tự kích hoạt. Từ đó sinh `SKILL_SPECS`, `TASK_RULE_HINTS`, `agents/openai.yaml` và `disable-model-invocation`; test kiểm mỗi skill có số rule > 0. Liên quan: SA-01, SA-09, SA-10, SA-20.

### SA-U4. Tận dụng hook và CLI của host

Hook `PostToolUse` chạy `uxui verify --scope changed` khi sửa file UI (Claude, Codex, Gemini đều có `hooks/hooks.json`). Plugin Claude ship `bin/uxui` để giải quyết PATH. Thêm subagent reviewer chỉ đọc cho `review`/`audit`. Liên quan: SA-02, SA-14, SA-16.

### SA-U5. Dựng bộ đánh giá kích hoạt skill

Khoảng 50 prompt có nhãn (UI, backend, chỗ dễ nhầm như audit/review) để đo kích hoạt đúng và nhầm trên Claude/Codex thật, thay cho trạng thái live-eval đang ghi `NOT_RUN` trong `docs/compatibility.md`. Liên quan: SA-05, SA-06, SA-07.

## Nguồn tài liệu host đã tra

- Agent Skills spec: `https://agentskills.io/specification`
- Claude Code plugin manifest: `https://code.claude.com/docs/en/plugins-reference`
- Claude Code marketplace: `https://code.claude.com/docs/en/plugins/marketplace-reference.md`
- Codex skills: `https://learn.chatgpt.com/docs/build-skills`
- Codex plugins/marketplace: `https://developers.openai.com/codex/plugins/build`
- Gemini CLI skills: `https://geminicli.com/docs/cli/skills/`
- Gemini CLI extensions: `https://geminicli.com/docs/extensions/reference/`
- Antigravity skills: `https://antigravity.google/docs/skills.md`
- Antigravity rules: `https://antigravity.google/docs/rules-workflows`
- Antigravity codelab: `https://codelabs.developers.google.com/getting-started-with-antigravity-skills`
- VS Code Copilot skills: `https://code.visualstudio.com/docs/agents/reference/agent-skills-reference`
- Cursor skills: `https://cursor.com/docs/skills`
