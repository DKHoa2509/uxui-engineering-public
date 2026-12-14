# Review đối kháng — Architecture Spine uxui-engineering v4

- **Lăng kính:** dựng hai đơn vị một tầng dưới (epic theo PRD §4.1–§4.9), mỗi bên tuân từng AD theo đúng chữ, mà ghép lại vẫn vỡ.
- **Đầu vào đã đọc:** `ARCHITECTURE-SPINE.md` (trọn), `prd.md` (§3, §4, §5, §7, §10, §11), mã alpha.1 trong `uxui_cli/lifecycle.py`, `uxui_cli/ownership.py`, `uxui_cli/verifier.py`, `uxui_cli/context.py`, `uxui_cli/mcp_server.py`, `uxui_cli/release_builder.py`, `uxui_cli/constants.py`, `consumers/enterprise/design.config.json`.
- **Giả định thi công:** mỗi epic do một đội riêng làm, chỉ đọc spine và FR của mình, không trao đổi với nhau.
- **Không sửa spine.** Mỗi lỗ hổng kèm một câu Rule đề xuất, viết sẵn để chèn vào AD.

## Verdict

Spine cố định tốt hướng phụ thuộc, đường ống ghi và mô hình kết quả, nhưng để ngỏ **định dạng dữ liệu nằm giữa các package**: digest/Lock, payload Runtime, schema facts, đầu vào dấu vân tay, nguồn Projection và phân loại file do `init` tạo mà người dùng sửa. Đây đúng là chỗ hai đội tuân thủ đầy đủ vẫn ghép ra hệ thống không chạy: mọi repo bị `UNTRUSTED_RUNTIME`, PASS giả, hoặc `update` bị chặn vĩnh viễn. **Chưa nên chốt spine** trước khi đóng 8 lỗ hổng mức Nghiêm trọng (A1–A8).

Tổng: **23 lỗ hổng** (8 Nghiêm trọng, 7 Cao, 6 Trung bình, 2 Thấp) và 7 ứng viên bị bác vì AD hiện có đã đóng.

## Thang mức

- **Nghiêm trọng:** ghép xong thì hỏng hẳn một hành trình chính (UJ-1, UJ-2), cho PASS giả, hoặc phá Customer file.
- **Cao:** ghép xong thì sai ở một FR có hệ quả kiểm được, hoặc hai đội viết trùng một thẩm quyền.
- **Trung bình:** lệch hành vi giữa CLI và MCP, giữa các bề mặt, hoặc nợ sửa lớn về sau.
- **Thấp:** lệch hình thức, dễ sửa khi phát hiện.

---

## A. Nghiêm trọng

### A1 — Ba nơi tính «digest Artifact manifest», không ai sở hữu schema Lock

- **Cặp:** Epic Phát hành (FR-16, FR-17, `release`) × Epic Vòng đời (FR-4, FR-7, `lifecycle`) × Epic Verify đáng tin (FR-10, `frameworkdata`).
- **Bên Phát hành (đúng AD-18, AD-15):** ghi `MANIFEST.json` có `version`, `kind`, `commitSha`; «digest Artifact manifest» là SHA-256 của byte file `MANIFEST.json`, như alpha.1 (`release_builder.py` dòng 207, 213). Thêm digest này vào Trust catalog.
- **Bên Vòng đời (đúng AD-6, AD-7):** khi `install` từ ZIP, lưu Pin vào Lock dưới khoá `manifestSha256` (giữ định dạng alpha.1) và tự viết hàm kiểm cây Runtime trong `lifecycle/artifact`, như hàm `verify_installed_runtime_integrity` hiện có.
- **Bên Verify (đúng AD-4: «một hàm duy nhất trong `frameworkdata` trả mức tin cậy»):** `frameworkdata` không được import `lifecycle` (AD-1), nên tự đọc Lock theo schema mình đoán. Digest tính trên JSON chuẩn hoá của danh sách file, bỏ trường `version` và `kind` để «không phụ thuộc định dạng».
- **Hậu quả khi ghép:** Pin trong Lock, digest trong Trust catalog và digest do `frameworkdata` tính là ba con số khác nhau. Mọi Consumer repo nhận `BLOCKED UNTRUSTED_RUNTIME`, hoặc tệ hơn: một bên kiểm lỏng hơn bên kia (danh sách bỏ qua khác nhau), và `status` báo khớp trong khi verify báo không khớp (FR-7: «`status` báo Runtime không khớp Pin»).
- **AD-4 chỉ khoá nơi đặt hàm tin cậy, không khoá thuật toán băm, schema Lock hay người đọc Lock.**
- **Đề xuất (thêm AD-20 «Digest và Lock»):**
  > `frameworkdata` sở hữu ba thứ và mọi package khác chỉ gọi chúng: schema Lock (có `lockVersion`), hàm `runtime_digest(tree)` và hàm `verify_tree(tree, manifest)`. `runtime_digest` là SHA-256 của byte `MANIFEST.json` chuẩn (JSON theo quy ước file lưu trên đĩa, chỉ gồm `files` → `{path: sha256}` cùng `version`), không phụ thuộc thời gian hay `commitSha`. `release`, `lifecycle` và trust đều gọi đúng hàm này; một test chạy cả ba đường trên cùng một cây và so bằng nhau. `verify_tree` không có danh sách bỏ qua: mọi file trong cây, kể cả `__pycache__` hay `.DS_Store`, phải có trong manifest.

### A2 — Payload đi kèm CLI và ZIP consumer do hai generator sinh

- **Cặp:** Epic Phát hành × Epic Verify đáng tin (trust `local-dev`, `cli-bundled`) × Epic Vòng đời (`init` từ payload, `install` từ ZIP).
- **Bên Phát hành (đúng AD-18):** ZIP consumer dựng từ `git archive` tại commit, chạy trong `release`. AD-1 cấm package import `tools/`.
- **Bên Đóng gói wheel (đúng AD-3, AD-15):** `_data` «lắp lúc build wheel từ nguồn ở gốc repo» bằng một generator trong `tools/` gọi từ hook setuptools, đọc **cây làm việc** chứ không phải git. AD-15 cho mỗi sản phẩm đúng một generator, nên `_data` và ZIP là hai sản phẩm với hai generator, hoàn toàn hợp lệ.
- **Hậu quả khi ghép:**
  - `local-dev` («bằng digest payload đi kèm») không bao giờ khớp Runtime cài từ ZIP cùng commit nếu hai generator khác nhau chỉ một byte (dòng đánh dấu, thứ tự file, LF).
  - Repo `init` bằng payload của CLI alpha.2 sẽ thành `UNTRUSTED_RUNTIME` ngay khi người dùng nâng CLI lên alpha.3, nếu quy trình phát hành chỉ thêm digest ZIP vào Trust catalog còn digest payload lại khác.
  - Nếu Trust catalog nằm trong `_data`, digest payload phụ thuộc chính catalog, tạo vòng tròn: bản N không chứa được digest của chính N.
- **Đề xuất (bổ sung AD-15 và AD-4):**
  > Payload Runtime có đúng một generator, nằm trong package `release` (ví dụ `release.build_runtime_tree(source_tree)`). Cả ZIP consumer lẫn `_data/runtime` đều do hàm này sinh từ cùng một cây `git archive`. Wheel phải build từ cây đó, không từ cây làm việc. Một test CI giải nén ZIP và so `runtime_digest` với `_data/runtime`: phải bằng nhau. Trust catalog nằm ngoài ranh giới digest của Runtime và không thuộc payload. `init` từ payload và `install` từ ZIP cùng phiên bản phải tạo ra Runtime giống nhau từng byte.

### A3 — File do `init` tạo nhưng người dùng phải sửa: không có lớp sở hữu nào đúng

- **Cặp:** Epic Vòng đời (FR-1, FR-2, FR-8) × Epic App scope/vị trí cài (FR-53, FR-55) × Epic Token bridge (FR-51) × Epic Baseline (FR-52) × Epic Cấu hình (AD-9).
- **Bên Vòng đời (đúng AD-8):** mọi thứ `init` tạo đều vào Ownership manifest kèm hash, gồm `design.config.json`, file Token bridge, Baseline, sổ ngoại lệ, ngân sách hiệu năng, ma trận hỗ trợ và `.uxui/project-context.md`. Ownership manifest là thẩm quyền duy nhất.
- **Bên Token bridge/Baseline/App scope:** FR yêu cầu người dùng khai Token bridge, ghi Baseline, sửa `scopes`. Mỗi lần sửa như vậy biến file thành Modified managed file.
- **Hậu quả khi ghép:**
  - `update`, `rollback` và `init` chạy lại đều dừng `MODIFIED_MANAGED_FILE` (FR-2) trên **mọi** repo đã cấu hình. UJ-1 gãy ngay ở bước «vài tuần sau Minh `update`».
  - Đội nào đi đường ngược lại (không đưa vào manifest) thì `uninstall` không dọn được (FR-8), còn `init` chạy lại gặp `UNMANAGED_COLLISION` (FR-1).
  - Alpha.1 hiện vá riêng cho `design.config.json` bằng `_customer_fields` (`lifecycle.py` dòng 860) và vẫn **ghi đè cả file cấu hình** khi `rollback`. Lệnh ghi còn tự ghi `rulebookVersion` và `packageManifestSha256` vào cấu hình, trái tinh thần AD-9: «Lock chỉ ghi cái đã cài».
- **Đề xuất (siết AD-8):**
  > `classify` có lớp thứ tư `seeded`: file do Framework tạo một lần và từ đó thuộc người dùng, gồm cấu hình, Token bridge, Baseline, sổ ngoại lệ, ngân sách, ma trận hỗ trợ. Ownership manifest ghi đường dẫn file `seeded` mà không ghi hash. Lệnh ghi không bao giờ sửa, thay hay xoá file `seeded`; `uninstall` chỉ liệt kê chúng; `init` chạy lại bỏ qua file đã tồn tại. Lệnh ghi không ghi trường nào vào `design.config.json`: phiên bản, Pin và đường dẫn Runtime chỉ nằm trong Lock. Trường cũ `rulebookVersion`, `packageManifestSha256` và `packagePath` được đọc lần cuối khi migration rồi bị bỏ qua.

### A4 — Schema `facts` không cố định: Check và adapter nói hai ngôn ngữ, ra PASS giả

- **Cặp:** Epic Source adapter JSX/TSX (FR-22, FR-23) × Epic Check/Verify (FR-21, FR-25, FR-45) × Epic Source adapter CSS.
- **Bên TSX (đúng AD-10: «trả facts chuẩn hoá: khai báo style, token class, phần tử…»):** phát `{"kind": "token_class", "value": "bg-[#123456]"}`, tức class thô kèm vị trí. Đội này hiểu việc giải nghĩa class Tailwind là việc của Check.
- **Bên Check (đúng AD-10: «Check nhận facts»):** Check «màu thô» được viết cho CSS, đọc `{"kind": "declaration", "property": "background-color", "value": "#123456"}`. Check khai loại facts nó cần là `declaration`.
- **Bên CSS:** gọi loại facts là `style_decl`, với `prop` và `val`.
- **Hậu quả khi ghép:** Check không nhận loại facts nào từ TSX, nên báo 0 Issue trên mọi file `.tsx` và cho **PASS giả**, đúng điều R1 cấm. Không có lỗi nào nổ ra, vì Check «không cần» loại facts mà adapter không phát.
  - Còn mơ hồ chuyện `.ts` có `cn()`: ai chọn file `.ts` nào được quét, và chúng có đi vào danh sách File UI theo App scope hay không (FR-22 nói không tính vào mẫu số). Đội engine lọc `.ts` khỏi danh sách, đội TSX chờ nhận chúng.
- **Đề xuất (siết AD-10):**
  > `verify` sở hữu một module schema facts có phiên bản, liệt kê đủ các loại facts (`declaration`, `class_token`, `element`, `at_rule`, `custom_property`) với trường cố định. `class_token` mang cả chuỗi gốc lẫn khai báo đã giải nghĩa (`property`, `value`, `arbitrary: bool`, `opacity`). Việc giải nghĩa class Tailwind sang khai báo là của adapter, không phải của Check. Engine từ chối Check khai loại facts không có trong schema. Mỗi adapter có golden test xuất facts cho cùng một bộ case mẫu. Engine là nơi duy nhất chọn file: File UI theo App scope, cộng file `.ts`/`.js` trong `sourceRoots` có gọi hàm gộp class đã khai, đánh dấu `countsTowardCoverage: false`.

### A5 — Nguồn Projection: Skill của bản CLI hay của Runtime đích

- **Cặp:** Epic Skill/Host (FR-28…FR-33, `hosts`) × Epic Vòng đời (`rollback`, `update --version`, `install` từ ZIP).
- **Bên Host (đúng AD-1: `hosts → rules → frameworkdata`):** `hosts.project(hosts_list)` đọc danh mục Skill qua `frameworkdata`, tức payload của Bản cài CLI đang chạy.
- **Bên Vòng đời (đúng AD-6):** `rollback` về alpha.2 thay Runtime bằng slot alpha.2, rồi gọi `hosts.project(...)` để tính Projection.
- **Hậu quả khi ghép:** Runtime ở alpha.2 nhưng Skill và Managed block ở alpha.3 (bản CLI). Skill nhắc tới lệnh, đường dẫn hoặc Task hint không có trong Runtime (FR-33 vỡ). Lần `update` sau, Projection lệch so với Ownership manifest. Alpha.1 hiện chiếu từ thư mục `vendor_rulebook` của slot (`lifecycle.py` dòng 872), tức là đúng, nhưng spine không giữ hành vi này.
  - Song song: marker Managed block được phân tích ở cả `hosts` (sinh Managed block) lẫn `lifecycle/ownership` (gộp, phát hiện `AMBIGUOUS_MANAGED_BLOCK`), dẫn tới hai bộ phân tích marker.
- **Đề xuất (siết AD-16):**
  > Hàm của `hosts` là hàm thuần nhận một cây dữ liệu Runtime (đối tượng do `frameworkdata` mở từ payload, ZIP hoặc Backup slot) và danh sách Host, rồi trả trạng thái mong muốn: `{path: bytes}` cho Projection và `{file: body}` cho Managed block. `hosts` không tự gọi `frameworkdata` để lấy dữ liệu Skill trong một Lệnh ghi. Việc phân tích và gộp marker chỉ nằm trong `lifecycle`; `hosts` chỉ sinh phần thân.

### A6 — Đầu vào dấu vân tay chưa đủ chặt: Baseline vỡ giữa máy và CI

- **Cặp:** Epic Baseline (FR-52) × Epic Source adapter TSX × Epic Token bridge/contrast (FR-57) × Epic App scope (FR-53) × Epic SARIF (FR-12).
- **AD-12 ghi «đường dẫn POSIX tương đối» và «đoạn mã đã chuẩn hoá khoảng trắng», nhưng không nói:**
  1. **Tương đối so với đâu.** FR-11 cho project là thư mục con của git repo. Đội Scope dùng gốc git, đội Baseline dùng gốc project, đội SARIF dùng `--project`. Kết quả là ba bộ dấu vân tay.
  2. **Chuẩn hoá Unicode.** Tên file tiếng Việt trên macOS là NFD, trên Linux CI là NFC. Baseline ghi trên máy Minh không khớp gì trên CI, nên mọi Issue cũ trở thành «mới» và cho FAIL.
  3. **Đoạn mã là gì.** Đội TSX lấy cả thuộc tính `className="…"`, đội CSS lấy một khai báo. Thêm một class vô hại, hoặc `prettier-plugin-tailwindcss` sắp lại thứ tự class, đều đổi dấu vân tay của mọi Issue trong thuộc tính đó, nên Baseline vỡ dù không thêm vi phạm.
  4. **Issue không có đoạn mã.** Check contrast của FR-57 kiểm cặp vai trò theo App scope và theme. Không có `file`, `line` hay đoạn mã, nên mỗi đội tự chế: dùng file Token bridge, dùng `design.config.json`, hoặc để chuỗi rỗng.
  5. **`appScope` không nằm trong công thức.** Cùng cặp contrast trên 9 App scope cho cùng Rule ID, Check ID, đường dẫn và đoạn mã. «Số thứ tự đoạn trùng» khi đó phụ thuộc thứ tự lặp App scope, nên đổi thứ tự `scopes` trong cấu hình là đảo Baseline.
- **Đề xuất (siết AD-12):**
  > Đường dẫn trong dấu vân tay là đường dẫn tương đối so với gốc project (thư mục chứa `.uxui/` hoặc file cấu hình), dạng POSIX, chuẩn hoá NFC. Đoạn mã là trường `snippet` mà adapter điền cho từng fact: một class token, một khai báo `property:value`, hoặc thẻ phần tử kèm tên thuộc tính đã sắp xếp. Check không tự dựng đoạn mã. Issue không gắn với vị trí nguồn (contrast trên token) có `file` là file khai giá trị của vai trò chữ sau khi phân giải, `line` là dòng khai báo đó, và `snippet` là `appScope|theme|roleFg|roleBg`. `appScope` luôn là một thành phần của dấu vân tay. SARIF đặt `originalUriBaseIds` là gốc project.

### A7 — Vị trí Runtime và trạng thái trong Consumer repo không cố định; `paths.home` di dời được cả Journal

- **Cặp:** Epic Vòng đời × Epic App scope/vị trí cài (FR-55, `paths`) × Epic Verify (đọc Runtime) × Epic Migration.
- **Spine không ghi Runtime nằm ở đâu trong Consumer repo.** Alpha.1 dùng `vendor/rulebook`, còn Structural seed chỉ nói `.uxui/`. AD-3 nói «chỉ `frameworkdata` biết dữ liệu Framework nằm ở đâu», nhưng không rõ Runtime trong Consumer repo có phải «dữ liệu Framework» hay không.
- **Bên Vòng đời:** chuyển Runtime vào `.uxui/runtime/` (đúng AD-8: «trạng thái chỉ dưới `.uxui/` và home»).
- **Bên Verify/`context`/MCP:** tiếp tục dò `vendor/rulebook`, như alpha.1 làm trong `context.py` dòng 125 và `mcp_server.py` dòng 223. Lock có mà Runtime thiếu, nên bên này rơi về payload CLI hoặc trả `BLOCKED`.
- **Bên App scope (đúng AD-8: «thư mục home do cấu hình chỉ định»):** cho `paths.home` di dời cả Lock, Journal và Backup. Người dùng đổi `paths.home` rồi chạy `update`. Planner tìm Journal dở ở home mới, trong khi Journal thật ở home cũ, nên Giao dịch dở không bao giờ được phục hồi (FR-5 vỡ). Bootstrapping cũng vòng tròn: cần đọc cấu hình mới biết home, nhưng cấu hình có thể nằm trong home.
- **Đề xuất (siết AD-8, AD-3):**
  > Runtime nằm ở `.uxui/runtime/`, còn Lock, Journal, khoá, Ownership manifest và Backup nằm dưới `.uxui/`. Các đường dẫn này cố định, không cấu hình được, và hằng của chúng khai trong `frameworkdata`, nơi duy nhất mọi package hỏi vị trí Runtime của một project. `paths` chỉ di dời file `seeded` (A3). `design.config.json` luôn ở gốc project, trừ khi truyền `--config` cho lệnh chỉ đọc. Mọi đường dẫn trong `paths` được phân giải tương đối so với gốc project, không so với vị trí file cấu hình.

### A8 — Hàm exit của AD-5 không biểu diễn được `--release`; trạng thái theo file làm cả lượt thành `NOT_RUN`

- **Cặp:** Epic Verify (engine, FR-12, FR-21) × Epic Source adapter (AD-11) × Epic Baseline (FR-52) × Epic CLI.
- **AD-5 cố định «hàm duy nhất ánh xạ (trạng thái, Reason code) sang exit code».** Bảng PRD §3 lại ghi `PARTIAL` cho exit 0 thường và exit 3 khi có `--release`. Hàm hai tham số không biểu diễn được điều này, nên:
  - Đội CLI thêm `if release and status == PARTIAL: exit 3` trong `cli`, vi phạm AD-5 và bị MCP bỏ qua.
  - Đội engine đổi trạng thái thành `NOT_RUN` khi `--release`, làm sai bảng §3.
- **AD-11 ghi «các file đó nhận `NOT_RUN`… file CSS vẫn được kiểm».** Đội engine áp bảng gộp §3 (`NOT_RUN` > `PARTIAL`). Một máy thiếu wheel `tree-sitter` làm cả lượt kiểm trả `NOT_RUN` exit 3 trên mọi repo TSX, tức là tái diễn `E2E-01`. Đội adapter thì hiểu ý là «chỉ những file đó chưa kiểm», tức `PARTIAL`.
- **`reasonCode` ở đỉnh Envelope chỉ có một ô,** trong khi một lượt kiểm có thể vừa `ADAPTER_DEPENDENCY_MISSING`, vừa `TIMEOUT`, vừa có Baseline khác rỗng.
- **Đề xuất (siết AD-5, AD-11):**
  > Hàm exit của `kernel` có chữ ký `exit_code(status, reason_code, release: bool)` và là nơi duy nhất xử lý `--release`. Trạng thái thuộc ba cấp: file, Check, lượt kiểm. File hay Check chưa kiểm được thì tính vào «phạm vi chưa kiểm», và chỉ engine quy nó thành `PARTIAL` hay `NOT_RUN` cho cả lượt: `NOT_RUN` khi không còn File UI nào được kiểm, còn lại là `PARTIAL`. Envelope có `reasonCodes` (danh sách đầy đủ); `reasonCode` là mục đầu tiên sau khi sắp theo thứ tự trạng thái §3 rồi theo thứ tự khai trong enum.

---

## B. Cao

### B1 — Hook: AD-8 cấm điều AD-16 cho phép

- **Cặp:** Epic Hook/Host mới (FR-35) × Epic Vòng đời (planner, AD-8).
- **Bên Hook (đúng AD-16):** «hook chỉ đến qua Host adapter hoặc lệnh bật tường minh đi qua đường ống của AD-6», nên viết `uxui hooks enable`, ghi vào `.claude/settings.json` qua planner.
- **Bên Vòng đời (đúng AD-8):** «Framework không bao giờ sửa… hook, cấu hình MCP, cài đặt Host», nên planner từ chối mọi đường dẫn cài đặt Host và lệnh không bao giờ thành công.
- **Bỏ ngỏ thêm:**
  - Lệnh này thuộc package nào: `cli` chỉ được gọi `lifecycle`, mà `lifecycle` không biết cấu trúc hook của từng Host, vốn nằm trong `hosts`.
  - Script hook là file được Host thực thi. Nếu đặt trong Runtime thì trái AD-2 («Runtime không chứa file nào được thực thi»).
- **Đề xuất (chọn một, ghi vào AD-16):**
  > Hook chỉ đến qua Host adapter cài ở cấp người dùng (plugin). Lệnh bật tường minh không ghi file mà in đoạn cấu hình để người dùng tự dán. Script hook nằm trong Host adapter, không nằm trong Runtime, và chỉ gọi `uxui verify --scope changed`.

  Nếu muốn giữ lệnh ghi, phải viết nguyên văn một danh sách cho phép (đường dẫn và khoá JSON cụ thể) làm ngoại lệ có tên của AD-8, để `hosts` cung cấp và `lifecycle` cam kết.

### B2 — Lệnh ghi nằm ngoài danh sách Lệnh ghi và ngoài đồ thị phụ thuộc

- **Cặp:** Epic Baseline (ghi, tỉa) × Epic Token export (FR-23) × Epic Nhận diện stack (FR-24, `init` đề xuất App scope) × Epic Vòng đời (AD-6).
- PRD §3 chỉ coi sáu lệnh là Lệnh ghi. Ghi Baseline, xuất token (preset v3, `@theme` v4, module TS) và đề xuất App scope đều ghi vào Consumer repo nhưng không có trong danh sách.
- Theo đồ thị: `verify` không import `lifecycle`, còn `cli` không được gọi `tokens`. Lệnh xuất token vì vậy **không có đường import hợp lệ**. `init` (trong `lifecycle`) cần nhận diện stack (trong `context`), nhưng `lifecycle` không được import `context`.
- **Kết quả:** đội Baseline ghi bằng hàm ghi nguyên tử của `kernel`, không khoá, chạy song song với `update` (FR-3 vỡ). Đội `init` chép lại bộ nhận diện stack vào `lifecycle` hoặc `config`, tạo ra hai bộ nhận diện.
- **Đề xuất (siết AD-6, sửa đồ thị):**
  > Mọi lệnh ghi byte vào Consumer repo là Lệnh ghi và đi qua đường ống AD-6, kể cả ghi Baseline, xuất token và ghi đề xuất cấu hình. `cli` dựng đầu vào bằng cách gọi hàm thuần của `verify`, `context` hoặc `tokens`, rồi giao cho planner của `lifecycle` dưới dạng tập file mong muốn kèm lớp sở hữu. Thêm mũi tên `cli → tokens`. Nhận diện stack chỉ nằm trong `context`. `doctor` và `status` thuộc `cli`, chỉ ghép kết quả của các package, không chứa logic.

### B3 — Đọc trong lúc ghi: verify, `context` và MCP sống lâu so với `update`

- **Cặp:** Epic Verify/MCP (chỉ đọc) × Epic Vòng đời (cam kết, AD-6) × Epic Cache verify (AD-8, Deferred).
- **Ba kiểu vỡ khi chạy đồng thời:**
  - **Đọc kẹp giữa hai bước ghi.** Verify đọc Lock cũ rồi đọc cây Runtime đang bị hoán, nên trả `UNTRUSTED_RUNTIME` giả hoặc đọc lẫn hai bản. Có Journal dở (chưa `COMMITTED`): một đội trả `BLOCKED`, đội khác lờ đi.
  - **MCP giữ dữ liệu cũ.** Server MCP sống lâu nạp Rule và trust lúc khởi động. Sau khi `update`, nó tiếp tục phục vụ Rule cũ và mức tin cậy cũ.
  - **Cache ở thư mục tạm dùng chung.** Thư mục tạm của hệ thống được chia cho nhiều người dùng trên Linux. Tiến trình khác ghi kết quả giả vào cache thì verify đọc về PASS (ngộ độc cache). Hai tiến trình verify ghi cùng một khoá cache thì một trong hai đọc file dở.
- **Đề xuất (thêm AD-21 «Người đọc đồng thời»):**
  > Lệnh chỉ đọc nạp Lock và toàn bộ dữ liệu Runtime cần dùng vào bộ nhớ một lần, kiểm digest trên chính các byte đã nạp, rồi đọc lại Lock; Lock đổi thì thử lại một lần, sau đó trả `NOT_RUN` với `RUNTIME_CHANGED_DURING_READ`. Có Journal chưa `COMMITTED` thì trả `BLOCKED` với `TRANSACTION_IN_PROGRESS`. MCP phân giải trust và dữ liệu ở mỗi lời gọi, chỉ dùng lại bộ nhớ đệm khi Pin không đổi. Cache verify nằm trong thư mục riêng của người dùng (quyền 0700, chủ sở hữu là người chạy); thư mục có quyền rộng hơn thì bỏ qua cache. Khoá cache gồm phiên bản CLI, Pin, digest cấu hình và digest nội dung file. Ghi cache đi qua hàm ghi nguyên tử của `kernel`.

### B4 — Lệch phiên bản giữa Check của CLI và Rule của Runtime; `context` có áp trust không

- **Cặp:** Epic Verify (Check registry trong mã CLI) × Epic Nội dung R4 (Rule mới trong Runtime) × Epic Ngữ cảnh Rule (`context`).
- AD-4 cho phép CLI mới hơn Runtime. Khi đó CLI alpha.4 có Check khai Rule ID `VIZ-003`, còn Runtime alpha.3 chưa có Rule này.
  - Đội Check: chạy Check và gắn `ruleId` không tồn tại.
  - Đội Rule: ném `FRAMEWORK_DATA_MISSING` (AD-3).
- Token và cặp contrast lấy từ đâu cũng không rõ: Runtime đã Pin hay payload CLI. `tokens` chỉ được import `frameworkdata`, mà spine không nói `frameworkdata` mở dữ liệu nào.
- AD-4 chỉ bind FR-10, FR-4, FR-7, nên đội `context`/MCP có thể đọc Runtime **không qua trust**. Alpha.1 đã làm vậy khi `strict_pin=False`. Kết quả: agent nhận Rule đã bị hạ mức trong khi verify `BLOCKED`.
- **Đề xuất (siết AD-4, AD-10):**
  > Mọi lệnh đọc dữ liệu Framework (verify, `context`, MCP, `doctor`) lấy dữ liệu qua một hàm duy nhất `frameworkdata.open_runtime(project)`. Hàm này áp trust và trả đối tượng dữ liệu (Rule, token, cặp contrast, Hợp đồng workflow) cùng mức tin cậy. Không có đường đọc Runtime nào bỏ qua trust. Check chỉ chạy khi mọi Rule ID nó khai đều có trong dữ liệu đã mở; thiếu thì Check ghi `NOT_RUN` với `RULE_NOT_IN_RUNTIME`, không ném lỗi và không gắn ID lạ.

### B5 — Thứ tự Baseline và ngoại lệ, và lượt ghi Baseline

- **Cặp:** Epic Ngoại lệ (FR-25) × Epic Baseline (FR-52).
- Sơ đồ của spine gộp hai bước thành một ô «Lọc Baseline và ngoại lệ», không quy định thứ tự.
  - **Đội ngoại lệ:** áp ngoại lệ trước. Ngoại lệ hết hạn sinh Issue FAIL (FR-25).
  - **Đội Baseline:** lọc Baseline trước. Issue vừa có trong Baseline vừa thuộc ngoại lệ hết hạn bị lọc mất, nên PASS, trái FR-25.
- Lúc ghi Baseline, một đội ghi Issue **sau** khi đã áp ngoại lệ. Ngoại lệ hết hạn thì Issue cũ hiện ra như Issue mới. Đội kia ghi trước khi áp ngoại lệ, nên Baseline phình (SM-C1).
- Ngoại lệ hết hạn được báo dưới Rule ID nào và dấu vân tay nào: không bên nào biết.
- **Đề xuất (siết AD-12):**
  > Thứ tự cố định: Issue thô → ngoại lệ còn hạn bị lọc → Baseline bị lọc. Ghi Baseline lấy tập Issue sau bước ngoại lệ. Ngoại lệ hết hạn không lọc gì và còn sinh thêm một Issue có Check ID `expired-exception`, gắn Rule ID của ngoại lệ, với dấu vân tay tính từ khoá ngoại lệ. Issue này không vào được Baseline.

### B6 — Schema cấu hình: trường ngoài danh sách AD-9, trộn theo App scope, module mặc định

- **Cặp:** Epic Cấu hình (`config`) × mọi epic thêm tham số: Backup (FR-6, số slot), Verify (FR-12 thời gian chờ, FR-21 ngưỡng 5%), TSX (FR-22 tên hàm gộp class), Hook (FR-35, 30 giây), MCP (FR-14, kích thước trang).
- AD-9 liệt kê sáu trường mới. Số slot Backup, thời gian chờ, tên hàm gộp class và ngưỡng `UNSUPPORTED` không có chỗ, nên mỗi đội tự thêm một trường cấp gốc (`backupRetention`, `timeouts`, `classFunctions`…) hoặc nhét vào `checks`.
  - Đội TSX đặt `checks.classFunctions` ở cấp gốc.
  - Đội App scope đặt `scopes[i].adapters.tsx.classFunctions`.
  - Không có luật trộn nào giữa cấp gốc và App scope.
- Quy ước Hằng số ghi «nằm trong module hằng của miền», trong khi AD-9 ghi «mặc định khai ở một module duy nhất». Hai đội có thể chọn khác nhau.
- Trường cũ như `adapters: ["css-html"]` và `packagePath` phải «không đổi nghĩa». Đội verify cũ vẫn dùng `packagePath` để chọn Runtime (`verifier.py` dòng 122), nên một đường dẫn do repo khai lại quyết định Runtime được đọc.
- **Đề xuất (siết AD-9):**
  > `config` sở hữu một JSON Schema duy nhất và module `config/defaults.py`, nơi mọi giá trị mặc định cho mọi miền. Hằng trong miền chỉ dành cho giá trị người dùng không chỉnh được. Tham số chỉnh được của một miền nằm dưới khoá của miền đó: `lifecycle.backupRetention`, `verify.timeoutSeconds`, `verify.unsupportedThreshold`, `adapters.tsx.classFunctions`, `checks.<checkId>.{enabled,reason,replacedBy,thresholds}`, `mcp.pageSize`. Mỗi khoá có thể ghi đè dưới `scopes[i]`, theo luật trộn sâu: App scope thắng cấp gốc. Thêm khoá phải sửa schema trong `config` kèm test. `packagePath` chỉ được đọc khi migration và không bao giờ dùng để định vị Runtime.

### B7 — Cài từ source cục bộ (Kênh `dev`) và trust

- **Cặp:** Epic Vòng đời (FR-4: «Cài từ source cục bộ ghi Lock với Kênh `dev`») × Epic Verify đáng tin (AD-4).
- **Bên Vòng đời:** cài thành công từ một thư mục source bất kỳ.
- **Bên Verify:** digest của bản cài đó không có trong Trust catalog và khác payload, nên trả `BLOCKED UNTRUSTED_RUNTIME`.
- PRD FR-10 nhắc «người dùng đã khai tin cậy bản dựng cục bộ», nhưng AD-4 đã bỏ mọi kho tin cậy ngoài repo. Người dùng cài xong chạy verify luôn bị chặn, và không có thông báo nào lúc cài.
- **Đề xuất (siết AD-4):**
  > Planner của Lệnh ghi gọi cùng hàm trust với verify trên cây sắp cài. Nếu kết quả là `UNTRUSTED_RUNTIME`, Lệnh ghi dừng trước khi ghi, trừ khi có cờ `--allow-untrusted`; khi đó Lock ghi `trust: untrusted` và verify thường trả `BLOCKED` cho tới khi thay Runtime. Cài từ source cục bộ chỉ cho `local-dev` khi cây dựng ra bằng payload của Bản cài CLI, tức là checkout đang cài editable.

---

## C. Trung bình

### C1 — «Hàm dịch vụ» chung của CLI và MCP chưa có hình dạng

- **Cặp:** Epic MCP (FR-13, FR-14) × Epic Verify × Epic Ngữ cảnh Rule.
- AD-17 nói tool MCP gọi «đúng hàm dịch vụ mà lệnh CLI tương ứng gọi», nhưng không nói giá trị mặc định nằm ở đâu.
  - Đội CLI đặt mặc định trong argparse (`scope=full`).
  - Đội MCP đặt mặc định trong JSON Schema (`scope=changed`).
  - Cùng một lời gọi không tham số cho hai kết quả.
- Phân trang (FR-14) thì đội MCP tự cắt trang trong `mcp`, tức là có logic trong tầng vận chuyển (trái AD-1). Còn CLI `context` thì không phân trang.
- Schema tool MCP không có trong danh sách sản phẩm sinh của AD-15, nên schema công bố có thể lệch với dataclass.
- **Đề xuất (siết AD-17, AD-15):**
  > Mỗi barrel miền xuất các hàm dịch vụ dạng `fn(request: <Req dataclass>) -> Envelope.result`, với giá trị mặc định khai trên dataclass trong miền. JSON Schema của tool MCP và tham số CLI được sinh từ dataclass đó bằng một generator theo AD-15. Phân trang là trường `cursor`/`limit` của request và do hàm dịch vụ thực hiện. CLI và MCP dùng cùng định dạng cursor.

### C2 — Ai sở hữu Task hint, bảng từ khoá Việt/Anh và chỉ mục Rule gọn

- **Cặp:** Epic Hợp đồng workflow (FR-56, `hosts`/`tools`) × Epic Ngữ cảnh Rule (FR-26, FR-27, `rules`/`context`) × Epic Skill.
- AD-15 ghi: «Hợp đồng workflow là nguồn của… bảng Task hint». Structural seed lại đặt «Task hint» trong `rules`.
  - Đội workflow hiểu «bảng Task hint» là Task hint mặc định của từng Skill.
  - Đội Rule đặt bảng từ khoá hai ngôn ngữ (`nút` ↔ `button`) trong dữ liệu Rule.
  - Đội Skill lại chép một bảng từ khoá vào Hợp đồng workflow để validator FR-33 kiểm được Task hint.
- Kết quả là hai bảng từ khoá. Validator Skill chấp nhận Task hint mà `context` không khớp, nên FR-26 («mỗi Skill có Task hint mặc định trả ít nhất một Rule MUST») pass ở validator nhưng fail ở runtime.
- **Đề xuất (siết AD-15):**
  > Hợp đồng workflow chỉ chứa Task hint mặc định của từng Skill. Bảng từ khoá Việt/Anh, quy tắc chuẩn hoá dấu và chỉ mục Rule gọn có một nguồn duy nhất trong dữ liệu `rules`, do một generator dựng. Validator Skill và `context` cùng gọi `rules.match(task_hint)`; không nơi nào khác so khớp Task hint.

### C3 — Reason code: một mã mang nhiều trạng thái, đổi tên mã alpha.1

- **Cặp:** Epic Vòng đời × Epic Verify × Epic MCP.
- AD-5 cho `kernel` sở hữu enum, nhưng không ràng buộc mỗi mã với một trạng thái.
  - Đội verify dùng `TIMEOUT` với `NOT_RUN` (exit 3).
  - Đội vòng đời dùng `TIMEOUT` cho chờ khoá với `BLOCKED` (exit 4).
  - Hàm ánh xạ phải nhận cả cặp, nên test bảng ánh xạ bùng nổ tổ hợp.
- Đội vòng đời đổi `CONCURRENT_LOCK` (alpha.1) thành `LOCK_HELD`. Script CI của người dùng dựa trên mã cũ bị vỡ; NFR-5 không nhắc Reason code, nên việc này không vi phạm chữ nào.
- **Đề xuất (siết AD-5):**
  > Mỗi Reason code khai đúng một trạng thái và một exit code trong enum của `kernel`. Cùng nghĩa ở hai miền thì dùng chung một mã; khác nghĩa thì khác tên, có tiền tố miền khi trùng chữ (`LOCK_TIMEOUT` và `VERIFY_TIMEOUT`). Mã đã phát hành không bị đổi tên hay xoá; chỉ được đánh dấu ngừng dùng.

### C4 — Gán `appScope` khi `sourceRoots` chồng nhau; file đổi nằm ngoài mọi App scope

- **Cặp:** Epic App scope (FR-53) × Epic Scope git (FR-11) × Epic Engine.
- Trong monorepo, App scope `web` có `sourceRoots: ["apps/web"]`, còn App scope `ui` có `["apps/web/src/shared"]` hoặc `["packages/ui"]`, và các root có thể lồng nhau.
  - Đội engine chạy mỗi App scope một lượt, nên file trong root lồng bị kiểm hai lần và có hai Issue.
  - Đội Baseline đếm hai lần.
  - Đội Scope trả `changedFiles` gồm cả file ngoài mọi App scope, rồi đếm chúng là «Issue ngoài Scope bị lược» hoặc là `UNSUPPORTED`, tuỳ đội.
- **Đề xuất (siết AD-9, AD-13):**
  > Mỗi file thuộc nhiều nhất một App scope: App scope có `sourceRoot` dài nhất chứa file. Hai `sourceRoot` bằng nhau ở hai App scope là lỗi cấu hình (exit 2). Engine gán `appScope` trước khi gọi adapter. File trong `changedFiles` không thuộc App scope nào được đếm riêng trong `outOfScopeFiles`; chúng không tính là `UNSUPPORTED` và không ảnh hưởng trạng thái.

### C5 — Journal cho `uninstall` và thứ tự «chưa cài» so với phục hồi; migration alpha.1 do hai nơi làm

- **Cặp:** Epic Vòng đời (AD-7) × Epic Migration/Cấu hình (`config/migration` trong seed).
- **Thiếu trạng thái cho `uninstall`.** Danh sách trạng thái của AD-7 có `RUNTIME_SWAPPED` nhưng không có trạng thái cho việc gỡ Runtime. Alpha.1 có `VENDOR_REMOVED`.
  - Đội A tái dùng `RUNTIME_SWAPPED` với nghĩa «hoán sang rỗng».
  - Đội B thêm `RUNTIME_REMOVED`, trái danh sách «theo thứ tự» của AD-7.
- **Thứ tự kiểm khi Lock đã bị xoá.** «Lock là dấu cam kết, ghi sau cùng», nhưng `uninstall` xoá Lock. Tiến trình chết sau khi xoá Lock và trước `COMMITTED` thì lệnh kế tiếp thấy «chưa cài» và trả exit 2 theo FR-8, trước khi kịp phục hồi Journal dở.
- **Migration alpha.1 có hai nơi làm.** Seed đặt migration ở `config`, còn AD-7 đặt việc đọc Journal alpha.1 ở `lifecycle`. Lock, Ownership manifest schema 1, `vendor/rulebook` và `.gemini/skills` thì không ai được giao.
  - Đội cấu hình chuyển `agentIntegration.hosts` sang trường mới ngay khi đọc.
  - Đội vòng đời đọc thẳng định dạng cũ.
  - Hai cách chuyển cho hai danh sách Host khác nhau.
- **Đề xuất (siết AD-7, thêm câu vào AD-6):**
  > Bước đầu tiên của mọi Lệnh ghi, trước cả kiểm «đã cài», là phục hồi Journal dở. Trạng thái `RUNTIME_SWAPPED` bao gồm cả hoán sang không có Runtime, và Journal ghi `runtimeAfter: null` cho trường hợp đó. Migration trạng thái alpha.1 (Lock, Ownership manifest, Journal, `vendor/rulebook` sang `.uxui/runtime/`, xoá `.gemini/skills` còn khớp hash) là một bước của planner trong `lifecycle`, chạy trên ảnh chụp và đi qua cùng đường ống. Migration cấu hình chỉ là hàm thuần trong `config`, chỉ đọc. Không lệnh chỉ đọc nào sửa định dạng cũ trên đĩa.

### C6 — Phân giải token của Consumer repo cần đọc CSS, nhưng `tokens` không được dùng adapter

- **Cặp:** Epic Token bridge/contrast (FR-51, FR-57, `tokens`) × Epic Source adapter CSS (`verify/adapters`).
- AD-14: «Phân giải giá trị (chuỗi `var()`, kênh HSL, ghi đè theo App scope) chỉ nằm trong `tokens`». Muốn có giá trị thật thì phải đọc file CSS của repo (`:root`, `.dark`). Nhưng `tokens` không được import `verify`, nên:
  - Đội token tự dùng `tinycss2` để trích custom property.
  - Đội adapter CSS cũng trích custom property thành facts.
  - Hai bộ trích lệch nhau ở `@layer`, `@media (prefers-color-scheme)` và selector `.dark`.
- **Đề xuất (siết AD-14):**
  > Engine verify gom facts `custom_property` (kèm selector và ngữ cảnh at-rule) từ adapter CSS, rồi truyền vào `tokens.resolve(facts, bridge, appScope, theme)`. `tokens` không đọc file và không tự phân tích CSS của Consumer repo; nó chỉ phân tích dữ liệu token của Framework.

---

## D. Thấp

### D1 — File tất định và trường thời gian

- **Cặp:** Epic Baseline × Epic Ngoại lệ × Quy ước «file tất định không chứa thời gian».
- Baseline và sổ ngoại lệ cần ngày (hạn ngoại lệ, ngày chấp nhận Baseline). Một đội bỏ ngày khỏi Baseline cho tất định, đội khác giữ `recordedAt`.
- **Đề xuất:**
  > Ngày nghiệp vụ do người dùng khai, như hạn ngoại lệ, được phép dưới dạng ngày ISO `YYYY-MM-DD`. File do Framework sinh, như Baseline và Lock, không chứa thời điểm chạy.

### D2 — Hai thư mục Projection cùng được một Host đọc khi Host adapter cấp người dùng cũng cài Skill

- **Cặp:** Epic Host adapter (FR-29, plugin cấp người dùng) × Epic Projection (FR-31).
- AD-16 cố định thư mục Projection trong repo, nhưng không nói gì về Skill trùng tên do plugin cấp người dùng cung cấp. FR-31 chỉ yêu cầu `doctor` phát hiện.
- **Đề xuất:**
  > Tên Skill trong plugin và trong Projection sinh từ cùng Hợp đồng workflow. Managed block ghi rõ ưu tiên Projection của repo. `doctor` báo trùng với Reason code `DUPLICATE_SKILL_SOURCE`.

---

## Ứng viên đã bác (AD hiện có đã đóng)

- **Runtime còn chứa `tools/*.py` như alpha.1 (`release_builder.py` `CONSUMER_TOOLS`):** AD-2 đã đóng («Runtime không chứa file nào được thực thi»). Việc còn lại chỉ là thi công: payload generator của A2 không được đưa `tools/` vào.
- **MCP ghi file vào project:** AD-17 đã đóng («Server không ghi gì vào project»; «mọi tool mang chú thích chỉ đọc»).
- **Một Host adapter tạo `.gemini/skills`:** AD-16 đã đóng («Không tạo `.gemini/skills`»). Phần dọn `.gemini/skills` cũ nằm ở C5.
- **Hai adapter chọn hai parser cho TSX:** AD-11 đã đóng (`tree-sitter` grammar `tsx`).
- **Mỗi epic thêm một file cấu hình riêng:** AD-9 đã đóng (chỉ `design.config.json`). Phần còn hở là vị trí trường bên trong, xem B6.
- **Hai lệnh tự cài chốt va chạm hoặc drift riêng:** AD-6 đã đóng («Mọi chốt… chỉ nằm trong planner»). Phần còn hở là các lệnh không được coi là Lệnh ghi, xem B2.
- **Tính tập file `changed` theo ba cách ở CLI, MCP và hook:** AD-13 đã đóng về thuật toán. Phần còn hở là gốc đường dẫn và chuẩn hoá Unicode trong dấu vân tay, xem A6.

## Thứ tự đóng đề xuất

1. **Trước khi chốt spine:** A1, A2, A3, A7. Đây là định dạng trên đĩa, sửa sau phải migration.
2. **Trước epic R1 verify:** A8, B3, B4, B7.
3. **Trước epic R2:** A4, A5, A6, B1, B2, B5, B6, C1, C2, C4, C6.
4. **Theo epic:** C3, C5, D1, D2.
