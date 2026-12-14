---
id: SPEC-uxui-engineering
companions:
  - ../../planning-artifacts/prds/prd-uxui-engineering-2026-12-11/prd.md
  - ../../planning-artifacts/architecture/architecture-uxui-engineering-2026-12-11/ARCHITECTURE-SPINE.md
  - ../../planning-artifacts/research/target-repo.md
sources: []
---

> **Canonical contract.** This SPEC and the files in `companions:` are the complete, preservation-validated contract for what to build, test, and validate. Source documents listed in frontmatter are for traceability — consult them only if you need narrative rationale or prose color this contract intentionally omits.

# uxui-engineering v4: từ alpha.1 tới beta dùng được trên repo thật

Từ vựng viết hoa (Consumer repo, Customer file, Runtime, File UI, Check, Issue…) theo PRD §3. Mỗi capability nêu các FR của PRD chứa hệ quả kiểm được chi tiết; quyết định kỹ thuật ràng buộc nằm ở spine kiến trúc (AD-1…AD-25).

## Why

Đây là một nỗi đau cần giải, kèm một yêu cầu nội bộ. Bản `4.0.0-alpha.1` không dùng được trên repo thật vì ba lý do đã tái hiện trong audit ngày 2026-12-11: `update` và `rollback` ghi đè hoặc xoá Customer file; `verify` chạy mã do chính repo bị kiểm cung cấp và trả `NOT_RUN` khi gặp file `.ts` hoặc `.tsx` trong `sourceRoots`; tài liệu trạng thái ghi PASS ở chỗ audit có phản ví dụ. Chủ sở hữu cần dùng Framework trên Chuẩn đích: chín app Vite + React 19 + Tailwind 3.4, khoảng 7.000 File UI, hệ token HSL sẵn có và luật cấm thiết kế lại token. Mọi đánh đổi phía sau phân xử theo thứ tự: không phá repo, PASS là thật, chạy được trên stack đang dùng.

## Capabilities

- **CAP-1**
  - **intent:** Người dùng cài, cập nhật, rollback và gỡ Framework trong Consumer repo mà không Customer file nào bị ghi đè hay xoá, và Giao dịch gián đoạn luôn về được Trạng thái nhất quán. (FR-1…FR-9)
  - **success:** Trên bản sao Chuẩn đích, chuỗi cài → cập nhật → rollback → gỡ thành công và làm đổi 0 Customer file theo so hash. Trên bản sao khác, sửa tay một Skill sau cập nhật khiến rollback dừng với `MODIFIED_MANAGED_FILE` và giữ nguyên bản sửa; mỗi phát hiện `LC-01`…`LC-08` có test hồi quy pass.

- **CAP-2**
  - **intent:** Người dùng tin được kết quả verify, vì chỉ mã của Bản cài CLI được chạy, dữ liệu Rule đến từ nguồn tin được, và Scope `changed`/`staged` gồm đúng file đã đổi. (FR-10…FR-12)
  - **success:** Thay script trong Runtime rồi gọi verify không tạo file nào; sửa Runtime rồi sinh lại Artifact manifest và Lock cho khớp → `BLOCKED` `UNTRUSTED_RUNTIME`; file lỗi chưa track → `FAIL`; không có file đổi → `N/A`.

- **CAP-3**
  - **intent:** Host đọc Rule, ngữ cảnh và kết quả verify qua MCP server chỉ đọc mà server không dừng vì input xấu. (FR-13…FR-15)
  - **success:** Message có `method` không phải chuỗi nhận lỗi và request kế tiếp vẫn được trả lời; mọi phản hồi là JSON hợp lệ có phân trang; client theo bản `2026-07-28` và client bắt tay `initialize` đều gọi được mọi tool.

- **CAP-4**
  - **intent:** Người bảo trì phát hành một bản chỉ chứa file đã commit, cài được từ wheel, có một nguồn phiên bản và dựng lại giống nhau trên ba hệ điều hành. (FR-16…FR-20)
  - **success:** File chưa track không xuất hiện trong ZIP nào; mẫu CI Consumer repo tải wheel private theo phiên bản và kiểm hash đã pin trước khi cài (FR-20). Wheel cài vào môi trường sạch chạy đúng `verify --package`, `init --dry-run` và `skills list`; `SHA256SUMS` bằng nhau trên Linux, macOS và Windows.

- **CAP-5**
  - **intent:** Người dùng chạy verify trên Consumer repo dùng React, TypeScript và Tailwind v3 hoặc v4 và nhận Issue theo từng file; file chưa hỗ trợ được báo riêng, không chặn phần còn lại. (FR-21…FR-25)
  - **success:** Trên bản sao Chuẩn đích, `verify --scope full` trả `NO_NEW_ISSUES`, `FAIL` hoặc `PARTIAL` với ít nhất 95% File UI có Source adapter chạy, trong 60 giây; còn File UI chưa được kiểm hoặc chỉ kiểm được một phần thì kết quả cao nhất là `PARTIAL`.

- **CAP-6**
  - **intent:** Consumer repo dùng tiếp hệ token và gate sẵn có: khai Token bridge, ghi Baseline cho vi phạm cũ, cấu hình theo App scope, đặt Luật dự án trước Rule của Framework và chọn vị trí cài. (FR-51…FR-55, FR-57)
  - **success:** Sau khi ghi Baseline khác rỗng, lượt kiểm thông thường không có Issue mới và kiểm đủ trả `NO_NEW_ISSUES`, còn lượt kiểm thiếu một phần trả `PARTIAL` (cả hai exit 0), kèm số Issue trong Baseline và danh sách khoảng miễn; thêm một màu thô mới → `FAIL` đúng Issue đó; token đã bridge không sinh Issue; cặp vai trò dưới ngưỡng contrast sinh Issue được đếm riêng. Lượt chỉ trả `PASS` khi thoả trọn định nghĩa ở Constraints: không còn khoảng miễn nào và mọi File UI đã được kiểm; App scope đang dùng Token bridge → tốt nhất là `NO_NEW_ISSUES`, kể cả khi đã ghi phê duyệt. Ngoại lệ chỉ khai được trong giới hạn của Rule `EXC-002`, không áp cho Rule accessibility, bảo mật hay Rule có ánh xạ WCAG; lượt có ngoại lệ đang hiệu lực đạt tối đa `NO_NEW_ISSUES`. Nếu thực sự áp ngoại lệ ở tier strict thì lượt là `FAIL`.

- **CAP-7**
  - **intent:** Agent nhận đúng Rule cho việc đang làm, bằng tiếng Việt hoặc tiếng Anh, trong ngân sách ngữ cảnh nhỏ. (FR-26, FR-27)
  - **success:** Bộ ít nhất 40 câu gán nhãn đạt precision và recall từ 0,8; «bảng dữ liệu» và «bang du lieu» đều trả Rule `TBL-*`; ngữ cảnh mặc định không quá 8 KB.

- **CAP-8**
  - **intent:** Skill tới agent qua đúng một đường cho mỗi Host, gọi được CLI, kích hoạt đúng lúc, và mọi cấu hình Skill sinh từ một Hợp đồng workflow. (FR-28…FR-33, FR-56)
  - **success:** Lượt cài thử thật Host adapter của Claude Code và Codex trong CI thấy đủ số Skill của danh mục; validator fail khi mô tả Skill thiếu điều kiện dùng hoặc điều kiện loại trừ; sửa tay một Skill sinh ra làm CI fail.

- **CAP-9**
  - **intent:** Người rà soát truy được mọi khẳng định trạng thái về một lượt chạy máy, và mọi phát hiện audit nặng về một test đứng tên. (FR-37…FR-41, FR-58)
  - **success:** Mỗi dòng trạng thái trong báo cáo xác minh có lệnh tái lập và mã lượt chạy; khi phát hành `beta.1`, sổ hồi quy không còn phát hiện critical hay high nào ở trạng thái mở.

- **CAP-10**
  - **intent:** Danh mục Skill gọn về nhóm lõi, người dùng bật được hook tự chạy verify qua Host adapter, và có số đo kích hoạt Skill trên Host thật. (FR-34…FR-36)
  - **success:** Danh mục còn 9 Skill lõi, mỗi Skill bị gộp có bản thay thế trong đúng một bản phát hành; script hook nhận dữ liệu mẫu «vừa sửa File UI» thì gọi verify, nhận «vừa sửa file khác» thì không; báo cáo đo ghi Host, phiên bản và mẫu số.

- **CAP-11**
  - **intent:** Rule đúng chuẩn hiện hành và được máy kiểm nhiều hơn. (FR-42…FR-45, FR-49)
  - **success:** Ít nhất 25% Rule có Check đứng tên với case dương và case âm, tính trên ba tầng Check (`static`, `package`, `browser`) và báo riêng từng tầng; đủ 55 tiêu chí WCAG 2.2 mức A và AA có Rule ánh xạ; mọi cặp màu biểu đồ kề nhau đạt 3:1 hoặc có token tách đoạn.

- **CAP-12**
  - **intent:** Token nhẹ, sạch, theo DTCG 2025.10, và có Reference consumer React + Tailwind dùng token của Framework. (FR-46…FR-48, FR-50)
  - **success:** `tokens.css` nhỏ hơn ít nhất 60% tính trên 12 tổ hợp mode của alpha.1 mà giá trị tính toán không đổi; Reference consumer mới qua verify bằng Source adapter JSX/TSX trong CI.

## Constraints

- Thứ tự phát hành bắt buộc: R1 (CAP-1, CAP-2 và phần R1 của CAP-3, CAP-4, CAP-9) → R2 (CAP-5…CAP-8) → R3 (phần còn lại của CAP-4 và CAP-9) → R4 (CAP-10…CAP-12, phần R4 của CAP-3). R2 không bắt đầu khi R1 chưa đạt.
- Không chạy mã của Consumer repo, kể cả cấu hình Tailwind.
- CLI hoạt động ngoại tuyến, không gửi dữ liệu sử dụng. `check-update` giữ hành vi alpha.1 (NFR-2). Lệnh chỉ đọc ghi 0 byte vào Consumer repo.
- Consumer repo đã cài alpha.1 lên được mọi bản bằng `update`; Runtime giữ ở `vendor/rulebook/`.
- Không bắt Consumer repo đổi token hay thêm dependency; Framework ánh xạ vào cái sẵn có.
- File mã tối đa 300 dòng, cho phép 301–360 dòng khi có lý do trong danh sách dung sai được track (FR-40); mã chia theo miền; phụ thuộc một chiều theo spine.
- Thi công dừng ở mọi story, trước khi viết mã và sau khi xong.
- Đo trên Chuẩn đích chỉ trên bản sao hoặc ở chế độ chỉ đọc; không commit vào Chuẩn đích.
- Rule mức MUST không được nới để đạt chỉ số; không sửa tay file sinh.
- `PASS` chỉ có một nghĩa ở mọi repo và mọi chế độ: mọi Check tầng `static` áp dụng cho các App scope được chọn đã chạy trên mọi File UI trong phạm vi, không có Issue và không có khoảng miễn nào. `PASS` không nói gì về Rule chưa có Check tầng `static`; Envelope ghi số Rule đó trong `rulesNotStaticallyChecked`. `PASS` cũng không nói gì về: file nằm ngoài gốc project (`--project` trỏ vào thư mục con chỉ hợp lệ khi không có `--release`; Envelope ghi `projectRoot`); file `.svg` độc lập (asset, đếm trong `svgAssetCount`); bản rulebook khác bản Runtime đã Pin (Envelope ghi `runtimeVersion`); và kết quả nhận qua một MCP server do repo tự khai thay cho Bản cài CLI. `--release` đòi `--scope full` toàn project, không kèm `--app-scope`. Trong git phải chạy ở gốc git. Ngoài git, `projectRoot` là `null` (PRD §10). Lượt `--scope changed`/`staged` không bao giờ `PASS`. Check `raw-literal-sweep` xét tập mã và style của FR-22 bất kể khai báo phạm vi của repo. AD-13 giới hạn kết quả lượt kiểm một phần theo file đổi và nội dung đúng phiên bản. Trong JS/TS, Check xét chuỗi CSS trọn vẹn, class có giá trị tuỳ ý, prop style và template theo AD-11, gồm cả số trần ở khoá kích thước, nên văn xuôi như `'Issue #123'` không bị tính, còn giá trị động ở vị trí style làm lượt cao nhất là `PARTIAL`. Các khoảng miễn (cấu hình khác file ở gốc project, Check bị tắt bằng cấu hình (Profile không bao giờ tắt Check), còn File UI của project không được kiểm vì khai báo của repo (đếm trên toàn project, kể cả lượt chọn một App scope) hoặc vì lượt chỉ chọn một phần file, đang dùng Token bridge (đã ghi phê duyệt hay chưa), Baseline khác rỗng, ngoại lệ đang hiệu lực) giới hạn kết quả ở mức tối đa `NO_NEW_ISSUES`; không cờ hay cấu hình nào đổi được điều này, và khoá cấu hình chỉ được làm Check chặt hơn mặc định. Token khai trong Token bridge đã được phê duyệt không sinh Issue `FND-001`, nhưng repo đang dùng Token bridge không bao giờ nhận `PASS` (chủ sở hữu quyết 2026-12-12): kết quả cao nhất là `NO_NEW_ISSUES`; cả hai điều được viết rõ trong rulebook.

## Non-goals

- Phát hành công khai, cấp license, đưa lên registry.
- Chứng nhận tuân thủ WCAG hay chứng nhận bảo mật.
- Source adapter cho SCSS, Vue, Svelte, CSS-in-JS (file và biểu thức như vậy vẫn được đếm là chưa kiểm hoặc kiểm một phần, nên kết quả cao nhất là `PARTIAL`).
- Kiểm tự động cho native, kiểm bằng trình đọc màn hình và thiết bị thật.
- Viết lại CLI sang ngôn ngữ khác; điều phối quy trình làm việc của agent.
- Attestation nguồn gốc bản dựng.
- Cài BMAD vào repo này.

## Success signal

- Trên bản sao Chuẩn đích, một lượt `init` → `verify --scope full` → `update` → `rollback` → `uninstall` chạy xong với verify, sau khi ghi Baseline, trả `NO_NEW_ISSUES` hoặc `PARTIAL` trên ít nhất 95% File UI (không trả `PASS` khi còn khoảng miễn), 0 Customer file thay đổi, và mọi dòng PASS trong báo cáo xác minh chạy lại ra cùng kết quả.

## Assumptions

- Các ngưỡng số trong phần success là đề xuất của người soạn; danh sách đầy đủ ở PRD §11.
- Chủ sở hữu đã giao toàn quyền quyết định cho người soạn ở mọi cổng của quy trình.

## Open Questions

- Kiểm thật trên máy Windows ngoài CI có cần trước `beta.1` không?
