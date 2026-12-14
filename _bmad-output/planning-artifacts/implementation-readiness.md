---
title: Implementation Readiness — uxui-engineering v4 (epics.md)
created: 2026-12-11
updated: 2026-12-12
reviewer: reviewer độc lập (bước 4 Final Validation của bmad-create-epics-and-stories + Readiness Gate của bmad-sprint-planning)
inputs:
  - _bmad-output/planning-artifacts/epics.md (13 epic; bản reviewer đọc ở cổng có 110 story, bản hiện tại có 129 story)
  - _bmad-output/planning-artifacts/prds/prd-uxui-engineering-2026-12-11/prd.md (đọc trọn)
  - _bmad-output/planning-artifacts/architecture/architecture-uxui-engineering-2026-12-11/ARCHITECTURE-SPINE.md (đọc trọn)
  - _bmad-output/specs/spec-uxui-engineering/SPEC.md
  - _bmad-output/implementation-artifacts/sprint-status.yaml
  - mã alpha.1 tại `a1e18fb`
---

# Implementation Readiness — uxui-engineering v4

## Hiện trạng sau audit độc lập ngày 2026-12-12

**Có thể trình duyệt Story 1.1. Chưa đủ bằng chứng mở R2 hoặc phát hành R1.** Cả 129 story còn ở `backlog`. Duyệt trước và sau từng story theo thứ tự trong `epics.md`. Phần này thay các kết luận lịch sử bên dưới. Bảng xếp mức rủi ro theo nội dung trước khi sửa.

### Phát hiện và tiêu chí đã sửa tại chỗ

| Mức | Vị trí | Sai lệch và ca kiểm cần có |
|---|---|---|
| P1 | FR-39, AD-19, 1.1, 1.9a | Chỉ chặn mục mở ở beta có thể cho R1 đi qua khi còn lỗi. Kiểm cộng dồn 18 / 28 / 28 / 36 ID theo §7.2. Xác nhận đúng mã alpha.1 trước khi coi assertion thất bại là bằng chứng. Tách `post-fix-only`. |
| P1 | FR-2, FR-8, 7.6 | Sửa Skill trước update làm mất điều kiện để rollback thành công. Đo riêng chuỗi thành công, hai ca bị chặn và ca ghi Baseline trên các bản sao độc lập. Kiểm hash sau từng bước, kể cả phần ngoài Managed block. |
| P1 | FR-11, FR-22, FR-53, AD-10, AD-13, 3.5, 5.4, 6.9b | Cấm đọc app ngoài phạm vi mâu thuẫn với quét toàn project. Tách tập quét và tập kết quả. Thử file `.ts` ngoài `sourceRoots`, index khác đĩa, file không đổi có lỗi, file bị loại và ca chỉ còn sweep. |
| P1 | AD-5, AD-13, 6.9, 7.4–7.5b | Issue ngoài mọi app có thể bị lọc mà không ghi khoảng miễn. Đếm phần chung đúng một lần. Kiểm ưu tiên `TOKEN_BRIDGE_ACTIVE` trước `BASELINE_NOT_EMPTY` và giữ `FAIL` khi strict từ chối ngoại lệ. |
| P1 | FR-22, SM-2, 6.2, 6.10b, 7.6 | Thu hẹp `sourceRoots` có thể biến 94/100 thành 94/94. Giữ mẫu số toàn project trước cấu hình. Sweep không thay thế adapter. |
| P1 | AD-21, 6.10a | Cache chỉ dựa vào file và cấu hình chung có thể giữ kết quả cũ khi đổi preset. Giới hạn cache ở phân tích cục bộ, so kết quả nóng và nguội khi đổi riêng đầu vào phụ thuộc. |
| P2 | AD-11, 6.2–6.3, 6.9b | 6.2 đòi parser của 6.3. Test hàm chọn trước rồi kiểm tích hợp ở 6.3. Tách ca nội suy tính được khỏi biến động, ca token giả lập khỏi bridge thật và kiểm `matchRule` trước khi loại trùng. |
| P2 | FR-20, FR-40, AD-18, 1.7, 1.9b, 10.1 | Phương án tải wheel đã có trong plan nhưng còn là câu hỏi mở ở spec. Kiểm hash độc lập trước khi cài và đối chiếu đủ Skill. Đồng bộ giới hạn file và dung sai có lý do. |
| P2 | Metadata và sprint | Sửa số story hiện hành và hướng dẫn thứ tự. Giữ nguyên khóa, tiêu đề, trạng thái và các số liệu lịch sử. |

### Điểm cần xác nhận khi duyệt story

- Ở 5.4 và 6.9b, đề xuất `appScope: null` cho Issue chung và `inheritedFromRun: true` khi app sạch phải hiển thị trạng thái lượt chưa đạt. Chỉ tính trạng thái lượt từ kết quả gốc. So sánh `profiles` trên cùng đầu vào, loại các trường biến động. Giữ yêu cầu verify chạy độc lập với Profile và kiểm các Check trái chiều khi dựng rulebook ở 12.1.
- Ở 6.9 và 7.5a, băm tự khai không chứng minh người duyệt. Baseline chỉ giới hạn nợ đã biết. `EXC-002` vẫn đòi kiểm tác động, test và tracking trước phát hành nội bộ. Token bridge đang dùng luôn chặn `PASS`. Nếu thiếu cặp contrast và không có Issue mới, kết quả tốt nhất là `PARTIAL`.
- Ở 6.10b và 7.6, phải có số đo thật trên bản sao Chuẩn đích. Tách lượt cấu hình ngoài trước Baseline khỏi lượt sau Baseline. Câu hỏi kiểm Windows ngoài CI trước beta vẫn mở ở PRD §10.

### Soát lại các sửa đổi của Codex (2026-12-12)

Một reviewer độc lập phân loại các thay đổi: 88 cải thiện đúng, 13 trung tính, 2 làm yếu điều kiện kiểm, 3 mâu thuẫn hoặc phụ thuộc story sau, 0 sai so với mã `a1e18fb`. Không có thay đổi nào mở lại đường `PASS` giả. Đã sửa tại chỗ: 5.4 so toàn Envelope với mọi giá trị `profiles`; 7.6 khác biệt `git status` do lượt đo gây ra là không đạt, xoá bản sao bằng một đường dẫn tuyệt đối; bỏ câu phụ thuộc Epic 7 ở 6.10a; ca `Page.stories.tsx` cho `FAIL` chuyển sang 6.3; SM-1 tính cộng dồn; sửa lỗi gõ ở 1.1.

### Bằng chứng của lượt này

- Đối chiếu `FND-001`, `EXC-001`, `EXC-002`, `EXC-003` với hợp đồng token, thứ tự ưu tiên và ngoại lệ. Dùng `INT-002`, `SEC-005`, `REC-002` để soát bảo vệ thao tác ghi và khôi phục. `SEC-004` về phiên đăng nhập nằm ngoài phạm vi CLI này. Không đổi Rule hay miễn MUST.

- Đối chiếu cấu trúc bằng script tạm trên chính sáu file. 13 epic, 129 story, 626 nhóm Given/When/Then, 129 khóa story đúng thứ tự và slug. Đủ 58/58 FR trong epic phụ trách, 25/25 AD được dẫn và 36/36 ID tối thiểu có mặt ở `Covers`. Đây là độ phủ tham chiếu. Việc đóng lỗi cần bằng chứng ở 1.1.
- Mã gốc `a1e18fb` trên macOS, Python 3.13.17. `uxui verify --package --json` exit 0, run `run-f3fa874acd57`, 127 Rule, 359 token, 1.092 phép kiểm contrast. `pytest tests/test_v4_suite.py -p no:cacheprovider` exit 0, 12/12. `uxui doctor --json` exit 1 (`UNINITIALIZED`), verify consumer `changed` và `full` exit 2 (`MISSING_CONFIG`). Không khởi tạo Framework làm Consumer.
- `NOT_RUN` cho các AC tương lai, đo Chuẩn đích, cài Host thật, CI đa hệ điều hành và phát hành. Không kiểm lại phiên bản bên ngoài. Bản Gemini và báo cáo nháp dùng để truy vết, không sửa.

## Lịch sử lượt soát 7–10 (2026-12-12)

- 129 story (thêm 6.9b «Sweep Raw Literals Across Every Code File»); `sprint-status.yaml` khớp 129 khoá; spine lint 0.
- Quyết định mới: `--release` chỉ ở gốc git và chỉ với `--scope full` (chủ repo chọn); `--scope changed|staged` không bao giờ `PASS`; `.svg` đứng riêng là asset được đếm; Pin Runtime cũ chỉ cảnh báo; verify không phụ thuộc Profile; Check quét giá trị thô toàn repo (6.9b) làm lớp chặn cuối.
- Lượt soát 10 (độc lập): 0 critical; 4 high đều ở 6.9b và đã sửa. Thay đổi của lượt 10/10b (luật quét, verify không phụ thuộc Profile) chưa được soát độc lập.
- Bắt đầu được: Epic 1–5, Epic 6 trừ 6.9b/6.10b, Epic 7 tới 7.5a, Epic 8–13. Trước khi làm 6.9b, 6.10b, 7.5b, 7.6: soát lại 6.9b và các story liên quan tới Profile.

## Lịch sử ghi chú sau audit độc lập và các lượt soát lại (2026-12-11)

Tại thời điểm lượt này, các số liệu dưới đây thay cho những lượt trước đó.

- Một reviewer ngoài (Gemini) audit bộ tài liệu và ghi 54 phát hiện `SPA-01…SPA-54` vào `spec-plan-audit-2026-12-11.md`, verdict NO-GO. Đối chiếu với mã `a1e18fb` cho thấy không phát hiện nào sai hẳn; một số chỉ đúng một phần. Cả 54 đã được xử lý trong spine, PRD, SPEC và các story.
- Ba reviewer độc lập soát lại theo R1, R2, R3–R4 (báo cáo lưu ngoài repo). Họ xác nhận không còn phát hiện `SPA` nào chưa đóng và tìm thêm các mâu thuẫn mới do việc sửa gây ra; các mục mức critical, high và medium đã được sửa ở lượt hai và lượt khớp cuối.
- Chủ sở hữu phản đối lần hai việc người soạn tự nới nghĩa `PASS` (repo dùng Token bridge đạt `PASS` khi một phần cặp contrast chưa được kiểm). Đã bỏ. Nguyên tắc áp cho toàn bộ: phần chưa kiểm ra `PARTIAL`, nhân nhượng ra `NO_NEW_ISSUES`, không có ngưỡng hay cấu hình nào cho qua.
- Định nghĩa hiện hành: `PASS` = mọi Check tầng `static` áp dụng cho các App scope được chọn đã chạy trên mọi File UI trong phạm vi, không có Issue và không có khoảng miễn. Bảy khoảng miễn: `EXTERNAL_CONFIG`, `CHECKS_DISABLED`, `SCOPE_EXCLUDED`, `TOKEN_BRIDGE_UNAPPROVED`, `TOKEN_BRIDGE_ACTIVE`, `BASELINE_NOT_EMPTY`, `EXCEPTIONS_ACTIVE`.
- Chủ sở hữu quyết trực tiếp ngày 2026-12-12: repo dùng Token bridge không bao giờ nhận `PASS`; kết quả cao nhất là `NO_NEW_ISSUES` với `TOKEN_BRIDGE_ACTIVE`.
- Một reviewer độc lập thứ tư đóng vai người muốn lấy `PASS` giả trên văn bản sau lượt khớp: 23 đường đã bị chặn, 15 đường còn mở (6 high, 8 medium, 1 nhóm low). 14 đường đã được sửa ở lượt cuối; đường còn lại (phê duyệt Token bridge do repo tự khai) được đóng bằng quyết định trên. Lượt sửa cuối này chưa qua reviewer độc lập.
- Số liệu hiện tại: 13 epic, 128 story. Story tách hoặc thêm so với bản 121 story: `1.2b` mới (tách `tokens` và `rules`), `1.2b` cũ thành `1.2c`; `3.4` thành `3.4a`, `3.4b`; `7.3` thành `7.3a`, `7.3b`; `7.5` thành `7.5a`, `7.5b`; `12.13` thành `12.13a`…`12.13d`. Story 5.5 và 13.4 đổi tiêu đề.
- Đã kiểm bằng script: 128 story đúng định dạng (3–6 nhóm Given, tiêu đề duy nhất, dòng Covers), 58/58 FR có story trong đúng epic, `sprint-status.yaml` hợp lệ, lint spine 0 phát hiện.
- Chưa làm: chạy thử bất kỳ story nào; mọi kết luận về hành vi mã alpha.1 dựa trên đọc mã, không chạy lại test.

## Ghi chú của người điều phối sau cổng (2026-12-11)

Sau khi cổng đạt PASS ở lượt 3, chủ sở hữu bác một quyết định của người soạn: Baseline và Token bridge đã cho phép verify trả `PASS` trên Chuẩn đích, làm chữ PASS mất nghĩa «đạt chuẩn rulebook». Đã sửa PRD §3, FR-51, FR-52, FR-54, FR-57, SM-2, §6; spine AD-5; SPEC CAP-6; và các story 3.4, 3.6, 5.5, 6.10b, 7.1a, 7.1b, 7.2, 7.3, 7.5, 7.6.

- `PASS` chỉ còn một nghĩa: không Issue nào, Baseline rỗng, không Check bị tắt, và Token bridge (nếu dùng) đã được phê duyệt.
- Quyết định tiếp theo cùng ngày, theo uỷ quyền của chủ sở hữu: rulebook công nhận token khai trong Token bridge đã được phê duyệt (người sở hữu và người duyệt khác nhau, có ngày duyệt, chỉ ánh xạ tới vai trò semantic hoặc component) là đạt Rule `FND-001`, vì Rule này yêu cầu «token đã được phê duyệt» chứ không yêu cầu tiền tố `--ds-*`. Story 7.1 được tách thành 7.1a và 7.1b; 7.1b viết rõ điều này vào văn bản `FND-001`, `AGENTS.md` và Managed block. Tổng số story: 121.
- Trạng thái mới `NO_NEW_ISSUES` (exit 0; với `--release` là exit 1) kèm `conformanceGaps` cho lượt còn khoảng miễn.
- Thay đổi này chưa qua reviewer độc lập. Đã kiểm bằng script: 121 story đúng định dạng, 58/58 FR có story trong đúng epic, không còn chữ `PASS` nào đi cùng Baseline, Token bridge hay Check bị tắt ngoài các câu khẳng định «không bao giờ PASS».
- Các lượt 1–3 bên dưới phản ánh trạng thái trước thay đổi này.

## Lượt 3 (xác nhận cuối)

Phạm vi: chỉ kiểm tám điểm còn mở sau lượt 2. Đầu vào là `epics.md` (120 story) và `ARCHITECTURE-SPINE.md` bản hiện tại. Không soát lại toàn bộ.

### Verdict cuối

**PASS.** Cả tám điểm đều đạt. Developer có thể thi công mà không phải tự đặt quyết định nào chưa được ghi. Còn ba lưu ý nhỏ cho người thi công, ghi bên dưới. Không lưu ý nào chặn sprint planning.

### Trạng thái tám điểm

| ID | Trạng thái | Bằng chứng |
|---|---|---|
| RD-36 | ĐẠT | Sơ đồ AD-1 có `tools --> tokens` và `tools --> rules` |
| RD-37 | ĐẠT | Sơ đồ AD-1 có `context --> tokens`. AD-9 có câu «Bảng Source adapter → đuôi file cũng nằm trong module mặc định đó, để `verify` và `context` cùng đọc» |
| RD-06 | ĐẠT | Story 12.1: `tools/build_rule_index.py` → hàm thuần của `rules` nay đi qua cạnh `tools → rules` hợp lệ. Story 12.1 và 12.13 giữ «`release` không import `verify`» |
| RD-24 | ĐẠT | Story 3.3: «`LOCK_MISSING` chỉ dùng cho `verify --release`, còn Lệnh ghi trên thư mục chưa cài dùng `UNINITIALIZED`, và ranh giới này được ghi trong `kernel/CLAUDE.md`» |
| RD-35 | ĐẠT | Story 1.1: «so không phân biệt hoa thường và bỏ qua `-`, `_`; ví dụ `test_TP_01_…`, `test_tp01_…` và `test_e2e_05_…` đều hợp lệ» |
| RD-38 | ĐẠT | Có `### Story 2.10a: Guard Reinstall Against Downgrade and Version Drift` và `### Story 2.10b: Check Runtime Trust Before Installing` |
| RD-39 | ĐẠT | AD-5 và Story 1.2a: «Mã chỉ là cảnh báo hoặc finding của `doctor` được khai loại `warning` hoặc `finding` trong cùng enum và không mang exit code» |
| RD-40 | ĐẠT | Story 8.2: `WORKFLOW_CONTRACT_INVALID`, `ERROR`, exit 2. Story 6.8: `PATH_BOUNDARY_DENIED` (mã đã có từ alpha.1), `ERROR`, exit 2 |

### Lưu ý còn mở cho người thi công (không chặn)

1. Story 3.3 (dòng 1329 và 1332) vẫn ghi «từ Story 2.10» và «của Story 2.10». Sau khi tách, cả hai chỗ phải hiểu là Story 2.10b, vì Trust catalog và hàm tin cậy nằm ở đó. `bmad-create-story` nên sửa chữ này khi dựng spec của 3.3.
2. Story 5.8 và 7.1 chưa nhắc lại cách đi mà spine đã chốt. Khi thi công, `doctor` đọc bảng Source adapter → đuôi file từ module mặc định của `config` (AD-9). Danh sách vai trò Token bridge chưa ánh xạ lấy qua barrel `tokens` (cạnh `context → tokens`). Không import `verify`.
3. Ở alpha.1, `PATH_BOUNDARY_DENIED` chỉ xuất hiện trong MCP (`uxui_cli/mcp_server.py:216`) với exit mặc định. Khi nạp mã này vào enum ở Story 1.2a với `ERROR`/exit 2, cần một dòng changelog nêu rằng mã nay là hợp đồng CLI. Phía MCP giữ nguyên dạng `isError`. Làm vậy để đúng luật «không đổi nghĩa mã đã phát hành» của AD-5.

---

## Lượt 2 (sau khi sửa)

Đầu vào lượt 2: `epics.md` bản đã sửa (119 story, có các story tách 1.2a/b, 1.6a/b, 1.9a/b, 2.1a/b/c, 2.6a/b/c, 4.1a/b, 6.10a/b), spine đã vá (AD-1 với `context` sở hữu `status`/`doctor` và cạnh `context → lifecycle.inspect`; AD-9 với đường dẫn dưới `paths.*`; AD-5 và PRD §3 có trạng thái `ERROR`), PRD đã vá FR-10, FR-17, FR-48. Sơ đồ AD-1 được đối chiếu từng cạnh với AC (spine dòng 41–73).

### Verdict lượt 2

**CONCERNS. Gần đạt PASS.** 32/34 phát hiện lượt 1 đã xử lý. Một phát hiện xử lý một phần, một phát hiện chưa xử lý. Lượt 2 có 6 phát hiện mới, đánh số RD-35…RD-40. Hai trong số đó ở mức high. Cả hai cùng một dạng: AC đòi một cạnh import mà sơ đồ AD-1 đã vá vẫn không có (`tools → tokens`/`rules`; `context → tokens`/`verify`). Test AST của Story 1.2a sẽ chặn, nên dev phải tự chọn giữa phá sơ đồ và tự đặt đường đi. Mỗi lỗi sửa bằng một dòng trong spine (qua `bmad-correct-course`) cộng một cụm chữ AC.

Kết luận: sửa RD-36 và RD-37 là đạt PASS. Các mục còn lại (medium, low) sửa được lúc `bmad-create-story` dựng spec từng story.

Không có phụ thuộc tiến mới do việc tách story. Đã kiểm từng chuỗi:
- 1.2a → 1.2b → 1.6a → 1.6b
- 2.1a → 2.1b → 2.1c → 2.2
- 2.6a → 2.6b → 2.6c
- 4.1a → 4.1b
- 6.10a → 6.10b

Không còn tham chiếu nào tới số story cũ chưa tách. Các cụm số khớp mẫu tìm kiếm ở dòng 2957, 3124 và 3507 là số phiên bản CycloneDX và số tiêu chí WCAG, không phải số story. Bảy câu nhắc story đứng sau, tức các câu nêu ranh giới (1399, 1921, 2733, 2736, 1100…), đều không phải điều kiện hoàn thành.

### Bảng xử lý RD-01…RD-34

| ID | Trạng thái | Bằng chứng / chỗ còn hở |
|---|---|---|
| RD-01 | ĐÃ XỬ LÝ | 1.2a: «`kernel` có enum Reason code, mỗi mã khai đúng một trạng thái và một exit code… mọi Reason code của alpha.1 được nạp sẵn»; 3.4: «đã có từ Story 1.2a; story này chỉ thêm…» |
| RD-02 | ĐÃ XỬ LÝ | 1.5: «`RELEASE_VERSION_MISMATCH` (trạng thái `ERROR`, exit 2…); `VERSION_MISMATCH` giữ exit 4 cho `install`» |
| RD-03 | ĐÃ XỬ LÝ | 2.10: «chứa digest Runtime của `4.0.0-alpha.1`» và «workflow fail nếu Trust catalog của chính commit đó không chứa digest Runtime của X» |
| RD-04 | ĐÃ XỬ LÝ | 1.9b: «kiểm SHA-256 của file wheel… rồi mới `pip install`»; 10.1 (dòng 2952): «`pip install --require-hashes -r` file xuất lockfile» |
| RD-05 | ĐÃ XỬ LÝ | Spine AD-1 «`status` và `doctor` là hàm dịch vụ của `context`»; 4.1a, 4.1b, 5.8, 8.6 gọi hàm của `context`. Phần còn hở về cạnh import của `doctor` được tách thành RD-37 |
| RD-06 | MỘT PHẦN | 12.1 và 12.13 đã có «`release` không import `verify`». Nhưng 12.1 vẫn viết `tools/build_rule_index.py` «truyền chúng… vào hàm thuần dựng chỉ mục của `rules`», tức cạnh `tools → rules`, cạnh mà sơ đồ chỉ cho `tools → release`, `verify`, `hosts`. Xem RD-36 |
| RD-07 | ĐÃ XỬ LÝ | 3.3: «mọi module trong `uxui_cli/` ngoài `frameworkdata` (cả module phẳng còn lại…)» |
| RD-08 | ĐÃ XỬ LÝ | 3.5: «nằm ngoài `sourceRoots` của cấu hình»; 3.6: «Rule không thuộc Profile trong cấu hình»; 5.1: «hàm này thay phép so `sourceRoots` của Story 3.5 và 3.6» |
| RD-09 | ĐÃ XỬ LÝ | 1.3: thêm `.gitattributes` và test so hash blob trong job Windows; 10.2: «`.gitattributes` do Story 1.3 thêm» |
| RD-10 | ĐÃ XỬ LÝ | 2.12, 5.1: «`CONFIG_INVALID` cho mọi lỗi schema cấu hình… `INVALID_INPUT` chỉ dùng cho tham số CLI sai» |
| RD-11 | ĐÃ XỬ LÝ | 3.6: «nằm trong `checksNotApplicable`…»; 5.5: «`checksDisabled` chỉ gồm Check tắt bằng cấu hình» |
| RD-12 | ĐÃ XỬ LÝ | 5.1: «`paths` (`root`, `baseline`, `tokenBridge`, `exceptions`, `performanceBudget`, `supportMatrix`)… không có khoá gốc `tokenBridge` hay `baseline`»; 7.1: override «chỉ khai trong file Token bridge» |
| RD-13 | ĐÃ XỬ LÝ | 9.1: «`context` gọi hàm này; `mcp` và `cli` đi qua hàm dịch vụ của `context`» |
| RD-14 | ĐÃ XỬ LÝ | 6.1: «việc sinh metadata Rule… thuộc Story 12.1»; 12.1: «story này là nơi duy nhất sinh metadata Check ↔ Rule» |
| RD-15 | ĐÃ XỬ LÝ | 8.9: file kết quả JSON, dòng sửa tay ở R2; 10.3: «generator này là generator duy nhất của `docs/compatibility.md`» |
| RD-16 | ĐÃ XỬ LÝ | 3.2: «fixture autouse… vá `socket.socket`… chỉ test của `check-update` được miễn» |
| RD-17 | ĐÃ XỬ LÝ | Schema cho Artifact manifest (1.6a), Trust catalog (2.10), mô tả Backup slot (2.9), Baseline (7.4, kèm `BASELINE_INVALID`), chỉ mục Rule (12.1) |
| RD-18 | ĐÃ XỬ LÝ | Spine AD-5 và PRD §3 có `ERROR`; 1.2a, 3.4: «mã exit 2 hoặc exit 5 mang trạng thái `ERROR`… không tham gia thứ tự gộp»; mọi AC exit 2/5 đã ghi `ERROR` |
| RD-19 | ĐÃ XỬ LÝ | 7.6: «`PASS`, hoặc `PARTIAL` mà mọi Reason code thuộc nhóm phần chưa kiểm được liệt kê…»; 6.10b chấp nhận `PASS`/`FAIL`/`PARTIAL` |
| RD-20 | ĐÃ XỬ LÝ | 1.1: «chỉ gọi CLI qua helper `sys.executable`… không import module nào của `uxui_cli` ngoài `uxui_cli.main`» và biến môi trường cho gốc dữ liệu tại `baselineCommit` |
| RD-21 | ĐÃ XỬ LÝ | Tách 1.6, 1.9, 2.1, 2.6, 6.10; mỗi phần giữ AC «hành vi không đổi» hoặc so Envelope và hash |
| RD-22 | ĐÃ XỬ LÝ | 2.11: `ARCHIVE_DUPLICATE_CASEFOLD` «mã alpha.1, giữ nghĩa cũ»; 8.7: `MODIFIED_MANAGED_BLOCK` «mã alpha.1, giữ nguyên nghĩa» |
| RD-23 | ĐÃ XỬ LÝ | 8.2: «JSON Schema khai `mode` là enum `read-only`, `write`, `explicit-write`»; ví dụ đổi sang `explicit-write` |
| RD-24 | CHƯA | Không AC nào ghi ranh giới `LOCK_MISSING` (3.3) và `UNINITIALIZED` (2.8, 2.13). Câu bổ sung cho Story 3.3: «**And** `LOCK_MISSING` chỉ dùng cho lệnh chỉ đọc `verify --release`; Lệnh ghi trên thư mục chưa cài dùng `UNINITIALIZED`; ranh giới này được ghi trong `kernel/CLAUDE.md`» |
| RD-25 | ĐÃ XỬ LÝ | 10.4: «`uxui_cli/main.py` được tách vào package `uxui_cli/cli/` (barrel, `CLAUDE.md`)» |
| RD-26 | ĐÃ XỬ LÝ | 6.10b: `uxui status` p95 ≤ 2 giây; 3.4: cờ chung `--verbose`, không ghi file log |
| RD-27 | ĐÃ XỬ LÝ | 3.3: «giá trị `null` này được khai trong schema Envelope của `kernel` và ghi vào changelog» |
| RD-28 | ĐÃ XỬ LÝ | 7.1 khai `density`; 7.2 có AC phân giải `--row-height` theo density `coarse` |
| RD-29 | ĐÃ XỬ LÝ | `LOCK_SYSTEM_ERROR` exit 5 (2.6c), `HOOK_TIMEOUT` exit 0 không chặn (11.5), `--allow-dirty` (1.8), `--allow-untrusted-runtime` (2.10). Phần trạng thái enum của `HOOK_TIMEOUT` xem RD-39 |
| RD-30 | ĐÃ XỬ LÝ | 1.2a: «danh sách chuyển tiếp được track; mỗi story dời mã gỡ dòng tương ứng» |
| RD-31 | ĐÃ XỬ LÝ | 10.3: «trạng thái theo bảng PRD §3 cộng `SCHEMA_ONLY` cho Host adapter (FR-29)» |
| RD-32 | ĐÃ XỬ LÝ | Nhãn «kiểm bằng người duyệt» ở 1.9b, 5.2, 5.7, 6.10b, 7.6, 11.6, 12.7–12.12. Story 10.7 không gắn nhãn nhưng có test phân tích bảng nên kiểm được bằng máy |
| RD-33 | ĐÃ XỬ LÝ | 2.2: «`classify` nhận tập đường dẫn `seeded` từ tham số… không chứa danh sách đường dẫn cứng»; 2.3 chuyển sang mục `seeded` |
| RD-34 | ĐÃ XỬ LÝ | 7.1: «Token bridge rỗng hợp lệ schema, có khoá `$comment`» |

Tổng: ĐÃ XỬ LÝ 32, MỘT PHẦN 1 (RD-06), CHƯA 1 (RD-24).

### Phát hiện mới lượt 2

| ID | Mức | Loại | Story/Epic | Vấn đề | Sửa nhỏ nhất |
|---|---|---|---|---|---|
| RD-36 | high | D | 3.1, 6.8, 12.1, 1.3 (spine AD-1) | Sơ đồ đã vá chỉ có `tools → release`, `tools → verify`, `tools → hosts`, và ghi «Không có mũi tên nào khác». Vậy mà 3.1 cho `tools/build_tokens.py` «gọi hàm dịch vụ trong barrel của package» `tokens`. 6.8 có generator sinh đầu ra mẫu từ `tokens`. 12.1 cho `tools/build_rule_index.py` truyền dữ liệu vào hàm của `rules`. Test AST của 1.2a quét cả `tools/` nên sẽ fail ở cả ba story. Đây là phần còn hở của RD-06. | Spine AD-1 (`bmad-correct-course`): thêm `tools --> tokens` và `tools --> rules`. Generator lúc build không nằm trong Bản cài CLI, nên hai cạnh này không phá chiều một chiều. Nếu không muốn thêm cạnh thì sửa AC 3.1: «`tools/build_tokens.py` gọi hàm dựng token qua barrel `release`», và 12.1: «`tools/build_rule_index.py` gọi một hàm của barrel `verify`; hàm đó gọi hàm dựng chỉ mục của `rules` (cạnh `verify → rules`)». |
| RD-37 | high | D/G | 5.8, 7.1 (spine AD-1) | `doctor` nay là dịch vụ của `context`, và `context` chỉ được import `rules`, `config`, `hosts`, `lifecycle.inspect`. Nhưng 5.8 đòi `doctor` báo `ADAPTER_UNUSABLE` (cần bảng Source adapter → đuôi file, hiện nằm phía `verify`). 7.1 đòi `doctor --json` «liệt kê từng vai trò chưa có ánh xạ» của Token bridge, mà schema và phân giải Token bridge thuộc `tokens`. Không có cạnh `context → verify` hay `context → tokens`, nên dev phải phá AD-1 hoặc tự đặt chỗ cho hai bảng đó. | Spine AD-1: thêm `context --> tokens`. Không tạo vòng, vì `tokens` chỉ import `config`. Story 5.8 thêm: «**And** bảng Source adapter → đuôi file được khai trong module mặc định của `config` (khoá `adapters`); `verify` và `context` cùng đọc bảng đó, `context` không import `verify`». Story 7.1, AC `doctor`: «danh sách vai trò chưa ánh xạ do hàm thuần của `tokens` trả, và dịch vụ `doctor` của `context` gọi hàm đó qua barrel». |
| RD-35 | medium | B | 1.1 vs 3.2, 3.5, 4.2, 4.3, 12.1, 12.13 | Story 1.1 bắt test kiểm sổ fail khi «tên test không chứa ID của mục (dạng gạch dưới, ví dụ `test_TP_01_…`)». Nhưng nhiều story đặt tên kiểu khác: `test_mv01_runtime_script_never_executed`, `test_mv02_tp02_…`, `test_mv03_…`, `test_mv05_…`, `test_e2e_05_…`, `test_ct_03_…`. Theo đúng luật 1.1, các test này làm test kiểm sổ fail. Trong khi đó 1.8 viết `test_MV_06_…`. Hai quy ước tên cho cùng một thứ. | Story 1.1, AC thứ hai: «tên test chứa ID của mục khi so không phân biệt hoa thường và bỏ mọi `-` và `_` (ví dụ `MV-01` khớp `test_MV_01_…` và `test_mv01_…`)». Cách khác là đổi tên test ở sáu story theo dạng `test_MV_01_…`. |
| RD-38 | medium | F | 2.10 | Story 2.10 nay có sáu nhóm AC thuộc bốn concern: (1) chốt hạ phiên bản, major và Kênh cho `init`/`install` chạy lại, cộng no-op; (2) `VERSION_MISMATCH` và `INVALID_INPUT` của `--version`; (3) Trust catalog, hàm tin cậy và cờ `--allow-untrusted-runtime`; (4) nạp sẵn digest alpha.1, sửa workflow phát hành và test chéo hai bản phát hành. Phần (4) đụng `.github/workflows/` và fixture của 1.8, khác hẳn planner. Gom lại thì quá một phiên dev agent. | Tách theo quy ước hậu tố: 2.10a gồm (1) và (2), giữ `LC-04`; 2.10b gồm (3) và (4), giữ `LC-13` và «Epic 3 dùng lại, không tạo bản thứ hai». Câu tham chiếu «Story 2.10» trong 3.3 đổi thành «Story 2.10b». |
| RD-39 | medium | G | 1.2a vs 5.6, 5.8, 6.3, 8.4, 8.6, 11.5 | Test của 1.2a «fail khi một mã thiếu trạng thái hoặc exit code». Nhưng có cả nhóm mã chỉ là cảnh báo hoặc finding của `doctor`, AD-5 và PRD §3 không gán trạng thái nào: `TARGET_GITIGNORED`, `PARSE_ERROR_RECOVERED`, `HOOK_TIMEOUT` (exit 0 kèm cảnh báo), `ADAPTER_UNUSABLE`, `HOST_NOT_AVAILABLE`, `DUPLICATE_SKILL_SOURCE`, `CLI_NOT_RESOLVABLE` (finding, nhưng trình khởi chạy lại trả exit 3). Dev phải tự gán trạng thái. | Story 1.2a, AC thứ hai: «**And** mã chỉ dùng làm cảnh báo hoặc finding của `doctor` khai loại `warning` hoặc `finding` thay cho trạng thái, không có exit code, và test chấp nhận hai loại này; `CLI_NOT_RESOLVABLE` là `finding`, còn exit 3 của trình khởi chạy (8.6) nằm ngoài enum vì trình khởi chạy không phải mã Python». |
| RD-40 | low | G | 8.2, 6.8 | Còn hai mã chưa đặt tên. 8.2: Hợp đồng workflow sai schema làm generator dừng «với Reason code và exit khác 0». 6.8: `--out` ngoài gốc project hoặc trỏ vào `vendor/rulebook/` → `ERROR` exit 2, không nêu mã. | 8.2: «generator dừng với Reason code `WORKFLOW_CONTRACT_INVALID`, trạng thái `ERROR`, exit 2». 6.8: «…dừng với trạng thái `ERROR`, exit 2, Reason code `PATH_BOUNDARY_DENIED` (mã alpha.1)». |

Soát Reason code mới thêm, không thấy trùng nghĩa hay lệch exit:
- `RELEASE_VERSION_MISMATCH` (ERROR/2) tách hẳn khỏi `VERSION_MISMATCH` (4).
- `LOCK_SYSTEM_ERROR` (ERROR/5) khác `CONCURRENT_LOCK` (4), và AC 2.6c cấm báo nhầm.
- `CONFIG_INVALID`, `EXCEPTION_INVALID`, `TOKEN_BRIDGE_INVALID`, `BASELINE_INVALID` đều là ERROR/2, mỗi mã cho đúng một loại file. Đây là một họ mã nhất quán, không phải hai tên cho một thứ.
- `INCOMPLETE_TRANSACTION` cho cùng BLOCKED/4 ở 2.8 và 3.8.
- Riêng `CLI_NOT_RESOLVABLE` cần ghi loại như RD-39.

### Skill xử lý lượt 2

| Phát hiện | Skill |
|---|---|
| RD-36, RD-37 (cạnh AD-1) | `bmad-correct-course` sửa spine, rồi `bmad-create-epics-and-stories` sửa cụm chữ AC |
| RD-06 (theo RD-36), RD-24, RD-35, RD-38, RD-39, RD-40 | `bmad-create-epics-and-stories` |

---

## Lượt 1 (bản gốc, giữ làm lịch sử)

## Verdict

**CONCERNS.**

Câu hỏi của gate: một developer có thi công được các epic này mà không phải tự bịa quyết định chưa được ghi ở đâu không? Câu trả lời: **phần lớn được, trừ sáu chỗ (mức high)**. Ở các chỗ đó, AC đòi một thứ chỉ có ở story sau, hai epic gán hai exit code cho cùng một Reason code, hoặc AC buộc dev phá sơ đồ import AD-1 hay tự quyết nơi đặt một dịch vụ. Không chỗ nào cần dựng lại epic. Mọi phát hiện đều sửa được bằng cách đổi chữ AC hoặc chuyển một AC sang story khác. Hai phát hiện (RD-05, RD-18) cần chủ sở hữu hoặc kiến trúc quyết, nên chuyển qua `bmad-correct-course`. Không phát hiện nào ở mức critical.

Những điểm đã đạt (đã kiểm, không cần làm lại):

- 58/58 FR có story trong đúng epic. Lấy mẫu «Hệ quả kiểm được» theo từng FR (mục E bên dưới): gần như mọi exit code, Reason code và ngưỡng số của PRD đều có AC giữ đúng giá trị.
- Không có starter template (brownfield) và không có CSDL nên không cần kiểm hai mục này. Package mới được dựng ở story đầu tiên cần đến nó.
- Thứ tự bắt buộc của PRD §7 được giữ: FR-19 đi trước FR-10 (Epic 1 trước Epic 3); FR-38 đi trước mọi sửa đường verify (Story 1.3, 1.4 đi trước Epic 3); FR-56 đi trước FR-26, FR-30, FR-32 (Story 8.2 đi trước 8.3, 8.7 và Epic 9).
- Mỗi epic mang giá trị cho một vai người dùng (Minh, Lan, Quân, agent). Epic 1 và Epic 10 nặng tính kỹ thuật nhưng có người hưởng là người bảo trì và người rà soát (UJ-3, UJ-4), nên chấp nhận được.
- Bốn story dời mã có chủ đích (2.1, 3.1, 4.1, 8.1) đều khoá hành vi bằng so Envelope và hash trước/sau, khớp ràng buộc «sửa lỗi tối thiểu, tái cấu trúc thành story riêng» của PRD §6.

## Tổng hợp theo mức

| Mức | Số phát hiện |
|---|---|
| critical | 0 |
| high | 6 |
| medium | 15 |
| low | 13 |

Loại: A phụ thuộc tiến ngầm; B hai tên một thứ hoặc một tên hai thứ; C trùng việc hoặc thiếu việc spine giao; D vi phạm spine trong AC; E phủ «Hệ quả kiểm được»; F cấu trúc epic và cỡ story; G mâu thuẫn còn lại mà người thi công phải tự quyết.

## Phát hiện — high

| ID | Loại | Story/Epic | Vấn đề | Sửa nhỏ nhất |
|---|---|---|---|---|
| RD-01 | A | 1.2 → 3.4; mọi story Epic 1–2 dùng Reason code | AD-5 giao cho `kernel` enum Reason code (mỗi mã khai đúng một trạng thái và một exit code) và hàm duy nhất `exit_code(status, reason_code, release)`. Story 1.2 chỉ dựng «exit code 0–5, `UxuiError` và lớp con». Enum chỉ xuất hiện ở Story 3.4 («enum Reason code trong `kernel` sau story này»), và test của 3.4 chỉ duyệt «từng Reason code mà `verify` dùng». Trong khi đó Story 1.4, 1.5, 1.6, 1.8 và cả Epic 2 (khoảng 25 mã: `NON_UTF8_FILE`, `STALE_PLAN`, `UNTRUSTED_JOURNAL`, `ARCHIVE_PATH_CONFLICT`…) đã gán exit code trước đó. Hệ quả: các mã đó sinh theo kiểu ad hoc của alpha.1 (`ConflictError(reason_code=...)`) và không bao giờ được kiểm «một mã, một exit». RD-02 là ví dụ đã xảy ra. | Chuyển sang Story 1.2 một nhóm AC: «**Given** package `kernel` **When** story hoàn tất **Then** `kernel` có enum Reason code, mỗi mã khai đúng một trạng thái và một exit code, và hàm `exit_code(status, reason_code, release)` là nơi duy nhất ánh xạ sang exit code; mọi Reason code của alpha.1 được khai với exit code hiện hành **And** một test duyệt toàn bộ enum và fail khi một mã thiếu trạng thái hoặc exit code, hoặc khi mã nào ngoài `kernel` tự trả exit code». Ở Story 3.4, đổi «mà `verify` dùng» thành «trong enum». |
| RD-02 | B | 1.5 vs 2.10 (và alpha.1) | `VERSION_MISMATCH` có exit 2 ở Story 1.5 (`release build --version X`) nhưng exit 4 ở Story 2.10 (`install --version`, đúng FR-4). Alpha.1 đã phát hành mã này với `ConflictError`, tức exit 4 (`uxui_cli/lifecycle.py:722`). AD-5 cấm một mã có hai exit code và cấm đổi nghĩa mã đã phát hành. | Story 1.5, AC thứ tư: «**Then** lệnh dừng với Reason code `RELEASE_VERSION_MISMATCH`, exit 2, không tạo file nào trong thư mục ra». Quy ước spine cho phép thêm tiền tố miền khi trùng chữ. Nếu muốn giữ đúng chữ của FR-17 thì dùng `VERSION_MISMATCH` với exit 4. Ghi lựa chọn vào CHANGELOG. |
| RD-03 | C | thiếu story (AD-4); liên quan 1.9, 2.10 | AD-4 ghi «quy trình phát hành thêm digest của bản vừa phát hành» vào Trust catalog. Không story nào làm việc này: 2.10 chỉ tạo catalog và hàm kiểm, 1.9 làm workflow phát hành trước khi catalog tồn tại, còn 3.3 chỉ kiểm «chỉ thêm dòng». Cũng không story nào nạp sẵn digest Runtime của alpha.1 theo công thức AD-20. Hệ quả: khi Bản cài CLI được nâng mà Runtime chưa `update`, digest không còn bằng payload của CLI và không nằm trong catalog, nên mọi verify trả `BLOCKED UNTRUSTED_RUNTIME`. Repo alpha.1 chưa `update` cũng rơi vào ca này, trái NFR-5. | Thêm vào Story 2.10 hai AC: «**Given** Trust catalog lúc tạo **Then** nó chứa digest Runtime của `4.0.0-alpha.1`, tính bằng hàm digest của `frameworkdata` trên Release artifact alpha.1» và «**Given** commit phát hành phiên bản X **When** workflow phát hành chạy **Then** workflow fail nếu Trust catalog của chính commit đó không chứa digest Runtime của X; dòng mới được thêm bằng hàm của `frameworkdata` trước commit phát hành, không sửa dòng cũ **And** test: Consumer repo cài X, verify bằng Bản cài CLI X+1 (fixture hai bản phát hành của Story 1.8) cho `runtimeTrust` `catalog`». |
| RD-04 | A | 1.9 → 10.1 | Mẫu CI cho Consumer repo ở Story 1.9 cài bằng `pip install --require-hashes` với hash SHA-256 «của wheel». Ở chế độ `--require-hashes`, pip đòi hash cho mọi dependency bắc cầu (`tinycss2`, `jsonschema`…), tức cần file xuất lockfile có hash. File đó chỉ có ở Story 10.1 (R3). Viết như hiện tại thì AC không chạy được ở R1. Story 3.2 lại dựa vào «cơ chế mà Epic 1 đã chốt». | Story 1.9, AC cuối: «**Then** mẫu tải asset wheel bằng `gh release download` với token chỉ đọc, kiểm SHA-256 của file wheel so với giá trị ghi trong mẫu (bước kiểm fail khi lệch) rồi mới `pip install` file đó **And** cài với hash sai làm bước kiểm fail». Ở Story 10.1, thêm: «mẫu CI consumer chuyển sang `pip install --require-hashes -r` file xuất lockfile kèm wheel». |
| RD-05 | G/D | 4.1, 5.8, 8.6, 8.11 (AD-1, AD-17) | Story 4.1 đòi cả tám tool (gồm `uxui_status`, `uxui_doctor`) «gọi hàm dịch vụ trong barrel của miền, và lệnh CLI tương ứng gọi cùng hàm đó». Nhưng AD-1 đặt `status`/`doctor` ở tầng Vào («chỉ ghép kết quả»), và Story 5.8 ghi rõ finding của `doctor` «do `cli` ghép từ hàm của `context`, `config` và `hosts`». `mcp` không được import `cli`, cũng không được import `config` hay `lifecycle` ngoài `inspect`. Hệ quả: không có package miền nào được giao làm chủ dịch vụ `doctor`, và dev phải tự chọn giữa phá AD-1, phá AD-17, hoặc viết hai bản ghép. `uxui_status` đi qua `lifecycle.inspect` được, nên chỉ `doctor` vướng. | Cần quyết ở kiến trúc (`bmad-correct-course`). Có hai cách: (a) giao dịch vụ `doctor` cho một package miền và thêm cạnh vào sơ đồ AD-1; (b) Story 4.1 ghi: «`uxui_doctor` trả tập con chỉ đọc gồm finding của `lifecycle.inspect` và `hosts`; `doctor` đầy đủ chỉ có qua CLI; tài liệu MCP nêu khác biệt». Chưa quyết thì Story 4.1 chưa thi công được. |
| RD-06 | D | 12.1, 12.13 (cả 6.1) | Story 12.1 viết «generator chỉ mục Rule của `rules`» đọc khai báo Check của `verify`. Nhưng `rules` không được import `verify` (chiều cho phép là `verify` → `rules`). Story 12.1 và 12.13 còn đòi Verify gói (thuộc `release`, AD-15) đọc registry Check để báo Rule ID không tồn tại và tính tỷ lệ 25%, trong khi `release` không được import `verify`. Test AST của Story 1.2 sẽ chặn cả hai cách viết, nên dev phải tự tìm đường. | Story 12.1, AC đầu: «**When** `tools/build_rule_index.py` lấy khai báo Check qua barrel `verify` và gọi hàm thuần dựng chỉ mục của `rules` qua `verify` (cạnh `verify` → `rules`)». Thêm câu: «`cli` lấy registry Check từ barrel `verify` và truyền dưới dạng dữ liệu vào hàm Verify gói của `release`; `release` không import `verify`». Áp cùng câu cho Story 12.13. |

## Phát hiện — medium

| ID | Loại | Story/Epic | Vấn đề | Sửa nhỏ nhất |
|---|---|---|---|---|
| RD-07 | A | 3.3 → 4.1 | Test AST của Story 3.3 quét «mã của `verify`, `context`, `tokens`, `rules` và `mcp`». Nhưng package `context` và `mcp` chỉ được dựng ở Story 4.1. Ở thời điểm 3.3, alpha.1 vẫn là module phẳng `context.py`, `mcp_server.py`. | «**When** test duyệt AST mọi module trong `uxui_cli/` ngoài `frameworkdata` tìm chỗ mở file dưới `vendor/rulebook/` hoặc `uxui_cli/_data`» (bao cả module phẳng lẫn package sau này). |
| RD-08 | A | 3.5, 3.6 (R1) → 5.1 (R2) | Story 3.5 dùng `changedFilesOutsideAppScope` («file đổi không thuộc App scope nào»), Story 3.6 dùng «Profile của App scope». Hàm gán App scope và App scope ngầm cho cấu hình alpha.1 chỉ có ở Story 5.1. Đây đúng là rủi ro «story R1 lỡ dùng App scope» mà brief nêu. | Story 3.5: «file đổi nằm ngoài `sourceRoots` của cấu hình chỉ được đếm ở `changedFilesOutsideAppScope`». Story 3.6: «một Check có Rule không thuộc Profile trong cấu hình». Thêm câu vào Story 5.1: «hàm gán App scope thay phép so `sourceRoots` của 3.5 và 3.6; Envelope giữ nguyên tên trường». |
| RD-09 | A | 1.3, 1.8, 3.1, 6.1, 7.4 → 10.2 | AD-18 («repo ép LF qua thuộc tính git») gắn với FR-16, FR-20 của R1. Nhưng `.gitattributes` chỉ được thêm ở Story 10.2 (R3). `.github/workflows/verify.yml` hiện đã chạy `windows-latest`. Các AC so byte (generator «chạy hai lần cho cùng byte», 3.1 «không file nào lệch byte», golden facts ở 6.1/6.3, dấu vân tay xuyên hệ điều hành ở 7.4) sẽ lệch trên checkout CRLF của Windows. | Chuyển AC đầu của Story 10.2 (thêm `.gitattributes`, test so hash blob git với file trên đĩa) sang Story 1.3. Story 10.2 giữ phần ZIP và `SHA256SUMS`. |
| RD-10 | B | 2.12 vs 5.1, 5.5 (và 3.4) | Lỗi cấu hình mang ba tên: `INVALID_INPUT` (2.12, cấu hình là mảng, đã có trong alpha.1), `CONFIG_INVALID` (5.1, 5.5, schema sai), `MISSING_CONFIG` (3.4, mã alpha.1). Cả ba đều exit 2 nhưng không AC nào nói khi nào dùng mã nào. Dev phải tự chọn ranh giới. | Story 5.1: «lệnh dừng với exit 2 và Reason code `CONFIG_INVALID` cho mọi lỗi schema cấu hình, kể cả cấu hình không phải object». Story 2.12, AC cuối: đổi `INVALID_INPUT` thành `CONFIG_INVALID`. Giữ `INVALID_INPUT` cho tham số CLI sai, và ghi bảng ranh giới vào `kernel/CLAUDE.md`. |
| RD-11 | B | 3.6 vs 5.5 | `checksDisabled` mang hai nghĩa. Ở 3.6 nó gồm Check «có Rule không thuộc Profile». Ở 5.5 nó là Check người dùng tắt bằng cấu hình, kèm `reason` và `replacedBy`, và được đếm cho chỉ số đối trọng SM-C1. Gộp hai nghĩa làm SM-C1 phình theo Profile, và mục do Profile sinh không có `reason`/`replacedBy`. | Story 3.6: «một Check có Rule không thuộc Profile nằm trong `checksNotApplicable`, không nằm trong `checksRun` hay `checksDisabled`». Story 5.5 giữ `checksDisabled` cho Check tắt bằng cấu hình. |
| RD-12 | B | 5.1, 5.6, 7.1, 7.4, 6.9 vs AD-9 | AD-9 liệt kê các khoá gốc `tokenBridge` và `baseline`. Các story chỉ dùng `paths.tokenBridge`, `paths.baseline`, `paths.root`. Danh sách khoá của Story 5.1 thiếu `tokenBridge`, `baseline`, `lifecycle`, `mcp`, nhưng lại kể `verify` là khoá «thêm» dù 3.4 đã thêm. Đường dẫn sổ ngoại lệ, ngân sách hiệu năng và ma trận hỗ trợ chưa có tên khoá. Override Token bridge theo App scope có hai chỗ khai: `scopes` trong file Token bridge (7.1) và `scopes[i]` trong cấu hình (AD-9). | Story 5.1: «schema có các khoá `scopes`, `paths` (`root`, `baseline`, `tokenBridge`, `exceptions`, `performanceBudget`, `supportMatrix`), `projectRules`, `adapters`, `checks.<checkId>`; các khoá `verify`, `lifecycle`, `mcp` do Epic 2–4 thêm được giữ nguyên». Hỏi kiến trúc xem khoá gốc `tokenBridge`/`baseline` của AD-9 có phải chính là `paths.*` không, rồi sửa một trong hai nơi. Ở 7.1, ghi rõ override theo App scope chỉ khai trong file Token bridge. |
| RD-13 | D | 9.1 (cả 4.1 `uxui_rules`) | Story 9.1 viết «`context` và `mcp` gọi hàm này» (hàm so khớp của `rules`). Sơ đồ AD-1 không có cạnh `mcp` → `rules`. | «`context` gọi hàm này; `mcp` và `cli` đi qua hàm dịch vụ của `context` (AD-23)». |
| RD-14 | C | 6.1 vs 12.1 | Hai story cùng dựng một thứ: sinh metadata Check ↔ Rule từ khai báo Check và gỡ nguồn khai tay thứ hai. Story 6.1 viết «không còn nơi thứ hai khai ánh xạ này», còn Story 12.1 lại gỡ ánh xạ khai tay khỏi `governance/rule-metadata.json`. | Story 6.1 chỉ giữ «Check khai Rule ID trong module của nó; Check chạy theo khai báo đó». Chuyển phần sinh metadata và gỡ `rule-metadata.json` hoàn toàn sang 12.1, hoặc ngược lại. Mỗi việc chỉ thuộc một story. |
| RD-15 | C | 8.9 vs 10.3 (và 1.10) | Ba story đụng `docs/compatibility.md`. Story 8.9 sinh trạng thái Host adapter rồi test so với tài liệu. Story 10.3 có generator riêng sinh lại toàn bộ file. Story 1.10 sửa tay. AD-15 quy định mỗi sản phẩm sinh có đúng một generator. | Story 8.9: «trạng thái Host adapter ghi thành file kết quả JSON theo định dạng mà Story 10.3 sẽ đọc; ở R2, dòng Host adapter trong `docs/compatibility.md` được sửa tay theo file đó và test so khớp». Story 10.3 là generator duy nhất của tài liệu. |
| RD-16 | C | thiếu story (AD-2, NFR-2) | AD-2 yêu cầu «Bộ test chặn socket để giữ NFR-2». Không story nào dựng việc này. Story 11.7 chỉ khẳng định «không có kết nối mạng» cho test của chính nó. | Thêm vào Story 3.2: «**Given** fixture autouse vá `socket.socket` để ném lỗi **When** chạy toàn bộ bộ test của `uxui_cli` **Then** chỉ test của `check-update` được miễn, và mọi test khác pass». |
| RD-17 | C | thiếu AC (AD-22) | AD-22 đòi trường phiên bản schema và một JSON Schema cho từng file lưu trên đĩa. Các story có ghi việc này cho Lock, Ownership manifest, Journal, cấu hình, Token bridge, sổ ngoại lệ, Hợp đồng workflow, bảng từ khoá và Envelope. Chưa story nào ghi cho Artifact manifest, Trust catalog, mô tả Backup slot, Baseline và chỉ mục Rule. | Thêm một câu AC: vào 1.6 (Artifact manifest), 2.10 (Trust catalog), 2.9 (mô tả Backup slot), 7.4 (Baseline) và 12.1 (chỉ mục Rule): «file có trường phiên bản schema và JSON Schema do `<package sở hữu>` giữ; test kiểm file thật và một bản sai schema». |
| RD-18 | G | 1.5, 3.5, 5.4, 6.9, 7.1, 9.2, 2.9, 3.4 (PRD §3, AD-5) | AD-5 đòi mỗi Reason code «khai đúng một trạng thái». Nhưng bảng trạng thái ở PRD §3 không có trạng thái nào cho exit 2 (lỗi người dùng: `BASE_NOT_FOUND`, `UNKNOWN_APP_SCOPE`, `CONFIG_INVALID`, `EXCEPTION_INVALID`, `TOKEN_BRIDGE_INVALID`, `TASK_HINT_NO_MATCH`, `INVALID_SEMVER`…) hay exit 5 (`INTERNAL_ERROR`, `POSTCONDITION_FAILED`). Envelope của verify sẽ mang `status` gì trong các ca này? Dev phải tự đặt tên, trong khi alpha.1 dùng `ERROR`. | Chủ sở hữu hoặc kiến trúc quyết rồi ghi vào AD-5 và Story 1.2 (cùng chỗ với RD-01). Gợi ý: «mã exit 2 và exit 5 mang trạng thái `ERROR` của alpha.1; `ERROR` không tham gia thứ tự gộp vì lượt kiểm không chạy». |
| RD-19 | G | 7.6 (và 6.7, 7.2, 7.3, AD-5) | Story 7.6 đòi `PASS` trên bản sao Chuẩn đích. Nhưng 6.7, 7.2, 7.3 cho Check `NOT_RUN` khi gặp `TAILWIND_CONFIG_UNRESOLVED`, `TOKEN_UNRESOLVED` hay `TOKEN_ROLE_UNMAPPED`, và theo AD-5 engine quy phần chưa kiểm thành `PARTIAL`. Chỉ cần một preset dựng bằng hàm hay một vai trò chưa bridge là AC không đạt được. SM-2 chấp nhận `PARTIAL`, còn FR-52 thì ghi `PASS`. | Story 7.6: «**Then** trạng thái là `PASS`, hoặc `PARTIAL` mà mọi Reason code thuộc nhóm phần chưa kiểm được liệt kê trong ghi chú hoàn tất; không có `FAIL`, `NOT_RUN` hay `BLOCKED`; tỷ lệ File UI được kiểm ≥ 95%». Nếu bắt buộc `PASS` thì thêm bước bridge đủ vai trò vào Given. |
| RD-20 | G | 1.1 (ảnh hưởng mọi test hồi quy của Epic 2–13) | Job `audit-regression-proof` chạy test của PR trên mã `baselineCommit` và coi lỗi lúc thu thập là fail job. Như vậy mọi test trong sổ không được import module mới (`uxui_cli.kernel`, `lifecycle.classify`, `rules`…), vì trên alpha.1 import đó gây lỗi thu thập. Story 1.1 không ghi luật này, sáu tác giả epic sau không biết. Ngoài ra chưa rõ test chạy trên dữ liệu nào: dữ liệu của worktree baseline hay của PR. Với các test dữ liệu như CT-01, CT-04, CT-05, chạy trên dữ liệu của PR sẽ pass ngay ở mốc. | Thêm vào Story 1.1: «**And** test được sổ liệt kê chỉ gọi CLI qua helper `sys.executable` và đọc file; không import module nào của `uxui_cli` ngoài `uxui_cli.main` **And** trong job `audit-regression-proof`, gốc dữ liệu Framework mà test đọc là worktree tại `baselineCommit`, truyền qua một biến môi trường mà helper đọc». |
| RD-21 | F | 2.6, 6.10, 1.9, 2.1, 1.6 | Năm story quá cỡ cho một phiên dev agent. **2.6** gồm năm concern: đổi thứ tự đường ống, `STALE_PLAN`, đua 20 lần, hậu điều kiện và lùi, kiểm Backup slot, khoá Windows. **6.10** gồm engine đa tiến trình, cache 0700, benchmark 7.000 file và đo Chuẩn đích. **1.9** gồm ghim action, kiểm input, timeout/concurrency, pin pytest, chạy thật workflow phát hành và mẫu CI consumer. **2.1** dời 1.146 dòng sang bốn package mà vẫn giữ hash giống hệt. **1.6** thay mọi chỗ dùng `FRAMEWORK_ROOT` trong mọi module. | Tách: 2.6 thành (a) đường ống, khoá và `STALE_PLAN`, (b) hậu điều kiện và kiểm slot, (c) khoá Windows. 6.10 thành (a) đa tiến trình và cache, (b) benchmark và đo Chuẩn đích. 1.9 thành (a) workflow (ghim, input, job), (b) chạy thử phát hành và mẫu CI consumer. 2.1 chia theo package đích. Mỗi phần tách vẫn giữ AC «hành vi không đổi». |

## Phát hiện — low

| ID | Loại | Story/Epic | Vấn đề | Sửa nhỏ nhất |
|---|---|---|---|---|
| RD-22 | B | 2.11, 8.7 vs alpha.1 | Alpha.1 đã phát hành `ARCHIVE_DUPLICATE_CASEFOLD` và `MODIFIED_MANAGED_BLOCK`. Story 2.11 dùng mã mới `ARCHIVE_UNSAFE_NAME` cho cặp trùng sau casefold, còn 8.7 dùng `MODIFIED_MANAGED_FILE` cho block bị sửa. Hai việc này thành ra hai tên cho một thứ, và AD-5 cấm xoá mã đã phát hành. | Story 2.11: cặp trùng sau NFC và casefold giữ `ARCHIVE_DUPLICATE_CASEFOLD`; `ARCHIVE_UNSAFE_NAME` chỉ cho tên dành riêng và tên có ký tự cấm. Story 8.7: block cũ bị sửa tay trả `MODIFIED_MANAGED_BLOCK`. |
| RD-23 | B | 8.2 vs 8.3 | Giá trị `mode` của Skill không thống nhất. Story 8.2 lấy ví dụ đổi `read-only` → `write`, còn 8.3 dùng `explicit-write`. | Story 8.2: «đổi `mode` từ `read-only` sang `explicit-write`». Khai enum `mode` trong JSON Schema của Hợp đồng workflow. |
| RD-24 | B | 3.3 vs 2.13 | Cùng điều kiện «không có Lock» có hai mã: `LOCK_MISSING` (verify `--release`, BLOCKED, exit 4) và `UNINITIALIZED` (Lệnh ghi, exit 2). Có thể chấp nhận vì hai ngữ cảnh khác nhau, nhưng chưa ghi lý do. | Ghi một dòng vào `kernel/CLAUDE.md` nêu lý do hai mã. Không cần đổi AC. |
| RD-25 | C | thiếu story (AD-1 Structural Seed) | Không story nào dựng package `uxui_cli/cli/`. Story 10.4 có tách `main.py` nhưng không nêu đích. Test AST từ Story 1.2 cần biết `cli` là package nào. | Story 10.4, AC đầu: «`uxui_cli/main.py` được tách vào package `uxui_cli/cli/` (barrel, `CLAUDE.md`) theo Structural Seed». |
| RD-26 | C | thiếu AC (NFR-1, AD-24) | Chưa có AC đo `status` p95 ≤ 2 giây (benchmark của 6.10 chỉ đo verify). Chưa story nào dựng cờ chẩn đoán chi tiết chung mà AD-24 yêu cầu. | Story 6.10: «benchmark đo thêm `uxui status` p95 ≤ 2 giây trên fixture đã cài». Story 3.4: «một cờ `--verbose` chung bật chẩn đoán chi tiết ra stderr; không ghi file log». |
| RD-27 | E | 3.3 vs FR-10 | FR-10 ghi `runtimeTrust` là một trong ba giá trị. Story 3.3 thêm giá trị `null` khi `BLOCKED`, tức mở rộng hợp đồng mà PRD chưa ghi. | Giữ `null` nhưng ghi vào changelog và schema Envelope. Hoặc trả mức đã tính được kèm `BLOCKED`. |
| RD-28 | E | 7.1, 7.2 vs FR-51 | FR-51 đòi Token bridge khai được density. Story 7.1 cho khai `density` nhưng 7.2 chỉ phân giải theo theme và App scope, không AC nào kiểm density. | Thêm vào Story 7.2: «selector density trong Token bridge (ví dụ `@media (pointer: coarse)`) cho giá trị riêng khi phân giải với density tương ứng». |
| RD-29 | G | 2.6, 11.5, 1.8, 2.10 | Một số tên chưa được đặt, dev phải tự bịa: Reason code «riêng» cho lỗi khoá Windows (2.6); exit code của `HOOK_TIMEOUT` và việc hook có được chặn agent hay không (11.5); tên cờ cho phép cây bẩn (1.8) và cờ cho phép Runtime không tin cậy (2.10). | Đặt tên trong AC: `LOCK_SYSTEM_ERROR` (exit 5 hoặc 3), `HOOK_TIMEOUT` exit 0 kèm cảnh báo, `--allow-dirty`, `--allow-untrusted-runtime`. |
| RD-30 | G | 1.2 | Test AST của sơ đồ AD-1 chạy từ Story 1.2, khi `lifecycle.py`, `context.py`, `mcp_server.py`, `verifier.py`, `main.py` vẫn là module phẳng ngoài sơ đồ. AC chưa nói test xử lý chúng ra sao. | Thêm vào Story 1.2: «module phẳng của alpha.1 nằm trong danh sách chuyển tiếp được track; mỗi story dời mã gỡ dòng tương ứng; test fail khi danh sách có mục không còn tồn tại». |
| RD-31 | G | 10.3, 8.9 vs PRD §3 | Story 10.3 ghi trạng thái «theo bảng PRD §3», nhưng trạng thái Host adapter có `SCHEMA_ONLY` (FR-29), không có trong bảng đó. | Story 10.3: «trạng thái theo bảng PRD §3, cộng `SCHEMA_ONLY` cho Host adapter (FR-29)». |
| RD-32 | F | 6.10, 7.6, 10.7, 11.6, 12.7–12.12 | Một số AC không kiểm được bằng máy hoặc cần người duyệt: «ghi vào ghi chú hoàn tất», đối chiếu nội dung và nguồn chính thức, kiểm lại tài liệu Cursor. Chấp nhận được vì chủ sở hữu duyệt ở mọi story, nhưng nên đánh dấu rõ. | Gắn nhãn «kiểm bằng người duyệt» cho các AC đó để `bmad-dev-story` không cố tự động hoá. |
| RD-33 | D | 2.2 vs 2.3 (AD-8) | Story 2.2 kiểm `classify` trả `seeded` theo danh sách đường dẫn cố định. AD-8 quy định `seeded` được ghi trong Ownership manifest không kèm hash, nhưng manifest chỉ ghi được việc đó từ Story 2.3. Story 5.6 sau đó lại di dời các file này theo `paths`, nên danh sách cứng sẽ sai. | Story 2.2: «`classify` nhận tập `seeded` từ tham số; ở story này tập đó là danh sách alpha.1; Story 2.3 chuyển sang đọc mục `seeded` của Ownership manifest». |
| RD-34 | B | 7.1 | «`init --apply` tạo Token bridge rỗng có chú thích», nhưng file JSON theo quy ước spine không có chú thích. | «tạo Token bridge rỗng hợp lệ schema, có khoá `$comment` mô tả cách khai». |

## Ghi chú theo từng mục rà soát

### A. Phụ thuộc tiến ngầm (đã soi từng story theo thứ tự)

Ngoài RD-01, RD-04, RD-07, RD-08, RD-09, các nghi vấn sau đã kiểm và **không** là phụ thuộc tiến:

- Trust catalog và hàm tin cậy do 2.10 tạo, và 3.3 ghi rõ là dùng lại.
- `frameworkdata` (1.6) đứng trước 2.1, 2.3. Hàm digest Runtime theo AD-20 có ở 2.3, trước 2.10 và 3.3.
- Package `hosts` và `config` dựng ở 2.1, trước khi 4.1, 5.1, 8.1 dùng. `tokens` và `rules` dựng ở 3.1, trước 4.1, 6.8, 7.2, 9.1.
- Đường ống AD-6 (2.2, 2.6) đứng trước Lệnh ghi mới (`tokens export` 6.8, `baseline` 7.4).
- Hàm dấu vân tay (3.7) đứng trước Baseline (7.4, 7.5). Facts (6.1) đứng trước 6.3–6.7 và 7.2.
- Hợp đồng workflow (8.2) đứng trước 8.3, 8.7, 8.10 và Epic 9.
- Story R1 không dùng Baseline: 3.6 chỉ dựng trường `baselinedIssueCount` = 0. R1 không cho tắt Check theo cấu hình; xem thêm RD-11.
- Không story nào trước Epic 10 đòi lockfile. Riêng 1.9 vướng; xem RD-04.

### B. Từ vựng xuyên epic

- Tên lệnh, cờ và tool khớp nhau: `--app-scope` ↔ `appScope`, `--redact-paths` ↔ `redactPaths`, `--cursor` ↔ `nextCursor`, `--format sarif`, `--config`, `--purge-backups`, `uxui baseline [--rewrite]`, `uxui tokens export`, `uxui hooks print|run`, `uxui repair`. Tool MCP đều mang dạng `uxui_*`.
- Tên file và vị trí khớp AD-8: `vendor/rulebook/`, `.uxui/lock.json`, `.uxui/managed-files.json`, `.uxui/transactions/`; Projection ở `.claude/skills`, `.agents/skills`, `.github/skills`. Sổ hồi quy `tests/audit-regression-ledger.json` được 1.1, 8.3, 9.1, 11.3 gọi cùng một tên. Hợp đồng workflow ở `workflows/workflow-contracts.json`.
- Tên package khớp sơ đồ AD-1. Thiếu `cli`; xem RD-25.
- Tên trường Envelope không có trùng nghĩa, trừ `checksDisabled` (RD-11).

### C. Việc spine giao — có hay không

| Việc của spine | Story |
|---|---|
| Test AST đồ thị import (AD-1) | 1.2 (chạy lại ở 2.1, 3.1, 4.1, 8.1, 10.4) |
| Test chặn socket (AD-2) | **không có**, RD-16 |
| Chỉ `kernel.git` gọi git (AD-2) | 1.2, 3.2, 3.5 |
| `FRAMEWORK_DATA_MISSING`, `_data` không track, so digest ZIP và `_data` (AD-3) | 1.6, 1.7 |
| Cập nhật Trust catalog khi phát hành (AD-4) | **không có**, RD-03 |
| Enum Reason code và `exit_code` (AD-5) | 3.4, đặt quá muộn, RD-01 |
| Journal v2, phục hồi theo hướng (AD-7) | 2.7, 2.8 |
| `classify` bốn lớp (AD-8) | 2.2 |
| Một schema cấu hình (AD-9) | 2.1, 5.1 (RD-12) |
| Schema facts, golden test adapter (AD-10) | 6.1, 6.3 |
| Dấu vân tay (AD-12) | 3.7 |
| Benchmark NFR-1 (AD-24) | 6.10 (thiếu `status`, RD-26) |
| Chuyển trạng thái alpha.1 qua planner (AD-25) | 2.3 (Lock, manifest), 2.8 (Journal), 8.4 (`.gemini/skills`), 3.2 (Runtime còn script chỉ được đọc như dữ liệu) |
| JSON Schema mỗi file AD-22 | thiếu 5 file, RD-17 |
| `CLAUDE.md` cho mỗi package miền | 1.2 (`kernel`, `release`), 1.6 (`frameworkdata`), 2.1 (`lifecycle`, `hosts`, `config`), 3.1 (`verify`, `tokens`, `rules`), 4.1 (`mcp`, `context`); thiếu `cli` (RD-25) |
| Một nguồn, một generator (AD-15) | 1.3, 1.5, 6.8, 8.2, 10.3; trùng ở RD-14, RD-15 |

### D. Vi phạm spine trong AC

Ngoài RD-05, RD-06, RD-13 và RD-33: không story nào ghi ngoài đường ống AD-6, không story nào sửa file `seeded` (2.12, 5.3, 7.1 khẳng định ngược lại), không story nào ghi hook vào Consumer repo (11.5 khẳng định ngược lại), và không story nào chạy mã của Consumer repo (3.2, 6.7 có test chặn).

### E. Phủ «Hệ quả kiểm được» (mẫu: dòng khó nhất của mỗi FR)

Các dòng sau đã tìm thấy AC giữ đúng exit code, Reason code hoặc ngưỡng:

- FR-1 `AMBIGUOUS_MANAGED_BLOCK` exit 4 (2.4); FR-2 dry-run liệt kê Modified managed file (2.5).
- FR-3: đua 20 lần, `POSTCONDITION_FAILED` exit 5, slot chỉ dùng khi digest khớp Pin (2.6).
- FR-4 `VERSION_MISMATCH` exit 4 (2.10, nhưng xem RD-02); FR-5: phục hồi gom lỗi, không đổi quyền file, file ignore trong thư mục Giao dịch (2.7, 2.8).
- FR-6: ba lần `update` thất bại rồi `rollback` (2.9); FR-7: thay ZIP sau khi băm, tên dành riêng trên Windows, NFC (2.11).
- FR-8: symlink file hướng dẫn trong repo (2.13); FR-9: Windows không phải tranh chấp khoá (2.6).
- FR-10 `--release` khi chưa có Lock → `BLOCKED` (3.3); FR-11 `BASE_NOT_FOUND` exit 2, tên file có dấu ở thư mục con (3.5).
- FR-12 `TIMEOUT` đọc từ cấu hình (3.4); FR-13 dòng 4 MiB (4.2); FR-14: 50 Rule mỗi trang (4.4); FR-15 `server/discover` (11.1).
- FR-16 `+dirty` (1.8); FR-17: workflow dừng khi tag lệch (1.9); FR-18 SBOM bắc cầu (10.1); FR-19 thiếu dữ liệu → không lệnh nào trả exit 0 (1.6, 1.7); FR-20 workflow đã chạy thật (1.9).
- FR-21 ngưỡng 5% (6.2); FR-22: 95% trên Chuẩn đích (6.10); FR-23 `47.99rem` (6.6); FR-24: chín app dưới 10 giây (5.2).
- FR-25 ngoại lệ hết hạn → FAIL (6.9); FR-26 precision và recall ≥ 0,8 trên 40 câu (9.3); FR-27 ≤ 8 KB (9.4).
- FR-28 `doctor` báo không phân giải được CLI (8.6); FR-29 `SCHEMA_ONLY`/`NOT_RUN` (8.9); FR-30 cờ cấm tự kích hoạt (8.3); FR-31 giảm 30% (8.5).
- FR-32 không nạp hai lần (8.7); FR-33 báo đúng số Skill bị xoá (8.2); FR-56 sửa tay → CI fail (8.2).
- FR-34 `update` có Projection đã sửa → dừng (11.4); FR-35 hook 30 giây (11.5); FR-36 lượt không chạy ghi `NOT_RUN` (11.7).
- FR-37 sửa tay tài liệu → CI fail (10.3); FR-38 chạy được không cần Chromium (1.4); FR-39 R4 không còn phát hiện mở (1.1); FR-40: 88% và 75% (10.5); FR-41: 66 mục (10.7).
- FR-42 mô phỏng ba dạng mù màu (12.4); FR-43 (12.5); FR-44: 55 tiêu chí (12.6); FR-45: 25%, 10%, 30% (12.1, 12.2, 12.13).
- FR-46: 60% và 7:1 (13.1, 13.2); FR-47 trộn alpha (13.5); FR-48 dự phòng OKLCH (13.7); FR-49: 200% tiếng Việt (12.9); FR-50 (13.8, 13.9).
- FR-51: không file khai báo gói nào đổi (7.1); FR-52: chèn 10 dòng trống vẫn PASS (7.5); FR-53: cấu hình alpha.1 vẫn hợp lệ (5.1, 5.4); FR-54: ngưỡng không cứng trong mã (5.5); FR-55: Skill trùng tên → dừng trước khi ghi (5.6); FR-57: hệ số độ mờ `/50` (7.3).
- FR-58: «strictly read-only» (1.10).

Dòng bị thiếu hoặc bị làm yếu: FR-51 phần density (RD-28); FR-10 giá trị `runtimeTrust` (RD-27); FR-52 «→ PASS» trên Chuẩn đích có thể không đạt được (RD-19).

### F. Cấu trúc epic và file churn

- Các file chạm lặp lại xuyên epic: schema cấu hình (2.9, 3.4, 4.2, 4.4, 5.1, 6.2, 6.4, 6.7, 6.9, 6.10, 7.3), Envelope verify (3.4–3.7, 5.4, 6.2, 7.3, 7.5, 12.1), bảng Host (2.1, 8.x, 11.6). Mức churn này là ngẫu nhiên và được kiểm soát vì AD-5 và AD-9 chỉ cho thêm trường. Mỗi epic là một vòng phản hồi riêng (R1→R4), nên không đề xuất gộp epic.
- Bốn story dời mã (2.1, 3.1, 4.1, 8.1) và 10.4 là việc kỹ thuật nhưng có lý do: PRD §6 bắt tái cấu trúc thành story riêng, và FR-38 cần Bộ hồi quy âm canh trước khi sửa.
- Story quá cỡ: RD-21. AC cần người duyệt: RD-32.

### G. Mâu thuẫn còn lại người thi công phải tự quyết

RD-05 (nơi đặt `doctor`), RD-18 (trạng thái cho exit 2 và exit 5), RD-19 (`PASS` hay `PARTIAL` trên Chuẩn đích), RD-20 (luật cho test hồi quy), RD-12 (khoá gốc `tokenBridge`/`baseline` của AD-9), RD-29 (các tên chưa đặt), RD-30, RD-31.

## Skill xử lý

| Phát hiện | Skill |
|---|---|
| RD-05, RD-12 (phần AD-9), RD-18 | `bmad-correct-course` (quyết kiến trúc hoặc PRD, rồi sửa spine) |
| Mọi phát hiện còn lại | `bmad-create-epics-and-stories` (sửa chữ AC hoặc chuyển AC trong `epics.md`) |

Đề xuất: sửa sáu mục high và RD-07…RD-20 trước khi chạy `generate-tracking.md` của sprint-planning. Mục low có thể sửa lúc `bmad-create-story` dựng spec từng story.

## Phụ lục — bảng Reason code

Cột «alpha.1» cho biết mã đã có trong mã tại `a1e18fb`. «Trạng thái/exit» lấy theo AC. «?» nghĩa là AC chưa nêu.

| Reason code | Dùng ở | Trạng thái / exit | alpha.1 | Ghi chú |
|---|---|---|---|---|
| `BROWSER_UNAVAILABLE` | 1.4 | NOT_RUN / 3 | không | |
| `VERSION_MISMATCH` | 1.5; 2.10 | — / 2 (1.5); — / 4 (2.10) | có (exit 4) | **xung đột**, RD-02 |
| `FRAMEWORK_DATA_MISSING` | 1.6, 1.7 | ? / 3 | không | trạng thái chưa nêu (RD-18) |
| `WORKTREE_DIRTY` | 1.8 | — / 4 | không | |
| `NOT_A_FRAMEWORK_CHECKOUT` | 1.8 | — / 3 | không | |
| `PIN_MISMATCH` | 2.3; 3.3 | — / 4; BLOCKED / 4 | có | thống nhất |
| `UNMANAGED_COLLISION` | 2.4, 5.6 | — / 4 | có | |
| `AMBIGUOUS_MANAGED_BLOCK` | 2.4 | — / 4 | không | |
| `NON_UTF8_FILE` | 2.4 | — / 4 | không | |
| `MODIFIED_MANAGED_FILE` | 2.5, 6.8, 7.4, 7.6, 8.4, 8.7, 11.4 | — / 4 | có | 8.7 dùng cho block; alpha.1 có `MODIFIED_MANAGED_BLOCK` (RD-22) |
| `STALE_PLAN` | 2.6 | — / 4 | không | |
| `CONCURRENT_LOCK` | 2.6 | — / 4 | có | |
| `DOWNGRADE_REFUSED` | 2.6, 2.10 | — / 4 | có | |
| `POSTCONDITION_FAILED` | 2.6 | — / 5 | không | trạng thái exit 5 chưa nêu (RD-18) |
| `BACKUP_INTEGRITY_FAILED` | 2.6 | — / 4 | không | |
| (chưa đặt tên) lỗi khoá Windows | 2.6 | ? | không | RD-29 |
| `UNTRUSTED_JOURNAL` | 2.7, 2.8 | — / 4 | không | |
| `INVALID_SEMVER` | 2.9 | — / 2 | có | |
| `BACKUP_NOT_FOUND` | 2.9 | — / 4 | có | |
| `CLI_OLDER_THAN_RUNTIME` | 2.10 | — / 4 | không | |
| `MAJOR_UPGRADE_REFUSED` | 2.10 | — / 4 | có | |
| `CHANNEL_EXCLUDED` | 2.10 | — / 4 | có | |
| `UNTRUSTED_RUNTIME` | 2.10; 3.3 | — / 4; BLOCKED / 4 | không | thống nhất |
| `MANIFEST_MISMATCH` | 2.11 | — / 4 | có | |
| `ARCHIVE_UNSAFE_NAME` | 2.11 | — / 4 | không | trùng nghĩa một phần với `ARCHIVE_DUPLICATE_CASEFOLD` của alpha.1 (RD-22) |
| `ARCHIVE_PATH_CONFLICT` | 2.11 | — / 4 | không | |
| `CONFIG_IS_SOURCE` | 2.12 | — / 2 | không | |
| `INVALID_INPUT` | 2.12 | — / 2 | có | trùng nghĩa với `CONFIG_INVALID` (RD-10) |
| `UNINITIALIZED` | 2.13 | — / 2 | có | so với `LOCK_MISSING` (RD-24) |
| `SYMLINK_FORBIDDEN` | 2.13 | — / 4 | có | |
| `LOCK_MISSING` | 3.3 | BLOCKED / 4 | không | |
| `MISSING_CONFIG` | 3.4 | ? | có | dùng để thử đổi câu chữ; ranh giới với `CONFIG_INVALID` chưa rõ (RD-10) |
| `NO_SUPPORTED_FILES` | 3.4 | NOT_RUN / 3 | không | |
| `TIMEOUT` | 3.4 | NOT_RUN / 3 | không | |
| `INTERNAL_ERROR` | 3.4 | ? / 5 | có | RD-18 |
| `NO_CHANGED_FILES` | 3.5 | N/A / 0 | không | |
| `NO_GIT` | 3.5 | NOT_RUN / 3 | không | |
| `BASE_NOT_FOUND` | 3.5 | ? / 2 | không | RD-18 |
| `GIT_VERSION_UNSUPPORTED` | 3.5 | NOT_RUN / 3 | không | |
| `INCOMPLETE_TRANSACTION` | 3.8, 4.4 | BLOCKED / 4; MCP `isError` | có | |
| `RUNTIME_CHANGED_DURING_READ` | 3.8 | NOT_RUN / 3 | không | |
| `INVALID_ARGUMENTS` | 4.3 | MCP `isError` | không | phía CLI dùng `INVALID_INPUT`; nên ghi ranh giới |
| `CONFIG_INVALID` | 5.1, 5.5 | ? / 2 | không | RD-10, RD-18 |
| `UNKNOWN_APP_SCOPE` | 5.4 | ? / 2 | không | RD-18 |
| `TARGET_GITIGNORED` | 5.6 | cảnh báo kế hoạch | không | |
| `ADAPTER_UNUSABLE` | 5.8 | finding `doctor` (`ISSUES_FOUND`) | không | |
| `HOST_NOT_AVAILABLE` | 5.8 | finding `doctor` | không | |
| `RULE_NOT_IN_RUNTIME` | 6.1, 12.13 | Check NOT_RUN | không | |
| `UNSUPPORTED_RATIO_EXCEEDED` | 6.2 | PARTIAL / 0 (3 với `--release`) | không | |
| `PARSE_ERROR_RECOVERED` | 6.3 | cảnh báo file | không | |
| `ADAPTER_DEPENDENCY_MISSING` | 6.3 | file NOT_RUN | không | |
| `TAILWIND_CONFIG_UNRESOLVED` | 6.7 | Check NOT_RUN | không | ảnh hưởng 7.6 (RD-19) |
| `EXCEPTION_EXPIRED` | 6.9, 7.4 | FAIL / 1 (Issue riêng) | không | |
| `EXCEPTION_INVALID` | 6.9 | ? / 2 | không | RD-18 |
| `TOKEN_BRIDGE_INVALID` | 7.1 | ? / 2 | không | RD-18 |
| `TOKEN_UNRESOLVED` | 7.2 | Check NOT_RUN (theo cặp) | không | RD-19 |
| `TOKEN_ROLE_UNMAPPED` | 7.3 | cặp NOT_RUN | không | RD-19 |
| `BASELINE_NOT_EMPTY` | 7.5 | PARTIAL / 3 với `--release` | không | |
| `DUPLICATE_SKILL_SOURCE` | 8.4, 8.11, 11.6 | finding `doctor` | có | |
| `CLI_NOT_RESOLVABLE` | 8.6 | finding `doctor`; trình khởi chạy exit 3 | không | |
| `TASK_HINT_NO_MATCH` | 9.2 | ? / 2 | không | RD-18 |
| `HOOK_TIMEOUT` | 11.5 | ? | không | RD-29 |
| (chưa đặt tên) Hợp đồng workflow sai schema | 8.2 | exit ≠ 0 | không | nên đặt tên, ví dụ `WORKFLOW_CONTRACT_INVALID` |

Mã của alpha.1 không thấy story nào nhắc tới (phải giữ theo AD-5, không xoá): `PATH_TRAVERSAL`, `ARCHIVE_ZIP_BOMB`, `ARCHIVE_PATH_TRAVERSAL`, `ARCHIVE_SYMLINK`, `ARCHIVE_LIMIT_EXCEEDED`, `ARCHIVE_DUPLICATE_CASEFOLD`, `MODIFIED_MANAGED_BLOCK`, `INVALID_JSON`, `DUPLICATE_JSON_KEY`, `UNSUPPORTED_SCHEMA`, `API_INCOMPATIBLE`, `ARTIFACT_DIGEST_MISMATCH`, `CORRUPT_ARCHIVE`, `MALFORMED_ARCHIVE`, `MALFORMED_MANIFEST`, `MISSING_MANIFEST`, `MISSING_VERIFIER`, `MISSING_RULE_INDEX`, `MISSING_PATH`, `PATH_BOUNDARY_DENIED`, `ROLLBACK_CONFIG_CONFLICT`, `WRONG_DISTRIBUTION_KIND`, `INVALID_SCOPE`, `DEPENDENCY_UNAVAILABLE`, `UNKNOWN_RESOURCE`. Khi làm RD-01, Story 1.2 nên đưa toàn bộ các mã này vào enum. Mã nào mất ý nghĩa (ví dụ `MISSING_VERIFIER` sau Story 3.2) thì đánh dấu ngừng dùng chứ không xoá.
