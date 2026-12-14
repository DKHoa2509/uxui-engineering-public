# PRD Quality Review — UXUI Engineering Framework v4 (alpha.2 → beta.1)

Người chấm: rubric walker độc lập (Reviewer Gate `bmad-prd`). Đã đọc trọn `prd.md`, `addendum.md`; đối chiếu chéo ID với `research/audit-2026-12-11/*.md` và `research/target-repo.md`. Hiệu chỉnh: công cụ nội bộ, developer product, brownfield, chain-top, Fast path.

## Overall verdict

PRD có luận điểm thật (tin được rằng không phá repo, tin được chữ PASS, chạy được trên stack thật), truy vết dày tới audit, NFR có ngưỡng số, và bảng lộ trình §7.1 phủ đủ 55 FR đúng một lần. Rủi ro chính nằm ở chỗ lộ trình tự mâu thuẫn với luận điểm và với chỉ số của chính nó: SM-1, FR-39 và UJ-4 hứa «mọi phát hiện critical/high» xong sớm trong khi nhiều phát hiện high nằm ở FR của R3/R4, và trụ «tin được chữ PASS» (FR-37/FR-38) bị xếp sau R2, đúng bản mời repo thật vào dùng. Thêm vài danh từ đo lường chưa định nghĩa («file UI», các trạng thái kết quả) khiến SM-2 và FR-21/FR-22 chưa đo được. Sửa được trong một lượt chỉnh, không cần viết lại.

## Decision-readiness — adequate

Quyết định lớn được nêu thẳng: thứ tự R1→R4 là bắt buộc và có lý do (§7.1: «R2 mời thêm repo thật dùng Lệnh ghi»), §7.2 và §8 nói rõ cái bỏ, addendum §3 ghi phương án đã loại kèm lý do. Đây là điểm mạnh so với PRD thông thường.

Chỗ yếu: các đánh đổi thật nằm trong addendum chứ không ở thân PRD, và có ít nhất hai căng thẳng thật không được gắn `[NOTE FOR PM]` (gốc tin cậy của verify; hook của FR-35 so với FR-55). Câu hỏi mở 5 gần như tự trả lời ở chính ghi chú FR-36 («cần chủ sở hữu duyệt ngân sách»); câu hỏi mở 4 trả lời được ngay vì chủ sở hữu dùng cho repo của chính mình.

### Findings
- **high** Gốc tin cậy của verify chưa được quyết mà FR-10 vẫn coi như đã đóng (§4.2 FR-10; addendum §2 «Gốc tin cậy: Lock nằm trong repo nên tự nó không đủ») — FR-10 chỉ đòi Runtime «khớp pin», nhưng pin là Lock trong chính repo bị kiểm. Một PR sửa cả dữ liệu Runtime (ví dụ hạ mức Rule, bỏ Check khỏi chỉ mục) lẫn digest trong Lock vẫn cho PASS cục bộ; chỉ mẫu CI có chốt «lấy pin từ nhánh gốc». Đây là trụ thứ hai của luận điểm, không phải chi tiết kiến trúc. *Fix:* thêm hệ quả kiểm được «sửa đồng thời Runtime và Lock → verify không PASS» hoặc gắn `[NOTE FOR PM]` + câu hỏi mở chọn (a) danh mục digest mang trong CLI / (b) pin nhánh gốc / cả hai.
- **medium** FR-35 bật hook tự chạy verify, trong khi FR-55 và `TR-20` cấm `init` sửa hook của dự án (§4.7 FR-35; §4.5 FR-55 «`init` không sửa cấu hình MCP, hook hay cài đặt Host») — không nói lệnh nào được ghi hook, ghi vào đâu (cấp dự án hay cấp người dùng), và có thuộc Lệnh ghi/ranh giới NFR-3 không. *Fix:* ghi một câu quyết định: hook chỉ ghi qua lệnh opt-in tường minh, liệt kê trong kế hoạch dry-run, và nêu đích ghi.
- **low** Câu hỏi mở 4 và 5 không thật sự mở (§10) — 5 đã trả lời ở ghi chú FR-36; 4 chủ sở hữu biết ngay. *Fix:* trả lời 5 bằng «chủ sở hữu»; với 4 ghi con số hiện biết kèm `[ASSUMPTION]`.

## Substance over theater — strong

Tầm nhìn §1 cụ thể cho sản phẩm này (nêu đúng ba lỗi chặn: ghi đè Customer file, `verify` chạy mã repo, tài liệu PASS sai) — không thể thay vào PRD khác. NFR có ngưỡng (p95 2 giây, 60/5 giây, < 1 MiB, Python 3.11/3.13 ba hệ điều hành). §2.2 «Không phải người dùng» làm việc thật. Không có mục «đổi mới» trang trí.

### Findings
- **low** Nhân vật Lan (UJ-3) và Quân (UJ-4) không gắn với người thật nào trong bối cảnh «chủ sở hữu dùng cho repo của chính mình» (§2.3) — chúng thực chất là vai bảo trì/rà soát của cùng một người. Không gây hại nhưng hơi màu mè. *Fix:* đổi thành «Minh trong vai người phát hành / người rà soát», hoặc giữ nhưng ghi một dòng rằng đây là vai, không phải người.
- **low** NFR-6 lặp FR-40 (giới hạn 300 dòng, chia miền) (§5 NFR-6; §4.8 FR-40). *Fix:* giữ ngưỡng ở một chỗ, chỗ kia tham chiếu.

## Strategic coherence — thin

Luận điểm (§1 đoạn cuối) rõ và đáng đặt cược. R1 dẫn trực tiếp từ luận điểm; SM-1/SM-2/SM-3 đo đúng ba trụ; có chỉ số đối trọng SM-C1…SM-C3 — tốt. Nhưng thứ tự R2→R3 đi ngược luận điểm, và chỉ số chính SM-1 không đạt được theo lộ trình đã vẽ.

Đối chiếu mức nghiêm trọng trong audit: `CT-01`…`CT-06` mức «cao» → FR-42…FR-45, FR-50 (R4); `E2E-05` high → FR-45 (R4); `TP-04` high → FR-17 (R3); `SA-07` mức P1 → FR-34 (R4). Vậy:

### Findings
- **high** SM-1, FR-39 và UJ-4 hứa mọi phát hiện critical/high xong trước khi lộ trình cho phép (§9 SM-1; §4.8 FR-39; §2.3 UJ-4; §7.1) — SM-1 đòi «= 0 khi phát hành R1 và R2» (chữ «nhóm an toàn / nhóm dùng được» không định nghĩa tập nào được tính); FR-39 (R3) đòi «mỗi phát hiện critical hoặc high có test fail trên alpha.1 và pass sau khi sửa», nhưng các high của CT/E2E-05/SA-07 chỉ sửa ở R4 nên FR-39 không thể «xong» ở R3; UJ-4 mô tả Quân thấy «mỗi mục có một test hồi quy» như điều kiện để cho thêm repo dùng — tức trước R2. *Fix:* SM-1 liệt kê tường minh tập ID được tính ở R1 và ở R2; tách FR-39 thành (a) điều kiện «xong» của từng FR R1/R2 và (b) bảng ánh xạ hoàn tất ở R4; hoặc chuyển các high của CT sang R2/R3 nếu thật sự là chặn.
- **high** Trụ «tin được chữ PASS» bị xếp sau bản mời repo thật (§7.1 R3 = FR-37, FR-38; §1 «tin được chữ PASS của nó») — R2 mở cho Chuẩn đích dùng trong khi báo cáo xác minh và bảng tương thích (`DOC-01`, `DOC-02`) vẫn ghi PASS ở chỗ audit tái hiện được lỗi, và CI chưa chặn drift (`TP-06`). Lý do «R1 trước R2» được nêu; lý do «R2 trước R3» thì không. *Fix:* đưa phần tối thiểu của FR-37 (gỡ/đánh dấu chưa xác minh mọi dòng PASS không có lượt chạy) và kiểm drift của FR-38 vào R1 hoặc R2; nếu giữ nguyên, thêm `[NOTE FOR PM]` nêu rủi ro đã chấp nhận.
- **medium** Hạ tầng CI bị chia cắt qua ba bản phát hành (§4.4 FR-19 R2; §4.7 FR-29 R2 «lượt cài thử thật trong CI»; §4.8 FR-38 R3 «cài thử wheel»; FR-50 R4 «trong CI») — FR-38 lặp «cài thử wheel» của FR-19, và FR-29 cần CI cài thử trước khi FR-38 dựng khung CI. *Fix:* nêu rõ FR nào sở hữu job CI nào; bỏ «cài thử wheel» khỏi FR-38 hoặc chuyển nó thành tham chiếu FR-19.
- **medium** FR-17 (R3) đóng `TP-04` mức high nhưng FR-4 (R1) đã dựa vào so khớp phiên bản (`VERSION_MISMATCH`) (§4.4 FR-17; §4.1 FR-4) — phiên bản «khai ở khoảng 12 chỗ» trong suốt R1–R2 làm chốt của FR-4 có thể so nhầm nguồn. *Fix:* nói rõ FR-4 đọc phiên bản từ nguồn nào trước khi FR-17 xong, hoặc kéo phần «build dừng khi phiên bản khác nguồn» của FR-17 lên R1.
- **medium** R4 đọc như backlog nội dung hơn là bước của luận điểm (§4.9 FR-42…FR-50; §7.1 R4 «Nâng cấp») — chín FR nội dung không có chỉ số chính nào ngoài SM-6, và chủ đề «Nâng cấp» không nối về ba trụ. *Fix:* gắn R4 vào một câu luận điểm (ví dụ «Rule đáng tin vì máy kiểm được») và thêm một SM chính cho R4, hoặc tách R4 thành PRD riêng sau beta.

## Done-ness clarity — adequate

Phần lớn FR có hệ quả kiểm được cụ thể đến mức viết test ngay (FR-1…FR-9, FR-11, FR-13, FR-16, FR-26, FR-52 rất tốt: có exit code, Reason code, đầu vào cụ thể). Nhưng có một nhóm FR mà tên hoặc câu mô tả hứa nhiều hơn hệ quả kiểm, và vài danh từ đo lường chưa định nghĩa.

### Findings
- **high** «File UI» chưa định nghĩa trong khi ba ngưỡng đo dựa vào nó (§4.5 FR-21 «tỷ lệ file UI `UNSUPPORTED` vượt ngưỡng cấu hình», FR-22 «ít nhất 95% file UI», §9 SM-2 «≥ 95% file UI») — Chuẩn đích có ~18.000 file `.ts`/`.tsx`; `.ts` thuần có là file UI không quyết định mẫu số. FR-21 không có giá trị mặc định cho ngưỡng. *Fix:* thêm «File UI» vào §3 (ví dụ: file thuộc `sourceRoots` của App scope có phần mở rộng trong danh sách X), nêu ngưỡng mặc định của FR-21 kèm `[ASSUMPTION]`.
- **high** Tập trạng thái kết quả không được định nghĩa ở đâu (§4.2 FR-11 `N/A`, FR-10 `BLOCKED`, FR-9 `NOT_RUN`, FR-21 `PARTIAL`, FR-52 «`--release` coi Baseline khác rỗng là `PARTIAL`»; §9 SM-2 «PASS hoặc FAIL (không `NOT_RUN`)») — không rõ `PARTIAL` có tính là đạt SM-2 không, thứ tự ưu tiên khi nhiều điều kiện cùng xảy ra, và mỗi trạng thái ánh xạ exit code nào. *Fix:* thêm mục «Trạng thái kết quả» vào §3 với ánh xạ trạng thái → exit code và quy tắc gộp; sửa SM-2 nói rõ `PARTIAL` có được tính.
- **medium** FR-32 không có hệ quả kiểm cho chính điều nó yêu cầu (§4.7 FR-32) — mô tả đòi «cách gọi CLI, bảng chọn Skill và luật không kích hoạt cho việc không có UI», nhưng hai hệ quả chỉ nói «không nạp hai lần» và «một ngôn ngữ thống nhất» (ngôn ngữ nào? NFR-7 nói tiếng Anh). *Fix:* thêm hệ quả «Managed block chứa ba mục X/Y/Z; validator fail khi thiếu» và ghi «tiếng Anh theo NFR-7».
- **medium** FR-5 hệ quả «có lệnh sửa chữa… người dùng không bị kẹt» (§4.1 FR-5) — lệnh không có tên, không thuộc danh sách Lệnh ghi ở §3, «trạng thái nhất quán» không định nghĩa. *Fix:* đặt tên lệnh (ví dụ `uxui repair`), thêm vào Lệnh ghi, định nghĩa nhất quán = Runtime khớp Lock và không còn Journal treo.
- **medium** Ngưỡng bỏ trống trong hệ quả (§4.3 FR-13 «Dòng vượt giới hạn kích thước»; FR-14 «trả theo trang»; §4.7 FR-35 «Hook có giới hạn thời gian»; §4.9 FR-23 «Giá trị thô trong điều kiện media query được kiểm») — mỗi cái cần một con số hoặc ví dụ đầu vào cụ thể để viết test. *Fix:* nêu giá trị mặc định (hoặc «đọc từ cấu hình, mặc định N») kèm `[ASSUMPTION]`.
- **medium** FR-34, FR-47, FR-49 có cụm mơ hồ (§4.7 FR-34 «gộp về nhóm lõi», «ví dụ đầu ra hoàn chỉnh»; §4.9 FR-47 «tên theo một quy ước» không có hệ quả nào kiểm; FR-49 «nguồn dẫn đủ cho mọi pattern», «nền tảng web hiện đại») — không đếm được, không fail được. *Fix:* FR-34 nêu số Skill lõi đích (addendum §2 đã đề xuất 9); FR-47 thêm hệ quả «validator fail khi tên token lệch mẫu …»; FR-49 liệt kê tên nhóm Rule và số Rule tối thiểu mỗi nhóm.
- **low** FR-50 tiêu đề hứa «hai consumer hiện có hết lỗi đã nêu» nhưng hệ quả chỉ có một lỗi `autocomplete` (§4.9 FR-50; addendum §4 `CT-19`). *Fix:* liệt kê các lỗi của `CT-19` thành hệ quả.
- **low** FR-3 «sai thì tự hoàn tác và exit 5» (§4.1 FR-3) trong khi FR-9 nói exit 5 chỉ cho lỗi nội bộ — lệch Runtime/Lock sau cam kết có phải «lỗi nội bộ» không? *Fix:* ghi một câu khẳng định đây là lỗi nội bộ, hoặc gán Reason code riêng.

## Scope honesty — adequate

§7.2 và §8 làm việc thật (SCSS/Vue/Svelte chỉ báo `UNSUPPORTED`, `TR-22` loại có lý do, không chứng nhận WCAG). Mật độ mở: 6 câu hỏi mở + 8 thẻ `[ASSUMPTION]` + 2 `[NOTE FOR PM]` — hợp với mức rủi ro nội bộ. Nhưng chỉ mục giả định không khớp hai chiều, và nhiều ngưỡng số do người soạn tự đặt không gắn thẻ.

Đối chiếu thẻ trong thân ↔ §11: FR-15 ✓, FR-22 ✓, FR-26 ✓, FR-27 ✓, FR-31 ✓, FR-45 (25%) ✓, FR-46 ✓, NFR-1 ✓. Lệch: §11 có «FR-45 … chỉ mục Rule nhỏ hơn 30%» nhưng hệ quả đó trong FR-45 không có thẻ; §11 dòng «Toàn văn» không có thẻ tương ứng trong thân (chấp nhận được nếu ghi là giả định toàn cục ở §0).

### Findings
- **medium** Ngưỡng số tự đặt không gắn `[ASSUMPTION]` (§4.1 FR-6 «mặc định 2»; §4.5 FR-24 «dưới 10 giây»; §4.6 FR-26 «ít nhất 40 câu» — thẻ chỉ phủ 0,8; §4.7 FR-36 «ít nhất 50 câu»; §4.8 FR-39 «≥ 85%»; §4.9 FR-45 «30%», «hơn 10%»; §5 NFR-1 «`status` p95 ≤ 2 giây», «p95 ≤ 10 giây trên 100 file» — thẻ NFR-1 chỉ nói mốc từ `TR-21`; §5 NFR-8 «< 1 MiB nén», không có số nền nén trong addendum §1) — §11 tự nhận «các ngưỡng số ở trên là đề xuất của người soạn», nên mọi ngưỡng tự đặt đều cần thẻ. *Fix:* gắn thẻ inline cho từng con số trên và thêm vào §11.
- **medium** NFR-5 cam kết nâng cấp từ alpha.1 lên mọi bản, trong khi câu hỏi mở 4 nói số repo alpha.1 «quyết định mức đầu tư cho migration của FR-34» (§5 NFR-5; §10 câu 4) — hai chỗ mâu thuẫn: hoặc đã cam kết, hoặc còn mở. *Fix:* chọn một; nếu NFR-5 là cam kết, sửa câu hỏi 4 thành câu hỏi về cách migration chứ không về việc có làm hay không.
- **low** Chỉ mục §11 có mục «FR-45 … chỉ mục Rule nhỏ hơn 30%» mà thân không gắn thẻ (§4.9 FR-45 hệ quả 4). *Fix:* gắn thẻ inline.
- **low** Ràng buộc «đọc cấu hình Tailwind bằng phân tích tĩnh, không `require`» chỉ nằm trong addendum (addendum §2; §4.5 FR-23) — đây là phạm vi/giới hạn thật của FR-23 (cấu hình Tailwind động sẽ không đọc được) và người làm story cần biết. *Fix:* thêm vào FR-23 dòng «Ngoài phạm vi: cấu hình cần thực thi mới phân giải được» và trỏ FR-10.

## Downstream usability — adequate

Điểm mạnh: ID FR-1…FR-55 liên tục, không trùng (FR-51…FR-55 nằm trong §4.5, đã được §0 báo trước); UJ-1…UJ-4, NFR-1…NFR-8, SM-1…SM-6, SM-C1…SM-C3 liên tục. Bảng §7.1 tự đếm: R1 = 15 (FR-1…FR-14, FR-16), R2 = 19 (FR-19, FR-21…FR-33, FR-51…FR-55), R3 = 8 (FR-17, FR-18, FR-20, FR-37…FR-41), R4 = 13 (FR-15, FR-34…FR-36, FR-42…FR-50) — tổng 55, mỗi FR đúng một lần, khớp nhãn bản trong tiêu đề §4.x và tiêu đề FR. Mọi ID audit trong PRD tồn tại trong thư mục research, trừ `AUD-53` (ID sổ v3, không thuộc họ ID §0 liệt kê). Phát hiện audit không được FR nào nhận: `CT-23`, `E2E-08` (đều là «đúng, không cần sửa») và các đề xuất `*-U*` không được nhắc — chấp nhận được.

Điểm yếu: Glossary §3 tốt cho danh từ vòng đời nhưng thiếu các danh từ đo lường và có chồng nghĩa; xem «Mechanical notes».

### Findings
- **medium** Định nghĩa Customer file nuốt FR-2 (§3 «Customer file … gồm cả Managed file đã bị sửa tay»; §4.1 FR-1 `UNMANAGED_COLLISION`, FR-2 `MODIFIED_MANAGED_FILE`) — theo glossary, file sửa tay là Customer file nên đã thuộc FR-1, nhưng hai FR trả hai Reason code khác nhau. Story sẽ không biết tách test thế nào. *Fix:* tách thành hai thuật ngữ («Unmanaged file», «Modified managed file»), Customer file = hợp của hai.
- **medium** «adapter» trần mơ hồ giữa Source adapter và Host adapter (§4.5 FR-24 «Cấu hình có adapter không kiểm được file nào»; §4.7 FR-29 «Adapter Antigravity»; §2.3 UJ-1 «Source adapter») — *Fix:* luôn viết đủ «Source adapter» / «Host adapter».
- **low** «manifest» dùng cho bốn thứ (§3 Managed file «manifest sở hữu»; §4.1 FR-7 manifest của artifact; §3 Host adapter «gói manifest»; §4.5 FR-24 «file manifest» của stack). *Fix:* thêm «Ownership manifest», «Artifact manifest» vào §3; FR-24 dùng «file khai báo gói».

## Shape fit — adequate

Hình dạng capability spec với FR có hệ quả kiểm, Reason code và exit code là đúng cho developer product. 55 FR là nặng cho công cụ nội bộ một chủ, nhưng phần lớn sức nặng được biện minh: mỗi FR đóng ID audit cụ thể và PRD là chain-top nuôi epics. Brownfield được xử lý tốt (số liệu nền ở addendum §1, alpha.1 làm mốc so sánh, NFR-5 tương thích ngược). Bốn UJ không thừa nhiều; UJ-1 và UJ-2 gánh tải thật, UJ-3 và UJ-4 mỏng hơn.

### Findings
- **medium** R4 (13 FR, chủ yếu nội dung rulebook/token) làm PRD phình mà ít ăn nhập với giai đoạn «dùng được trên repo thật» (§4.9; §7.1) — xem thêm Strategic coherence. *Fix:* giữ FR-42…FR-50 ở mức một dòng mỗi FR + ID audit, chuyển chi tiết sang PRD/epic nội dung riêng sau beta; hoặc nêu rõ vì sao chúng phải chặn `beta.1`.
- **low** UJ-3 và UJ-4 có thể gộp thành một hành trình «người bảo trì phát hành và rà bằng chứng» (§2.3). *Fix:* gộp hoặc giữ nhưng gắn cùng một nhân vật.

## Mechanical notes

- **Phạm vi trong SM-1 sai:** «Xác nhận FR-1…FR-16, FR-39» (§9 SM-1) bao cả FR-15 (R4) dù SM-1 đo ở R1/R2. Sửa thành «FR-1…FR-14, FR-16, FR-19, FR-21…».
- **Glossary thiếu** (dùng như thuật ngữ nhưng không định nghĩa): «File UI», tập trạng thái `PASS/FAIL/PARTIAL/NOT_RUN/N/A/BLOCKED`, «issue», «profile», «pin», «kênh», «consumer mẫu» (FR-43, FR-46, FR-50; viết thường, dễ lẫn với Consumer repo), «verify gói» (FR-44, FR-47; tức `uxui verify --package`), «hợp đồng workflow» (FR-34), «bộ hồi quy âm» (FR-38, FR-40), «bản cài CLI» (FR-10), «luật» của dự án (FR-54) khác «Rule».
- **Lệch nhỏ về chữ:** «lệnh ghi kế tiếp» viết thường (FR-5) so với «Lệnh ghi»; «artifact» trần (FR-4, FR-7) so với «Release artifact».
- **Ánh xạ ID lệch giữa PRD và addendum:** `MV-15` thuộc FR-9 trong PRD nhưng thuộc FR-12 trong addendum §4; `TP-07` thuộc FR-33 trong PRD nhưng thuộc FR-38 trong addendum §4. `LC-19` chỉ có ở addendum (gắn FR-9) — nên thêm vào dòng «Đóng» của FR-9.
- **Cùng phát hiện tách hai bản:** `CT-10` ở FR-23 (R2) và FR-46 (R4); `CT-22` ở FR-23 (R2) và FR-50 (R4). Nên ghi phần nào đóng ở bản nào.
- **Phụ thuộc thuật ngữ ngược bản:** FR-12 (R1) đòi Envelope nêu file «theo từng Source adapter», trong khi mô hình Source adapter là FR-21 (R2). Ghi rõ R1 chỉ có Source adapter CSS/HTML hiện hữu.
- **Đơn vị NFR-1 chưa đồng nhất:** Scope `changed` «≤ 10 giây trên 100 file» và «≤ 5 giây» trên Chuẩn đích không nêu số file thay đổi.
- **Assumptions Index roundtrip:** 8/8 thẻ inline có trong §11; §11 có 1 mục không có thẻ inline (FR-45 30%) và 1 mục toàn cục («Toàn văn»). Xem Scope honesty cho các ngưỡng chưa gắn thẻ.
- **UJ protagonist:** UJ-1 Minh, UJ-2 phiên agent của Minh, UJ-3 Lan, UJ-4 Quân — đều có tên và ngữ cảnh inline. Đạt.
- **Mục bắt buộc:** đủ cho mức rủi ro và loại sản phẩm (tầm nhìn, người dùng, glossary, FR, NFR, ràng buộc, phạm vi, non-goals, SM có đối trọng, câu hỏi mở, chỉ mục giả định).
