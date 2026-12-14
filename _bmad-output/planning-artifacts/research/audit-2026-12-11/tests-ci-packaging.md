# Audit: kiểm thử, build tools, CI/CD, đóng gói, vệ sinh repo

- Ngày: 2026-12-11
- Commit: `a1e18fb` (nhánh `main`, cây sạch lúc bắt đầu)
- Phạm vi đã soi: `tests/test_v4_suite.py`; `tools/*.py` (build_tokens, build_rule_index, build_skills, build_adapters, build_illustrations, validate_skills, verify, lint_consumer, browser_smoke, mutation_tests, run_suite, release, release_gate, install, stage_consumers, common); `.github/workflows/verify.yml`, `.github/workflows/release.yml`, `.github/pull_request_template.md`, `templates/ci/uxui-verify.yml`; `pyproject.toml`, `package.json`, `.gitignore`, `.editorconfig`, `adapters/stylelint.config.mjs`, `adapters/eslint.config.mjs`. Đọc thêm khi cần bằng chứng: `uxui_cli/release_builder.py`, `uxui_cli/verifier.py`, `uxui_cli/constants.py`, `uxui_cli/lifecycle.py` (đoạn `_current_commit_sha`).
- Cách kiểm:
  - Đọc code thật, rồi chạy thử trên bản sao repo trong `<tmp>/audit` (rsync, bỏ `.venv`, `dist`, `*.egg-info`, cache).
  - Venv riêng trong thư mục mktemp: `cov` (Python 3.13.17 + coverage 7.18.0 + pytest-cov + pip-audit), `py314` (Python 3.14.4), `tpl` (giả lập template CI consumer), `venv` (wheel cài non-editable, Python 3.15.2).
  - Coverage đo hai cách: pytest-cov thường và coverage `patch = subprocess` (bắt cả tiến trình con `uxui` / MCP).
  - `tools/run_suite.py` chạy bằng `.venv` của repo (chỉ chạy, không cài thêm), Chromium headless-shell có sẵn trên máy qua `CHROMIUM_PATH`; không tải trình duyệt mới.
  - `gh` chỉ dùng để đọc (run list, run log, repo settings).
- Ghi chú sự cố: trong lúc audit, một lệnh `pip install` trỏ vào repo gốc đã tạo `build/` và ghi lại `uxui_engineering.egg-info/` trong repo gốc; điều phối viên đã dọn `build/`. Sự cố này đồng thời là bằng chứng cho TP-18 (`.gitignore` thiếu `build/`).

## Số liệu

### Thời gian chạy test

| Môi trường | Kết quả | Thời gian |
|---|---|---|
| Local, Python 3.13.17 (bản sao) | 12 passed, 0 skipped | 16.47s (wall 18.1s) |
| Local, Python 3.14.4, `-W error::DeprecationWarning` | 12 passed | 14.02s |
| CI ubuntu-latest 3.13 (run 48236256600) | 12 passed | 8.68s |
| CI macos-latest 3.13 | 12 passed | 11.10s |
| CI windows-latest 3.11 | 12 passed | 38.35s |

Test chậm nhất (local): `test_real_cli_subprocess_all_subcommands_and_mcp_css_finding` 3.80s; setup fixture `two_releases` 1.83s; `test_l09_l10_crash_recovery_and_concurrent_lock` 1.62s; `test_l06_l07_l11_l12_l13_l14_full_lifecycle_transitions` 1.46s; `test_d01_reproducible_double_build` 1.38s.

### Coverage `uxui_cli` (branch, có tính subprocess)

| File | Stmts | Miss | Branch | BrPart | Cover | Chỉ pytest-cov thường |
|---|---|---|---|---|---|---|
| `uxui_cli/__init__.py` | 2 | 0 | 0 | 0 | 100% | 100% |
| `uxui_cli/constants.py` | 138 | 21 | 46 | 17 | 78% | 78% |
| `uxui_cli/context.py` | 149 | 38 | 82 | 17 | 69% | 42% |
| `uxui_cli/lifecycle.py` | 617 | 70 | 238 | 48 | 85% | 85% |
| `uxui_cli/main.py` | 207 | 26 | 40 | 5 | 85% | 0% |
| `uxui_cli/mcp_server.py` | 169 | 23 | 82 | 19 | 82% | 0% |
| `uxui_cli/migration.py` | 46 | 3 | 10 | 3 | 89% | 89% |
| `uxui_cli/ownership.py` | 98 | 9 | 36 | 9 | 87% | 87% |
| `uxui_cli/release_builder.py` | 106 | 3 | 32 | 6 | 93% | 93% |
| `uxui_cli/verifier.py` | 84 | 36 | 40 | 10 | 53% | 46% |
| Tổng `uxui_cli` | 1616 | 229 | 606 | 134 | khoảng 86% theo statement | 60% |

### Coverage `tools/`

| File | `tools/` trong repo (pytest) | Bản copy vendor chạy gián tiếp trong test | CI có chạy không |
|---|---|---|---|
| `tools/lint_consumer.py` | 0% | 75–84% | gián tiếp (vendor) |
| `tools/build_tokens.py` | 0% | 66% | `uxui verify --package` |
| `tools/common.py` | 0% | 92% | gián tiếp |
| `tools/verify.py` | 0% | 20% (chỉ nhánh consumer) | `uxui verify --package` |
| `tools/build_rule_index.py` | 0% | 14% | `uxui verify --package` |
| `tools/validate_skills.py` | 0% | — | có (step riêng) |
| `tools/build_skills.py`, `tools/build_adapters.py`, `tools/build_illustrations.py` | 0% | — | không |
| `tools/mutation_tests.py`, `tools/browser_smoke.py`, `tools/run_suite.py`, `tools/release.py`, `tools/release_gate.py`, `tools/stage_consumers.py`, `tools/install.py` | 0% | — | không |

### `tools/run_suite.py` (chạy trên bản sao)

| Cấu hình | Package | Consumer | Browser | Mutation | Binding | Thời gian |
|---|---|---|---|---|---|---|
| Mặc định (playwright 1.57.0 đòi `chromium_headless_shell-1200`, máy không có) | PASS 127 rules, 1092 contrast checks | marketing PASS, enterprise PASS | NOT RUN | NOT RUN (cả 20 họ) | FAIL | 2.84s |
| `CHROMIUM_PATH` = headless-shell 1255 có sẵn | PASS | PASS / PASS | 112/112 PASS | 20/20 họ, 52/52 case PASS | PASS | 17.65s |

### Build tools (bản sao)

Chạy `build_tokens`, `build_rule_index`, `build_skills`, `build_adapters`, `build_illustrations` hai lần liên tiếp: `git diff` rỗng sau lần 1, patch lần 1 và lần 2 giống nhau. Kết luận: file sinh khớp nguồn tại `a1e18fb`, build idempotent trên cùng máy.

### pip-audit và phiên bản mới

| Gói | Pin | Bản mới nhất trên PyPI | Lỗ hổng |
|---|---|---|---|
| tinycss2 | 1.5.1 | 1.5.1 | — |
| jsonschema | 4.26.0 | 4.26.0 | — |
| markdown-it-py | 4.2.0 | 4.3.0 | — |
| defusedxml | 0.7.1 | 0.7.1 | — |
| pyyaml | 6.0.2 | 6.0.4 | — |
| pytest | 8.3.5 | 9.2.0 | PYSEC-2026-1845, sửa ở 9.0.3 |
| playwright | 1.57.0 | 1.66.0 | — |
| beautifulsoup4 | 4.14.3 | 4.15.0 | — |
| setuptools (build, không chặn trên) | >=68 | 84.2.1 | — |

Lệnh: `pip-audit -r req-all.txt` → "Found 2 known vulnerabilities in 1 package: pytest 8.3.5 PYSEC-2026-1845 Fix 9.0.3".

## Phát hiện

### TP-01 — Cài bằng wheel thì CLI hỏng, có lệnh hỏng mà không báo lỗi
- Mức: critical
- Vị trí: `pyproject.toml:27-28` (`include = ["uxui_cli*"]`), `uxui_cli/constants.py:14` (`FRAMEWORK_ROOT = Path(__file__).resolve().parents[1]`), `uxui_cli/release_builder.py:181-256`
- Lỗi: wheel chỉ chứa `uxui_cli`, không có `skills/`, `tokens/`, `schemas/`, `tools/`, `core/`… `FRAMEWORK_ROOT` khi cài non-editable trỏ vào `site-packages`. Một số lệnh fail, một số lệnh trả rc=0 với kết quả rỗng hoặc sai.
- Bằng chứng (đã chạy, wheel cài vào venv mktemp, Python 3.15.2, chạy từ thư mục rỗng):
  - `uxui --version` → `uxui 4.0.0-alpha.1`, rc=0.
  - `uxui verify --package --json` → rc=1, `"error": "... can't open file '.../site-packages/tools/verify.py': [Errno 2] No such file or directory"`.
  - `uxui init --project <proj> --agents codex --dry-run --json` → rc=5, `"FileNotFoundError: ... '.../site-packages/schemas/design.config.v2.schema.json'"`, `reasonCode: INTERNAL_ERROR`.
  - `uxui skills list --json` → `"count": 0`, `"skills": []`, rc=0.
  - `uxui release build --version 4.0.0-alpha.1 --out rel --json` → rc=0; `consumer.zip` 284 byte chỉ chứa `MANIFEST.json`; `source.zip` 2 693 849 byte, 790 mục, gồm pip (452), markdown_it (68), jsonschema (38), pip dist-info (28)… tức là đóng gói cả `site-packages`.
- Cách sửa: đưa dữ liệu framework vào package (package-data hoặc thư mục `uxui_cli/_data` sinh lúc build, đọc qua `importlib.resources`); khi không tìm thấy dữ liệu (thiếu `skills/`, `tokens/`, `schemas/`) thì dừng với lỗi rõ ràng, không trả kết quả rỗng; `release build` từ chối chạy khi không ở checkout nguồn. Thêm job CI build wheel, cài vào venv sạch, chạy smoke `--version`, `verify --package`, `init --dry-run`, `skills list` (count phải bằng 18).
- Công sức: M

### TP-02 — `verify --scope changed` cho PASS sai khi file lỗi nằm trong thư mục chưa track
- Mức: high
- Vị trí: `uxui_cli/verifier.py:28-51` (`_git_changed_files`), `uxui_cli/verifier.py:172-185`
- Lỗi: `git status --porcelain` mặc định gộp thư mục chưa track thành `src/widgets/`; bộ lọc so khớp tên file chính xác nên mọi issue trong thư mục đó bị bỏ, trạng thái chuyển thành PASS. Đường dẫn porcelain tính từ git toplevel chứ không từ project root (monorepo lệch); tên file Unicode bị git quote nên không khớp.
- Bằng chứng (đã chạy phần thư mục chưa track; phần monorepo và Unicode suy từ đọc code): repo mẫu đã init, `git init` + commit, tạo `src/widgets/new.css` chứa `.bad{color:#ff0000}`. `git status --porcelain` in `?? src/widgets/`. `run_verify(scope="full")` → exit 1, FAIL, 1 issue `FND-001` ở `src/widgets/new.css`. `run_verify(scope="changed")` → exit 0, PASS, `issues: []`, dù `checkedFiles` có `src/widgets/new.css`. Coverage cho thấy `verifier.py:29-51` và `175-185` không có test nào chạy.
- Cách sửa: dùng `git -C <root> status --porcelain=v1 -z --untracked-files=all` và chuẩn hoá đường dẫn về project root (`git rev-parse --show-prefix` hoặc `--relative`); tắt quote bằng `-z`. Thêm test cho thư mục chưa track, project root là thư mục con của repo git, tên file Unicode, file đổi tên.
- Công sức: S

### TP-03 — Release build quét cả cây làm việc, rò file bí mật vào source zip
- Mức: high
- Vị trí: `uxui_cli/release_builder.py:66-76`, `uxui_cli/release_builder.py:100-106`, `uxui_cli/constants.py:29` (`IGNORED_DIRS`), `uxui_cli/lifecycle.py:1139-1146` (`_current_commit_sha`)
- Lỗi: `_iter_repo_files` duyệt `rglob("*")` trên đĩa, chỉ bỏ `.git`, `__pycache__`, `node_modules`, `.venv`, `.pytest_cache` và vài thư mục đầu (`verification`, `dist`, `work`, `.uxui`, `vendor`). Mọi file chưa track (bí mật, cấu hình máy, artefact build) đều vào source zip. `_current_commit_sha` không kiểm cây dirty nên `commitSha` trong `release-manifest.json` có thể ghi commit sạch cho nội dung đã sửa.
- Bằng chứng (đã chạy, trên bản sao): tạo `.env` (`API_KEY=dummy`) và `.claude/settings.local.json`, chạy `uxui release build --version 4.0.0-alpha.1 --out rel2 --json`. Source zip chứa `.claude/settings.local.json`, `.coverage`, `.env`, `uxui_engineering.egg-info/PKG-INFO`, `SOURCES.txt`, `dependency_links.txt`, `entry_points.txt`, `requires.txt`, `top_level.txt`. Phần commit dirty: suy từ đọc code.
- Cách sửa: lấy danh sách file bằng `git ls-files -z` (hoặc build từ `git archive HEAD`); gặp cây dirty thì từ chối trừ khi có `--allow-dirty`, và khi đó ghi `commitSha` kèm hậu tố `-dirty`.
- Công sức: S

### TP-04 — `--version` chỉ đóng dấu một phần; `release.yml` không kiểm version khớp code hay tag
- Mức: high
- Vị trí: `uxui_cli/release_builder.py:119-135`, `uxui_cli/release_builder.py:216-222`, `.github/workflows/release.yml:5-9`, `.github/workflows/release.yml:33-34`
- Lỗi: release builder chỉ sửa `tools/common.py`, `rule-index.json` và `MANIFEST.json` theo version truyền vào; manifest adapter, `tokens.bundle.json`, adapter zip và CLI giữ version của code. `release.yml` nhận version tự do qua `workflow_dispatch`, không so với `uxui_cli.constants.VERSION` hay tag git.
- Bằng chứng (đã chạy): `uxui release build --version 9.9.9`, đọc consumer zip:
  - `MANIFEST.json`, `rule-index.json`, `tools/common.py` → `9.9.9`.
  - `adapters/antigravity/manifest.json`, `adapters/claude/.claude-plugin/plugin.json`, `adapters/claude/uxui-compat.json`, `adapters/codex/.codex-plugin/plugin.json`, `adapters/gemini/gemini-extension.json`, `tokens/tokens.bundle.json` → `4.0.0-alpha.1`.
- Cách sửa: trong `release.yml`, fail nếu input khác `python -c "import uxui_cli.constants as c; print(c.VERSION)"` hoặc khác `GITHUB_REF_NAME` khi chạy theo tag; bỏ cơ chế đóng dấu lại trong builder (version đi từ nguồn), hoặc đóng dấu đủ mọi file và adapter zip. Bộ test hiện dùng cơ chế đóng dấu để giả lập alpha.2 và 5.0.0; cần fixture riêng thay thế.
- Công sức: S

### TP-05 — Phiên bản khai ở khoảng 12 chỗ, nhiều chỗ còn v3, không có check nhất quán
- Mức: medium
- Vị trí:
  - Còn v3: `package.json:3` (`3.0.0-rc.1`), `RELEASE.md:1` (`# Release status — v3.0.0-rc.1`), `RULEBOOK.md:1` (`Universal UX/UI Rulebook v3.0.0-rc.1`), `governance/rule-baseline.json:243`, `tokens/coverage-contract.json:1019`, `tools/build_illustrations.py:26` (in chữ `v3.0 RC` vào cả 11 file `images/*.svg`).
  - Khai v4 rời rạc: `pyproject.toml:7` (`4.0.0a1`), `uxui_cli/constants.py:16`, `tools/common.py:6`, `adapters/claude/marketplace.json:12`, `adapters/claude/uxui-compat.json:2`, `adapters/claude/.claude-plugin/plugin.json:8`, `adapters/codex/.agents/plugins/marketplace.json:7`, `adapters/codex/.codex-plugin/plugin.json:6`, `adapters/gemini/gemini-extension.json:7`, `adapters/antigravity/manifest.json:45`, `rule-index.json:2404`.
  - Hợp lệ, giữ nguyên: `schemas/design.config.v1.schema.json:167` (schema v1 cũ), các tài liệu lịch sử trong `docs/` và `governance/audit-register.md`.
- Lỗi: không có nguồn version duy nhất, không có test so khớp; tài liệu phát hành và gói npm vẫn tự nhận v3.
- Bằng chứng (đã chạy): `git grep -nE "3\.0\.0-rc|v3\.0|rc\.1"` và `git grep -n "4.0.0"` trên các file trên.
- Cách sửa: lấy `uxui_cli.constants.VERSION` làm nguồn duy nhất (pyproject dùng `dynamic = ["version"]`), `tools/common.py` import hoặc sinh từ đó, manifest adapter đã sinh từ `VERSION` của tools; cập nhật `package.json`, `RELEASE.md`, `RULEBOOK.md`, `build_illustrations.py`; thêm test quét mọi file manifest phải bằng `VERSION`.
- Công sức: S

### TP-06 — CI không có bước «build lại rồi `git diff --exit-code`»; drift skills và adapters lọt qua
- Mức: medium
- Vị trí: `.github/workflows/verify.yml:30-35`, `tools/validate_skills.py:24-63`, `tools/verify.py` (hàm `package`, chỉ kiểm drift tokens và rule-index)
- Lỗi: CI chỉ kiểm drift của tokens và `rule-index.json`. `skills/*/SKILL.md` sinh từ `tools/build_skills.py` (nội dung nằm trong Python), `adapters/*/skills` sinh từ `tools/build_adapters.py`, `images/*.svg` sinh từ `tools/build_illustrations.py`; sửa tay các file này không bị bắt và sẽ mất ở lần build sau.
- Bằng chứng (đã chạy, bản sao): thêm dòng vào `skills/uxui-accessibility/SKILL.md` và `adapters/antigravity/skills/uxui-accessibility/SKILL.md`; `python tools/validate_skills.py` → `"status": "PASS"`, rc=0; `uxui verify --package --json` → rc=0.
- Cách sửa: thêm step CI chạy 5 build tool (`build_tokens`, `build_rule_index`, `build_skills`, `build_adapters`, `build_illustrations`) rồi `git diff --exit-code` và `test -z "$(git status --porcelain)"`.
- Công sức: S

### TP-07 — Generator không dọn skill cũ, báo số lượng sai
- Mức: medium
- Vị trí: `tools/build_skills.py:360-364`, `tools/build_adapters.py:12-22`, `tools/validate_skills.py:24-63`
- Lỗi: `build_skills` chỉ ghi các skill trong `SKILL_SPECS`, không xoá thư mục thừa trong `skills/`. `_copy_canonical_skills` chép mọi `skills/*/SKILL.md` (glob) sang adapter, nên skill thừa hoặc chưa track lan sang mọi host. Thông báo cuối in cứng "18 skills each". `validate_skills` có kiểm catalog ở `skills/` nhưng không kiểm `adapters/*/skills`.
- Bằng chứng (đã chạy, bản sao): tạo `skills/uxui-zombie/SKILL.md`, chạy `build_skills` rồi `build_adapters` → in "Built 5 host adapters (18 skills each, hash-identical)" nhưng `git status` có `adapters/{antigravity,claude,codex,gemini}/skills/uxui-zombie/`, `ls adapters/codex/skills | wc -l` = 19. `validate_skills` → rc=1, `"uxui-zombie: invalid description length"` (bắt được ở `skills/`, không kiểm adapter).
- Cách sửa: `build_skills` xoá thư mục không có trong `SKILL_SPECS`; `build_adapters` chép theo danh sách trong `workflows/workflow-contracts.json`, in số thật; `validate_skills` kiểm mỗi `adapters/<host>/skills` có đúng tập skill và hash bằng bản canonical.
- Công sức: S

### TP-08 — Suite trình duyệt và negative regression (V-01..V-20) không chạy trong CI
- Mức: medium
- Vị trí: `.github/workflows/verify.yml` (không có job), `tools/mutation_tests.py:94` (`with sync_playwright() as pw:` bao gần hết các case), `tools/browser_smoke.py:42-44` (`launch`), `pyproject.toml:20` (`playwright==1.57.0`)
- Lỗi: `docs/v4-verification-report.md` ghi 112/112 browser và 52/52 mutation PASS nhưng không pipeline nào chạy lại. Các case không cần trình duyệt (V-01..V-07, V-12, V-13, V-15..V-19) nằm trong khối playwright, nên thiếu Chromium là cả 20 họ ra NOT RUN. `launch()` luôn thêm `--no-sandbox` khi có `CHROMIUM_PATH`.
- Bằng chứng (đã chạy, bản sao, `.venv` repo): `tools/release.py --out rdist` rồi `tools/run_suite.py --dist rdist/consumer --out evid` → browser và mutation `NOT RUN` ("Executable doesn't exist at .../chromium_headless_shell-1200/..."), `Binding Required job did not PASS browser`, Suite FAIL, 2.84s. Với `CHROMIUM_PATH` trỏ headless-shell 1255: Browser `{'PASS': 112}`, Mutation `{'PASS': 20} {'PASS': 52}`, Suite PASS, binding PASS, 17.65s.
- Cách sửa: thêm job ubuntu: `pip install -e .[browser]`, `python -m playwright install --with-deps chromium`, `python tools/release.py --out <tmp>`, `python tools/run_suite.py ...`, upload evidence. Tách các case không cần trình duyệt ra trước khối `sync_playwright`. Bỏ `--no-sandbox` mặc định (chỉ bật qua biến riêng khi chạy trong container).
- Công sức: M

### TP-09 — `mutation_tests.py` không phải mutation testing thật
- Mức: medium
- Vị trí: `tools/mutation_tests.py` (toàn file), `docs/v4-verification-report.md:16`
- Lỗi: các ca V-01..V-20 là negative regression / fault injection trên dữ liệu đầu vào (tokens, config, SVG, Markdown, evidence, CSS/JS fixture) và kiểm chúng bị từ chối. Không có bước đột biến mã nguồn `uxui_cli` hay `tools` để đo khả năng bắt lỗi của bộ test. Tên gọi dễ khiến người đọc tưởng đã có mutation score.
- Bằng chứng: suy từ đọc code (hàm `run`, các `case('V-xx', ...)`, hàm `rejected`).
- Cách sửa: đổi tên thành "negative regression suite" trong code và tài liệu; nếu cần mutation thật, chạy `mutmut` hoặc `cosmic-ray` trên `uxui_cli/verifier.py`, `uxui_cli/lifecycle.py`, `uxui_cli/ownership.py` theo lịch nightly, ghi mutation score vào evidence.
- Công sức: M

### TP-10 — CI chưa cứng hoá supply chain
- Mức: medium
- Vị trí: `.github/workflows/verify.yml:22-23`, `.github/workflows/verify.yml:27-29`, `.github/workflows/release.yml:20-21`, `.github/workflows/release.yml:36`, `templates/ci/uxui-verify.yml:18-19`, `pyproject.toml:2`
- Lỗi: action pin theo tag (`actions/checkout@v4`, `actions/setup-python@v5`, `actions/upload-artifact@v4`), không theo SHA; các bản này chạy Node 20 đã deprecated. Không có `persist-credentials: false`, `concurrency`, `timeout-minutes`, cache pip. `python -m pip install --upgrade pip` không pin. Build isolation kéo `setuptools>=68` không chặn trên.
- Bằng chứng (đã chạy): `gh run view 48236256600` → "Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, actions/setup-python@v5" trên cả 6 job. Phần còn lại: đọc YAML.
- Cách sửa: pin SHA cho `actions/checkout` v5 / `actions/setup-python` v6 / `actions/upload-artifact` (kèm comment tag); thêm `persist-credentials: false`, `concurrency: { group: ${{ github.workflow }}-${{ github.ref }}, cancel-in-progress: true }`, `timeout-minutes`, `cache: pip`; pin pip và setuptools; thêm `.github/dependabot.yml` cho `github-actions` và `pip`. Cân nhắc thêm 3.12 và 3.14 vào matrix (đã chạy pass trên 3.14.4).
- Công sức: S

### TP-11 — `release.yml` chưa sẵn sàng phát hành
- Mức: medium
- Vị trí: `.github/workflows/release.yml:5-9`, `.github/workflows/release.yml:31-38`, `.github/workflows/release.yml:40-46`
- Lỗi:
  - `${{ inputs.release_version }}` nội suy thẳng vào `run:` → rủi ro script injection (chỉ người có quyền dispatch, nhưng zizmor/actionlint sẽ cảnh báo).
  - Không có attestation hay provenance (`actions/attest-build-provenance`, quyền `id-token: write`, `attestations: write`).
  - "Deterministic double-build" chỉ build hai lần trên cùng runner, cùng cây; không chứng minh tái lập giữa máy hay OS (xem TP-17).
  - Job `publish` để `if: false`.
  - Workflow chưa từng chạy.
- Bằng chứng (đã chạy): `gh run list -w release.yml -L 5` → rỗng. Phần còn lại: đọc YAML.
- Cách sửa: đưa input qua `env: RELEASE_VERSION: ${{ inputs.release_version }}` và kiểm regex SemVer trước khi dùng; thêm bước attest cho các zip và `SHA256SUMS.txt`; thêm job build lại trên OS khác (hoặc runner khác) rồi so `SHA256SUMS.txt`; chạy thử workflow một lần với version prerelease.
- Công sức: M

### TP-12 — Pin dependency lặp ở 5 nơi, không lockfile hay hash, có CVE
- Mức: medium
- Vị trí: `pyproject.toml:10-16`, `pyproject.toml:18-20`, `.github/workflows/verify.yml:29`, `.github/workflows/release.yml:25`, `tools/requirements.txt`, `tools/requirements-browser.txt`, `uxui_cli/release_builder.py:158-178` (SBOM hardcode), `tools/validate_skills.py:8`
- Lỗi:
  - Cùng bộ pin chép tay ở pyproject, 2 workflow, requirements và SBOM; đổi một chỗ là lệch.
  - CI cài `pip install --no-deps -e .` nên dependency khai trong pyproject không bao giờ được kiểm.
  - SBOM liệt kê tay 5 gói, thiếu dependency bắc cầu (attrs, referencing, jsonschema-specifications, rpds-py, webencodings, mdurl…).
  - `tools/requirements.txt` thiếu `pyyaml` trong khi `tools/validate_skills.py:8` `import yaml` và file này được ship cho consumer (`CONSUMER_TOOLS`); requirements tự ghi "transitive lock pending".
  - pytest 8.3.5 dính PYSEC-2026-1845.
- Bằng chứng (đã chạy): `pip-audit -r req-all.txt` → "Found 2 known vulnerabilities in 1 package — pytest 8.3.5 PYSEC-2026-1845 Fix 9.0.3"; tra PyPI: markdown-it-py 4.3.0, pyyaml 6.0.4, pytest 9.2.0, playwright 1.66.0, beautifulsoup4 4.15.0. Phần lặp pin: đọc file.
- Cách sửa: `uv lock` (hoặc `pip-compile --generate-hashes`) làm nguồn duy nhất; CI cài `pip install --require-hashes -r requirements.lock` rồi `pip install --no-deps -e .`; SBOM sinh từ lockfile (hoặc `cyclonedx-py`); thêm `pyyaml` vào `tools/requirements.txt`; nâng pytest lên ≥9.0.3.
- Công sức: M

### TP-13 — Template CI consumer chạy được nhưng tự kiểm chính nó
- Mức: medium
- Vị trí: `templates/ci/uxui-verify.yml:14-24`
- Lỗi: verifier code (`vendor/rulebook/tools/verify.py`), `MANIFEST.json` và pin (`design.config.json` → `packageManifestSha256`) cùng nằm trong repo consumer; PR sửa cả ba thì CI vẫn qua. Template dùng `tools/verify.py` cũ chứ không dùng `uxui verify` (CLI v4, có kiểm `.uxui/lock.json`). Requirements không có hash. Chạy xong để lại `vendor/rulebook/tools/__pycache__/` chưa track. Action không pin SHA, thiếu `persist-credentials: false`, `timeout-minutes`.
- Bằng chứng (đã chạy, repo mẫu đã init, venv `tpl` cài `vendor/rulebook/tools/requirements.txt`):
  - Cây sạch: `python vendor/rulebook/tools/verify.py --mode consumer --root .` → rc=0.
  - Có CSS lỗi: FAIL, issue `FND-001` ở `src/widgets/new.css`.
  - Sửa `vendor/rulebook/tokens/tokens.css`: FAIL `"Manifest file list or SHA-256 mismatch"`.
  - Sửa `vendor/rulebook/tools/lint_consumer.py`: FAIL `"Manifest file list or SHA-256 mismatch"`.
  - Sửa `tokens.css` và cập nhật hash trong `MANIFEST.json` cho khớp: FAIL `"Consumer package manifest pin mismatch"` (pin trong `design.config.json` vẫn bắt được).
  - Sau khi chạy: `git status` có `?? vendor/rulebook/tools/__pycache__/`.
  - Phần "PR sửa cả verifier lẫn pin thì qua": suy từ đọc code.
- Cách sửa: template lấy pin từ nhánh gốc (`git show origin/${{ github.base_ref }}:.uxui/lock.json`), tải consumer zip của release tương ứng và so SHA trước khi tin `vendor/`; chạy bằng `python -B`; dùng `uxui verify --scope full --json` khi CLI cài được bằng wheel (sau TP-01); requirements có hash; pin SHA action.
- Công sức: M

### TP-14 — Phần còn thiếu test; phân loại exit code dựa vào so chuỗi
- Mức: low
- Vị trí: `uxui_cli/context.py:140-181`, `uxui_cli/context.py:230-248`, `uxui_cli/verifier.py:29-51`, `uxui_cli/verifier.py:175-201`, `tests/test_v4_suite.py:201-310`
- Lỗi: các nhánh trên không có test (xem bảng coverage). `verifier.py:191-201` chọn exit code bằng cách tìm chữ `schema`, `config`, `placeholder`, `pin mismatch`, `manifest` trong thông báo lỗi; đổi câu chữ thông báo là đổi exit code. Nhiều test dài gói nhiều kịch bản trong một hàm (ví dụ L-06, L-07, L-11..L-14 trong `test_l06_l07_l11_l12_l13_l14_full_lifecycle_transitions`), fail ở đâu cũng khó biết bước nào.
- Bằng chứng (đã chạy): báo cáo coverage `--cov-branch` nêu ở phần số liệu. Phần so chuỗi: đọc code.
- Cách sửa: vendor `verify.py` trả `reasonCode` có cấu trúc, verifier ánh xạ theo mã; tách test theo kịch bản, dùng `pytest.mark.parametrize`; thêm test cho `context.py` (các nhánh pin/strict) và `verify --scope changed`.
- Công sức: M

### TP-15 — Test phụ thuộc trạng thái máy
- Mức: low
- Vị trí: `tests/test_v4_suite.py:582-583`, `tests/test_v4_suite.py:62-68`
- Lỗi: `shutil.which("uxui")` lấy bất kỳ `uxui` nào trên PATH (có thể là bản cài global khác code đang test); chỉ khi không có mới rơi về venv hiện tại. Fixture `two_releases` build từ cây làm việc (`FRAMEWORK_ROOT`), nên file chưa track ảnh hưởng nội dung release (TP-03).
- Bằng chứng: suy từ đọc code; `which -a uxui` trên máy audit → "uxui not found" (nên lần chạy này đi nhánh fallback).
- Cách sửa: luôn chạy `[sys.executable, "-m", "uxui_cli.main", ...]` hoặc entry point cạnh `sys.executable`; fixture build từ `git archive HEAD` vào `tmp_path`.
- Công sức: S

### TP-16 — Hai bộ build release song song, logic khác nhau
- Mức: low
- Vị trí: `tools/release.py:1-32` (`FIXED` ngày `(2026,12,7,0,0,0)` trong `zip_tree`, loại `verification`, `dist`, `work`, `vendor`), `uxui_cli/release_builder.py:63` (`FIXED_ZIP_DATE = (2026, 12, 9, 0, 0, 0)`, loại thêm `.uxui`), `tools/install.py`, `tools/stage_consumers.py` (trùng chức năng với `uxui_cli/lifecycle.py`)
- Lỗi: hai đường build và cài cho cùng một sản phẩm; `tools/run_suite.py` kiểm bản build từ `tools/release.py`, còn người dùng phát hành bằng `uxui release build`. Evidence của suite không chứng minh cho artefact thực phát hành.
- Bằng chứng: suy từ đọc code; đã chạy `tools/release.py --out rdist` (in hash source/consumer manifest khác với manifest từ `uxui release build`).
- Cách sửa: `run_suite` và `stage_consumers` gọi `uxui_cli.release_builder` và `uxui_cli.lifecycle`; bỏ `tools/release.py` và `tools/install.py` khỏi đường chính (hoặc chỉ giữ cho consumer v3).
- Công sức: S

### TP-17 — Không có `.gitattributes`, build không tái lập giữa OS
- Mức: low
- Vị trí: gốc repo (thiếu `.gitattributes`), `uxui_cli/release_builder.py:79-90`, `.github/workflows/verify.yml:17` (matrix có windows-latest)
- Lỗi: runner Windows checkout với `core.autocrlf=true` mặc định nên file text thành CRLF; hash trong `MANIFEST.json`, consumer zip và `SHA256SUMS.txt` khác giữa Linux và Windows, trái cam kết D-01. Test vẫn pass vì `read_text` chuẩn hoá xuống dòng.
- Bằng chứng: suy từ đọc code (không có `.gitattributes` trong `git ls-files`; chưa build trên Windows để so).
- Cách sửa: thêm `.gitattributes` với `* text=auto eol=lf`, khai binary cho ảnh nhị phân; thêm job so `SHA256SUMS.txt` giữa ubuntu và windows.
- Công sức: S

### TP-18 — Vệ sinh repo
- Mức: low
- Vị trí: `.gitignore`, `.github/pull_request_template.md`, gốc repo
- Lỗi: `.gitignore` thiếu `build/`, `.coverage`, `htmlcov/`, `.env*`, `.DS_Store`, `.claude/settings.local.json`. Không có `SECURITY.md`, `CONTRIBUTING.md`, `CODEOWNERS`, `.github/dependabot.yml`. `LICENSE-NOTICE.md` cố ý không cấp license (cần chủ repo quyết, không tự sửa). PR template không nhắc lệnh v4 (`uxui verify --package`, `pytest tests/`, `tools/validate_skills.py`).
- Bằng chứng (đã chạy): sau `pip install` vào repo gốc, `git status --short --ignored` hiện `?? build/` (không bị ignore); `ls SECURITY* CONTRIBUTING* CODEOWNERS .github/dependabot.yml .pre-commit-config.yaml` → không có.
- Cách sửa: bổ sung các mục `.gitignore`; thêm `SECURITY.md` (kênh báo lỗi), `CODEOWNERS`, dependabot; cập nhật PR template với checklist lệnh v4.
- Công sức: S

### TP-19 — File sinh ra cỡ lớn đang được track
- Mức: low
- Vị trí: `tokens/tokens.bundle.json` (1 234 683 byte), `tokens/tokens.css` (288 109 byte), `rule-index.json` (134 912 byte)
- Lỗi: `tokens.bundle.json` chỉ được `uxui_cli/mcp_server.py:62-64`, `tools/browser_smoke.py:56`, `tools/mutation_tests.py:44` dùng; diff mỗi lần đổi token rất lớn, review khó.
- Bằng chứng (đã chạy): liệt kê kích thước file track bằng `git ls-files` + `wc -c`; `git grep -n "tokens.bundle"` trong `*.py`.
- Cách sửa: bỏ khỏi git, sinh lúc build release (consumer zip vẫn chứa) và giữ kiểm drift theo TP-06; nếu cần giữ để consumer offline thì đánh dấu `linguist-generated=true` trong `.gitattributes`.
- Công sức: S

### TP-20 — Không có công cụ chất lượng code
- Mức: low
- Vị trí: `pyproject.toml` (không có `[tool.pytest.ini_options]`, `[tool.ruff]`, `[tool.mypy]`), gốc repo (không có `.pre-commit-config.yaml`), `tools/verify.py`, `tools/mutation_tests.py`, `tools/build_tokens.py` (code nén nhiều lệnh trên một dòng), `tools/build_skills.py` (368 dòng), `package.json:6-9`
- Lỗi: không có ruff, mypy, pre-commit, cấu hình pytest (`testpaths`, `--strict-markers`, `-W error`). Code trong `tools/` viết kiểu nén một dòng, nên coverage theo dòng gần như vô nghĩa và khó review. `build_skills.py` 368 dòng, vượt hạn 360. `package.json` không có lockfile, lệnh lint npm không chạy trong CI, glob `consumers/*/src/**/*.js` không khớp `.mjs` dù `adapters/eslint.config.mjs` khai `**/*.mjs`.
- Bằng chứng (đã chạy): `wc -l tools/*.py`; đọc `pyproject.toml`, `package.json`, `adapters/eslint.config.mjs`.
- Cách sửa: thêm ruff (format + lint) và mypy cho `uxui_cli`, pre-commit chạy ruff + validate_skills + regen-diff; khai `[tool.pytest.ini_options]`; format lại `tools/` dần theo file; tách `build_skills.py` (dữ liệu skill ra file YAML/JSON, generator riêng); thêm `package-lock.json` và job lint npm, hoặc ghi rõ adapter npm là tuỳ chọn không kiểm.
- Công sức: M

## Đề xuất nâng cấp

### TP-U1 — Job "packaging smoke"
Build wheel, cài vào venv sạch, chạy `uxui --version`, `uxui verify --package --json`, `uxui init --dry-run --json`, `uxui skills list --json` (count = 18) trên ubuntu, macos, windows. Chặn hồi quy kiểu TP-01.

### TP-U2 — Job "regen + diff" và job "browser / negative suite" làm required check
Regen + diff theo TP-06 và TP-07; browser và negative suite theo TP-08 (ubuntu, Chromium khớp bản playwright pin, khoảng 20s), upload evidence làm artefact.

### TP-U3 — Một nguồn version và một nguồn dependency
`uxui_cli.constants.VERSION` cho mọi manifest và tài liệu phát hành (TP-04, TP-05); `uv.lock` có hash cho CI, requirements consumer và SBOM (TP-12).

### TP-U4 — Release cứng hoá supply chain
File lấy bằng `git archive`, chặn cây dirty (TP-03), `.gitattributes` (TP-17), pin SHA action (TP-10), attestation/provenance, input qua `env` và kiểm SemVer, so tag (TP-11).

### TP-U5 — Tái cấu trúc bộ test và đặt ngưỡng coverage
Chia `tests/test_v4_suite.py` theo domain (lifecycle, archive, mcp, verify, release); đo coverage có subprocess (`[run] patch = subprocess`) và đặt ngưỡng (ví dụ 85% branch cho `uxui_cli`); thêm test cho `verify --scope changed` và `context.py` (TP-02, TP-14); chạy mutmut theo lịch cho `uxui_cli/verifier.py` và `uxui_cli/ownership.py` (TP-09).
