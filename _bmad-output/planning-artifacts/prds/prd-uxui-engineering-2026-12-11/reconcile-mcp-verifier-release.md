# Input reconciliation: audit MCP / verifier / release ↔ PRD nháp

- **Ngày:** 2026-12-11
- **Nguồn audit:** `_bmad-output/planning-artifacts/research/audit-2026-12-11/mcp-verifier-release.md` (MV-01…MV-20, MV-U1…MV-U5), commit `a1e18fb`
- **Đối chiếu với:** `prd.md` và `addendum.md` trong cùng thư mục với file này
- **Nguồn ngoài đã đọc lại hôm nay:** `https://modelcontextprotocol.io/specification/versioning` và `https://modelcontextprotocol.io/specification/2026-07-28/server/tools`
- **Tính chất:** chỉ đọc; không sửa `prd.md` hay `addendum.md`.

## Kết luận

PRD phủ cả 20 phát hiện và 5 đề xuất; không ID nào bị thiếu hẳn. Tuy vậy, có 4 chỗ cần sửa trước khi chốt:

1. **FR-10 chưa đóng hết MV-01.** Gốc tin cậy chỉ nằm ở addendum dưới dạng phương án. Chưa có hệ quả kiểm được cho trường hợp kẻ tấn công sinh lại `MANIFEST.json` và Lock khớp nhau.
2. **FR-13 trái đặc tả MCP hiện hành và tự mâu thuẫn.** Theo đặc tả, tham số sai schema phải trả `isError: true`, không phải `-32602`. Thêm vào đó, hai gạch đầu dòng về message thiếu `id` mâu thuẫn nhau.
3. **Lệnh git trong addendum cho FR-11 bỏ sót file đã sửa mà chưa commit.**
4. **FR-16 mâu thuẫn nội bộ:** cho phép build khi cây bẩn nhưng vẫn đòi `commitSha` luôn khớp nội dung.

## 1. Bảng phủ ID

| ID | Mức | Nơi phủ | Đánh giá |
|---|---|---|---|
| MV-01 | critical | FR-10; addendum §2 «Verify đáng tin»; FR-37 (README) | Phủ một phần. Gốc tin cậy chưa thành yêu cầu bắt buộc; thiếu test Lock + manifest do kẻ tấn công sinh lại (xem mục 4) |
| MV-02 | high | FR-11; addendum §2 | Phủ đủ ý; lệnh git trong addendum sai (C-03); thiếu hành vi khi không có git hoặc thiếu mốc (C-04) |
| MV-03 | high | FR-13 | Phủ; diễn đạt mâu thuẫn với dòng «không có `id`» (C-01) |
| MV-04 | high | FR-13 | Phủ; cần định nghĩa chính xác thế nào là notification (C-01); thiếu ca `id: null` |
| MV-05 | high | FR-13 | Phủ nhưng mã lỗi sai so với đặc tả (C-02) |
| MV-06 | high | FR-16; addendum §2 «Phát hành»; FR-40 (`.gitignore` phủ `build/`) | Phủ; mâu thuẫn nội bộ về cây bẩn (C-05) |
| MV-07 | medium | FR-15 (R4); §10 câu hỏi 1; §11 | Phủ; ghi phiên bản đặc tả chưa đúng cách (mục 4); thiếu -32002 và xử lý batch (C-07) |
| MV-08 | medium | FR-14 | Phủ; cơ chế phân trang cho kết quả tool chưa rõ (C-08) |
| MV-09 | medium | FR-27 | Phủ đủ (ngưỡng 8 KB, toàn văn theo ID qua CLI và MCP) |
| MV-10 | medium | FR-26; addendum §2 «Ngữ cảnh Rule» | Phủ đủ; test `form đăng nhập` không trả `PERF-*` khớp đúng lỗi đã tái hiện. Nên thêm `email` / `container` không trả `AIU-*` |
| MV-11 | medium | FR-24 | Phủ đủ (thư mục build, `pnpm-workspace.yaml`, `workspaces`, thư viện component) |
| MV-12 | medium | FR-18; addendum §2 «Phát hành» | Phủ đủ; nên ghi thêm việc đồng bộ `tools/requirements.txt` với `pyproject.toml` |
| MV-13 | medium | FR-20; §10 câu hỏi 3 | Phủ phần ghim SHA. Chữ ký `SHA256SUMS.txt` không có phương án thay thế khi attestation không khả dụng (C-09) |
| MV-14 | medium | FR-18; addendum §2 «Phát hành» | Phủ đủ (`create_system` cố định, `.gitattributes`, CI ba hệ điều hành) |
| MV-15 | low | FR-9 (dòng «Đóng»); addendum §4 lại xếp vào FR-12 | Phủ; thiếu ca verifier crash (C-06); hai tài liệu xếp ID vào hai FR khác nhau |
| MV-16 | low | FR-14 | Phủ đủ |
| MV-17 | low | FR-14 | Phủ đủ |
| MV-18 | low | FR-13 (giới hạn dòng) | Phủ phần giới hạn kích thước. Phần «bắt buộc `initialize` trước» không còn đúng với đặc tả `2026-07-28` (không có phiên), chỉ áp cho chế độ tương thích ngược; nên ghi rõ ở FR-15 |
| MV-19 | low | FR-17 | Phủ phần nguồn phiên bản; `_staging` sót lại khi build lỗi chưa có dòng nào (nhỏ, có thể gom vào FR-16) |
| MV-20 | low | FR-12 | Phủ đủ (tuỳ chọn lược đường dẫn tuyệt đối) |
| MV-U1 | đề xuất | FR-10; addendum §2 | Phủ một phần; xem mục 4 |
| MV-U2 | đề xuất | FR-14, FR-15 | Phủ; nên kéo annotations chỉ đọc về R1 (C-10) |
| MV-U3 | đề xuất | FR-11 | Phủ |
| MV-U4 | đề xuất | FR-21, FR-22 | Phủ phần JSX/TSX. Phần mở rộng adapter HTML (`lang`, `<title>`, label cho form, thứ tự heading) không có FR nào; THIẾU mức nhẹ |
| MV-U5 | đề xuất | FR-16, FR-18, FR-20 | Phủ; chữ ký sigstore chỉ gián tiếp qua câu hỏi mở 3 |

## 2. Chỗ diễn đạt yếu, sai lệch hoặc mâu thuẫn

### C-01 — FR-13: hai dòng về message thiếu `id` mâu thuẫn nhau

- **Hiện tại:** «Message có `method` không phải chuỗi → lỗi `-32600`; request kế tiếp vẫn được trả lời» và «Message không có `id` không bao giờ nhận phản hồi».
- **Vấn đề:** ca đã tái hiện ở MV-03 là `{"jsonrpc":"2.0","method":5}`, không có `id`. Dòng một bắt trả `-32600`, dòng hai cấm trả. Theo JSON-RPC 2.0, notification là Request object *hợp lệ* thiếu `id`. Object không hợp lệ (method không phải chuỗi, thiếu `jsonrpc`…) là Invalid Request; khi không xác định được id thì vẫn phải trả `-32600` với `id: null`.
- **Đề xuất sửa:**
  - «Message hợp lệ không có khoá `id` (notification) không bao giờ nhận phản hồi.»
  - «Message không phải Request object hợp lệ (ví dụ `{"jsonrpc":"2.0","method":5}`) nhận `-32600` với `id: null`; request kế tiếp vẫn được trả lời.»
  - «Request có `id: null` nhận `-32600`.» MCP cấm id null; đây là ca MV-04 đã tái hiện mà FR-13 chưa nêu.

### C-02 — FR-13: mã lỗi cho tham số sai trái đặc tả MCP

- **Hiện tại:** «`{"release": "false"}` → lỗi `-32602`; tham số thừa → lỗi `-32602`».
- **Vấn đề:** trang `server/tools` của đặc tả `2026-07-28` (đã đọc 2026-12-11) chia lỗi làm hai loại:
  - *Protocol error*, trả lỗi JSON-RPC: tool không tồn tại (ví dụ trong đặc tả dùng `-32602`), request sai schema `CallToolRequest`, lỗi server.
  - *Tool execution error*, trả `result` với `isError: true`: «Input validation errors (e.g., date in wrong format, value out of range)».

  `arguments` sai `inputSchema` của tool thuộc loại thứ hai. Làm theo FR-13 hiện tại là trái đặc tả, và model không tự sửa được lời gọi.
- **Đề xuất sửa:**
  - «`arguments` không khớp `inputSchema` (kiểu sai như `"release": "false"`, khoá thừa, giá trị ngoài `enum`) → `result` có `isError: true` và thông điệp nêu trường sai; không thực thi tool.»
  - «Tool không tồn tại, hoặc `params` không phải object → lỗi JSON-RPC `-32602`.»

  Cách này cũng đóng phần «tool lạ trả `isError`» của MV-07, vì hiện tại server làm ngược lại.

### C-03 — Addendum §2 «Verify đáng tin»: lệnh git cho Scope `changed` bỏ sót file

- **Hiện tại:** `git diff --name-only -z <base>...HEAD` cộng `git ls-files -z --others --exclude-standard`; đường dẫn quy về gốc project bằng `git rev-parse --show-toplevel`.
- **Vấn đề:**
  1. `<base>...HEAD` so merge-base với *commit* HEAD. File đã track, đã sửa nhưng chưa commit (ca phổ biến nhất khi agent vừa sửa xong, đúng UJ-2) không có trong danh sách, nên lại lọt issue như MV-02.
  2. File bị xoá có trong danh sách diff, có thể làm verifier lỗi khi đọc.
  3. `git diff` trả đường dẫn tính từ gốc git; `git ls-files` trả đường dẫn tính từ cwd. Hai nguồn không cùng gốc nếu không xử lý.
- **Đề xuất sửa:**
  - Thay bằng `git -C <project> diff --name-only -z --diff-filter=ACMR --merge-base <base>` (so merge-base với cây làm việc, có cả thay đổi đã stage và chưa stage; cần git ≥ 2.30). Phương án tương đương: `git diff --name-only -z --diff-filter=ACMR $(git merge-base <base> HEAD)`.
  - Cộng thêm `git -C <project> ls-files -z --others --exclude-standard`.
  - Thêm `--relative` cho lệnh `diff` để cả hai nguồn cùng tính từ thư mục project.
  - Scope `staged`: `git diff --cached --name-only -z --diff-filter=ACMR`, và verifier phải đọc nội dung từ index (`git show :<path>`), không từ cây làm việc. Nếu không, file stage một phần sẽ được kiểm sai bản.

### C-04 — FR-11 thiếu hành vi biên

FR-11 chưa nêu các ca sau; người thi công sẽ phải tự đoán:

- Mốc mặc định khi không truyền `--base`. Đề xuất: nhánh upstream, hoặc trường cấu hình; không có thì exit 2.
- Mốc không tồn tại, ví dụ clone nông trên CI với `fetch-depth: 1` → `NOT_RUN`, exit 3, Reason code `BASE_NOT_FOUND`.
- Thư mục không phải git repo → `NOT_RUN`, Reason code `NO_GIT`. Hiện tại code âm thầm chạy full mà vẫn ghi nhãn `changed` (đã nêu ở MV-02).

Mỗi ca nên có một hệ quả kiểm được.

### C-05 — FR-16 mâu thuẫn nội bộ

- **Hiện tại:** «Cây làm việc bẩn → build dừng, trừ khi có cờ cho phép; khi đó manifest ghi rõ trạng thái bẩn» và «`commitSha` trong manifest luôn khớp nội dung».
- **Vấn đề:** nếu lấy nội dung từ cây làm việc khi bẩn thì `commitSha` không thể khớp.
- **Đề xuất (chọn một):**
  - Build luôn từ `git archive <sha>` hoặc từ blob của commit (`git ls-files -z` cộng `git show <sha>:<path>`); khi đó cây bẩn không ảnh hưởng, và «khớp nội dung» luôn đúng.
  - Hoặc giữ cờ cho phép build khi bẩn, nhưng ghi `commitSha` dạng `<sha>+dirty` và cấm dùng bản đó làm Release artifact.

### C-06 — FR-9 / FR-12: thiếu ca verifier crash

FR-9 có ca «quá thời gian → `NOT_RUN` exit 3», nhưng thiếu ca thứ hai của MV-15: tiến trình verifier crash (traceback, stdout rỗng) hiện trả `FAIL` exit 1 như findings. Thêm hệ quả kiểm được: «Verifier crash → exit 5, Reason code `VERIFIER_CRASH`, không bao giờ exit 1.»

`addendum.md` §4 xếp MV-15 vào FR-12, trong khi `prd.md` xếp vào FR-9. Nên thống nhất một chỗ để bảng truy vết của FR-39 không bị đếm đôi.

### C-07 — FR-15: thiếu hai ý nhỏ của MV-07

- Resource không tồn tại → mã lỗi theo đặc tả (`-32002` ở các bản handshake; cần kiểm lại ở bản `2026-07-28`), không phải `-32000`.
- Mảng JSON-RPC (batch): đặc tả MCP đã bỏ batch từ bản `2025-06-18`. Trả `-32600` cho mảng là chấp nhận được, nhưng nên ghi thành hệ quả kiểm được để không ai «sửa» thành hỗ trợ batch.

### C-08 — FR-14: cơ chế phân trang chưa rõ

«Danh sách Rule dài trả theo trang» chưa rõ là phân trang gì. `nextCursor` của MCP chỉ áp cho các method `*/list`; kết quả của `tools/call` cần tham số riêng của tool.

Đề xuất ghi rõ: tool `uxui_rules` nhận `cursor` và `limit`, trả `nextCursor` trong `structuredContent`; một trang không vượt ngân sách byte cố định. Ngoài ra, MCP server không bao giờ cắt chuỗi JSON (bỏ cơ chế `MAX_OUTPUT_CHARS` hiện tại).

### C-09 — FR-20: chữ ký phụ thuộc hoàn toàn vào câu hỏi mở 3

Nếu attestation của GitHub không khả dụng cho repo private, FR-20 «dừng ở ghim SHA và checksum». Khi đó checksum tải cùng chỗ với artifact không chứng minh được nguồn gốc (SPEC §8 đã nêu).

Đề xuất ghi phương án thay thế vào FR-20 hoặc addendum, để bước kiến trúc chọn:
- Danh mục digest đóng gói sẵn trong CLI, đúng gốc tin cậy (a) của FR-10. Đây cũng là bằng chứng nguồn gốc cho `install`.
- Hoặc ký `SHA256SUMS.txt` bằng khoá do chủ sở hữu giữ (minisign hoặc ssh-keygen `-Y sign`). Không dùng sigstore keyless cho repo private, vì log minh bạch Rekor là công khai.

### C-10 — FR-15 đặt toàn bộ ở R4

Annotation `readOnlyHint: true` / `openWorldHint: false` chỉ là vài trường tĩnh trong `tools/list`, và gắn trực tiếp với cam kết chỉ đọc mà R1 đang sửa (FR-10, FR-37). Đề xuất tách:
- Annotations, cùng mã lỗi đúng cho tool lạ / tham số sai: đưa vào R1, trong FR-13.
- Thương lượng phiên bản, `outputSchema`/`structuredContent`, resource template: giữ R4.

## 3. FR không khả thi hoặc mơ hồ với người thi công

| FR | Vấn đề | Đề xuất |
|---|---|---|
| FR-10 dòng 3 | «Digest pin lấy từ nhánh gốc» mơ hồ: nhánh mặc định hay base của PR, đọc file nào | Ghi rõ: workflow `pull_request` đọc `.uxui/lock.json` tại `github.event.pull_request.base.sha` (`git show <base_sha>:.uxui/lock.json`), so với digest Runtime của nhánh PR; khác → `BLOCKED` |
| FR-10 | «Chỉ thực thi mã nằm trong bản cài của CLI» chưa nói tới tiến trình con. `tools/lint_consumer.py` đang gọi `node --check` trên file JS của Consumer repo, và FR-22 cân nhắc công cụ Node | Thêm câu: tiến trình con chỉ được chạy công cụ thuộc bản cài CLI hoặc công cụ hệ thống được liệt kê; cwd không đặt trong Consumer repo; không nạp cấu hình hay plugin từ Consumer repo. `node --check` chỉ phân tích cú pháp nên chấp nhận được, nhưng nên ghi tên vào danh sách được phép |
| FR-11 | Thiếu mốc mặc định và ca biên (C-04) | Như C-04 |
| FR-13 | Hai dòng mâu thuẫn (C-01); mã lỗi trái đặc tả (C-02) | Như C-01, C-02 |
| FR-14 | Phân trang chưa định nghĩa (C-08) | Như C-08 |
| FR-15 | «Nhận lại đúng phiên bản đó» là ngữ nghĩa handshake (`initialize`). Bản `2026-07-28` không có handshake; phiên bản đi theo từng request qua `_meta` | Viết lại theo mục 4 |
| FR-16 | Mâu thuẫn nội bộ (C-05) | Như C-05 |
| FR-12 | «Exit code được suy từ Reason code» đúng, nhưng chưa nói ai sinh Reason code: verifier con (`tools/verify.py`) hay wrapper | Ghi rõ: verifier con trả `reasonCode` có cấu trúc; wrapper chỉ ánh xạ, không đọc chuỗi `error` |

## 4. Riêng FR-10 và FR-15

### FR-10 — mô hình tin cậy đã đủ đóng MV-01 chưa?

**Chưa đủ.** Hai hệ quả kiểm được hiện có chỉ đóng hai trong ba đường tấn công đã chứng minh hoặc suy ra:

| Đường tấn công | FR-10 hiện tại | Trạng thái |
|---|---|---|
| Thay `vendor/rulebook/tools/verify.py` → mã chạy (đã tái hiện) | Dòng 1: không file nào được tạo | Đóng |
| Xoá Lock rồi `--release` → `certifiesFullRepo: true` (đã tái hiện) | Dòng 2: `BLOCKED`, exit 4 | Đóng cho `--release`. Verify thường khi thiếu Lock chưa nói kết quả là gì |
| Sinh lại `MANIFEST.json` và Lock khớp nhau với dữ liệu đã sửa: thêm token vào tập hợp lệ, sửa schema, bỏ Rule (suy từ đọc code). Mã không chạy, nhưng dữ liệu bị đầu độc vẫn cho PASS | Không có dòng nào. Gốc tin cậy chỉ nằm ở addendum dưới dạng «hai phương án, có thể dùng cả hai» | **Hở** |

Đề xuất bổ sung vào FR-10 (phần yêu cầu, không chỉ addendum):

1. **Gốc tin cậy là yêu cầu bắt buộc:** digest Runtime phải khớp một mục trong danh mục digest phát hành mà CLI mang sẵn. Danh mục là package-data của bản cài, không nằm trong Consumer repo. Có thể cộng thêm: mẫu CI so với Lock tại base của PR.
2. **Hệ quả kiểm được mới:**
   - «Sửa một token trong `vendor/rulebook/`, sinh lại `MANIFEST.json` và cập nhật Lock cho khớp, rồi gọi verify → Envelope có `runtimeTrust: "UNTRUSTED_DIGEST"`; với `--release` → `BLOCKED`, exit 4; `certifiesFullRepo` luôn `false`.»
   - «Verify không có `--release` và thiếu Lock → chạy được nhưng Envelope ghi `runtimeTrust: "UNPINNED"` và không bao giờ có `certifiesFullRepo: true`.» Hoặc chọn `BLOCKED` luôn; cần quyết định.
   - «Cài từ source cục bộ (kênh `dev`, FR-4) → `runtimeTrust: "DEV"`; không chứng nhận release.»
3. **Phạm vi tiến trình con:** như dòng FR-10 ở bảng mục 3.
4. **Ghi rõ FR-10 áp cho cả công cụ MCP `uxui_verify`, kể cả `packageMode`.** Hiện tại nó chạy `tools/verify.py` của Framework, nên an toàn, nhưng nên có test để không hồi quy.

### FR-15 — nên ghi phiên bản đặc tả MCP thế nào?

Ngày 2026-12-11, trang `https://modelcontextprotocol.io/specification/versioning` ghi phiên bản **current** là `2026-07-28`. Bản này đổi mô hình: không còn handshake `initialize`; mọi request mang `io.modelcontextprotocol/protocolVersion` trong `_meta`; server chấp nhận hoặc từ chối từng request bằng `UnsupportedProtocolVersionError` kèm danh sách phiên bản hỗ trợ; có RPC bắt buộc `server/discover`; kết quả có `resultType`. Các bản `2025-11-25` trở về trước là dạng handshake và được đặc tả mô tả tương thích ngược.

Đề xuất thay `[ASSUMPTION]` của FR-15 bằng nội dung đã xác minh:

> Server hỗ trợ đồng thời đặc tả MCP `2026-07-28` (current ngày 2026-12-11, đã xác minh tại `https://modelcontextprotocol.io/specification/versioning`) và đặc tả handshake `2025-11-25` cho Host chưa nâng cấp. Bỏ `2024-11-05`, hoặc chỉ giữ nếu một Host trong ma trận FR-29 còn cần. Bước kiến trúc kiểm lại trang versioning lúc bắt đầu R4; nếu đã có bản current mới hơn thì cập nhật số và ghi ngày kiểm.

Hệ quả kiểm được nên viết lại:

- Request mang `_meta` `io.modelcontextprotocol/protocolVersion: "2026-07-28"` → được xử lý; `server/discover` trả danh sách phiên bản hỗ trợ, capabilities và serverInfo.
- Request mang phiên bản không hỗ trợ → `UnsupportedProtocolVersionError` liệt kê phiên bản hỗ trợ.
- Client handshake gửi `initialize` với `2025-11-25` → nhận lại `2025-11-25`. Gửi phiên bản không hỗ trợ → nhận phiên bản mới nhất mà server hỗ trợ ở dạng handshake (đúng quy tắc của các bản handshake).
- Mọi tool có `annotations.readOnlyHint: true` và `openWorldHint: false` (nên kéo về R1, xem C-10). Mọi tool có `outputSchema`, trả `structuredContent` khớp schema kèm bản JSON trong một TextContent (đặc tả khuyến nghị để tương thích ngược).
- Có resource template `uxui://rule/{id}`.
- Kiểm bằng ít nhất một client MCP chính thức (SDK hoặc MCP Inspector) ở cả hai phiên bản, không chỉ bằng script tự viết.

Trong bối cảnh này, phương án «chuyển sang SDK chính thức» ở addendum §2 «MCP» có trọng lượng lớn hơn: hỗ trợ hai mô hình giao thức cùng lúc bằng mã tự viết là nguồn lệch đặc tả lâu dài.

## 5. Việc cần làm cho người soạn PRD

| Ưu tiên | Việc | FR |
|---|---|---|
| 1 | Đưa gốc tin cậy (danh mục digest trong CLI) thành yêu cầu bắt buộc; thêm 3 hệ quả kiểm được về `runtimeTrust` | FR-10 |
| 2 | Sửa hai dòng mâu thuẫn về notification; đổi mã lỗi tham số sai sang `isError: true`; kéo annotations chỉ đọc về R1 | FR-13, FR-15 |
| 3 | Sửa lệnh git (`--merge-base` với cây làm việc, `--diff-filter=ACMR`, `--relative`, `staged` đọc từ index); thêm ca biên `NO_GIT`, `BASE_NOT_FOUND`, mốc mặc định | FR-11, addendum §2 |
| 4 | Chọn một: build từ `git archive` hoặc `commitSha` dạng `+dirty` | FR-16 |
| 5 | Thay `[ASSUMPTION]` phiên bản MCP bằng nội dung ở mục 4; viết lại hệ quả kiểm được theo mô hình per-request | FR-15, §10 câu hỏi 1, §11 |
| 6 | Thêm ca verifier crash → exit 5; thống nhất MV-15 ở một FR | FR-9 / FR-12, addendum §4 |
| 7 | Định nghĩa phân trang cho `uxui_rules`; bỏ cắt chuỗi | FR-14 |
| 8 | Phương án chữ ký khi không có attestation | FR-20, §10 câu hỏi 3 |
| 9 | Thêm kiểm HTML (`lang`, `<title>`, label, heading) hoặc ghi rõ là ngoài phạm vi | FR-21 hoặc §7.2 |
