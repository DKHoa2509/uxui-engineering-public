# Story 7.6 — Ghi chú hoàn tất: đo trên bản sao Chuẩn đích (lượt đo lại 2026-12-14)

Trạng thái story: `done`. Các mục «kiểm bằng người duyệt» đã duyệt ngày 2026-12-14; xem §9.
Lượt đo trước (commit 5c19480) bị thay bởi lượt này. Lượt này đo trên Framework `feat/r2` HEAD `2cbfbfb`, đã có
Story 7.6a và các bản sửa e57d3a4, cc9d170, 0c2f349, 34e4fe8, 769708a, f01ad40.

## 1. Máy, phần mềm, điều kiện đo

- Máy: Apple M1 Pro, 8 nhân, RAM 16 GB, macOS 27.2.1 (26B131), arm64. Máy dùng chung với dự án khác.
- Python: CPython 3.13.17 (`.venv` của repo; trường `environment` của Envelope cũng ghi như vậy). Công cụ: git 2.54.0, openrsync (protocol 29).
- CLI đo: bản clone Framework tạm ở commit `2cbfbfb` cộng hai commit fixture phát hành (cách làm của fixture
  `two_releases`, Story 2.10b). X = `4.99.0` (commit `f7f9a8d`), Y = `5.0.0` (commit `20f280a`), cùng Kênh. Cả hai
  phiên bản được thêm vào Trust catalog bằng `tools/trust_catalog.py add`, nên `runtimeTrust` là `catalog`. Payload
  Runtime của clone dựng bằng `tools/build_runtime_payload.py`. SHA-256 ZIP consumer: X `f3e4c2fc…2304a`,
  Y `33114b59…fe5a`; người đo tự tính và truyền bằng `--sha256`.
- Mọi lệnh `uxui` chạy với `HOME`, `CLAUDE_CONFIG_DIR`, `CODEX_HOME`, `XDG_*` trỏ vào thư mục tạm. `TMPDIR`
  riêng cho từng mốc cache (cache verify AD-21 nằm dưới `TMPDIR`): thư mục mới là cache trống, dùng lại là cache đã có.
- Tải máy: load 1 phút lúc bắt đầu là 15–47 (dự án khác chạy vitest, Codex…). Mỗi số đo thời gian bên dưới ghi kèm
  load 1 phút và % CPU rảnh (`top -l 2 -n 0 -s 2`) lúc bắt đầu và lúc kết thúc. Theo chỉ thị của điều phối
  (2026-12-14): số đo dưới tải mà vẫn nằm trong ngân sách thì tính là đạt, vì tải chỉ làm chậm thêm nên số đo là
  cận trên. Số đo dưới tải mà vượt ngân sách thì ghi «chưa kết luận được: máy đang tải» và đưa vào danh sách đo lại.
  `A-init` đo lúc load 1 phút = 7,95, trước khi có quy định ghi % rảnh.

## 2. Bản sao và ảnh chụp ban đầu

- Bốn bản A–D trong một thư mục `mktemp -d`, dựng bằng
  `rsync -a --exclude node_modules --exclude .playwright-mcp --exclude .worktrees --exclude /.git/worktrees`.
  Các file gitignored `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.agents/` được giữ.
- Chuẩn đích gốc là repo thường, không phải worktree liên kết (`--git-dir` = `--git-common-dir` = `.git`). Mỗi bản có `.git`
  riêng: gitdir và common dir đều nằm trong thư mục tạm (đã kiểm bằng `rev-parse --absolute-git-dir` và
  `--git-common-dir`). Đã bỏ `.git/worktrees`, chạy `worktree prune` (mỗi bản còn đúng 1 worktree), trỏ
  `core.hooksPath` về `.githooks` của chính bản sao, và xoá cấu hình remote bằng `config --remove-section remote.origin`.
  `git remote remove` không dùng được vì vướng khoá ref.
- HEAD và 8 mục status khớp đầu/cuối trên các bản A, B, C, D.
- Ảnh chụp SHA-256 mọi file ngoài `.git/`: 45.975 file mỗi bản. Ảnh chụp được lưu ngoài bản sao (`snap-<X>-0.json`).
- Cấu hình dùng chung cho A–D: config `init --dry-run` sinh ra (22 App scope) thêm `"paths": {"root": "docs/uxui"}`.
  Không có khoá `paths` nào khác; các khoá alpha.1 `*Ref` vẫn giữ.

### 2.1 Custom property thật trước khi dựng Token bridge (bản D)

| File | Selector | Số custom property |
|---|---|---|
| `packages/pkg-ui/src/styles/index.css` | `@layer base` › `:root` | 186 |
| | `@layer base` › `.dark` | 84 |
| | `@layer base` › `.dark .print-surface` | 26 (định nghĩa lại `--background`, `--border`, `--card`, `--card-foreground`, `--foreground`, `--muted`, `--muted-foreground`, và các biến `--print-*`, `--primary-50/100/500/600/700`, `--error-700`, `--info-700`, `--success-700`, `--warning-700`) |
| `apps/app-01/src/index.css` | `@layer base` › `:root` / `.dark` | 73 / 30 |
| | `:root` / `.dark` ngoài layer | 1 (`--scope-bottom-nav-h`) / 2 (`--local-bg`, `--local-line`) |
| | `@media (max-width: 1023.98px)` › `html[data-scope-bottom-nav='on']` | 1 (`--scope-bottom-nav-h`) |
| `apps/app-02/src/index.css` | `:root` | 151 |
| `apps/app-07/src/index.css` | `:root` / `.dark` | 27 / 27 |
| `apps/app-08/src/index.css` | `:root` | 23 |
| `apps/app-04/src/index.css` | `@layer base` › `:root` / `.dark` | 4 / 4 |
| `apps/app-06/src/index.css` | `@layer base` › `:root` / `.dark` | 2 / 2 |
| `apps/app-05`, `apps/app-03`, `apps/app-09` | — | 0 |

Research §2.4 không liệt kê sáu biến sau, nhưng cả sáu đều có định nghĩa: `--card` (pkg-ui `:root`/`.dark`/`.dark .print-surface`, app-02,
app-07 `.dark`), `--popover` (pkg-ui, app-02, app-07), `--input` và `--ring` (pkg-ui, app-02,
app-07, app-08), `--accent` và `--secondary-foreground` (pkg-ui, app-02).

## 3. Chuỗi cài đặt trên A, chặn sửa tay trên B và C (SM-3)

| Bước trên A | exit | Thời gian | load 1′ đầu / cuối | CPU rảnh đầu / cuối | Lock |
|---|---|---|---|---|---|
| `init --apply` X | 0 | 2,15 s | 7,95 / 7,95 | (chưa ghi) | 4.99.0, runtimeDigest `764b9b6c…a531b` |
| `update --to 5.0.0 --artifact <zip-Y> --sha256 <hash-Y> --allow-major --apply` | 0 | 0,89 s | 10,50 / 10,30 | 33,3% / 32,5% | 5.0.0, `d3a4dfc5…0723` |
| `rollback --to 4.99.0 --apply` | 0 | 0,62 s | 9,26 / 9,08 | 17,3% / 29,3% | 4.99.0, `764b9b6c…a531b` (khớp digest trước khi update) |
| `uninstall --apply` | 0 | 0,50 s | 8,37 / 8,37 | 27,6% / 22,4% | đã gỡ (không còn `.uxui/lock.json`) |

- `update` dùng thêm `--allow-major` (X → Y khác số major), như AC đã sửa nêu rõ.
- Backup slot X có mặt sau `update`: `.uxui/transactions/backups/<slot>-4.99.0/`
  (`lock.json`, `design.config.json`, `vendor_rulebook/`).
- Customer file: 65 file (`.gitignore`, `AGENTS.md`, `CLAUDE.md`, `.mcp.json`, `.codex/config.toml`, `.githooks/*`, mọi
  `package.json`, `pnpm-lock.yaml`), so hash với ảnh chụp ban đầu sau từng bước. Sau cả bốn bước: 0 file đổi, 0 file
  mất. `CLAUDE.md` chỉ import `AGENTS.md` nên không được thêm Managed block và giữ nguyên byte.
  `AGENTS.md` khi đang cài (bước 1–3): phần ngoài Managed block bằng bản gốc cộng một `\n` ngăn cách trước block và một
  `\n` sau block. Theo AC đã sửa, dòng ngăn cách ghi cùng Managed block thuộc phần Framework ghi, không tính là
  đổi Customer file. Chữ của repo không đổi, và sau `uninstall` file khớp đúng từng byte với ảnh chụp ban đầu
  (`snap-A-4` so với `snap-A-0`: 0 file đổi).
- **SM-3 = 0** Customer file bị đổi sau trọn chuỗi. Người duyệt: Claude (Opus 5.5), duyệt thay chủ repo theo uỷ quyền ngày 2026-12-14; đối chiếu log và Envelope gốc, xem §9
- Trên A, sau khi gỡ còn lại: `design.config.json` (seeded), `.uxui/project-context.md`, `.uxui/transactions/`
  (Backup slot), `docs/uxui/governance/token-bridge.json`, `governance/exceptions.json` và `testing/*.json`.
- B: `init` X, sửa tay `.claude/skills/uxui-accessibility/SKILL.md`, rồi `update` Y → exit 4, `MODIFIED_MANAGED_FILE`
  (nêu đúng file đó). Bản sửa còn nguyên (hash khớp), `status` cho `installedVersion` 4.99.0. Sau đó `uninstall` exit 0,
  bản sửa vẫn giữ.
- C: `init` X, `update` Y (exit 0), sửa cùng Skill, rồi `rollback` X → exit 4, `MODIFIED_MANAGED_FILE`. Bản sửa còn nguyên,
  `installedVersion` vẫn 5.0.0. Sau đó `uninstall` exit 0, bản sửa vẫn giữ. Lệnh bị chặn không được tính là lượt thành công của A.

## 4. Bản D: Token bridge, doctor, Baseline, verify full

Token bridge (`docs/uxui/governance/token-bridge.json`, đường dẫn theo `paths.root`), biến thể **V1** đúng như AC:
`mappings` là «bảng shadcn» `tests/contrast_fixtures.py::SHADCN_TABLE` (19 biến), `themes` `light` `:root`, `dark` `.dark`,
`tokenSources` `packages/pkg-ui/src/styles/index.css` và `apps/*/src/index.css`, `scopes` rỗng. Các trường `owner`,
`reviewer`, `approvedOn`, `approvedDigest` để trống.

| Lệnh (D, V1) | exit | Thời gian | load 1′ đầu / cuối | CPU rảnh đầu / cuối | `cache.state` (hits/misses) |
|---|---|---|---|---|---|
| `doctor --json` | 1 (`ISSUES_FOUND`: `HOST_NOT_AVAILABLE`, `CLI_NOT_RESOLVABLE` vì home tạm) | 2,01 s | 8,45 / 8,89 | 30,6% / 25,1% | — |
| `baseline --apply` | 0 | 35,83 s | 8,89 / 19,54 | 34,0% / 30,5% | — |
| `verify --scope full --json`, cache trống | 0 | **37,37 s** | 18,46 / 24,17 | 31,3% / 61,0% | `cold` (0 / 27.264) |
| `verify --scope full --json`, cache đã có | 0 | **16,74 s** | 24,17 / 25,36 | 72,3% / 47,1% | `warm` (27.264 / 0) |

Thời gian full ≤ 60 s (NFR-1) đạt ở cả hai lượt, dù đo dưới tải. Envelope lượt warm giống lượt cold ở mọi trường, trừ
`cache`, `runId` và `timestamp`.

- `doctor`: `tokenRolesUnmapped` liệt kê **39 vai trò** cho mỗi App scope trong 22 App scope đang dùng Token bridge.
  `tokenBridgeDigest` = `1e6e2fdd…1805`.
- Baseline: `docs/uxui/governance/uxui-baseline.json` (nằm dưới `paths.root`, bản sửa f01ad40), **143.976 mục**.
  Theo Check: `css-design-values` 138.866, `raw-literal-sweep` 4.645, `class-contrast` 288, `click-non-interactive` 121,
  `token-contrast` 54, `declaration-contrast` 2. Theo App scope: app-01 107.543, app-02 15.086, app-04 6.166, app-03 5.175,
  app-07 2.352, pkg-ui 1.400, app-08 1.177, app-13 929, app-05 881, app-09 825,
  app-18 777, ngoài App scope 729, app-06 698, app-15 79, app-16 59, app-12 52,
  app-17 48; còn lại 0.
- Verify full: **`PARTIAL`, exit 0**. `reasonCodes`: `SCOPE_EXCLUDED`, `TOKEN_BRIDGE_UNAPPROVED`, `TOKEN_BRIDGE_ACTIVE`,
  `BASELINE_NOT_EMPTY`, `PARSE_ERROR_RECOVERED`, `CLASS_EXPRESSION_UNANALYZED`, `TAILWIND_CLASS_UNRESOLVED`,
  `TOKEN_UNRESOLVED`, `TOKEN_ROLE_UNMAPPED`, `TOKEN_THEME_UNDECLARED`. Không có `PASS`, `FAIL`, `NOT_RUN` hay `BLOCKED`.
  0 Issue mới, 143.976 Issue đã vào Baseline.
- `conformanceGaps` (đầy đủ):
  - `SCOPE_EXCLUDED`: count 20, detail `outside-source-roots`; bằng `uncoveredUiFileCount` 20.
  - `TOKEN_BRIDGE_UNAPPROVED`: count 22, detail `missing-owner,missing-reviewer,missing-approved-on,approval-stale`.
  - `TOKEN_BRIDGE_ACTIVE`: count 36.794, bằng `bridgedTokenUsageCount` 36.794 (bản sửa 0c2f349; lượt trước lệch 13).
  - `BASELINE_NOT_EMPTY`: count 143.976, bằng số mục Baseline.

### 4.1 Số liệu ghi chú hoàn tất (Envelope full cold, V1)

- **File UI và SM-2.** Mẫu số theo `tests/verify_bench/coverage.py`, bản sửa e57d3a4 (PRD §3, `config.select_ui_files`):
  danh sách file do `verify.project_files.project_paths` trả về, kèm đồ thị import đầy đủ. File UI: **6.935** (`.tsx`
  6.894, `.css` 22, `.html` 19). Số file Source adapter đã kiểm: **6.915**, trong đó 3.380 file kiểm một phần.
  Tỷ lệ **99,71%**, đạt ngưỡng 95% của SM-2. 20 file chưa kiểm là các file `.html`/`.tsx` nằm ngoài `sourceRoots`
  (`index.html` của từng app, các trang preview, `một trang thử nghiệm e2e`, `một trang mẫu thiết kế`).
  Trên cùng dữ liệu, lượt trước ra 75,81% vì mẫu số tính cả file test/story mà không file nào import.
- **`UNSUPPORTED`:** 0 file (0%). `notRunFiles` 0. `excludedFileCount` 2.185 (glob test/story của Framework, không file nào import).
- **Ngoại lệ đang hiệu lực:** 0 (`governance/exceptions.json` = `[]`, `exceptionsApplied` rỗng).
- **Issue contrast** (`contrastIssueCount`): 344, đều đã vào Baseline. `contrastPairsEvaluated` 127,
  `contrastPairsNotEvaluated` 3.877.
- **`contrastPairsEvaluated` / `NotEvaluated` theo App scope và theme**, lấy từ `contrastPairsByTheme` của Envelope:

| App scope | light (đã tính / chưa tính) | dark (đã tính / chưa tính) | Vai trò thiếu | Token chưa phân giải | Selector chưa khai |
|---|---|---|---|---|---|
| app-02 | 24 / 67 | 24 / 67 | 39 | 0 | — |
| pkg-ui | 24 / 67 | 24 / 67 | 39 | 0 | `.dark .print-surface` (7 token đã ánh xạ) |
| app-07 | 6 / 85 | 11 / 80 | 39 | 18 | — |
| app-08 | 6 / 85 | 6 / 85 | 39 | 20 | — |
| app-06 | 1 / 90 | 1 / 90 | 39 | 32 | — |
| 17 App scope còn lại* | 0 / 91 | 0 / 91 | 39 | 36 | — |
| **Tổng** | **61 / 1.941** | **66 / 1.936** | | | |

  \* app-10, app-11, app-12, app-13, app-01, app-14, app-04, app-15,
  app-16, app-17, app-18, app-05, app-03, app-19, app-20, app-21,
  app-09. Tổng theo theme bằng số cấp lượt: 61 + 66 = 127, 1.941 + 1.936 = 3.877.
- **Vai trò còn thiếu** (39, giống nhau ở mọi App scope): `semantic.color.` + `action.danger.{active,border,hover}`,
  `action.ghost.{active,bg,fg,hover}`, `action.primary.{active,hover}`, `action.secondary.{active,hover}`,
  `ai.{accent,surface}`, `bg.{active,inverse}`, `chart.{one,two,three,four}`, `focus-outer`,
  `input.{focus-border,readonly-bg}`, `selection.{bg,fg}`, `status.{danger,info,success,warning}.{bg,border,fg}`,
  `text.{inverse,link,secondary}`. **Selector chưa khai:** `.dark .print-surface` (pkg-ui).
- `classContrastNotEvaluated`: 24.171.
- **Check `NOT_RUN`:** 0 Check bị tắt hay không áp dụng (`checksRun` 7: `css-design-values`, `img-alt`,
  `click-non-interactive`, `raw-literal-sweep`, `class-contrast`, `declaration-contrast`, `token-contrast`;
  `checksDisabled` và `checksNotApplicable` rỗng). Ở 22 App scope đang dùng bridge, `token-contrast` mang mã cấp Check
  `TOKEN_ROLE_UNMAPPED`; ở pkg-ui có thêm `TOKEN_THEME_UNDECLARED`. App scope: `PARTIAL` 17 (12 vì
  `CLASS_EXPRESSION_UNANALYZED`, 5 vì `PARSE_ERROR_RECOVERED`), `NOT_RUN` 5 (`NO_SUPPORTED_FILES`).
- **`raw-literal-sweep`**, lấy từ lượt raw trước Baseline (cùng cây, cùng cấu hình): 4.645 Issue ở 1.121 file.
  - Theo đuôi file: `.tsx` 2.656, `.ts` 1.352, `.html` 359, `.js` 217, `.css` 54, `.mjs` 7.
  - Theo `matchRule`: `b` 2.037, `c` 1.202, `a` 1.091, `d` 261, `css` 54.
  - Trong `sourceRoots` 3.916, ngoài `sourceRoots` 729.
  - `sweptFileCount`: `.ts` 7.354, `.tsx` 6.894, `.mjs` 254, `.js` 56, `.css` 22, `.html` 19, `.cjs` 2.
    `tsFilesScanned` 99, `tsFilesPrefiltered` 5.864.
- **`fileReasonCodeSources`** (Story 7.6a, lấy thẳng từ Envelope):
  - `PARSE_ERROR_RECOVERED`: 115 file; theo nguồn `jsx` 100, `raw-literal-sweep:js` 115.
    **115 file mang `PARSE_ERROR_RECOVERED` do lexer của `raw-literal-sweep` phát (`js`)**; 100 trong số đó cũng do
    adapter `jsx` phát.
  - `CLASS_EXPRESSION_UNANALYZED`: 3.508 file; theo nguồn `jsx` 3.261, `raw-literal-sweep:js` 413, `raw-literal-sweep:markup` 2.
  - Tổng theo nguồn lớn hơn số file vì một file có thể mang mã từ hai nguồn, đúng như Story 7.6a quy định.
  - `partiallyCheckedFiles` 3.594, `unanalyzedClassExpressions` 11.237.
- **Mười chỗ trúng đầu tiên** của sweep (xếp theo file/dòng/cột):
  - Một `<meta name="theme-color">` và chín mã hex trong cấu hình Tailwind CDN viết thẳng trong một trang HTML.
  - Người đo xét cả mười là literal thô thật, 0 báo nhầm. Riêng `meta theme-color` không dùng được biến CSS, nên cần ngoại lệ.
  - Đánh giá của người duyệt (đúng/sai, số báo nhầm): Người duyệt: Claude (Opus 5.5), duyệt thay chủ repo theo uỷ quyền ngày 2026-12-14; đối chiếu log và Envelope gốc, xem §9
- `svgAssetCount`: **59**, bằng số file `.svg` git đang theo dõi. 11 file `.svg` dưới `vendor/rulebook/images` được loại
  khi Lock tin cậy. Lượt trước chưa có trường này.
- **`profileDetection` / `detectedProfiles`:**
  - app-01, app-13: `signals`, `saas-erp-crm`.
  - app-06, app-04: `signals`, `landing-content`.
  - app-03: `signals`, `mobile-pos`.
  - 17 App scope còn lại: `none`, `[]`.
- `bridgedTokenUsageCount` 36.794. `rulesNotStaticallyChecked` 124. `runtimeTrust` `catalog`, `runtimeVersion` 4.99.0.
  `warnings` có `RUNTIME_OLDER_THAN_CLI` (Runtime 4.99.0, CLI 5.0.0).
- `tailwindUnresolved`: 2 cấu hình có plugin không đọc tĩnh được (ví dụ `tailwindcss-animate` của app-01).
  `unresolvedTailwindClasses` có 236 mục.

### 4.2 Biến thể V2: pkg-ui khai qua `scopes[i].tokenSources` (quyết định 2026-12-14)

V2 giữ nguyên V1, chỉ thêm `scopes[i] = {name, mappings: {}, tokenSources: ["packages/pkg-ui/src/styles/index.css"]}`
cho 14 App scope có `pkg-ui` trong `package.json`: app-06, app-01, app-02, app-04, app-05, app-03,
app-07, app-08, app-12, app-13, app-15, app-16, app-17,
app-18. Baseline vẫn là Baseline đã ghi với V1.

| Lệnh (D, V2) | exit | Thời gian | load 1′ đầu / cuối | CPU rảnh đầu / cuối | `cache.state` |
|---|---|---|---|---|---|
| `verify --scope full --json`, cache trống | 1 | 51,82 s | 24,95 / 29,69 | 11,8% / 0,0% | `cold` (0 / 27.264) |
| `doctor --json` | 1 | 1,69 s | 29,69 / 31,56 | 4,4% / 21,9% | — |

- `contrastPairsEvaluated` **720**, `NotEvaluated` 3.284 (V1: 127 / 3.877). Theo theme: light 360 / 1.642,
  dark 360 / 1.642.
- 14 App scope dùng pkg-ui cùng pkg-ui đều ra 24 / 67 mỗi theme, 0 token chưa phân giải. 6 App scope còn lại
  (app-10, app-11, app-14, app-19, app-20, app-21; app-09 không phụ
  thuộc pkg-ui) vẫn 0 / 91.
- Selector chưa khai `.dark .print-surface` nay xuất hiện ở cả 14 App scope dùng pkg-ui.
- Trạng thái: **`FAIL`, exit 1**, với 344 Issue contrast mới mà Baseline V1 không có: `token-contrast` 181,
  `class-contrast` 162, `declaration-contrast` 1. Theo App scope: app-01 152, app-08 33, app-05 20, app-03 20,
  app-04 15, …. Ví dụ: `class-contrast` 3,78:1 < 4,5:1, `text-destructive-foreground` trên `bg-destructive`
  (app-01, light).
- `contrastIssueCount` 688. `conformanceGaps` giống hệt V1.
- Chạy thêm `baseline --apply` trên V2: 61,72 s, load 13,98 → 48,50, rảnh 2,5% → 3,2%. Kết quả `added: 0`, vì Baseline
  đã có thì không được nới nếu không có `--rewrite`. Verify sau đó vẫn `FAIL` (45,27 s, load 48,50 → 51,23).
- Muốn có lượt `PARTIAL` với V2 thì phải ghi lại Baseline (`--rewrite`). Lượt này không làm bước đó.
  Sau khi đo, bridge và Baseline của D được trả về V1 từ mốc git cục bộ.

## 5. Scope `changed` và `staged` (một file đổi, NFR-1 sửa 2026-12-14)

Mốc git cục bộ trên D: `4525a4a3…` («after install and Baseline»), chỉ có trên D, không đẩy lên remote nào. Thay đổi
thử: thêm dòng `export const UxuiProbe76 = () => <div className="bg-[#123456]" />;` vào cuối `apps/app-01/src/App.tsx`.

| Lượt | exit | Thời gian | Ngân sách | load 1′ đầu / cuối | CPU rảnh đầu / cuối | `cache` (state, hits/misses) |
|---|---|---|---|---|---|---|
| `changed --base <mốc>`, cache trống | 1 | **23,58 s** | ≤ 60 s: đạt | 24,77 / 25,08 | 61,6% / 22,2% | `cold` 0 / 20.250 |
| `changed`, chạy lại trên cùng cây | 1 | **4,96 s** | ≤ 5 s: đạt (cận trên dưới tải) | 23,79 / 22,27 | 20,7% / 33,8% | `warm` 20.250 / 0 |
| `changed`, cache có từ verify full trước khi đổi file | 1 | 4,73 s | (tham khảo) | 22,27 / 19,78 | 52,0% / 44,2% | `partial` 20.248 / 2 |
| `staged`, cache trống (lượt 1, Framework `2cbfbfb`) | 1 | 31,97 s | ≤ 60 s: đạt | 19,78 / 22,69 | 8,6% / 0,0% | `cold` 0 / 20.327 |
| `staged`, chạy lại (lượt 1, Framework `2cbfbfb`, có lỗi cache, xem dưới) | 1 | 9,84 s | thay bằng các dòng đo lại bên dưới | 22,71 / 26,43 | 0,0% / 12,5% | `partial` 20.326 / 1 |

Đo lại `staged` sau bản sửa `630f396`:
- Bản sao D mới dựng cùng cách bằng `rsync` từ Chuẩn đích, `.git` riêng. HEAD và 8 mục status khớp đầu/cuối.
- Cài và ghi Baseline: `init --apply` X, bridge V1, `baseline --apply` (Baseline 49,9 MB).
- Mốc git cục bộ `875509fe`, rồi stage cùng thay đổi `bg-[#123456]` vào `App.tsx`.
- CLI là clone mới ở `630f396` với fixture X/Y. `TMPDIR` mới chỉ cho các lượt này, nên lượt đầu thật sự là cache trống.

| Lượt `staged` (`630f396`) | exit | Thời gian | Ngân sách | load 1′ đầu / cuối | CPU rảnh đầu / cuối | `cache` (state, hits/misses) |
|---|---|---|---|---|---|---|
| 1, cache trống | 1 | **16,86 s** | ≤ 60 s: đạt | 8,80 / 9,26 | 64,5% / 63,9% | `cold` 0 / 20.327 |
| 2, chạy lại | 1 | **4,23 s** | ≤ 5 s: đạt | 9,26 / 8,46 | 68,1% / 69,0% | `warm` 20.327 / 0 |
| 3, chạy lại | 1 | **4,14 s** | ≤ 5 s: đạt | 8,11 / 7,62 | 68,2% / 60,7% | `warm` 20.327 / 0 |
| 4, chạy lại | 1 | **4,13 s** | ≤ 5 s: đạt | 7,17 / 7,23 | 68,6% / 61,7% | `warm` 20.327 / 0 |

Ở cả bốn lượt: `changedFiles` = `["apps/app-01/src/App.tsx"]`, `FAIL` với đúng một Issue mới (`css-design-values`
`App.tsx:819:50`, `bg-[#123456]`).

- `changedFiles` = `["apps/app-01/src/App.tsx"]` ở mọi lượt. Trạng thái `FAIL` với **đúng một Issue mới**:
  `css-design-values` `FND-001` tại `apps/app-01/src/App.tsx`, `bg-[#123456]`.
- `raw-literal-sweep` không báo lại literal này: lượt chỉ có 1 Issue.
- Lỗi sản phẩm phát hiện ở lượt 1, **đã sửa trong `630f396`**:
  - Trên `2cbfbfb`, `staged` chạy lại trên cùng cây và index không bao giờ ra `warm`: ba lượt liên tiếp với cùng
    `TMPDIR` cho `cold` 0 / 20.327, rồi `partial` 20.326 / 1, rồi `partial` 20.326 / 1. `changed` thì ra `cold` rồi `warm`.
  - Nguyên nhân (theo điều phối): lượt `staged` đọc Baseline (~43 MB) từ index, mà blob index vượt giới hạn 16 MiB mỗi
    mục cache thì không được giữ.
  - `630f396` giữ blob tới 64 MiB. Sau bản sửa, từ lượt 2 trở đi đều `warm` với 0 miss và ≤ 5 s (bảng trên).

## 6. Điều kiện còn thiếu để Chuẩn đích đạt `PASS` (chỉ số đối trọng SM-C1)

Chỉ số SM-C1 ở lượt này:
- File UI `UNSUPPORTED`: 0%.
- Ngoại lệ đang hiệu lực: 0.
- Issue trong Baseline: 143.976.
- Check đã tắt: 0.
- Chỗ dùng token đã bridge: 36.794.

Không có kết quả nào đẹp lên nhờ thu hẹp App scope, thêm ngoại lệ hay tắt Check. Baseline ghi toàn bộ Issue hiện có.

1. **Chừng nào còn App scope dùng Token bridge thì Chuẩn đích không đạt `PASS`.** Điều này đúng kể cả khi bridge đã được phê duyệt
   và đã ánh xạ đủ vai trò: kết quả cao nhất là `NO_NEW_ISSUES` với `TOKEN_BRIDGE_ACTIVE`. Vì vậy điều kiện cần là
   chuyển hẳn 22 App scope sang token `--ds-*` của Framework.
2. Bước trung gian để rời `PARTIAL` (không phải bước tới `PASS`):
   - Ánh xạ thêm **39 vai trò** ở mỗi App scope trong 22 App scope, để `contrastPairsNotEvaluated` về 0 (V1 còn 3.877, V2 còn 3.284).
   - Cho các App scope thấy token của pkg-ui qua `scopes[i].tokenSources` (V2).
   - Khai hoặc bỏ selector `.dark .print-surface`.
   - Giải quyết 24.171 chỗ `classContrastNotEvaluated`.
3. Sửa hoặc lập ngoại lệ có thời hạn cho 143.976 Issue trong Baseline (`BASELINE_NOT_EMPTY`), gồm 344 Issue contrast
   và 4.645 Issue của `raw-literal-sweep`.
4. Đưa 20 File UI ngoài `sourceRoots` vào một App scope (`SCOPE_EXCLUDED`).
5. Phê duyệt Token bridge (owner, reviewer khác owner, `approvedOn`, `approvedDigest`), để bỏ `TOKEN_BRIDGE_UNAPPROVED`.
6. Giải quyết các file kiểm một phần (`CLASS_EXPRESSION_UNANALYZED` 3.508 file, `PARSE_ERROR_RECOVERED` 115 file)
   và các class Tailwind của plugin không đọc tĩnh được (`TAILWIND_CLASS_UNRESOLVED`).

Người duyệt: Claude (Opus 5.5), duyệt thay chủ repo theo uỷ quyền ngày 2026-12-14; đối chiếu log và Envelope gốc, xem §9

## 7. Kiểm tra toàn vẹn Chuẩn đích

- HEAD và 8 mục status khớp đầu/cuối. Lúc bắt đầu (10:49), sau mọi phép đo và sau lần đo lại `staged` (13:1x), cả 8 mục chưa track có sẵn đều không đổi.
- Không ghi file nào vào Chuẩn đích. Mọi thao tác với Chuẩn đích chỉ là `rsync` đọc, `status` và `rev-parse`.
- Người duyệt: Claude (Opus 5.5), duyệt thay chủ repo theo uỷ quyền ngày 2026-12-14; đối chiếu log và Envelope gốc, xem §9
- Các bản sao A–D, clone Framework và thư mục cache tạm được xoá sau khi đo; mỗi lần xoá dùng một đường dẫn tuyệt đối.

## 8. Bảng AC

| # | AC (tóm tắt) | Kết quả | Bằng chứng |
|---|---|---|---|
| 1 | Bản sao độc lập bằng `rsync`, gitdir/common dir trong thư mục tạm, chụp SHA-256, ghi `status` Chuẩn đích, liệt kê custom property trước khi dựng bridge | Đạt; phần `status` Chuẩn đích đã duyệt | §2, §2.1, §7 |
| 2 | A: init X / update Y / rollback X / uninstall đều exit 0; Lock X, Y, X rồi gỡ; có Backup slot X; digest khớp sau rollback; Customer file không đổi sau từng bước | Đạt. Exit, Lock, Backup và digest đều đúng; Customer file không đổi sau từng bước. Dòng `\n` ngăn cách ghi cùng Managed block của `AGENTS.md` thuộc phần Framework ghi (AC đã sửa), và file khớp byte sau `uninstall`. `update` dùng `--allow-major` như AC nêu. Đã duyệt | §3 |
| 2b | B và C: lệnh bị chặn exit 4 `MODIFIED_MANAGED_FILE`, giữ bản sửa và Pin; gỡ cài giữ Skill đã sửa | Đạt | §3 |
| 2c | SM-3: 0 Customer file bị đổi | Đạt (0); đã duyệt | §3 |
| 3 | D: `NO_NEW_ISSUES` hoặc `PARTIAL`, có `TOKEN_ROLE_UNMAPPED` và `TOKEN_THEME_UNDECLARED`; File UI ≥ 95% (FR-22); full nằm trong ngân sách NFR-1 | Đạt: `PARTIAL`, 99,71%, cold 37,37 s, warm 16,74 s. Đã duyệt | §4, §4.1 |
| 3b | `doctor` liệt kê 39 vai trò thiếu mỗi App scope; gaps `BASELINE_NOT_EMPTY` = số mục, `TOKEN_BRIDGE_UNAPPROVED` đúng detail, `TOKEN_BRIDGE_ACTIVE` = `bridgedTokenUsageCount`, `SCOPE_EXCLUDED` = `uncoveredUiFileCount` | Đạt (39 × 22; 143.976; detail đúng; 36.794 = 36.794; 20 = 20). Đã duyệt | §4 |
| 4 | `changed` với `bg-[#123456]`: chỉ file thử đổi, `FAIL` đúng 1 Issue, sweep không báo lại; ≤ 5 s cache đã có, ≤ 60 s cache trống, ghi `cache.state` | Đạt: cold 23,58 s (`cold`), warm 4,96 s (`warm`), đo dưới tải nên là cận trên. Đã duyệt | §5 |
| 5 | Ghi chú hoàn tất đủ các mục, gồm danh sách điều kiện SM-C1 | Đạt; phần đánh giá mười chỗ trúng và danh sách SM-C1 đã duyệt | §4.1, §6 |
| 6 | So `status` Chuẩn đích cuối với đầu; chỉ dọn bản sao tạm, mỗi lần xoá một đường dẫn tuyệt đối | Đạt (giống hệt). Đã duyệt | §7 |
| 7 | Số theo theme, theo nguồn và `cache.state` lấy thẳng từ Envelope (7.6a) | Đạt | §4.1, §5 |

Ngoài AC 7.6 nhưng thuộc NFR-1 và brief:
- `staged` đo lại trên `630f396`: cache trống 16,86 s (`cold`, đạt ≤ 60 s); ba lượt chạy lại 4,23 s, 4,14 s và
  4,13 s (`warm`, 0 miss, đạt ≤ 5 s) (§5).

## 9. Duyệt

Chủ repo uỷ quyền cho Claude duyệt các mục «kiểm bằng người duyệt» (2026-12-14). Mỗi mục được đối chiếu với bằng chứng gốc,
không chỉ với bản ghi này:

| Mục | Đối chiếu |
|---|---|
| Trạng thái Chuẩn đích đầu và cuối | HEAD và 8 mục status khớp đầu/cuối, đối chiếu với ảnh chụp ban đầu. |
| Customer file sau từng bước, SM-3 | `snap-A-0` so với `snap-A-4` trên cả 45.975 file của bản sao (rộng hơn 65 Customer file): 0 đổi, 0 mất. `A-cmp-1..3`: chỉ `AGENTS.md` đổi khi đang cài (dòng ngăn cách của Managed block, AC đã sửa); `A-cmp-4`: 0 đổi. |
| SM-2 và thời gian | `D-full-cold.summary.json`: 6.915/6.935 = 99,71%, `unsupportedFiles` 0; thời gian ở `times.tsv`, mọi số trong ngân sách và đo dưới tải nên là cận trên. |
| `doctor` và gaps | `D-doctor.json`: `tokenRolesUnmapped` 22 App scope × 39 vai trò. `D-full-cold.json`: `SCOPE_EXCLUDED` 20 = `uncoveredUiFileCount` 20; `TOKEN_BRIDGE_UNAPPROVED` 22 với detail đúng; `TOKEN_BRIDGE_ACTIVE` 36.794 = `bridgedTokenUsageCount`; `BASELINE_NOT_EMPTY` 143.976 = `D-baseline.json` `total`. |
| Lượt `changed` | `D-changed-warm.json`: `FAIL`, `changedFiles` chỉ `apps/app-01/src/App.tsx`, đúng 1 Issue `css-design-values` dòng 819 `bg-[#123456]`, `cache` `warm` (0 miss). |
| Mười chỗ trúng đầu tiên | Một `<meta name="theme-color">` và chín mã hex trong cấu hình Tailwind CDN viết thẳng trong một trang HTML. Cả mười đúng là literal thô, 0 báo nhầm. |
| Danh sách SM-C1 | Đúng chữ AC: còn Token bridge thì không `PASS` (cao nhất `NO_NEW_ISSUES` với `TOKEN_BRIDGE_ACTIVE`), điều kiện cần là chuyển sang `--ds-*`; ánh xạ 39 vai trò chỉ là bước rời `PARTIAL`. |

Mọi AC đạt; story chuyển `done`.
