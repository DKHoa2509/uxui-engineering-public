# Xác minh công nghệ cho bước kiến trúc — 2026-12-11

Phạm vi: CLI Python >=3.11 (Linux/macOS/Windows, chạy offline), phân tích tĩnh JSX/TSX + cấu hình Tailwind không thực thi mã repo người dùng, MCP server stdio chỉ đọc, build phát hành tái lập.
Phương pháp: đọc trang chính thức (WebFetch), PyPI JSON API, npm registry, GitHub API (`gh api`), và chạy thử trong venv tạm `mktemp -d` (không đụng `.venv` của repo). Mọi «Ngày đọc» = 2026-12-11.
Quy ước «Độ chắc»: **đã kiểm** = đọc tận nguồn/chạy thử; **suy luận** = rút ra từ nguồn nhưng nguồn không nói thẳng; **chưa kiểm** = chưa tra được.

## 1. Phân tích cú pháp TSX từ Python

| Sự thật | Giá trị/phiên bản | Nguồn (URL) | Ngày đọc | Độ chắc |
|---|---|---|---|---|
| `tree-sitter` (py-tree-sitter) bản mới nhất | 0.27.0, phát hành 2026-11-23; `Requires-Python >=3.11`; MIT (repo) | `https://pypi.org/pypi/tree-sitter/json`, `https://github.com/tree-sitter/py-tree-sitter/releases` | 2026-12-11 | đã kiểm |
| Wheel `tree-sitter` 0.27.0 | cp311, cp312, cp313, cp314, cp315 × macOS x86_64 + arm64, manylinux x86_64 + aarch64 (+riscv64), musllinux_1_2 **chỉ x86_64**, Windows amd64 + arm64. Không có musllinux aarch64 | `https://pypi.org/pypi/tree-sitter/json` | 2026-12-11 | đã kiểm |
| Kích thước wheel `tree-sitter` | ~125–160 KB (macOS/Windows), ~670–710 KB (Linux) | như trên | 2026-12-11 | đã kiểm |
| `tree-sitter-typescript` | 0.23.2 (2024-11-11), MIT, abi3 `cp39-abi3`; wheel macOS x86_64/arm64, manylinux x86_64/aarch64, musllinux x86_64, Windows amd64/arm64 (không có musllinux aarch64); ~275–350 KB. Commit cuối 2025-01-30 → nhịp phát hành chậm | `https://pypi.org/pypi/tree-sitter-typescript/json`, `https://github.com/tree-sitter/tree-sitter-typescript` | 2026-12-11 | đã kiểm |
| `tree-sitter-javascript` | 0.25.0 (2025-09-01), MIT, `cp310-abi3`; có cả musllinux x86_64 + aarch64; ~60–105 KB | `https://pypi.org/pypi/tree-sitter-javascript/json` | 2026-12-11 | đã kiểm |
| `tree-sitter-css` | 0.25.0 (2025-09-28), MIT, `cp310-abi3`; có musllinux x86_64 + aarch64; ~30–42 KB | `https://pypi.org/pypi/tree-sitter-css/json` | 2026-12-11 | đã kiểm |
| Tương thích thực tế | Chạy thử Py 3.12: `tree-sitter 0.27.0` + `tree-sitter-typescript 0.23.2` (`language_tsx()`, ABI 14) parse TSX không lỗi; `Query` + `QueryCursor.captures()` lấy được `className` chuỗi `bg-[#123456] md:text-[11px] dark:w-[calc(100%-2px)]`; `tree-sitter-css` (ABI 15) parse `@theme{…}` thành `at_rule` chung | chạy thử cục bộ trong `mktemp -d` | 2026-12-11 | đã kiểm |
| `ast-grep-py` | 0.51.3 (2026-11-16), MIT, `Requires-Python >=3.8`; ~5.4–5.8 MB/wheel; cp310–cp315; macOS x86_64/arm64, manylinux_2_28 x86_64/aarch64, Windows win32/amd64; **không có musllinux, không có Windows arm64** | `https://pypi.org/pypi/ast-grep-py/json` | 2026-12-11 | đã kiểm |
| ast-grep hỗ trợ TSX | Có, tên ngôn ngữ `tsx` (đuôi `tsx`) | `https://ast-grep.github.io/reference/languages.html` | 2026-12-11 | đã kiểm |
| API ast-grep-py | `SgRoot(src, "tsx").root()`; `find`/`find_all(pattern=…, kind=…)` hoặc Config dict `rule/constraints/utils`; `text()`, `range()` (line/column/index 0-based), `get_match`. Chạy thử `find_all(kind="jsx_attribute")` OK | `https://ast-grep.github.io/guide/api-usage/py-api.html` | 2026-12-11 | đã kiểm |
| `tree-sitter-language-pack` (gói gộp nhiều grammar) | 2.1.1 (2026-12-10), MIT, `>=3.11`; ~3 MB; wheel macOS **chỉ arm64 (macOS 15+)**, manylinux_2_38, Windows; không có macOS x86_64/musllinux | `https://pypi.org/pypi/tree-sitter-language-pack/json` | 2026-12-11 | đã kiểm |
| Lựa chọn Python thuần | `esprima` 4.0.1 (2018, chỉ sdist, không TS/JSX hiện đại), `pyjsparser` 2.7.1 (2019, ES5). Không thấy parser Python thuần nào còn bảo trì hỗ trợ TSX | `https://pypi.org/pypi/esprima/json`, `https://pypi.org/pypi/pyjsparser/json` | 2026-12-11 | đã kiểm (2 gói); các gói khác chưa kiểm |

Khuyến nghị:
- Chính: `tree-sitter==0.27.0` + `tree-sitter-typescript==0.23.2` (+ `tree-sitter-css==0.25.0`, `tree-sitter-javascript==0.25.0` nếu cần). Wheel nhỏ, MIT, phủ đủ 5 nền tảng mục tiêu, Py 3.11–3.14; API Query cho phép viết luật bằng S-expression.
- Dự phòng: `ast-grep-py==0.51.3` (API pattern dễ viết, nhưng ~5.5 MB/wheel, thiếu musllinux và Windows arm64).
- Rủi ro: musllinux aarch64 thiếu ở `tree-sitter` lẫn `tree-sitter-typescript` → Alpine ARM phải build từ sdist (cần trình biên dịch C); ghi vào ma trận hỗ trợ. Grammar TS nhịp chậm → pin cứng và có test hồi quy cú pháp TS mới.

## 2. Tailwind CSS

| Sự thật | Giá trị/phiên bản | Nguồn (URL) | Ngày đọc | Độ chắc |
|---|---|---|---|---|
| Bản mới nhất v4 | 4.3.5 (2026-11-06), dist-tag `latest` | `https://registry.npmjs.org/tailwindcss`, `https://github.com/tailwindlabs/tailwindcss/releases` | 2026-12-11 | đã kiểm |
| Bản mới nhất v3 | 3.4.19 (2025-12-10), dist-tag `v3-lts` | `https://registry.npmjs.org/tailwindcss` | 2026-12-11 | đã kiểm |
| Arbitrary value | `top-[117px]`, `bg-[#bada55]`, `text-[22px]`, `before:content-['Festivus']`, kết hợp variant `lg:top-[344px]`; khoảng trắng viết `_` (`grid-cols-[1fr_500px_2fr]`) | `https://tailwindcss.com/docs/adding-custom-styles` | 2026-12-11 | đã kiểm |
| Arbitrary property / biến CSS | `[mask-type:luminance]`, `[--scroll-offset:56px]`, `lg:[--scroll-offset:44px]`; v4 viết tắt biến: `fill-(--my-brand-color)`; type hint `text-(length:--x)` / `text-(color:--x)` | như trên | 2026-12-11 | đã kiểm |
| `w-[calc(…)]` | Không có ví dụ `calc` riêng trên trang; theo quy tắc arbitrary value chung (dấu cách → `_`) | như trên | 2026-12-11 | suy luận |
| v4 phát hiện class | «treats all of your source files as plain text, and doesn't attempt to actually parse your files as code»; bỏ qua `.gitignore`, `node_modules`, file nhị phân, CSS, lockfile; class ghép chuỗi động không được nhận | `https://tailwindcss.com/docs/detecting-classes-in-source-files` | 2026-12-11 | đã kiểm |
| v4 `@source` | `@source "../path"`, `@source not "…"`, `@import "tailwindcss" source("../src")`, `source(none)`, safelist bằng `@source inline("{hover:,}bg-red-{50,{100..900..100}}")`, `@source not inline(…)` | như trên | 2026-12-11 | đã kiểm |
| v4 directive | `@import "tailwindcss"`, `@theme`, `@source`, `@utility`, `@variant`, `@custom-variant theme-midnight (&:where([data-theme="midnight"] *));`, `@apply`, `@reference`, `@config "../tailwind.config.js"`, `@plugin "@tailwindcss/typography"` | `https://tailwindcss.com/docs/functions-and-directives` | 2026-12-11 | đã kiểm |
| v4 nạp config v3 | `@config`/`@plugin` là directive tương thích; giá trị CSS gộp và ưu tiên hơn config/preset JS; `corePlugins`, `safelist`, `separator` **không hỗ trợ** ở v4 | như trên | 2026-12-11 | đã kiểm |
| v4 `@theme` | Biến top-level theo namespace `--color-*`, `--font-*`, `--breakpoint-*`, `--spacing-*`, `--radius-*`…; reset `--*: initial` / `--color-*: initial`; `@theme inline`, `@theme static`; biến được xuất ra `:root` (mặc định chỉ biến được dùng) | `https://tailwindcss.com/docs/theme` | 2026-12-11 | đã kiểm |
| v3 `content` + extractor | Quét file theo glob `content`; không parse/thực thi code, dùng regex trích mọi chuỗi có thể là class; `content.extract`, `content.transform` (cần `content.files`); `safelist` là «last-resort» | `https://v3.tailwindcss.com/docs/content-configuration` | 2026-12-11 | đã kiểm |
| v3 config/preset | `tailwind.config.js` mặc định, hỗ trợ `.ts`/ESM (`--esm`, `--ts`); `presets` làm nền, `theme` gộp theo key top-level, `extend` cộng dồn, `plugins` cộng dồn, `presets: []` bỏ mặc định | `https://v3.tailwindcss.com/docs/configuration`, `https://v3.tailwindcss.com/docs/presets` | 2026-12-11 | đã kiểm |
| Mẫu màu `<alpha-value>` | Ví dụ chính thức `"rgb(var(--color-primary) / <alpha-value>)"` (bài v3.1). Dạng `hsl(var(--x) / <alpha-value>)` cùng cơ chế nhưng trang màu v3 hiện tại không còn chứa chuỗi `<alpha-value>` | `https://tailwindcss.com/blog/tailwindcss-v3-1`, `https://v3.tailwindcss.com/docs/customizing-colors` | 2026-12-11 | đã kiểm (rgb); suy luận (hsl) |
| Lấy theme đã phân giải không chạy JS | **Không có cách chính thức.** v3 chỉ có `resolveConfig` (JS, kéo theo dependency build). v4: theme nằm trong CSS `@theme` (đọc tĩnh được), nhưng khi dùng `@config`/`@plugin` thì phần JS vẫn phải chạy | `https://v3.tailwindcss.com/docs/configuration`, `https://tailwindcss.com/docs/theme` | 2026-12-11 | đã kiểm (v3); suy luận (v4) |

Khuyến nghị:
- Hỗ trợ v4 (4.3.x) là đường chính: đọc tĩnh `@theme`/`@source`/`@custom-variant` bằng `tree-sitter-css`; v3 (3.4.19, LTS) chỉ đọc tĩnh literal trong `tailwind.config.{js,ts}` bằng tree-sitter, đánh dấu «không phân giải được» khi gặp import/hàm/preset ngoài.
- Bộ trích class mô phỏng tinh thần Tailwind (token plain-text) nhưng dùng AST JSX để định vị; báo rõ class động không phân tích được.
- Không bao giờ gọi Node/`resolveConfig`; nếu cần theme đầy đủ, cho người dùng tự xuất CSS/JSON rồi nạp như dữ liệu.

## 3. Model Context Protocol

| Sự thật | Giá trị/phiên bản | Nguồn (URL) | Ngày đọc | Độ chắc |
|---|---|---|---|---|
| Phiên bản hiện hành | `2026-07-28` (Current) | `https://modelcontextprotocol.io/specification/versioning` | 2026-12-11 | đã kiểm |
| Các mốc đã phát hành | `2024-11-05`, `2025-03-26`, `2025-06-18`, `2025-11-25`, `2026-07-28` (+ `draft`) | `gh api repos/modelcontextprotocol/modelcontextprotocol/contents/schema` | 2026-12-11 | đã kiểm |
| Thương lượng phiên bản (2026-07-28) | Bỏ handshake `initialize`; mỗi request mang `_meta["io.modelcontextprotocol/protocolVersion"]` + `clientCapabilities` (bắt buộc); server không hỗ trợ → `UnsupportedProtocolVersionError` (-32022) kèm danh sách; `server/discover` bắt buộc ở server, client tuỳ chọn gọi; tương thích ngược với bản handshake (≤ `2025-11-25`) | `https://modelcontextprotocol.io/specification/versioning`, `https://modelcontextprotocol.io/specification/2026-07-28/changelog` | 2026-12-11 | đã kiểm |
| Thay đổi lớn khác của 2026-07-28 | Stateless, bỏ session; bỏ `ping`, `logging/setLevel`; mọi result có `resultType` (`complete`/`input_required`); `tools/list` nên trả thứ tự xác định; list result cần `ttlMs`, `cacheScope`; resource not found → `-32602`; Roots/Sampling/Logging bị deprecate | `https://modelcontextprotocol.io/specification/2026-07-28/changelog` | 2026-12-11 | đã kiểm |
| Tool annotations | `readOnlyHint` (mặc định false), `destructiveHint` (mặc định true, chỉ có nghĩa khi readOnly=false), `idempotentHint` (mặc định false, chỉ có nghĩa khi readOnly=false), `openWorldHint` (mặc định true); client **MUST** coi annotation là không tin cậy trừ server tin cậy | `https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.ts`, `https://modelcontextprotocol.io/specification/2026-07-28/server/tools` | 2026-12-11 | đã kiểm |
| `outputSchema`/`structuredContent` | Có `outputSchema` → server MUST trả `structuredContent` khớp schema, client SHOULD validate; `structuredContent` là JSON bất kỳ; SHOULD kèm bản JSON trong TextContent để tương thích; JSON Schema mặc định 2020-12; cấm tự tải `$ref` qua mạng | `https://modelcontextprotocol.io/specification/2026-07-28/server/tools`, `https://modelcontextprotocol.io/specification/2026-07-28/basic/index` | 2026-12-11 | đã kiểm |
| Resource templates | `resources/templates/list` → `resourceTemplates[]` với `uriTemplate` (RFC 6570), `name`, `title`, `description`, `mimeType`, `annotations`; có phân trang và cache | `https://modelcontextprotocol.io/specification/2026-07-28/server/resources` | 2026-12-11 | đã kiểm |
| JSON-RPC | Request: `id` string/integer, không null, không trùng id đang chờ; notification **MUST NOT** có `id`, bên nhận không trả lời; batch JSON-RPC đã bị gỡ từ `2025-06-18` | `https://modelcontextprotocol.io/specification/2026-07-28/basic/index`, `https://modelcontextprotocol.io/specification/2025-06-18/changelog` | 2026-12-11 | đã kiểm |
| SDK Python `mcp` | 2.3.0 (2026-10-02), MIT; PyPI ghi `Requires-Python >=3.10`, README ghi «Python 3.11+»; hỗ trợ stdio, Streamable HTTP, SSE; API `from mcp.server import MCPServer` | `https://pypi.org/pypi/mcp/json`, `https://github.com/modelcontextprotocol/python-sdk` | 2026-12-11 | đã kiểm |
| Phiên bản giao thức trong SDK 2.3.0 | `MODERN_PROTOCOL_VERSIONS = ("2026-07-28",)`; `HANDSHAKE_PROTOCOL_VERSIONS` = 2024-11-05…2025-11-25 | đọc mã gói đã cài trong venv tạm | 2026-12-11 | đã kiểm |
| Dependency bắc cầu | 28 gói (kể cả `mcp`, `mcp-types`) trên Linux/Py3.12: pydantic, pydantic-core, starlette, uvicorn, sse-starlette, httpx2, httpcore2, cryptography, cffi, pyjwt, jsonschema, rpds-py, opentelemetry-api…; ~27 MB site-packages | `uv pip compile` + cài thử trong `mktemp -d` | 2026-12-11 | đã kiểm |

Khuyến nghị:
- Nhắm `2026-07-28`, vẫn trả lời được client handshake cũ (`2025-11-25`) vì phần lớn host hiện có thể còn dùng; kiểm thực tế từng host là **chưa kiểm**.
- Mọi tool đặt `readOnlyHint: true`, `openWorldHint: false`, có `outputSchema` + `structuredContent` + TextContent; `tools/list` thứ tự cố định.
- Cân nhắc: `mcp` kéo 28 gói (cả server HTTP, crypto) cho một server stdio chỉ đọc. Hai lựa chọn: dùng `mcp==2.3.0` làm extra tuỳ chọn, hoặc tự viết lớp JSON-RPC stdio tối giản theo schema chính thức + test tuân thủ. Quyết định ở bước kiến trúc.

## 4. Baseline / SARIF

| Sự thật | Giá trị/phiên bản | Nguồn (URL) | Ngày đọc | Độ chắc |
|---|---|---|---|---|
| `partialFingerprints` (§3.27.17) | Object; mỗi giá trị là chuỗi góp vào danh tính ổn định của result; tên khoá là «versioned hierarchical string» (vd `primaryLocationLineHash/v1`) | `https://docs.oasis-open.org/sarif/sarif/v2.1.0/errata01/os/sarif-v2.1.0-errata01-os-complete.html` | 2026-12-11 | đã kiểm |
| `baselineState` (§3.27.24) | `new`, `unchanged`, `updated`, `absent`; so với run baseline (`baselineGuid`) | như trên | 2026-12-11 | đã kiểm |
| GitHub code scanning | Chỉ nhận SARIF 2.1.0; chỉ dùng `partialFingerprints.primaryLocationLineHash`; `upload-sarif` tự tính nếu thiếu, upload qua API thì phải tự điền | `https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/sarif-support-for-code-scanning` | 2026-12-11 | đã kiểm |
| PHPStan baseline | Khoá = regex message + path + `count`, **không lưu số dòng**; `--generate-baseline` → `phpstan-baseline.neon`; báo entry không còn khớp | `https://phpstan.org/user-guide/baseline` | 2026-12-11 | đã kiểm |
| detekt baseline | ID = `<RuleID>:<FileName>:<Signature>` (vd `MagicNumber:Junk.kt:Junk$42`), không số dòng | `https://detekt.dev/docs/introduction/baseline/` | 2026-12-11 | đã kiểm |
| ESLint bulk suppressions | `eslint-suppressions.json`; `--suppress-all`, `--suppress-rule`, `--prune-suppressions`; khớp theo đường dẫn file; chi tiết khoá (đếm theo rule/file) trang không nêu | `https://eslint.org/docs/latest/use/suppressions` | 2026-12-11 | đã kiểm (một phần), khoá: chưa kiểm |
| Ruff | Không có baseline; dùng `--add-noqa` chèn comment vào dòng vi phạm | `https://docs.astral.sh/ruff/linter/` | 2026-12-11 | đã kiểm |
| Semgrep | `--baseline-commit` / `SEMGREP_BASELINE_COMMIT`: chỉ hiện kết quả không có ở commit đó (dựa trên git); cách khớp finding qua commit trang không nêu | `https://docs.semgrep.dev/cli-reference` | 2026-12-11 | đã kiểm (một phần) |

Khuyến nghị:
- Fingerprint kiểu detekt/PHPStan: `rule_id + đường dẫn chuẩn hoá + chữ ký nội dung` (vd hash của token/class vi phạm + tên component chứa nó) + đếm số lần; không dùng số dòng.
- Xuất SARIF 2.1.0 với `partialFingerprints` khoá có version (vd `uxuiFingerprint/v1`) và `baselineState`; báo entry baseline không còn khớp (như PHPStan) để baseline tự co lại.

## 5. Đóng gói & chuỗi cung ứng Python

| Sự thật | Giá trị/phiên bản | Nguồn (URL) | Ngày đọc | Độ chắc |
|---|---|---|---|---|
| Dữ liệu không phải Python trong wheel | `pyproject.toml`: `include-package-data` mặc định `true`; `[tool.setuptools.package-data] mypkg = ["*.json", …]` (glob tương đối package, dùng `/`, không khớp dotfile trừ khi mẫu bắt đầu bằng `.`) | `https://setuptools.pypa.io/en/latest/userguide/datafiles.html` | 2026-12-11 | đã kiểm |
| Đọc dữ liệu lúc chạy | `from importlib.resources import files; files("mypkg.data").joinpath("x.json").read_text()`; tránh `__file__` | như trên | 2026-12-11 | đã kiểm |
| uv | 0.13.14 (2026-12-10) | `https://pypi.org/pypi/uv/json`, `https://github.com/astral-sh/uv/releases` | 2026-12-11 | đã kiểm |
| `uv export` | `--format requirements.txt` (mặc định) / `pylock.toml` / `cyclonedx1.5`; `--frozen`, `--no-hashes`, `--output-file`. Chạy thử: mặc định **có** `--hash=sha256:` cho mọi gói | `https://docs.astral.sh/uv/reference/cli/`, `https://docs.astral.sh/uv/concepts/projects/export/`, chạy thử | 2026-12-11 | đã kiểm |
| Cú pháp khuyên dùng | `uv lock` rồi `uv export --frozen --no-dev --no-emit-project --format requirements.txt -o requirements.lock.txt` (`--no-dev` là cờ của uv, chưa đọc mô tả riêng) | như trên | 2026-12-11 | đã kiểm (trừ `--no-dev`: chưa kiểm) |
| `pip --require-hashes` | `--hash=sha256:<digest>`; phải pin `==`/URL; có một hash là bật chế độ toàn cục; mọi dependency phải có hash; nên thêm `--only-binary :all:` và `--no-deps` cho gói của mình. pip hiện tại 26.3.1 | `https://pip.pypa.io/en/stable/topics/secure-installs/`, `https://pypi.org/pypi/pip/json` | 2026-12-11 | đã kiểm |
| `cyclonedx-bom` (lệnh `cyclonedx-py`) | 9.0.2 (2026-12-01), Apache-2.0, `>=3.9`; lệnh con `environment`, `requirements`, `pipenv`, `poetry`; **chưa hỗ trợ uv lock trực tiếp** (dùng `environment`); `--spec-version` 1.0–1.7, mặc định 1.6; JSON/XML | `https://pypi.org/pypi/cyclonedx-bom/json`, `https://cyclonedx-bom-tool.readthedocs.io/en/latest/usage.html` | 2026-12-11 | đã kiểm |
| Spec CycloneDX mới nhất | 1.7 (phát hành 2025-10-21); repo spec có tag 1.7.2 (2026-09-17) | `https://cyclonedx.org/specification/overview/`, `https://github.com/CycloneDX/specification/releases` | 2026-12-11 | đã kiểm |

Khuyến nghị:
- Dữ liệu luật/schema để trong package, khai `package-data`, đọc bằng `importlib.resources.files`.
- Phát hành: `uv lock` → `uv export` (có hash) → CI cài bằng `pip install --require-hashes --only-binary :all:`; SBOM bằng `cyclonedx-py environment --sv 1.6` (hoặc 1.7) trên venv build; `uv export --format cyclonedx1.5` chỉ là phương án nhanh, spec cũ hơn.

## 6. GitHub Actions & attestation

| Sự thật | Giá trị/phiên bản | Nguồn (URL) | Ngày đọc | Độ chắc |
|---|---|---|---|---|
| Attestation cho repo PRIVATE | «If you are on a GitHub Free, GitHub Pro, or GitHub Team plan, artifact attestations are only available for public repositories. To use artifact attestations in private or internal repositories, you must be on a GitHub Enterprise Cloud plan.» | `https://github.com/actions/attest-build-provenance` (README) | 2026-12-11 | đã kiểm |
| Trang docs khái niệm | Chỉ nói repo private dùng Sigstore riêng của GitHub, không nêu gói | `https://docs.github.com/en/actions/concepts/security/artifact-attestations` | 2026-12-11 | đã kiểm |
| `actions/checkout` | v7 (7.0.1, 2026-07-20) | `https://github.com/actions/checkout/releases` | 2026-12-11 | đã kiểm |
| `actions/setup-python` | v7 (7.1.0, 2026-10-22) | `https://github.com/actions/setup-python/releases` | 2026-12-11 | đã kiểm |
| `actions/attest-build-provenance` | v4 (4.2.2, 2026-08-06); từ v4 chỉ là wrapper của `actions/attest` (v4.2.2) — bản mới nên dùng `actions/attest` | README như trên, `https://github.com/actions/attest/releases` | 2026-12-11 | đã kiểm |
| Pin SHA + Dependabot | Khuyên pin action theo commit SHA đầy đủ (kiểm SHA thuộc repo gốc, không phải fork); Dependabot version updates hỗ trợ `@<sha>` và cập nhật comment tag cùng dòng; Dependabot **không** tạo alert cho action pin SHA; có «workflow lockfile» được mô tả là mạnh hơn SHA pinning | `https://docs.github.com/en/actions/reference/security/secure-use` | 2026-12-11 | đã kiểm (chi tiết workflow lockfile: chưa kiểm) |

Khuyến nghị:
- Repo private trên Free/Pro/Team: **không** có attestation → hoặc công khai repo phát hành, hoặc thay bằng checksum SHA256 + SBOM ký riêng; quyết định ở kiến trúc.
- Workflow: `actions/checkout@<sha> # v7.0.1`, `actions/setup-python@<sha> # v7.1.0`, `actions/attest@<sha> # v4.2.2`; `.github/dependabot.yml` với `package-ecosystem: "github-actions"`.

## 7. Host agent

| Sự thật | Giá trị/phiên bản | Nguồn (URL) | Ngày đọc | Độ chắc |
|---|---|---|---|---|
| Claude Code marketplace | `.claude-plugin/marketplace.json` ở gốc marketplace; bắt buộc `name`, `owner`, `plugins[]` (mỗi entry `name` + `source`: đường dẫn tương đối `./…` hoặc object `github`/`git-subdir`/`url`/`archive`/`npm`/`command`); cấm `..`; kiểm bằng `claude plugin validate` | `https://code.claude.com/docs/en/plugin-marketplaces` | 2026-12-11 | đã kiểm |
| Claude Code SKILL.md frontmatter | `name`, `description`, `when_to_use`, `argument-hint`, `arguments`, `disable-model-invocation`, `user-invocable`, `allowed-tools`, `disallowed-tools`, `model`, `effort`, `context`, `agent`, `background`, `hooks`, `paths`, `shell`, `metadata`, `license`, `compatibility`; trường lạ bị bỏ qua | `https://code.claude.com/docs/en/skills` | 2026-12-11 | đã kiểm |
| Cờ cấm model tự gọi | `disable-model-invocation: true` (mặc định false); `user-invocable: false` để ẩn khỏi menu `/` | như trên | 2026-12-11 | đã kiểm |
| Claude Code hooks trong plugin | `hooks/hooks.json` có wrapper `{"hooks": {"PostToolUse": [{"matcher": "Write|Edit", "hooks": [{"type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}\"/scripts/x.sh"}]}]}}`; thiếu wrapper `hooks` thì không nạp; nên dùng exec form `args` | `https://code.claude.com/docs/en/plugins-reference` | 2026-12-11 | đã kiểm |
| Claude Code `bin/` | File trong `bin/` nằm trên PATH của Bash tool khi plugin bật; claude.ai và Cowork **không cài** plugin có `bin/` | như trên | 2026-12-11 | đã kiểm |
| Codex marketplace | `$REPO_ROOT/.agents/plugins/marketplace.json` hoặc `~/.agents/plugins/marketplace.json`; entry `{"name", "source": {"source": "local", "path": "./plugins/x"}, "policy": {"installation", "authentication"}, "category"}`; manifest `plugin.json` gốc, `.codex-plugin/plugin.json` là fallback tương thích | `https://developers.openai.com/codex/plugins/build` | 2026-12-11 | đã kiểm (schema đầy đủ của `source`: chưa kiểm) |
| Codex skills | Quét `.agents/skills` từ cwd lên gốc repo, `$HOME/.agents/skills`, `/etc/codex/skills`; `agents/openai.yaml` có `policy.allow_implicit_invocation` (mặc định `true`; `false` → chỉ gọi tường minh `$skill`) | `https://learn.chatgpt.com/docs/build-skills` (chuyển hướng từ `developers.openai.com/codex/skills`) | 2026-12-11 | đã kiểm |
| Codex hooks | `~/.codex/hooks.json`, `.codex/hooks.json` (project được tin), hoặc `[hooks]` trong `config.toml`; sự kiện gồm `PreToolUse`, `PostToolUse`, `SessionStart`…; `matcher` regex; bật mặc định; hook phải được review/trust (theo hash) qua `/hooks`; hook trong plugin bị bỏ qua tới khi trust, plugin có hook không vào directory công khai | `https://learn.chatgpt.com/docs/hooks`, `https://developers.openai.com/codex/plugins/build` | 2026-12-11 | đã kiểm |
| Gemini CLI `gemini-extension.json` | `name`, `version`, `description`, `migratedTo`, `mcpServers`, `contextFileName`, `excludeTools`, `settings`, `themes`, `plan`; skill của extension ở `skills/<tên>/SKILL.md` | `https://geminicli.com/docs/extensions/reference/` | 2026-12-11 | đã kiểm |
| Gemini CLI thư mục skill | Workspace `.gemini/skills/` và `.agents/skills/`; user `~/.gemini/skills/`, `~/.agents/skills/`; cùng tầng thì `.agents/skills/` thắng `.gemini/skills/`; ưu tiên workspace > user > extension > built-in | `https://geminicli.com/docs/cli/skills/` | 2026-12-11 | đã kiểm |
| Cursor | Skill: `.agents/skills/`, `.cursor/skills/`, user `~/.agents/skills/`, `~/.cursor/skills/`; tương thích `.claude/skills/`, `.codex/skills/`; hỗ trợ `disable-model-invocation`. URL `cursor.com/docs/context/skills` chuyển hướng sang `docs.grok.com/...` (nội dung kiểu Cursor). `.cursor/rules` trang không nêu | `https://docs.grok.com/build/agents-window/skills` | 2026-12-11 | đã kiểm (nguồn lạ); rules: chưa kiểm |
| VS Code Copilot | Hỗ trợ frontmatter `user-invocable`, `disable-model-invocation`; instructions `AGENTS.md`, `.github/copilot-instructions.md`. Theo kết quả tìm (chưa mở trang reference): skill ở `.github/skills/`, `.claude/skills/`, `.agents/skills/` và `~/.copilot/skills/`, `~/.claude/skills/`, `~/.agents/skills/`; `chat.agentSkillsLocations` có trang gọi là deprecated, có trang mâu thuẫn | `https://code.visualstudio.com/docs/copilot/customization/agent-skills`, `https://code.visualstudio.com/docs/agents/reference/agent-skills-reference` | 2026-12-11 | đã kiểm (frontmatter); thư mục: chưa kiểm trực tiếp |

Khuyến nghị:
- Nguồn skill chung đặt ở `.agents/skills/` (Codex, Gemini, Cursor, VS Code đều đọc); với Claude Code đóng gói qua plugin (`skills/`) hoặc bản sao `.claude/skills/`.
- Skill chỉ cho người gọi: Claude/Cursor/VS Code `disable-model-invocation: true`; Codex `agents/openai.yaml` `policy.allow_implicit_invocation: false`.
- Tránh `bin/` trong plugin Claude nếu muốn phân phối qua claude.ai; gọi CLI qua `${CLAUDE_PLUGIN_ROOT}` trong hook. Hook Codex cần người dùng trust → tài liệu cài đặt phải nói rõ.

## Danh sách «chưa kiểm»
- Lựa chọn parser Python thuần ngoài `esprima`/`pyjsparser`.
- Ví dụ `w-[calc(...)]` chính thức; dạng `hsl(... / <alpha-value>)` trên tài liệu hiện tại.
- Host nào thực tế đã nói `2026-07-28` (Claude Code, Codex, Gemini, Cursor, VS Code).
- Cách ESLint bulk suppressions và Semgrep khớp finding qua thay đổi dòng.
- Mô tả cờ `uv export --no-dev`; chi tiết GitHub «workflow lockfile».
- Schema đầy đủ `source` của Codex marketplace; `.cursor/rules`; trang reference thư mục skill VS Code (404 ở URL cũ).
