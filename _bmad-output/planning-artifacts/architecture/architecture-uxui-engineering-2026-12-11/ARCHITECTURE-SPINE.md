---
name: 'uxui-engineering v4 (alpha.2 → beta.1)'
type: architecture-spine
purpose: build-substrate
altitude: initiative
paradigm: 'functional core / imperative shell, package-by-domain'
scope: 'Toàn bộ Framework: CLI, verifier, vòng đời ghi file, MCP, Host adapter, phát hành, dữ liệu Rule/token/Skill'
status: final
created: '2026-12-11'
updated: '2026-12-12'
binds: ['FR-1…FR-58', 'NFR-1…NFR-8']
sources:
  - ../../prds/prd-uxui-engineering-2026-12-11/prd.md
  - ../../prds/prd-uxui-engineering-2026-12-11/addendum.md
companions:
  - ../../research/tech-verification-2026-12-11.md
  - ../../research/target-repo.md
  - reviews/review-tech-reality.md
---

# Architecture Spine — uxui-engineering v4 (alpha.2 → beta.1)

Từ vựng theo PRD §3. Spine này chỉ cố định những điểm mà hai epic làm độc lập có thể chọn lệch nhau.

## Design Paradigm

Functional core / imperative shell, chia package theo miền nghiệp vụ.

- **Lõi thuần:** lập kế hoạch ghi, phân loại sở hữu, phân tích file, chạy Check, tính contrast, lọc Rule. Nhận dữ liệu, trả dữ liệu, không đụng đĩa hay tiến trình.
- **Vỏ:** đọc ảnh chụp trạng thái, giữ khoá, ghi đĩa, gọi git, in Envelope. Mỏng và không chứa quyết định nghiệp vụ.

| Tầng | Package trong `uxui_cli` | Chứa |
|---|---|---|
| Vào | `cli`, `mcp` | Phân tích tham số, vận chuyển, in Envelope |
| Miền | `lifecycle`, `verify`, `context`, `hosts`, `release` | Một nghiệp vụ mỗi package; `context` sở hữu cả dịch vụ `status` và `doctor` |
| Miền nền | `tokens`, `rules`, `config` | Mô hình dùng chung cho các miền trên |
| Nền | `frameworkdata`, `kernel` | Dữ liệu Framework, tin cậy, Lock; Envelope, lỗi, ghi nguyên tử, git |

## Invariants & Rules

```mermaid
graph TD
  cli[cli] --> lifecycle
  cli --> verify
  cli --> context
  cli --> release
  cli --> hosts
  cli --> tokens
  cli --> mcp
  mcp[mcp] --> verify
  mcp --> context
  mcp --> hosts
  mcp --> tokens
  mcp --> inspect[lifecycle.inspect: chỉ đọc]
  lifecycle --> hosts
  lifecycle --> config
  verify --> tokens
  verify --> rules
  verify --> config
  context --> rules
  context --> config
  context --> hosts
  context --> inspect
  context --> tokens
  hosts --> rules
  release --> hosts
  release --> tokens
  release --> rules
  tokens --> config
  tools[tools: generator lúc build] --> release
  tools --> verify
  tools --> hosts
  tools --> tokens
  tools --> rules
```

Mũi tên là chiều được phép import. Mọi package đều được import `frameworkdata` và `kernel`; `frameworkdata` chỉ import `kernel`. Không có mũi tên nào khác.

### AD-1 — Phụ thuộc một chiều, qua barrel

- **Binds:** all
- **Prevents:** logic nghiệp vụ nằm trong `cli`/`mcp`; import vòng giữa `lifecycle` và `verify`; import sâu vào nội bộ package khác.
- **Rule:** Chỉ import theo sơ đồ trên, và chỉ từ `__init__.py` của package đích. `mcp` và `context` chỉ được import phần chỉ đọc `lifecycle.inspect`; `mcp` không import `release`. `cli` là gốc lắp ráp nên được import barrel `mcp` để khởi chạy `uxui mcp serve`; chiều ngược lại bị cấm, vì `mcp` là vận chuyển mỏng gọi miền, không gọi `cli`. Cạnh `cli → mcp` do agent triển khai quyết định ngày 2026-12-12 (Story 1.2b, commit `b06ed5c`) theo quyền owner uỷ cho agent, không phải quyết định của owner; owner chưa xác nhận riêng cạnh này. `status` và `doctor` là hàm dịch vụ của `context`, nên CLI và MCP gọi cùng một hàm. `tools/` import package, kể cả `kernel` và `frameworkdata`; package không bao giờ import `tools/`. `lifecycle.inspect` là subpackage chỉ đọc có barrel riêng; đây là barrel con duy nhất được import từ ngoài package. Hàm tìm gốc repo và đường dẫn an toàn thuộc `kernel`. Một test duyệt AST mọi lệnh import, kể cả import trong thân hàm, và fail khi có cạnh ngoài sơ đồ. Trong lúc dời mã ở R1, cạnh chưa gỡ được phải khai trong danh sách tạm của test đó kèm story sẽ gỡ; danh sách này rỗng trước khi đóng R1. Module phẳng còn lại từ alpha.1 (`main.py` và các vỏ chỉ tái xuất) được test quy về nút của sơ đồ qua một bảng bí danh; vỏ chỉ được tái xuất barrel đích; bảng bí danh rỗng khi story tách `cli` ở R3 xong. Test AST áp cho cả `tests/`.

### AD-2 — Chỉ chạy mã của Bản cài CLI

- **Binds:** FR-10, FR-19, FR-23, NFR-2
- **Prevents:** tái diễn `MV-01`; một adapter mới gọi công cụ của repo bị kiểm.
- **Rule:** Mọi logic lúc chạy nằm trong package `uxui_cli`. `tools/` chỉ còn generator lúc build. Runtime chỉ chứa dữ liệu, không chứa file `.py` hay script. Cấm khởi chạy trình thông dịch, import, `exec` hay nạp plugin từ bất kỳ đường dẫn nào trong Consumer repo, kể cả cấu hình Tailwind. Tiến trình con lúc chạy chỉ gồm `git` và, riêng trong `doctor`, lệnh hỏi phiên bản của Host tìm thấy trên PATH; cả hai chỉ được khởi chạy từ `kernel`, bằng danh sách tham số cố định, và không bao giờ trỏ tới file trong Consumer repo. Lời gọi `node --check` trên file của Consumer repo ở alpha.1 bị gỡ ngay khi mã verify dời vào package; từ đó lỗi cú pháp JS không còn là Issue, và khi có adapter JSX/TSX thì file có lỗi cú pháp mang mã cấp `file` `PARSE_ERROR_RECOVERED`, chỉ được tính là kiểm một phần, và lượt cao nhất là `PARTIAL` (AD-11). Trình khởi chạy và `doctor` phân giải đường dẫn thật của CLI; CLI có đường dẫn thật nằm trong gốc project hay gốc git của project bị từ chối, để repo không tự cấp cho mình một CLI in `PASS`, trừ khi đường dẫn đó nằm dưới một thư mục bị `.gitignore` được track bỏ qua và không file nào dưới thư mục đó được track (ví dụ `<project>/.venv/` do `uv` hay `pip` tạo): khi đó CLI được dùng và `doctor` báo vị trí của nó; `.venv` có file được track, đường dẫn chưa track mà không bị bỏ qua, hay mọi đường dẫn trong project khi không có git đều bị từ chối. `CLI_NOT_RESOLVABLE` có `level` `run`, trạng thái `NOT_RUN`, exit 3: `uxui mcp` lấy exit 3 qua `kernel.exit_code`, trình khởi chạy (không phải CLI) thoát cùng mã 3, còn `doctor` chỉ dẫn mã trong finding mà không kéo theo trạng thái hay exit code (AD-5). `uxui mcp` áp cùng luật cho chính nó lúc khởi động (đường dẫn thật bị từ chối → `CLI_NOT_RESOLVABLE` ra stderr, exit 3, không phục vụ tool nào); `doctor` đọc, không chạy, file cấu hình MCP của các Host trong project và báo server có lệnh hay đối số phân giải vào project hay gốc git (`CLI_NOT_RESOLVABLE`, `detail` `mcp-server-inside-project`). Bộ test chặn kết nối mạng đi ra để giữ NFR-2, nhưng không chặn kênh liên tiến trình cục bộ mà AD-24 cần.

### AD-3 — Một cổng dữ liệu Framework

- **Binds:** FR-19, FR-10
- **Prevents:** wheel thiếu dữ liệu (`TP-01`); mỗi miền tự dò đường dẫn; payload trong wheel khác payload trong ZIP.
- **Rule:** Payload Runtime có đúng một generator, nằm trong `release`. Nó sinh cùng một cây cho ZIP consumer và cho `uxui_cli/_data/runtime`. Thư mục `_data` được generator dựng trước khi build wheel và trước khi chạy test; nó không được track, chỉ `_data/__init__.py` được track. Chỉ `frameworkdata` đọc `_data`, qua `importlib.resources`. Thiếu dữ liệu → lỗi `FRAMEWORK_DATA_MISSING`. Ở Bản cài CLI từ wheel, nơi không có nguồn để chạy generator, Verify gói kiểm `_data` khớp Artifact manifest đi kèm. Verify gói fail khi digest đầu ra của generator khác digest `_data`. Khi cây làm việc sạch, CI giải nén ZIP và so digest với `_data`: phải bằng nhau.

### AD-4 — Mô hình tin cậy Runtime

- **Binds:** FR-10, FR-4, FR-7
- **Prevents:** tin Lock do chính repo bị kiểm khai; có đường đọc Runtime bỏ qua kiểm tin cậy.
- **Rule:** Mọi lệnh đọc dữ liệu Framework cho một project gọi đúng một hàm `frameworkdata.open_runtime(project)`. Hàm này trả các byte đã kiểm (Rule, token, cặp contrast, Hợp đồng workflow) kèm mức tin cậy; package sở hữu từng loại dữ liệu theo AD-22 tự phân tích các byte đó. Mức `catalog`: digest Runtime nằm trong Trust catalog. Mức `local-dev`: digest bằng digest payload của chính Bản cài CLI. Mức `cli-bundled`: project chưa có Lock, dùng payload của Bản cài CLI; khi đó mọi lệnh đọc bỏ qua `packagePath`, `packageManifestSha256` và thư mục Runtime của project, vì đó là dữ liệu do chính repo bị kiểm khai. Mọi trường hợp khác → `UNTRUSTED_RUNTIME`. Trust catalog là file được track, đi kèm package, nằm ngoài payload, chỉ thêm dòng; quy trình phát hành thêm digest của bản vừa phát hành. Không có kho tin cậy nào ghi ngoài repo. Digest của `4.0.0-alpha.1` trong Trust catalog được tính từ cây consumer dựng từ git tại commit `a1e18fb` theo AD-18, không lấy từ thư mục `dist/` trên máy. Hàm tin cậy nhận Trust catalog làm tham số; chỉ điểm vào console nạp catalog đi kèm package. Mọi Lệnh ghi nhận catalog đó từ điểm vào console và truyền digest của nó xuống phục hồi Giao dịch dở (AD-7); phục hồi không tự nạp catalog. Test cần bản phát hành giả thì chạy CLI qua một runner trong `tests/` truyền catalog mở rộng; không biến môi trường hay cờ nào đổi được catalog. Planner của Lệnh ghi gọi cùng hàm tin cậy trên cây sắp cài và dừng khi không tin được, trừ khi có cờ cho phép tường minh; khi đó Lock ghi rõ và verify trả `BLOCKED` cho tới khi thay Runtime.

### AD-5 — Một mô hình kết quả

- **Binds:** FR-9, FR-12, mọi lệnh
- **Prevents:** mỗi lệnh tự đặt trạng thái và exit code; phân loại lỗi bằng so chuỗi (`MV-15`); phá hình dạng Envelope của alpha.1.
- **Rule:** `kernel` sở hữu kiểu Envelope, tập trạng thái và thứ tự gộp của PRD §3, enum Reason code, và hàm duy nhất `exit_code(status, reason_code, release)`; chỉ hàm này xử lý `--release`. Mỗi Reason code khai `level`: `run` (quyết định cả lượt; mang đúng một trạng thái và một exit code) hoặc `check`, `file` (gắn vào kết quả của một Check hay một file; mang trạng thái ở cấp đó, không mang exit code). Exit code của lượt verify chỉ suy từ trạng thái gộp của lượt. `reasonCode` của lượt là mã nặng nhất trong các mã đã dẫn tới đúng trạng thái gộp của lượt (ví dụ lượt `PARTIAL` có khoảng miễn mang mã của phần chưa kiểm, còn mã khoảng miễn nằm trong `reasonCodes` và `conformanceGaps`); trong cùng trạng thái, mã cấp `run` đứng trước mã cấp `check` và `file`. Mã đã phát hành không bị đổi tên hay xoá. Lệnh không phải verify giữ `status: "ERROR"` cho mọi lỗi như alpha.1 và lấy exit code từ Reason code; `status` vẫn trả exit 0 kèm trường `incompleteTransaction` khi có Journal dở. Chỉ engine quyết `PASS` hay `NO_NEW_ISSUES`: lượt không có Issue mới chỉ là `PASS` khi không có khoảng miễn nào và mọi File UI trong phạm vi đã được kiểm; có khoảng miễn thì là `NO_NEW_ISSUES` kèm `conformanceGaps`; còn File UI chưa được kiểm thì cao nhất là `PARTIAL`, không có ngưỡng tỷ lệ nào cho qua. `PASS` chỉ có một nghĩa ở mọi repo và mọi chế độ: mọi Check tầng `static` áp dụng cho các App scope được chọn đã chạy trên mọi File UI trong phạm vi, không có Issue và không có khoảng miễn nào. `PASS` không nói gì về Rule chưa có Check tầng `static`; Envelope ghi số Rule đó trong `rulesNotStaticallyChecked`. `PASS` cũng không nói gì về: file nằm ngoài gốc project (`--project` trỏ vào thư mục con là hợp lệ khi không có `--release`, và Envelope ghi `projectRoot` là đường dẫn của gốc project tương đối so với gốc git; `--release` chỉ chạy khi gốc project trùng gốc git, hoặc khi không có git và khi đó `projectRoot` là `null` («không có git» xác định bằng cách dò `.git`, file hay thư mục, từ gốc project lên gốc hệ thống file, không suy từ lỗi của lệnh git; `kernel.git` xoá mọi biến môi trường `GIT_*` trước khi gọi git; có `.git` mà git lỗi thì lượt là `NOT_RUN`, exit 3, `NO_GIT`, không rơi vào nhánh «không có git»); còn lại `ERROR`, exit 2, `INVALID_SCOPE`, chủ repo quyết 2026-12-12); file `.svg` độc lập, vốn là asset, không phải File UI và không bị quét (Envelope đếm trong `svgAssetCount`; SVG viết trong JSX hay HTML vẫn được kiểm); Rule, token và cặp contrast của bản rulebook khác bản Runtime đã Pin (`PASS` là đạt bản rulebook đã Pin, Envelope ghi `runtimeVersion`; Pin cũ hơn Bản cài CLI chỉ sinh cảnh báo `RUNTIME_OLDER_THAN_CLI`, còn Pin thấp hơn hằng `MIN_SUPPORTED_RUNTIME` của `kernel` bị chặn với `RUNTIME_UNSUPPORTED`, cấp `run`, `BLOCKED`, exit 4); và kết quả nhận qua một MCP server do repo tự khai thay cho Bản cài CLI. Không cờ hay cấu hình nào biến `NO_NEW_ISSUES` hay `FAIL` thành `PASS`: khoá cấu hình chỉ được làm Check chặt hơn mặc định của Framework, giá trị nới hơn mặc định là lỗi cấu hình `CONFIG_INVALID` (xem AD-9). `conformanceGaps` có mặt trong mọi Envelope của verify, ở mọi trạng thái, là mảng các mục `{code, count, detail?}` và rỗng khi không có khoảng miễn. Bảy mã khoảng miễn `EXTERNAL_CONFIG` (nguồn cấu hình khác `<gốc project>/design.config.json`, kể cả bên trong repo), `CHECKS_DISABLED` (Check tắt bằng cấu hình `checks.<checkId>.enabled: false`, AD-9; Profile không bao giờ làm mất Check), `SCOPE_EXCLUDED` (còn File UI của project theo định nghĩa PRD §3, vốn không phụ thuộc cấu hình, không được kiểm trong lượt này vì khai báo của repo hoặc vì lượt chỉ chọn một phần file: nằm ngoài mọi `sourceRoots` của App scope trong phạm vi, thuộc App scope khai `inScope: false`, khớp glob do repo thêm vào `excludeGlobs`, nằm dưới `generatedRoots`, nằm trong git submodule hay repo git lồng chưa có trong cây làm việc, hoặc thuộc App scope được chọn mà không nằm trong Scope file của lượt `--scope changed`/`staged`; `detail` là các mã nguồn đã gặp (`exclude-glob`, `generated-root`, `out-of-scope-app`, `outside-source-roots`, `partial-scope`, `runtime-dir-without-lock`, `submodule`) sắp tăng dần, nối bằng dấu phẩy không khoảng trắng, liệt kê mọi nguồn đã gặp, còn tên App scope ngoài phạm vi nằm trong `outOfScopeAppScopes`; `count` là số File UI khác nhau không được kiểm trong lượt, lấy hợp của mọi nguồn (file thuộc nhiều nguồn chỉ đếm một lần), bằng `uncoveredUiFileCount` sau khi áp cùng mức tối thiểu 1 cho cả hai trường nếu có nguồn nhưng hợp rỗng. Đây là số mục của khoảng miễn, mỗi submodule chưa có cây được tính một mục. Không dùng số này làm mẫu số SM-2; `outOfScopeAppScopes` khác rỗng luôn sinh mục này với `count` tối thiểu 1, kể cả khi App scope đó không có File UI nào; phần do khai báo của repo được đếm trên toàn project ở mọi lượt, kể cả lượt `--app-scope`, nên lượt `--app-scope` chỉ `PASS` khi cả repo không có khoảng loại nào; file đã track luôn được tính dù khớp `.gitignore`, chỉ file chưa track khớp `.gitignore` được track mới không tính (không theo `core.excludesFile` hay `.git/info/exclude`, để cùng một cây cho cùng kết quả trên mọi máy); không tính file khớp glob test/story mặc định của Framework trừ khi nó đạt được qua đồ thị import từ một file ngoài các glob đó (bắc cầu; `import`, `export … from`, `import()` và `require()` với chuỗi tĩnh; alias `paths`/`baseUrl` của `tsconfig` phân giải tĩnh) (khi đó nó là File UI), và thư mục Runtime `vendor/rulebook/` chỉ khi project có Lock tin cậy, còn chưa có Lock thì File UI dưới đó được đếm), `TOKEN_BRIDGE_UNAPPROVED`, `TOKEN_BRIDGE_ACTIVE` (App scope được chọn đang dùng Token bridge, dù đã ghi phê duyệt hay chưa), `BASELINE_NOT_EMPTY`, `EXCEPTIONS_ACTIVE` (ngoại lệ còn hạn khớp file trong tập kiểm của App scope được chọn hoặc tập quét chung AD-10, kể cả khi Scope file không chạm chỗ được miễn) nằm trong enum Reason code với trạng thái `NO_NEW_ISSUES`; khi có nhiều mã, `reasonCode` lấy theo đúng thứ tự vừa nêu. Với `--release`, `NO_NEW_ISSUES` trả exit 1, trừ khi khoảng miễn duy nhất là `EXCEPTIONS_ACTIVE`: Rule `EXC-003` cho phát hành nội bộ với ngoại lệ hợp lệ, nên khi đó exit 0. Khoảng miễn tính theo các App scope được chọn và phần chung của project (AD-13), kể cả khi Scope file không chạm tới mục được miễn: lượt `--scope changed` hay `--scope staged` có file đổi trên App scope còn Baseline đạt tối đa `NO_NEW_ISSUES`, và `count` của `BASELINE_NOT_EMPTY` là tổng số mục thuộc các App scope đó và phần chung, mỗi mục một lần. Lượt `--scope changed` hay `--scope staged` không bao giờ `PASS`: khi Scope file có ít nhất một file, lượt luôn mang `SCOPE_EXCLUDED` nguồn `partial-scope` và File UI của các App scope được chọn không nằm trong Scope file được cộng vào `count` theo luật hợp nói trên (tối thiểu 1); Scope file gồm mọi file đã đổi có đuôi trong danh sách quét của `raw-literal-sweep` (AD-10), không chỉ File UI, nên commit chỉ sửa một file `.ts` vẫn được Check đó quét, nên lượt đã kiểm đủ phần chọn và không có Issue mới là `NO_NEW_ISSUES`, exit 0 (hook pre-commit vẫn qua); Scope file rỗng vẫn là `N/A` với `NO_CHANGED_FILES`. `--release` chỉ chạy với `--scope full` cho toàn project (ở gốc git nếu có git): kèm `--scope changed`, `--scope staged`, `--app-scope` hay `--project` trỏ vào thư mục con của gốc git đều là `ERROR`, exit 2, `INVALID_SCOPE`, trước khi kiểm file nào (theo uỷ quyền 2026-12-12). Ngoại lệ còn hạn theo `EXC-002` luôn được liệt kê trong `acceptedRisks` và là khoảng miễn `EXCEPTIONS_ACTIVE` ở mọi `tier`: repo có ngoại lệ đang hiệu lực không nhận `PASS`. Kết quả riêng của mỗi app tính bằng cùng hàm gộp và cùng luật khoảng miễn; khoảng miễn không quy được về đúng một App scope (`EXTERNAL_CONFIG`, `SCOPE_EXCLUDED` của file không thuộc App scope trong phạm vi nào) tính cho mọi App scope, và `appScopes[i].status` chỉ là `PASS` khi trạng thái lượt là `PASS`. Trạng thái có ba cấp: file, Check, lượt kiểm; chỉ engine quy phần chưa kiểm thành `PARTIAL` (còn File UI được kiểm) hoặc `NOT_RUN` (không còn file nào được kiểm). Envelope giữ nguyên vị trí mọi trường của alpha.1 và chỉ thêm trường. Các trường thêm mà engine dùng để quyết `PASS` (mọi trường đếm phải bằng 0, mọi danh sách phải rỗng thì mới được `PASS`): `uncoveredUiFileCount`, `outOfScopeAppScopes` (AD-9), `partiallyCheckedFiles`, `unanalyzedClassExpressions` (AD-11), `tokenBridgeInUse`, `bridgedTokenUsageCount`, `contrastPairsNotEvaluated`, `classContrastNotEvaluated` (AD-14); `excludedFileCount` chỉ để báo, vì glob mặc định của Framework cũng được đếm ở đó; `svgAssetCount`, `sweptFileCount`, `runtimeVersion`, `detectedProfiles`, `profileDetection` và `tailwindConfigPaths` cũng chỉ để báo; `checksDisabled` là mảng mục `{checkId, reason, detail?, replacedBy?}` với `reason` là `config-disabled` (Check tắt bằng `checks.<checkId>.enabled: false`; `detail` là lý do repo khai, `replacedBy` bắt buộc) (giá trị duy nhất của enum `reason`), và mọi mục của nó sinh `CHECKS_DISABLED`; `reasonCodes` là danh sách đầy đủ, `reasonCode` là mục nặng nhất. Lệnh không phải verify giữ từ vựng trạng thái của alpha.1. Bất kỳ mã nào của enum cũng được dẫn trong `warnings` của Envelope (mảng các mục `{code, count}`) hoặc trong finding của `doctor`; khi đó trạng thái và exit code của mã không áp cho lượt chạy. Mã chỉ dùng làm cảnh báo được khai loại `warning` và không mang exit code, ví dụ `RUNTIME_OLDER_THAN_CLI` (Pin cũ hơn Bản cài CLI; Envelope kèm `runtimeVersion`, AD-4). Mã có exit 2 (đầu vào sai) và exit 5 (lỗi nội bộ) mang trạng thái `ERROR` của alpha.1; `ERROR` không tham gia thứ tự gộp vì lượt kiểm không chạy. Riêng `INVALID_SCOPE` và `MISSING_CONFIG` của verify ở alpha.1 mang `status: "FAIL"` với exit 2: từ R1 chúng mang `ERROR`, exit code giữ nguyên; đây là thay đổi có chủ đích, phải ghi changelog. stdout chứa đúng một tài liệu: Envelope, hoặc SARIF khi người dùng yêu cầu định dạng đó; chẩn đoán ra stderr. SARIF mang trạng thái của lượt, `reasonCode` và `conformanceGaps` trong thuộc tính của lượt chạy, để bên đọc không hiểu «0 kết quả» là `PASS`.
- **App sạch trong lượt chưa đạt.** Gộp kết quả riêng cùng phần chung để lấy trạng thái lượt trước khi xuất Envelope. Chỉ khi kết quả riêng là `PASS` mà lượt chưa `PASS` thì xuất `appScopes[i].status` bằng trạng thái lượt kèm `inheritedFromRun: true`. Không sao chép Issue của app khác vào app sạch, không gộp lại từ trường đã xuất. Các app còn lại giữ kết quả riêng.

### AD-6 — Một đường ống cho mọi Lệnh ghi

- **Binds:** FR-1…FR-8, FR-52, FR-23
- **Prevents:** mỗi lệnh tự cài chốt riêng (`LC-01`, `LC-02`, `LC-04`); lập kế hoạch ngoài khoá (`LC-03`); lệnh mới ghi vào Consumer repo ngoài đường ống.
- **Rule:** Mọi lệnh ghi byte vào Consumer repo đi đúng chuỗi: ảnh chụp chỉ đọc (ghi nhận Journal dở nếu thấy) → kế hoạch (hàm thuần, không IO) → lấy khoá → phục hồi Journal dở → chụp lại → Journal → cam kết → kiểm hậu điều kiện → ghi Lock → chốt Backup slot. Phục hồi Journal dở chỉ chạy khi đang giữ khoá, vì ngoài khoá không phân biệt được Giao dịch đã chết với Giao dịch đang chạy của tiến trình khác. Ở bước chụp lại: nếu vừa phục hồi thì lập lại kế hoạch từ ảnh chụp mới và Envelope ghi rõ đã phục hồi; nếu không thì so dấu vân tay với ảnh chụp đầu, lệch thì `STALE_PLAN`. Chuỗi này áp cho cả ghi Baseline và xuất token: `cli` lấy tập file mong muốn từ hàm thuần của `verify` hoặc `tokens` rồi giao cho planner của `lifecycle`. Tương tự, `cli` lấy nội dung cấu hình khởi tạo từ hàm thuần của `context` rồi giao cho planner của `init`; nhận diện stack chỉ nằm trong `context`. Mọi chốt (va chạm, drift, hạ phiên bản, Kênh, tin cậy) chỉ nằm trong planner. Trước khi lấy khoá không ghi gì; chỉ bước cam kết ghi ngoài thư mục Giao dịch. Dry-run là chuỗi này dừng sau bước kế hoạch: nó không lấy khoá, không phục hồi, không ghi byte nào, và khi thấy Journal dở thì Envelope kế hoạch có mục `INCOMPLETE_TRANSACTION` trong `warnings`; exit code của dry-run không đổi.

### AD-7 — Journal phiên bản 2

- **Binds:** FR-5, FR-3, FR-6
- **Prevents:** phục hồi xoá file ngoài Giao dịch (`LC-05`); test và mã gọi trạng thái bằng tên khác nhau; phục hồi sai hướng.
- **Rule:** Journal có schema và trường phiên bản. Trạng thái theo thứ tự: `PREPARED`, `PREIMAGES_SAVED`, `RUNTIME_SWAPPED`, `FILES_WRITTEN`, `LOCK_WRITTEN`, `COMMITTED`. `RUNTIME_SWAPPED` gồm cả trường hợp gỡ Runtime. Hậu điều kiện được kiểm sau `FILES_WRITTEN`; Lock là dấu cam kết. Trước `LOCK_WRITTEN` phục hồi luôn lùi về preimage; từ `LOCK_WRITTEN` trở đi phục hồi luôn tiến và chỉ dọn dẹp. Journal liệt kê riêng file tạo mới và file bị thay; phục hồi chỉ đụng hai danh sách đó và chỉ khi preimage đủ. Journal không có trường phiên bản là của alpha.1: phục hồi chỉ được đụng đường dẫn nằm trong vùng Framework sở hữu theo AD-8, suy độc lập với nội dung Journal; gặp đường dẫn ngoài vùng → dừng với `UNTRUSTED_JOURNAL`. Phép chặn theo vùng AD-8 này áp cho cả Journal phiên bản 2, cùng với phép kiểm preimage đủ. Vùng này cố định trong mã: file `seeded` của vùng là các đường dẫn mặc định, khoá `*Ref` của cấu hình trỏ nơi khác không được theo. Trong vùng, phục hồi và `repair` chỉ khôi phục hay xoá file Framework chứng minh được đã ghi (Runtime và `.uxui/`; file khớp hash Ownership manifest hoặc Skill của cây Runtime tin cậy theo AD-4: khớp Pin của Lock trên đĩa, digest trong Trust catalog được truyền, hoặc payload của Bản cài CLI; file hướng dẫn khi phần ngoài Managed block không đổi và khối chứng minh được); file khác giữ nguyên và được liệt kê trong `kept`. Giao dịch vừa thất bại trong cùng tiến trình phục hồi theo Journal của chính nó.

### AD-8 — Sở hữu và vùng ghi

- **Binds:** FR-1, FR-2, FR-5, FR-8, FR-55, NFR-3
- **Prevents:** hai nơi phân loại file khác nhau; file người dùng phải sửa bị coi là Modified managed file và chặn mọi `update`; Framework sửa file hạ tầng của dự án.
- **Rule:** Một hàm `classify` trong `lifecycle` trả một trong bốn lớp. `managed`: có hash trong Ownership manifest, Framework được thay; mỗi mục ghi nó sinh từ Runtime hay từ lệnh nào, và chỉ nguồn đó được thay nó. `modified-managed`: có trong manifest nhưng lệch hash. `seeded`: Framework tạo một lần rồi thuộc người dùng, gồm `design.config.json`, Token bridge, sổ ngoại lệ, ngân sách hiệu năng, ma trận hỗ trợ; manifest ghi đường dẫn không kèm hash; không Lệnh ghi nào sửa hay xoá chúng. `unmanaged`: mọi file khác. Baseline là `managed` sinh từ lệnh baseline. Planner của một lệnh chỉ tạo, thay hay xoá mục `managed` do chính nguồn của lệnh đó sinh; lệch hash ở mục do nguồn khác sinh không làm lệnh dừng. Khi `paths` đổi, lệnh sở hữu mục chịu trách nhiệm chuyển đường dẫn. Vị trí cố định, không cấu hình được: Runtime ở `vendor/rulebook/` [ADOPTED]; Lock, Ownership manifest, khoá, Journal và Backup slot dưới `.uxui/`. `paths` chỉ di dời file `seeded` và Baseline, tính tương đối so với gốc project. Framework không bao giờ sửa `.gitignore` gốc, hook, cấu hình MCP, cài đặt Host hay file khai báo gói của Consumer repo. Ownership manifest ghi cả thư mục do Framework tạo, để gỡ cài xoá được thư mục rỗng. Việc phân tích và gộp marker Managed block chỉ nằm trong `lifecycle`.

### AD-9 — Cấu hình là file của người dùng, mở rộng cộng thêm

- **Binds:** FR-8, FR-53, FR-54, FR-55, NFR-5
- **Prevents:** mỗi epic thêm khoá cấu hình với hình dạng riêng; Lệnh ghi ghi đè cấu hình người dùng.
- **Rule:** `config` sở hữu một JSON Schema duy nhất và một module mặc định duy nhất cho mọi miền. Bảng Source adapter → đuôi file và danh sách đuôi File UI của Framework (PRD §3; so khớp không phân biệt hoa thường) cũng nằm trong module mặc định đó, để `verify` và `context` cùng đọc; repo không bớt được danh sách đuôi, và File UI có đuôi chưa có Source adapter là `UNSUPPORTED`. `.svg` độc lập là asset, không phải File UI và không thuộc tập quét của `raw-literal-sweep`; Envelope đếm chúng trong `svgAssetCount` (quyết định 2026-12-12). `design.config.json` giữ `schemaVersion` 2 và là file `seeded`: sau khi tạo, không Lệnh ghi nào ghi vào nó; phiên bản và Pin chỉ nằm trong Lock. Ba trường cũ `rulebookVersion`, `packageManifestSha256`, `packagePath` chỉ được đọc khi chuyển đổi từ alpha.1 rồi bị bỏ qua; đây là thay đổi duy nhất về nghĩa và phải ghi changelog. Khoá mới: `scopes`, `paths` (`root`, `baseline`, `tokenBridge`, `exceptions`, `performanceBudget`, `supportMatrix`), `projectRules`, và tham số theo miền dưới khoá của miền đó (`lifecycle`, `verify`, `adapterOptions.<adapterId>`, `checks.<checkId>`). Khoá `adapters` giữ đúng kiểu của alpha.1: mảng tên Source adapter được bật, ở cấp gốc và trong `scopes[i]`; tham số của từng adapter nằm dưới `adapterOptions`. Schema nới `required` cho `rulebookVersion`, `performanceBudgetRef`, `supportMatrixRef`, `exceptionRegisterRef`; ba trường `*Ref` là tên cũ của `paths.performanceBudget`, `paths.supportMatrix`, `paths.exceptions`, và khai cả tên cũ lẫn tên mới với giá trị khác nhau là lỗi cấu hình. `design.config.json` không chứa tham số của MCP server. Khoá cấu hình thuộc đúng một trong bốn loại, khai trong schema; test duyệt schema fail khi một khoá có ảnh hưởng tới phạm vi hay kết quả Check chưa khai loại. Loại định phạm vi (`sourceRoots`, `generatedRoots`, `scopes[i].inScope`, `scopes[i].sourceRoots`, `excludeGlobs`, `adapters`; bỏ một Source adapter làm File UI của nó thành `UNSUPPORTED`, nên lượt cao nhất là `PARTIAL`): đổi được, và Envelope luôn nêu App scope ngoài phạm vi (`outOfScopeAppScopes`), số file bị loại (`excludedFileCount`) và số File UI không được kiểm trong lượt, hợp của mọi nguồn kể cả `partial-scope` (`uncoveredUiFileCount`, bằng `count` của `SCOPE_EXCLUDED`, AD-5). Glob loại file test và story mặc định của Framework không phải khoảng miễn; Mọi File UI của project mà khai báo của repo làm không được kiểm (thu hẹp `sourceRoots`, `inScope: false`, `excludeGlobs` do repo thêm, `generatedRoots`) đều được đếm trên toàn project và là khoảng miễn `SCOPE_EXCLUDED` (AD-5) ở mọi lượt, nên repo tự loại file hay app không nhận `PASS`. Lượt chạy chọn riêng một App scope bằng `--app-scope` chỉ chạy các Check riêng của app trên File UI của App scope đó. Check chung `raw-literal-sweep` theo AD-10 và AD-13. `uncoveredUiFileCount` và `SCOPE_EXCLUDED` của lượt vẫn đếm mọi File UI bị loại trên toàn project (cùng số với lượt toàn repo trên cùng cây), nên lượt này chỉ `PASS` khi cả repo không có khoảng loại nào; lượt này không dùng được với `--release` (`INVALID_SCOPE`), không chọn được App scope ngoài phạm vi (`APP_SCOPE_OUT_OF_SCOPE`, cấp `run`, `ERROR`, exit 2), và tên App scope không tồn tại là `UNKNOWN_APP_SCOPE` (cấp `run`, `ERROR`, exit 2). `--project` trỏ vào thư mục con của gốc git chỉ dùng được không kèm `--release` (AD-5). `uxui verify` không phụ thuộc Profile: mọi Check tầng `static` của mọi Profile chạy trên mọi repo và mọi App scope; Check gắn Profile chỉ sinh Issue ở nơi mẫu của nó xuất hiện (Check bảng không tìm thấy gì ở trang không có bảng), nên không Check nào không áp dụng vì Profile, Profile không đưa Check nào vào `checksNotApplicable` hay `checksDisabled`, và Profile không bao giờ đổi trạng thái hay exit code của verify. Profile do Framework nhận diện từ stack và cấu trúc repo bằng một hàm thuần trong `config` theo một bảng tín hiệu → Profile là dữ liệu trong module mặc định của `config` (dependency trong file khai báo gói, mẫu route, cấu trúc thư mục), có golden test dương và âm cho từng Profile; kết quả nhận diện và khoá `profiles` của repo (chỉ thêm Profile) chỉ dùng cho `context`, hướng dẫn agent và `doctor`; Envelope của verify ghi `detectedProfiles` và `profileDetection` (`signals` hoặc `none`) theo App scope, chỉ để báo. Hai Check tầng `static` gắn Rule của hai Profile khác nhau mà mâu thuẫn trên cùng một mẫu làm bước dựng rulebook fail (AD-10), nên chạy mọi Check cùng lúc không sinh Issue trái nhau. Nhận diện sai được sửa trong Framework, không bằng cấu hình của repo. Project khai `platform: no-ui` mà có File UI là `CONFIG_INVALID`. `adapterOptions.tailwind` là khối tham số của bộ giải nghĩa class Tailwind dùng chung cho các Source adapter, không phải tên adapter. `adapterOptions.tailwind.configPath` thuộc loại tham số chỉ chặt hơn (hướng `superset`): Framework tự tìm mọi cấu hình Tailwind ứng viên trong file git liệt kê (`tailwind.config.*`, đường dẫn `config` đọc tĩnh được từ `tailwindcss({ config })` hay `require('tailwindcss')(…)` trong `postcss.config.*`, và `@config`/`@theme` trong CSS); giá trị cấu hình nào trong bất kỳ ứng viên nào không phân giải tĩnh được (template có biểu thức xen, định danh, lời gọi, đường dẫn `config` động) làm Check phụ thuộc `NOT_RUN` với `TAILWIND_CONFIG_UNRESOLVED`, nên lượt cao nhất là `PARTIAL`; `configPath` chỉ thêm một ứng viên, phải nằm trong project, và không bỏ được ứng viên nào; mọi ứng viên phủ App scope đều được đọc, mục theme có giá trị literal trong bất kỳ ứng viên nào là giá trị thô, và Envelope nêu mọi ứng viên trong `tailwindConfigPaths`. Mọi `--config` khác file cấu hình ở gốc project đều là `EXTERNAL_CONFIG`. Loại vận hành và vị trí (thời gian chờ, số tiến trình, `paths.*`, `projectRules`, danh sách Host và Kênh, `tier`, `platform`, `profiles`): không ảnh hưởng tới việc một Issue có được tìm ra hay không; `paths.*` chỉ dời file `seeded` mà mọi nhân nhượng bên trong tự sinh khoảng miễn riêng, `tier` chỉ làm sổ ngoại lệ chặt hơn ở `strict`, và `platform: no-ui` chỉ hợp lệ khi project không có File UI và không file nào trong tập quét của `raw-literal-sweep` (AD-10) chứa JSX, còn lại là `CONFIG_INVALID`. Loại sinh khoảng miễn (`checks.<checkId>.enabled`): giá trị nới hơn được nhận nhưng luôn sinh `CHECKS_DISABLED`. Loại tham số của Check và adapter: chỉ được chặt hơn mặc định của Framework; ngưỡng nới hơn mặc định, thêm giá trị vào danh sách giá trị cấu trúc được miễn, hay bỏ bớt hàm gộp class mặc định đều là `CONFIG_INVALID`. Không có khoá ngưỡng tỷ lệ file không được kiểm. Hàm thuần chọn File UI theo App scope và hàm thuần liệt kê workspace của monorepo nằm trong `config`, để `verify` và `context` cùng gọi. Ghi đè Token bridge theo App scope chỉ khai trong file Token bridge. Mọi khoá ghi đè được trong `scopes[i]`; App scope thắng cấp gốc. Không có `scopes` nghĩa là một App scope ngầm dựng từ các trường cũ. Mỗi file thuộc nhiều nhất một App scope: scope có `sourceRoot` dài nhất chứa file; hai scope trùng `sourceRoot` là lỗi cấu hình. Cấu hình là nguồn sự thật cho danh sách Host và Kênh; khi cấu hình đã tồn tại, cờ chọn Host hay Kênh trên dòng lệnh bị từ chối với `CONFIG_IS_SOURCE`. Chuyển đổi cấu hình alpha.1 chỉ diễn ra trong bộ nhớ. Thêm khoá phải sửa schema trong `config` kèm test.

### AD-10 — Hợp đồng Source adapter, facts và Check

- **Binds:** FR-21, FR-22, FR-25, FR-45, FR-57
- **Prevents:** adapter và Check hiểu facts theo hai cách, ra PASS giả; hai nguồn khai ánh xạ Check ↔ Rule.
- **Rule:** `verify` sở hữu một schema facts có phiên bản với năm loại: `declaration`, `class_token`, `element`, `at_rule`, `custom_property`. Mỗi fact mang vị trí và trường `snippet`. `class_token` mang chuỗi gốc, khai báo đã giải nghĩa (gồm hệ số độ mờ nếu có) và `elementId` là số thứ tự phần tử chứa nó trong file, để Check ghép được các class trên cùng một phần tử; giải nghĩa class Tailwind là việc của adapter. Source adapter là hàm thuần nhận nội dung một file và trả facts. Check nhận facts và trả Issue. Check không đọc file. Với sweep, engine chuyển byte đã chọn cho lexer thuần của adapter. Lexer phát fact `declaration` cho mỗi literal kèm vị trí nguồn, `snippet` và `matchRule`, cùng chẩn đoán cấp file. Các fact riêng này chỉ cấp cho sweep. Check chuyên biệt và sweep dùng cùng toạ độ nguồn trước khi lọc ngoại lệ và Baseline. Check nào cần nhìn cả App scope (ví dụ tìm nguồn giảm chuyển động toàn cục) khai điều đó, và engine đưa cho nó facts của mọi file thuộc App scope kể cả khi Scope file là `changed` hay `staged`. Mỗi Check khai trong chính module của nó: ID kebab-case, danh sách Rule ID, loại facts cần; đây là nguồn duy nhất của ánh xạ Check ↔ Rule, metadata Rule sinh từ đó. Mỗi Check tầng `static` khai thêm mẫu nó xét (loại facts và điều kiện khớp) cùng chiều của Rule trên mẫu đó (đòi hay cấm); generator chỉ mục Rule làm bước dựng rulebook fail khi hai Check tầng `static` gắn Rule của hai Profile khác nhau có cùng mẫu mà khác chiều, vì verify chạy mọi Check của mọi Profile (AD-9). Mỗi Check khai thêm `layer`: `static` (chạy trong `uxui verify`, nằm trong `verify`), `package` (chạy trong Verify gói) hoặc `browser` (chạy trong bộ trình duyệt của Framework, nằm ngoài `uxui_cli`); generator chỉ mục Rule gom khai báo của cả ba tầng và ghi `layer` cạnh tên Check. `PASS` của `uxui verify` chỉ nói về Check tầng `static`. Trong chỉ mục Rule, `method` là `mixed` khi Rule có Check tầng `static`, `framework-checked` khi Rule chỉ có Check tầng `package` hoặc `browser` (chạy trên Framework, không chạy trên repo của người dùng), và `manual` khi không có Check; ánh xạ Check → Rule phải kèm câu của Rule mà Check kiểm. Check chỉ chạy khi mọi Rule ID của nó có trong dữ liệu đã mở; thiếu thì Check ghi `NOT_RUN` với `RULE_NOT_IN_RUNTIME`. Engine là nơi duy nhất áp phép chọn file trong lượt verify, gán App scope và tính trạng thái gộp; định nghĩa phép chọn nằm trong `config`. Thứ tự lọc cố định: Issue thô → ngoại lệ còn hạn → Baseline. Lệnh baseline ghi tập Issue sau bước lọc ngoại lệ. Ngoại lệ hết hạn sinh một Issue riêng không vào được Baseline. Sổ ngoại lệ giữ đủ trường của alpha.1 (`id`, `ruleId`, `reason`, `owner`, `reviewer` khác `owner`, `expires`, `mitigation`) và chỉ thêm trường định phạm vi. Theo `EXC-002`, không khai được ngoại lệ cho Rule `SEC-*`, Rule `A11Y-*` và mọi Rule có ánh xạ WCAG; mục như vậy làm sổ không hợp lệ. Mục định phạm vi bằng glob phải nêu Check, có mã theo dõi, có hạn không xa hơn một hằng có tên trong `verify`, và glob không được khớp toàn bộ File UI của một App scope, và với Check có tập quét riêng như `raw-literal-sweep` thì không được khớp toàn bộ file của một đuôi hay của một App scope trong tập quét đó; vi phạm làm sổ không hợp lệ. `tier: strict` giữ hành vi alpha.1. Có ngoại lệ được chấp nhận thì sinh Issue không được lọc bởi chính sổ ngoại lệ hay Baseline. Hành vi của engine trên sổ ngoại lệ không phải là Check và không được tính vào tỷ lệ Rule có Check. Mỗi adapter có golden test xuất facts cho cùng một bộ mẫu. Check `raw-literal-sweep` (Rule `FND-001`, tầng `static`) quét mọi file văn bản git liệt kê của project (đã track, và chưa track mà không bị `.gitignore` được track bỏ qua; không có git thì mọi file dưới gốc project trừ thư mục build mặc định) có đuôi trong danh sách quét của Framework: mọi đuôi File UI, `.js`, `.mjs`, `.cjs`, `.ts`, `.mts`, `.cts`, và file cấu hình Tailwind hay PostCSS; nó quét bất kể `sourceRoots`, `excludeGlobs`, `generatedRoots` hay `inScope` (các khoá đó vẫn được đếm trong `SCOPE_EXCLUDED` cho mọi Check khác). Nó chỉ bỏ file khớp glob test/story mặc định của Framework (trừ file đạt được qua đồ thị import từ một file ngoài các glob đó (bắc cầu; `import`, `export … from`, `import()` và `require()` với chuỗi tĩnh; alias `paths`/`baseUrl` của `tsconfig` phân giải tĩnh)), `vendor/rulebook/` khi có Lock tin cậy, file token của Framework mà đường dẫn có trong Lock tin cậy hay payload của Runtime và byte trùng bản tin cậy (file do `tokens export` sinh thì so với kết quả dựng lại tất định trong bộ nhớ từ Runtime đã Pin; `.uxui/managed-files.json` một mình không bao giờ miễn, và mục giả trong đó không đổi gì: file bị quét như thường), khai báo custom property trong `tokenSources` của Token bridge đang dùng (AD-14), và `.svg` độc lập. Nó tìm màu literal và độ dài literal có đơn vị theo luật lexer và luật vị trí của AD-11 (văn xuôi như `'Issue #123'` không bị tính); literal đã được một Check chuyên biệt báo trực tiếp là cùng vi phạm giá trị thô `FND-001` ở cùng file và cùng vị trí (dòng và cột bắt đầu của chính literal màu hay độ dài, không phải của token class chứa nó) thì không báo lại; mỗi Issue của Check này mang trường `matchRule` là điều kiện đầu tiên khớp theo thứ tự `css`, `d`, `c`, `b`, `a` của AD-11, để test và số đo đọc được; mọi literal khác là Issue `FND-001` với `checkId` `raw-literal-sweep`. Việc dời literal thỏa AD-11 ra ngoài `sourceRoots` không loại nó khỏi sweep. Phạm vi kết quả theo AD-13.

### AD-11 — Bộ phân tích cú pháp

- **Binds:** FR-22, FR-23, NFR-4
- **Prevents:** hai adapter chọn hai parser; chạy cấu hình của repo để lấy theme.
- **Rule:** CSS dùng `tinycss2` [ADOPTED]. File `.ts`, `.mts`, `.cts` dùng grammar `typescript`; `.tsx`, `.jsx`, `.js`, `.mjs`, `.cjs` dùng grammar `tsx`; cả hai từ `tree-sitter-typescript`, chỉ đọc tĩnh. Cấu hình Tailwind đọc bằng cùng hai grammar theo đuôi file. Cây có nút lỗi vẫn được trích facts từ phần lành, nhưng file đó chỉ được coi là kiểm một phần: nó mang mã cấp `file` `PARSE_ERROR_RECOVERED` và lượt kiểm cao nhất là `PARTIAL`. Tương tự, mọi cấu trúc mang giá trị thiết kế mà adapter không phân tích tĩnh được đều được đếm theo file: biểu thức class ở mọi prop mang class (ghép động, biến, spread; prop dạng class khác `className`/`class` mà adapter không đọc, như `iconClassName`, `classNames={{…}}`), `style={biến}` hay object style có spread hoặc giá trị không literal, CSS-in-JS (template của styled-components hay emotion, lời gọi `css()`), và prop `fill`, `stroke`, `color` của phần tử JSX có giá trị không literal; giá trị literal ở các chỗ này được kiểm như khai báo CSS (giá trị thô → Issue). Tên trường và mã giữ nguyên (`unanalyzedClassExpressions`, `CLASS_EXPRESSION_UNANALYZED`) và phủ cả class lẫn style. Prop dạng class là prop có tên khớp mẫu do Framework giữ (`className`, `class`, `classNames`, hay tên kết thúc bằng `ClassName`); giá trị literal ở mọi prop khác vẫn bị `raw-literal-sweep` quét. Luật này áp cả cho file `.js`, `.mjs`, `.cjs` chứa JSX: chúng không tính vào mẫu số File UI nhưng vẫn được quét và đếm. Còn ít nhất một biểu thức như vậy thì file chỉ được kiểm một phần, mang mã cấp `file` `CLASS_EXPRESSION_UNANALYZED`, và lượt cao nhất là `PARTIAL`. Envelope đếm số biểu thức trong `unanalyzedClassExpressions` và số file chỉ kiểm một phần (vì `PARSE_ERROR_RECOVERED` hay `CLASS_EXPRESSION_UNANALYZED`) trong `partiallyCheckedFiles`. Class Tailwind lấy giá trị từ bảng màu hay thang đo mặc định của Tailwind, hoặc từ mục theme do repo khai (`theme`, `theme.extend`, preset) có giá trị literal thay vì `var()` của token hợp lệ (`var(--ds-…)` của Framework hay token đã bridge), là giá trị thô và sinh `FND-001` ở chỗ dùng class; class trong `@apply` của CSS được giải nghĩa như class trong `className`; utility màu hay độ dài không giải được giá trị làm Check liên quan `NOT_RUN` cho file đó với mã cấp `check` `TAILWIND_CLASS_UNRESOLVED`; bộ giải nghĩa đọc `prefix` và `important` của cấu hình, và class có giá trị tuỳ ý `[...]`, thuộc tính tuỳ ý `[prop:value]` hay modifier `!` được giải nghĩa hoặc rơi vào `TAILWIND_CLASS_UNRESOLVED`, không bị coi là class tự đặt tên; class trong `class` của file `.html`/`.htm` được giải nghĩa như trong `className`; phần cấu hình Tailwind không đọc tĩnh được làm Check phụ thuộc `NOT_RUN` với mã cấp `check` `TAILWIND_CONFIG_UNRESOLVED`. Check `raw-literal-sweep` (AD-10) chỉ làm việc ở mức token, không chạy mã: token chuỗi và đoạn template của `tree-sitter` cho JS/TS, token `tinycss2` cho CSS và cho nội dung chuỗi; file markup (`.html`, `.htm`, `.vue`, `.svelte`, `.astro`, `.mdx`) tách khối `<style>` và thuộc tính `style` cho `tinycss2`, khối `<script>` và biểu thức cho grammar `tsx`, còn giá trị thuộc tính là chuỗi. Màu literal là token hash 3, 4, 6 hay 8 chữ số hex, hoặc hàm `rgb()`, `rgba()`, `hsl()`, `hsla()`, `hwb()`, `lab()`, `lch()`, `oklab()`, `oklch()`, `color()`, `color-mix()`, hoặc từ khoá màu có tên của CSS Color 4 (danh sách trong module mặc định của `config`, trừ `transparent`, `currentColor`, `inherit`, `initial`, `unset`, `revert`, `none`); từ khoá màu có tên được xét trong họ CSS và ở vị trí (d) theo token, còn ở vị trí (c) chỉ khi cả chuỗi là từ khoá đó, và không bao giờ theo điều kiện (a). Hàm màu mà mọi đối số kênh màu (và mọi màu đầu vào khác `transparent` của `color-mix()`, trong đó phải có ít nhất một màu dùng token) là `var(--…)` của token hợp lệ theo AD-14 (token semantic/component hợp lệ của Framework hay token có ánh xạ hiệu lực, với trạng thái phê duyệt báo riêng), có hay không kênh alpha literal (`/ 0.5`, `<alpha-value>`), là dùng token chứ không phải literal và không là chỗ trúng của `raw-literal-sweep` (ví dụ `hsl(var(--primary))`, `rgb(var(--x) / 0.5)`); `var()` tới custom property không biết hay chưa ánh xạ vẫn qua các Check token hiện có ở File UI, còn ở file chỉ `raw-literal-sweep` quét thì hàm màu đó là chỗ trúng; chuỗi là giá trị của `href`, `id`, `for`, `htmlFor`, `to` không bị coi là màu. Độ dài literal (`px`, `rem`, `em`, `vh`, `vw` và mọi đơn vị độ dài CSS) chỉ tính ở ngữ cảnh style mà lexer nhận ra: giá trị CSS, hay chuỗi phân tích trọn thành một độ dài hay shorthand CSS; danh sách giá trị cấu trúc của Framework được miễn và cấu hình chỉ thu nhỏ được danh sách đó. Luật vị trí của `raw-literal-sweep`: trong file họ CSS (`.css`, `.scss`, `.sass`, `.less`, `.pcss`, `.postcss`, `.styl`, `.stylus`), khối `<style>` và thuộc tính `style` của markup, mọi giá trị khai báo đều được xét. Trong JS/TS (kể cả biểu thức JSX, khối `<script>`, file cấu hình Tailwind hay PostCSS) và giá trị thuộc tính của markup, một chuỗi hay đoạn template chỉ là chỗ trúng khi: (a) cả giá trị sau khi bỏ khoảng trắng đầu cuối phân tích trọn thành một màu CSS, một độ dài, một giá trị CSS chỉ gồm độ dài, màu, số và từ khoá CSS (như `1px solid #ccc`), một danh sách khai báo CSS (`prop: value; …`) hay một stylesheet CSS (`selector { … }`); (b) là chuỗi class có token mang giá trị tuỳ ý (`bg-[#123456]`, `w-[12px]`, `[color:#f00]`); (c) là giá trị của khoá object hay thuộc tính JSX/markup có tên là tên thuộc tính CSS (camelCase hay kebab-case) hay tên prop style đã biết (`sx`, `css`, `style`, `fill`, `stroke`, `color`, `stopColor`, `backgroundColor`, system props như `bg`, `p`, `m`), ở mọi độ sâu lồng; hoặc (d) nằm trong template có tag `styled`, `css`, `keyframes`, `createGlobalStyle`, `styled.*`, `styled(…)` hay `*.attrs(…)`, hoặc là nội dung của phần tử `<style>` trong JSX. Vị trí (c) gồm cả object đối số của hàm tạo theme hay style đã biết (`createTheme`, `extendTheme`, `style()` của vanilla-extract; danh sách trong module mặc định). Ở vị trí (c) và (d), giá trị không phải literal tĩnh (template có biểu thức xen, định danh, lời gọi hàm, truy cập thành viên, biểu thức điều kiện, phép nối có toán hạng không phải literal) không bị bỏ qua lặng lẽ: mỗi giá trị như vậy được đếm vào `unanalyzedClassExpressions`, file mang `CLASS_EXPRESSION_UNANALYZED` và lượt cao nhất là `PARTIAL`; đây là hàng rào chính. Kiểm bổ sung: các đoạn tĩnh của template được nối lại theo thứ tự (biểu thức xen coi như rỗng) rồi tách token, chỉ báo literal khi chứng minh được giá trị tĩnh, kể cả nội suy chuỗi rỗng. Không suy ra một màu từ việc xoá biểu thức chưa biết. Với giá trị chưa biết ở (c) hoặc (d), giữ chẩn đoán một phần, và phép nối `+` mà mọi toán hạng đều là literal chuỗi được gộp trước khi xét. Ở vị trí (c), số trần (literal số) là giá trị của khoá thuộc tính CSS kiểu độ dài (danh sách trong module mặc định) là độ dài thô theo luật px, trừ khoá mà bảng hệ style của Framework (theo từng hệ: khoá spacing của `sx` và system props của MUI, và các hệ khác có trong bảng) ánh xạ tới thang theme, và trừ giá trị trong danh sách giá trị cấu trúc (`0`). Chuỗi dựng động ở vị trí khác (c), (d) không là chỗ trúng. File `.js`, `.mjs`, `.cjs` có JSX, kể cả ngoài `sourceRoots`, được adapter JSX phân tích cho mục đích này: biểu thức class hay style không phân tích tĩnh được trong đó được đếm vào `unanalyzedClassExpressions` như trong File UI, nên lượt cao nhất là `PARTIAL`. Văn xuôi như `'Issue #123'`, `'Tầng #2'`, `'Phòng #A12'` không là chỗ trúng vì không thoả điều kiện nào. Danh sách thuộc tính CSS, tên prop style, từ khoá CSS và tag template nằm trong module mặc định của `config`; cấu hình không bớt được danh sách nào. File mà lexer không tách được mang `PARSE_ERROR_RECOVERED`, kể cả file không phải File UI. Parser là dependency bắt buộc; nền tảng không có wheel dựng sẵn nằm ngoài ma trận hỗ trợ. Nếu vẫn không nạp được parser lúc chạy, các file đó nhận `NOT_RUN` với `ADAPTER_DEPENDENCY_MISSING` và file CSS vẫn được kiểm. Phần cấu hình không phân giải tĩnh được → liệt kê trong Envelope, Check phụ thuộc ghi `NOT_RUN`.

### AD-12 — Dấu vân tay Issue

- **Binds:** FR-52, FR-12
- **Prevents:** Baseline và SARIF nhận diện cùng một Issue theo hai cách; Baseline vỡ khi dịch dòng hoặc khi đổi hệ điều hành.
- **Rule:** Một hàm duy nhất trong `verify`: SHA-256 của Rule ID, Check ID, đường dẫn tương đối so với gốc project dạng POSIX chuẩn hoá NFC, `snippet` của fact, và số thứ tự của `snippet` trùng trong file. Mỗi mục Baseline lưu cả các đầu vào này cùng phiên bản công thức, không chỉ giá trị băm. Không dùng số dòng. Check không tự dựng `snippet`. Issue contrast trên token lấy file khai giá trị vai trò chữ làm `file`, và `snippet` gồm App scope, theme và hai vai trò. Issue contrast sinh từ chỗ dùng class trên một phần tử lấy file chứa phần tử đó làm `file` và `snippet` của fact `class_token` mang màu chữ. Baseline và trường `partialFingerprints` của SARIF dùng chính giá trị này, khoá mang hậu tố phiên bản. File do Framework sinh không chứa thời điểm chạy.

### AD-13 — Phân giải Scope

- **Binds:** FR-11
- **Prevents:** CLI, MCP và hook tính tập file đổi theo ba cách.
- **Rule:** `verify.scope` sở hữu ngữ nghĩa Scope và gọi git qua `kernel.git`. `changed` = cây làm việc so với điểm rẽ nhánh của mốc, cộng file chưa track; yêu cầu git ≥ 2.30. `staged` = danh sách trong index, nội dung đọc từ index bằng đường dẫn tính từ gốc git repo. Kết quả quy về đường dẫn tương đối so với gốc project. Lượt `changed`/`staged` có Scope file khác rỗng luôn mang `SCOPE_EXCLUDED` nguồn `partial-scope` và không bao giờ `PASS`; `--release` chỉ nhận `full` (AD-5). File đổi không thuộc App scope nào được đếm riêng (`changedFilesOutsideAppScope`) và không được giao cho Check riêng của app. Từ Story 6.9b file này vẫn thuộc tập quét chung nếu đúng đuôi. Riêng việc đếm này không đổi trạng thái, còn File UI bị loại vì khai báo của repo vẫn làm lượt mang `SCOPE_EXCLUDED` như mọi lượt (AD-5). Với `changed` và `staged`, không có git → `NOT_RUN` `NO_GIT`.

- **Phạm vi kết quả.** Engine liệt kê tập ứng viên toàn project theo AD-10. `full` lấy toàn tập, `changed` và `staged` lấy giao với đường dẫn đổi còn tồn tại trong ảnh chụp tương ứng. Áp dụng cùng phép giao cho Issue và mã kiểm một phần của sweep. Có thể đọc thêm file để phân giải ngữ cảnh theo AD-10, không báo lỗi riêng của file không đổi vào kết quả lượt hẹp. Giữ các khoảng miễn theo AD-5. File đã xoá khỏi index không được đọc lại từ đĩa. Với `staged`, lấy cả mã, import, cấu hình dự án, cấu hình Tailwind, Token bridge, sổ ngoại lệ, đích liên kết của file HTML và Baseline được track từ index để thay đổi chưa stage không làm đổi kết quả. Không trộn nội dung đĩa vào file thiếu trong index. `--config` tường minh khác file gốc theo Story 5.7.
- **Gán kết quả.** `--app-scope` giới hạn kết quả riêng của app vào app được chọn. Sweep vẫn xét file bị repo loại và file không thuộc app nào. Mọi phát hiện ở file không gán được vào app trong phạm vi khai báo là kết quả chung (`appScope: null`), gộp một lần tại gốc, kể cả khi có `--app-scope`. Bỏ Issue riêng của app hợp lệ khác nếu người chạy không chọn app đó. Cùng phép gán cho Baseline và ngoại lệ. Không cho phép bỏ một Issue đã lọc mà không ghi khoảng miễn tương ứng.
- **Không có file.** Sau kiểm đầu vào và tin cậy, Scope hẹp rỗng cho `N/A`. Từ 6.9b, Scope hẹp có riêng file sweep vẫn được kiểm. Với `full` trên project UI mà không một File UI nào được adapter kiểm, vẫn chạy sweep và gộp `NO_SUPPORTED_FILES` theo PRD §3. Issue mới cho `FAIL`, còn lại `NOT_RUN`. Project `no-ui` hợp lệ theo AD-9 giữ `N/A`.

### AD-14 — Vai trò token là từ vựng chung

- **Binds:** FR-23, FR-51, FR-57, FR-42…FR-48
- **Prevents:** Check so tên biến cứng `--ds-*`; contrast tính trên giá trị của Framework thay vì của repo; `tokens` tự đọc file của Consumer repo.
- **Rule:** Vai trò token là đường dẫn token semantic của Framework. Token bridge ánh xạ tên token của Consumer repo sang một hoặc nhiều vai trò, viết bằng đường dẫn đầy đủ `semantic.*` hoặc `component.*` có trong dữ liệu token của Framework, không bao giờ sang primitive; nó không tắt được Check. Token bridge **đang dùng** ở một App scope khi có ít nhất một ánh xạ hiệu lực cho App scope đó; Token bridge không có ánh xạ nào (như file `init` tạo sẵn) thì không đang dùng: không sinh khoảng miễn, không chạy kiểm vai trò hay contrast trên bridge. Token bridge khai `tokenSources`: các file CSS nơi Consumer repo định nghĩa token; file thuộc App scope khác bị bỏ qua khi phân giải, trừ file mà `scopes[i].tokenSources` của chính App scope đó khai tường minh (không suy từ đồ thị dependency của workspace; quyết định 2026-12-14). Facts `custom_property` lấy từ các file đó; khai báo custom property bên trong chúng là định nghĩa token nên không bị Check `FND-001` soi giá trị thô, còn mọi khai báo khác trong cùng file và mọi chỗ dùng token chưa bridge ở File UI vẫn bị kiểm. Phần miễn này chỉ áp khi Token bridge đang dùng, chỉ cho file `.css`, và không miễn tham chiếu tới primitive của Framework hay tới token `--ds-*` không tồn tại. Kiểu của vai trò phải khớp kiểu giá trị đã phân giải của token; lệch kiểu làm Token bridge không hợp lệ. Selector trong `tokenSources` định nghĩa lại một token đã ánh xạ mà không được khai là theme hay density làm Check contrast của App scope đó `NOT_RUN` với `TOKEN_THEME_UNDECLARED`. Vai trò bắt buộc phải ánh xạ là mọi vai trò xuất hiện trong các cặp contrast của Framework; Consumer repo không thu hẹp được tập này, và Framework không có tập thu gọn theo Profile. Nhiều token của repo được trỏ cùng một vai trò; khi đó mọi tổ hợp giá trị đều được tính. Còn cặp contrast nào chưa tính được vì thiếu ánh xạ thì Check contrast của App scope đó ghi `TOKEN_ROLE_UNMAPPED` và lượt kiểm cao nhất là `PARTIAL`, không bao giờ `PASS`; Envelope nêu số cặp đã tính (`contrastPairsEvaluated`), số cặp chưa tính (`contrastPairsNotEvaluated`) và các vai trò còn thiếu; chỗ dùng mà Check contrast theo chỗ dùng không tính được được đếm trong `classContrastNotEvaluated`, và khác 0 thì lượt cao nhất là `PARTIAL`. Trong CSS token của Framework, scope lồng nhau khai đủ ba thuộc tính mode; chỉ phần tử gốc được khai thiếu trục. Token bridge đã được phê duyệt (người sở hữu và người duyệt khác nhau, có ngày duyệt, và digest nội dung đã duyệt có mặt và khớp nội dung hiện tại của các phần quyết định kết quả: ánh xạ, ghi đè theo scope, `tokenSources`, khai báo theme và density) không sinh Issue `FND-001` cho token đã ánh xạ; sửa các phần đó sau khi duyệt làm phê duyệt hết hiệu lực; chưa phê duyệt thì có thêm khoảng miễn `TOKEN_BRIDGE_UNAPPROVED`. Phê duyệt là dữ liệu do chính repo ghi nên Framework không kiểm được ai đã duyệt: App scope đang dùng Token bridge (nêu trong `tokenBridgeInUse`) luôn mang khoảng miễn `TOKEN_BRIDGE_ACTIVE` (`count` = `bridgedTokenUsageCount`, tối thiểu 1 kể cả khi Scope file không chạm chỗ dùng nào) và không bao giờ nhận `PASS`; kết quả cao nhất là `NO_NEW_ISSUES`. Repo chỉ nhận `PASS` khi dùng token của Framework. Rulebook ghi rõ điều này ở phần áp dụng cho repo cũ. Tập token hợp lệ của một App scope = token Framework ∪ token đã bridge. Engine gom facts `custom_property` từ adapter CSS rồi gọi `tokens` để phân giải giá trị theo App scope và theme (chuỗi `var()`, kênh HSL, ghi đè theo scope); `tokens` không đọc file của Consumer repo. Cặp contrast khai trên vai trò và tính trên giá trị đã phân giải. Check contrast theo chỗ dùng (class trên một phần tử, khai báo trong một rule CSS) chạy ở mọi App scope, kể cả App scope chỉ dùng token của Framework; chỉ Check contrast theo cặp vai trò trên giá trị token là không áp dụng khi App scope không đang dùng Token bridge, vì giá trị token của Framework đã được Verify gói kiểm. Định dạng Token bridge độc lập với định dạng resolver của Framework.

### AD-15 — Một nguồn, một generator

- **Binds:** FR-17, FR-26, FR-33, FR-37, FR-38, FR-45, FR-56
- **Prevents:** sửa tay file sinh; hai nơi khai cùng một danh mục; hai nơi so khớp Task hint.
- **Rule:** Mỗi sản phẩm sinh có đúng một nguồn và một generator: chỉ mục Rule, Skill, Host adapter, đầu ra token, tài liệu trạng thái, payload Runtime. Mọi file sinh được track có tên trong một danh mục file sinh (đường dẫn → generator); CI dựng lại rồi so với git theo danh mục này; `_data` không track thì so bằng digest. Dấu trong file tuỳ định dạng: file văn bản có cú pháp chú thích mang dòng đánh dấu ở dòng đầu; file Markdown có frontmatter mang dòng đánh dấu ngay sau dấu đóng frontmatter; file JSON do Framework sở hữu schema mang một thuộc tính đánh dấu khai trong schema; file JSON theo DTCG mang dấu trong `$extensions`; file theo schema của bên ngoài (manifest của Host) không mang dấu và chỉ có tên trong danh mục. Hợp đồng workflow là nguồn của danh mục Skill, cờ tự kích hoạt và Task hint mặc định của từng Skill. Bảng từ khoá Việt/Anh, quy tắc chuẩn hoá dấu và chỉ mục Rule gọn thuộc dữ liệu của `rules`; mọi nơi so khớp Task hint gọi một hàm của `rules`. Phiên bản khai ở một hằng trong `kernel`; mọi nơi khác do generator đóng dấu. Verify gói nằm trong `release`.

### AD-16 — Projection và Host

- **Binds:** FR-28…FR-32, FR-35
- **Prevents:** mỗi Host adapter tự chọn thư mục; Skill lệch phiên bản sau `rollback`; hook được cài ngầm.
- **Rule:** `hosts` sở hữu bảng Host → file hướng dẫn và các thư mục Skill mà Host đó đọc. Nơi đặt Projection: Claude Code `.claude/skills`; Codex, Gemini CLI và Antigravity `.agents/skills`; Copilot `.github/skills`; Cursor không có thư mục riêng và đọc hai thư mục đầu. Copilot và Cursor được thêm ở R4 (FR-35). Không tạo `.gemini/skills`. Tập thư mục được tạo là tập nhỏ nhất phủ mọi Host đã chọn; trùng không tránh được thì kế hoạch nêu rõ và `doctor` báo `DUPLICATE_SKILL_SOURCE`. Hàm của `hosts` là hàm thuần nhận cây dữ liệu Runtime đích và danh sách Host, trả nội dung Projection và phần thân Managed block; nó không tự lấy Skill từ Bản cài CLI. Managed block không chứa đường dẫn tuyệt đối. File hướng dẫn đã nạp file hướng dẫn khác bằng dòng import (ví dụ `CLAUDE.md` có dòng `@AGENTS.md`) thì không nhận Managed block riêng; Host đọc nhiều file hướng dẫn mà không tránh được trùng thì kế hoạch nêu rõ và `doctor` cảnh báo, như với thư mục Skill. Framework không ghi hook vào Consumer repo: hook và trình khởi chạy chỉ đi kèm Host adapter cài ở cấp người dùng; lệnh bật hook chỉ in đoạn cấu hình để người dùng tự thêm.

### AD-17 — MCP là vận chuyển mỏng

- **Binds:** FR-13, FR-14, FR-15
- **Prevents:** MCP có hành vi khác CLI; kiểm tham số bằng tay; phá client đang dùng bản giao thức cũ.
- **Rule:** Mỗi tool MCP gọi một hàm dịch vụ của miền; tool có lệnh CLI tương ứng thì gọi đúng hàm mà lệnh đó gọi, và phép kiểm khớp CLI ↔ MCP chỉ áp cho các cặp có cả hai, qua ánh xạ tên suy từ kiểu yêu cầu. Giới hạn độ dài dòng là tham số lúc khởi động server với mặc định là hằng của `mcp`, vì nó được áp trước khi biết project. Lớp stdio tự viết được giữ. Server phục vụ theo một bảng phiên bản: `2026-07-28` (không trạng thái, có `server/discover`), và qua bắt tay `initialize`: `2025-11-25`, `2024-11-05`. Tham số được kiểm bằng `jsonschema` theo chính schema đã công bố; sai schema → kết quả tool có `isError` kèm Reason code; tool không tồn tại hoặc khung message sai → lỗi giao thức. Mọi tool mang `readOnlyHint`. Tên tool giữ dạng `uxui_*`. Server phân giải dữ liệu và mức tin cậy ở mỗi lời gọi, và không ghi gì vào project.

### AD-18 — Build phát hành từ git

- **Binds:** FR-16, FR-18, FR-20
- **Prevents:** đóng gói cây làm việc; checksum khác nhau giữa hệ điều hành.
- **Rule:** Nội dung Release artifact và wheel phát hành lấy từ git tại commit đang build. Tham số ZIP cố định trên mọi hệ điều hành; repo ép LF qua thuộc tính git. Dependency lúc chạy khoá bằng lockfile có hash; dependency lúc build ghim bằng file ràng buộc có hash. SBOM sinh từ lockfile đã xuất, ở dạng xác định (không số sê-ri ngẫu nhiên, không thời điểm, thành phần sắp xếp), bằng công cụ ghim hash chạy ở bước build của CI; `uxui release build` không khởi chạy công cụ ngoài. Kiểm lỗ hổng dependency cần mạng nên chạy ở workflow riêng, ngoài bộ test chặn mạng. Hash nằm ở lockfile. Fixture bản phát hành trong test dựng bằng chính đường này. Action của CI ghim theo SHA của tag phát hành cụ thể.
- **CI Consumer repo.** Story 1.9b dùng `gh release download`. Phiên bản và SHA-256 nằm ở phía Consumer, điền sau khi dựng wheel. Không nhúng hash của chính wheel vào payload dùng để dựng nó. R3 bổ sung lockfile theo Story 10.1.

### AD-19 — Kiến trúc kiểm thử

- **Binds:** FR-39, FR-40
- **Prevents:** test hồi quy không truy được về phát hiện; test dùng CLI lạ trên máy.
- **Rule:** `tests/` phản chiếu package theo miền. Sổ hồi quy audit là một file JSON trong `tests/`, ánh xạ ID phát hiện → tên test hoặc bản phát hành sẽ đóng; test hồi quy mang ID phát hiện trong tên; một test kiểm sổ khớp bộ test. Tập phát hiện critical và high của PRD §7.2 là tập tối thiểu bắt buộc có trong sổ; sổ nhận thêm phát hiện mức khác. Mỗi mục khai cách chứng minh: `baseline-cli` (test chỉ gọi CLI bằng lệnh và cờ có ở alpha.1, phải fail khi chạy trên `a1e18fb`) hoặc `post-fix-only` kèm lý do (test cần tiêm lỗi nội bộ hoặc cờ chỉ có sau khi sửa); job chứng minh trên `a1e18fb` chỉ chạy nhóm đầu. Test gọi CLI qua trình thông dịch đang chạy, không qua PATH.
- **Cổng SM-1.** Đối chiếu ID và mốc gốc trong PRD §7.2 với sổ. Kiểm cộng dồn khi chốt từng bản, kể cả R3 không có ID mới. Mục chưa tới hạn được mở. Tới R4 kiểm mọi critical/high. Job chứng minh phải xác nhận đúng commit và nguồn module trước khi xét assertion.

### AD-20 — Digest và Lock

- **Binds:** FR-4, FR-7, FR-10, FR-16
- **Prevents:** phát hành, vòng đời và verify tính ba digest khác nhau cho cùng một Runtime.
- **Rule:** `frameworkdata` sở hữu schema Lock (có trường phiên bản), hàm tính digest Runtime và hàm kiểm cây Runtime; `release`, `lifecycle` và kiểm tin cậy đều gọi đúng các hàm này. Digest Runtime là SHA-256 của Artifact manifest dạng chuẩn, chỉ gồm phiên bản và bảng đường dẫn → hash; không phụ thuộc thời gian hay commit. Kiểm cây không có danh sách bỏ qua: mọi file trong thư mục Runtime phải có trong Artifact manifest. `init` từ payload và `install` từ ZIP cùng phiên bản tạo ra Runtime giống nhau từng byte. Runtime mang phiên bản định dạng dữ liệu; Bản cài CLI khai khoảng hỗ trợ và từ chối Runtime ngoài khoảng. Bản cài CLI phải có phiên bản ≥ Runtime.

### AD-21 — Người đọc đồng thời

- **Binds:** FR-3, FR-10, FR-14, NFR-3
- **Prevents:** verify hoặc MCP đọc Runtime nửa cũ nửa mới trong lúc `update`; cache bị ghi bẩn.
- **Rule:** Lệnh chỉ đọc nạp Lock và dữ liệu Runtime cần dùng vào bộ nhớ một lần, kiểm digest trên chính các byte đã nạp, rồi đọc lại Lock; Lock đổi thì thử lại một lần, sau đó trả `NOT_RUN`. Có Journal đang mở → `frameworkdata.open_runtime` từ chối, và lệnh chỉ đọc cần dữ liệu Runtime dừng với `INCOMPLETE_TRANSACTION` (mã đã có từ alpha.1), exit 4: verify mang trạng thái `BLOCKED`; `context` và tool MCP tương ứng mang `status` theo AD-5 cho lệnh không phải verify. `frameworkdata` chỉ kiểm sự tồn tại của file Journal đang mở ở vị trí cố định, không đọc nội dung: file này chỉ tồn tại khi Giao dịch chưa cam kết, và bước cam kết cuối cùng gỡ nó. `lifecycle` không gọi `open_runtime` trong đường ống ghi. `status` và `doctor` không bị chặn: chúng báo Journal dở qua trường và finding như ở alpha.1. Cache của verify nằm trong thư mục tạm riêng của người dùng, tạo với quyền 0700 trên POSIX hoặc ACL riêng tương đương trên Windows, không nằm trong Consumer repo; thư mục sai chủ hoặc có quyền rộng hơn thì bỏ qua cache; cache chỉ lưu kết quả phân tích cục bộ trước khi giải nghĩa theo app. Khoá gồm phiên bản CLI và schema facts, Pin hoặc digest payload, digest cấu hình hiệu lực, adapter và grammar, đường dẫn tương đối và digest byte đầu vào đúng Scope. Mỗi lượt phải giải nghĩa lại theo các file phụ thuộc, kể cả preset Tailwind, token và import. Không tái dùng Issue đã lọc hoặc trạng thái lượt. Ghi cache nguyên tử, bỏ qua nếu không xác nhận được quyền riêng tư.

### AD-22 — Hợp đồng file lưu trên đĩa

- **Binds:** FR-5, FR-8, FR-51, FR-52, FR-39
- **Prevents:** hai epic cùng đọc ghi một file theo hai schema.
- **Rule:** Mỗi file dưới đây có trường phiên bản schema, một JSON Schema và đúng một package sở hữu; package khác chỉ đọc ghi qua hàm của package sở hữu.

| File | Sở hữu |
| --- | --- |
| Lock (gồm danh sách đầu ra tuỳ chọn của `tokens export` từ 6.8), Artifact manifest, Trust catalog | `frameworkdata` |
| Ownership manifest, Journal (schema và nội dung), mô tả Backup slot | `lifecycle` |
| Vị trí file Journal đang mở (chỉ kiểm tồn tại) | `frameworkdata` |
| `design.config.json` | `config` |
| Token bridge | `tokens` |
| Baseline, sổ ngoại lệ | `verify` |
| Hợp đồng workflow | `hosts` |
| Chỉ mục Rule, bảng từ khoá | `rules` |
| Schema Envelope | `kernel` |

### AD-23 — Hàm dịch vụ dùng chung

- **Binds:** FR-12, FR-13, FR-14, FR-27
- **Prevents:** CLI và MCP có tham số, mặc định và phân trang khác nhau.
- **Rule:** Mỗi barrel miền xuất hàm dịch vụ nhận một đối tượng yêu cầu có kiểu và trả phần kết quả của Envelope. Giá trị mặc định khai trên kiểu yêu cầu. Tham số CLI và schema đầu vào của tool MCP đều suy từ kiểu yêu cầu đó. Phân trang là trường của yêu cầu và do hàm dịch vụ thực hiện; CLI và MCP dùng cùng định dạng con trỏ.

### AD-24 — Hiệu năng và quan sát

- **Binds:** NFR-1, NFR-2
- **Prevents:** engine đơn luồng vượt ngân sách trên Chuẩn đích; mỗi miền tự ghi log theo cách riêng.
- **Rule:** Engine verify chạy adapter trong nhiều tiến trình; số tiến trình đọc từ cấu hình, mặc định bằng số nhân. Parser khởi tạo một lần mỗi tiến trình. Ngân sách NFR-1 được đo bằng một benchmark trong repo. Chẩn đoán chỉ ra stderr, bật chi tiết bằng một cờ chung; không ghi file log.
- **Đo SM-2.** Báo số đường dẫn File UI toàn project trước khi thu hẹp bằng cấu hình và số đường dẫn trong đó có adapter thực chạy. Mỗi file đếm một lần. Công thức và trường hợp mẫu số rỗng theo FR-22. Số file chỉ quét literal được báo riêng.

### AD-25 — Chuyển tiếp từ alpha.1

- **Binds:** NFR-5, FR-10, FR-38, FR-31
- **Prevents:** hai epic cùng chuyển trạng thái cũ theo hai cách; gãy Bộ hồi quy âm khi dời mã verify.
- **Rule:** Chuyển trạng thái alpha.1 trên đĩa (Lock, Ownership manifest, Runtime còn chứa script, `.gemini/skills` còn khớp hash) là một bước của planner trong `lifecycle`, đi qua đường ống AD-6; không lệnh chỉ đọc nào sửa định dạng cũ. Chuyển cấu hình là hàm thuần trong `config`. Trong R1, các file `tools/verify.py`, `tools/lint_consumer.py`, `tools/build_tokens.py` trở thành vỏ mỏng gọi package cho tới khi Bộ hồi quy âm gọi thẳng package; các vỏ này không nằm trong Runtime. Story nào đổi một hành vi mà Bộ hồi quy âm đang khẳng định thì sửa case tương ứng trong chính story đó; bộ này là cổng PR nên không được đỏ giữa hai story. Mẫu CI cho Consumer repo chuyển sang gọi `uxui verify`.

## Consistency Conventions

| Concern | Convention |
| --- | --- |
| Tên | Package và module `snake_case`; Reason code `UPPER_SNAKE`, thêm tiền tố miền khi trùng chữ; Check ID `kebab-case`; Rule ID giữ dạng hiện có; lệnh và cờ CLI `kebab-case`; tool MCP `uxui_*` |
| Kích thước | File mã ≤ 300 dòng (301–360 chỉ khi có lý do được track theo FR-40); mỗi package miền có `__init__.py` làm barrel và một `CLAUDE.md` ≤ 150 dòng |
| File lưu trên đĩa | JSON UTF-8, LF, khoá sắp xếp, thụt 2, có dòng trống cuối; đường dẫn POSIX tương đối so với gốc project; băm SHA-256 dạng hex thường; ngày nghiệp vụ do người dùng khai dạng `YYYY-MM-DD` |
| Issue | `ruleId`, `checkId`, `file`, `line`, `column`, `message`, `fingerprint`, `appScope` (cho phép `null` với Issue chung theo AD-13); Issue của `raw-literal-sweep` thêm `matchRule` (`css`, `a`, `b`, `c`, `d`) |
| Lỗi | Ném lớp con `UxuiError` kèm Reason code; không `except` rỗng; không nuốt lỗi |
| Hằng số | Giá trị người dùng chỉnh được nằm trong cấu hình với mặc định ở module mặc định của `config`; giá trị cố định là hằng có tên và chú thích lý do trong miền |
| Ngôn ngữ | Thông báo CLI, Reason code, nội dung cho agent: tiếng Anh. Tài liệu và rulebook: tiếng Việt |
| Tiến trình con | Chỉ khởi chạy từ `kernel`; danh sách tham số, không qua shell; thời gian chờ đọc từ cấu hình |

## Stack

| Name | Version |
| --- | --- |
| Python | ≥ 3.11 (CI: 3.11, 3.13) |
| git (trên máy người dùng) | ≥ 2.30 |
| setuptools | ≥ 84.1, ghim chính xác kèm hash trong file ràng buộc build |
| tinycss2 | 1.5.1 |
| jsonschema | 4.26.0 |
| markdown-it-py | 4.2.0 |
| defusedxml | 0.7.1 |
| pyyaml | 6.0.2 |
| tree-sitter | 0.27.0 |
| tree-sitter-typescript | 0.23.2 |
| pytest | ≥ 9.0.3 |
| playwright (chỉ bộ trình duyệt) | 1.57.0 |
| uv (lockfile, export kèm hash) | 0.13.14 |
| cyclonedx-py | 9.0.2, xuất CycloneDX 1.6 |
| Giao thức MCP | 2026-07-28, 2025-11-25, 2024-11-05 |
| SARIF | 2.1.0 |
| DTCG Design Tokens | 2025.10 |
| Tailwind được hỗ trợ đọc | 3.4.x và 4.x |
| actions/checkout | v7.0.1, ghim theo SHA |
| actions/setup-python | v7.1.0, ghim theo SHA |

Nền tảng được hỗ trợ: Linux glibc x86_64 và aarch64, macOS arm64 và x86_64, Windows x86_64. Linux musl aarch64 nằm ngoài ma trận vì không có wheel parser.

## Structural Seed

```text
uxui_cli/
  kernel/         # phiên bản, Envelope, trạng thái, Reason code, lỗi, đường dẫn an toàn, tìm gốc repo, ghi nguyên tử, git, trích ID HTML
  frameworkdata/  # cổng dữ liệu, open_runtime, tin cậy, Lock, digest, Trust catalog
  config/         # schema cấu hình, mặc định, App scope, paths, chuyển đổi cấu hình
  tokens/         # mô hình token, phân giải giá trị, contrast, Token bridge, xuất Tailwind/TS
  rules/          # chỉ mục Rule, bảng từ khoá, so khớp Task hint
  verify/         # engine, scope, facts, adapters/, checks/, Baseline, ngoại lệ, SARIF
  lifecycle/      # khoá, Journal, artifact, ảnh chụp, planner, cam kết, backup, sở hữu, inspect, commands/
  hosts/          # Hợp đồng workflow, bảng Host, Projection, thân Managed block
  context/        # nhận diện stack, ngữ cảnh cho agent, status, doctor
  release/        # generator payload, build từ git, đóng dấu, SBOM, Verify gói
  mcp/            # stdio, bảng phiên bản, tools, resources
  cli/            # tham số, định tuyến, in Envelope; gốc lắp ráp, khởi chạy `mcp` qua barrel
  _data/          # do generator dựng, không track
tools/            # generator lúc build
tests/<miền>/     # phản chiếu package; sổ hồi quy audit
```

Trong Consumer repo:

```text
design.config.json        # seeded, của người dùng
vendor/rulebook/          # Runtime: chỉ dữ liệu
.uxui/lock.json           # Lock
.uxui/managed-files.json  # Ownership manifest
.uxui/transactions/       # khoá, Journal, Backup slot
.claude/skills/ .agents/skills/ .github/skills/   # Projection theo Host đã chọn
```

```mermaid
flowchart LR
  S[Ảnh chụp chỉ đọc] --> P[Kế hoạch thuần]
  P -->|dry-run| O[Envelope kế hoạch]
  P --> L[Lấy khoá]
  L --> Z[Phục hồi Journal dở]
  Z --> R{Chụp lại khớp?}
  R -->|vừa phục hồi| P2[Lập lại kế hoạch]
  P2 --> J
  R -->|không| X[STALE_PLAN]
  R -->|có| J[Journal]
  J --> C[Cam kết file]
  C --> V{Hậu điều kiện}
  V -->|sai| U[Lùi về preimage, exit 5]
  V -->|đúng| K[Ghi Lock]
  K --> B[Chốt Backup slot]
```

```mermaid
flowchart LR
  G[Scope] --> F[Engine chọn file, gán App scope]
  F --> A[Source adapter]
  A --> K[Facts]
  K --> H[Check]
  D[open_runtime: Rule, token, mức tin cậy] --> H
  K --> TK[tokens: phân giải giá trị + Token bridge]
  TK --> H
  H --> I[Issue + dấu vân tay]
  I --> EX[Lọc ngoại lệ]
  EX --> BL[Lọc Baseline]
  BL --> E[Engine gộp trạng thái]
  E --> N[Envelope, SARIF]
```

```mermaid
flowchart TD
  repo[Repo Framework private] -->|CI: generator, test, build từ git| rel[GitHub release: wheel + ZIP + SBOM + checksum]
  rel -->|uv tool install hoặc pipx từ asset| cliinst[Bản cài CLI trên máy dev]
  cliinst -->|init, update| consumer[Consumer repo: Runtime + Lock + Projection]
  cliinst -->|verify, context, MCP stdio| consumer
```

Không có dịch vụ chạy thường trực. Ba môi trường: checkout phát triển (cài editable, `_data` do generator dựng), Bản cài CLI từ wheel, Consumer repo. CI chạy ma trận Linux, macOS, Windows × Python 3.11 và 3.13.

## Capability → Architecture Map

| Capability / Area | Lives in | Governed by |
| --- | --- | --- |
| Vòng đời ghi file (FR-1…FR-9) | `lifecycle`, `kernel` | AD-5, AD-6, AD-7, AD-8, AD-20, AD-22, AD-25 |
| Verify đáng tin (FR-10…FR-12) | `verify`, `frameworkdata` | AD-2, AD-4, AD-5, AD-13, AD-20, AD-21 |
| MCP (FR-13…FR-15) | `mcp` | AD-1, AD-17, AD-23 |
| Phát hành, đóng gói (FR-16…FR-20) | `release`, `frameworkdata`, CI | AD-3, AD-15, AD-18, AD-20 |
| Source adapter, Tailwind (FR-21…FR-23) | `verify`, `tokens` | AD-10, AD-11, AD-14, AD-24 |
| Nhận diện stack (FR-24) | `context` | AD-9 |
| Ngoại lệ, Baseline (FR-25, FR-52) | `verify` | AD-6, AD-10, AD-12, AD-22 |
| Token bridge, contrast (FR-51, FR-57) | `tokens`, `verify` | AD-14, AD-22 |
| App scope, Luật dự án, vị trí cài (FR-53…FR-55) | `config`, `context`, `lifecycle` | AD-8, AD-9 |
| Ngữ cảnh Rule (FR-26, FR-27) | `rules`, `context` | AD-15, AD-23 |
| Skill, Host adapter (FR-28…FR-35, FR-56) | `hosts`, `tools/` | AD-15, AD-16 |
| Đo kích hoạt Skill (FR-36) | `tests/`, công cụ ngoài package | nội dung, không AD |
| Bằng chứng (FR-37…FR-40, FR-58) | `tools/`, `tests/`, CI | AD-15, AD-19 |
| Sổ audit (FR-41) | tài liệu | nội dung, không AD |
| Nội dung và token (FR-42…FR-50) | `tokens`, `rules`, nguồn ở gốc repo | AD-14, AD-15 |

## Deferred

- **Dùng SDK MCP chính thức:** hoãn. Bản 2.3.0 kéo theo 28 gói; xem lại khi cần vận chuyển ngoài stdio.
- **Source adapter cho SCSS, Vue, Svelte, CSS-in-JS:** ngoài phạm vi PRD; hợp đồng AD-10 đủ để thêm sau.
- **Ký và attestation bản phát hành:** hoãn tới khi repo công khai hoặc lên gói có hỗ trợ.

- **Tra bản phát hành qua mạng (`check-update`):** giữ hành vi alpha.1.
- **Danh mục Skill sau khi gộp (FR-34):** epic R4 quyết tên và nội dung; AD-15 và AD-16 đã cố định nguồn và nơi đặt.
- **Định dạng resolver DTCG (FR-48):** epic R4 quyết; AD-14 đã tách nó khỏi Token bridge.
- **Hỗ trợ Cursor (FR-35):** tài liệu Host này đang đổi nơi lưu trữ; epic R4 kiểm lại thư mục Skill trước khi thi công.
- **Trình tự tách `lifecycle.py`:** AD-6, AD-7 và AD-8 cố định hình dạng đích; thứ tự tách file để epic lifecycle quyết.
