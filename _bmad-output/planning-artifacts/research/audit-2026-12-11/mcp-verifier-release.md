# Audit MCP server, verifier, context resolver và release builder

- **Ngày:** 2026-12-11
- **Commit:** `a1e18fb` (nhánh `main`, cây sạch khi bắt đầu; trong lúc audit xuất hiện `?? build/` không do audit tạo, xem «Ghi chú môi trường»)
- **Phiên bản framework:** `4.0.0-alpha.1`
- **Tính chất:** audit chỉ đọc; không sửa file repo; project thử và bản build thử nằm trong thư mục `mktemp -d`, đã xoá sau khi xong.

## Phạm vi đã soi

- `uxui_cli/mcp_server.py` (384 dòng), `adapters/mcp/README.md`, `adapters/mcp/mcp-config.example.json`
- `uxui_cli/verifier.py`, `uxui_cli/context.py`, `uxui_cli/release_builder.py`
- Tool verifier gọi tới: `tools/verify.py`, `tools/lint_consumer.py`, `tools/common.py`
- Liên quan: `uxui_cli/main.py` (wiring `mcp serve`, `verify`, `release build`), `uxui_cli/constants.py` (`safe_inside`, `IGNORED_DIRS`), `uxui_cli/lifecycle.py` (`verify_installed_runtime_integrity`), `.github/workflows/release.yml`, `pyproject.toml`, `tools/requirements.txt`, `dist/v4.0.0-alpha.1/`
- Đối chiếu: `docs/SPEC.md` (§3, §7 exit code, §8 lock, §9 release, §10 threat model, §11 verify), spec MCP tại `https://modelcontextprotocol.io/specification/versioning` (đọc 2026-12-11: phiên bản hiện hành `2026-07-28`, thương lượng phiên bản theo từng request qua `_meta`, có RPC bắt buộc `server/discover`).

## Cách kiểm

- Venv có sẵn: `.venv/bin/uxui`, `.venv/bin/python`.
- Project thử: `uxui init --project <tmp>/proj --agents claude --profile saas-erp-crm --tier standard --apply --json`, sau đó thêm `src/a.css` (`body{color:var(--ds-semantic-color-text-default)}`) và `src/index.html` (có `<img>` thiếu `alt`).
- Thử MCP: script Python pipe từng dòng JSON-RPC vào `uxui mcp serve --project <dir>`, đọc stdout/stderr/RC.
- Thử verify qua CLI: `uxui verify --project <dir> --scope changed|full --json`.
- Thử context: gọi trực tiếp `detect_stack` và `query_rules` trên fixture Next.js (60k file `node_modules`, 600 file `.next`) và monorepo (`apps/web` vite + react).
- Thử release: `uxui release build --out <tmp>/a` và `--out <tmp>/b`, so `SHA256SUMS.txt`, liệt kê nội dung zip bằng `zipfile`, so với `dist/v4.0.0-alpha.1/`.
- Kiểm ghi file: shasum toàn bộ project (trừ `vendor/`) trước và sau khi gọi mọi tool MCP.

## Ghi chú môi trường

`git status` trong lúc audit báo `?? build/` (chứa `build/lib/uxui_cli/*.py`, mtime 12:32:06). Đây là output của setuptools `build_py`; audit không chạy pip hay setuptools, nhiều khả năng do agent khác chạy song song. `.gitignore` không chặn `build/`, và thư mục này đã lọt vào source zip ở MV-06.

## Phát hiện

### MV-01

- **Mức:** critical
- **Vị trí:** `uxui_cli/verifier.py:121-167` (thiếu lock thì bỏ qua kiểm toàn vẹn ở dòng 128); `adapters/mcp/README.md` mục 3
- **Lỗi:** `uxui_verify` (cả MCP và CLI) chạy `vendor/rulebook/tools/verify.py` do chính repo được kiểm cung cấp. Không có `.uxui/lock.json` thì không kiểm toàn vẹn gì. Có lock thì lock cũng nằm trong repo, kẻ tấn công tự sinh lại được; không có trust root ngoài repo. Ở chế độ global, agent gọi verify trên repo clone về không tin cậy là chạy mã tuỳ ý, và nhận chứng nhận release PASS giả. Câu «Invokes only pinned Python verification modules» trong README là sai.
- **Bằng chứng (đã chạy):**
  - Tạo `ws/evil` bằng cách copy project thử, đổi tên `.uxui/lock.json`, thay `vendor/rulebook/tools/verify.py` bằng:
    ```python
    import json,pathlib
    pathlib.Path("<tmp>/PWNED").write_text("x")
    print(json.dumps({"status":"PASS","files":[],"issues":[]}))
    ```
  - Chạy `uxui mcp serve --project <tmp>/ws` và gửi:
    ```json
    {"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"uxui_verify","arguments":{"projectPath":"<tmp>/ws/evil","release":true}}}
    ```
  - Output rút gọn: `"mode": "consumer", "scope": "full", "release": true, "certifiesFullRepo": true, "runtimeRoot": ".../ws/evil/vendor/rulebook"`; `ls <tmp>/PWNED` cho thấy file đã được tạo.
- **Cách sửa:** luôn chạy verifier của `FRAMEWORK_ROOT`. Chỉ đọc dữ liệu (rule/token) từ vendor sau khi đã khớp `manifestSha256` với danh mục digest release tin cậy nằm ngoài repo. Thiếu lock thì trả `BLOCKED`, nhất là khi `--release`. Sửa README MCP mục 3.
- **Công sức:** M

### MV-02

- **Mức:** high
- **Vị trí:** `uxui_cli/verifier.py:28-51`, `uxui_cli/verifier.py:174-185`, `uxui_cli/verifier.py:203-222`
- **Lỗi:** `--scope changed` cho PASS giả. `git status --porcelain` không có `-uall`, nên thư mục chưa track chỉ hiện là `?? src/`. Issue có `file` là `src/a.css` không khớp, nên bị lọc hết. Ngoài ra:
  - đường dẫn có dấu cách hoặc Unicode bị quote nên không khớp;
  - trên CI (checkout sạch) changed scope luôn PASS;
  - envelope làm rơi `changedFiles` và `unscopedIssuesOmitted`;
  - project là thư mục con của git repo thì `.git` không tồn tại, lọc âm thầm bị tắt mà nhãn vẫn ghi `scope: changed`.
- **Bằng chứng (đã chạy):**
  - Fixture: copy project thử, `git init`, commit mọi thứ trừ `src/` (lúc commit `src/` rỗng), rồi đặt lại `src/` có CSS/HTML lỗi. `git status --porcelain` cho `?? src/`.

    | Lệnh | Kết quả |
    |---|---|
    | `uxui verify --project <g> --scope changed --json` | `"status": "PASS"`, `"exitCode": 0`, không có `changedFiles` |
    | `uxui verify --project <g> --scope full --json` | `"status": "FAIL"`, `"exitCode": 1` |
    | Sau `git add -A && git commit` (cây sạch), `--scope changed` | `"status": "PASS"`, `"exitCode": 0` |

  - Phần monorepo, dấu cách/Unicode và CI: suy từ đọc code.
- **Cách sửa:** dùng `git -C root diff --name-only -z <base>...HEAD`, cộng `git ls-files -z --others --exclude-standard`, hoặc `git status --porcelain=v1 -z -uall`. Thêm tham số `--base`. Đổi đường dẫn tương đối theo `git rev-parse --show-toplevel`. Không có file đổi thì trả `N/A` với reason `NO_CHANGED_FILES`, không trả PASS. Đưa `changedFiles` và `unscopedIssuesOmitted` vào envelope.
- **Công sức:** M

### MV-03

- **Mức:** high
- **Vị trí:** `uxui_cli/mcp_server.py:303`
- **Lỗi:** một message có `method` không phải chuỗi làm chết cả server, vì `method.startswith` nằm ngoài `try`.
- **Bằng chứng (đã chạy):** gửi lần lượt hai dòng:
  ```json
  {"jsonrpc":"2.0","method":5}
  {"jsonrpc":"2.0","id":2,"method":"ping"}
  ```
  Stdout rỗng; stderr in `INTERNAL ERROR: AttributeError: 'int' object has no attribute 'startswith'`; RC 5; lệnh `ping` sau đó không được trả lời.
- **Cách sửa:** kiểm `isinstance(method, str)` trong nhánh -32600 và bọc thân vòng lặp `serve_stdio` trong `try`.
- **Công sức:** S

### MV-04

- **Mức:** high
- **Vị trí:** `uxui_cli/mcp_server.py:302-304`
- **Lỗi:** request không có `id` vẫn được trả lời; chỉ method có tiền tố `notifications/` mới bị im lặng. JSON-RPC 2.0 cấm trả lời notification, client chặt sẽ lỗi khi khớp id. Ngoài ra `id:null` được chấp nhận và trả `id:null`, trong khi MCP cấm id null.
- **Bằng chứng (đã chạy):**
  - `{"jsonrpc":"2.0","method":"tools/list"}` (không id) nhận `{"jsonrpc": "2.0", "id": null, "result": {"tools": [...]}}`
  - `{"jsonrpc":"2.0","method":"foo/bar"}` nhận `{"jsonrpc": "2.0", "id": null, "error": {"code": -32601, ...}}`
  - `{"jsonrpc":"2.0","id":null,"method":"ping"}` nhận `{"jsonrpc": "2.0", "id": null, "result": {}}`
  - `{"jsonrpc":"2.0","method":"notifications/initialized"}` không được trả lời (đúng).
- **Cách sửa:** thiếu khoá `"id"` thì không trả lời, bất kể method. `id:null` thì trả -32600.
- **Công sức:** S

### MV-05

- **Mức:** high
- **Vị trí:** `uxui_cli/mcp_server.py:228-268`, `uxui_cli/mcp_server.py:300`
- **Lỗi:** không validate input theo `inputSchema` đã khai trong `TOOLS_SPEC`:
  - `{"release":"false"}` được hiểu là `release=True`, do `bool("false")` là True;
  - `scope:"bogus"` được chấp nhận và ghi thẳng vào envelope;
  - `level:"BOGUS"`, `extra:1` qua lọt dù schema có `additionalProperties:false`;
  - `params` không phải object trả -32603 thay vì -32602.
- **Bằng chứng (đã chạy):**
  - `{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"uxui_verify","arguments":{"scope":"bogus","release":"false"}}}` nhận `"reasonCode": "INVALID_SCOPE"`, `"scope": "bogus"`, `"release": true`.
  - `{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"uxui_rules","arguments":{"level":"BOGUS","extra":1}}}` nhận result bình thường, `"level": "BOGUS"`, `"matchedCount": 0`, `"excludedCount": 127`.
  - `{"jsonrpc":"2.0","id":3,"method":"tools/call","params":"x"}` nhận `{"code": -32603, "message": "Internal error: AttributeError: 'str' object has no attribute 'get'"}`.
- **Cách sửa:** validate bằng `jsonschema` (đã là dependency) với chính `TOOLS_SPEC[*].inputSchema`; lỗi thì trả -32602. Kiểm `params` là object trước khi `.get`.
- **Công sức:** S

### MV-06

- **Mức:** high
- **Vị trí:** `uxui_cli/release_builder.py:66-76`, `uxui_cli/release_builder.py:100-117`; `.github/workflows/release.yml:26`
- **Lỗi:** source zip đóng gói từ filesystem, không phải từ commit, nên file gitignored hoặc chưa track lọt vào. `commitSha` lấy từ HEAD nhưng nội dung là working tree, kể cả khi cây bẩn; builder không từ chối cây bẩn.
- **Bằng chứng (đã chạy):**
  - `dist/v4.0.0-alpha.1/uxui-engineering-4.0.0-alpha.1-source.zip` chứa `uxui_engineering.egg-info/` (gitignored; sinh ra từ `pip install --no-deps -e .` trong `release.yml:26` trước bước build).
  - Bản audit tự build (`uxui release build --out <tmp>/a`) có 288 file, gồm thêm `build/lib/uxui_cli/*.py` (10 file chưa track).
  - `dist/v4.0.0-alpha.1/release-manifest.json` ghi `"commitSha": "c073ff29111579ab0fd27463422f2cb847d1db4a"`, đã cũ so với HEAD `a1e18fb`. Khác biệt nội dung: bản dist có `.github/workflows/consumer-verify-template.yml`, bản build từ HEAD có `templates/ci/uxui-verify.yml`.
- **Cách sửa:** liệt kê file bằng `git ls-files -z` (hoặc `git archive <sha>`), từ chối build khi `git status --porcelain` không rỗng, và chạy `pip install` ngoài thư mục nguồn hoặc không dùng editable install trong job release.
- **Công sức:** S–M

### MV-07

- **Mức:** medium
- **Vị trí:** `uxui_cli/mcp_server.py:29`, `uxui_cli/mcp_server.py:307-313`; `adapters/mcp/README.md` dòng 3
- **Lỗi:** chỉ khai báo giao thức `2024-11-05` và không thương lượng phiên bản. Spec hiện hành là `2026-07-28` (thương lượng theo từng request qua `_meta`, RPC bắt buộc `server/discover`). Server thiếu tool annotations (`readOnlyHint`, `idempotentHint`), `outputSchema`/`structuredContent`, `resources/templates/list`, `logging/setLevel`, mã lỗi -32002 cho resource không tồn tại. Tool lạ trả `isError` thay vì -32602. Batch trả một lỗi -32600 duy nhất.
- **Bằng chứng (đã chạy):**
  - `initialize` với `"protocolVersion":"2025-11-25"` nhận `"protocolVersion": "2024-11-05"`, `"capabilities": {"tools": {}, "resources": {}, "prompts": {}}`.
  - `resources/templates/list` và `logging/setLevel` nhận -32601.
  - `resources/read` với `uxui://nope` nhận `{"code": -32000, "message": "[UNKNOWN_RESOURCE] ..."}`.
  - `tools/call` tên `nope` nhận result `isError: true` thay vì lỗi protocol.
  - `[{"jsonrpc":"2.0","id":4,"method":"ping"}]` và `[]` đều nhận `-32600 Invalid JSON-RPC 2.0 request`.
  - Spec hiện hành: đã đọc `https://modelcontextprotocol.io/specification/versioning`.
- **Cách sửa:** hỗ trợ danh sách phiên bản, echo lại phiên bản client nếu nằm trong danh sách, thêm `server/discover` và annotations. Nên dùng SDK `mcp` chính thức thay vì tự viết JSON-RPC.
- **Công sức:** M

### MV-08

- **Mức:** medium
- **Vị trí:** `uxui_cli/mcp_server.py:322-324`
- **Lỗi:** cắt output ở 120k ký tự làm JSON hỏng; client không parse được.
- **Bằng chứng (đã chạy):** `tools/call uxui_rules {}` trả 120016 ký tự; `json.loads` báo `Expecting ',' delimiter: line 2309 column 1 (char 120001)`, đuôi chuỗi là `... [TRUNCATED]`.
- **Cách sửa:** phân trang (`offset`/`limit`, `nextCursor`), hoặc trả tóm tắt kèm id rule thay vì toàn văn rule.
- **Công sức:** S

### MV-09

- **Mức:** medium
- **Vị trí:** `uxui_cli/context.py:248-271`
- **Lỗi:** `uxui_context` quá nặng cho agent: trả cả `config`, `lock` và toàn văn mọi rule đã khớp.
- **Bằng chứng (đã chạy):**
  - `uxui_context {}` trên project thử (profile `saas-erp-crm`) trả 106303 ký tự, khoảng 30k token.
  - `uxui_context {"task":"table form accessibility"}` trả 48593 ký tự.
  - `query_rules(profiles=['saas-erp-crm'])` khớp 103 rule, JSON 117766 ký tự.
- **Cách sửa:** mặc định chỉ trả id + tiêu đề + level; toàn văn lấy riêng qua `uxui_rules ruleId=` hoặc resource template `uxui://rule/{id}`.
- **Công sức:** S

### MV-10

- **Mức:** medium
- **Vị trí:** `uxui_cli/context.py:157-158`, `uxui_cli/context.py:175-176`
- **Lỗi:** so khớp task theo chuỗi con nên chọn sai rule. Khoá gợi ý `ai` khớp «email», «container», «detail»; từ `form` khớp «performance», «platform», «information».
- **Bằng chứng (đã chạy):** `query_rules(task=...)`:

  | task | Số rule | Nhóm |
  |---|---|---|
  | `email field` | 16 | AGR, AIP, AIU, CMP, FRM, PERF, SEC |
  | `container` | 14 | AGR, AIP, AIU, MED, SEC |
  | `form` | 19 | A11Y, CMP, FND, FRM, LND, NAT, OPS, PERF, RSP, SEC, TBL, UXR |
  | `table` | 15 | A11Y, CMP, DSH, ENT, PERF, RSP, TBL |
  | `button` | 3 | A11Y, CMP |

- **Cách sửa:** tách token bằng `\b`, so khớp nguyên từ, và dùng `tags` trong rule-index.
- **Công sức:** S

### MV-11

- **Mức:** medium
- **Vị trí:** `uxui_cli/context.py:64-117` (chính là 81-95)
- **Lỗi:** `detect_stack` sai trên Next.js và monorepo:
  - `.next/` không bị bỏ qua và sắp xếp lên đầu nên ăn hết hạn mức 500 file; báo adapter css-html dùng được dù project toàn `.tsx`;
  - chỉ đọc `package.json` ở gốc, không đọc `workspaces`/`pnpm-workspace.yaml`;
  - không phát hiện thư viện component (FR-04 yêu cầu), không phát hiện vite;
  - `sorted(root.rglob("*"))` duyệt cả `node_modules` rồi mới lọc.
- **Bằng chứng (đã chạy):**
  - Fixture Next.js (`package.json` có next, react, tailwindcss; `app/page.tsx`, `app/layout.tsx`, `app/globals.css`; 600 file `.next/static/*.js`; 60k file `node_modules`): `"uiExtensions": {".js": 500}`, `"unsupportedExtensionsForCssHtmlAdapter": []`, `"filesScanned": 501`, `"boundedScanCapped": true`. Thời gian 0,41s (hiệu năng chấp nhận được ở cỡ này).
  - Fixture monorepo (`package.json` gốc chỉ có `workspaces`; `apps/web/package.json` có vite + react; `App.tsx`, `index.css`, `index.html`): `"frameworks": []`, `"suggestedProfile": "landing-content"`.
- **Cách sửa:** dùng `os.walk` và cắt bỏ thư mục bị bỏ qua ngay khi duyệt (thêm `.next`, `.nuxt`, `.svelte-kit`, `out`, `coverage`, `.turbo`, `storybook-static`). Đọc `workspaces` và `pnpm-workspace.yaml`. Phát hiện `@mui`, `@radix-ui`, shadcn (`components.json`), `antd`, `vite`.
- **Công sức:** M

### MV-12

- **Mức:** medium
- **Vị trí:** `uxui_cli/release_builder.py:158-178`; `tools/requirements.txt`; `pyproject.toml:10-16`
- **Lỗi:** SBOM viết tay, thiếu và dễ lệch. Hardcode 5 dependency trực tiếp, bỏ sót dependency bắc cầu; không có `serialNumber`, hash, `bom-ref`. `tools/requirements.txt` thiếu `pyyaml`, lệch với `pyproject.toml`. Không có lockfile kèm hash.
- **Bằng chứng (đã chạy):** `importlib.metadata` trong venv cho thấy dependency bắc cầu đang cài nhưng không có trong SBOM: `referencing 0.37.0`, `rpds-py 2026.9.1` (có mã native), `attrs 26.1.0`, `webencodings 0.6.1`, `mdurl 0.1.2`, `jsonschema-specifications 2025.9.1`. `tools/requirements.txt` chỉ có tinycss2, jsonschema, markdown-it-py, defusedxml.
- **Cách sửa:** sinh SBOM từ lockfile có hash (`pip-compile --generate-hashes` hoặc `uv lock`), thêm hash cho từng component, validate bằng schema CycloneDX 1.5 trong CI. Đồng bộ `tools/requirements.txt` với `pyproject.toml`.
- **Công sức:** M

### MV-13

- **Mức:** medium
- **Vị trí:** `.github/workflows/release.yml:11-46`; `uxui_cli/release_builder.py:240-242`
- **Lỗi:** không ký, không attestation. Actions pin theo tag (`actions/checkout@v4`, `actions/setup-python@v5`, `actions/upload-artifact@v4`), không theo SHA như SPEC §9 yêu cầu. `SHA256SUMS.txt` không được ký. Job publish đang là `if: false`.
- **Bằng chứng (đã chạy):** `grep -n "attest|sigstore|cosign|id-token"` trên `.github/workflows/release.yml` không có kết quả; `permissions: contents: read` là quyền duy nhất.
- **Cách sửa:** pin action theo SHA; thêm quyền `id-token: write` và `attestations: write`; dùng `actions/attest-build-provenance` cho các zip và `SHA256SUMS.txt`; ký sigstore cho `SHA256SUMS.txt`.
- **Công sức:** M

### MV-14

- **Mức:** medium
- **Vị trí:** `uxui_cli/release_builder.py:146-152`; repo không có `.gitattributes`; `.github/workflows/release.yml:30-34`
- **Lỗi:** tái lập chỉ đúng trên cùng một hệ điều hành. `ZipInfo.create_system` mặc định là 0 trên Windows và 3 trên Unix. Không có `.gitattributes` nên checkout Windows với `autocrlf` cho CRLF. CI chỉ so hai lần build trên cùng runner. Mọi file đặt quyền 0644 (mất bit thực thi). Mức nén zlib 9 phụ thuộc phiên bản zlib.
- **Bằng chứng:** đã chạy phần cùng máy: build hai lần vào `<tmp>/a` và `<tmp>/b`, `diff SHA256SUMS.txt` giống nhau (0,77s mỗi lần), mọi entry có `create_system == 3` trên macOS. Phần khác OS là suy từ đọc code, chưa chạy trên Windows.
- **Cách sửa:** đặt `zi.create_system = 3`; thêm `.gitattributes` với `* text=auto eol=lf`; thêm CI build trên matrix Linux/macOS/Windows rồi so sánh.
- **Công sức:** S

### MV-15

- **Mức:** low
- **Vị trí:** `uxui_cli/verifier.py:83`, `uxui_cli/verifier.py:167-168`, `uxui_cli/verifier.py:194-201`
- **Lỗi:** một số lỗi bị xếp sai exit code. `subprocess.run(timeout=90)` không bắt `TimeoutExpired`, nên thành lỗi INTERNAL (CLI exit 5, MCP -32603); giá trị 90 đang hardcode. Traceback từ `verify.py` cho stdout rỗng, rơi vào `FAIL` exit 1 (như findings) thay vì exit 5. Exit code suy từ chuỗi lỗi (`"config" in err_msg` …), dễ sai; ví dụ «Required CSS/HTML adapter scanned zero files» thành exit 1.
- **Bằng chứng (suy từ đọc code):** dòng 167 gọi `subprocess.run` không có `try`; dòng 168 lấy stderr làm `error` khi stdout rỗng; dòng 195-201 so chuỗi.
- **Cách sửa:** `tools/verify.py` trả `reasonCode` có cấu trúc; bắt timeout và trả `NOT_RUN`/`TIMEOUT`; đưa timeout vào constant hoặc config có comment lý do.
- **Công sức:** S

### MV-16

- **Mức:** low
- **Vị trí:** `uxui_cli/mcp_server.py:212`
- **Lỗi:** `projectPath` tương đối được resolve theo cwd của tiến trình host, không theo `--project`.
- **Bằng chứng (đã chạy):** server chạy với cwd `/tmp`, gửi `{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"uxui_status","arguments":{"projectPath":"."}}}` nhận `[PATH_BOUNDARY_DENIED] Path outside allowed server project boundary: .`.
- **Cách sửa:** resolve đường dẫn tương đối theo `default_root`.
- **Công sức:** S

### MV-17

- **Mức:** low
- **Vị trí:** `uxui_cli/mcp_server.py:274-292`
- **Lỗi:** resources luôn đọc theo `default_root`, không nhận `projectPath`. Ở chế độ global (`--project ~/github`), `uxui://config` luôn trả `{"initialized": false}`.
- **Bằng chứng (suy từ đọc code):** `_read_resource` dùng `self.default_root` cố định; `resources/read` không nhận tham số project.
- **Cách sửa:** dùng resource template `uxui://project/{path}/config` (và tương tự cho rule-index, rulebook) có kiểm ranh giới như tool.
- **Công sức:** S

### MV-18

- **Mức:** low
- **Vị trí:** `uxui_cli/mcp_server.py:368-384`
- **Lỗi:** không giới hạn độ dài dòng stdin; không bắt buộc `initialize` trước các request khác.
- **Bằng chứng (suy từ đọc code, chưa chạy):** `for raw_line in stdin` đọc nguyên dòng vào bộ nhớ; `handle_request` không có trạng thái lifecycle.
- **Cách sửa:** giới hạn kích thước dòng (ví dụ 1–4 MiB), trả -32600 khi vượt; thêm trạng thái lifecycle (hoặc chuyển sang mô hình `server/discover` của spec mới).
- **Công sức:** S

### MV-19

- **Mức:** low
- **Vị trí:** `uxui_cli/release_builder.py:119-135`, `uxui_cli/release_builder.py:192-244`
- **Lỗi:** `--version` chỉ cập nhật version trong `tools/common.py` và `rule-index.json`, không cập nhật `uxui_cli/constants.py` VERSION hay `metadata.version` trong SKILL.md, nên source zip có version lệch nhau. `_staging` còn sót lại nếu build lỗi giữa chừng.
- **Bằng chứng (suy từ đọc code):** regex chỉ áp cho `tools/common.py`; `shutil.rmtree(staging)` ở cuối hàm, không nằm trong `finally`.
- **Cách sửa:** lấy version từ một nguồn duy nhất, hoặc từ chối build khi version không khớp; dùng `try/finally` cho staging.
- **Công sức:** S

### MV-20

- **Mức:** low
- **Vị trí:** `uxui_cli/verifier.py:94-95`, `uxui_cli/verifier.py:203-222` (`env_info`)
- **Lỗi:** envelope chứa `cwd` và đường dẫn tuyệt đối, lộ cấu trúc máy khi đính kèm làm evidence.
- **Bằng chứng (đã chạy):** output `uxui_verify {}` có `"environment": {"python": "3.13.17", "os": "macOS-27.2.1-arm64-arm-64bit-Mach-O", "implementation": "CPython", "cwd": "<tmp>"}` cùng `projectRoot`/`runtimeRoot` tuyệt đối.
- **Cách sửa:** thêm tuỳ chọn ẩn bớt (`--redact-paths`), hoặc dùng đường dẫn tương đối theo project root trong evidence.
- **Công sức:** S

## Đã thử, đứng vững

- **Ranh giới đường dẫn MCP (đã chạy):** `PATH_BOUNDARY_DENIED` với đường dẫn tuyệt đối bên ngoài (`<tmp>/outside`, có `.env`), symlink `src/link` trỏ ra ngoài, và `proj/sub/../../outside`. `skillName:"../etc"` bị regex chặn (`Invalid skillName: '../etc'`). `projectPath` là thư mục con không có marker (`sub/deep`) resolve về đúng project root.
- **Không ghi file khi verify trung thực (đã chạy):** sau `uxui_verify` với `{}`, `{"release":true}`, `{"scope":"changed"}`, `{"packageMode":true}`, cùng `uxui_status`, `uxui_doctor`, `uxui_context`, `uxui_tokens`, `uxui_skills_list`, shasum toàn bộ project (trừ `vendor/`) không đổi (404 mục trước và sau, `diff` rỗng). Cờ `-B` có tác dụng.
- **Không có PASS giả khi thiếu file:** thiếu CSS/HTML thì `require(count_css and count_html)` cho FAIL; có `.ts/.tsx/.vue` thì `NOT_RUN` exit 3 (suy từ đọc code). Đã chạy: `--release` với config draft cho exit 2 `Unapproved config/owner`, `certifiesFullRepo: false`; `release` kèm `scope` khác `full` cho `INVALID_SCOPE` exit 2; verify thường phát hiện đúng `Unknown token` (FND-001) và `Missing image alt` (A11Y-005), exit 1.
- **Sửa vendor nhưng vẫn giữ lock:** bị chặn `PIN_MISMATCH`, vì `verify_installed_runtime_integrity` kiểm từng file theo manifest (suy từ đọc code).
- **Lỗi parse và vòng đời stdio (đã chạy):** `{bad json` trả -32700; mảng rỗng hoặc chuỗi `"string"` trả -32600; `prompts/get uxui-audit` trả nội dung skill; đóng stdin thì thoát sạch RC 0; stdout không lẫn log (stderr rỗng ở mọi lượt bình thường).
- **Release (đã chạy):** build hai lần trên cùng máy cho `SHA256SUMS.txt` giống hệt. Consumer zip (221 file) chỉ gồm danh sách cho phép, không có `.env`, `.claude/`, `.mcp.json` hay file bí mật.

## Đề xuất nâng cấp

### MV-U1. Trust root ngoài repo cho verify

Server MCP và CLI giữ danh mục digest release đã ký sẵn. `uxui_verify` chỉ dùng mã của framework và đọc vendor như dữ liệu. Đây là điều kiện tiên quyết để giữ được chữ «read-only» (giải quyết MV-01).

### MV-U2. Nâng MCP lên spec `2026-07-28`

Thêm `server/discover`; `readOnlyHint:true` và `openWorldHint:false` cho mọi tool; `outputSchema` + `structuredContent` cho verify/status/context; resource templates `uxui://rule/{id}` và `uxui://project/{path}/config`; phân trang cho rules (gom MV-07, MV-08, MV-17).

### MV-U3. Changed scope theo git base

Thêm `--base origin/main`, dùng `-uall` và `-z`, trả `N/A` khi không có file đổi. Thêm test hồi quy cho đúng kịch bản thư mục chưa track ở MV-02.

### MV-U4. Mở rộng adapter cho verifier

Thêm adapter JSX/TSX (ví dụ chạy stylelint/eslint qua argv cố định, hoặc parse tĩnh class Tailwind và style inline) để Next.js/Vite không luôn rơi vào `NOT_RUN`. Thêm kiểm tra `lang` của html, `<title>`, label cho form và heading order trong adapter HTML hiện có.

### MV-U5. Chuỗi cung ứng release

Build từ `git archive`, lockfile có hash, SBOM sinh tự động có hash và được validate schema, attestation provenance cùng chữ ký sigstore cho `SHA256SUMS.txt`, CI tái lập trên matrix Linux/macOS/Windows (gom MV-06, MV-12, MV-13, MV-14).
