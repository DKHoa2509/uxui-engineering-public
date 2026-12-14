---
stepsCompleted: [1, 2, 3, 4]
inputDocuments:
  - prds/prd-uxui-engineering-2026-12-11/prd.md
  - prds/prd-uxui-engineering-2026-12-11/addendum.md
  - architecture/architecture-uxui-engineering-2026-12-11/ARCHITECTURE-SPINE.md
  - ../specs/spec-uxui-engineering/SPEC.md
  - research/target-repo.md
  - research/audit-2026-12-11/index.md
---
# uxui-engineering - Epic Breakdown

## Overview

Tài liệu này chia các yêu cầu của PRD `prds/prd-uxui-engineering-2026-12-11/prd.md` và các quyết định của spine kiến trúc thành epic và story thi công được. Không có tài liệu UX vì sản phẩm là CLI và dữ liệu, không có giao diện riêng. Từ vựng viết hoa theo PRD §3. Tiêu đề epic và story viết tiếng Anh để khoá trong `sprint-status.yaml` ổn định; nội dung viết tiếng Việt.

Thứ tự epic là thứ tự thi công. R1 = Epic 1–4, R2 = Epic 5–9, R3 = Epic 10, R4 = Epic 11–13. Epic của một bản phát hành chỉ bắt đầu khi bản trước đã đạt. Mỗi story dừng hai lần cho chủ sở hữu duyệt: trước khi viết mã và sau khi xong. Story mang hậu tố chữ (ví dụ 2.6a, 2.6b) là các phần của một story đã được tách cho vừa một phiên thi công; chúng chạy theo thứ tự chữ cái. Câu nhắc tới một story đứng sau chỉ để nêu ranh giới phạm vi, không phải điều kiện để story hiện tại hoàn thành.

Các cổng [C] của quy trình được người soạn tự duyệt theo uỷ quyền của chủ sở hữu ngày 2026-12-11.

## Requirements Inventory

### Functional Requirements
FR-1 [R1]: Không ghi đè Unmanaged file — Mọi Lệnh ghi từ chối khi một đường dẫn sắp ghi đang là Unmanaged file.
FR-2 [R1]: Không mất chỉnh sửa trên Modified managed file — `update`, `rollback` và `init` chạy lại đều dừng khi có Modified managed file thuộc nguồn lệnh định quản lý (AD-8).
FR-3 [R1]: Hai Giao dịch đồng thời cho kết quả như chạy tuần tự — Hai Giao dịch chạy đồng thời trên một Consumer repo kết thúc ở trạng thái mà một thứ tự chạy lần lượt nào đó cũng cho ra.
FR-4 [R1]: Chạy lại `init`/`install` không hạ phiên bản — `init` và `install` trên Consumer repo đã cài áp cùng các chốt hạ phiên bản, đổi major và đổi Kênh như `update`.
FR-5 [R1]: Journal không thể bị lợi dụng và luôn phục hồi được — Phục hồi Giao dịch chỉ đụng tới file mà chính Giao dịch đó đã tạo hoặc thay.
FR-6 [R1]: Backup đáng tin — Backup slot chỉ được tạo từ Giao dịch đã cam kết; Giao dịch thất bại không đẩy slot tốt ra khỏi hạn giữ.
FR-7 [R1]: Release artifact được kiểm trọn vẹn một lần — Nội dung được cài luôn có đúng digest đã kiểm; mọi file trong Release artifact và trong Runtime phải có trong Artifact manifest.
FR-8 [R1]: Sở hữu và dọn dẹp rõ ràng — Cấu hình là nguồn duy nhất cho danh sách Host và Kênh; gỡ cài không để lại rác.
FR-9 [R1]: Exit code đúng hợp đồng cho lỗi dự kiến — Mọi lỗi dự kiến ánh xạ tới exit 1–4 qua Reason code; exit 5 chỉ dành cho lỗi nội bộ.
FR-10 [R1]: Verify không chạy mã và không tin dữ liệu do Consumer repo tự khai — `uxui verify` qua CLI hay MCP chỉ thực thi mã trong Bản cài CLI. Runtime chỉ được đọc như dữ liệu, và chỉ khi digest của nó có trong Trust catalog hoặc người dùng đã khai tin cậy bản dựng cục bộ.
FR-11 [R1]: Scope `changed` và `staged` đúng — Scope `changed` gồm mọi file khác với một mốc git, kể cả file đã sửa chưa commit và file chưa track. Scope `staged` kiểm đúng nội dung đã stage.
FR-12 [R1]: Envelope tự mô tả — Mọi Envelope của verify nêu file đã kiểm theo từng Source adapter, file `UNSUPPORTED`, Check đã chạy, Check đã tắt, số Issue trong Baseline, các khoảng miễn (`conformanceGaps`) và Reason code. Ở R1 chỉ có Source adapter CSS và HTML hiện hữu.
FR-13 [R1]: Bền với input xấu và công bố tính chỉ đọc — Server xử lý mọi dòng JSON-RPC mà không dừng tiến trình, kiểm tham số theo schema đã công bố, và công bố mọi tool là chỉ đọc.
FR-14 [R1]: Đúng project, không cắt hỏng dữ liệu — Tool và resource đều phân giải theo project được chỉ định; kết quả dài được phân trang.
FR-15 [R4]: Theo kịp đặc tả MCP hiện hành — Server thương lượng phiên bản giao thức với client theo đặc tả hiện hành và vẫn phục vụ client dùng cách bắt tay của bản trước.
FR-16 [R1]: Chỉ đóng gói file đã commit — `uxui release build` lấy nội dung từ git tại commit đang build.
FR-17 [R1]: Một nguồn phiên bản — Phiên bản được khai ở một chỗ; mọi nơi khác sinh từ đó.
FR-18 [R3]: Dependency khoá và build tái lập đa hệ điều hành — Dependency được khoá kèm hash ở một lockfile; SBOM sinh từ lockfile; cùng commit cho cùng checksum trên Linux, macOS và Windows.
FR-19 [R1]: Bản cài CLI từ wheel chạy đầy đủ — CLI cài không ở chế độ editable vẫn có toàn bộ mã verifier và dữ liệu Framework.
FR-20 [R1]: Pipeline CI và phát hành cứng — Workflow không nhận input chưa kiểm và ghim action theo commit.
FR-21 [R2]: Mô hình Source adapter theo từng file — Mỗi File UI được giao cho Source adapter theo loại; file không có Source adapter được liệt kê là `UNSUPPORTED` và không làm dừng lượt kiểm.
FR-22 [R2]: Source adapter cho JSX/TSX — Verifier phát hiện giá trị thiết kế thô và lỗi accessibility tĩnh trong file JSX/TSX.
FR-23 [R2]: Tích hợp Tailwind và xuất token — Token của Framework dùng được trong Tailwind v3 và v4, và verifier hiểu cấu hình lẫn cú pháp của cả hai.
FR-24 [R2]: Nhận diện stack và cấu hình đúng — `init` nhận diện stack từ các file khai báo gói và đề xuất App scope, Profile, `sourceRoots`, Source adapter; `doctor` nói thật về khả năng dùng.
FR-25 [R2]: Ngoại lệ có cấu trúc — Người dùng khai ngoại lệ có hạn cho Rule có Check, trong giới hạn của Rule `EXC-002`, và giá trị cấu trúc thông dụng không cần ngoại lệ.
FR-26 [R2]: Lọc Rule theo Task hint đúng nghĩa — Task hint được so khớp theo từ nguyên vẹn, có chuẩn hoá dấu tiếng Việt và bảng từ khoá hai ngôn ngữ.
FR-27 [R2]: Ngữ cảnh gọn theo mặc định — `uxui context` trả tóm tắt theo mặc định và toàn văn theo yêu cầu.
FR-28 [R2]: CLI gọi được từ Consumer repo — Agent trong Consumer repo chạy được lệnh `uxui` trên mọi máy đã cài Bản cài CLI, không phụ thuộc đường dẫn riêng của một máy.
FR-29 [R2]: Host adapter cài được thật — Mỗi Host adapter được công bố là hỗ trợ đều qua một lượt cài thử thật trong CI.
FR-30 [R2]: Skill kích hoạt đúng lúc — Phần mô tả của mỗi Skill nêu khi nào dùng và khi nào không; Skill có quyền ghi vòng đời không tự kích hoạt.
FR-31 [R2]: Một nguồn Projection, gói cài gọn — Framework chỉ tạo một bộ Projection cho các Host đọc chung thư mục; gói cài cho Consumer repo không chứa Host adapter hay file sinh không dùng lúc chạy.
FR-32 [R2]: Managed block đủ dùng — Managed block cho agent biết cách gọi CLI, bảng chọn Skill và luật không kích hoạt cho việc không có UI.
FR-33 [R2]: Tham chiếu trong Skill đúng trên Consumer repo — Mọi đường dẫn và lệnh mà Skill nhắc tới đều tồn tại sau khi cài.
FR-34 [R4]: Danh mục Skill gọn — Danh mục Skill được gộp về nhóm lõi; tri thức theo miền chuyển thành tài liệu tham chiếu nạp theo Profile.
FR-35 [R4]: Hook và Host mới — Người dùng bật được hook tự chạy verify sau khi agent sửa File UI; Cursor và Copilot nhận Skill.
FR-36 [R4]: Đo kích hoạt Skill trên Host thật — Có bộ câu hỏi gán nhãn và lệnh chạy nó trên Host thật, ghi lại tỷ lệ kích hoạt đúng và nhầm.
FR-37 [R3]: Tài liệu trạng thái sinh từ kết quả chạy — Báo cáo xác minh và bảng tương thích được sinh từ đầu ra của CI.
FR-38 [R1]: CI chặn mọi lệch — CI dựng lại file sinh và so với git, chạy bộ trình duyệt và Bộ hồi quy âm ở mỗi PR.
FR-39 [R1]: Mỗi phát hiện nặng có test hồi quy đứng tên — Repo có bảng ánh xạ mỗi phát hiện audit critical hoặc high tới một test, hoặc tới bản phát hành sẽ đóng nó. Một FR chỉ được coi là xong khi các phát hiện nó đóng đã có test.
FR-40 [R3]: Chuẩn mã, bộ test và vệ sinh repo — Mã nguồn tuân giới hạn kích thước file, qua lint và kiểm kiểu; bộ test chia theo miền và có ngưỡng độ phủ.
FR-41 [R3]: Sổ audit được đối chiếu lại — 66 mục của sổ audit v3 có trạng thái hiện hành.
FR-42 [R4]: Biểu đồ đọc được không cần màu — Bảng màu biểu đồ phân biệt được theo độ sáng và có token tách đoạn; có Rule cho dấu hiệu ngoài màu.
FR-43 [R4]: Link phân biệt được với chữ thường — Link trong đoạn văn có dấu hiệu ngoài màu; màu nhấn cho chữ không phải link dùng token riêng.
FR-44 [R4]: Ánh xạ đủ tiêu chí WCAG — Cả 55 tiêu chí WCAG 2.2 mức A và AA có ít nhất một Rule ánh xạ.
FR-45 [R4]: Nhiều Rule kiểm được bằng máy, metadata có nghĩa — Mỗi Rule ghi rõ phần nào do máy kiểm bằng Check nào; tiêu chí đạt viết riêng cho từng Rule.
FR-46 [R4]: Token nhẹ và tôn trọng tuỳ chọn người dùng — CSS token chỉ phát phần khác mặc định; theme theo tuỳ chọn hệ điều hành; có chế độ tăng tương phản; breakpoint dùng được.
FR-47 [R4]: Token sạch — Không còn token mồ côi không lý do, tên theo một quy ước, vòng focus không thể vô hình.
FR-48 [R4]: Theo DTCG 2025.10 — Token có resolver theo đặc tả cho ba trục brand, theme, density; có token tổ hợp cho typography; chấp nhận không gian màu rộng kèm dự phòng sRGB.
FR-49 [R4]: Nội dung mới cho 2026 — Rulebook có thêm bốn nhóm Rule và phần nguồn dẫn đầy đủ.
FR-50 [R4]: Reference consumer đại diện — Có Reference consumer React + Tailwind dùng token của Framework, và hai Reference consumer hiện có hết lỗi đã nêu.
FR-51 [R2]: Token bridge tới token sẵn có — Consumer repo khai Token bridge để dùng tiếp hệ token của mình; verifier coi token đã ánh xạ là hợp lệ và không đòi thay bằng `--ds-*`.
FR-52 [R2]: Baseline cho repo đang chạy — Người dùng ghi Baseline một lần; từ đó verify chỉ FAIL với Issue không có trong Baseline.
FR-53 [R2]: Cấu hình theo App scope — Một Consumer repo khai nhiều App scope, mỗi cái có Profile, `sourceRoots`, Source adapter và trạng thái trong hay ngoài phạm vi.
FR-54 [R2]: Chung sống với Luật dự án và gate sẵn có — Luật dự án đứng trước Rule của Framework nhưng sau sàn bắt buộc (luật, bảo mật, accessibility), và Check trùng với gate sẵn có tắt được có ghi nhận.
FR-55 [R2]: Vị trí cài đặt do người dùng chọn và cảnh báo trước khi ghi — Người dùng chọn thư mục đặt file do `init` tạo, và được cảnh báo khi đích không đi theo git.
FR-56 [R2]: Hợp đồng workflow là nguồn sống — Hợp đồng workflow là nguồn duy nhất sinh ra cấu hình Skill, bảng Task hint và cờ tự kích hoạt.
FR-57 [R2]: Contrast cho token đã bridge — Các cặp vai trò bắt buộc được kiểm contrast trên giá trị token thật của Consumer repo, theo từng App scope và theme.
FR-58 [R1]: Tài liệu không khẳng định quá mức — Mọi dòng trạng thái không có lượt chạy tái lập được bị gỡ hoặc ghi là chưa xác minh.

### NonFunctional Requirements

NFR-1: Hiệu năng. `status` p95 ≤ 2 giây. Verify Scope `changed` p95 ≤ 10 giây khi có 100 file đổi, không tính cài đặt. Trên Chuẩn đích (khoảng 7.000 File UI): Scope `full` ≤ 60 giây, cho phép chạy đa tiến trình và dùng cache; Scope `changed` hoặc `staged` với tối đa 20 file đổi ≤ 5 giây khi cache riêng (AD-21) đã có từ một lượt verify trước trên cùng cây, chỉ trừ các file đổi; lượt đầu khi cache trống (sau clone, khởi động lại máy hoặc dọn thư mục tạm) ≤ 60 giây, bằng ngân sách Scope `full`. Envelope ghi trạng thái cache của lượt để biết số đo thuộc mốc nào. `[ASSUMPTION: 2 giây và 10 giây lấy từ docs/SPEC.md §11; 60 giây và 5 giây lấy từ TR-21; chỉnh theo số đo thật]` `[DECISION 2026-12-14, chủ repo: mốc 5 giây tính khi cache đã có; dưới 5 giây ngay lượt đầu cần chỉ mục bền ngoài thư mục tạm hoặc tiến trình nền, trái NFR-3 và AD-21]`
NFR-2: Không mạng, không đo lường. Không lệnh nào ngoài `check-update` mở kết nối mạng. Không gửi dữ liệu đi đâu.
NFR-3: Ranh giới ghi. Lệnh trên Consumer repo chỉ ghi trong gốc project và thư mục tạm hệ thống. Lệnh chỉ đọc ghi 0 byte vào Consumer repo, kể cả qua git. Cache riêng trong thư mục tạm tuân AD-21.
NFR-4: Nền tảng. Python 3.11 và 3.13 trên Linux, macOS, Windows, kiểm trong CI.
NFR-5: Tương thích ngược. Consumer repo đã cài alpha.1 lên được mọi bản R1–R4 bằng `update`. Cấu hình schema v2, mã exit 0–5, Rule ID và tên token công khai không đổi nghĩa; thay đổi phá vỡ cần migration và ghi changelog.
NFR-6: Bảo trì. Mã chia theo miền nghiệp vụ, mỗi miền có test riêng; hằng số có tên và lý do. Ngưỡng cụ thể ở FR-40.
NFR-7: Ngôn ngữ. Thông báo CLI và nội dung cho agent bằng tiếng Anh; tài liệu kỹ thuật và rulebook bằng tiếng Việt.
NFR-8: Kích thước. Gói cài cho Consumer repo < 1 MiB nén (mốc alpha.1 đang đạt và có test).

### Additional Requirements

- Brownfield, không có starter template. Epic 1 dựng các package nền `kernel` và `frameworkdata` theo spine; mọi epic sau thêm package miền của mình theo sơ đồ phụ thuộc AD-1.
- AD-2: mã lúc chạy nằm trong package `uxui_cli`; Runtime chỉ còn dữ liệu; mọi lệnh git qua `kernel.git`, riêng `doctor` còn được hỏi phiên bản Host qua `kernel` theo AD-2.
- AD-3, AD-20: một generator payload cho ZIP consumer và `uxui_cli/_data`; `frameworkdata` sở hữu Lock, digest Runtime, Trust catalog và `open_runtime`.
- AD-5: `kernel` sở hữu Envelope, trạng thái, Reason code và `exit_code(status, reason_code, release)`; Envelope alpha.1 chỉ được thêm trường.
- AD-6, AD-7, AD-8: mọi Lệnh ghi đi một đường ống; Journal phiên bản 2 với sáu trạng thái có tên; bốn lớp sở hữu `managed`, `modified-managed`, `seeded`, `unmanaged`; Runtime cố định ở `vendor/rulebook/`, trạng thái dưới `.uxui/`.
- AD-9: `design.config.json` là file `seeded`, giữ `schemaVersion` 2, chỉ thêm khoá; một schema và một module mặc định trong `config`.
- AD-10…AD-14: schema facts năm loại; Check khai Rule ID trong module của nó; grammar `typescript` cho `.ts`/`.mts`/`.cts`, `tsx` cho JSX và các đuôi JS theo AD-11; dấu vân tay Issue không dùng số dòng; vai trò token là từ vựng chung.
- AD-15, AD-16: một nguồn một generator; Hợp đồng workflow sinh danh mục Skill; Projection ở `.claude/skills`, `.agents/skills`, `.github/skills`; không ghi hook vào Consumer repo.
- AD-17, AD-23: MCP gọi cùng hàm dịch vụ với CLI; phục vụ `2026-07-28`, `2025-11-25`, `2024-11-05`.
- AD-18, AD-19: build từ git; lockfile có hash; `tests/` phản chiếu package; sổ hồi quy audit là file JSON trong `tests/`.
- AD-21, AD-24: lệnh chỉ đọc kiểm digest trên byte đã nạp; engine verify đa tiến trình; cache ở thư mục tạm của người dùng.
- AD-25: chuyển trạng thái alpha.1 là một bước của planner; `tools/verify.py`, `tools/lint_consumer.py`, `tools/build_tokens.py` thành vỏ mỏng trong R1.
- Chính sách thi công (chủ sở hữu, 2026-12-11): dừng ở mọi story, cả trước khi viết mã (duyệt spec của story) và sau khi xong.

### UX Design Requirements

Không áp dụng: không có tài liệu UX và không có story giao diện. Yêu cầu accessibility của hai Reference consumer nằm trong FR-43 và FR-50.

### FR Coverage Map

FR-1: Epic 2 - Không ghi đè Unmanaged file
FR-2: Epic 2 - Không mất chỉnh sửa trên Modified managed file
FR-3: Epic 2 - Hai Giao dịch đồng thời cho kết quả như chạy tuần tự
FR-4: Epic 2 - Chạy lại `init`/`install` không hạ phiên bản
FR-5: Epic 2 - Journal không thể bị lợi dụng và luôn phục hồi được
FR-6: Epic 2 - Backup đáng tin
FR-7: Epic 2 - Release artifact được kiểm trọn vẹn một lần
FR-8: Epic 2 - Sở hữu và dọn dẹp rõ ràng
FR-9: Epic 2 - Exit code đúng hợp đồng cho lỗi dự kiến
FR-10: Epic 3 - Verify không chạy mã và không tin dữ liệu do Consumer repo tự khai
FR-11: Epic 3 - Scope `changed` và `staged` đúng
FR-12: Epic 3 - Envelope tự mô tả
FR-13: Epic 4 - Bền với input xấu và công bố tính chỉ đọc
FR-14: Epic 4 - Đúng project, không cắt hỏng dữ liệu
FR-15: Epic 11 - Theo kịp đặc tả MCP hiện hành
FR-16: Epic 1 - Chỉ đóng gói file đã commit
FR-17: Epic 1 - Một nguồn phiên bản
FR-18: Epic 10 - Dependency khoá và build tái lập đa hệ điều hành
FR-19: Epic 1 - Bản cài CLI từ wheel chạy đầy đủ
FR-20: Epic 1 - Pipeline CI và phát hành cứng
FR-21: Epic 6 - Mô hình Source adapter theo từng file
FR-22: Epic 6 - Source adapter cho JSX/TSX
FR-23: Epic 6 - Tích hợp Tailwind và xuất token
FR-24: Epic 5 - Nhận diện stack và cấu hình đúng
FR-25: Epic 6 - Ngoại lệ có cấu trúc
FR-26: Epic 9 - Lọc Rule theo Task hint đúng nghĩa
FR-27: Epic 9 - Ngữ cảnh gọn theo mặc định
FR-28: Epic 8 - CLI gọi được từ Consumer repo
FR-29: Epic 8 - Host adapter cài được thật
FR-30: Epic 8 - Skill kích hoạt đúng lúc
FR-31: Epic 8 - Một nguồn Projection, gói cài gọn
FR-32: Epic 8 - Managed block đủ dùng
FR-33: Epic 8 - Tham chiếu trong Skill đúng trên Consumer repo
FR-34: Epic 11 - Danh mục Skill gọn
FR-35: Epic 11 - Hook và Host mới
FR-36: Epic 11 - Đo kích hoạt Skill trên Host thật
FR-37: Epic 10 - Tài liệu trạng thái sinh từ kết quả chạy
FR-38: Epic 1 - CI chặn mọi lệch
FR-39: Epic 1 - Mỗi phát hiện nặng có test hồi quy đứng tên
FR-40: Epic 10 - Chuẩn mã, bộ test và vệ sinh repo
FR-41: Epic 10 - Sổ audit được đối chiếu lại
FR-42: Epic 12 - Biểu đồ đọc được không cần màu
FR-43: Epic 12 - Link phân biệt được với chữ thường
FR-44: Epic 12 - Ánh xạ đủ tiêu chí WCAG
FR-45: Epic 12 - Nhiều Rule kiểm được bằng máy, metadata có nghĩa
FR-46: Epic 13 - Token nhẹ và tôn trọng tuỳ chọn người dùng
FR-47: Epic 13 - Token sạch
FR-48: Epic 13 - Theo DTCG 2025.10
FR-49: Epic 12 - Nội dung mới cho 2026
FR-50: Epic 13 - Reference consumer đại diện
FR-51: Epic 7 - Token bridge tới token sẵn có
FR-52: Epic 7 - Baseline cho repo đang chạy
FR-53: Epic 5 - Cấu hình theo App scope
FR-54: Epic 5 - Chung sống với Luật dự án và gate sẵn có
FR-55: Epic 5 - Vị trí cài đặt do người dùng chọn và cảnh báo trước khi ghi
FR-56: Epic 8 - Hợp đồng workflow là nguồn sống
FR-57: Epic 7 - Contrast cho token đã bridge
FR-58: Epic 1 - Tài liệu không khẳng định quá mức

## Epic List

### Epic 1: Installable Release and Honest Evidence

Người bảo trì phát hành được một bản cài từ wheel chạy đầy đủ, chỉ chứa file đã commit, có một nguồn phiên bản; CI chặn mọi lệch giữa nguồn và file sinh; tài liệu không còn khẳng định PASS ở chỗ đã có phản ví dụ; mỗi phát hiện audit nặng có chỗ đứng trong sổ hồi quy. Nền cho mọi epic sau: package `kernel`, `frameworkdata`, generator payload, CI.

**Bản phát hành:** R1
**FRs covered:** FR-16, FR-17, FR-19, FR-20, FR-38, FR-39, FR-58

### Epic 2: Safe Install, Update, Rollback and Uninstall

Người dùng cài, cập nhật, rollback và gỡ Framework mà không Customer file nào bị ghi đè hay xoá; Giao dịch gián đoạn luôn về Trạng thái nhất quán; exit code đúng hợp đồng.

**Bản phát hành:** R1
**FRs covered:** FR-1, FR-2, FR-3, FR-4, FR-5, FR-6, FR-7, FR-8, FR-9

### Epic 3: Verification You Can Trust

Người dùng tin được chữ PASS: verify chỉ chạy mã của Bản cài CLI, chỉ tin Runtime có trong Trust catalog, Scope `changed`/`staged` gồm đúng file đã đổi, Envelope tự mô tả.

**Bản phát hành:** R1
**FRs covered:** FR-10, FR-11, FR-12

### Epic 4: Robust Read-Only MCP Server

Host đọc Rule, ngữ cảnh và kết quả verify qua MCP mà server không dừng vì input xấu, trả đúng dữ liệu của project được hỏi và không cắt hỏng JSON.

**Bản phát hành:** R1
**FRs covered:** FR-13, FR-14

### Epic 5: Adopt in a Real Monorepo

Người dùng cài Framework vào monorepo thật: stack và App scope được nhận diện đúng, Luật dự án đứng trước Rule của Framework nhưng sau sàn bắt buộc, file do `init` tạo đặt ở nơi người dùng chọn, và không file hạ tầng nào của dự án bị đụng.

**Bản phát hành:** R2
**FRs covered:** FR-24, FR-53, FR-54, FR-55

### Epic 6: Verify React, TypeScript and Tailwind Code

Người dùng chạy verify trên mã JSX/TSX và Tailwind v3/v4 và nhận Issue theo từng file; file chưa hỗ trợ được báo riêng; token của Framework xuất được sang Tailwind và TypeScript.

**Bản phát hành:** R2
**FRs covered:** FR-21, FR-22, FR-23, FR-25

### Epic 7: Keep Existing Tokens, Block Only New Violations

Consumer repo dùng tiếp hệ token sẵn có qua Token bridge, được kiểm contrast trên giá trị token thật, và ghi Baseline để verify chỉ chặn Issue mới.

**Bản phát hành:** R2
**FRs covered:** FR-51, FR-57, FR-52

### Epic 8: Skills Reach Every Host Correctly

Agent trên mỗi Host nhận Skill qua đúng một đường, gọi được CLI, Skill kích hoạt đúng lúc, và mọi cấu hình Skill sinh từ một Hợp đồng workflow.

**Bản phát hành:** R2
**FRs covered:** FR-56, FR-28, FR-29, FR-30, FR-31, FR-32, FR-33

### Epic 9: The Right Rules for the Task

Agent hỏi bằng tiếng Việt hoặc tiếng Anh và nhận đúng nhóm Rule cho việc đang làm trong ngân sách ngữ cảnh nhỏ.

**Bản phát hành:** R2
**FRs covered:** FR-26, FR-27

### Epic 10: Self-Generated Evidence and a Maintainable Codebase

Người rà soát đọc tài liệu trạng thái sinh từ CI; bản phát hành dựng lại giống nhau trên ba hệ điều hành với dependency khoá; mã tuân giới hạn kích thước và có ngưỡng độ phủ; sổ audit v3 được đối chiếu lại.

**Bản phát hành:** R3
**FRs covered:** FR-18, FR-37, FR-40, FR-41

### Epic 11: Agent Experience Upgrades

Danh mục Skill gọn về nhóm lõi, người dùng bật được hook verify qua Host adapter, MCP theo kịp đặc tả hiện hành, và có số đo kích hoạt Skill trên Host thật.

**Bản phát hành:** R4
**FRs covered:** FR-15, FR-34, FR-35, FR-36

### Epic 12: A Current, Machine-Checkable Rulebook

Rule đúng chuẩn hiện hành và được máy kiểm nhiều hơn: biểu đồ đọc được không cần màu, link phân biệt được, đủ ánh xạ WCAG, metadata có nghĩa, bốn nhóm Rule mới.

**Bản phát hành:** R4
**FRs covered:** FR-42, FR-43, FR-44, FR-45, FR-49

### Epic 13: Lean, Standards-Aligned Tokens

Token nhẹ và sạch, tôn trọng tuỳ chọn người dùng, theo DTCG 2025.10, và có Reference consumer React + Tailwind.

**Bản phát hành:** R4
**FRs covered:** FR-46, FR-47, FR-48, FR-50

## Epic 1: Installable Release and Honest Evidence

Người bảo trì Framework phát hành được Bản cài CLI từ wheel chạy đầy đủ, Release artifact chỉ chứa file đã commit và mang một phiên bản thống nhất; CI chặn mọi lệch giữa nguồn và file sinh; tài liệu không còn khẳng định PASS ở chỗ audit đã có phản ví dụ. Epic dựng nền cho mọi epic sau: sổ hồi quy audit, package `kernel`, `tokens`, `rules`, `release`, `frameworkdata`, generator payload và CI. Thứ tự bắt buộc: Story 1.1 (sổ hồi quy) đứng trước mọi story đóng phát hiện; Story 1.2a, 1.2b và 1.2c (tái cấu trúc, theo đúng thứ tự đó vì Verify gói cần `tokens` và `rules` trước khi dời vào `release`) đứng trước 1.5–1.8; Story 1.6a đứng trước 1.6b và 1.7; Story 1.3 và 1.4 phải xong trước khi Epic 3 sửa đường verify.

### Story 1.1: Create the Audit Regression Ledger

As a người rà soát,
I want một sổ JSON ánh xạ mỗi phát hiện audit critical hoặc high tới test hồi quy hoặc tới bản phát hành sẽ đóng nó, và CI tự kiểm sổ đó,
So that không phát hiện nặng nào được ghi «đã đóng» mà không có test chứng minh.

**Acceptance Criteria:**

**Given** bảng PRD §7.2
**When** người bảo trì Framework tạo `tests/audit-regression-ledger.json` (JSON khoá sắp xếp, thụt 2, LF, có `schemaVersion` và JSON Schema đi kèm)
**Then** sổ có ít nhất một mục cho mỗi ID trong `LC-01…LC-08`, `MV-01…MV-06`, `TP-01…TP-04`, `E2E-01…E2E-05`, `SA-01…SA-07`, `CT-01…CT-06` (tập tối thiểu bắt buộc), và nhận thêm mục cho phát hiện mức khác (`medium`, `low`, `DOC-*`); mỗi mục có `severity`, `fr`, `release` (R1, R2, R3 hoặc R4), `status` (`open` hoặc `closed`), `tests` (danh sách tên test) và `proof` (`baseline-cli` hoặc `post-fix-only`)
**And** mục `post-fix-only` có thêm `proofReason` nêu vì sao test không chạy được trên mốc (cần tiêm lỗi nội bộ, hoặc gọi lệnh hay cờ chỉ có sau khi sửa)
**And** sổ ghi `baselineCommit` = `a1e18fb7eca6fbd9c06e62f2b824a10aba40a145` làm mốc «mã alpha.1»; lúc tạo, mọi mục đều `open`

**Given** một mục `closed` có danh sách `tests` rỗng, hoặc trỏ tới tên test không có trong kết quả `pytest --collect-only`, hoặc tên test không chứa ID của mục (so không phân biệt hoa thường và bỏ qua `-`, `_`; ví dụ `test_TP_01_…`, `test_tp01_…` và `test_e2e_05_…` đều hợp lệ)
**When** test kiểm sổ chạy trong CI
**Then** test fail và thông báo nêu ID mục và tên test thiếu
**And** test kiểm sổ cũng fail khi: thiếu một ID của tập tối thiểu; một test có tên mang ID phát hiện mà không được sổ liệt kê; mục `post-fix-only` thiếu `proofReason`; hoặc một test của mục `baseline-cli` import module nào của `uxui_cli` ngoài `uxui_cli.main`

**Given** job CI `audit-regression-proof` lấy đủ lịch sử chứa `baselineCommit`, kiểm đúng SHA rồi cài mã tại mốc đó vào một môi trường ảo riêng (cài editable từ một worktree tạm)
**When** job chạy, bằng trình thông dịch của môi trường đó, mọi test được sổ liệt kê cho các mục `closed` có `proof` là `baseline-cli` (mục `post-fix-only` không chạy trong job này)
**Then** mỗi test phải có kết quả `failed` (lỗi assertion); test `passed` hoặc lỗi lúc thu thập hay dựng fixture (`error`) làm job fail
**And** mọi test được sổ liệt kê, cả `post-fix-only`, pass trên mã của PR trong job chính
**And** test `baseline-cli` chỉ gọi CLI qua helper và chỉ dùng lệnh và cờ có ở alpha.1; trong job này helper ghi lại mọi lời gọi, và lời gọi bị argparse từ chối (exit 2 kèm dòng `usage:` trên stderr) làm job fail, để không test nào «fail ở mốc» chỉ vì cờ chưa tồn tại
**And** fixture mà test `baseline-cli` dùng tự chứa: không gọi hàm, hằng hay generator chỉ có sau khi sửa (ví dụ package `kernel`, generator đóng dấu phiên bản)
**And** trong job `audit-regression-proof`, gốc dữ liệu Framework mà test đọc là worktree tại `baselineCommit`, truyền qua một biến môi trường mà helper đọc
**And** job giữ test của PR và chạy helper từ ngoài checkout PR. Ghi nhận đường dẫn module thực nạp phải thuộc worktree mốc, kể cả khi có checkout PR trên máy. Thiếu commit, import nhầm cây, test bị bỏ qua, không thu thập được test hay assertion không liên quan đều không phải bằng chứng. Nếu chưa có mục `baseline-cli` nào đóng, báo rõ 0 mục cần chứng minh.

**Given** cổng SM-1 khi chốt R1, R2, R3 hoặc R4, với phiên bản đối chiếu theo bảng PRD §7.1
**When** kiểm sổ cùng kết quả test của commit phát hành
**Then** test fail nếu thiếu ID, dời hạn khác §7.2, còn mục đến hạn `open` hoặc thiếu bằng chứng đúng loại. Tập bắt buộc cộng dồn tương ứng là 18, 28, 28 và 36 ID. Từ `4.0.0-beta.1` còn kiểm mọi mục critical/high bổ sung.
**And** fixture lần lượt để mở một ID R1 ở R1, một ID R2 ở R1 rồi R2, một ID R1 mở lại ở R3 và một ID R4 ở R4. Kết quả lần lượt là chặn, cho qua, chặn, chặn, chặn. PR trước hạn vẫn kiểm cấu trúc, bằng chứng và mọi mốc đã qua.

**Given** bộ test ở commit `a1e18fb` có `shutil.which("uxui")` tại `tests/test_v4_suite.py:582-583`
**When** story này hoàn tất
**Then** mọi test gọi CLI qua một helper chạy `sys.executable` với entry point `uxui_cli.main:main`, không qua PATH
**And** helper có tuỳ chọn chạy CLI từ một bản clone git tạm của gốc dữ liệu Framework đang dùng (mã của bản clone đứng đầu đường dẫn import của tiến trình con, cùng trình thông dịch), để test cần sửa cây Framework không đụng checkout thật
**And** một test quét `tests/` và fail khi gặp `shutil.which("uxui")` hoặc lời gọi tiến trình con có phần tử đầu là chuỗi `uxui`

**Given** các test `baseline-cli` của Epic 2 cần Release artifact giả mà cả CLI tại `baselineCommit` lẫn mã đã sửa đều nhận
**When** story tạo helper `tests/ledger/fake_release.py`
**Then** helper dựng một ZIP consumer giả định dạng alpha.1 (thư mục gốc kèm `MANIFEST.json` gồm `version`, `kind: "consumer"`, `files` là bảng đường dẫn → SHA-256, đúng hình dạng `tools/release.py:manifest` tại `a1e18fb`) từ một cây dữ liệu tối thiểu chép sẵn trong `tests/ledger/`, nhận phiên bản làm tham số, và trả đường dẫn ZIP cùng SHA-256 của ZIP
**And** helper chỉ dùng thư viện chuẩn, không import `uxui_cli` hay `tools/`, và ghi ZIP với tham số cố định (thời điểm entry, quyền, thứ tự) nên cùng đầu vào cho cùng byte
**And** một test tự kiểm của helper chạy `init --artifact <zip> --sha256 <digest> --apply` qua helper CLI trên một thư mục tạm và kỳ vọng exit 0; job `audit-regression-proof` chạy test này trên `baselineCommit` như bước kiểm fixture (không phải mục của sổ): test fail ở đó làm job fail, để không test `baseline-cli` nào «fail ở mốc» chỉ vì ZIP giả bị alpha.1 từ chối

**Covers:** FR-39 · **Spine:** AD-19, AD-22 · **Audit:** LC-U5, TP-15

### Story 1.2a: Extract the Kernel Package With the Reason Code Enum

As a người bảo trì Framework,
I want hằng phiên bản, lớp lỗi, enum Reason code cùng hàm `exit_code`, hàm ghi nguyên tử, hàm tìm gốc repo, hàm đường dẫn an toàn và lời gọi git nằm trong package `kernel`,
So that mọi story sau chỉ thêm Reason code vào một enum và mỗi mã có đúng một exit code.

**Acceptance Criteria:**

**Given** mã tại commit `a1e18fb`
**When** tạo `uxui_cli/kernel/` (barrel `__init__.py`, `CLAUDE.md` ≤ 150 dòng) chứa `VERSION`, `UxuiError` và lớp con, hàm ghi JSON và văn bản nguyên tử, `find_repo_root` (dời từ `uxui_cli/context.py`), hàm đường dẫn an toàn (`safe_inside`) và `kernel.git`
**Then** mọi lời gọi tiến trình con `git` trong `uxui_cli/` đi qua `kernel.git` với danh sách tham số cố định, không qua shell
**And** một test fail khi module nào ngoài `kernel.git` gọi `subprocess` với `git` làm phần tử đầu
**And** `verifier.py`, `lifecycle.py` và `main.py` lấy `find_repo_root` từ barrel của `kernel`; `context` chỉ tái xuất nó cho đường import cũ

**Given** package `kernel`
**When** story hoàn tất
**Then** `kernel` có enum Reason code trong đó mỗi mã khai `level` (AD-5): `run` (quyết định cả lượt, mang đúng một trạng thái và một exit code), `check` hoặc `file` (mang trạng thái ở cấp Check hay file, không mang exit code), hoặc `warning` (chỉ dùng làm cảnh báo, không trạng thái, không exit code); hàm `exit_code(status, reason_code, release)` là nơi duy nhất ánh xạ sang exit code, và exit code của lượt verify chỉ suy từ trạng thái gộp; `reasonCode` của lượt là mã nặng nhất trong các mã đã dẫn tới đúng trạng thái gộp của lượt, và trong cùng trạng thái mã cấp `run` đứng trước mã cấp `check` hoặc `file`
**And** mục trong `warnings` của Envelope (`{code, count}`) và finding của `doctor` được dẫn BẤT KỲ mã nào của enum; khi đó trạng thái và exit code của mã không áp cho lượt chạy; nhờ vậy `INCOMPLETE_TRANSACTION`, `PIN_MISMATCH`, `UNINITIALIZED` là mã `run` (lần lượt `BLOCKED` exit 4, `BLOCKED` exit 4, `ERROR` exit 2) mà vẫn là finding của `doctor` như alpha.1 (`uxui_cli/lifecycle.py:1098, 1101, 1104`)
**And** mọi Reason code của alpha.1 được nạp sẵn là mã `run` với exit code hiện hành; mã `run` mang trạng thái theo exit code của bảng PRD §3 (exit 4 → `BLOCKED`, exit 3 → `NOT_RUN`, exit 2 hoặc 5 → `ERROR`), và `ERROR` không tham gia thứ tự gộp; lệnh không phải verify vẫn in `status: "ERROR"` cho mọi lỗi như alpha.1 (kể cả mã exit 4 như `PIN_MISMATCH`)
**And** tới Story 3.4a, verify chưa lấy `status` từ enum cho `INVALID_SCOPE` và `MISSING_CONFIG`: Envelope vẫn in `FAIL` với exit 2 như alpha.1, dù enum đã khai hai mã này là `ERROR`; test duyệt enum không so trạng thái khai với trạng thái verify đang in cho hai mã này
**And** một test duyệt toàn enum và fail khi một mã thiếu `level`, khi mã `run` thiếu trạng thái hoặc exit code, khi mã `check`, `file` hoặc `warning` mang exit code, khi hai mã trùng tên, hoặc khi mã nào ngoài `kernel` tự trả exit code
**And** `CLAUDE.md` của `kernel` ghi luật: story nào phát ra một Reason code mới thì chính story đó có một dòng AC thêm mã vào enum kèm `level`, trạng thái và exit code (exit code chỉ với mã `run`); story này chỉ nạp mã của alpha.1

**Given** đường import cũ `uxui_cli.constants`
**When** module khác import nó
**Then** nó chỉ tái xuất từ barrel của `kernel`, không chứa logic

**Given** test duyệt AST mọi lệnh import trong `uxui_cli/`, `tools/` và `tests/` (kể cả import trong thân hàm)
**When** test chạy
**Then** test fail khi có cạnh ngoài sơ đồ của spine, import sâu vào module nội bộ thay vì barrel, hoặc package nào trong `uxui_cli/` import `tools/`; với `tests/`, test chỉ được import barrel của package (hoặc module phẳng qua bảng bí danh dưới đây), không import sâu
**And** `uxui_cli/lifecycle/inspect/` được khai là subpackage chỉ đọc có barrel riêng, là barrel con duy nhất được import từ ngoài package của nó, và chỉ từ `mcp` và `context`
**And** test có một bảng bí danh module được track quy module phẳng còn lại về nút của sơ đồ AD-1: `uxui_cli/main.py` = `cli`, `uxui_cli/mcp_server.py` = `mcp`, `uxui_cli/verifier.py` = `verify`, `uxui_cli/context.py` = `context`, `uxui_cli/lifecycle.py` và `uxui_cli/ownership.py` = `lifecycle`, `uxui_cli/migration.py` = `config`, vỏ `uxui_cli/constants.py` = `kernel`; story sau tạo vỏ mới (ví dụ `uxui_cli/release_builder.py` = `release` ở Story 1.2c) thì thêm mục trong chính story đó; mục nào là vỏ thì test fail khi vỏ chứa gì ngoài lệnh tái xuất từ barrel của nút đích; mục của module đã bị xoá phải được gỡ khỏi bảng
**And** cạnh chưa gỡ được trong lúc dời mã R1 (cạnh giữa các nút đã quy qua bảng bí danh mà sơ đồ không có, ví dụ `lifecycle.py → release_builder` tức `lifecycle → release`, và `lifecycle.py → context`) nằm trong một danh sách tạm được track; mỗi mục ghi cạnh (module nguồn → module đích) và ID story sẽ gỡ nó
**And** test fail khi một mục thiếu ID story, khi mục không còn xuất hiện trong mã, hoặc khi hằng `VERSION` ≥ `4.0.0-alpha.2` (bản phát hành R1) mà danh sách cạnh tạm còn mục; bảng bí danh được phép còn mục sau R1 (ít nhất `main.py` = `cli`) và chỉ phải rỗng khi Story 10.4 tách `cli` xong, nên test không đòi bảng bí danh rỗng theo `VERSION`

**Given** bộ test hiện có và Bộ hồi quy âm (`tools/mutation_tests.py` qua `tools/run_suite.py`)
**When** chạy trước và sau story
**Then** cả hai vẫn pass, exit code của mọi lệnh trên cùng fixture không đổi, và Envelope `--json` của `uxui status` và `uxui verify --package` giống nhau sau khi bỏ các trường thời gian và mã lượt chạy
**And** không file mã mới nào vượt 300 dòng

**Covers:** FR-17, FR-19 · **Spine:** AD-1, AD-2, AD-5, AD-15

### Story 1.2b: Extract the Tokens and Rules Packages

As a người bảo trì Framework,
I want mô hình token, phép tính contrast và bộ dựng chỉ mục Rule nằm trong package `uxui_cli/tokens` và `uxui_cli/rules`, cùng một hàm trích ID HTML trong `kernel`,
So that Verify gói dời được vào `release` ở story kế tiếp mà không package nào phải import `tools/`, và Bản cài CLI từ wheel có đủ mã mà Verify gói cần.

**Acceptance Criteria:**

**Given** mã tại commit ngay trước story, trong đó `tools/verify.py` import `get_base`, `overlays`, `combinations`, `build_outputs`, `css_name`, `catalog`, `TD` từ `tools/build_tokens.py`, `index` từ `tools/build_rule_index.py`, `scan` và lớp `HTML` từ `tools/lint_consumer.py` (`HTML` chỉ dùng tập `ids` trong `check_link`; `scan` thuộc chế độ consumer), và tự khai `lum`, `ratio`, `contrast` (`tools/verify.py:10-12, 34-39`)
**When** dời `tools/build_tokens.py` cùng `lum`, `ratio`, `contrast` vào `uxui_cli/tokens/`, và `tools/build_rule_index.py` vào `uxui_cli/rules/` (mỗi package có barrel `__init__.py` và `CLAUDE.md` ≤ 150 dòng)
**Then** hàm của `tokens` và `rules` nhận thư mục nguồn (thư mục token, gốc Framework) làm tham số, không tự dò `FRAMEWORK_ROOT` hay đọc hằng của `tools/common.py`
**And** `tokens` và `rules` chỉ import `kernel` qua barrel; test AST của Story 1.2a pass
**And** lỗi ném ra là lớp con `UxuiError` với câu chữ thông báo giữ nguyên như alpha.1

**Given** hàm trích ID HTML mới trong `kernel` (thư viện chuẩn `html.parser`, hàm thuần nhận chuỗi HTML)
**When** chạy nó trên mọi file `.html` được track của repo
**Then** nó trả đúng tập ID mà `lint_consumer.HTML().ids` trả cho cùng file
**And** `check_link` của `tools/verify.py` dùng hàm này; hàm `package()` của `tools/verify.py` không còn dùng tên nào của `tools/build_tokens.py`, `tools/build_rule_index.py` hay `tools/lint_consumer.py`, mà gọi barrel của `tokens`, `rules` và `kernel`; riêng `scan` của chế độ consumer vẫn import từ `tools/lint_consumer.py` cho tới Story 3.1

**Given** `tools/build_tokens.py` và `tools/build_rule_index.py` sau story
**When** đọc mã của chúng và chạy lại mọi generator
**Then** mỗi file chỉ là vỏ mỏng: phân tích tham số, gọi barrel của package, ghi file; tên mà tool khác đang import (`css_name`, `get_base`, `catalog` từ `tools/build_tokens.py` cho `tools/lint_consumer.py`; `get_base`, `resolve`, `css_val` từ `tools/build_tokens.py` và `ratio` từ `tools/verify.py` cho `tools/build_illustrations.py`) vẫn dùng được
**And** `git diff --exit-code` sau khi chạy lại mọi generator trả 0: `tokens/tokens.json`, `tokens/tokens.css`, `tokens/runtime.css`, `tokens/tokens.bundle.json`, `rule-index.json` và SVG trong `images/` không lệch byte

**Given** Bộ hồi quy âm, trong đó `token_copy()` của `tools/mutation_tests.py` vá biến toàn cục `bt.TD` và `vf.TD` (`:21-23`), mọi case dùng `token_copy()` gọi hàm token đọc biến đó (`V-01` hai case và `V-02` qua `vf.contrast`, `bt.get_base`, `bt.overlays` ở `:50-59`; `V-03` «CSS name collision» qua `bt.get_base` ở `:65-66`; `V-14` qua `bt.get_base`, `vf.contrast`, `bt.build_outputs` ở `:147-148`; `V-16` qua `bt.build_outputs`, `bt.get_base`, `vf.contrast` ở `:155-158`), tập `known` khởi tạo bằng `bt.css_name` và `bt.get_base()` ở `:44`, và `rejected()` chỉ bắt `Invalid`, `ValueError`, `OSError`, `KeyError`, `TypeError`
**When** story hoàn tất
**Then** `token_copy()` không vá biến toàn cục nữa mà trả thư mục bản sao, và MỌI lời gọi hàm token trong `tools/mutation_tests.py` (các case vừa kể và khởi tạo `known`) truyền thư mục token qua tham số vào hàm của `tokens` (thư mục token của Framework cho `known`); `V-01`, `V-02`, `V-14`, `V-16` gọi hàm contrast của `tokens`; tìm trong `tools/mutation_tests.py` không còn phép gán `bt.TD` hay `vf.TD`
**And** `rejected()` cùng phần bắt lỗi của `tools/verify.py`, `tools/build_tokens.py` bắt thêm `UxuiError`
**And** Bộ hồi quy âm cho cùng số case, cùng tên case và cùng kết quả như trước story

**Given** bộ test hiện có và Bộ hồi quy âm
**When** chạy trước và sau story
**Then** cả hai vẫn pass; `python tools/verify.py --mode package` cho cùng exit code và cùng đầu ra, và Envelope `--json` của `uxui verify --package` giống nhau sau khi bỏ các trường thời gian và mã lượt chạy
**And** không file mã mới nào vượt 300 dòng

**Covers:** FR-19 · **Spine:** AD-1, AD-2, AD-15, AD-22, AD-25

### Story 1.2c: Move Release Building and Package Verify Into Release

As a người bảo trì Framework,
I want bộ dựng phát hành và Verify gói nằm trong package `release`,
So that các story sau sửa build, payload và Verify gói đúng ở một chỗ, và Verify gói không còn chạy `tools/verify.py`.

**Acceptance Criteria:**

**Given** `uxui_cli/release_builder.py` và hàm `package()` của `tools/verify.py` (sau Story 1.2b nó gọi barrel của `tokens`, `rules`, `kernel`, dùng các hàm `require`, `read`, `load`, `files`, `inside`, `check_manifest`, `environment`, `now` của `tools/common.py`, và chứa kiểm SVG cùng kiểm liên kết Markdown dùng `defusedxml`, `markdown_it`)
**When** chuyển bộ dựng, `package()`, kiểm SVG và kiểm liên kết Markdown vào `uxui_cli/release/` (barrel, `CLAUDE.md`), thay các hàm của `tools/common.py` bằng hàm tương đương của `kernel`, và `tools/verify.py --mode package` chỉ gọi hàm của `release`
**Then** `uxui release build` và `uxui verify --package` chạy mã trong `release`, không còn khởi chạy `tools/verify.py` bằng tiến trình con
**And** `release` chỉ import `tokens`, `rules`, `hosts`, `frameworkdata`, `kernel` qua barrel, không import `tools/` hay `verify`; test AST của Story 1.2a pass
**And** lỗi của `release` ném lớp con `UxuiError` với Reason code có trong enum của `kernel`

**Given** Bộ hồi quy âm chạy `tools/verify.py --mode package` trên một bản sao của thư mục phát hành (case `V-05` «generated CSS edited» và `V-12` «generated rule index drift»)
**When** chạy sau story
**Then** `tools/verify.py` truyền gốc của chính bản sao cho hàm của `release`, nên hai case vẫn thấy lệch và vẫn pass với cùng thông báo (`Generated token drift`, `Rule index drift`)
**And** vỏ `tools/verify.py` vẫn xuất tên `package` (một hàm gọi Verify gói của `release` với gốc truyền vào, trả cùng dict như alpha.1), vì `tools/run_suite.py:10` import `from verify import package`; tên này giữ cho tới story gỡ vỏ (Story 3.2), hoặc `tools/run_suite.py` đổi sang gọi barrel `release` trong chính story này; cách nào cũng vậy, `tools/run_suite.py` chạy được và Bộ hồi quy âm xanh

**Given** đường import cũ `uxui_cli.release_builder`
**When** module khác import nó
**Then** nó chỉ tái xuất từ barrel của `release`; bảng bí danh của test AST (Story 1.2a) có mục `uxui_cli/release_builder.py` = `release` (vỏ), và các mục của `release_builder.py` được gỡ khỏi danh sách cạnh tạm (trừ cạnh từ module phẳng khác tới nó còn ghi story gỡ)

**Given** bộ test hiện có và Bộ hồi quy âm
**When** chạy trước và sau story
**Then** cả hai vẫn pass, và Envelope `--json` của `uxui verify --package` và `uxui release build` trên cùng commit giống nhau sau khi bỏ các trường thời gian và mã lượt chạy
**And** chạy hàm build của mã trước story và của mã sau story trên cùng một cây nguồn cố định (bản clone tại commit ngay trước story, cùng phiên bản và `commitSha`) cho `SHA256SUMS` giống hệt; không so hai lần build mà cây nguồn khác nhau, vì chính story sửa `uxui_cli/` và `tools/verify.py` vốn nằm trong ZIP
**And** không file mã mới nào vượt 300 dòng

**Covers:** FR-17, FR-19 · **Spine:** AD-1, AD-2, AD-15, AD-25

### Story 1.3: Fail CI When Generated Files Drift From Sources

As a người bảo trì Framework,
I want CI chạy lại mọi generator rồi so kết quả với git ở mỗi PR,
So that không ai sửa tay được file sinh mà không sửa nguồn.

**Acceptance Criteria:**

**Given** các generator `tools/build_tokens.py`, `tools/build_rule_index.py`, `tools/build_skills.py`, `tools/build_adapters.py`, `tools/build_illustrations.py` và một danh mục file sinh được track (mỗi mục: đường dẫn → generator → kiểu dấu)
**When** mỗi generator ghi một file được track
**Then** file đó có tên trong danh mục và mang dấu nêu tên generator theo định dạng: file văn bản có cú pháp chú thích (CSS, SVG, TOML, Markdown không có frontmatter) mang dòng đánh dấu ở dòng đầu; Markdown có frontmatter (`SKILL.md`) mang dòng chú thích HTML ngay sau dấu `---` đóng frontmatter; file JSON của Framework có JSON Schema mang một thuộc tính đánh dấu khai trong schema đó; JSON theo DTCG (`tokens/tokens.json`) mang dấu trong `$extensions`; file theo schema bên ngoài (`plugin.json`, `marketplace.json`, `gemini-extension.json`) và file JSON chưa có schema không mang dấu, chỉ có tên trong danh mục
**And** chạy hai lần liên tiếp cho cùng byte; `tools/validate_skills.py` vẫn pass (frontmatter vẫn bắt đầu ở dòng 1) và `tokens/tokens.json` vẫn qua kiểm khoá `$` của `tools/build_tokens.py`
**And** một test fail khi generator ghi file không có trong danh mục, hoặc file trong danh mục thiếu dấu đúng kiểu đã khai
**And** danh mục có JSON Schema; tập kiểu dấu là enum đóng trong schema đó; mỗi đường dẫn có đúng một generator; story sau thêm generator hoặc kiểu dấu mới thì sửa danh mục, schema và test trong chính story đó

**Given** job CI `generated-drift` chạy mọi generator theo thứ tự cố định trên checkout của PR, lấy danh mục file sinh làm nguồn danh sách file phải so
**When** job xong
**Then** job fail khi `git diff --exit-code` khác rỗng hoặc `git status --porcelain` báo file mới chưa track, và in tên từng file lệch
**And** trên commit của PR không có lệch, job pass

**Given** một bản sao git tạm của Framework trong đó `rule-index.json` bị sửa tay một dòng còn nguồn Rule không đổi
**When** chạy cùng lệnh kiểm lệch mà CI dùng
**Then** lệnh trả exit khác 0 và nêu `rule-index.json`
**And** test tương tự với một `SKILL.md` trong `adapters/` bị sửa tay cũng fail

**Given** repo không có `.gitattributes`
**When** thêm `.gitattributes` ép LF cho file văn bản và đánh dấu file nhị phân
**Then** checkout trên Windows với `core.autocrlf=true` cho file văn bản có byte giống checkout trên Linux, kiểm bằng một test so hash blob git với hash file trên đĩa chạy trong job Windows của CI

**Covers:** FR-38 · **Spine:** AD-15, AD-18 · **Audit:** TP-06, TP-17

### Story 1.4: Run Browser and Negative Regression Suites on Every PR

As a người bảo trì Framework,
I want toàn bộ bộ trình duyệt và Bộ hồi quy âm chạy trong CI ở mỗi PR, còn các case không cần trình duyệt chạy được cả khi máy không có Chromium,
So that mọi thay đổi đường verify ở các epic sau đều bị Bộ hồi quy âm canh.

**Acceptance Criteria:**

**Given** Bộ hồi quy âm (`V-01…V-20`) và bộ trình duyệt (`tools/browser_smoke.py`)
**When** liệt kê case
**Then** mỗi case khai cờ cần trình duyệt hay không, và danh mục case là nguồn duy nhất của số case dự kiến

**Given** một máy không có Chromium
**When** chạy bộ
**Then** mọi case không cần trình duyệt vẫn chạy và báo kết quả của chúng
**And** case cần trình duyệt báo `NOT_RUN` kèm Reason code `BROWSER_UNAVAILABLE` (thêm vào enum của `kernel` với `level: check`, trạng thái `NOT_RUN`, không exit code), không báo `PASS`, và kết quả gộp của bộ là `NOT_RUN`; exit 3 của bộ suy từ trạng thái gộp đó, không từ mã

**Given** job CI `browser-and-negative` trên Linux cài Chromium đúng bản mà `playwright==1.57.0` yêu cầu
**When** job chạy ở mỗi PR
**Then** số case đã chạy bằng số case khai trong danh mục (mốc alpha.1: 112 check trình duyệt, 52 case trong 20 nhóm)
**And** job fail khi có case `NOT_RUN`, `FAIL` hoặc số case chạy khác số khai; job và hai bộ không có cờ hay cấu hình nào bỏ qua case hoặc cho phép case fail
**And** phần đầu danh mục case ghi luật AD-25: job này là cổng PR, nên story nào đổi một hành vi mà một case khẳng định thì sửa case đó (và danh mục) trong chính story đó, không để bộ đỏ giữa hai story

**Given** `launch()` của `tools/browser_smoke.py` ở alpha.1 luôn thêm `--no-sandbox` khi có `CHROMIUM_PATH` hoặc tìm thấy `chromium`
**When** sửa
**Then** `launch()` không tự thêm `--no-sandbox`; cờ này chỉ được thêm khi một biến môi trường riêng cho chạy trong container được đặt tường minh
**And** một test kiểm tham số khởi chạy: có `CHROMIUM_PATH` mà không có biến đó thì không có `--no-sandbox`

**Given** một bản sao trong đó một Check của verifier bị vô hiệu hoá có chủ đích
**When** chạy Bộ hồi quy âm
**Then** ít nhất một case fail và bộ trả exit khác 0

**Covers:** FR-38 · **Spine:** AD-25 · **Audit:** TP-08, DOC-04

### Story 1.5: Declare the Version Once and Stamp It Everywhere

As a người bảo trì Framework,
I want phiên bản chỉ khai ở hằng `VERSION` trong `kernel`, mọi nơi khác do một generator đóng dấu,
So that Release artifact không bao giờ mang hai phiên bản khác nhau.

**Acceptance Criteria:**

**Given** hằng `VERSION` trong `uxui_cli/kernel/`
**When** build wheel
**Then** `pyproject.toml` khai `version` là động qua `version = {attr = "uxui_cli.kernel.version.VERSION"}`, trong đó `uxui_cli/kernel/version.py` chỉ chứa phép gán chuỗi literal để setuptools đọc tĩnh mà không import package, và metadata wheel mang dạng chuẩn hoá PEP 440 của hằng
**And** `tools/common.py` không còn khai phiên bản riêng

**Given** danh sách kiểm phiên bản (file dữ liệu được track, là nguồn duy nhất cho generator đóng dấu và cho test) gồm hai phần: `stamped` là file người viết mà generator đóng dấu phiên bản chỉ thay chuỗi phiên bản: `package.json`, `RELEASE.md`, `RULEBOOK.md`, `tokens/README.md` (tại `a1e18fb` dòng 1 là `# Token contract — v3 RC`), `governance/rule-baseline.json`, `tokens/coverage-contract.json`, footer `consumers/enterprise/src/index.html` và `consumers/marketing/src/index.html` (`Rulebook 3.0 RC`); `generated` là file do generator khác ghi: `rule-index.json`, `tokens/tokens.bundle.json`, metadata `SKILL.md`, manifest Host adapter, SVG trong `images/`
**When** chạy generator đóng dấu và mọi generator của Story 1.3 trên bản sao sau khi đổi hằng sang một giá trị mới
**Then** mọi file trong cả hai phần mang giá trị đó: generator đóng dấu chỉ ghi file `stamped`; các generator sẵn có (`tools/build_rule_index.py`, `tools/build_tokens.py`, `tools/build_skills.py`, `tools/build_adapters.py`, `tools/build_illustrations.py`) đọc `VERSION` từ barrel `kernel` để tự ghi phiên bản vào file của chính chúng, và `tools/build_illustrations.py` thay chuỗi literal `v3.0 RC` (`:26`) bằng chuỗi dựng từ `VERSION`, nên mã nguồn `.py` không nằm trong danh sách và mỗi đường dẫn vẫn có đúng một generator
**And** generator đóng dấu cùng các file `stamped` được thêm vào danh mục file sinh của Story 1.3 với kiểu dấu mới `none-stamped` (chỉ có tên trong danh mục, không dòng dấu, để `RULEBOOK.md:1` vẫn là dòng mang phiên bản), schema danh mục được sửa kèm test, và job `generated-drift` chạy cả generator này
**And** `governance/audit-register.md` không thuộc danh sách (sổ v3 chưa đối chiếu, theo `TP-05`)

**Given** test kiểm phiên bản đọc danh sách kiểm phiên bản
**When** một file trong danh sách có chuỗi theo mẫu phiên bản của Framework (SemVer major 3 hoặc 4, dạng PEP 440 tương ứng, nhãn `v3`, `3.0 RC`) khác hằng `VERSION`
**Then** test fail và liệt kê từng `file:dòng`
**And** test chỉ kiểm file trong danh sách, không quét toàn repo; file ngoài danh sách được giữ phiên bản cũ có chủ đích (tài liệu lịch sử, `CHANGELOG.md`, schema v1, `governance/audit-register.md`) không cần miễn trừ
**And** chạy test với danh sách của commit hiện tại trên bản sao tại commit `a1e18fb` cho fail, có ít nhất `package.json:3` và `RULEBOOK.md:1`

**Given** `uxui release build --version X`
**When** X khác hằng `VERSION` của commit đang build
**Then** lệnh dừng với Reason code `RELEASE_VERSION_MISMATCH` (thêm vào enum của `kernel` với `level: run`, trạng thái `ERROR`, exit 2), không tạo file nào trong thư mục ra; `VERSION_MISMATCH` giữ exit 4 cho `install`
**And** khi build dừng vì lỗi ở bất kỳ bước nào sau khi đã tạo `_staging`, thư mục `_staging` bị dọn trong khối `try/finally`; một test tiêm lỗi sau bước dựng `_staging` và xác nhận thư mục ra không còn `_staging` (`MV-19`)

**Given** test hồi quy `test_TP_04_version_stamped_everywhere` (`proof` `baseline-cli`): chạy `uxui release build --out <thư mục tạm>` với phiên bản mặc định qua helper của Story 1.1, mở mọi ZIP và Artifact manifest, và so mọi chuỗi phiên bản Framework trong các đường dẫn của danh sách kiểm phiên bản (cả `stamped` lẫn `generated`) với đầu ra của `uxui --version` (test đọc danh sách như file dữ liệu, không import generator)
**When** chạy trên mã tại `baselineCommit` và trên mã đã sửa
**Then** test fail ở mốc (ví dụ `package.json` trong ZIP nguồn còn `3.0.0-rc.1`) và pass sau khi sửa, và mục `TP-04` trong sổ hồi quy audit chuyển `closed` kèm tên test

**Covers:** FR-17 · **Spine:** AD-15 · **Audit:** TP-04, TP-05, MV-19, CT-13, DOC-06

### Story 1.6a: Generate the Runtime Payload Once for ZIP and Wheel

As a người bảo trì Framework,
I want một generator payload duy nhất trong `release` sinh cùng một cây Runtime cho ZIP consumer và cho `uxui_cli/_data/runtime`, và một package `frameworkdata` là cổng đọc duy nhất của cây đó,
So that Bản cài CLI và Release artifact không bao giờ mang hai payload khác nhau.

**Acceptance Criteria:**

**Given** generator payload trong `uxui_cli/release/`
**When** chạy nó trên checkout của Framework
**Then** nó dựng `uxui_cli/_data/runtime` cùng Artifact manifest của cây đó
**And** `.gitignore` loại `uxui_cli/_data/` trừ `_data/__init__.py`, và `git ls-files uxui_cli/_data` chỉ trả `uxui_cli/_data/__init__.py`

**Given** package `uxui_cli/frameworkdata/` (barrel, `CLAUDE.md`) chỉ import `kernel`
**When** mã cần dữ liệu Framework đi kèm Bản cài CLI
**Then** nó gọi hàm của `frameworkdata`, hàm này đọc `_data` qua `importlib.resources`, cùng hàm tính digest Runtime (SHA-256 của Artifact manifest dạng chuẩn)
**And** một test fail khi module nào ngoài `frameworkdata` đọc `_data`

**Given** Artifact manifest
**When** generator ghi nó
**Then** file có trường phiên bản schema và JSON Schema do `frameworkdata` giữ; test kiểm file thật và một bản sai schema (bản sai bị từ chối)
**And** Release artifact định dạng alpha.1 (chỉ có `MANIFEST.json` gồm `version`, `kind`, `files`) vẫn được mã mới nhận: hàm của `frameworkdata` dựng Artifact manifest trong bộ nhớ từ `version` và `files` (bỏ `kind`), và digest Runtime theo AD-20 tính trên bản dựng đó; test chạy `uxui init --artifact <zip> --sha256 <digest> --apply` với ZIP do helper `tests/ledger/fake_release.py` của Story 1.1 dựng và kỳ vọng exit 0 cùng Runtime khớp `files`

**Given** một checkout trong đó `_data/runtime` bị sửa một byte sau khi dựng
**When** chạy `uxui verify --package --json`
**Then** trạng thái là `FAIL`, exit 1, Envelope nêu digest đầu ra của generator và digest của `_data` khác nhau

**Given** job CI trên cây làm việc sạch
**When** build ZIP consumer rồi giải nén
**Then** digest Runtime của cây giải nén, tính bằng hàm của `frameworkdata`, bằng digest của `_data/runtime`; nếu khác thì job fail

**Covers:** FR-19 · **Spine:** AD-3, AD-15, AD-20, AD-22 · **Audit:** TP-01

### Story 1.6b: Route Framework Data Reads Through Frameworkdata

As a người bảo trì Framework,
I want mọi module đang mở dữ liệu Framework qua `FRAMEWORK_ROOT` chuyển sang gọi `frameworkdata`,
So that Bản cài CLI tìm thấy dữ liệu ở mọi cách cài và thiếu dữ liệu luôn báo lỗi rõ.

**Acceptance Criteria:**

**Given** các module alpha.1 dùng `FRAMEWORK_ROOT` để mở dữ liệu (`main.py`, `context.py`, `lifecycle.py`, `mcp_server.py`, `verifier.py`, `migration.py`)
**When** story hoàn tất
**Then** mỗi chỗ đọc dữ liệu gọi hàm của `frameworkdata`
**And** một test fail khi module nào ngoài `frameworkdata` dùng `FRAMEWORK_ROOT` để mở file dữ liệu

**Given** `uxui init` không có `--artifact`, ở alpha.1 dựng cây consumer bằng `_stage_consumer_from_source(FRAMEWORK_ROOT, …)` gọi `release_builder.populate_distribution` (`uxui_cli/lifecycle.py:295-300`, `:572`)
**When** story hoàn tất
**Then** `init` không `--artifact` lấy cây payload Runtime từ `frameworkdata` (cây `_data/runtime` cùng Artifact manifest của nó) và không gọi hàm nào của `release`
**And** mục `lifecycle.py → release_builder` được gỡ khỏi danh sách tạm của test AST, và Runtime mà `init --apply` cài từ payload giống từng byte Runtime dựng từ ZIP consumer cùng commit

**Given** `_data/runtime` thiếu hoặc rỗng
**When** gọi bất kỳ lệnh nào cần dữ liệu Framework
**Then** lệnh dừng với Reason code `FRAMEWORK_DATA_MISSING` (thêm vào enum của `kernel` với `level: run`, trạng thái `NOT_RUN`, exit 3), thông báo nêu lệnh dựng lại payload, và không lệnh nào trả exit 0 với kết quả rỗng

**Given** bộ test hiện có và Bộ hồi quy âm trên checkout có `_data` đã dựng
**When** chạy trước và sau story
**Then** cả hai vẫn pass, và Envelope `--json` của `status`, `verify --package`, `init --dry-run`, `skills list` trên cùng fixture giống nhau sau khi bỏ các trường thời gian và mã lượt chạy

**Given** test AST của Story 1.2a
**When** chạy sau story
**Then** test vẫn pass, và không có cạnh import mới từ `frameworkdata` tới package nào ngoài `kernel`

**Covers:** FR-19 · **Spine:** AD-1, AD-3, AD-4 · **Audit:** TP-01

### Story 1.7: Make the Wheel Install Run Every Command

As a người dùng Consumer repo,
I want Bản cài CLI cài từ wheel (không editable) chạy được `verify --package`, `init --dry-run` và `skills list` với đủ dữ liệu,
So that tôi dùng được Framework mà không cần checkout mã nguồn.

**Acceptance Criteria:**

**Given** pipeline build chạy generator payload trước khi build wheel
**When** build wheel
**Then** wheel chứa `uxui_cli/_data/runtime` đầy đủ và mọi module `uxui_cli` đang có, và không chứa thư mục `tools/` hay file nào ngoài `uxui_cli`

**Given** wheel cài vào một môi trường ảo sạch, thư mục làm việc là một thư mục tạm không phải checkout Framework
**When** chạy `uxui verify --package --json`
**Then** exit 0, trạng thái `PASS`, Envelope nêu số Rule và số Check contrast bằng số khi chạy trên checkout cùng commit
**And** Verify gói ở chế độ wheel kiểm `_data/runtime` khớp Artifact manifest đi kèm

**Given** cùng môi trường sạch và một Consumer repo tạm rỗng
**When** chạy `uxui init --dry-run --json` và `uxui skills list --json`
**Then** `init --dry-run` trả exit 0 và kế hoạch không có lỗi thiếu schema
**And** `skills list` trả đúng số Skill có trong danh mục Skill của payload, khác 0

**Given** wheel đã cài nhưng `_data/runtime` bị xoá khỏi site-packages
**When** chạy `uxui verify --package`, `uxui init --dry-run` và `uxui skills list`
**Then** mỗi lệnh dừng với `FRAMEWORK_DATA_MISSING`, exit 3

**Given** job CI `wheel-install` trên ma trận Linux, macOS, Windows × Python 3.11 và 3.13
**When** job cài wheel vừa build vào môi trường sạch, chạy ngoài checkout, không có `PYTHONPATH` trỏ về mã nguồn và chạy ba lệnh trên
**Then** job fail khi lệnh nào trả exit khác 0 hoặc `skills list` trả số Skill khác danh mục, hoặc module được nạp từ checkout

**Given** test hồi quy `test_TP_01_wheel_install_runs_commands`
**When** chạy trên mã tại `baselineCommit` và trên mã đã sửa
**Then** test fail ở mốc và pass sau khi sửa, và mục `TP-01` trong sổ hồi quy audit chuyển `closed` kèm tên test

**Covers:** FR-19 · **Spine:** AD-2, AD-3, AD-19 · **Audit:** TP-01

### Story 1.8: Build Release Artifacts From the Committed Tree

As a người bảo trì Framework,
I want `uxui release build` lấy nội dung từ git tại commit đang build và từ chối cây làm việc bẩn,
So that file chưa track như `.env` không bao giờ lọt vào Release artifact.

**Acceptance Criteria:**

**Given** một bản clone git tạm của Framework có `.env` và `.claude/settings.local.json` chưa track, thêm thư mục `build/` và file `.coverage`
**When** chạy `uxui release build --out <thư mục tạm>` không có cờ nào khác, bằng CLI của chính bản clone qua helper của Story 1.1
**Then** không ZIP nào trong thư mục ra chứa bất kỳ file nào trong số đó (sau khi sửa: lệnh dừng với `WORKTREE_DIRTY` nếu cây bẩn, hoặc chỉ đóng gói file được track)
**And** test hồi quy `test_TP_03_untracked_secrets_not_packaged` dựng từ kịch bản này mang `proof` `baseline-cli` và không dùng `--allow-dirty`: trên mã tại `baselineCommit` lệnh trả exit 0 và ZIP chứa `.env` nên test fail; sau khi sửa test pass, và mục `TP-03` trong sổ hồi quy audit chuyển `closed`

**Given** cây làm việc có file đã track bị sửa hoặc có file chưa track không bị ignore
**When** chạy `uxui release build` không có `--allow-dirty`
**Then** lệnh dừng với Reason code `WORKTREE_DIRTY` (thêm vào enum của `kernel` với `level: run`, trạng thái `BLOCKED`, exit 4), không tạo file nào trong thư mục ra
**And** test hồi quy `test_MV_06_build_uses_committed_tree` (`proof` `baseline-cli`): trong bản clone tạm sạch, sửa một file đã track mà không commit rồi chạy `uxui release build --out` không cờ; test fail khi có ZIP chứa nội dung khác blob của commit (alpha.1 đóng gói nội dung cây làm việc), pass sau khi sửa, và mục `MV-06` chuyển `closed`

**Given** cùng cây bẩn
**When** chạy với `--allow-dirty`
**Then** Artifact manifest ghi `commitSha` dạng `<sha>+dirty` và Kênh `dev`, và không ZIP nào chứa file chưa track
**And** danh sách file nguồn lấy từ `git ls-files -z` qua `kernel.git`, generator payload chạy trên bản xuất của commit chứ không trên cây làm việc
**And** test của nhánh `--allow-dirty` được ghi vào sổ với `proof` `post-fix-only` và `proofReason` nêu cờ này chỉ có sau khi sửa

**Given** cây làm việc sạch
**When** build
**Then** `commitSha` không có hậu tố `+dirty`, và một test so từng entry của ZIP nguồn với blob của `git ls-tree -r <commitSha>`: tập đường dẫn và hash nội dung khớp chính xác
**And** build lại từ một clone mới tại cùng commit cho `SHA256SUMS` giống hệt

**Given** Bản cài CLI từ wheel chạy trong một thư mục không phải git checkout của Framework
**When** chạy `uxui release build`
**Then** lệnh dừng với Reason code `NOT_A_FRAMEWORK_CHECKOUT` (thêm vào enum của `kernel` với `level: run`, trạng thái `NOT_RUN`, exit 3), không tạo ZIP nào
**And** job `wheel-install` của CI kiểm hành vi này trên ba hệ điều hành

**Given** fixture `two_releases` tại `tests/test_v4_suite.py:62-68` dựng hai phiên bản từ cùng một nguồn
**When** viết lại fixture
**Then** fixture tạo một clone git tạm, đổi hằng `VERSION`, chạy generator đóng dấu, commit, rồi build bằng chính `uxui release build`
**And** vì fixture dùng hằng trong `kernel` và generator đóng dấu, hai thứ không có ở `a1e18fb`, không test `baseline-cli` nào dùng `two_releases`; vi phạm làm job `audit-regression-proof` fail vì lỗi dựng fixture (`error`) theo luật của Story 1.1

**Covers:** FR-16, FR-19, FR-39 · **Spine:** AD-2, AD-18, AD-19, AD-20 · **Audit:** MV-06, TP-03, TP-15

### Story 1.9a: Harden the CI and Release Workflow Files

As a người bảo trì Framework,
I want workflow CI và phát hành ghim action theo commit, kiểm mọi input và có giới hạn cho từng job,
So that pipeline không nhận input chưa kiểm và không chạy action bị thay ngầm.

**Acceptance Criteria:**

**Given** mọi file trong `.github/workflows/` và trong `templates/ci/` (mẫu CI cho Consumer repo, ở alpha.1 còn `actions/checkout@v4`, `actions/setup-python@v5` tại `templates/ci/uxui-verify.yml:17-18`)
**When** một test đọc từng dòng `uses:`
**Then** test fail khi action nào không ghim theo SHA 40 ký tự kèm chú thích tag (gồm `actions/checkout` v7.0.1, `actions/setup-python` v7.1.0)
**And** repo có `.github/dependabot.yml` cập nhật hệ `github-actions`

**Given** workflow phát hành nhận input phiên bản
**When** workflow chạy
**Then** input chỉ được truyền qua biến môi trường, không có biểu thức `${{ inputs.* }}` nào nằm trong `run:`, và bước đầu fail khi giá trị không khớp mẫu SemVer
**And** workflow chốt bản gọi cổng SM-1 của Story 1.1 trước khi cho phép phát hành. Dựng thử alpha.1 ở Story 1.9b không nâng mốc và không mở R2.
**And** workflow fail khi tag hoặc input khác hằng `VERSION` của commit đang build

**Given** mọi job trong các workflow của `.github/workflows/` và `templates/ci/`
**When** test đọc file workflow
**Then** mỗi job có `timeout-minutes`, mỗi bước `actions/checkout` có `persist-credentials: false`, và mỗi workflow có nhóm `concurrency`

**Given** dependency test `pytest` ghim `8.3.5` (có `PYSEC-2026-1845`)
**When** sửa
**Then** `pyproject.toml` ghim `pytest` ≥ 9.0.3 và CI dùng bản đó (phần vá R1 mà ghi chú của FR-18 nêu; lockfile và SBOM thuộc R3)

**Covers:** FR-20, FR-17, FR-39 · **Spine:** AD-18, AD-19 · **Audit:** MV-13, TP-10, TP-11, TP-12

### Story 1.9b: Rehearse the Release and Ship the Consumer CI Template

As a người bảo trì Framework,
I want workflow phát hành đã chạy thật một lần ở chế độ dựng thử, và mẫu CI cho Consumer repo cài Bản cài CLI từ asset wheel đã kiểm hash,
So that lần phát hành R1 đầu tiên không là lần đầu workflow chạy, và Consumer repo có một đường cài được pin theo hash.

**Acceptance Criteria:**

**Given** workflow phát hành
**When** một test đọc file workflow
**Then** wheel và ZIP được dựng từ bản xuất git của commit (không từ checkout có cài editable), và `SHA256SUMS` có dòng cho file wheel

**Given** workflow phát hành
**When** người bảo trì Framework chạy nó bằng `workflow_dispatch` ở chế độ dựng thử (không tạo GitHub release, không tạo tag)
**Then** lượt chạy thành công và tải lên wheel, ZIP, SBOM và `SHA256SUMS` dưới dạng artifact của lượt chạy
**And** lượt chạy thử dùng hằng `VERSION` hiện hành (`4.0.0-alpha.1`) làm input, nên chốt «tag hoặc input khác `VERSION`» của Story 1.9a pass mà không nâng hằng; story này không nâng `VERSION` (nâng lên `4.0.0-alpha.2` là bước cuối của R1, sau Story 4.4, khi danh sách cạnh tạm của test AST đã rỗng)
**And** mã lượt chạy được ghi vào mục `4.0.0-alpha.2` (chưa phát hành) của `CHANGELOG.md` (kiểm bằng người duyệt)

**Given** mẫu CI cho Consumer repo `templates/ci/uxui-verify.yml`
**When** Consumer repo cần Bản cài CLI từ repo Framework private
**Then** mẫu tải asset wheel bằng `gh release download` với token chỉ đọc lưu ở secret của Consumer repo, kiểm SHA-256 của file wheel so với giá trị độc lập được Consumer pin trong bản mẫu đã triển khai cùng phiên bản cụ thể, sau khi wheel được dựng (bước kiểm fail khi lệch) rồi mới `pip install` file đó
**And** một test chạy bước kiểm của mẫu trên một wheel giả có hash sai và xác nhận bước kiểm trả exit khác 0, không bước `pip install` nào chạy
**And** test với wheel đúng hash đi tới bước cài. Thiếu hash, hash còn là placeholder hoặc tải sai phiên bản đều dừng trước khi cài. Bản mẫu đóng gói không chứa hash của chính wheel đang dựng.
**And** các test của Story 1.9a (action ghim SHA, `timeout-minutes`, `persist-credentials: false`, `concurrency`) vẫn pass trên mẫu mới

**Covers:** FR-20, FR-16 · **Spine:** AD-18, AD-19 · **Audit:** TP-10, TP-11

### Story 1.10: Remove Status Claims Without Reproducible Runs

As a người rà soát,
I want mọi dòng trạng thái mà audit đã có phản ví dụ bị gỡ hoặc ghi chưa xác minh, và tài liệu cũ được đánh dấu đã thay thế,
So that tôi không tin nhầm một chữ PASS không có lượt chạy tái lập được.

**Acceptance Criteria:**

**Given** sổ hồi quy audit có thêm trường `docClaims` cho mỗi mục, liệt kê ID khẳng định bị phản ví dụ (ví dụ `L-02`, `L-03`, `L-10`, `L-11`, `L-12` cho `LC-01…LC-04`; dòng Claude Code, Codex, Antigravity của `docs/compatibility.md` cho `SA-03…SA-05`)
**When** một test đọc `docs/v4-verification-report.md` và `docs/compatibility.md`
**Then** test fail khi còn dòng `PASS`, `MANIFEST_PASS`, `ADAPTER_GENERATED` hoặc `ADAPTER_VALIDATED` cho một khẳng định thuộc mục còn `open`
**And** các dòng đó được sửa thành «chưa xác minh» kèm ID phát hiện

**Given** mục `MV-01` trong sổ hồi quy audit còn `open`
**When** test quét `README.md`, `adapters/mcp/README.md` và `docs/compatibility.md` bằng biểu thức `strictly\s+\*{0,2}read-only` (không phân biệt hoa thường), để bắt cả dạng có dấu in đậm Markdown như `strictly **read-only` ở `README.md:3` và `README.md:96`
**Then** test fail khi có khớp
**And** câu tương ứng của `adapters/mcp/README.md` được sửa trong nguồn sinh của nó (`tools/build_adapters.py:218`) rồi chạy lại generator, không sửa tay file sinh, nên job `generated-drift` của Story 1.3 vẫn pass

**Given** `docs/SPEC.md` và `docs/PLAN.md`
**When** đọc dòng đầu của mỗi file
**Then** có nhãn đã bị thay thế trỏ tới `_bmad-output/planning-artifacts/prds/prd-uxui-engineering-2026-12-11/prd.md`, và một test fail khi nhãn thiếu

**Given** `docs/v4-verification-report.md` nêu số liệu của Bộ hồi quy âm và bộ trình duyệt
**When** story xong
**Then** mỗi dòng còn ghi `PASS` có lệnh tái lập và mã lượt chạy CI; dòng không có thì ghi «chưa xác minh»

**Covers:** FR-58 · **Spine:** AD-19 · **Audit:** DOC-01, DOC-02, DOC-03, DOC-05

## Epic 2: Safe Install, Update, Rollback and Uninstall

Người dùng cài, cập nhật, rollback và gỡ Framework mà không Customer file nào bị ghi đè hay xoá; Giao dịch gián đoạn luôn về Trạng thái nhất quán; exit code đúng hợp đồng. Epic dựng package `lifecycle` theo AD-6, AD-7, AD-8 và đóng `LC-01`…`LC-19`. Thứ tự story là bắt buộc. Story 2.1a, 2.1b, 2.1c và 2.2 là tái cấu trúc, hành vi không đổi, và phải xong trước mọi story sửa lỗi. Story 2.3 đưa Lock và Ownership manifest lên định dạng mới trước khi các chốt dùng tới chúng. Story 2.4 và 2.5 đóng hai phát hiện critical, nên đứng trước các phần còn lại.

### Story 2.1a: Move Lock and Runtime Digest Code Into Frameworkdata

As a người bảo trì Framework,
I want các hàm đọc và ghi Lock, tính digest Runtime và kiểm cây Runtime được dời nguyên trạng từ `uxui_cli/lifecycle.py` sang package `frameworkdata`,
So that Lock và Pin có đúng một chủ theo AD-20, AD-22, và các story sửa định dạng Lock sau chỉ đụng một package.

**Acceptance Criteria:**

**Given** mã tại commit `a1e18fb`, nơi các hàm Lock, digest và kiểm cây Runtime nằm trong `uxui_cli/lifecycle.py`
**When** story hoàn tất
**Then** các hàm đó nằm trong `uxui_cli/frameworkdata/`, `lifecycle.py` gọi chúng qua barrel `frameworkdata/__init__.py`, và trong `lifecycle.py` không còn định nghĩa hàm nào trùng chức năng
**And** không file mã nào trong `frameworkdata` vượt 300 dòng (dung sai 360)

**Given** package `frameworkdata` sau story này
**When** kiểm cấu trúc
**Then** package có `__init__.py` làm barrel và một `CLAUDE.md` ≤ 150 dòng
**And** test duyệt import của AD-1 pass: `frameworkdata` chỉ import `kernel`, và không module nào import sâu vào nội bộ `frameworkdata`

**Given** bộ test hiện có, Bộ hồi quy âm và các lệnh `init`, `install`, `update`, `rollback`, `uninstall`, `status`, `doctor` chạy trên cùng fixture trước và sau khi dời mã
**When** so kết quả
**Then** bộ test hiện có và Bộ hồi quy âm vẫn pass, Envelope `--json` của từng lệnh giống nhau sau khi bỏ trường thời điểm và mã Giao dịch
**And** hash mọi file trong Consumer repo fixture sau mỗi lệnh giống hệt trước khi dời mã, tức hành vi quan sát được không đổi, kể cả các lỗi `LC-01`…`LC-19` chưa sửa

**Covers:** FR-3, FR-4, FR-7 · **Spine:** AD-1, AD-20, AD-22

### Story 2.1b: Move Host and Config Code Into Their Packages

As a người bảo trì Framework,
I want bảng Host, phần thân Managed block, hàm dựng Projection và mã chuyển đổi cấu hình được dời nguyên trạng sang `hosts` và `config`,
So that `lifecycle` chỉ còn lo Giao dịch, và việc sửa Host hay cấu hình ở các story sau không đụng mã ghi file.

**Acceptance Criteria:**

**Given** mã sau Story 2.1a, với bảng Host → thư mục Skill, bảng Host → file hướng dẫn, phần thân Managed block và hàm dựng Projection đang nằm trong `uxui_cli/lifecycle.py` và `uxui_cli/ownership.py`
**When** story hoàn tất
**Then** các phần đó nằm trong `uxui_cli/hosts/` dưới dạng hàm thuần trả Projection và thân Managed block (AD-16), còn việc phân tích và gộp marker Managed block vẫn nằm phía `lifecycle` (AD-8)
**And** hàm chuyển cấu hình v1 → v2, kiểm schema và cấu hình mặc định trong `uxui_cli/migration.py` nằm trong `uxui_cli/config/`, và `migration.py` không còn tồn tại

**Given** hai package `hosts` và `config` sau story này
**When** kiểm cấu trúc
**Then** mỗi package có `__init__.py` làm barrel, một `CLAUDE.md` ≤ 150 dòng, và không file mã nào vượt 300 dòng (dung sai 360)
**And** test duyệt import của AD-1 pass: `hosts` và `config` chỉ import `kernel` và `frameworkdata` qua barrel

**Given** bộ test hiện có, Bộ hồi quy âm và fixture so sánh của Story 2.1a
**When** chạy lại sau story này
**Then** bộ test hiện có và Bộ hồi quy âm vẫn pass, Envelope `--json` và hash mọi file trong fixture giống Story 2.1a
**And** hành vi quan sát được không đổi, kể cả các lỗi `LC-11`, `LC-18` chưa sửa

**Covers:** FR-8 · **Spine:** AD-1, AD-8, AD-9, AD-16

### Story 2.1c: Split the Lifecycle Module Into a Package

As a người bảo trì Framework,
I want phần còn lại của `uxui_cli/lifecycle.py` và `uxui_cli/ownership.py` được tách nguyên trạng thành package `lifecycle` gồm nhiều module nhỏ,
So that mỗi story sửa lỗi sau chỉ sửa đúng một module, và test hồi quy chỉ ra đúng chỗ đã đổi.

**Acceptance Criteria:**

**Given** mã sau Story 2.1b
**When** story hoàn tất
**Then** mã vòng đời nằm trong `uxui_cli/lifecycle/` gồm các module: khoá, Journal và phục hồi, artifact, Backup slot, Ownership manifest, Managed block, subpackage chỉ đọc `uxui_cli/lifecycle/inspect/`, và `commands/` (mỗi lệnh `init`, `update`, `rollback`, `uninstall` một file)
**And** `project_status` và `project_doctor` (alpha.1 ở `uxui_cli/lifecycle.py:1051-1136`) nằm nguyên trạng trong `uxui_cli/lifecycle/inspect/`; `cli` và `mcp` gọi chúng qua barrel của `inspect` cho tới khi Story 4.1a dời phần hàm dịch vụ sang `context`
**And** `uxui_cli/lifecycle.py` và `uxui_cli/ownership.py` không còn tồn tại, và không file mã nào trong `lifecycle` vượt 300 dòng (dung sai 360)

**Given** package `lifecycle` sau story này
**When** kiểm cấu trúc
**Then** package có `__init__.py` làm barrel và một `CLAUDE.md` ≤ 150 dòng; `uxui_cli/lifecycle/inspect/` có `__init__.py` riêng và là barrel con duy nhất mà test AST cho phép import từ ngoài `lifecycle` (AD-1); `mcp` và `context` chỉ được import barrel con này, không import barrel chính của `lifecycle`
**And** test duyệt import của AD-1 pass: `lifecycle` chỉ import `hosts`, `config`, `frameworkdata`, `kernel` qua barrel, và không module nào ngoài `lifecycle` import sâu vào nội bộ của nó
**And** `lifecycle` không còn cạnh tạm nào trong danh sách tạm của test AST: `find_repo_root` lấy từ `kernel` (Story 1.2a), cây payload của `init` lấy từ `frameworkdata` thay cho `release_builder.populate_distribution` (Story 1.6b), còn kết quả nhận diện stack do `cli` gọi `context` rồi truyền vào planner `init` làm tham số (AD-6), nên `lifecycle` không import `context` hay `release`; Envelope `detectedStack` của `init` giữ nguyên

**Given** bộ test hiện có, Bộ hồi quy âm và fixture so sánh của Story 2.1a
**When** chạy lại sau story này
**Then** bộ test hiện có và Bộ hồi quy âm vẫn pass, Envelope `--json` của từng lệnh và hash mọi file trong fixture giống Story 2.1a
**And** hành vi quan sát được không đổi, kể cả các lỗi `LC-01`…`LC-19` chưa sửa

**Covers:** FR-1, FR-2, FR-5, FR-6 · **Spine:** AD-1, AD-6, AD-7, AD-8, AD-22

### Story 2.2: Route Write Commands Through One Planner

As a người bảo trì Framework,
I want mọi Lệnh ghi đi một đường ống ảnh chụp → kế hoạch thuần → cam kết, với một hàm `classify` bốn lớp,
So that mỗi chốt an toàn ở các story sau chỉ cần viết một lần trong planner và áp cho mọi lệnh.

**Acceptance Criteria:**

**Given** một Consumer repo fixture đã cài
**When** `init`, `install`, `update`, `rollback` hoặc `uninstall` chạy
**Then** lệnh dựng một ảnh chụp trạng thái chỉ đọc (Lock, Ownership manifest, cấu hình, hash các đường dẫn liên quan), gọi hàm kế hoạch thuần của `lifecycle`, rồi giao kế hoạch cho bộ cam kết; bộ cam kết lấy khoá rồi mới phục hồi Journal dở, đúng thứ tự alpha.1 (`recover_incomplete_transaction` chạy bên trong `project_lock` ở `uxui_cli/lifecycle.py:665-666, 817-818, 909-910, 978-979`)
**And** dry-run là chính đường ống này dừng sau bước kế hoạch, với Envelope liệt kê từng đường dẫn sẽ tạo, thay hay xoá; dry-run không lấy khoá, không phục hồi Journal dở và không tạo `.uxui/transactions/`, kể cả khi có file Journal đang mở

**Given** hàm kế hoạch nhận một ảnh chụp dựng trong bộ nhớ
**When** test chạy nó với `open`, `os` và `pathlib` bị vá để ném lỗi khi có truy cập đĩa
**Then** hàm trả kế hoạch mà không ném lỗi, tức không làm IO

**Given** `classify` nhận tập đường dẫn `seeded` từ tham số; ở story này lệnh truyền vào danh sách alpha.1 (`design.config.json`, `governance/exceptions.json`, `testing/performance-budget.json`, `testing/support-matrix.json`), và Story 2.3 chuyển sang đọc mục `seeded` của Ownership manifest
**When** gọi `classify` trên bảng test gồm một file có hash khớp Ownership manifest, một file có trong manifest nhưng lệch hash, bốn file trong tập `seeded` truyền vào và một file không có trong manifest
**Then** kết quả lần lượt là `managed`, `modified-managed`, `seeded`, `seeded`, `seeded`, `seeded`, `unmanaged` (AD-8)
**And** cùng file `design.config.json` trả `unmanaged` khi tập `seeded` truyền vào rỗng, tức `classify` không chứa danh sách đường dẫn cứng
**And** `classify` là hàm duy nhất trong mã phân loại sở hữu; tìm trong mã không thấy chỗ nào khác so hash với Ownership manifest để quyết định ghi

**Given** bộ test hiện có, Bộ hồi quy âm và fixture so sánh của Story 2.1a
**When** chạy lại sau story này
**Then** bộ test hiện có và Bộ hồi quy âm vẫn pass, Envelope và hash file trong fixture giống Story 2.1a, tức hành vi quan sát được không đổi
**And** chạy dry-run của mọi Lệnh ghi ghi 0 byte trong Consumer repo (so mtime, kích thước, inode trước và sau), kể cả trên fixture có file Journal đang mở của một Giao dịch dở: file Journal và preimage còn nguyên

**Covers:** FR-1, FR-2, FR-8 · **Spine:** AD-6, AD-8

### Story 2.3: Upgrade Legacy Lock and Ownership Files

As a người dùng Consumer repo đã cài alpha.1,
I want Lock và Ownership manifest của tôi được chuyển lên định dạng mới bởi Lệnh ghi kế tiếp,
So that các chốt sở hữu và tin cậy dùng được trên repo cũ mà tôi không phải cài lại.

**Acceptance Criteria:**

**Given** `frameworkdata` sau story này
**When** ghi Lock
**Then** Lock có trường phiên bản schema, có JSON Schema, và Pin là digest Runtime theo AD-20: SHA-256 của Artifact manifest dạng chuẩn, chỉ gồm phiên bản và bảng đường dẫn → hash
**And** cài cùng một phiên bản hai lần cho cùng Pin, dù thời điểm và commit khác nhau

**Given** `lifecycle` sau story này
**When** ghi Ownership manifest
**Then** manifest có trường phiên bản schema và JSON Schema; mỗi mục `managed` ghi nguồn sinh ra nó (Runtime hay tên lệnh); file `seeded` do `init` tạo được ghi đường dẫn không kèm hash; mỗi thư mục do Framework tạo được ghi thành một mục thư mục (AD-8, AD-22)
**And** `classify` lấy tập `seeded` từ mục `seeded` của Ownership manifest; với manifest alpha.1 chưa có mục này, tập đó là danh sách alpha.1 của Story 2.2

**Given** một Consumer repo do CLI alpha.1 cài (Lock và Ownership manifest định dạng cũ, Pin là SHA-256 của byte `MANIFEST.json`)
**When** chạy `status --json`
**Then** lệnh đọc được định dạng cũ trong bộ nhớ và báo `pinMatch: true`
**And** lệnh ghi 0 byte, Lock và Ownership manifest giữ nguyên byte (AD-25: lệnh chỉ đọc không sửa định dạng cũ)

**Given** cùng Consumer repo alpha.1
**When** chạy `update --apply` tới bản hiện tại
**Then** việc chuyển định dạng là một bước trong kế hoạch: dry-run liệt kê Lock và Ownership manifest sẽ được chuyển, còn `--apply` ghi chúng ở định dạng mới trong cùng Giao dịch
**And** Pin cũ chỉ được nhận khi nó bằng SHA-256 của `vendor/rulebook/MANIFEST.json` trên đĩa; lệch thì exit 4 với Reason code `PIN_MISMATCH` và không đổi gì

**Given** fixture dựng bằng CLI alpha.1 có Customer file trong `src/`, `CLAUDE.md` có nội dung khách quanh Managed block, và một `SKILL.md` khớp hash
**When** chuyển định dạng qua `update --apply`
**Then** hash mọi Customer file giống trước khi chạy và repo ở Trạng thái nhất quán

**Covers:** FR-5, FR-8 · **Spine:** AD-8, AD-20, AD-22, AD-25

### Story 2.4: Refuse Writes Over Unmanaged Files

As a người dùng Consumer repo,
I want mọi Lệnh ghi dừng khi đường dẫn sắp ghi là Unmanaged file hoặc Managed block không rõ chủ,
So that file và đoạn hướng dẫn tôi tự viết không bao giờ bị Framework ghi đè.

**Acceptance Criteria:**

**Given** Consumer repo ở bản cũ và có `.claude/skills/uxui-new/SKILL.md` do khách tự viết
**When** chạy `update --apply` sang một Release artifact có thêm Skill `uxui-new`
**Then** exit 4, Reason code `UNMANAGED_COLLISION`, Envelope nêu đường dẫn, và file khách không đổi byte nào
**And** chốt này nằm trong planner và áp cho `init`, `install`, `update`, `rollback`; test chạy cùng ca va chạm cho cả bốn lệnh

**Given** `CLAUDE.md` có một Managed block marker `uxui-core` mà Ownership manifest không theo dõi, nội dung khác bản sắp ghi
**When** chạy `init --apply`
**Then** exit 4, Reason code `UNMANAGED_COLLISION`, và `CLAUDE.md` không đổi byte nào

**Given** file hướng dẫn có số cặp marker `uxui-core` khác 1 (không cặp nào nhưng có marker lẻ, hoặc hai cặp)
**When** chạy bất kỳ Lệnh ghi nào đụng file đó
**Then** exit 4, Reason code `AMBIGUOUS_MANAGED_BLOCK`, và file không đổi
**And** `uninstall --apply` không gỡ một phần block nào của file đó

**Given** file hướng dẫn có byte không phải UTF-8
**When** chạy Lệnh ghi đụng file đó
**Then** exit 4 với Reason code `NON_UTF8_FILE` và thông báo nêu đường dẫn và cách xử lý, không phải exit 5
**And** `AMBIGUOUS_MANAGED_BLOCK` và `NON_UTF8_FILE` được thêm vào enum của `kernel` với `level: run`, trạng thái `BLOCKED`, exit 4

**Given** sổ hồi quy audit do Epic 1 dựng
**When** chạy bộ test
**Then** có test mang `LC-01` trong tên (ca `update` đè Skill khách) và test mang `LC-06` trong tên (ca block không theo dõi); cả hai fail trên mã alpha.1 và pass sau story này
**And** sổ hồi quy ánh xạ `LC-01` và `LC-06` tới đúng hai test đó, cả hai mục mang `proof: baseline-cli`: test chỉ gọi `init`, `update` với cờ có ở alpha.1 (`--artifact`, `--sha256`, `--to`, `--apply`, `--json`) và Release artifact giả do helper `tests/ledger/fake_release.py` của Story 1.1 dựng, không phụ thuộc mã chỉ có sau khi sửa

**Covers:** FR-1, FR-9 · **Spine:** AD-6, AD-8, AD-5 · **Audit:** LC-01, LC-06, LC-14

### Story 2.5: Stop on Modified Managed Files

As a người dùng Consumer repo,
I want `update`, `rollback` và `init` chạy lại dừng khi tôi đã sửa tay một Managed file,
So that chỉnh sửa của tôi không bị mất khi đổi phiên bản.

**Acceptance Criteria:**

**Given** Consumer repo đã `update` lên bản mới và người dùng thêm một dòng vào `.claude/skills/uxui-build/SKILL.md`
**When** chạy `rollback --to <phiên bản trước> --apply`
**Then** exit 4, Reason code `MODIFIED_MANAGED_FILE`, Envelope nêu đường dẫn, và nội dung đã sửa còn nguyên

**Given** cùng trạng thái có Modified managed file
**When** chạy `update --apply` và `init --apply` (chạy lại)
**Then** cả hai lệnh exit 4 với `MODIFIED_MANAGED_FILE` và không đổi file nào trong Consumer repo

**Given** cùng trạng thái
**When** chạy `update --dry-run`, `rollback --to <phiên bản> --dry-run` và `init` không có `--apply`
**Then** Envelope của cả ba có trường `modifiedManagedFiles` liệt kê đường dẫn đã sửa, kèm Reason code `MODIFIED_MANAGED_FILE` và exit 4
**And** cả ba lệnh dry-run ghi 0 byte

**Given** một mục `managed` do một lệnh khác sinh ra (nguồn khác Runtime) bị lệch hash
**When** chạy `update --apply`
**Then** lệnh không dừng vì mục đó và không đụng tới nó (AD-8)

**Given** sổ hồi quy audit
**When** chạy bộ test
**Then** có test mang `LC-02` trong tên, fail trên mã alpha.1 và pass sau story này, và sổ ánh xạ `LC-02` tới test đó với `proof: baseline-cli` (test chỉ gọi `init`, `update`, `rollback` với cờ có ở alpha.1, Release artifact giả do helper `tests/ledger/fake_release.py` của Story 1.1 dựng)

**Covers:** FR-2 · **Spine:** AD-6, AD-8 · **Audit:** LC-02

### Story 2.6a: Re-Plan Under Lock and Reject Stale Plans

As a người dùng Consumer repo,
I want Giao dịch chụp lại trạng thái sau khi giữ khoá và dừng khi kế hoạch đã cũ,
So that hai lệnh chạy cùng lúc không bao giờ hạ phiên bản hay ghi lên trạng thái mà kế hoạch không thấy.

**Acceptance Criteria:**

**Given** đường ống AD-6
**When** chạy Lệnh ghi có `--apply`
**Then** thứ tự là: ảnh chụp chỉ đọc → kế hoạch → lấy khoá → phục hồi Journal dở (chỉ khi đang giữ khoá) → chụp lại → Journal → cam kết → ghi Lock
**And** ở bước chụp lại: nếu vừa phục hồi thì lập lại kế hoạch từ ảnh chụp mới và Envelope ghi rõ đã phục hồi (trường `recovery`); nếu không thì so dấu vân tay với ảnh chụp đầu
**And** trước khi giữ khoá, lệnh không ghi byte nào trong Consumer repo; test so mtime, kích thước và inode mọi đường dẫn trước và sau bước lấy khoá

**Given** tiến trình A đang giữ khoá và có file Journal đang mở cùng preimage của Giao dịch đang chạy
**When** tiến trình B chạy Lệnh ghi có `--apply`, hoặc chạy cùng lệnh với `--dry-run`
**Then** B không phục hồi Journal của A: B chờ khoá rồi trả exit 4 `CONCURRENT_LOCK`, hoặc chạy sau khi A cam kết; Runtime, preimage và file Journal của A không bị B đụng tới
**And** dry-run không lấy khoá, không phục hồi, ghi 0 byte, và khi thấy file Journal đang mở thì Envelope kế hoạch có mục `{code: "INCOMPLETE_TRANSACTION", count: 1}` trong `warnings`; exit code của dry-run không đổi (mã vẫn là mã `run` của enum, nhưng khi được dẫn trong `warnings` thì trạng thái và exit code của nó không áp, theo Story 1.2a)
**And** khi Journal dở là của tiến trình đã chết, `--apply` phục hồi dưới khoá rồi lập lại kế hoạch; nếu kế hoạch mới chạm một chốt (ví dụ hạ phiên bản) thì lệnh dừng với Reason code của chốt đó và không cam kết

**Given** test chèn một thay đổi vào Lock hoặc vào một Managed file giữa bước lập kế hoạch và bước lấy khoá
**When** Giao dịch chụp lại trạng thái dưới khoá
**Then** dấu vân tay khác → exit 4, Reason code `STALE_PLAN`, không file nào ngoài thư mục Giao dịch bị ghi
**And** Envelope nêu đường dẫn đã đổi

**Given** Consumer repo ở alpha.1 và hai Release artifact alpha.2, alpha.3
**When** chạy song song `update --to alpha.3 --apply` và `update --to alpha.2 --apply`, lặp 20 lần, mỗi lần với thứ tự khởi chạy đảo nhau
**Then** sau mỗi lần Consumer repo ở Trạng thái nhất quán
**And** phiên bản cuối không bao giờ thấp hơn một phiên bản đã cam kết khi không có `--allow-downgrade`; lệnh bị chặn trả exit 4 với một trong `CONCURRENT_LOCK`, `STALE_PLAN`, `DOWNGRADE_REFUSED`

**Given** sổ hồi quy audit
**When** chạy bộ test
**Then** có test mang `LC-03` trong tên, fail trên mã alpha.1 và pass sau story này, và sổ ánh xạ `LC-03` tới test đó với `proof: baseline-cli`
**And** test đó là ca xác định, không dựa vào lặp ngẫu nhiên, và chỉ chạy trên Linux (job `audit-regression-proof` và job chính chạy trên Linux; hệ khác bỏ qua kèm lý do): test mở file khoá ở vị trí của alpha.1 (`.uxui/transactions/` cộng tên file khoá của `project_lock`, `uxui_cli/lifecycle.py:92-130`; mã mới giữ nguyên vị trí này) và giữ `flock(LOCK_EX)` từ phía test, khởi chạy `update --to alpha.2 --apply` qua CLI, rồi chờ tín hiệu tiến trình con đã lập xong kế hoạch và đang chờ khoá: trong `/proc/<pid>/fd` của tiến trình con có một fd trỏ tới file khoá (alpha.1 chỉ mở file này bên trong `project_lock`, sau bước lập kế hoạch ở `:700-815`); chờ tối đa 3 giây, không thấy tín hiệu thì test báo lỗi dựng fixture chứ không coi là fail
**And** ngay khi thấy tín hiệu, test đưa repo sang trạng thái alpha.3 đã cam kết bằng cách chép mọi file từ một repo dựng sẵn (trừ thư mục `.uxui/transactions/`) rồi nhả khoá, tất cả trong vòng 4 giây kể từ tín hiệu, dưới thời gian chờ khoá 5 giây của alpha.1 (`timeout_sec=5.0`); mã mới không đặt thời gian chờ khoá dưới 5 giây; test khẳng định trên alpha.1 repo bị hạ về alpha.2 (test fail), còn sau story này lệnh trả exit 4 với `reasonCode` thuộc {`STALE_PLAN`, `DOWNGRADE_REFUSED`} (không chấp nhận `CONCURRENT_LOCK`) và repo giữ alpha.3
**And** test chỉ gọi CLI với lệnh và cờ có ở alpha.1, dùng Release artifact giả do helper `tests/ledger/fake_release.py` của Story 1.1 dựng
**And** `STALE_PLAN` được thêm vào enum của `kernel` với `level: run`, trạng thái `BLOCKED`, exit 4

**Covers:** FR-3, FR-5 · **Spine:** AD-6 · **Audit:** LC-03

### Story 2.6b: Verify Postconditions Before Writing the Lock

As a người dùng Consumer repo,
I want Giao dịch kiểm Runtime so với Pin trước khi ghi Lock, và kiểm Backup slot trước khi rollback dùng nó,
So that Lock không bao giờ ghi một Pin mà Runtime trên đĩa không khớp.

**Acceptance Criteria:**

**Given** đường ống AD-6 sau Story 2.6a
**When** Giao dịch ghi xong file
**Then** bước kiểm hậu điều kiện chạy sau khi ghi file và trước khi ghi Lock: digest Runtime trên đĩa bằng Pin sắp ghi, và mọi mục `managed` trong Ownership manifest mới khớp hash trên đĩa
**And** Lock chỉ được ghi khi hậu điều kiện đạt

**Given** test tiêm lỗi làm digest Runtime trên đĩa khác Pin của Lock sắp ghi, sau khi file đã được ghi
**When** Giao dịch tới bước kiểm hậu điều kiện
**Then** Giao dịch lùi về preimage, exit 5, Reason code `POSTCONDITION_FAILED` với trạng thái `ERROR`, và Lock cũ không đổi
**And** sau đó repo ở Trạng thái nhất quán của phiên bản trước, hash Customer file giống trước Giao dịch

**Given** một Backup slot có nhãn phiên bản X nhưng chứa Runtime có digest khác Pin trong Lock của chính slot
**When** chạy `rollback --to X --apply` hoặc `rollback --to X --dry-run`
**Then** slot không được dùng: exit 4 với Reason code `BACKUP_INTEGRITY_FAILED` và Consumer repo không đổi
**And** enum của `kernel` có thêm `POSTCONDITION_FAILED` (`level: run`, trạng thái `ERROR`, exit 5) và `BACKUP_INTEGRITY_FAILED` (`level: run`, trạng thái `BLOCKED`, exit 4)

**Covers:** FR-3 · **Spine:** AD-5, AD-6 · **Audit:** LC-03

### Story 2.6c: Tell Lock Contention From Lock System Errors

As a người dùng Consumer repo trên Windows,
I want lỗi hệ thống khi lấy khoá được báo đúng là lỗi hệ thống, không phải «đang có tiến trình khác»,
So that tôi không chờ vô ích hay đi tìm một tiến trình không tồn tại.

**Acceptance Criteria:**

**Given** test vá `msvcrt` để chạy được trên mọi hệ điều hành, và `msvcrt.locking` ném lỗi hệ thống không phải tranh chấp khoá (không phải `EACCES` hay `EDEADLK`)
**When** Lệnh ghi lấy khoá
**Then** lệnh dừng ngay, không thử lại, exit 5 với Reason code `LOCK_SYSTEM_ERROR` và trạng thái `ERROR`, Envelope nêu errno
**And** lệnh không báo `CONCURRENT_LOCK`; `LOCK_SYSTEM_ERROR` được thêm vào enum của `kernel` với `level: run`, trạng thái `ERROR`, exit 5
**And** đây là test mang `LC-19` trong tên, pass sau story này; sổ hồi quy ánh xạ `LC-19` tới nó với `proof: post-fix-only` và `proofReason` «cần vá `msvcrt` trong tiến trình; không tái hiện được qua CLI»

**Given** `msvcrt.locking` ném `EACCES` hoặc `EDEADLK` cho tới hết thời gian chờ khoá
**When** Lệnh ghi lấy khoá
**Then** lệnh thử lại trong thời gian chờ rồi trả exit 4 với Reason code `CONCURRENT_LOCK`, như trên POSIX

**Given** job Windows trong CI
**When** chạy test khoá thật với hai tiến trình
**Then** tiến trình thứ hai trả exit 4 `CONCURRENT_LOCK`

**Covers:** FR-9 · **Spine:** AD-5 · **Audit:** LC-19

### Story 2.7: Journal Transactions With Directional Recovery

As a người dùng Consumer repo,
I want mỗi Giao dịch ghi Journal phiên bản 2 nguyên tử và phục hồi theo đúng hướng,
So that ngắt tiến trình ở bất kỳ bước nào cũng đưa repo về Trạng thái nhất quán mà không đụng file ngoài Giao dịch.

**Acceptance Criteria:**

**Given** một Giao dịch bất kỳ
**When** nó ghi Journal
**Then** Journal có trường phiên bản, khớp JSON Schema do `lifecycle` sở hữu, đi qua đúng thứ tự `PREPARED`, `PREIMAGES_SAVED`, `RUNTIME_SWAPPED`, `FILES_WRITTEN`, `LOCK_WRITTEN`, `COMMITTED`, và liệt kê riêng danh sách file tạo mới và file bị thay
**And** Journal và Lock được ghi bằng hàm ghi nguyên tử của `kernel` (file tạm + đổi tên + fsync); test ngắt giữa lúc ghi không bao giờ để lại file JSON cắt cụt
**And** file Journal đang mở nằm ở vị trí cố định do `frameworkdata` khai (AD-22) và chỉ tồn tại khi Giao dịch chưa cam kết: bước cam kết cuối gỡ nó, nên sau mọi Giao dịch thành công hay phục hồi xong, file đó không còn; test kiểm cả hai trường hợp

**Given** Journal phiên bản 2 hợp lệ schema nhưng giả: liệt kê `README.md` trong danh sách file bị thay (kèm preimage giả trong `pre-<txId>/`) hoặc trong danh sách file tạo mới; hoặc ở trạng thái từ `PREIMAGES_SAVED` trở đi mà thiếu dấu hoàn tất `pre-<txId>/.complete`
**When** chạy Lệnh ghi kế tiếp
**Then** exit 4, Reason code `UNTRUSTED_JOURNAL` (thêm vào enum của `kernel` với `level: run`, trạng thái `BLOCKED`, exit 4), và `README.md` còn nguyên byte
**And** phục hồi chỉ đụng đường dẫn nằm trong vùng Framework sở hữu theo AD-8, do một hàm của `lifecycle` suy độc lập với Journal và với mọi file trong thư mục Giao dịch (Runtime, `.uxui/`, thư mục Projection và file hướng dẫn theo bảng Host của `hosts`, `design.config.json` và file `seeded` ở đường dẫn mặc định; danh sách này cố định trong mã (`SEEDED_ALLOWLIST`), khoá `*Ref` của cấu hình trỏ nơi khác không được theo, và Baseline vào vùng khi story làm đường dẫn của nó cấu hình được); không tin ảnh chụp hay preimage cùng nằm dưới `.uxui/transactions/`
**And** (review Epic 2, R1) trong vùng đó, phục hồi và `repair` chỉ khôi phục hay xoá file Framework chứng minh được đã ghi: Runtime và `.uxui/` luôn được; file khác khi byte khớp hash của Ownership manifest hoặc Skill của một cây Runtime tin cậy (khớp Pin của Lock trên đĩa, có digest trong Trust catalog lệnh nhận từ điểm vào console, hoặc bằng payload của Bản cài CLI); file hướng dẫn chỉ khi phần ngoài Managed block không đổi và Managed block là khối chứng minh được. File không chứng minh được (kể cả cấu hình và file `seeded` của một `init` đầu tiên bị ngắt) được giữ nguyên và liệt kê trong `kept` của kết quả; cây `runtime-pre-`/`vendor-pre-` không tin cậy không bao giờ thay Runtime. Giao dịch vừa thất bại trong cùng tiến trình vẫn phục hồi theo Journal của chính nó
**And** dấu `.complete` được ghi nguyên tử ngay khi chép xong preimage, trước khi Journal sang `PREIMAGES_SAVED`

**Given** test tiêm điểm ngắt ở từng trạng thái trong sáu trạng thái có tên, cộng giữa lúc chép Runtime mới
**When** tiến trình bị ngắt tại điểm đó rồi Lệnh ghi kế tiếp chạy
**Then** trước `LOCK_WRITTEN` phục hồi lùi về preimage; từ `LOCK_WRITTEN` trở đi phục hồi tiến và chỉ dọn dẹp
**And** sau phục hồi repo ở Trạng thái nhất quán, hash Customer file giống trước Giao dịch, và không còn thư mục `pre-*` hay Runtime tạm nào dưới `.uxui/transactions/`

**Given** một file trong danh sách khôi phục đang chỉ đọc (quyền 0444) và Journal ở `RUNTIME_SWAPPED`
**When** phục hồi chạy
**Then** Runtime được khôi phục trước, các file còn lại vẫn được khôi phục, lỗi của file chỉ đọc được gom vào Envelope; phục hồi không dừng ở lỗi đầu tiên
**And** file được khôi phục giữ quyền truy cập đang có trên đĩa, không nhận quyền từ preimage

**Given** sổ hồi quy audit
**When** chạy bộ test
**Then** có test mang `LC-05` trong tên (Journal phiên bản 2 giả liệt kê `README.md`, rồi chạy `init --apply` qua CLI), fail trên mã alpha.1 (alpha.1 không từ chối Journal, exit 0) và pass sau story này, và sổ ánh xạ `LC-05` tới test đó với `proof: baseline-cli`

**Covers:** FR-5 · **Spine:** AD-6, AD-7, AD-22 · **Audit:** LC-05, LC-09, LC-10

### Story 2.8: Recover Legacy Journals With a Repair Command

As a người dùng Consumer repo,
I want Journal do alpha.1 để lại được phục hồi an toàn và có lệnh `uxui repair` cho Journal hỏng,
So that tôi không bao giờ bị kẹt ở trạng thái không lệnh ghi nào chạy được.

**Acceptance Criteria:**

**Given** một Journal hợp lệ do CLI alpha.1 để lại sau khi bị ngắt (không có trường phiên bản, trạng thái `VENDOR_SWAPPED`)
**When** chạy Lệnh ghi kế tiếp
**Then** phục hồi chỉ đụng đường dẫn nằm trong vùng Framework sở hữu theo AD-8, tính bằng hàm vùng của Story 2.7 (độc lập với nội dung Journal), và repo về Trạng thái nhất quán của phiên bản trước
**And** Journal alpha.1 liệt kê một đường dẫn ngoài vùng đó (ví dụ `src/app.ts`) → exit 4, Reason code `UNTRUSTED_JOURNAL`, và `src/app.ts` còn nguyên
**And** test của ca này mang `LC-05` trong tên (Journal định dạng alpha.1 có `touchedFiles` liệt kê `src/app.ts`, chạy `init --apply` qua CLI), fail trên mã alpha.1 vì file bị xoá, và được thêm vào mục `LC-05` của sổ hồi quy (vẫn `proof: baseline-cli`)

**Given** `.uxui/transactions/active.json` bị cắt cụt giữa chừng
**When** chạy `doctor --json`
**Then** Envelope có finding nêu Journal hỏng và chỉ tới lệnh `uxui repair --apply`
**And** `status --json` giữ hành vi alpha.1: exit 0 với `incompleteTransaction: true` (khẳng định ở `tests/test_v4_suite.py:336`), không lỗi vì JSON hỏng, và ghi 0 byte
**And** `uxui repair` không có `--apply` in kế hoạch và ghi 0 byte

**Given** cùng Journal cắt cụt
**When** chạy `uxui repair --apply`
**Then** repo về Trạng thái nhất quán dựa trên Lock và preimage còn trên đĩa, Journal hỏng bị gỡ, và Lệnh ghi kế tiếp chạy được
**And** `repair` đi qua đường ống AD-6 và chỉ đụng file trong vùng Framework sở hữu

**Given** một thư mục chưa cài (không có Lock)
**When** chạy `uxui repair --apply`
**Then** exit 2 với Reason code `UNINITIALIZED` và trạng thái `ERROR`, và không file hay thư mục nào được tạo

**Given** `init --apply` trên một repo git sạch
**When** chạy `git status --porcelain` sau đó
**Then** không đường dẫn nào dưới `.uxui/transactions/` xuất hiện, nhờ một file ignore nằm trong thư mục Giao dịch do Framework sở hữu
**And** `.gitignore` gốc không bị tạo hay sửa; `update --apply` trên repo alpha.1 cũng thêm file ignore đó

**Covers:** FR-5, FR-8 · **Spine:** AD-6, AD-7, AD-8, AD-25 · **Audit:** LC-05, LC-09

### Story 2.9: Keep Backup Slots From Committed Transactions

As a người dùng Consumer repo,
I want Backup slot chỉ được chốt sau khi Giao dịch cam kết và số slot giữ lại đọc từ cấu hình,
So that `update` thất bại không bao giờ xoá mất bản tôi cần để rollback.

**Acceptance Criteria:**

**Given** đường ống AD-6
**When** một `update` cam kết thành công
**Then** Backup slot của phiên bản cũ được chốt sau bước ghi Lock; trước đó slot chỉ nằm ở thư mục tạm trong thư mục Giao dịch
**And** Giao dịch thất bại hoặc bị phục hồi không chốt slot và không xoá slot nào

**Given** repo ở alpha.2 với một slot alpha.1, và `update` sang alpha.3 thất bại ở bước ghi file vì thư mục đích của một Projection mới bị đặt chỉ đọc (POSIX, cách tái hiện được qua CLI trên cả alpha.1 lẫn mã sau sửa, không phụ thuộc cách ghi file)
**When** chạy `update --to alpha.3 --apply` ba lần liên tiếp rồi `rollback --to <SemVer đầy đủ của alpha.1> --apply`
**Then** cả ba `update` không tạo slot mới, còn `rollback` thành công và repo ở Trạng thái nhất quán tại alpha.1

**Given** khoá cấu hình `lifecycle.backupRetention` được thêm vào schema của `config` kèm test
**When** cấu hình không khai khoá đó và có bốn `update` thành công liên tiếp
**Then** còn đúng 2 slot, là hai phiên bản gần nhất (mặc định 2 theo D-09)
**And** khai `lifecycle.backupRetention: 3` thì còn đúng 3; hai slot cùng phiên bản không bao giờ cùng tồn tại

**Given** các slot hiện có
**When** chạy `rollback --to alpha.1`, `rollback --to 4.0` hoặc `rollback --to 4.0.0-alpha`
**Then** exit 2 với Reason code `INVALID_SEMVER` và trạng thái `ERROR` cho chuỗi không phải SemVer đầy đủ, và exit 4 `BACKUP_NOT_FOUND` cho SemVer hợp lệ không khớp chính xác phiên bản ghi trong mô tả slot
**And** việc tìm slot so phiên bản trong mô tả slot, không so tên thư mục

**Given** mô tả Backup slot do `lifecycle` sở hữu (AD-22)
**When** chạy test schema
**Then** file có trường phiên bản schema và JSON Schema do `lifecycle` giữ; test kiểm mô tả slot thật do một `update` tạo và một bản sai schema
**And** slot có mô tả sai schema không được dùng để `rollback`: exit 4 với `BACKUP_INTEGRITY_FAILED`

**Given** sổ hồi quy audit
**When** chạy bộ test
**Then** có test mang `LC-07` trong tên (ba `update` thất bại rồi rollback), fail trên mã alpha.1 và pass sau story này, và sổ ánh xạ `LC-07` tới test đó với `proof: baseline-cli` (test chỉ gọi `init`, `update`, `rollback` với cờ có ở alpha.1, Release artifact giả do helper `tests/ledger/fake_release.py` của Story 1.1 dựng)

**Covers:** FR-6 · **Spine:** AD-6, AD-9, AD-22 · **Audit:** LC-07, LC-15

### Story 2.10a: Guard Reinstall Against Downgrade and Version Drift

As a người dùng Consumer repo,
I want `init` và `install` trên repo đã cài áp cùng chốt phiên bản, major và Kênh như `update`,
So that chạy lại lệnh cài không lặng lẽ hạ phiên bản hay ghi một phiên bản khác với bản tôi chọn.

**Acceptance Criteria:**

**Given** Consumer repo đang ở alpha.2
**When** chạy `init --apply` bằng Bản cài CLI alpha.1
**Then** exit 4, Reason code `CLI_OLDER_THAN_RUNTIME`, và không đổi gì: khi Bản cài CLI có phiên bản thấp hơn Runtime đang cài, chốt này được kiểm trước và thắng `DOWNGRADE_REFUSED` (AD-20); `CLI_OLDER_THAN_RUNTIME` được thêm vào enum của `kernel` với `level: run`, trạng thái `BLOCKED`, exit 4
**And** `DOWNGRADE_REFUSED` dành cho ca Bản cài CLI ≥ Runtime đang cài nhưng phiên bản đích thấp hơn Runtime đang cài
**And** `init`/`install` chạy lại áp cùng chốt đổi major (`MAJOR_UPGRADE_REFUSED`) và Kênh (`CHANNEL_EXCLUDED`) như `update`, nằm trong planner dùng chung

**Given** Consumer repo đã cài một phiên bản và `init --apply` chạy lại để thay Runtime bằng bản cao hơn
**When** Giao dịch cam kết
**Then** có Backup slot của phiên bản cũ theo quy tắc của Story 2.9
**And** `init --apply` chạy lại với đúng phiên bản và Pin đang cài là no-op: exit 0 và 0 byte bị ghi

**Given** Release artifact có Artifact manifest ghi phiên bản `4.0.0-alpha.1`
**When** chạy `install --version 9.9.9 --artifact <zip> --sha256 <digest> --apply`
**Then** exit 4, Reason code `VERSION_MISMATCH`, phiên bản so sánh lấy từ Artifact manifest, và không đổi gì

**Given** `init` không có `--artifact` (cài từ payload của Bản cài CLI)
**When** chạy kèm `--version 7.0.0`
**Then** exit 2 với Reason code `INVALID_INPUT` và trạng thái `ERROR`, và không đổi gì
**And** chạy không có `--version` thì trường `channel` của Lock là `dev` (FR-4); trường này giữ nghĩa của alpha.1 là Kênh của Runtime đã cài (alpha.1 suy bằng `semver_channel` từ phiên bản Runtime, `uxui_cli/lifecycle.py:635, 789`), và Runtime dựng từ payload của Bản cài CLI là bản dựng cục bộ nên mang Kênh `dev`; Kênh đăng ký của Consumer repo không được ghi vào Lock mà chỉ nằm ở `agentIntegration.channel` của cấu hình (AD-9), và Lock không có trường mới nào cho Kênh
**And** provenance trong Lock không bịa: `assetSha256` là `null` (không có Release artifact) thay vì bằng `manifestSha256`, `assetName` là một giá trị cố định nêu nguồn là payload của Bản cài CLI, và `commitSha` lấy từ Artifact manifest của payload hoặc `null`; lệnh không gọi `git` trên thư mục chứa mã CLI, nên cài từ wheel hay từ cây làm việc bẩn không sinh commit giả

**Given** sổ hồi quy audit
**When** chạy bộ test
**Then** có test mang `LC-04` trong tên, fail trên mã alpha.1 và pass sau story này, và sổ ánh xạ `LC-04` tới test đó với `proof: baseline-cli`
**And** test đó chỉ gọi CLI với cờ có ở alpha.1: `init --apply` từ payload để repo ở phiên bản của Bản cài CLI (đọc bằng `uxui --version`), rồi `init --artifact <ZIP phiên bản thấp hơn> --sha256 <digest> --apply`; trên alpha.1 repo bị hạ im lặng và không có Backup slot, sau story này exit 4 `DOWNGRADE_REFUSED` và repo không đổi; Release artifact giả do helper `tests/ledger/fake_release.py` của Story 1.1 dựng

**Covers:** FR-4 · **Spine:** AD-6, AD-20 · **Audit:** LC-04, LC-13

### Story 2.10b: Check Runtime Trust Before Installing

As a người dùng Consumer repo,
I want mọi Lệnh ghi kiểm mức tin cậy của cây Runtime sắp cài qua một Trust catalog đi kèm Bản cài CLI,
So that không Runtime không rõ nguồn gốc nào được cài vào repo của tôi nếu tôi không cho phép tường minh.

**Acceptance Criteria:**

**Given** story này tạo Trust catalog (file được track trong `frameworkdata`, nằm ngoài payload, chỉ thêm dòng) và hàm kiểm mức tin cậy trong `frameworkdata` theo AD-4; Epic 3 dùng lại hàm này, không tạo bản thứ hai
**When** test gọi hàm tin cậy với ba ca: digest có trong Trust catalog, digest bằng digest payload của chính Bản cài CLI, project chưa có Lock
**Then** kết quả lần lượt là `catalog`, `local-dev`, `cli-bundled`
**And** mọi digest khác trả `UNTRUSTED_RUNTIME`, mã được thêm vào enum của `kernel` với `level: run`, trạng thái `BLOCKED`, exit 4
**And** hàm tin cậy nhận Trust catalog làm tham số; chỉ điểm vào console nạp catalog đi kèm package rồi truyền xuống; tìm trong `uxui_cli/` không thấy biến môi trường hay cờ CLI nào đổi được catalog
**And** (R1) `init`, `update`, `repair`, `rollback` và `uninstall` đều nhận catalog đó từ điểm vào console và truyền digest của nó xuống phục hồi Giao dịch dở chạy trước lệnh; phục hồi không tự nạp catalog (Story 2.7)

**Given** planner của `init`, `install`, `update` kiểm cây Runtime sắp cài bằng chính hàm tin cậy đó
**When** cây có digest không thuộc Trust catalog và khác digest payload của Bản cài CLI
**Then** exit 4, Reason code `UNTRUSTED_RUNTIME`, và không đổi gì
**And** cùng ca kèm `--allow-untrusted-runtime` thì cài được, và Lock ghi rõ mức tin cậy đã bị ghi đè

**Given** Trust catalog lúc được tạo ở story này
**When** đọc file
**Then** nó chứa digest Runtime của `4.0.0-alpha.1`, tính bằng hàm digest của `frameworkdata` trên cây consumer dựng từ git tại commit `a1e18fb` theo AD-18, không lấy từ thư mục `dist/` trên máy (bị gitignore, và bản cục bộ dựng từ commit khác)
**And** một test dựng lại cây consumer từ một worktree git tạm tại `a1e18fb`, tính lại digest và so bằng dòng `4.0.0-alpha.1` trong catalog
**And** file có trường phiên bản schema và JSON Schema do `frameworkdata` giữ; test kiểm file thật và một bản sai schema

**Given** story này dựng runner test trong `tests/` gọi điểm vào của `uxui_cli.main` với Trust catalog mở rộng (catalog đi kèm package cộng digest các Release artifact giả do test dựng); digest của ZIP do `tests/ledger/fake_release.py` dựng được chính helper đó tính theo định nghĩa AD-20 (SHA-256 của dạng chuẩn gồm `version` và bảng đường dẫn → hash lấy từ `MANIFEST.json`), chỉ bằng thư viện chuẩn, không import `frameworkdata`
**When** các test đang dùng Release artifact giả chạy sau story này: test `LC-01`, `LC-02`, `LC-03`, `LC-04`, `LC-07` của Story 2.4 đến 2.10a, test tự kiểm của helper (Story 1.1), test nhận ZIP định dạng alpha.1 (Story 1.6a), và các test của `tests/test_v4_suite.py` dùng fixture `two_releases`
**Then** story này sửa chúng để gọi CLI qua runner (hoặc truyền catalog mở rộng qua tham số khi gọi hàm trong tiến trình), và tất cả vẫn pass mà không dùng `--allow-untrusted-runtime`
**And** trên mã `a1e18fb` (điểm vào chưa nhận catalog) runner gọi CLI như thường, nên job `audit-regression-proof` vẫn chạy được nhóm đó; sổ hồi quy giữ `proof: baseline-cli` cho `LC-01`…`LC-04`, `LC-07`
**And** runner chỉ import `uxui_cli.main`, đúng luật test trong sổ hồi quy của Story 1.1
**And** một test thường của job chính (không thuộc sổ hồi quy) so digest do helper tính với digest do hàm của `frameworkdata` tính trên cùng ZIP: phải bằng nhau, để định nghĩa digest trong `tests/` không trôi khỏi AD-20

**Given** commit phát hành phiên bản X
**When** workflow phát hành của Epic 1 chạy
**Then** workflow fail nếu Trust catalog của chính commit đó không chứa digest Runtime của X; dòng mới được thêm bằng hàm của `frameworkdata` trước commit phát hành, và test so với commit trước chứng minh không dòng cũ nào bị sửa hay xoá
**And** test: Consumer repo cài X, rồi hàm tin cậy của `frameworkdata` chạy trong Bản cài CLI X+1 (fixture hai bản phát hành của Story 1.8) trả mức `catalog` cho Runtime đó; verify đầy đủ với `runtimeTrust` trong Envelope thuộc Story 3.3

**Covers:** FR-4, FR-10 (phần nền), FR-39 · **Spine:** AD-4, AD-18, AD-19, AD-20, AD-22

### Story 2.11: Read Each Release Artifact Exactly Once

As a người dùng Consumer repo,
I want Release artifact được đọc một lần, kiểm trọn vẹn và cài đúng các byte đã băm,
So that không ai chèn được nội dung chưa kiểm vào Runtime của tôi.

**Acceptance Criteria:**

**Given** test vá hàm băm để thay file ZIP trên đĩa ngay sau khi băm xong, bằng một ZIP khác có Artifact manifest tự nhất quán
**When** chạy `install --apply` với digest của ZIP gốc
**Then** nội dung được cài là bản đã băm, hoặc lệnh dừng với exit 4; không bao giờ cài nội dung của ZIP thay thế
**And** sổ hồi quy có test mang `LC-08` trong tên, pass sau story này, và sổ ánh xạ `LC-08` tới test đó với `proof: post-fix-only` và `proofReason` «cần vá hàm băm trong tiến trình để tráo ZIP ngay sau khi băm; cửa sổ race không tái hiện được qua CLI»; job `audit-regression-proof` không chạy test này

**Given** Release artifact có digest khớp nhưng chứa `node_modules/x.js` hoặc `.git/hooks/y` không có trong Artifact manifest
**When** chạy `install --apply`
**Then** exit 4, Reason code `MANIFEST_MISMATCH`, và Consumer repo không đổi
**And** hàm kiểm cây Runtime của `frameworkdata` không còn danh sách thư mục bỏ qua (AD-20)

**Given** Consumer repo đã cài
**When** thêm `vendor/rulebook/node_modules/inject.js` rồi chạy `status --json`
**Then** Envelope báo `pinMatch: false` kèm lỗi toàn vẹn nêu đường dẫn thừa

**Given** Release artifact chứa một trong các tên `CON`, `aux.md`, `trail.`, `trail `, `a:b.md`, `q?.md`
**When** chạy `install --apply` trên Linux, macOS và Windows trong CI
**Then** mọi trường hợp exit 4 với Reason code `ARCHIVE_UNSAFE_NAME` trước khi giải nén bất kỳ file nào
**And** `ARCHIVE_UNSAFE_NAME` và `ARCHIVE_PATH_CONFLICT` được thêm vào enum của `kernel` với `level: run`, trạng thái `BLOCKED`, exit 4

**Given** Release artifact chứa hai đường dẫn chỉ khác nhau sau chuẩn hoá NFC rồi casefold (ví dụ `café.md` dạng NFC và dạng NFD)
**When** chạy `install --apply` trên Linux, macOS và Windows trong CI
**Then** mọi hệ điều hành trả exit 4 với Reason code `ARCHIVE_DUPLICATE_CASEFOLD` (mã alpha.1, giữ nghĩa cũ) trước khi giải nén bất kỳ file nào

**Given** Release artifact có một file và một thư mục trùng đường dẫn (ví dụ `skills` là file và `skills/a/SKILL.md`)
**When** chạy `install --apply`
**Then** exit 4 với Reason code `ARCHIVE_PATH_CONFLICT`, không phải exit 5

**Covers:** FR-7, FR-9 · **Spine:** AD-4, AD-20 · **Audit:** LC-08, LC-12, LC-14, LC-16

### Story 2.12: Make Configuration the Source of Hosts and Channel

As a người dùng Consumer repo,
I want danh sách Host và Kênh chỉ lấy từ `design.config.json`, và Framework không tự sửa file đó,
So that Lock, Projection và cấu hình của tôi luôn khớp nhau và tôi biết chỉ có một chỗ để đổi.

**Acceptance Criteria:**

**Given** Consumer repo đã cài với `design.config.json` đã tồn tại
**When** chạy `init --agents claude,gemini --apply`, `install --agents claude --apply` hoặc `update --channel preview --apply`
**Then** exit 2 với Reason code `CONFIG_IS_SOURCE` và trạng thái `ERROR`, Envelope nêu khoá cấu hình cần sửa, và không đổi gì (AD-9)
**And** `CONFIG_IS_SOURCE` và `CONFIG_INVALID` được thêm vào enum của `kernel` với `level: run`, trạng thái `ERROR`, exit 2

**Given** cấu hình khai Host `claude` và `gemini` đã cài; người dùng xoá `gemini` khỏi cấu hình
**When** chạy `update --apply`
**Then** mọi Projection `managed` chỉ thuộc Host bị bỏ bị xoá, Managed block trong file hướng dẫn chỉ thuộc Host đó được gỡ, và các mục đó rời khỏi Ownership manifest
**And** danh sách Host trong Lock (khoá `adapters`) sau Giao dịch bằng danh sách Host trong cấu hình; Kênh đăng ký chỉ đọc từ `agentIntegration.channel` của cấu hình khi planner áp chốt Kênh, không được chép vào Lock; trường `channel` của Lock giữ nghĩa alpha.1 là Kênh của Runtime đã cài (Story 2.10a), và story này không thêm trường nào vào Lock

**Given** một `update`, `rollback`, `uninstall` hoặc `init` chạy lại bất kỳ
**When** so hash `design.config.json` trước và sau
**Then** file không đổi byte nào: nó là `seeded` và không Lệnh ghi nào ghi vào nó sau khi `init` tạo
**And** `rollback --apply` không ghi cấu hình từ Backup slot; bản cấu hình trong slot chỉ được đọc để hiện khác biệt trong kế hoạch
**And** vì `rollback` không còn ghi cấu hình, nó không còn từ chối với `ROLLBACK_CONFIG_CONFLICT` khi người dùng đã sửa cấu hình (mã giữ trong enum, ghi changelog); story này sửa đoạn `tests/test_v4_suite.py:286-292` để khẳng định `rollback --apply` thành công và cấu hình giữ nguyên chỉnh sửa của người dùng

**Given** `design.config.json` schema 1, hoặc schema 2 còn ba trường `rulebookVersion`, `packageManifestSha256`, `packagePath`
**When** chạy bất kỳ lệnh nào
**Then** chuyển đổi chỉ diễn ra trong bộ nhớ bằng hàm thuần của `config`; ba trường cũ chỉ được đọc khi chuyển đổi rồi bị bỏ qua; file trên đĩa không đổi
**And** khi có Lock, `verify`, `context` và verifier consumer `tools/lint_consumer.py` (đi trong Runtime) lấy Pin từ Lock, đọc Lock qua barrel `frameworkdata` (chủ của Lock theo AD-22, không tự phân tích file Lock), và Runtime ở vị trí cố định `vendor/rulebook/` (AD-8), không từ `packagePath`/`packageManifestSha256`
**And** khi chưa có Lock, mọi lệnh đọc bỏ qua `packagePath`, `packageManifestSha256` và thư mục Runtime của project, vì đó là dữ liệu do chính repo bị kiểm khai (AD-4, mức `cli-bundled`): `uxui verify` và `context` dùng payload của Bản cài CLI qua `frameworkdata`, và `tools/lint_consumer.py` không còn so `packageManifestSha256` (bỏ `tools/lint_consumer.py:55-57`); `context` không còn trả `pinStatus` `V3_PINNED_OK`/`V3_PIN_MISMATCH` (`uxui_cli/context.py:234-241`) mà trả `UNINITIALIZED` như repo chưa cài, ghi changelog; mức tin cậy trong Envelope (`runtimeTrust`) và phép kiểm Trust catalog cho lệnh đọc thuộc Story 3.3
**And** không còn kiểm `rulebookVersion` bằng phiên bản Runtime (bỏ `require` ở `tools/lint_consumer.py:26`), JSON Schema cấu hình v2 không còn bắt buộc `rulebookVersion`, và case `V-13 version` của `tools/mutation_tests.py:132` đổi sang một đột biến vẫn bị từ chối cả sau Story 3.3: bản sao consumer được ghi Lock bằng hàm ghi Lock của `frameworkdata` (Pin = digest Runtime đã cài), rồi case sửa Pin trong Lock; kỳ vọng lượt verify bị từ chối với thông báo lệch Pin và, khi Envelope có trường này, `reasonCode` `PIN_MISMATCH`; không dùng đột biến `packageManifestSha256`, vì trường đó bị bỏ qua ở repo chưa có Lock; Bộ hồi quy âm xanh với cùng số case và cùng tên case trong chính story này (AD-25)
**And** changelog có mục nêu thay đổi nghĩa của ba trường này (NFR-5)

**Given** `design.config.json` là một mảng JSON
**When** chạy `update --apply` hoặc `status --json`
**Then** exit 2 với Reason code `CONFIG_INVALID` và trạng thái `ERROR`, không phải exit 5
**And** cùng mã `CONFIG_INVALID` áp cho cấu hình là chuỗi, số hay `null`; `INVALID_INPUT` chỉ dùng cho tham số CLI sai

**Given** bản sao `consumers/enterprise` với `design.config.json` `schemaVersion: 1`, chưa có khoá `agentIntegration` (chưa khai Host hay Kênh)
**When** chạy `init --apply` không cờ Host hay Kênh, rồi `update --apply`
**Then** `design.config.json` giữ nguyên byte (vẫn schema 1); chuyển đổi trong bộ nhớ lấy danh sách Host và Kênh mặc định từ module mặc định của `config` (Host `claude`, `codex`, `gemini` như mặc định của alpha.1), Lock ghi đúng danh sách Host đó (Kênh đăng ký không vào Lock), và `update` dùng lại cùng danh sách nên không Projection nào bị xoá giữa hai lệnh (không tái diễn `LC-11`)
**And** `init --agents claude --apply` trên cùng repo trả exit 2 `CONFIG_IS_SOURCE`, Envelope nêu khoá `agentIntegration.hosts` để người dùng tự thêm; sau khi người dùng thêm khoá đó với `["claude"]`, `update --apply` gỡ Projection và Managed block của `codex`, `gemini`
**And** story này sửa `test_l15_l16_v3_migration_unicode_and_no_ui` (`tests/test_v4_suite.py:352-370`): không còn khẳng định cấu hình trên đĩa thành `schemaVersion` 2, mà khẳng định byte cấu hình giữ nguyên và verify vẫn exit 0

**Covers:** FR-8, FR-9 · **Spine:** AD-8, AD-9, AD-16, AD-25 · **Audit:** LC-11, LC-13, LC-14

### Story 2.13: Clean Up Uninstall and Bound Write Targets

As a người dùng Consumer repo,
I want gỡ cài không để lại rác và Lệnh ghi chỉ chạy đúng trên gốc đã cài,
So that tôi gỡ Framework sạch sẽ và không lệnh nào vô tình đụng sang repo cha hay thư mục chưa cài.

**Acceptance Criteria:**

**Given** một Consumer repo đã cài có Backup slot, với Ownership manifest ghi các thư mục do Framework tạo (định dạng của Story 2.3, AD-8)
**When** chạy `uninstall --apply`
**Then** mọi thư mục do Framework tạo mà đã rỗng sau khi gỡ file (ví dụ `.claude/skills/uxui-build/`, `vendor/rulebook/`) bị xoá; thư mục có Customer file còn nguyên
**And** Backup slot còn lại theo mặc định; `uninstall --apply --purge-backups` xoá cả Backup slot
**And** với repo cài bằng alpha.1 (manifest không ghi thư mục), thư mục được coi là do Framework tạo khi nó là cha của một Projection từng có trong Ownership manifest và rỗng sau khi gỡ

**Given** một thư mục không có Lock
**When** chạy `update`, `rollback`, `uninstall` hoặc `repair`, mỗi lệnh một lần với `--apply` và một lần ở dry-run (`--dry-run`, hoặc không `--apply` với `repair`)
**Then** cả hai chế độ exit 2 với Reason code `UNINITIALIZED` và trạng thái `ERROR`, và không file hay thư mục nào được tạo, kể cả `.uxui/`

**Given** Consumer repo đã cài ở `repo/` và thư mục con `repo/packages/web` chưa cài
**When** chạy `uninstall --project repo/packages/web` hoặc `update --project repo/packages/web`, mỗi lệnh với `--apply` và với `--dry-run`
**Then** exit 2 với `UNINITIALIZED`; lệnh không leo lên `repo/` và không đổi file nào trong `repo/`

**Given** `CLAUDE.md` là symlink tương đối tới `AGENTS.md` cùng repo, với Host `claude` và `codex`
**When** chạy `init --apply`
**Then** kế hoạch nêu `CLAUDE.md` là symlink tới `AGENTS.md`, Managed block được ghi đúng một lần vào `AGENTS.md`, và symlink giữ nguyên
**And** file hướng dẫn là symlink trỏ ra ngoài repo, trỏ tới file không phải file hướng dẫn, hoặc là symlink lồng nhiều tầng → exit 4 với Reason code `SYMLINK_FORBIDDEN`

**Covers:** FR-8 · **Spine:** AD-6, AD-8 · **Audit:** LC-10, LC-17, LC-18

## Epic 3: Verification You Can Trust

Người dùng tin được chữ PASS: verify chỉ chạy mã của Bản cài CLI, chỉ tin Runtime có trong Trust catalog, Scope `changed`/`staged` gồm đúng file đã đổi, và Envelope tự mô tả phần đã kiểm lẫn phần chưa kiểm. Thứ tự bắt buộc: Story 3.1 (dời verifier consumer, hành vi không đổi trừ việc gỡ `node --check`) đứng trước mọi story sửa đường verify, vì Bộ hồi quy âm phải canh hành vi cũ trước khi sửa. Story 3.2 đứng trước 3.3 vì kiểm tin cậy chỉ có nghĩa khi verify không còn chạy mã trong Runtime. Story 3.4a (Reason code và exit code) rồi 3.4b (gộp trạng thái và khoảng miễn trong engine) dựng mô hình kết quả mà 3.5, 3.6, 3.7, 3.8 dùng.

### Story 3.1: Move the Consumer Verifier Into the Verify Package

As a người bảo trì Framework,
I want logic verify consumer đang nằm trong `tools/lint_consumer.py` và `uxui_cli/verifier.py` được dời vào package `uxui_cli/verify`, dùng lại `tokens` và `rules` đã tách ở Story 1.2b, và lời gọi `node --check` trên file của Consumer repo bị gỡ,
So that các story sửa lỗi sau của epic này sửa đúng một chỗ trong Bản cài CLI, verify không khởi chạy tiến trình nào trỏ vào file của Consumer repo, và Bộ hồi quy âm canh được hành vi cũ trong lúc dời.

**Acceptance Criteria:**

**Given** mã sau Epic 2, trong đó `tokens` và `rules` cùng helper trích ID HTML đã tách ở Story 1.2b, `find_repo_root` và đường dẫn an toàn nằm trong `kernel` (Story 1.2a), hàm kiểm cây Runtime nằm trong `frameworkdata` (Story 2.1a)
**When** dời `tools/lint_consumer.py` và `uxui_cli/verifier.py` vào package `verify`, có `__init__.py` làm barrel và một `CLAUDE.md` ≤ 150 dòng
**Then** mọi file mã mới ≤ 300 dòng (dung sai 360); `verify` lấy `find_repo_root`, đường dẫn an toàn và lớp lỗi từ barrel `kernel`, kiểm cây Runtime qua barrel `frameworkdata`, và dùng lại tên token, helper trích ID HTML của Story 1.2b mà không chép mã
**And** test duyệt AST của AD-1 pass: `verify` chỉ import `tokens`, `rules`, `config`, `frameworkdata`, `kernel` qua barrel; không import `context`, `lifecycle` (kể cả `lifecycle.inspect`) hay `tools/`; mục `uxui_cli/verifier.py` = `verify` được gỡ khỏi bảng bí danh module của test AST (Story 1.2a), và cạnh nào chưa gỡ được phải nằm trong danh sách tạm của test kèm số story sẽ gỡ
**And** vì `uxui_cli/verifier.py` bị gỡ, story sửa dòng import `from uxui_cli.verifier import run_verify` của `tests/test_v4_suite.py` sang barrel `uxui_cli.verify` trong chính story này; test duyệt AST của AD-1 áp cả cho `tests/` và fail khi test nào import module đã gỡ hay import sâu vào nội bộ `verify`

**Given** bộ test hiện có và Bộ hồi quy âm (`tools/mutation_tests.py`) chạy trên mã trước khi dời
**When** chạy lại cả hai trên mã sau khi dời
**Then** cả hai pass với cùng số case và cùng tên case; `tools/mutation_tests.py` lấy `css_issues` và `validate_config` từ barrel `verify` (trực tiếp hoặc qua vỏ `tools/lint_consumer.py`) mà không đổi kỳ vọng của case nào
**And** Envelope của `uxui verify --json` trên từng Reference consumer giống từng trường với bản trước khi dời, trừ `runId`, `timestamp` và danh sách `warnings` mới ở nhóm cuối của story này

**Given** các file `tools/verify.py` và `tools/lint_consumer.py` sau khi dời
**When** đọc mã của chúng
**Then** phần verify consumer của mỗi file chỉ là vỏ mỏng: phân tích tham số rồi gọi hàm dịch vụ trong barrel `verify`, không chứa logic kiểm
**And** `python tools/verify.py --mode consumer --root <Reference consumer>` cho cùng exit code và cùng danh sách Issue như trước khi dời

**Given** Reference consumer `enterprise` có `src/app.js`, và một bản sao thêm `src/broken.js` chứa `const = ;`
**When** chạy verify consumer qua hàm dịch vụ của `verify` và qua vỏ `tools/verify.py --mode consumer` trên cả hai, một lần có `node` trên PATH và một lần test gỡ `node` khỏi PATH
**Then** không tiến trình `node` nào được khởi chạy, không có Issue `JS-SYNTAX`, bản sao cho cùng trạng thái với bản gốc, và lần không có `node` không còn trả `NOT_RUN`
**And** Envelope có mục `{code: "JS_SYNTAX_NOT_CHECKED", count}` trong danh sách `warnings`, với `count` bằng số file `.js`/`.mjs` đã chọn (1 ở `enterprise`, 2 ở bản sao); mã này được thêm vào enum của `kernel` với loại `warning`, không mang exit code và không đổi trạng thái
**And** `CHANGELOG.md` ghi việc gỡ Issue `JS-SYNTAX` và việc máy không có Node không còn trả `NOT_RUN`; tìm `JS-SYNTAX` và `--check` trong `uxui_cli/`, `tools/`, `tests/` không còn kết quả, và case hay test nào từng dựa vào chúng được sửa trong story này

**Covers:** FR-10 · **Spine:** AD-1, AD-2, AD-22, AD-25

### Story 3.2: Run Verify Only From the Installed CLI

As a người dùng Consumer repo,
I want `uxui verify` qua CLI và qua MCP chỉ chạy engine nằm trong Bản cài CLI và chỉ đọc Runtime như dữ liệu,
So that một PR sửa file trong `vendor/rulebook/` không thể tự cấp PASS hay chạy mã trên máy tôi và trên CI.

**Acceptance Criteria:**

**Given** một Consumer repo đã cài, trong đó `vendor/rulebook/tools/verify.py` bị thay bằng script ghi file `PWNED` vào gốc repo rồi in `{"status":"PASS"}`
**When** chạy `uxui verify --json` và gọi tool MCP `uxui_verify` trên repo đó
**Then** sau cả hai lần chạy không có file `PWNED` nào được tạo, Envelope không có `status` `PASS` do script đó in ra, và kết quả đến từ engine của package `verify`
**And** test hồi quy `test_mv01_runtime_script_never_executed` (CLI) và `test_mv01_mcp_verify_never_executes_runtime` (MCP) dựng từ kịch bản này fail trên mã alpha.1 và pass trên mã đã sửa; cả hai được ghi cho `MV-01` trong sổ hồi quy audit (FR-39) với `proof` `baseline-cli`, vì chỉ gọi `uxui verify --json` và `uxui mcp serve` có ở alpha.1
**And** khi mục `MV-01` của sổ chuyển `closed` nhờ hai test trên, story khôi phục câu «strictly read-only» đã bị Story 1.10 gỡ: sửa trong `README.md` và trong nguồn sinh `tools/build_adapters.py` rồi chạy lại generator cho `adapters/mcp/README.md` (không sửa tay file sinh, job `generated-drift` của Story 1.3 vẫn pass); test quét của Story 1.10 chỉ chặn câu này khi `MV-01` còn `open` nên vẫn pass, và `DOC-03` được ghi vào sổ là đóng bởi `test_mv01_mcp_verify_never_executes_runtime` với `proof` `baseline-cli`

**Given** payload Runtime do generator của `release` sinh cho ZIP consumer và cho `uxui_cli/_data/runtime`
**When** liệt kê mọi file trong payload
**Then** không file nào có đuôi `.py`, `.pyc`, `.sh`, `.js`, `.mjs`, `.cjs` hoặc có bit thực thi
**And** Consumer repo alpha.1 chưa `update` (Runtime còn `vendor/rulebook/tools/*.py`) chạy `uxui verify` thì không file nào trong `vendor/rulebook/` được thực thi hay import, kiểm bằng test đặt `sitecustomize.py` và script ghi file vào thư mục đó

**Given** bộ test của package chạy với một hook bắt mọi lời gọi `subprocess`, `os.exec*`, `runpy` và `importlib` từ đường dẫn ngoài `uxui_cli`
**When** chạy toàn bộ test của `verify`
**Then** tiến trình con duy nhất được khởi chạy là `git`, và chỉ qua `kernel.git`
**And** không lời gọi `importlib` hay `runpy` nào trỏ vào đường dẫn trong Consumer repo

**Given** Bộ hồi quy âm và `tools/run_suite.py` đang chạy script trong Runtime: `consumer_run` của `tools/mutation_tests.py` và `tools/run_suite.py:22` gọi `vendor/rulebook/tools/verify.py`, còn case `V-05` (generated CSS edited) và `V-12` (generated rule index drift) chạy `tools/verify.py --mode package` trong một bản sao của ZIP consumer
**When** story này gỡ script khỏi payload
**Then** `consumer_run` và `tools/run_suite.py` gọi `uxui verify --json --project <gốc>` qua trình thông dịch đang chạy (không qua PATH) và đọc `status`, `issues`, `error` từ Envelope; hai case `V-05` và `V-12` gọi hàm Verify gói trong barrel `release` (Story 1.2c) với gốc là bản sao đã sửa
**And** `tools/run_suite.py` thôi `from verify import package` và gọi Verify gói qua barrel `release`, nên khi vỏ `tools/verify.py` bị gỡ thì không file nào trong `tools/` còn import nó; một test tìm `from verify import` trong `tools/` không còn kết quả
**And** Bộ hồi quy âm pass với cùng số case, cùng tên case và cùng kỳ vọng như trước story, và `tools/run_suite.py` vẫn trả `PASS` trên ZIP consumer của commit đang build

**Given** mẫu CI `templates/ci/uxui-verify.yml` sau khi sửa
**When** một test lint đọc các bước của workflow
**Then** mẫu cài Bản cài CLI từ wheel kiểm hash sha256 theo cơ chế của Story 1.9b rồi chạy `uxui verify --json`; không bước nào chạy, `pip install -r` hay import một đường dẫn dưới `vendor/rulebook/`
**And** mọi dòng `uses:` của mẫu ghim theo SHA 40 ký tự kèm chú thích tag, bước `actions/checkout` có `persist-credentials: false`, và job có `timeout-minutes`; test lint fail khi thiếu một điều trên, và được ghi cho `TP-13` (kèm `TP-10` phần mẫu CI) trong sổ hồi quy audit với `proof` `post-fix-only`, `proofReason` «test đọc file mẫu của cây đang kiểm, không gọi CLI»

**Given** một fixture autouse của bộ test vá `socket.socket.connect`, `socket.socket.connect_ex`, `socket.create_connection` và `socket.getaddrinfo` để ném lỗi khi đích là địa chỉ mạng, nhưng không chặn socket `AF_UNIX`, `socket.socketpair()` hay kênh liên tiến trình cục bộ
**When** chạy toàn bộ bộ test của `uxui_cli`
**Then** chỉ test của `check-update` được miễn fixture này, và mọi test khác pass (NFR-2)
**And** một test dưới fixture chạy `concurrent.futures.ProcessPoolExecutor` với hai tiến trình và nhận đủ kết quả, còn một test khác gọi `socket.create_connection(("example.com", 443))` và nhận lỗi của fixture

**Covers:** FR-10 · **Spine:** AD-2, AD-3, AD-17, AD-19, AD-24, AD-25 · **Audit:** MV-01, TP-13, TP-10, DOC-03

### Story 3.3: Trust Runtime Data Only Through the Trust Catalog

As a người dùng Consumer repo,
I want verify chỉ dùng dữ liệu Runtime khi digest của nó nằm trong Trust catalog hoặc bằng digest payload của chính Bản cài CLI, và khi repo chưa có Lock thì chỉ dùng dữ liệu đi kèm Bản cài CLI,
So that một PR hạ mức một Rule rồi sinh lại Artifact manifest và Lock cho khớp không làm verify PASS.

**Acceptance Criteria:**

**Given** một Consumer repo có Runtime khớp một bản phát hành có digest trong Trust catalog
**When** sửa `vendor/rulebook/` để hạ mức `FND-001` từ MUST xuống MAY, sinh lại Artifact manifest và ghi Pin mới vào Lock cho khớp, rồi chạy `uxui verify --json`
**Then** Envelope có `status` `BLOCKED`, `reasonCode` `UNTRUSTED_RUNTIME`, exit 4
**And** cùng kịch bản qua tool MCP `uxui_verify` cho cùng `status` và `reasonCode`

**Given** ba Consumer repo: một có Runtime với digest trong Trust catalog, một có Runtime dựng từ payload của chính Bản cài CLI đang chạy (digest không có trong Trust catalog), một chưa có Lock
**When** chạy `uxui verify --json` trên từng repo
**Then** Envelope lần lượt có `runtimeTrust` `catalog`, `local-dev`, `cli-bundled`
**And** repo mức `catalog` dùng Runtime `4.0.0-alpha.1` dựng từ git tại `a1e18fb`, hoặc Runtime của một bản phát hành giả khi test chạy CLI qua runner test của Story 2.10b truyền Trust catalog mở rộng; không biến môi trường hay cờ nào đổi Trust catalog
**And** mọi test của `tests/test_v4_suite.py` gọi verify, `context` hay `uxui mcp serve` trên Runtime cài từ fixture `two_releases` (digest của bản phát hành giả không có trong Trust catalog) được chuyển trong story này: gọi CLI hoặc `mcp serve` bằng subprocess thì qua runner test của Story 2.10b, gọi hàm dịch vụ trong tiến trình thì truyền Trust catalog mở rộng làm tham số; gồm ít nhất `test_l01_l03_fresh_init_dry_run_and_idempotent` (verify `PASS`), `test_l15_l16_v3_migration_unicode_and_no_ui`, `test_mcp_stdio_end_to_end_and_security` (`uxui_verify` `PASS`, `pinStatus` `PINNED_OK`), `test_silent_vendor_tamper_caught_everywhere` (vẫn `PIN_MISMATCH`, không thành `UNTRUSTED_RUNTIME`) và `test_real_cli_subprocess_all_subcommands_and_mcp_css_finding`; mọi test này giữ nguyên kỳ vọng

**Given** test bảng duyệt mọi nhánh kết quả của verify
**When** đọc trường `runtimeTrust` của từng Envelope
**Then** trường luôn có mặt; giá trị là mức do `frameworkdata.open_runtime` trả khi lượt kiểm đã đọc được Runtime tin cậy (gồm `PASS`, `FAIL`, `PARTIAL`, `N/A` và `NOT_RUN` xảy ra sau khi đọc Runtime)
**And** giá trị là `null` khi verify không có Runtime tin cậy: mọi `BLOCKED` (`UNTRUSTED_RUNTIME`, `PIN_MISMATCH`, `LOCK_MISSING`, `INCOMPLETE_TRANSACTION`), mọi `ERROR`, `NOT_RUN` xảy ra trước khi đọc Runtime, và `--package` (không đọc Runtime của project); `null` được khai trong schema Envelope của `kernel` và ghi vào changelog

**Given** Consumer repo chưa có Lock
**When** chạy `uxui verify --json` rồi `uxui verify --release --json`
**Then** lần đầu dùng dữ liệu đi kèm Bản cài CLI, ghi `runtimeTrust` `cli-bundled` và trả trạng thái theo Issue tìm được
**And** lần sau trả `BLOCKED`, `reasonCode` `LOCK_MISSING`, exit 4; `LOCK_MISSING` chỉ dùng cho `verify --release`, còn Lệnh ghi trên thư mục chưa cài dùng `UNINITIALIZED`, và ranh giới này được ghi trong `kernel/CLAUDE.md`
**And** khi chưa có Lock, mọi lệnh đọc (verify, `context`, tool MCP) bỏ qua `packagePath`, `packageManifestSha256` và thư mục Runtime của project (AD-4), vì đó là dữ liệu do chính repo bị kiểm khai: test đặt `packageManifestSha256` sai và một `vendor/rulebook/` đã hạ mức `FND-001` vào repo chưa có Lock, rồi khẳng định verify vẫn `cli-bundled`, không `PIN_MISMATCH`, và Issue `FND-001` vẫn được báo theo dữ liệu của Bản cài CLI
**And** với `--release`, verify kiểm phần cấu hình không cần Runtime (schema, `owner`, `status`) trước khi kiểm Lock, nên cấu hình sai cho `ERROR`, exit 2 trước `LOCK_MISSING`
**And** story này là nơi đầu tiên phát `LOCK_MISSING` nên thêm mã này vào enum Reason code của `kernel` với `level` `run`, trạng thái `BLOCKED`, exit 4; `UNTRUSTED_RUNTIME` đã được Story 2.10b đăng ký (`run`, `BLOCKED`, exit 4) và story này không đăng ký lại; test duyệt enum của Story 1.2a pass
**And** Bộ hồi quy âm pass với cùng số và tên case; story nêu trong `verify/CLAUDE.md` các case chạy trên consumer chưa có Lock (`tools/stage_consumers.py` cài bằng `tools/install.py`, không ghi Lock) và kỳ vọng sau story: `V-13` `owner`, `profile`, `expiry` vẫn bị từ chối với cùng chuỗi lỗi; `V-13` `draft` vẫn bị từ chối với «Unapproved config» nhờ thứ tự kiểm vừa nêu; `V-13` `version` chạy trên consumer có Lock rồi sửa Pin trong Lock, kỳ vọng `PIN_MISMATCH` (đã đổi ở Story 2.12); `V-13 tiers`, `V-15` và `V-18` cho cùng kết quả với `runtimeTrust` `cli-bundled`

**Given** Lock ghi Runtime được cài bằng cờ cho phép Runtime không tin cậy của planner (AD-4), hoặc Runtime có một file không nằm trong Artifact manifest, hoặc digest Runtime khác Pin trong Lock
**When** chạy `uxui verify --json`
**Then** ca đầu cho `status` `BLOCKED`, `reasonCode` `UNTRUSTED_RUNTIME`, exit 4; hai ca sau cho `status` `BLOCKED`, `reasonCode` `PIN_MISMATCH`, exit 4
**And** kiểm cây không có danh sách bỏ qua: thêm `vendor/rulebook/__pycache__/x.pyc` cũng cho `PIN_MISMATCH`

**Given** Trust catalog và hàm kiểm mức tin cậy đã có trong `frameworkdata` từ Story 2.10b
**When** story này dựng `frameworkdata.open_runtime(project)` trả byte đã kiểm kèm mức tin cậy, gọi đúng hàm kiểm mức tin cậy đó, và test duyệt AST mọi module trong `uxui_cli/` ngoài `frameworkdata` (cả module phẳng còn lại như `context.py`, `mcp_server.py` lẫn package) tìm chỗ mở file dưới `vendor/rulebook/` hoặc `uxui_cli/_data`
**Then** không có chỗ nào như vậy; chỉ `frameworkdata.open_runtime` đọc dữ liệu Runtime và `_data`, `frameworkdata` không import `lifecycle`, và `frameworkdata` không có bản thứ hai của Trust catalog hay hàm kiểm mức tin cậy
**And** test kiểm Trust catalog chỉ thêm dòng của Story 2.10b vẫn pass

**Covers:** FR-10 · **Spine:** AD-3, AD-4, AD-20, AD-22 · **Audit:** MV-01

### Story 3.4a: Map Verify Reason Codes to Levels and Exit Codes

As a agent lập trình,
I want mỗi Reason code của verify khai cấp (`level`) và trạng thái của nó, còn exit code của lượt chỉ suy từ trạng thái gộp qua `kernel.exit_code`, thay cho phép so chuỗi thông báo lỗi,
So that tôi đọc exit code hay `reasonCode` là biết chắc điều gì xảy ra, một mã gắn vào một Check hay một file không tự đặt exit code cho cả lượt, và đổi câu chữ thông báo lỗi không đổi exit code.

**Acceptance Criteria:**

**Given** enum Reason code và hàm `kernel.exit_code(status, reason_code, release)` đã có từ Story 1.2a
**When** story này thêm trường `level` cho mọi mã của enum (`run`: quyết định cả lượt, mang đúng một trạng thái và một exit code; `check` hoặc `file`: gắn vào kết quả một Check hay một file, mang trạng thái ở cấp đó, không mang exit code; mã chỉ dùng làm cảnh báo giữ loại `warning` như `JS_SYNTAX_NOT_CHECKED` của Story 3.1) và thêm các mã còn thiếu của verify
**Then** enum có, kèm `level`, trạng thái và exit code: `PIN_MISMATCH`, `INCOMPLETE_TRANSACTION` (`run`, `BLOCKED`, exit 4; `UNTRUSTED_RUNTIME` và `LOCK_MISSING` cùng mức này đã được Story 2.10b và 3.3 đăng ký, story này không đăng ký lại); `NO_SUPPORTED_FILES`, `REQUIRED_ADAPTER_EMPTY`, `TIMEOUT`, `NO_GIT`, `GIT_VERSION_UNSUPPORTED`, `RUNTIME_CHANGED_DURING_READ` (`run`, `NOT_RUN`, exit 3); `NO_CHANGED_FILES` (`run`, `N/A`, exit 0); `BASE_NOT_FOUND`, `CONFIG_INVALID`, `INVALID_SCOPE`, `MISSING_CONFIG` (`run`, `ERROR`, exit 2); `INTERNAL_ERROR` (`run`, `ERROR`, exit 5); `UNSUPPORTED_SOURCE_FILE` (`file`, trạng thái file `UNSUPPORTED`, không exit code); `RULE_NOT_IN_RUNTIME` (`check`, trạng thái Check `NOT_RUN`, không exit code; đăng ký ở đây để test engine của Story 3.4b có một mã cấp `check` thật, Story 6.1 là nơi đầu tiên phát mã này)
**And** enum có bảy mã khoảng miễn `EXTERNAL_CONFIG`, `CHECKS_DISABLED`, `SCOPE_EXCLUDED`, `TOKEN_BRIDGE_UNAPPROVED`, `TOKEN_BRIDGE_ACTIVE`, `BASELINE_NOT_EMPTY`, `EXCEPTIONS_ACTIVE`, đều `level` `run`, trạng thái `NO_NEW_ISSUES`, exit 0 (1 với `--release`, trừ trường hợp riêng của `EXCEPTIONS_ACTIVE` dưới đây), khai thứ tự ưu tiên đúng như vừa liệt kê; một test đọc thứ tự này từ enum; `CHECKS_DISABLED` là khoảng miễn khi có Check tắt bằng cấu hình (AD-9; Profile không bao giờ tắt Check); `SCOPE_EXCLUDED` là khoảng miễn khi còn File UI của project (định nghĩa PRD §3, đếm trên toàn project ở mọi lượt, kể cả lượt `--app-scope`) không được kiểm trong lượt này vì khai báo của repo hoặc vì lượt chỉ chọn một phần file (nằm ngoài mọi `sourceRoots` của App scope trong phạm vi, thuộc App scope khai `inScope: false`, khớp glob do repo thêm vào `excludeGlobs`, nằm dưới `generatedRoots`, nằm trong git submodule hay repo git lồng chưa có trong cây làm việc, hoặc thuộc App scope được chọn mà không nằm trong Scope file của lượt `--scope changed`/`staged`; file đã track luôn được tính dù khớp `.gitignore`, chỉ file chưa track khớp `.gitignore` được track mới không tính; không tính file khớp glob test/story mặc định của Framework trừ khi đạt được qua đồ thị import, kể cả bắc cầu, từ một file ngoài glob (Story 6.2), và thư mục Runtime `vendor/rulebook/` chỉ khi project có Lock tin cậy) (AD-5); `TOKEN_BRIDGE_ACTIVE` là khoảng miễn khi App scope được chọn đang dùng Token bridge, dù đã ghi phê duyệt hay chưa, nên repo dùng Token bridge không bao giờ nhận `PASS`; ngoài `EXCEPTIONS_ACTIVE` (phát từ Story 3.4b) và nguồn `partial-scope` của `SCOPE_EXCLUDED` (phát từ Story 3.5), các mã này do story R2 phát (5.7, 5.5, 5.4 và 6.2, 7.1a cho cả hai mã Token bridge, 7.5a), story đó không đăng ký lại
**And** test duyệt enum fail khi một mã cấp `run` thiếu trạng thái hoặc exit code, khi một mã cấp `check`/`file` hay loại `warning` khai exit code, và khẳng định `INCOMPLETE_TRANSACTION`, `PIN_MISMATCH`, `UNINITIALIZED` mỗi mã có đúng một `level` là `run`; mục `warnings` (`{code, count}`) và finding của `doctor` được dẫn BẤT KỲ mã nào của enum mà không kéo theo trạng thái hay exit code của mã đó, nên cảnh báo `INCOMPLETE_TRANSACTION` của dry-run (Story 2.6a) và finding `PIN_MISMATCH`/`UNINITIALIZED` của `doctor` không mâu thuẫn với `level` `run` của chúng

**Given** hàm `exit_code` và quy tắc chọn `reasonCode` của AD-5
**When** chạy test bảng ánh xạ cho mọi trạng thái với `release` bằng `False` và `True`
**Then** exit code chỉ suy từ trạng thái gộp theo bảng PRD §3: `PASS` 0, `N/A` 0, `PARTIAL` 0 (3 với `--release`), `FAIL` 1, `NOT_RUN` 3, `BLOCKED` 4, `ERROR` 2 hoặc 5 theo mã; `NO_NEW_ISSUES` 0, với `--release` là 1, riêng `exit_code("NO_NEW_ISSUES", "EXCEPTIONS_ACTIVE", release=True)` = 0 (Rule `EXC-003`) và `exit_code("NO_NEW_ISSUES", "BASELINE_NOT_EMPTY", release=True)` = 1; `ERROR` không tham gia thứ tự gộp
**And** `reasonCode` của lượt là mã nặng nhất trong các mã đã dẫn tới đúng trạng thái gộp của lượt (AD-5): chỉ xét mã có trạng thái khai bằng trạng thái gộp; trong cùng trạng thái, mã cấp `run` đứng trước mã cấp `check`/`file`, rồi theo thứ tự khai trong enum (bảy mã khoảng miễn theo thứ tự ở trên); vì `EXCEPTIONS_ACTIVE` đứng cuối, `reasonCode` của lượt `NO_NEW_ISSUES` chỉ bằng `EXCEPTIONS_ACTIVE` khi đó là khoảng miễn duy nhất, nên `exit_code` không cần đọc thêm trường nào; test khẳng định lượt có khoảng miễn `BASELINE_NOT_EMPTY` và `EXCEPTIONS_ACTIVE` với `--release` có `reasonCode` `BASELINE_NOT_EMPTY`, exit 1, và lượt `PARTIAL` có khoảng miễn `BASELINE_NOT_EMPTY` cùng một file `UNSUPPORTED_SOURCE_FILE` có `reasonCode` `UNSUPPORTED_SOURCE_FILE` (mã của phần chưa kiểm), còn `BASELINE_NOT_EMPTY` nằm trong `reasonCodes` và `conformanceGaps`
**And** một lượt giả lập có trạng thái gộp `PARTIAL` mà mã duy nhất là `RULE_NOT_IN_RUNTIME` (cấp `check`) cho `reasonCode` `RULE_NOT_IN_RUNTIME`, exit 0, và exit 3 với `--release`; một lượt `PARTIAL` mà mã duy nhất là `UNSUPPORTED_SOURCE_FILE` (cấp `file`) cho cùng exit code; không mã cấp `check`/`file` nào tự đặt exit 3 cho lượt

**Given** `uxui verify --scope changed --release --json`, và `uxui verify --json` trên thư mục không có `design.config.json`
**When** chạy hai lệnh
**Then** lần lượt nhận `reasonCode` `INVALID_SCOPE` và `MISSING_CONFIG`, cả hai `status` `ERROR` (alpha.1 trả `FAIL`), exit 2 giữ nguyên; `CHANGELOG.md` ghi đổi `status` này là thay đổi có chủ đích
**And** `--release` chỉ chạy với `--scope full` tại gốc git nếu có git (AD-5): `uxui verify --scope staged --release --json`, và `uxui verify --project apps/web --release --json` khi `apps/web` là thư mục con của gốc git, cũng cho `ERROR`, exit 2, `INVALID_SCOPE` trước khi mở file nào; `--project` trỏ đúng gốc git, hay project không nằm trong git repo nào (`projectRoot` `null`), với `--release` không bị từ chối vì lý do này; «không nằm trong git repo nào» xác định bằng cách dò `.git` (file hay thư mục) từ gốc project lên gốc hệ thống file, `kernel.git` xoá mọi biến `GIT_*` khỏi môi trường, và fixture thư mục con có `.git` ở thư mục cha chạy với `GIT_CEILING_DIRECTORIES` trỏ vào chính nó vẫn cho `INVALID_SCOPE` khi có `--release`, còn fixture có `.git` mà git lỗi cho `NOT_RUN`, exit 3, `NO_GIT` (AD-5); mỗi ca có fixture riêng (quyết định của chủ repo 2026-12-12, PRD §10)
**And** `test_l01_l03_fresh_init_dry_run_and_idempotent` trong `tests/test_v4_suite.py` (đoạn kiểm `INVALID_SCOPE`, hiện chỉ khẳng định exit 2 và `reasonCode`) khẳng định thêm `status` `ERROR`; test tìm trong `verify` mọi phép so chuỗi trên thông báo lỗi để chọn exit code (`schema`, `config`, `placeholder`, `pin mismatch`, `manifest`) và fail nếu còn: lỗi cấu hình mang `CONFIG_INVALID`, lệch Pin hay Artifact manifest mang `PIN_MISMATCH`; đổi câu chữ thông báo của lỗi `MISSING_CONFIG` trong test không đổi exit 2, `status` hay `reasonCode`

**Given** bốn ca của alpha.1 mà R1 giữ hành vi: một file trong `sourceRoots` có đuôi thuộc danh sách chưa hỗ trợ của alpha.1 (`.jsx`, `.tsx`, `.vue`, `.svelte`, `.scss`, `.sass`, `.less`, `.styl`, `.ts`); `--scope full` mà Source adapter CSS hoặc HTML không chọn được file nào; `sourceRoots` không có file nào; `adapters` khác `["css-html"]`
**When** chạy `uxui verify --json`
**Then** ca đầu: file đó mang trạng thái file `UNSUPPORTED` với `UNSUPPORTED_SOURCE_FILE`, và verify giữ luật của alpha.1 «có file `UNSUPPORTED` thì cả lượt `NOT_RUN`» (Story 3.4b chuyển luật này vào engine, Story 6.2 gỡ nó), nên lượt là `NOT_RUN` (exit 3 suy từ trạng thái gộp, như alpha.1) với `reasonCode` `UNSUPPORTED_SOURCE_FILE`; ca thứ hai `NOT_RUN`, `REQUIRED_ADAPTER_EMPTY`, exit 3; ca thứ ba `NOT_RUN`, `NO_SUPPORTED_FILES`, exit 3; ca thứ tư `ERROR`, `CONFIG_INVALID`, exit 2; việc ca hai, ba đổi từ exit 1 của alpha.1 sang exit 3 và ca bốn đổi từ `FAIL` exit 1 sang `ERROR` exit 2 được ghi vào `CHANGELOG.md`
**And** điều kiện phải có cả file CSS và HTML chỉ áp cho `--scope full`, không áp cho `changed` hay `staged`; ba case `V-18` của `tools/mutation_tests.py` khẳng định theo `reasonCode` thay cho chuỗi trong `error`, với cùng tên case và cùng số case: `empty` → `NO_SUPPORTED_FILES`, `unsupported` (file `src/test.ts`) → `UNSUPPORTED_SOURCE_FILE`, `adapter` (`adapters: []`) → `CONFIG_INVALID`
**And** việc R1 coi `.ts` là file chưa hỗ trợ (cả lượt `NOT_RUN`) lệch định nghĩa File UI của PRD §3 («File `.ts`/`.js` không phải File UI») là lệch có chủ đích của R1 để giữ hành vi alpha.1, được ghi trong `verify/CLAUDE.md`; Story 6.2 gỡ lệch này và đổi case `V-18` `unsupported` sang file `.vue`

**Given** cấu hình đặt thời gian chờ verify là 1 giây (khoá `verify.timeoutSeconds`, mặc định 90) và test chèn một Source adapter giả chạy 5 giây
**When** chạy `uxui verify --json`
**Then** Envelope có `status` `NOT_RUN`, `reasonCode` `TIMEOUT`, exit 3
**And** stdout chỉ chứa Envelope JSON hợp lệ; tiến trình không treo quá thời gian chờ cộng 5 giây; khoá `verify.timeoutSeconds` được thêm vào JSON Schema của `config` (số nguyên ≥ 1) kèm test, và `verify` đọc giá trị qua barrel `config`

**Given** test chèn một Check ném ngoại lệ không phải `UxuiError`
**When** chạy `uxui verify --json`
**Then** exit 5, stdout chỉ chứa Envelope có `status` `ERROR`, `reasonCode` `INTERNAL_ERROR`, chẩn đoán ra stderr
**And** chạy lại với cờ chung `--verbose` thì chẩn đoán chi tiết (traceback) ra stderr, stdout vẫn chỉ chứa Envelope, và không file log nào được ghi

**Covers:** FR-12 · **Spine:** AD-5, AD-9, AD-24, AD-25 · **Audit:** MV-15

### Story 3.4b: Aggregate Verify Status and Conformance Gaps in the Engine

As a agent lập trình,
I want trạng thái của verify được tính ở ba cấp (file, Check, lượt kiểm) và khoảng miễn được báo trong `conformanceGaps` theo một hợp đồng cố định,
So that tôi biết chắc lượt kiểm đạt `PASS` theo đúng một nghĩa hay chỉ không có Issue mới, và các story R2 chỉ việc phát khoảng miễn theo hợp đồng này.

**Acceptance Criteria:**

**Given** test đưa vào hàm gộp của engine kết quả giả lập theo file và theo Check (không dùng fixture `.tsx`), và hàm gộp nhận tham số nội bộ `legacyUnsupportedBlocksRun` (không phải cờ CLI hay khoá cấu hình; R1 luôn gọi với `True` để giữ luật alpha.1 của Story 3.4a, Story 6.2 gỡ tham số này)
**When** engine gộp, với `legacyUnsupportedBlocksRun` bằng `False`: (a) một file `css` được kiểm không Issue và một file mang trạng thái `UNSUPPORTED`; (b) 999 file được kiểm và một file `UNSUPPORTED`; (c) mọi file được kiểm nhưng một Check áp dụng ghi `NOT_RUN` cấp Check với `RULE_NOT_IN_RUNTIME`; rồi gộp lại ca (a) với `legacyUnsupportedBlocksRun` bằng `True`
**Then** ba ca đầu cho `PARTIAL`, exit 0 và exit 3 với `--release`; ca (b) khẳng định không có ngưỡng tỷ lệ nào: một File UI `UNSUPPORTED` trong 1000 vẫn chặn `PASS`, và không có khoá cấu hình nào đổi điều này; ca (a) với `True` cho `NOT_RUN` (exit 3 suy từ trạng thái gộp) với `reasonCode` `UNSUPPORTED_SOURCE_FILE`
**And** khi mọi file đều `UNSUPPORTED` thì trạng thái là `NOT_RUN`, `reasonCode` `NO_SUPPORTED_FILES`, exit 3; chỉ engine quy phần chưa kiểm thành `PARTIAL` (còn File UI được kiểm) hoặc `NOT_RUN` (không còn file nào được kiểm)

**Given** nhiều điều kiện cùng xảy ra trong một lượt (kết quả giả lập: một Issue và một file `UNSUPPORTED`)
**When** engine gộp trạng thái
**Then** trạng thái gộp theo thứ tự `BLOCKED` > `FAIL` > `NOT_RUN` > `PARTIAL` > `NO_NEW_ISSUES` > `PASS` > `N/A` (ở đây là `FAIL`, exit 1)
**And** `reasonCodes` liệt kê đủ mọi mã, `reasonCode` chọn theo quy tắc của Story 3.4a (mã nặng nhất trong các mã đã dẫn tới đúng trạng thái gộp; cùng trạng thái thì mã cấp `run` trước mã cấp `check`/`file`)

**Given** schema Envelope của `kernel`
**When** story này thêm trường `conformanceGaps`
**Then** `conformanceGaps` là mảng các mục `{code, count, detail?}` (`code` thuộc bảy mã khoảng miễn của Story 3.4a, `count` là số nguyên ≥ 1, `detail` là chuỗi tuỳ chọn), có mặt trong MỌI Envelope của verify ở mọi trạng thái (kể cả `FAIL`, `PARTIAL`, `NOT_RUN`, `BLOCKED`, `ERROR`), và là mảng rỗng khi không có khoảng miễn
**And** ở R1 có các cơ chế sinh khoảng miễn sau: sổ ngoại lệ dạng alpha.1 (nhóm cuối của story này; mọi mục còn hạn được đếm vào `EXCEPTIONS_ACTIVE`, khớp Issue hay không, review C-1), nguồn `partial-scope` của `SCOPE_EXCLUDED` cho lượt `--scope changed`/`staged` (Story 3.5), và theo review H-3: nguồn `outside-source-roots`, `generated-root`, `runtime-dir-without-lock` của `SCOPE_EXCLUDED` (File UI của toàn project theo danh sách đuôi File UI của `config`, không kiểm vì cấu hình) cùng `EXTERNAL_CONFIG` (`count` 1, không `detail`) cho mọi `--config` khác `<gốc project>/design.config.json`; Baseline, Token bridge (`TOKEN_BRIDGE_UNAPPROVED`, `TOKEN_BRIDGE_ACTIVE`), tắt Check, các nguồn `exclude-glob`, `out-of-scope-app`, `submodule` của `SCOPE_EXCLUDED` và `detail` của `EXTERNAL_CONFIG` đến ở R2; test kiểm schema trên một Envelope mỗi trạng thái

**Given** test đưa vào engine khoảng miễn giả lập và định nghĩa `PASS` của AD-5: «`PASS` chỉ có một nghĩa ở mọi repo và mọi chế độ: mọi Check tầng `static` áp dụng cho các App scope được chọn đã chạy trên mọi File UI trong phạm vi, không có Issue và không có khoảng miễn nào. `PASS` không nói gì về Rule chưa có Check tầng `static`; Envelope ghi số Rule đó trong `rulesNotStaticallyChecked`.»
**When** engine gộp một lượt không có Issue mới kèm lần lượt từng tổ hợp của bảy mã khoảng miễn, với `release` bằng `False` và `True`
**Then** lượt chỉ là `PASS` khi đồng thời: mọi File UI trong phạm vi được kiểm, mọi Check áp dụng đã chạy (không Check nào `NOT_RUN`), không Issue, và `conformanceGaps` rỗng; thiếu một điều thì không bao giờ là `PASS`; có khoảng miễn (và không có gì nặng hơn) thì là `NO_NEW_ISSUES`, exit 0, với `--release` exit 1, trừ tổ hợp chỉ gồm `EXCEPTIONS_ACTIVE` thì exit 0; `reasonCode` lấy theo thứ tự `EXTERNAL_CONFIG` > `CHECKS_DISABLED` > `SCOPE_EXCLUDED` > `TOKEN_BRIDGE_UNAPPROVED` > `TOKEN_BRIDGE_ACTIVE` > `BASELINE_NOT_EMPTY` > `EXCEPTIONS_ACTIVE`; file mang mã cấp `file` chỉ được kiểm một phần (ví dụ của Epic 6) được tính như File UI chưa kiểm hết: lượt cao nhất là `PARTIAL`
**And** lượt vừa có file `UNSUPPORTED` vừa có khoảng miễn `BASELINE_NOT_EMPTY` với `--release` cho `PARTIAL`, exit 3, `reasonCode` `UNSUPPORTED_SOURCE_FILE` (mã của phần chưa kiểm, vì chỉ nó dẫn tới trạng thái `PARTIAL`), `reasonCodes` chứa cả `BASELINE_NOT_EMPTY` và `conformanceGaps` có mục `BASELINE_NOT_EMPTY`; hàm gộp không có tham số hay nhánh nào nhận cờ CLI hoặc khoá cấu hình để biến `NO_NEW_ISSUES`, `PARTIAL` hay `FAIL` thành `PASS`

**Given** test đưa vào engine hai App scope giả lập `web` (khoảng miễn `BASELINE_NOT_EMPTY` với 3 mục) và `admin` (khoảng miễn `BASELINE_NOT_EMPTY` với 2 mục), và một Scope file chỉ gồm một file sạch thuộc `web`
**When** engine gộp lượt `--scope changed` rồi `--scope staged` chọn App scope `web`, rồi một lượt chọn cả hai App scope
**Then** hai lượt đầu cho `NO_NEW_ISSUES` với mục `{code: "BASELINE_NOT_EMPTY", count: 3}`, không phải `PASS`, dù Scope file không chứa Issue nào trong Baseline
**And** lượt chọn cả hai App scope cho `count` 5; khoảng miễn tính theo App scope được chọn, không theo Scope file

**Given** bản sao Reference consumer `enterprise` có sổ ngoại lệ dạng alpha.1 (`file` + `property` + `value`) với một mục còn hạn khớp một Issue độ dài thô trong `src/app.css`
**When** chạy `uxui verify --json` với `tier` lần lượt `lite`, `standard`, `strict`
**Then** ở `lite` và `standard`: trạng thái `NO_NEW_ISSUES`, `reasonCode` `EXCEPTIONS_ACTIVE`, exit 0, `conformanceGaps` có `{code: "EXCEPTIONS_ACTIVE", count: 1}` (`count` = số chỗ được miễn), `acceptedRisks` liệt kê chỗ đó như alpha.1; ở `strict`: `FAIL` như alpha.1, `conformanceGaps` vẫn có mục `EXCEPTIONS_ACTIVE`
**And** alpha.1 trả `PASS` cho ca `standard`; đổi sang `NO_NEW_ISSUES` được ghi vào `CHANGELOG.md` là thay đổi có chủ đích (AD-5: repo có ngoại lệ đang hiệu lực không nhận `PASS` ở mọi `tier`); case `V-13 tiers` của `tools/mutation_tests.py` vẫn xanh không sửa vì ở `standard` nó chỉ khẳng định exit 0 và `acceptedRisks` khác rỗng, và vòng đầu của case chạy với sổ ngoại lệ rỗng nên vẫn `PASS`

**Covers:** FR-12, FR-25 · **Spine:** AD-5, AD-10 · **Audit:** TP-14

### Story 3.5: Resolve Changed and Staged Scope Through Git

As a người dùng Consumer repo,
I want Scope `changed` gồm mọi file khác với mốc git, kể cả file đang sửa và file chưa track, và Scope `staged` kiểm đúng nội dung trong index,
So that hook pre-commit và CI theo diff không cho PASS khi file lỗi nằm trong thư mục mới hay chưa commit.

**Acceptance Criteria:**

**Given** một Consumer repo có commit đầu, sau đó tạo thư mục chưa track `src/widgets/` chứa `new.css` với `.bad{color:#ff0000}`
**When** chạy `uxui verify --scope changed --json`
**Then** Envelope có `status` `FAIL`, exit 1, một Issue `FND-001` ở `src/widgets/new.css`
**And** test `test_mv02_tp02_changed_scope_includes_untracked_dir` fail trên mã alpha.1, pass trên mã đã sửa, được ghi cho `MV-02` và `TP-02` trong sổ hồi quy audit (FR-39) với `proof` `baseline-cli` (chỉ dùng `uxui init`, `uxui verify --scope changed --json` có ở alpha.1)

**Given** một file `.css` đã track, đang sửa để chứa vi phạm và chưa commit
**When** chạy `uxui verify --scope changed --json`
**Then** file đó có trong `changedFiles` và Issue của nó có trong Envelope

**Given** một file `.css` được stage bản có vi phạm, sau đó sửa trên đĩa để bỏ vi phạm nhưng không stage
**When** chạy `uxui verify --scope staged --json`
**Then** Envelope có `status` `FAIL` vì nội dung được kiểm là nội dung trong index
**And** (review H-5, AD-13) lượt `staged` đọc `design.config.json`, sổ ngoại lệ cùng file mà mục ngoại lệ nêu, ngân sách hiệu năng, ma trận hỗ trợ và đích liên kết của file HTML từ index, không từ đĩa: mục sổ ngoại lệ chưa stage không biến `FAIL` thành exit 0, sửa cấu hình chưa stage không được đọc, đích liên kết chỉ có trên đĩa là thiếu; cấu hình không có trong index cho `MISSING_CONFIG`; chỉ thư mục `sourceRoots`/`generatedRoots` vẫn xét trên đĩa
**And** đảo kịch bản (index sạch, đĩa có vi phạm) cho `status` `NO_NEW_ISSUES` với `SCOPE_EXCLUDED` nguồn `partial-scope` (nhóm cuối), không phải `PASS`; Scope chỉ gồm một file `.css` vẫn chạy được vì điều kiện phải có cả file CSS và HTML chỉ áp cho `--scope full` (Story 3.4a)

**Given** Consumer repo là thư mục con `apps/web` của một git repo và có file `src/thành-phần.css` chứa vi phạm
**When** chạy `uxui verify --project apps/web --scope changed --json` sau khi sửa file đó
**Then** `changedFiles` có đúng `src/thành-phần.css` (đường dẫn POSIX dạng NFC, tương đối so với gốc project) và Issue có `file` cùng giá trị
**And** file đổi nằm ngoài `sourceRoots` của cấu hình chỉ được đếm ở `changedFilesOutsideAppScope` và không được Check riêng của app kiểm. Từ 6.9b, file thuộc tập quét vẫn được sweep theo AD-13; riêng việc đếm này không đổi trạng thái (từ Story 5.4, File UI bị repo loại khỏi phạm vi làm mọi lượt, kể cả `--scope changed`, mang `SCOPE_EXCLUDED`, và test của story này được rà lại ở Story 6.2); Envelope có `issuesOutsideScope` là số Issue bị lược vì nằm ngoài Scope
**And** mọi Envelope của verify có `projectRoot`: đường dẫn POSIX của gốc project tương đối so với gốc git (ở đây `apps/web`; `.` khi trùng gốc git; `null` khi không có git), giữ nguyên khi có `--redact-paths`; mô tả trường trong schema Envelope nêu rằng `PASS` chỉ nói về gốc project này, không nói về file khác của git repo (AD-5); test khẳng định giá trị trên fixture này và trên một fixture project ở gốc git; trên fixture này `--release` cho `ERROR`, exit 2, `INVALID_SCOPE` (Story 3.4a), còn lượt không `--release` chạy bình thường và chỉ nói về `apps/web`

**Given** các trường hợp biên của Scope
**When** chạy `uxui verify --scope changed --json` khi không có file nào đổi; khi không có `git` trên PATH; khi `--base nhanh-khong-ton-tai`; khi `git` cũ hơn 2.30
**Then** lần lượt nhận `N/A` với `NO_CHANGED_FILES` exit 0; `NOT_RUN` với `NO_GIT` exit 3; `ERROR` với `BASE_NOT_FOUND` exit 2; `NOT_RUN` với `GIT_VERSION_UNSUPPORTED` exit 3
**And** (review H-3, AD-5) lượt `--scope full` trong git repo cũng gọi git qua `kernel.git` để liệt kê File UI của toàn project: có `.git` mà git lỗi thì `NOT_RUN`, `NO_GIT`, exit 3; không có `.git` thì liệt kê bằng duyệt thư mục
**And** mọi lời gọi git đi qua `kernel.git` với danh sách tham số cố định; thời gian chờ mỗi lời gọi đọc từ khoá cấu hình `verify.gitTimeoutSeconds` (mặc định 15, bằng giá trị cứng của alpha.1), khoá này được thêm vào JSON Schema của `config` kèm test, và `verify` truyền giá trị cho `kernel.git` như tham số

**Given** nhánh hiện tại có upstream, và một repo khác không có upstream `[ASSUMPTION: mốc mặc định]`
**When** chạy `uxui verify --scope changed --json` không có `--base`
**Then** mốc là điểm rẽ nhánh với upstream ở repo đầu và `HEAD` ở repo sau; Envelope ghi mốc đã dùng ở trường `base`
**And** Scope `changed` và `staged` cho cùng tập file khi gọi qua CLI, qua MCP `uxui_verify` và qua hàm dịch vụ `verify.scope`
**And** Envelope của lượt `--scope changed` hay `--scope staged` ghi rõ phạm vi đã kiểm: `scope` (`changed` hoặc `staged`), `base`, `scopeFileCount` (số đường dẫn khác nhau trong Scope file, từ 6.9b gồm cả file chỉ được sweep) và danh sách `changedFiles`; mô tả trường trong schema Envelope nêu rằng trạng thái của lượt này chỉ nói về các file đó (cùng khoảng miễn của App scope được chọn), không nói về file ngoài Scope
**And** story này là nơi đầu tiên phát `SCOPE_EXCLUDED` (đã có trong enum từ Story 3.4a): lượt `changed` hay `staged` có Scope file khác rỗng luôn có mục `{code: "SCOPE_EXCLUDED", count, detail: "partial-scope"}` trong `conformanceGaps`, với `count` là số File UI của các App scope được chọn không nằm trong Scope file, tối thiểu 1 (review H-3 của R1 đã cộng thêm các nguồn khai báo của repo có ở R1, xem Story 3.4b, theo luật hợp; Story 5.4 tổng quát `count` thành hợp của mọi nguồn mà không đổi giá trị cho trường hợp này); lượt đã kiểm đủ phần chọn, không có Issue mới và không có khoảng miễn khác trả `NO_NEW_ISSUES`, `reasonCode` `SCOPE_EXCLUDED`, exit 0, không bao giờ `PASS` (AD-5, AD-13); Scope file rỗng vẫn `N/A` với `NO_CHANGED_FILES`; test của mọi story khẳng định `PASS` cho lượt `changed`/`staged` được sửa trong chính story này, và test duyệt enum của Story 1.2a pass

**Covers:** FR-11 · **Spine:** AD-2, AD-9, AD-13, AD-23 · **Audit:** MV-02, TP-02, TR-11

### Story 3.6: Describe Every Verify Run in the Envelope

As a người rà soát,
I want mỗi Envelope của verify nêu file đã kiểm theo từng Source adapter, file `UNSUPPORTED`, Check đã chạy, Check không áp dụng kèm lý do, Check đã tắt, số Rule chưa có Check tầng `static`, số Issue trong Baseline và Reason code, và cho phép lược đường dẫn tuyệt đối,
So that tôi biết lượt kiểm đã chạy những gì và `PASS` không nói gì về phần nào mà không phải chạy lại, và dán Envelope vào ticket không lộ cấu trúc máy.

**Acceptance Criteria:**

**Given** Reference consumer có file `.css` và `.html`
**When** chạy `uxui verify --json`
**Then** Envelope có `filesByAdapter` với khoá `css` và `html` liệt kê đúng file đã kiểm, `unsupportedFiles` là danh sách rỗng, `checksRun` là danh sách Check ID dạng kebab-case, `checksDisabled` là danh sách mục `{checkId, reason, detail?, replacedBy?}` với `reason` thuộc enum khai trong schema Envelope chỉ gồm `config-disabled` (Story 5.5 phát; `detail` là lý do repo khai, `replacedBy` bắt buộc), là nơi duy nhất định nghĩa dạng mục này, `checksNotApplicable` là danh sách các mục `{checkId, reason}` với `reason` thuộc enum khai trong schema Envelope chỉ gồm `token-bridge-not-in-use` (do Story 7.3b phát), `baselinedIssueCount` là số nguyên (ở R1 bằng 0), `conformanceGaps` theo hợp đồng của Story 3.4b (ở R1 là mảng rỗng), `bridgedTokenUsageCount` là số chỗ dùng token đã bridge (ở R1 bằng 0; trường thông tin luôn có, bằng 0 khi `PASS`; khi Token bridge đang dùng, khoảng miễn tương ứng là `TOKEN_BRIDGE_ACTIVE` do Story 7.1a phát), `reasonCodes` và `reasonCode`
**And** verify không phụ thuộc Profile (AD-9): mọi Check tầng `static` trong registry chạy bất kể Profile trong cấu hình, nên không Check nào vào `checksNotApplicable` hay `checksDisabled` vì Profile; fixture khai `profiles: ["landing-content"]` với registry test có một Check gắn Rule chỉ thuộc `saas-erp-crm` cho Check đó trong `checksRun`; không mục nào của `checksNotApplicable` là chuỗi Check ID trần; ở R1 `checksDisabled` luôn là danh sách rỗng vì cơ chế tắt Check bằng cấu hình đến ở Story 5.5
**And** thêm một file `.tsx` vào `sourceRoots` của cùng repo thì lượt kiểm là `NOT_RUN` với `UNSUPPORTED_SOURCE_FILE` (Story 3.4a), `unsupportedFiles` liệt kê file `.tsx`, và Envelope vẫn có đủ các trường trên với `conformanceGaps` rỗng

**Given** chỉ mục Rule của dữ liệu Runtime đã mở, cùng tập Rule ID mà các Check của `verify` khai (ở R1 là bảng khai trong `verify` cho các Check sẵn có của alpha.1: Check CSS khai `FND-001`, Check HTML khai `A11Y-005`; mọi Check của `verify` là tầng `static`)
**When** chạy `uxui verify --json` trên Reference consumer `enterprise`
**Then** Envelope có `rulesNotStaticallyChecked` là số nguyên bằng số Rule trong Runtime không có Check tầng `static` nào trong registry của `verify`, và test tính lại con số này độc lập từ chỉ mục Rule; trường có mặt ở mọi Envelope của verify đã mở được Runtime (kể cả `PASS`), là `null` khi `runtimeTrust` là `null`
**And** `PASS` của lượt này được mô tả trong `verify/CLAUDE.md` và trong mô tả trường của schema Envelope bằng đúng câu của AD-5: «`PASS` chỉ có một nghĩa ở mọi repo và mọi chế độ: mọi Check tầng `static` áp dụng cho các App scope được chọn đã chạy trên mọi File UI trong phạm vi, không có Issue và không có khoảng miễn nào. `PASS` không nói gì về Rule chưa có Check tầng `static`; Envelope ghi số Rule đó trong `rulesNotStaticallyChecked`.»; `rulesNotStaticallyChecked` lớn hơn 0 không đổi trạng thái

**Given** schema Envelope do `kernel` sở hữu và một Envelope verify mẫu của alpha.1 lưu trong test
**When** kiểm Envelope mới bằng schema
**Then** Envelope hợp lệ, và mọi trường của alpha.1 còn nguyên tên, kiểu và vị trí; chỉ có trường được thêm

**Given** Reference consumer đặt ở một đường dẫn tuyệt đối dưới thư mục home
**When** chạy `uxui verify --json --redact-paths` và gọi `uxui_verify` với `redactPaths: true`
**Then** Envelope đã tuần tự hoá không chứa chuỗi đường dẫn tuyệt đối của gốc project, của thư mục home hay của `cwd`; mọi đường dẫn là POSIX tương đối so với gốc project
**And** không có cờ này thì Envelope giữ các trường đường dẫn như alpha.1

**Given** consumer có Lock Pin một Runtime có trong Trust catalog nhưng phiên bản cũ hơn Runtime đi kèm Bản cài CLI đang chạy, và một consumer Pin đúng phiên bản đó
**When** chạy `uxui verify --json` trên từng consumer
**Then** mọi Envelope của verify đã mở được Runtime có `runtimeVersion` (phiên bản Runtime đã dùng; `null` khi `runtimeTrust` là `null`); consumer Pin bản cũ có mục `{code: "RUNTIME_OLDER_THAN_CLI", count: 1}` trong `warnings`, consumer kia không có
**And** trạng thái và exit code của hai lượt giống hệt nhau khi Issue giống nhau: cảnh báo không đổi trạng thái; story thêm `RUNTIME_OLDER_THAN_CLI` vào enum Reason code của `kernel` với loại `warning`, không trạng thái, không exit code, và test duyệt enum của Story 1.2a pass
**And** `PASS` là đạt bản rulebook đã Pin: mô tả trường `runtimeVersion` trong schema Envelope nêu điều này (AD-5); một consumer thứ ba Pin Runtime có trong Trust catalog nhưng thấp hơn hằng `MIN_SUPPORTED_RUNTIME` của `kernel` (phiên bản Runtime thấp nhất Bản cài CLI còn đọc, đặt cạnh hằng phiên bản của AD-15) cho `BLOCKED`, exit 4, `reasonCode` `RUNTIME_UNSUPPORTED`; story thêm mã này vào enum với `level: run`, trạng thái `BLOCKED`, exit 4

**Given** test hồi quy cho `MV-20` chạy kịch bản lược đường dẫn
**When** chạy trên mã alpha.1 và mã đã sửa
**Then** test fail trên mã alpha.1 và pass trên mã đã sửa
**And** test được ghi cho `MV-20` trong sổ hồi quy audit với `proof` `post-fix-only`, `proofReason` «cờ `--redact-paths` chỉ có sau khi sửa»

**Covers:** FR-12 · **Spine:** AD-5, AD-10, AD-19, AD-22, AD-23 · **Audit:** MV-20, TP-14

### Story 3.7: Export SARIF With Stable Issue Fingerprints

As a người dùng Consumer repo,
I want verify xuất SARIF 2.1.0 và mỗi Issue mang một dấu vân tay ổn định khi dịch dòng và khi đổi hệ điều hành,
So that hook và công cụ review đọc được kết quả mà không cần GitHub, và cùng một Issue luôn được nhận diện như nhau.

**Acceptance Criteria:**

**Given** Reference consumer có hai Issue
**When** chạy `uxui verify --format sarif`
**Then** stdout là một tài liệu SARIF 2.1.0 hợp lệ theo schema SARIF lưu trong repo test (không tải qua mạng), exit code giống `uxui verify --json` trên cùng repo
**And** mỗi `result` có `ruleId` là Rule ID, vị trí là đường dẫn POSIX tương đối, và `partialFingerprints` với khoá mang hậu tố phiên bản (`uxuiFingerprint/v1`) chứa đúng giá trị `fingerprint` của Issue trong Envelope

**Given** một file CSS có một Issue
**When** chèn 10 dòng trống phía trên vi phạm rồi chạy lại verify
**Then** `fingerprint` của Issue không đổi dù `line` đổi

**Given** cùng một Issue tính trên đầu vào đường dẫn kiểu Windows (`src\thành-phần.css`, dạng NFD) và kiểu POSIX (`src/thành-phần.css`, dạng NFC)
**When** gọi hàm dấu vân tay duy nhất của `verify`
**Then** hai giá trị bằng nhau, là SHA-256 hex thường của Rule ID, Check ID, đường dẫn POSIX NFC, `snippet` và số thứ tự xuất hiện

**Given** một file có hai `snippet` giống hệt nhau cùng vi phạm một Rule
**When** chạy verify
**Then** hai Issue có `fingerprint` khác nhau nhờ số thứ tự xuất hiện
**And** `snippet` do Source adapter CSS hoặc HTML cung cấp kèm vị trí; không Check nào tự dựng `snippet`

**Given** ba lượt verify không có `result` nào: một lượt `PASS`, một lượt `NOT_RUN` do mọi file `UNSUPPORTED`, và một lượt `NO_NEW_ISSUES` thật trên fixture sổ ngoại lệ còn hạn dạng alpha.1 của Story 3.4b (một mục `conformanceGaps` `EXCEPTIONS_ACTIVE`)
**When** chạy `uxui verify --format sarif` cho từng lượt
**Then** `runs[0].invocations[0].properties` của mỗi tài liệu có `status`, `reasonCode` và `conformanceGaps` bằng đúng các trường cùng tên trong Envelope JSON của lượt đó, nên bên đọc SARIF không hiểu «0 kết quả» là `PASS` (AD-5)
**And** mỗi file `UNSUPPORTED` hay file chỉ được kiểm một phần có một mục trong `runs[0].invocations[0].toolExecutionNotifications` nêu đường dẫn POSIX tương đối và Reason code của file; tài liệu vẫn hợp lệ theo schema SARIF lưu trong repo test

**Covers:** FR-12 · **Spine:** AD-5, AD-12 · **Audit:** TR-11

### Story 3.8: Read Runtime Consistently During Concurrent Writes

As a người dùng Consumer repo,
I want verify đọc Lock và dữ liệu Runtime một lần, kiểm digest trên chính các byte đã nạp, và từ chối chạy khi có Giao dịch chưa cam kết,
So that verify chạy đúng lúc `uxui update` đang ghi không bao giờ trả PASS dựa trên Runtime nửa cũ nửa mới.

**Acceptance Criteria:**

**Given** một Consumer repo có file Journal đang mở `.uxui/transactions/active.json` (file chỉ tồn tại khi Giao dịch chưa cam kết; bước cam kết cuối gỡ nó), trong một ca có nội dung Journal hợp lệ và trong ca kia là byte không phải JSON
**When** chạy `uxui verify --json`, `uxui context --json`, `uxui status --json` và `uxui doctor --json`
**Then** ở cả hai ca, verify cho `status` `BLOCKED`, `reasonCode` `INCOMPLETE_TRANSACTION`, exit 4, và `context` exit 4 với `status` `ERROR` (lệnh không phải verify theo AD-5) và `reasonCode` `INCOMPLETE_TRANSACTION`, vì `frameworkdata.open_runtime` từ chối khi file đó tồn tại; exit 4 của cả hai lấy từ `level` `run` của mã trong enum (Story 3.4a)
**And** `status` vẫn exit 0 với `incompleteTransaction: true` và `doctor` báo finding `INCOMPLETE_TRANSACTION` như alpha.1 (test ở `tests/test_v4_suite.py` khẳng định `incompleteTransaction` vẫn pass); finding dẫn mã mà không kéo theo trạng thái `BLOCKED` hay exit 4 của mã (AD-5)
**And** `frameworkdata` chỉ kiểm sự tồn tại của file ở vị trí cố định, không mở hay đọc nội dung nó; test duyệt AST xác nhận `frameworkdata` và `verify` không import `lifecycle` hay `lifecycle.inspect`, và không cạnh `verify → lifecycle` nào được thêm

**Given** test thay Lock bằng Pin khác đúng một lần giữa lúc nạp dữ liệu và lúc đọc lại Lock
**When** chạy `uxui verify --json`
**Then** verify thử lại một lần, nạp lại và trả kết quả theo Lock mới

**Given** test thay Lock ở mọi lần đọc
**When** chạy `uxui verify --json`
**Then** sau một lần thử lại, Envelope có `status` `NOT_RUN`, `reasonCode` `RUNTIME_CHANGED_DURING_READ`, exit 3

**Given** test thay một file trong `vendor/rulebook/` sau khi digest đã được kiểm trên byte đã nạp
**When** verify chạy tiếp
**Then** mọi Check dùng byte đã nạp; không Check nào đọc lại file từ đĩa
**And** cây Consumer repo có hash giống hệt trước và sau lượt chạy (lệnh chỉ đọc ghi 0 byte, NFR-3)

**Covers:** FR-10 · **Spine:** AD-1, AD-4, AD-20, AD-21, AD-22

## Epic 4: Robust Read-Only MCP Server

Host đọc Rule, ngữ cảnh và kết quả verify qua MCP mà server không dừng vì input xấu, trả đúng dữ liệu của project được hỏi và không cắt hỏng JSON. Story 4.1a (package `context` với dịch vụ `status`, `doctor`, tra Rule) rồi 4.1b (dời server vào package `mcp`), cả hai giữ hành vi không đổi, đứng trước mọi story sửa lỗi để các sửa đổi rơi vào đúng hàm dịch vụ dùng chung với CLI. Story 4.3 dựa trên kiểu yêu cầu do 4.1a và 4.1b dựng; bảng phiên bản giao thức do 4.1b dựng phải thêm được dòng mà không sửa tool, để FR-15 (Epic 11) chỉ thêm dòng.

### Story 4.1a: Build the Context Package With Status and Doctor

As a người bảo trì Framework,
I want package `uxui_cli/context` chứa hàm dịch vụ `status`, `doctor`, tra Rule và ngữ cảnh cho agent, mỗi hàm nhận một đối tượng yêu cầu có kiểu, và các lệnh CLI tương ứng gọi đúng các hàm đó,
So that Story 4.1b nối MCP vào cùng hàm mà CLI dùng, không phải viết bản ghép thứ hai trong `mcp` hay `cli`.

**Acceptance Criteria:**

**Given** alpha.1 có `uxui_cli/context.py` phẳng, còn `project_status` và `project_doctor` nằm trong `uxui_cli/lifecycle.py` (sau Story 2.1c thuộc package `lifecycle`), được `uxui_cli/main.py` và `uxui_cli/mcp_server.py` gọi thẳng
**When** dời chúng vào package `context` theo Structural Seed: dịch vụ `status` và `doctor` dùng `lifecycle.inspect`, `hosts`, `config`; dịch vụ tra Rule và ngữ cảnh dùng `rules`, `config`, `hosts`
**Then** package có `__init__.py` làm barrel xuất các hàm dịch vụ và kiểu yêu cầu, có `CLAUDE.md` ≤ 150 dòng, mọi file mã ≤ 300 dòng (dung sai 360)
**And** test duyệt AST của AD-1 pass: `context` chỉ import `rules`, `config`, `hosts`, `tokens`, `lifecycle.inspect`, `frameworkdata`, `kernel` qua barrel; `lifecycle` không còn định nghĩa `project_status` hay `project_doctor`, và cạnh tạm nào khai cho hai hàm này ở danh sách tạm của test AST được gỡ
**And** story sửa dòng import `project_status`, `project_doctor` từ `uxui_cli.lifecycle` của `tests/test_v4_suite.py` sang barrel `uxui_cli.context` trong chính story này, không để `lifecycle` tái xuất từ `context`; test duyệt AST của AD-1 áp cả cho `tests/`
**And** vì module phẳng `uxui_cli/context.py` được thay bằng package, mục `uxui_cli/context.py` = `context` được gỡ khỏi bảng bí danh module của test AST (Story 1.2a) trong chính story này, và mọi import của `tests/test_v4_suite.py` từ `uxui_cli.context` đi qua barrel của package

**Given** lệnh `uxui status`, `uxui doctor`, `uxui context` và lệnh tra Rule của CLI
**When** đọc mã của `cli` sau story này
**Then** mỗi lệnh dựng đối tượng yêu cầu có kiểu từ tham số rồi gọi hàm dịch vụ trong barrel `context`; `cli` không còn logic ghép finding của `doctor` hay `status`
**And** giá trị mặc định của mọi tham số được khai trên kiểu yêu cầu, không khai trong `cli`

**Given** bộ test hiện có và Bộ hồi quy âm
**When** chạy `uxui status --json`, `uxui doctor --json`, `uxui context --json` trên từng Reference consumer trước và sau khi dời
**Then** cả hai bộ test pass, và Envelope giống từng trường trừ `runId` và `timestamp` (hành vi không đổi)

**Covers:** FR-14 · **Spine:** AD-1, AD-23

### Story 4.1b: Move the MCP Server Onto Shared Service Functions

As a người bảo trì Framework,
I want server MCP nằm trong package `uxui_cli/mcp` (stdio, bảng phiên bản, tools, resources) và mỗi tool gọi đúng hàm dịch vụ mà lệnh CLI tương ứng gọi, nhận một đối tượng yêu cầu có kiểu,
So that các story sửa lỗi sau sửa một chỗ cho cả CLI lẫn MCP, và CLI với MCP không thể có tham số hay mặc định khác nhau.

**Acceptance Criteria:**

**Given** `uxui_cli/mcp_server.py` của alpha.1 có logic nghiệp vụ `_list_skills_data` và `_tokens_summary`
**When** dời server vào package `mcp` và dời hai hàm đó vào barrel của `hosts` và `tokens` theo Structural Seed
**Then** package `mcp` có `__init__.py` làm barrel và `CLAUDE.md` ≤ 150 dòng, mọi file mã ≤ 300 dòng (dung sai 360)
**And** test duyệt AST của AD-1 pass: `mcp` chỉ import `verify`, `context`, `hosts`, `tokens`, `lifecycle.inspect`, `frameworkdata`, `kernel` qua barrel; không import `release`, `config`, `rules`, `cli` hay phần nào của `lifecycle` ngoài `lifecycle.inspect`; `find_repo_root` và đường dẫn an toàn lấy từ `kernel`, không từ `context`

**Given** tám tool `uxui_status`, `uxui_doctor`, `uxui_context`, `uxui_rules`, `uxui_skills_list`, `uxui_skill_read`, `uxui_verify`, `uxui_tokens`
**When** đọc mã của từng tool
**Then** `uxui_status`, `uxui_doctor`, `uxui_rules`, `uxui_context` gọi hàm dịch vụ của `context`; `uxui_verify` gọi hàm dịch vụ của `verify`; hai tool Skill gọi `hosts`; `uxui_tokens` gọi `tokens`
**And** mỗi tool dựng đối tượng yêu cầu có kiểu từ tham số, và không mặc định nào được khai trong `mcp`; sáu tool có lệnh CLI (`uxui_status` ↔ `uxui status`, `uxui_doctor` ↔ `uxui doctor`, `uxui_context` ↔ `uxui context`, `uxui_rules` ↔ `uxui rules`, `uxui_skills_list` ↔ `uxui skills list`, `uxui_verify` ↔ `uxui verify`) gọi cùng hàm với cùng kiểu yêu cầu như lệnh đó
**And** `uxui_tokens` và `uxui_skill_read` không có lệnh CLI ở alpha.1 và story này không thêm lệnh; chúng chỉ gọi hàm dịch vụ của `tokens` và `hosts` với kiểu yêu cầu của hàm đó

**Given** bảng phiên bản giao thức trong `mcp` chỉ có dòng `2024-11-05`
**When** test thêm một dòng phiên bản giả vào bảng
**Then** `initialize` với phiên bản giả được trả lời mà không sửa module nào của tools hay resources

**Given** bộ test MCP hiện có và một bản ghi phiên lời gọi alpha.1 (`initialize`, `tools/list`, `resources/list`, mỗi tool một lời gọi hợp lệ trên Reference consumer)
**When** phát lại bản ghi trên server sau khi dời
**Then** bộ test hiện có và Bộ hồi quy âm pass, và mọi phản hồi giống bản alpha.1 từng trường trừ `runId` và `timestamp`

**Covers:** FR-13, FR-14 · **Spine:** AD-1, AD-17, AD-23

### Story 4.2: Survive Malformed and Oversized JSON-RPC Lines

As a agent lập trình,
I want server MCP trả lỗi JSON-RPC cho mọi dòng hỏng hoặc quá dài rồi tiếp tục phục vụ, và không bao giờ trả lời notification,
So that một dòng xấu từ Host không làm mất phiên làm việc và không làm Host nhận phản hồi lạ.

**Acceptance Criteria:**

**Given** server đang chạy qua stdio và đã trả lời `initialize`
**When** gửi `{"jsonrpc":"2.0","id":1,"method":5}` rồi gửi `{"jsonrpc":"2.0","id":2,"method":"tools/list"}`
**Then** dòng đầu nhận lỗi `-32600`, dòng sau nhận danh sách tool với `id` 2, tiến trình vẫn sống
**And** test `test_mv03_non_string_method_keeps_server_alive` fail trên mã alpha.1, pass trên mã đã sửa, được ghi cho `MV-03` trong sổ hồi quy audit (FR-39) với `proof` `baseline-cli`

**Given** server đang chạy và đã trả lời `initialize`
**When** gửi các message hợp lệ không có `id`: `{"jsonrpc":"2.0","method":"tools/list"}`, `{"jsonrpc":"2.0","method":"notifications/initialized"}`, `{"jsonrpc":"2.0","method":"khong-ton-tai"}`, rồi gửi một request có `id` 9
**Then** stdout chỉ có đúng một dòng phản hồi, mang `id` 9
**And** gửi `{"jsonrpc":"2.0","id":null,"method":"ping"}` nhận lỗi `-32600`, không nhận kết quả
**And** test `test_mv04_notification_never_answered` (gồm cả ca `"id": null`) fail trên mã alpha.1, pass trên mã đã sửa, được ghi cho `MV-04` trong sổ hồi quy audit với `proof` `baseline-cli`

**Given** server đang chạy và đã trả lời `initialize`
**When** gửi một dòng không phải JSON, một mảng JSON, và một object thiếu `jsonrpc`
**Then** dòng không phải JSON nhận `-32700`, hai dòng sau nhận `-32600`, và request hợp lệ gửi kế tiếp vẫn được trả lời

**Given** giới hạn độ dài dòng là 4 MiB `[ASSUMPTION: giới hạn 4 MiB]` (ngưỡng là tham số khởi động `uxui mcp serve --max-line-bytes`, mặc định là hằng 4 MiB trong `mcp`, vì giới hạn áp trước khi biết project)
**When** gửi một dòng 5 MiB rồi một request hợp lệ tới server chạy không có cờ, và gửi một dòng 2 KiB tới server chạy với `--max-line-bytes 1024`
**Then** dòng vượt giới hạn nhận lỗi `-32600` mà server không giữ quá giới hạn trong bộ nhớ, request kế tiếp được trả lời
**And** `mcp` không import `config` và `design.config.json` không có khoá nào cho MCP server; test hồi quy cho `MV-18` (dòng 5 MiB, không dùng cờ mới) fail trên mã alpha.1, pass trên mã đã sửa, được ghi cho `MV-18` trong sổ hồi quy audit với `proof` `baseline-cli`

**Given** server vừa khởi động theo bắt tay `initialize` (bảng phiên bản `2024-11-05`)
**When** gửi `tools/list` có `id` 1 trước `initialize`, rồi `ping` có `id` 2, rồi `initialize` và `tools/list` có `id` 3
**Then** `id` 1 nhận lỗi `-32600` báo phải `initialize` trước, `id` 2 nhận kết quả rỗng, `id` 3 nhận danh sách tool, và tiến trình vẫn sống
**And** test của vế này mang ID `MV-18` trong tên và được ghi vào sổ cùng mục `MV-18`; mọi test MCP hiện có trong `tests/test_v4_suite.py` đã gửi `initialize` đầu tiên nên vẫn pass

**Given** mỗi kịch bản trên
**When** đọc stdout và stderr
**Then** stdout chỉ chứa các dòng JSON-RPC hợp lệ, chẩn đoán ra stderr, không phản hồi nào có `"id": null` cho message đã có `id` hợp lệ

**Covers:** FR-13 · **Spine:** AD-1, AD-5, AD-9, AD-17, AD-19 · **Audit:** MV-03, MV-04, MV-18

### Story 4.3: Validate Tool Arguments Against Published Schemas

As a agent lập trình,
I want mọi tham số tool được kiểm bằng `jsonschema` theo đúng schema đầu vào đã công bố, sinh từ kiểu yêu cầu, và mọi tool công bố là chỉ đọc,
So that tham số sai không bao giờ bị ép kiểu ngầm thành một lượt verify khác ý tôi, và Host biết gọi tool không ghi gì.

**Acceptance Criteria:**

**Given** server đang chạy trên Reference consumer
**When** gọi `uxui_verify` với `{"release": "false"}`
**Then** kết quả tool có `isError: true` kèm Reason code `INVALID_ARGUMENTS` và đường dẫn tới tham số sai; verify không được chạy
**And** test `test_mv05_string_release_rejected` fail trên mã alpha.1, pass trên mã đã sửa, được ghi cho `MV-05` trong sổ hồi quy audit (FR-39) với `proof` `baseline-cli`

**Given** server đang chạy
**When** gọi `uxui_verify` với `{"scope": "everything"}` và gọi `uxui_rules` với một trường không có trong schema
**Then** cả hai nhận `isError: true` với Reason code `INVALID_ARGUMENTS`; không tham số nào bị ép kiểu hay bị bỏ qua ngầm
**And** story này là nơi đầu tiên phát `INVALID_ARGUMENTS` nên thêm mã vào enum Reason code của `kernel` với `level` `run`, trạng thái `ERROR`, exit 2 (đầu vào sai, AD-5), và test duyệt enum của Story 1.2a pass

**Given** server đang chạy
**When** gọi `tools/call` với tên `uxui_khong_ton_tai`, gọi `tools/call` thiếu trường `name`, và gửi `{"jsonrpc":"2.0","id":3,"method":"tools/call","params":"x"}` (`params` không phải object)
**Then** cả ba nhận lỗi giao thức `-32602`, không phải kết quả tool và không phải `-32603`
**And** `tests/test_v4_suite.py` (ca `uxui_unknown_tool` mang `id` 18 đang khẳng định `result.isError`) được sửa để khẳng định lỗi `-32602`; `CHANGELOG.md` ghi đổi này

**Given** phản hồi `tools/list`
**When** đọc từng tool
**Then** mọi tool có tên dạng `uxui_*`, `annotations.readOnlyHint` là `true`, và `inputSchema` có `additionalProperties: false`
**And** test so `inputSchema` của cả tám tool với schema sinh từ kiểu yêu cầu của hàm dịch vụ: khớp tên, kiểu, giá trị liệt kê và mặc định
**And** riêng sáu tool có lệnh CLI (Story 4.1b), test so thêm với tập cờ của lệnh qua ánh xạ tên suy từ kiểu yêu cầu: trường `camelCase` ↔ cờ `--kebab-case`, trừ cờ alpha.1 khác tên được khai bí danh trên kiểu yêu cầu (`projectPath` ↔ `--project`, `ruleId` ↔ `--id`, `packageMode` ↔ `--package`), và bỏ cờ vận chuyển như `--json`; `uxui_tokens` và `uxui_skill_read` không bị so với CLI
**And** cờ chỉ có ở CLI được khai trên kiểu yêu cầu bằng đánh dấu `cliOnly` kèm lý do, và test bỏ qua đúng các cờ đó: `--json` và `--format` (MCP luôn trả Envelope), `--verbose` (cờ chung, chẩn đoán ra stderr), `--config` của `verify` (MCP chỉ đọc cấu hình mặc định của project); `--base` của `verify` (Story 3.5) KHÔNG là `cliOnly`: kiểu yêu cầu của verify có trường `base` nên `uxui_verify` nhận cùng trường; một cờ CLI không có trường trên kiểu yêu cầu và không khai `cliOnly` làm test fail

**Covers:** FR-13 · **Spine:** AD-17, AD-19, AD-23, AD-25 · **Audit:** MV-05

### Story 4.4: Resolve Every Call Per Project and Paginate Results

As a agent lập trình,
I want mỗi lời gọi tool và resource phân giải dữ liệu, mức tin cậy và gốc theo đúng project được chỉ định, và kết quả dài trả theo trang thay vì bị cắt,
So that ở chế độ nhiều repo tôi không đọc nhầm cấu hình của repo khác và luôn nhận JSON đọc được.

**Acceptance Criteria:**

**Given** server chạy với `--project /goc` và tiến trình có `cwd` khác `/goc`
**When** gọi `uxui_status` với `projectPath` tương đối `apps/web`
**Then** project được phân giải thành `/goc/apps/web`, không theo `cwd` của server
**And** `projectPath` trỏ ra ngoài `/goc` (qua `..` hay symlink) bị từ chối bằng kết quả tool `isError: true` kèm Reason code `PATH_BOUNDARY_DENIED` khi không bật chế độ nhiều repo, thay cho lỗi JSON-RPC `-32000` của alpha.1; `tests/test_v4_suite.py` (ca `id` 16 đang khẳng định `error.message`) được sửa theo, và `CHANGELOG.md` ghi đổi này

**Given** server ở chế độ nhiều repo, hai Consumer repo A và B có `design.config.json` khác nhau
**When** đọc lần lượt bốn resource `uxui://config`, `uxui://rulebook`, `uxui://rule-index`, `uxui://skills`, mỗi resource với `?projectPath=<B>` rồi `?projectPath=<A>` (A và B có cấu hình và Runtime khác nhau)
**Then** mỗi lần trả đúng dữ liệu của repo được hỏi
**And** test hồi quy cho `MV-17` fail trên mã alpha.1 và pass trên mã đã sửa, được ghi cho `MV-17` trong sổ hồi quy audit với `proof` `baseline-cli`

**Given** server đang chạy và Consumer repo được `update` sang Pin khác giữa hai lời gọi `uxui_rules`
**When** gọi lần thứ hai
**Then** dữ liệu và `runtimeTrust` phản ánh Runtime mới mà không khởi động lại server
**And** khi file Journal đang mở `.uxui/transactions/active.json` tồn tại, mọi tool cần dữ liệu Runtime (`uxui_context`, `uxui_rules`, `uxui_skills_list`, `uxui_skill_read`, `uxui_verify`, `uxui_tokens`) trả `isError: true` với Reason code `INCOMPLETE_TRANSACTION` do `frameworkdata.open_runtime` từ chối, còn `uxui_status` và `uxui_doctor` vẫn trả kết quả kèm `incompleteTransaction: true` và finding như alpha.1

**Given** Runtime có hơn 50 Rule `[ASSUMPTION: 50 mỗi trang]` (mặc định 50 khai trên kiểu yêu cầu của hàm dịch vụ tra Rule, không phải khoá trong `design.config.json`)
**When** gọi `uxui_rules` không có con trỏ, rồi gọi tiếp với `nextCursor` nhận được cho tới hết
**Then** mỗi trang có tối đa 50 Rule, trang cuối không có `nextCursor`, hợp các trang bằng đúng danh sách Rule không trùng không thiếu
**And** lệnh CLI tương ứng nhận cùng con trỏ qua `--cursor` và trả cùng trang

**Given** mọi tool được gọi trên Reference consumer lớn nhất, kể cả `uxui_context` không có Task hint
**When** phân tích mọi phản hồi
**Then** mọi phản hồi là JSON hợp lệ, không phản hồi nào chứa chuỗi `[TRUNCATED]`
**And** test hồi quy cho `MV-08` và `MV-16` fail trên mã alpha.1 và pass trên mã đã sửa, được ghi vào sổ hồi quy audit với `proof` `baseline-cli`

**Given** chuỗi lời gọi mọi tool và resource ở hai chế độ trên
**When** so hash cây của từng Consumer repo trước và sau
**Then** hash không đổi; server không ghi byte nào vào project (NFR-3)

**Covers:** FR-14 · **Spine:** AD-4, AD-9, AD-17, AD-19, AD-21, AD-23, AD-25 · **Audit:** MV-08, MV-16, MV-17

## Epic 5: Adopt in a Real Monorepo

Người dùng cài Framework vào một monorepo thật. Stack và App scope được nhận diện từ file khai báo gói, Luật dự án đứng sau sàn bắt buộc và trước các Rule còn lại của Framework, file `seeded` đặt ở nơi người dùng chọn, và không file hạ tầng nào của dự án bị đụng. Story 5.1 (schema cấu hình) phải xong trước mọi story khác. Story 5.2 (nhận diện stack) đi trước 5.3 và 5.8. Story 5.4 đi trước 5.5 và 5.7. Mọi phép đo trên Chuẩn đích làm trên bản sao, dựng bằng `rsync` vào một thư mục `mktemp -d` và loại `node_modules`; không story nào ghi hay commit vào Chuẩn đích.

### Story 5.1: Extend Config Schema with App Scopes and Paths

As a người dùng Consumer repo,
I want `design.config.json` khai được nhiều App scope, vị trí file `seeded`, Luật dự án và tham số theo Check,
So that một monorepo nhiều app được mô tả bằng một file cấu hình duy nhất mà cấu hình alpha.1 vẫn hợp lệ.

**Acceptance Criteria:**

**Given** package `config` sở hữu một JSON Schema và một module mặc định (AD-9)
**When** schema được mở rộng
**Then** schema có thêm các khoá `scopes`, `paths` (`root`, `baseline`, `tokenBridge`, `exceptions`, `performanceBudget`, `supportMatrix`), `projectRules`, `adapterOptions.<adapterId>`, `checks.<checkId>`; các khoá `verify`, `lifecycle` do Epic 2–4 thêm được giữ nguyên; `schemaVersion` vẫn là `2`
**And** khoá `adapters` giữ đúng kiểu của alpha.1 (`schemas/design.config.v2.schema.json`: mảng chuỗi tên Source adapter được bật) ở cấp gốc và trong `scopes[i]`; tham số của từng adapter chỉ khai dưới `adapterOptions.<adapterId>` (ví dụ `adapterOptions.jsx.classMergeFunctions`); cấu hình có `adapters` là object cho trạng thái `ERROR`, exit 2, Reason code `CONFIG_INVALID`
**And** không có khoá gốc `tokenBridge`, `baseline` hay `mcp`; đường dẫn file `seeded` và Baseline chỉ khai dưới `paths`, và `design.config.json` không chứa tham số của MCP server (khối `agentIntegration.mcp` của alpha.1 giữ nguyên)
**And** mỗi khoá mới có giá trị mặc định trong module mặc định của `config`, và test kiểm mọi khoá trong schema đều có mặc định
**And** schema khai mọi khoá thuộc đúng một trong bốn loại (AD-9): loại định phạm vi (`sourceRoots`, `generatedRoots`, `scopes[i].sourceRoots`, `scopes[i].inScope`, `adapters` (bỏ một Source adapter làm File UI của nó thành `UNSUPPORTED`), và khoá mới `excludeGlobs` ở cấp gốc và trong `scopes[i]`: glob do repo thêm; glob loại file test và story mặc định của Framework `**/*.test.*`, `**/*.spec.*`, `**/*.stories.*`, `**/__tests__/**` nằm trong module mặc định, không phải giá trị của khoá); loại sinh khoảng miễn (`checks.<checkId>.enabled`: giá trị nới hơn được nhận, không bao giờ `CONFIG_INVALID`, nhưng luôn sinh `CHECKS_DISABLED`, Story 5.5); loại tham số Check/adapter (`checks.<checkId>.*` trừ `enabled`, `adapterOptions.<adapterId>.*`, gồm `adapterOptions.tailwind.configPath` với hướng `superset` trên tập cấu hình Tailwind Framework tự tìm (Story 6.7); `adapterOptions.tailwind` là khối tham số của bộ giải nghĩa class Tailwind dùng chung, không phải tên adapter), loại tham số chỉ nhận giá trị chặt hơn hoặc bằng mặc định của Framework; và loại vận hành/vị trí (`verify.timeoutSeconds`, `verify.gitTimeoutSeconds`, `verify.workers`, `paths.*`, `projectRules`, khối Host và Kênh, `tier`, `platform`, `profiles`), mỗi khoá kèm lý do trong schema vì sao nó không làm mất Issue nào (`platform: no-ui` có File UI hay có file JSX trong tập quét của Story 6.9b là `CONFIG_INVALID`); khoá định phạm vi, sinh khoảng miễn và vận hành không khai hướng chặt hơn, và mọi File UI mà khai báo định phạm vi của repo làm không được kiểm sinh khoảng miễn `SCOPE_EXCLUDED` (Story 5.4, 6.2); test duyệt schema fail khi một khoá bất kỳ của schema không khai loại, và schema không có khoá ngưỡng tỷ lệ file không được kiểm
**And** `profiles` (cấp gốc và `scopes[i]`) thuộc loại vận hành: nó chỉ thêm Profile vào tập nhận diện cho `context`, hướng dẫn agent và `doctor`, không đổi tập Check hay trạng thái của verify (AD-9); mọi giá trị hợp lệ theo schema đều nạp không lỗi; mặc định là mảng rỗng (không thêm gì), nên module mặc định không phụ thuộc kết quả nhận diện

**Given** schema v2 của alpha.1 bắt buộc `rulebookVersion`, `performanceBudgetRef`, `supportMatrixRef`, `exceptionRegisterRef`
**When** schema được mở rộng
**Then** bốn khoá đó rời khỏi `required`; cấu hình thiếu chúng nhưng khai `paths.performanceBudget`, `paths.supportMatrix`, `paths.exceptions` (hoặc dùng mặc định) nạp không lỗi
**And** ba khoá `performanceBudgetRef`, `supportMatrixRef`, `exceptionRegisterRef` được đọc như tên cũ của `paths.performanceBudget`, `paths.supportMatrix`, `paths.exceptions`; khai cả tên cũ lẫn tên mới với cùng giá trị thì nạp không lỗi, khác giá trị thì trạng thái `ERROR`, exit 2, Reason code `CONFIG_INVALID`, Envelope nêu cả hai đường dẫn JSON
**And** cấu hình của hai Reference consumer (vẫn dùng tên `*Ref`) nạp không lỗi và file trên đĩa không đổi

**Given** một mục `scopes[i]` khai `name`, `sourceRoots`, `profiles`, `adapters`, `inScope`
**When** cấu hình được nạp
**Then** mọi khoá khai trong `scopes[i]` thắng giá trị cùng tên ở cấp gốc; Profile của App scope khai bằng `profiles` (mảng tên Profile, cùng tên và cùng kiểu với khoá gốc của alpha.1), không có khoá số ít `profile`
**And** khoá không khai trong `scopes[i]` lấy giá trị cấp gốc, rồi tới module mặc định

**Given** cấu hình alpha.1 một-scope không có khoá `scopes` (fixture lấy từ `init` của alpha.1)
**When** cấu hình được nạp
**Then** có đúng một App scope ngầm dựng từ `sourceRoots`, `profiles`, `adapters` cũ, và không có lỗi
**And** file trên đĩa không đổi byte nào, vì chuyển đổi chỉ diễn ra trong bộ nhớ

**Given** cấu hình không phải object (mảng, chuỗi), sai schema, có hai App scope cùng một phần tử `sourceRoots`, hoặc một tên App scope xuất hiện hai lần
**When** bất kỳ lệnh nào nạp cấu hình
**Then** lệnh dừng với trạng thái `ERROR`, exit 2 và Reason code `CONFIG_INVALID` cho mọi lỗi schema cấu hình, Envelope nêu đường dẫn JSON của khoá lỗi
**And** `INVALID_INPUT` chỉ dùng cho tham số CLI sai, không dùng cho lỗi cấu hình

**Given** ba App scope có `sourceRoots` lần lượt `apps`, `apps/app-01`, `apps/app-01/src`
**When** hàm gán App scope của `config` nhận đường dẫn `apps/app-01/src/a.tsx`, `apps/app-01/b.css` và `docs/c.css`
**Then** kết quả lần lượt là scope có `apps/app-01/src`, scope có `apps/app-01`, và không thuộc App scope nào
**And** hàm là hàm thuần, có test riêng trong `tests/config/`; hàm này thay phép so `sourceRoots` của Story 3.5 và 3.6, còn tên trường Envelope (`changedFilesOutsideAppScope`, `checksNotApplicable`) giữ nguyên
**And** `config` có thêm hàm thuần chọn File UI theo App scope: nhận danh sách đường dẫn của toàn project (file đã track luôn có dù khớp `.gitignore`; file chưa track khớp `.gitignore` được track đã bị bỏ) và cấu hình đã nạp, nhận diện File UI theo danh sách đuôi File UI của Framework trong module mặc định (PRD §3, không phụ thuộc cấu hình), trả cho mỗi App scope tập File UI (theo `sourceRoots`, bảng Source adapter → đuôi của module mặc định), số file bị loại bởi `excludeGlobs`/`generatedRoots`, và danh sách file có đuôi File UI không được kiểm vì khai báo của repo (ngoài mọi `sourceRoots` của App scope trong phạm vi, thuộc App scope `inScope: false`, khớp glob do repo thêm, dưới `generatedRoots`; không tính glob test/story mặc định, và không tính `vendor/rulebook/` chỉ khi hàm được báo project có Lock tin cậy); engine của `verify` là nơi duy nhất áp hàm này trong lượt verify, còn `context` (`doctor`, `uxui context`) gọi cùng hàm để đếm, không import `verify` (AD-1, AD-10); test trong `tests/config/` kiểm hàm trên một danh sách đường dẫn cố định

**Covers:** FR-53 · **Spine:** AD-9, AD-22, AD-1, AD-10

### Story 5.2: Detect Stack From Package Manifests and Workspaces

As a người dùng Consumer repo,
I want `uxui` nhận diện stack từng app và package của monorepo từ file khai báo gói,
So that đề xuất App scope dựa trên cấu trúc thật thay vì 500 file đầu tiên tình cờ quét được.

**Acceptance Criteria:**

**Given** fixture monorepo tổng hợp trong `tests/fixtures/` có `pnpm-workspace.yaml` (`apps/*`, `packages/*`), app Vite + React + Tailwind 3 có `components.json`, app Next.js, package UI dùng chung, thư mục `docs/vendor-sample/` chứa 50 file `.tsx` và có `package.json` riêng không thuộc workspace nào, cùng các thư mục `node_modules`, `dist`, `.next`, `out`, `.turbo`
**When** hàm nhận diện stack của `context` chạy trên fixture
**Then** kết quả liệt kê mỗi workspace có UI kèm đường dẫn `src`, framework (React, Vite, Next), phiên bản Tailwind đọc từ file khai báo gói, và thư viện component (Radix, shadcn qua `components.json`, MUI, antd)
**And** `docs/vendor-sample` không được đề xuất làm `sourceRoots`

**Given** cùng fixture
**When** việc duyệt thư mục được ghi lại bằng một test theo dõi lời gọi duyệt
**Then** không file nào dưới `node_modules`, `dist`, `.next`, `out`, `.turbo`, `coverage`, `storybook-static` được mở
**And** thư mục bị loại được cắt ngay lúc duyệt, không duyệt rồi mới lọc

**Given** fixture có package gốc chỉ khai trường `workspaces` của npm thay cho `pnpm-workspace.yaml`
**When** nhận diện chạy
**Then** các workspace được liệt kê giống như khi khai bằng `pnpm-workspace.yaml`
**And** danh sách workspace (`{name, path}` đọc từ `pnpm-workspace.yaml` hoặc `package.json#workspaces`) do một hàm thuần của `config` trả; hàm nhận diện stack của `context` gọi hàm đó, và `verify` (Story 6.7) gọi cùng hàm mà không import `context`; test duyệt import của AD-1 pass (AD-9)
**And** `config` có hàm thuần nhận diện Profile cho từng App scope (đầu vào: kết quả liệt kê workspace, file khai báo gói đã đọc, danh sách đường dẫn của App scope), đọc bảng tín hiệu của nhóm kế tiếp; `context`, `doctor` và phần chỉ để báo của Envelope verify (Story 5.4) cùng gọi hàm này, không import chéo; kết quả không bao giờ đổi tập Check hay trạng thái của verify (AD-9); nhận diện sai được sửa trong bảng hay hàm này của Framework, không bằng cấu hình của repo (AD-9)

**Given** bảng tín hiệu → Profile là dữ liệu trong module mặc định của `config`, mỗi dòng gồm loại tín hiệu (dependency trong `package.json` của App scope hay workspace gốc, mẫu đường dẫn route như `app/**/checkout/**`, `pages/**/cart*`, thư mục như `src/pos/`), giá trị và Profile (`saas-erp-crm`, `mobile-pos`, `ecommerce`, `booking-services`, `landing-content`, `ai-native`)
**When** hàm nhận diện chạy trên các fixture golden: một fixture dương và một fixture âm cho mỗi Profile, repo một package không có workspace, App scope có `sourceRoots` không trùng workspace nào, và fixture không khớp tín hiệu nào
**Then** fixture dương nhận đúng Profile của nó, fixture âm không nhận; một App scope khớp tín hiệu của nhiều Profile nhận tất cả; repo một package được coi là một App scope và nhận diện trên `package.json` gốc; App scope không trùng workspace dùng `package.json` gần nhất phía trên `sourceRoots` của nó
**And** fixture không khớp tín hiệu nào cho `detectedProfiles` rỗng và `profileDetection: "none"`; khi có tín hiệu khớp thì `profileDetection` là `signals` kèm danh sách tín hiệu đã khớp; test golden đọc bảng từ module mặc định, không chép tay, và fail khi một Profile trong `profiles/` thiếu fixture dương hay âm

**Given** fixture có 5.000 file `.js` trong một thư mục build không nằm trong danh sách loại, và mã cũ có giới hạn quét 500 file
**When** nhận diện chạy
**Then** kết quả không có trường `boundedScanCapped` mang giá trị `true` và không phụ thuộc số file đã quét
**And** có test mang ID `MV-11` trong tên, fail trên mã alpha.1 (commit `a1e18fb`) và pass sau khi sửa

**Given** bản sao Chuẩn đích
**When** hàm nhận diện chạy
**Then** kết quả đề xuất đủ chín app UI (`app-01`, `app-02`, `app-03`, `app-04`, `app-05`, `app-06`, `app-07`, `app-08`, `app-09`) và các package UI dùng chung (gồm `packages/pkg-ui`, `packages/app-13`) làm App scope
**And** gợi ý Profile cho từng App scope theo bảng tín hiệu (ví dụ mong đợi `apps/app-01` → `saas-erp-crm`, `apps/app-03` → `mobile-pos`; tín hiệu đã khớp được ghi vào ghi chú hoàn tất), không đề xuất `docs/ui-audit` làm `sourceRoots`, và chạy xong dưới 10 giây (ngưỡng đọc từ cấu hình, mặc định 10 giây) (kiểm bằng người duyệt)

**Covers:** FR-24 · **Spine:** AD-1, AD-6, AD-9 · **Audit:** MV-11, TR-01, TR-02, TR-03

### Story 5.3: Seed App Scopes and Adapters During Init

As a người dùng Consumer repo,
I want `init` tạo `design.config.json` với App scope, Profile và Source adapter đã đề xuất,
So that tôi bắt đầu từ cấu hình đúng với repo của mình thay vì một cấu hình `css-html` mặc định.

**Acceptance Criteria:**

**Given** fixture monorepo của story 5.2
**When** chạy `uxui init --dry-run --json`
**Then** kế hoạch chứa nội dung `design.config.json` do hàm thuần của `context` dựng, có mảng `scopes` với một mục cho mỗi workspace UI, mỗi mục có `sourceRoots`, `profiles` (mảng một Profile gợi ý), `adapters` (mảng tên Source adapter, đúng kiểu của Story 5.1)
**And** `cli` chỉ chuyển nội dung đó cho planner của `init`; nhận diện stack không nằm ở `cli` hay `lifecycle` (test duyệt import của AD-1 pass)

**Given** fixture có app Next.js toàn file `.tsx` và `.css`
**When** chạy `uxui init --dry-run --json`
**Then** App scope của app đó có `adapters` chứa Source adapter CSS
**And** Envelope liệt kê đuôi `.tsx` của App scope đó trong `detectedStack.unsupportedExtensions`, kèm một cảnh báo nêu Source adapter còn thiếu
**And** cấu hình không ghi Source adapter `css-html` cho App scope chỉ có `.tsx`

**Given** một App scope chỉ có file mà không Source adapter nào đã cài kiểm được
**When** chạy `uxui init --apply`
**Then** App scope được ghi với `inScope: false` kèm trường lý do, và kế hoạch nêu tên App scope đó

**Given** `design.config.json` đã tồn tại (file `seeded`)
**When** chạy lại `uxui init --apply`
**Then** `design.config.json` không đổi byte nào (AD-8, AD-9)

**Given** test hồi quy cho nửa `init` của phát hiện `E2E-03`
**When** bộ test chạy
**Then** có test mang ID `E2E-03` trong tên, khẳng định `init` không ghi Source adapter không dùng được, fail trên mã alpha.1 (commit `a1e18fb`) và pass sau khi sửa
**And** test được ghi vào sổ hồi quy audit

**Covers:** FR-24, FR-53 · **Spine:** AD-6, AD-8, AD-9, AD-19 · **Audit:** E2E-03, TR-03

### Story 5.4: Run Verify and Context per App Scope

As a agent lập trình,
I want verify và `uxui context` chạy được cho một App scope hoặc mọi App scope,
So that mỗi app trong monorepo được kiểm theo Source adapter của chính nó và nhận hướng dẫn theo Profile của chính nó.

**Acceptance Criteria:**

**Given** fixture có hai App scope trong phạm vi (`web`, `admin`) và một App scope `inScope: false` (`legacy`), mỗi scope có file CSS mang Issue
**When** chạy `uxui verify --scope full --json`
**Then** Envelope có trường `appScopes` với kết quả riêng của `web` và `admin` (trạng thái, file đã kiểm, Issue)
**And** trạng thái gộp tính theo thứ tự của PRD §3 trên các App scope trong phạm vi
**And** kết quả riêng của mỗi app tính bằng cùng hàm gộp và cùng luật khoảng miễn; khoảng miễn không quy được về đúng một App scope (`EXTERNAL_CONFIG`, `SCOPE_EXCLUDED` của file không thuộc App scope trong phạm vi nào, ở đây file của `legacy`) tính cho mọi App scope, nên `appScopes.web.status` và `appScopes.admin.status` không là `PASS`; `appScopes[i].status` chỉ là `PASS` khi trạng thái lượt là `PASS` (AD-5)
**And** Envelope có `detectedProfiles` và `profileDetection` (`signals` hoặc `none`) cho từng App scope, lấy từ hàm nhận diện Profile của `config` (Story 5.2), chỉ để báo: chúng không đổi tập Check, trạng thái hay exit code
**And** fixture không có `legacy`, `web` sạch và chỉ `admin` có Issue. Lượt chung và `admin` là `FAIL`. `web` có `status: "FAIL"` kèm `inheritedFromRun: true`, danh sách Issue riêng rỗng (AD-5). Chạy riêng `--app-scope web` trên cùng cây cho `PASS` nếu không có kết quả chung cản trở.

**Given** cùng fixture
**When** chạy `uxui verify --scope full --app-scope admin --json`
**Then** các Check riêng của app chỉ kiểm file thuộc `admin`, và Envelope nêu App scope đã chọn
**And** `--app-scope` với tên không tồn tại cho trạng thái `ERROR`, exit 2, Reason code `UNKNOWN_APP_SCOPE`; story thêm mã này vào enum Reason code của `kernel` với `level: run`, trạng thái `ERROR`, exit 2, và test duyệt enum của Story 1.2a pass
**And** `--release --app-scope admin` bị từ chối trước khi kiểm file nào: trạng thái `ERROR`, exit 2, Reason code `INVALID_SCOPE` (`--release` chỉ chạy với `--scope full` toàn project, tại gốc git nếu có git, AD-5, Story 3.4a); `--app-scope legacy` (App scope khai `inScope: false`) bị từ chối với trạng thái `ERROR`, exit 2, Reason code `APP_SCOPE_OUT_OF_SCOPE`, không file nào của `legacy` được mở; story thêm `APP_SCOPE_OUT_OF_SCOPE` vào enum với `level: run`, trạng thái `ERROR`, exit 2, và test duyệt enum của Story 1.2a pass

**Given** App scope `legacy` có `inScope: false`
**When** chạy verify ở mọi Scope
**Then** không giao file của `legacy` cho Check riêng của app. Từ 6.9b, sweep vẫn đọc các file này trong Scope theo AD-13. Việc từ chối một tham số `--app-scope legacy` không hợp lệ ở nhóm trước vẫn xảy ra trước khi đọc file
**And** Envelope liệt kê `legacy` trong `outOfScopeAppScopes`
**And** story này tạo trường `uncoveredUiFileCount` của Envelope và bước engine lấy danh sách file của TOÀN gốc project qua `kernel.git` (bước liệt kê đã có từ review H-3 của R1; file đã track luôn được tính dù khớp `.gitignore`; file chưa track chỉ bị bỏ khi khớp `.gitignore` được track, không theo `core.excludesFile` hay `.git/info/exclude`; có fixture «file đã track nhưng khớp `.gitignore`» có màu thô cho `FAIL`, không bị loại) rồi giao cho hàm chọn File UI của `config` (Story 5.1), đếm mọi nguồn của hàm đó (ngoài mọi `sourceRoots`, `inScope: false`, glob do repo thêm, `generatedRoots`); Story 6.2 thêm fixture cho từng nguồn, submodule và đuôi File UI
**And** mọi lượt, có hay không `--app-scope`, có mục `{code: "SCOPE_EXCLUDED", count, detail}` trong `conformanceGaps`, với `count` là số File UI của project không được kiểm (hợp của mọi nguồn, ở đây chỉ nguồn khai báo của repo), đếm trên toàn project, bằng trường `uncoveredUiFileCount` của Envelope (ở đây 1: file CSS của `legacy`), và `detail` `out-of-scope-app`; story này định nghĩa một lần `count` và `detail` của `SCOPE_EXCLUDED` cho mọi story sau: `count` là số File UI khác nhau không được kiểm trong lượt, lấy hợp của mọi nguồn (một file thuộc nhiều nguồn chỉ đếm một lần), bằng `uncoveredUiFileCount`, tối thiểu 1, và fixture lượt `--scope changed` trên repo có App scope `inScope: false` khẳng định một mục duy nhất với `detail` `out-of-scope-app,partial-scope` và `count` bằng số File UI của `legacy` cộng số File UI của App scope được chọn ngoài Scope file; còn `detail` liệt kê mọi nguồn đã gặp: các mã nguồn (`exclude-glob`, `generated-root`, `out-of-scope-app`, `outside-source-roots`, `partial-scope`, `runtime-dir-without-lock`, `submodule`) sắp tăng dần, nối bằng dấu phẩy không khoảng trắng, còn tên App scope (`legacy`) nằm trong `outOfScopeAppScopes`, không trong `detail`; `outOfScopeAppScopes` khác rỗng luôn sinh mục này với `count` tối thiểu 1, kể cả khi App scope đó không có File UI nào (fixture `legacy` không có file nào cho `NO_NEW_ISSUES`, không `PASS`); khi cả `web`, `admin` và phần quét chung đều không có Issue, lượt là `NO_NEW_ISSUES`, `reasonCode` `SCOPE_EXCLUDED`, exit 0, với `--release` exit 1, không bao giờ `PASS` (AD-5, AD-9)
**And** lượt chọn riêng `--app-scope admin` (không `--release`) chỉ lấy kết quả của `admin` và phần chung sạch nhưng vẫn mang `SCOPE_EXCLUDED` với `count` 1 (file của `legacy`), bằng `uncoveredUiFileCount` của lượt toàn repo: `admin` sạch thì trả `NO_NEW_ISSUES`, `reasonCode` `SCOPE_EXCLUDED`, exit 0, không `PASS`; trên fixture sạch không có `legacy` và không khoảng loại nào, `--app-scope admin` với `admin` sạch trả `PASS`, `uncoveredUiFileCount` = 0 (AD-5, AD-9); `SCOPE_EXCLUDED` đã có trong enum Reason code của `kernel` từ Story 3.4a (`level: run`, trạng thái `NO_NEW_ISSUES`), story này là nơi đầu tiên phát mã đó cho nhánh App scope ngoài phạm vi, và test duyệt enum của Story 1.2a pass

**Given** `web` được nhận diện Profile `landing-content` và `admin` được nhận diện Profile `saas-erp-crm` (mỗi App scope của fixture mang tín hiệu dương của đúng Profile đó theo bảng của Story 5.2, và test khẳng định `detectedProfiles` trước khi so tập Rule)
**When** chạy `uxui context --app-scope web --json` rồi `--app-scope admin`
**Then** hai tập Rule ID trả về khác nhau và mỗi tập khớp danh sách Rule của Profile tương ứng
**And** tham số `appScope` có trong kiểu yêu cầu của hàm dịch vụ, nên tool MCP tương ứng nhận cùng tham số (AD-23)
**And** Rule của Profile `all` (gồm `FND-001`, `A11Y-001`, `A11Y-005` theo `rule-index.json`) luôn có trong tập Rule mà `context` trả cho mọi App scope, kể cả khi `profiles` không liệt kê `all` hay chỉ liệt kê một Profile khác; `profiles` chỉ thêm Profile vào tập nhận diện của `context`, có test cho App scope khai `profiles: ["landing-content"]`
**And** fixture độc lập gồm `admin` được nhận diện `saas-erp-crm` nhưng cấu hình khai `profiles: ["landing-content"]`, cùng registry test có một Check tầng `static` gắn Rule chỉ thuộc `saas-erp-crm` và một vi phạm của Check đó trong file của App scope `web` (nhận diện `landing-content`): `uxui verify` chạy Check đó trên mọi App scope (`checksRun`) và cho `FAIL` với Issue ở `web`; bỏ vi phạm thì lượt là `PASS` (không khoảng miễn nào); so Envelope của cùng fixture với mọi giá trị `profiles` hợp lệ trong bảng của test (kể cả bỏ khoá), bỏ `runId`, `timestamp` và trường chỉ để báo: phần còn lại giống hệt, gồm `checksRun`, Issue, `conformanceGaps`, `reasonCodes`, `checksNotApplicable`, trạng thái và exit code, trên cả nhánh `FAIL` lẫn `PASS`. Hai trường `checksDisabled`, `checksNotApplicable` không có mục nào vì Profile (AD-9)

**Given** project khai `platform: no-ui`, một bản có thêm file `src/page.tsx` và một bản chỉ có `main.py` như `test_l15_l16_v3_migration_unicode_and_no_ui` của `tests/test_v4_suite.py`
**When** chạy `uxui verify --scope full --json` trên hai bản
**Then** bản có `src/page.tsx` cho trạng thái `ERROR`, exit 2, Reason code `CONFIG_INVALID`, Envelope nêu file có đuôi File UI tìm thấy (đếm bằng hàm chọn File UI của `config` trên toàn project, không tính file bị git bỏ qua, glob test/story mặc định, và `vendor/rulebook/` chỉ khi có Lock tin cậy), vì repo UI không được tự khai `no-ui` để nhận `N/A` (thay nhánh trả `N/A` không điều kiện ở `tools/lint_consumer.py:127` của alpha.1)
**And** bản chỉ có `main.py` vẫn trả `N/A`, exit 0, nên `test_l15_l16_v3_migration_unicode_and_no_ui` giữ nguyên kỳ vọng; test mới cho bản có File UI được thêm vào cùng file test
**And** nhánh `no-ui` có File UI → `CONFIG_INVALID` đã áp từ review H-3 của R1 (`tests/test_verify_pass_guarantee.py`); story này giữ hành vi đó khi chuyển phép đếm sang hàm chọn File UI theo App scope

**Given** cấu hình alpha.1 một-scope
**When** chạy verify và `uxui context` không có `--app-scope`
**Then** kết quả bằng kết quả của R1 trên cùng fixture, ngoại trừ các trường Envelope mới thêm và Issue của Check trước đây bị lọc theo Profile nay chạy trên mọi App scope (test ghi mọi khác biệt và khẳng định hai Reference consumer giữ trạng thái)

**Covers:** FR-53 · **Spine:** AD-9, AD-10, AD-23, AD-5 · **Audit:** TR-01, TR-23

### Story 5.5: Rank Project Rules and Disable Checks with Reasons

As a người dùng Consumer repo,
I want khai Luật dự án và tắt Check trùng với gate sẵn có kèm lý do,
So that agent đọc luật của dự án ngay sau sàn bắt buộc và tôi không nhận hai báo cáo cho cùng một vi phạm.

**Acceptance Criteria:**

**Given** `projectRules` khai hai mục, mỗi mục có `path` (ví dụ `DESIGN-SYSTEM.md`), `section` và `summary`
**When** chạy `uxui context --json`
**Then** trường `policyPrecedence` (đã có ở alpha.1, `uxui_cli/context.py`) và thứ tự Rule trong kết quả theo đúng ba bậc: sàn bắt buộc (luật và chính sách của Host, Rule nhóm bảo mật `SEC-*`, mọi Rule `A11Y-*` kể cả Rule có `wcag` rỗng như `A11Y-010`, và mọi Rule có `wcag` khác rỗng trong chỉ mục Rule như `AUT-001`, `MED-002`, `RSP-001`) → Luật dự án → các Rule còn lại của Framework
**And** tập sàn được tính từ chỉ mục Rule trong Runtime đã mở bằng một hàm thuần của `rules` nhận chỉ mục Rule (không danh sách Rule viết cứng); test khẳng định `A11Y-010`, `AUT-001` và mọi `SEC-*` nằm trong sàn, còn `FND-001` không
**And** Luật dự án được nêu bằng `path`, `section` và `summary`; nội dung file không bị chép vào kết quả
**And** Envelope của verify trên cùng fixture có và không có `projectRules` giống hệt nhau trừ `runId` và `timestamp`: Luật dự án không đổi kết quả verify

**Given** Rule `EXC-001` trong `governance/exceptions.md` hiện xếp «Luật/chính sách bảo mật và accessibility bắt buộc áp dụng > Core MUST > Profile/Pattern MUST tương thích > default SHOULD theo profile > MAY» mà không nêu Luật dự án
**When** story sửa văn bản `EXC-001` và chạy generator chỉ mục Rule
**Then** `EXC-001` ghi Luật dự án đứng ngay sau sàn bắt buộc (luật, bảo mật, accessibility bắt buộc) và trước các Rule còn lại của Framework, khớp `policyPrecedence`; câu «Nếu MUST xung đột, dừng phần liên quan và yêu cầu owner quyết định; không tự chọn» giữ nguyên từng chữ
**And** `rule-index.json` được dựng lại bằng generator, kiểm drift chỉ mục Rule (case `V-12` của Bộ hồi quy âm) vẫn pass, và test so văn bản `EXC-001` trong chỉ mục với thứ tự của `policyPrecedence`

**Given** `checks.<checkId>` khai `enabled: false`, `reason` và `replacedBy` (tên gate sẵn có, ví dụ `pnpm ui:governance`)
**When** chạy verify
**Then** Check đó không chạy, và `checksDisabled` của Envelope có một mục cho mỗi Check tắt bằng cấu hình theo dạng của Story 3.6: `reason` `config-disabled`, `detail` là lý do repo khai, `replacedBy` là gate thay thế
**And** không Check nào nằm trong `checksNotApplicable` hay `checksDisabled` vì Profile (AD-9): `CHECKS_DISABLED` chỉ đến từ Check tắt bằng cấu hình, với `count` là số Check bị tắt và `detail` là các Check ID nối bằng dấu phẩy, sắp tăng dần
**And** lượt có ít nhất một Check tắt bằng cấu hình không bao giờ trả `PASS`: không có Issue mới thì trạng thái là `NO_NEW_ISSUES`, `reasonCode` `CHECKS_DISABLED`, exit 0, và với `--release` exit 1; `conformanceGaps` có mục `{code: "CHECKS_DISABLED", count, detail}` với `count` là số Check đã tắt và `detail` là Check ID sắp tăng dần, nối bằng dấu phẩy không khoảng trắng (ví dụ `raw-color-value,raw-length-value`) (chỉ số đối trọng SM-C1)
**And** `CHECKS_DISABLED` đã có trong enum Reason code của `kernel` từ Story 3.4a với `level: run`, trạng thái `NO_NEW_ISSUES` (exit 0; 1 với `--release`); story này là nơi đầu tiên phát mã này (Check tắt bằng cấu hình), và test duyệt enum của Story 1.2a pass

**Given** fixture có hai App scope `web` và `admin`, chỉ `admin` tắt một Check bằng `scopes[i].checks`
**When** chạy verify với `--app-scope web`, với `--app-scope admin`, và với `--scope changed` chỉ đổi một file sạch thuộc `admin`
**Then** lượt `--app-scope web` không có Issue thì trả `PASS` với `conformanceGaps` rỗng; hai lượt còn lại trả `NO_NEW_ISSUES` với mục `CHECKS_DISABLED` `count` 1: khoảng miễn tính theo App scope được chọn, không theo Scope file
**And** test ở mức engine đưa vào kết quả giả lập theo file gồm một phần chưa kiểm (để lượt là `PARTIAL`) cùng một Check tắt: trạng thái gộp là `PARTIAL`, với `--release` exit 3 (`PARTIAL` thắng `NO_NEW_ISSUES`), `reasonCode` là mã của phần chưa kiểm (không phải `CHECKS_DISABLED`), còn `CHECKS_DISABLED` nằm trong `reasonCodes` và `conformanceGaps` (AD-5)

**Given** `checks.<checkId>` khai `enabled: false` nhưng thiếu `reason` hoặc `replacedBy`
**When** nạp cấu hình
**Then** lệnh dừng với trạng thái `ERROR`, exit 2, Reason code `CONFIG_INVALID`

**Given** mọi Check đang có trong package `verify`
**When** một test duyệt mã của các module Check
**Then** không Check nào chứa ngưỡng số dạng literal; mọi ngưỡng đọc từ `checks.<checkId>` với mặc định ở module mặc định của `config`
**And** schema khai cho mỗi tham số loại Check/adapter (`checks.<checkId>.*`, `adapterOptions.<adapterId>.*`) có ảnh hưởng tới kết quả Check một hướng (`min`: giá trị lớn hơn là chặt hơn; `max`: giá trị nhỏ hơn là chặt hơn; `subset`: danh sách chỉ được bớt; `superset`: danh sách hợp với mặc định), và mặc định của Framework là sàn hoặc trần; test duyệt schema fail khi một tham số không khai hướng; khoá định phạm vi, sinh khoảng miễn và vận hành/vị trí của Story 5.1 khai loại thay cho hướng và không bị test này đòi hướng; `adapterOptions.tailwind.configPath` khai hướng `superset` (chỉ thêm ứng viên cấu hình, Story 6.7)
**And** với mỗi tham số của mọi Check đang có, test đặt giá trị nới hơn mặc định một bậc → lệnh dừng với trạng thái `ERROR`, exit 2, Reason code `CONFIG_INVALID`, Envelope nêu đường dẫn JSON của khoá và giá trị mặc định; đặt giá trị chặt hơn mặc định → cấu hình nạp không lỗi và kết quả Check trên fixture tương ứng đổi theo; luật này áp như nhau cho khoá ở cấp gốc, trong `scopes[i]` và trong file truyền qua `--config` (AD-5, AD-9)
**And** ghi chú hoàn tất của story ghi `TR-14` chỉ được đóng phần «ngưỡng đọc từ cấu hình, không viết cứng»; R2 không có Check đếm số dòng file của Consumer repo (ngưỡng 300/360/500 của `research/target-repo.md` mục `TR-14`), và sổ hồi quy audit ghi rõ phạm vi thu hẹp này (kiểm bằng người duyệt)

**Covers:** FR-54 · **Spine:** AD-5, AD-9, AD-10, AD-23 · **Audit:** TR-09, TR-12, TR-14

### Story 5.6: Place Seeded Files and Warn Before Writing

As a người dùng Consumer repo,
I want chọn thư mục đặt file `seeded` và đọc kế hoạch ghi rõ từng file trước khi `--apply`,
So that gốc repo không mọc thêm thư mục và tôi biết trước file nào sẽ không đi theo git.

**Acceptance Criteria:**

**Given** cấu hình khai `paths.root: "docs/uxui"`
**When** chạy `uxui init --dry-run --json` trên repo chưa cài
**Then** sổ ngoại lệ, ngân sách hiệu năng và ma trận hỗ trợ nằm dưới `docs/uxui/` trong kế hoạch; `paths.baseline` và `paths.tokenBridge` mặc định cũng dưới `docs/uxui/`
**And** Runtime vẫn ở `vendor/rulebook/`, còn Lock và Ownership manifest vẫn dưới `.uxui/` (AD-8); ghi chú hoàn tất của story và sổ hồi quy audit ghi `TR-19` được đóng có thu hẹp: chỉ file `seeded` và Baseline dời theo `paths.root`, thư mục `.uxui/` vẫn ở gốc repo theo AD-8 (kiểm bằng người duyệt)

**Given** repo đã có `AGENTS.md` và `CLAUDE.md`
**When** chạy `uxui init --dry-run --json`
**Then** mỗi mục trong `plannedFiles` có trường `action` mang một trong các giá trị `create`, `merge-managed-block`, `replace-managed`, `skip-seeded`; `AGENTS.md` và `CLAUDE.md` mang `merge-managed-block`

**Given** `.gitignore` của repo phủ `AGENTS.md`, `CLAUDE.md`, `.claude/` và `.agents/` (như Chuẩn đích)
**When** chạy `uxui init --dry-run --json`
**Then** mỗi đích bị phủ có cảnh báo `TARGET_GITIGNORED`, kèm câu hệ quả "file này không đi theo git và không được chia sẻ qua clone"
**And** việc kiểm ignore đi qua `kernel.git` (`git check-ignore`), không tự phân tích `.gitignore`
**And** story thêm `TARGET_GITIGNORED` vào enum Reason code của `kernel` với loại `warning` (chỉ dẫn trong `warnings` của kế hoạch, không mang trạng thái hay exit code), và exit code của `init --dry-run` không đổi vì cảnh báo này

**Given** repo có `.mcp.json`, `.codex/config.toml`, `.claude/settings.local.json`, `.githooks/pre-commit`, `.gitignore`, `package.json`, `pnpm-lock.yaml`
**When** chạy `uxui init --apply`
**Then** hash SHA-256 của từng file trên trước và sau lệnh bằng nhau

**Given** repo đã có Unmanaged file `.claude/skills/uxui-verify/SKILL.md`
**When** chạy `uxui init --apply`
**Then** lệnh dừng trước khi ghi byte nào, exit 4, Reason code `UNMANAGED_COLLISION`, Envelope nêu đường dẫn Skill trùng
**And** với Skill khác tên (`bmad-ux`, `supabase`), lệnh không dừng và không đụng các file đó

**Covers:** FR-55 · **Spine:** AD-6, AD-8, AD-9, AD-16 · **Audit:** TR-08, TR-17, TR-18, TR-19, TR-20

### Story 5.7: Verify Read-Only with an External Config

As a người rà soát,
I want chạy verify trên một repo chưa cài với cấu hình đặt ngoài repo, và có sẵn đoạn hook mẫu,
So that tôi đánh giá được Framework mà không ghi gì vào repo, và tự gắn verify vào hệ hook của dự án khi muốn.

**Acceptance Criteria:**

**Given** một repo chưa có Lock và một file cấu hình đặt trong thư mục tạm ngoài repo
**When** chạy `uxui verify --project <repo> --config <file ngoài repo> --scope full --json`
**Then** verify chạy với mức tin cậy `cli-bundled` (AD-4), và Envelope ghi đường dẫn cấu hình đã dùng, `configSource: "external"` cùng mức tin cậy
**And** danh sách file và hash của mọi file trong repo trước và sau lệnh bằng nhau (NFR-3)

**Given** một repo có Lock và Runtime tin cậy, không có Issue nào khi chạy với `design.config.json` của chính nó (lượt đó trả `PASS`), và một bản sao đúng từng byte của file cấu hình đó đặt ngoài repo
**When** chạy `uxui verify --scope full --config <bản sao ngoài repo> --json`, rồi thêm `--release`
**Then** với dữ liệu hợp lệ cho release, lượt không bao giờ trả `PASS`: trạng thái `NO_NEW_ISSUES`, `reasonCode` `EXTERNAL_CONFIG`, exit 0, với `--release` exit 1; `conformanceGaps` có mục `{code: "EXTERNAL_CONFIG", count: 1, detail}` với `detail` là đường dẫn file cấu hình đã dùng (AD-5)
**And** `EXTERNAL_CONFIG` đã có trong enum Reason code của `kernel` từ Story 3.4a với `level: run`, trạng thái `NO_NEW_ISSUES`, đứng đầu thứ tự bảy mã khoảng miễn; review H-3 của R1 đã phát mã đó (`count` 1, không `detail`) cho mọi `--config` khác `<gốc project>/design.config.json`, story này thêm `detail`, `configSource` và các fixture còn lại, và test duyệt enum của Story 1.2a pass
**And** mọi `--config` khác file `design.config.json` ở gốc project đều sinh `EXTERNAL_CONFIG` (AD-9), so sau khi phân giải symlink cả hai đường dẫn: file nằm trong repo nhưng khác đường dẫn đó (ví dụ `configs/strict.json`, file chưa track hay file bị git bỏ qua) cũng sinh, kể cả khi repo chưa có Lock hay chưa có `design.config.json`; chỉ `--config` trỏ đúng tới `<gốc project>/design.config.json` (hoặc không có `--config`) là không sinh; có fixture cho file trong repo chưa track và cho file bị git bỏ qua; khoá tham số Check trong file truyền qua `--config` chịu cùng luật «chỉ chặt hơn mặc định» của Story 5.5

**Given** cấu hình ngoài repo khai `sourceRoots` tương đối, hoặc repo đã có `design.config.json` và người dùng truyền thêm `--config`
**When** verify chạy
**Then** đường dẫn được tính so với gốc project truyền qua `--project`, không so với thư mục chứa file cấu hình
**And** khi repo có `design.config.json`, chỉ file truyền qua `--config` được dùng, Envelope có cảnh báo nêu file trong repo đã bị bỏ qua, và lượt luôn mang khoảng miễn `EXTERNAL_CONFIG` vì file truyền vào khác file cấu hình ở gốc project

**Given** tài liệu consumer có đoạn hook mẫu gọi `uxui verify --scope staged`
**When** một test chép nguyên đoạn đó vào `.git/hooks/pre-commit` của một repo tạm, stage một file CSS có màu thô rồi commit
**Then** commit bị chặn với exit khác 0; stage file sạch thì commit thành công (lượt `staged` sạch là `NO_NEW_ISSUES` với `SCOPE_EXCLUDED` `partial-scope`, exit 0, Story 3.5)
**And** đoạn mẫu không gọi lệnh nào ngoài `uxui` và không giả định có CI

**Given** bản sao Chuẩn đích và cấu hình đặt ngoài bản sao
**When** chạy verify ở chế độ chỉ đọc
**Then** `git status --short` của bản sao trước và sau lệnh giống hệt nhau (kiểm bằng người duyệt)
**And** kết quả mong đợi không phải `PASS`: `conformanceGaps` có mục `EXTERNAL_CONFIG` (và mục `SCOPE_EXCLUDED` nếu cấu hình đo để File UI nào của bản sao ngoài phạm vi, như App scope khai `inScope: false` hay file ngoài mọi `sourceRoots`), và trạng thái là `FAIL`, `PARTIAL` (còn File UI chưa được kiểm) hoặc `NO_NEW_ISSUES`

**Covers:** FR-55 · **Spine:** AD-4, AD-5, AD-9, AD-13, AD-16 · **Audit:** TR-11

### Story 5.8: Report Unusable Adapters and Missing Hosts in Doctor

As a người dùng Consumer repo,
I want `doctor` báo khi Source adapter trong cấu hình không kiểm được file nào và khi Host đã cấu hình không có trên máy,
So that tôi không tin nhầm một cấu hình đang cho PASS rỗng.

**Acceptance Criteria:**

**Given** cấu hình có App scope khai Source adapter CSS nhưng `sourceRoots` chỉ chứa file `.tsx`
**When** chạy `uxui doctor --json`
**Then** Envelope có finding `ADAPTER_UNUSABLE` nêu App scope, Source adapter và số File UI không được kiểm
**And** trạng thái `doctor` là `ISSUES_FOUND`; đây là giá trị `status` của `doctor` đã có từ alpha.1 (`uxui_cli/lifecycle.py:1125`, cùng `HEALTHY`), không phải Reason code, nên không được thêm vào enum Reason code; test duyệt enum của Story 1.2a khẳng định `ISSUES_FOUND` và `HEALTHY` không có trong enum
**And** số File UI được tính bằng hàm thuần chọn File UI theo App scope của `config` (Story 5.1) cùng bảng Source adapter → đuôi; `context` không import `verify`, và test duyệt import của AD-1 pass
**And** story thêm `ADAPTER_UNUSABLE` và `HOST_NOT_AVAILABLE` vào enum Reason code của `kernel` với loại `warning` (chỉ dùng trong finding của `doctor`, không mang trạng thái verify hay exit code); `doctor` giữ trạng thái `ISSUES_FOUND` và exit code như alpha.1

**Given** cấu hình có Host `gemini` mà máy không có lệnh `gemini` trên PATH
**When** chạy `uxui doctor --json`
**Then** Envelope có finding `HOST_NOT_AVAILABLE` nêu tên Host

**Given** cấu hình hợp lệ, mọi Source adapter đều kiểm được ít nhất một file và mọi Host đều có trên máy
**When** chạy `uxui doctor --json`
**Then** không có finding `ADAPTER_UNUSABLE` hay `HOST_NOT_AVAILABLE`

**Given** test hồi quy cho nửa `doctor` của phát hiện `E2E-03`
**When** bộ test chạy
**Then** có test mang ID `E2E-03` trong tên, dựng lại fixture Next.js của audit, fail trên mã alpha.1 (commit `a1e18fb`) vì `doctor` trả `HEALTHY` không finding, và pass sau khi sửa
**And** test được ghi vào sổ hồi quy audit

**Given** `doctor` chạy trên bản sao Chuẩn đích với cấu hình đặt ngoài bản sao
**When** lệnh kết thúc
**Then** lệnh ghi 0 byte vào bản sao

**Given** hàm dịch vụ `doctor` của package `context` (đã có từ Story 4.1a)
**When** `uxui doctor --json` và tool `uxui_doctor` chạy trên cùng fixture
**Then** finding `ADAPTER_UNUSABLE` và `HOST_NOT_AVAILABLE` do chính hàm dịch vụ đó trả, và hai Envelope có cùng danh sách finding
**And** `cli` không ghép finding; test duyệt import của AD-1 pass

**Covers:** FR-24 · **Spine:** AD-1, AD-5, AD-9, AD-17, AD-19 · **Audit:** E2E-03

## Epic 6: Verify React, TypeScript and Tailwind Code

Người dùng chạy verify trên mã JSX/TSX và Tailwind v3/v4 và nhận Issue theo từng file. File chưa hỗ trợ được báo riêng, không làm dừng lượt kiểm. Token của Framework xuất được sang Tailwind và TypeScript. Story 6.1 chuyển adapter hiện có sang facts và phải đi trước mọi story khác. Story 6.2 nhận đồ thị import có sẵn để test hàm chọn. Story 6.3 cung cấp parser cho đồ thị và test tích hợp trước 6.4, 6.5 và 6.7. Story 6.7 (đọc cấu hình Tailwind) đi trước khi đo ở 6.10b. Story 6.9b (quét giá trị thô trên mọi file mã) đi sau 6.9, vì dùng danh sách giá trị cấu trúc của 6.9 và hàm nhận file token của 6.8, và trước 6.10a, 6.10b. Mọi phép đo trên Chuẩn đích làm trên bản sao; không story nào ghi hay commit vào Chuẩn đích.

### Story 6.1: Emit Facts From Existing CSS and HTML Adapters

As a người bảo trì Framework,
I want Source adapter CSS và HTML hiện có trả facts theo schema chung, còn Check tiêu thụ facts,
So that adapter JSX/TSX ở các story sau chỉ cần phát facts, và mọi Check dùng chung cho mọi loại file.

**Acceptance Criteria:**

**Given** package `verify` chưa có schema facts
**When** story hoàn tất
**Then** `verify` có schema facts có phiên bản với năm loại `declaration`, `class_token`, `element`, `at_rule`, `custom_property`; mỗi fact mang `file`, `line`, `column` và `snippet`
**And** `class_token` mang chuỗi gốc, khai báo đã giải nghĩa với trường `alpha` (số 0–1, có khi class có hệ số độ mờ) và `elementId` (số thứ tự phần tử chứa class trong file); Source adapter HTML gán cùng `elementId` cho mọi class của một thẻ, và test schema khẳng định hai class trên cùng thẻ có cùng `elementId`, hai thẻ khác nhau có `elementId` khác nhau
**And** Source adapter CSS (`tinycss2`) và HTML là hàm thuần nhận nội dung một file và trả danh sách facts; không hàm nào đọc đĩa

**Given** các Check hiện có (màu thô, độ dài thô, accessibility HTML)
**When** chúng được chuyển sang nhận facts
**Then** mỗi Check khai trong chính module của nó: ID kebab-case, danh sách Rule ID (`FND-001`, `A11Y-005`), loại facts cần dùng
**And** khai báo này thay bảng khai Rule ID tạm trong `verify` của Story 3.6, và `rulesNotStaticallyChecked` trên hai Reference consumer không đổi
**And** Check chạy theo đúng khai báo đó (việc sinh metadata Rule và gỡ ánh xạ khai tay trong `governance/rule-metadata.json` thuộc Story 12.1, không thuộc story này)

**Given** dữ liệu Runtime đã mở thiếu một Rule ID mà một Check khai
**When** verify chạy
**Then** Check đó ghi `NOT_RUN` với Reason code `RULE_NOT_IN_RUNTIME`, các Check khác vẫn chạy
**And** lượt kiểm không trả `PASS`: còn File UI được kiểm thì trạng thái gộp là `PARTIAL` (exit 0; `--release` exit 3), `reasonCode` là `RULE_NOT_IN_RUNTIME` khi không mã nào khác dẫn tới trạng thái `PARTIAL`
**And** `RULE_NOT_IN_RUNTIME` đã có trong enum Reason code của `kernel` từ Story 3.4a (`level: check`, trạng thái `NOT_RUN` ở cấp Check, không mang exit code); story này là nơi đầu tiên phát mã đó và không đăng ký lại, và test duyệt enum của Story 1.2a pass

**Given** bộ test hiện có, Bộ hồi quy âm và hai Reference consumer
**When** chạy lại sau khi chuyển đổi
**Then** mọi test và mọi case của Bộ hồi quy âm vẫn pass
**And** danh sách Issue (`ruleId`, `file`, `line`, `column`, `message`) của verify trên hai Reference consumer giống hệt trước khi chuyển; hành vi quan sát được không đổi

**Given** một bộ mẫu CSS và HTML cố định
**When** chạy golden test của từng Source adapter
**Then** facts xuất ra khớp file golden được track; đổi adapter làm đổi facts thì golden test fail

**Covers:** FR-21, FR-22 · **Spine:** AD-10, AD-11, AD-1, AD-22, AD-5

### Story 6.2: Assign Source Adapters per File and Report Unsupported

As a người dùng Consumer repo,
I want mỗi File UI được giao cho Source adapter theo đuôi, còn file chưa hỗ trợ được liệt kê riêng,
So that một file `.vue` hay `.tsx` không làm cả lượt kiểm thành `NOT_RUN`, và project chỉ có CSS vẫn được kiểm.

**Acceptance Criteria:**

**Given** project có một file `.vue` và một file `.css` chứa `color: #ff0000`
**When** chạy `uxui verify --scope full --json`
**Then** trạng thái là `FAIL` với Issue của file CSS, và Envelope có danh sách `unsupportedFiles` chứa file `.vue`
**And** Envelope nêu số file đã kiểm theo từng Source adapter

**Given** project chỉ có file CSS, không có file HTML
**When** chạy `uxui verify --scope full --json`
**Then** file CSS được kiểm và Issue được liệt kê; luật «phải có cả CSS và HTML» mà R1 còn giữ cho `--scope full` bị gỡ khỏi engine
**And** hành vi R1 «file không có Source adapter làm cả lượt `NOT_RUN`» cũng bị gỡ: file đó chỉ nhận trạng thái file `UNSUPPORTED`; test của Epic 3 đang khẳng định hai hành vi này được sửa theo hành vi mới trong chính story này

**Given** project có 100 File UI, trong đó đúng 1 file `UNSUPPORTED`, không Issue nào
**When** chạy verify, rồi chạy lại với `--release`
**Then** trạng thái là `PARTIAL` (exit 0; với `--release` exit 3), `reasonCode` `UNSUPPORTED_SOURCE_FILE`, và `unsupportedFiles` liệt kê file đó: còn ít nhất một File UI `UNSUPPORTED` thì lượt cao nhất là `PARTIAL`, không có ngưỡng tỷ lệ nào cho qua (AD-5, FR-21)
**And** mã của file `UNSUPPORTED` là `UNSUPPORTED_SOURCE_FILE` (`level: file`, trạng thái file `UNSUPPORTED`, không mang exit code), đã có trong enum từ Story 3.4a; story không thêm mã mới, gỡ tham số nội bộ `legacyUnsupportedBlocksRun` của hàm gộp trong engine (Story 3.4b) cùng nhánh giữ luật alpha.1 «có file `UNSUPPORTED` thì cả lượt `NOT_RUN`», changelog ghi đổi hành vi này, và test duyệt enum của Story 1.2a pass
**And** schema của `config` không có khoá ngưỡng tỷ lệ: cấu hình khai `verify.unsupportedRatioMax` (hay bất kỳ khoá lạ nào dưới `verify`) cho trạng thái `ERROR`, exit 2, Reason code `CONFIG_INVALID`; bỏ `jsx` khỏi `scopes[i].adapters` làm các file `.tsx` của App scope đó thành `UNSUPPORTED` và lượt là `PARTIAL`, không phải `PASS`

**Given** định nghĩa File UI ở PRD §3 và hàm thuần chọn File UI theo App scope của `config` (Story 5.1)
**When** engine chọn file
**Then** File UI khớp glob do repo thêm, dưới `generatedRoots` hay ngoài `sourceRoots` không được giao cho adapter riêng của app nhưng vẫn thuộc mẫu số toàn project (FR-22). File `.ts`/`.js` không thuộc mẫu số; engine lấy danh sách file của TOÀN gốc project qua `kernel.git` (bước có từ Story 5.4: file đã track luôn được tính dù khớp `.gitignore`, file chưa track chỉ bị bỏ khi khớp `.gitignore` được track; không có git thì dùng cùng hàm liệt kê của `config` với Story 6.9b: mọi file dưới gốc project trừ thư mục build mặc định của Story 5.2) rồi giao cho hàm chọn File UI của `config`; story này thêm: file trong git submodule đã có trong cây làm việc được liệt kê (gọi git với `--recurse-submodules`) và kiểm như file của project, còn submodule chưa khởi tạo hay repo git lồng chưa track được đếm vào `uncoveredUiFileCount` mỗi thư mục một mục với nguồn `submodule`; có fixture cho cả hai ca, ca sau không cho `PASS`
**And** Envelope nêu, cho từng App scope trong `appScopes` và tổng ở cấp gốc, số file bị loại bởi `excludeGlobs`/`generatedRoots` (`excludedFileCount`), cùng danh sách `outOfScopeAppScopes` và `uncoveredUiFileCount`: số file có đuôi File UI của project không được kiểm vì khai báo của repo (nằm ngoài mọi `sourceRoots` của App scope trong phạm vi, thuộc App scope `inScope: false`, khớp glob do repo thêm vào `excludeGlobs`, hoặc nằm dưới `generatedRoots`), không tính thư mục Runtime `vendor/rulebook/` khi project có Lock tin cậy (đã kiểm qua mô hình tin cậy; chưa có Lock thì File UI dưới đó được đếm với nguồn `runtime-dir-without-lock`, có fixture repo chưa Lock đặt `vendor/rulebook/x.css` có màu thô cho `SCOPE_EXCLUDED`, không `PASS`), file bị git bỏ qua và file khớp glob test/story mặc định của Framework; trên fixture không có Issue thô, một `excludeGlobs` phủ mọi file vẫn cho lượt kiểm không File UI nào (`NOT_RUN`, `NO_SUPPORTED_FILES`), không cho `PASS`
**And** ở mọi lượt, kể cả lượt `--app-scope`, `uncoveredUiFileCount` ≥ 1 sinh mục `{code: "SCOPE_EXCLUDED", count, detail}` trong `conformanceGaps` với `count` = `uncoveredUiFileCount` và `detail` theo đúng định nghĩa `count` (hợp của mọi nguồn) và định dạng của Story 5.4 (mã nguồn đã gặp sắp tăng dần, nối bằng dấu phẩy không khoảng trắng; story này thêm fixture cho `exclude-glob`, `generated-root`, `outside-source-roots`, `runtime-dir-without-lock`, `submodule`; từ 6.9b, tách fixture sạch để đo khoảng miễn khỏi fixture có literal thô cho `FAIL` kèm cùng khoảng miễn); không có Issue thì lượt là `NO_NEW_ISSUES`, `reasonCode` `SCOPE_EXCLUDED`, exit 0, với `--release` exit 1, không bao giờ `PASS`; có fixture cho từng nguồn, trong đó fixture thu hẹp `sourceRoots` từ `["src"]` xuống `["src/clean"]` trong khi `src/dirty/a.css` có màu thô cho `SCOPE_EXCLUDED` `count` 1, không cho `PASS`; glob mặc định của Framework không sinh khoảng miễn nhưng vẫn được đếm trong `excludedFileCount`; file khớp glob mặc định mà một file ngoài các glob đó import tĩnh, kể cả bắc cầu qua file khác trong glob (`import`, `export … from`, `import()` và `require()` với chuỗi tĩnh, alias `paths`/`baseUrl` của `tsconfig` phân giải tĩnh, 6.2 test phép chọn bằng đồ thị import đầu vào đã biết, 6.3 nối parser và chạy các fixture tích hợp sau đây; fixture barrel `__tests__/index.ts` tái xuất `__tests__/Page.tsx`, fixture alias `@/__tests__/Page` và fixture `require` mỗi cái cho `FAIL`; cũng ở 6.3: fixture đổi tên `Page.tsx` có màu thô thành `Page.stories.tsx` (hay dời vào `__tests__/`) rồi import từ `App.tsx` cho `FAIL`, không `PASS`) là File UI và được chọn để kiểm; ở 6.2 test chỉ khẳng định, với đồ thị import cho sẵn, file đích được chọn là File UI; lượt `--app-scope X` chỉ nhận kết quả riêng của X và kết quả chung theo AD-13 nhưng có `uncoveredUiFileCount` và `SCOPE_EXCLUDED` bằng đúng của lượt toàn repo trên cùng cây (test so hai số trên mọi fixture của nhóm này), nên trên bản fixture không còn literal thô ngoài phạm vi, thu hẹp `scopes[web].sourceRoots` xuống `["src/clean"]` rồi chạy `uxui verify --app-scope web` cho `NO_NEW_ISSUES`, không `PASS`; fixture `--scope changed` trên cùng cây, chỉ đổi một file sạch dưới `src/clean`, cũng cho `NO_NEW_ISSUES` với `SCOPE_EXCLUDED`; `SCOPE_EXCLUDED` có trong enum từ Story 3.4a và trường `uncoveredUiFileCount` có từ Story 5.4, story này thêm fixture cho từng nguồn (AD-5, AD-9, AD-13)
**And** bảng Source adapter → đuôi trong module mặc định của `config` khai `.htm` cho Source adapter HTML và `.cjs` cùng nhóm với `.js`, `.mjs`; danh sách đuôi File UI của Framework (PRD §3: `.tsx`, `.jsx`, `.css`, `.html`, `.htm`, `.vue`, `.svelte`, `.astro`, `.mdx`, `.scss`, `.sass`, `.less`, `.pcss`, `.postcss`, `.styl`, `.stylus`) nằm trong cùng module mặc định (đã có từ review H-3 của R1: `UI_FILE_SUFFIXES`, đuôi chưa có Source adapter như `.htm`, `.astro`, `.mdx` là `UNSUPPORTED`; story này thêm `.htm` vào Source adapter HTML), so khớp không phân biệt hoa thường, và không khoá cấu hình nào bớt được; File UI có đuôi chưa có Source adapter là `UNSUPPORTED`, không bị bỏ qua lặng lẽ, nên `.styl` vẫn là `UNSUPPORTED` như alpha.1 (Story 3.4a) và lượt cao nhất là `PARTIAL`; `.svg` độc lập là asset, không phải File UI và không bị quét (Story 6.9b): Envelope đếm chúng trong `svgAssetCount`, fixture có `src/icon.svg` chứa `fill="#f00"` cạnh file CSS sạch cho `PASS` với `svgAssetCount` = 1, còn SVG viết trong JSX hay HTML vẫn được kiểm như phần tử khác; một test đọc danh sách đuôi từ module mặc định (không chép tay) và khẳng định mỗi đuôi, viết thường lẫn viết hoa (`Button.TSX`), hoặc có trong bảng adapter, hoặc cho file `UNSUPPORTED`, và fixture có một file `.astro` và một file `.mdx` cạnh file CSS sạch cho `PARTIAL`, không `PASS`
**And** story kiểm các test chạy verify trên consumer thật (`test_l01_l03_fresh_init_dry_run_and_idempotent`, `test_l15_l16_v3_migration_unicode_and_no_ui`, `test_mcp_stdio_end_to_end_and_security` của `tests/test_v4_suite.py`), hai Reference consumer và Bộ hồi quy âm: các fixture này chỉ có File UI dưới `src` và `vendor/rulebook/` (có Lock tin cậy) nên giữ kết quả; test của Story 3.5 có file đổi ngoài `sourceRoots` và fixture của Story 5.4 cũng được rà; test nào đổi kết quả vì `SCOPE_EXCLUDED` (ví dụ ca `empty` của `V-18` đặt `sourceRoots` là `empty`: vẫn `NOT_RUN` `NO_SUPPORTED_FILES` vì `NOT_RUN` thắng `NO_NEW_ISSUES`) được sửa trong chính story này (AD-25)
**And** engine là nơi duy nhất áp phép chọn file trong lượt verify, gán App scope và tính trạng thái gộp; Source adapter và Check không làm việc này; định nghĩa phép chọn nằm trong `config` (AD-9, AD-10)

**Given** test hồi quy cho `E2E-01` và `E2E-02`
**When** bộ test chạy
**Then** có test mang ID `E2E-01` (project có `.tsx` hoặc `.vue` cạnh file CSS lỗi không còn trả `NOT_RUN`) và test mang ID `E2E-02` (project chỉ có CSS không còn FAIL vì thiếu HTML)
**And** cả hai fail trên mã alpha.1 (commit `a1e18fb`), pass sau khi sửa, và được ghi vào sổ hồi quy audit

**Given** case `V-18` của Bộ hồi quy âm (`tools/mutation_tests.py`, hàm `missing_scan`) đang khẳng định ca `unsupported` (thêm `src/test.ts` vào Reference consumer `enterprise`) phải dừng lượt với lỗi «Unsupported source adapter»
**When** story sửa case đó trong chính story này (AD-25)
**Then** ca `unsupported` thêm `src/test.vue` và khẳng định lượt không `NOT_RUN`: exit 0, trạng thái `PARTIAL` (còn một File UI `UNSUPPORTED`), `reasonCode` `UNSUPPORTED_SOURCE_FILE`, `unsupportedFiles` chứa `src/test.vue`, file CSS vẫn được kiểm; thêm `src/test.ts` không đổi mẫu số File UI và không vào `unsupportedFiles`
**And** ca `empty` vẫn khẳng định lượt không có File UI nào được kiểm không trả `PASS` (trạng thái `NOT_RUN`, Reason code `NO_SUPPORTED_FILES`, exit 3), và ca `adapter` (`adapters: []`) giữ kỳ vọng của Story 3.4a (`ERROR`, Reason code `CONFIG_INVALID`, exit 2); cả hai so theo Reason code thay vì câu chữ lỗi; `tools/run_suite.py` vẫn xanh

**Covers:** FR-21 · **Spine:** AD-5, AD-9, AD-10, AD-19, AD-25 · **Audit:** E2E-01, E2E-02

### Story 6.3: Parse JSX and TSX Files Into Facts

As a người dùng Consumer repo,
I want verify đọc được file `.tsx`, `.jsx`, `.js` và trích giá trị thô trong `style={{…}}` cùng chuỗi `className` tĩnh,
So that màu và kích thước viết tay trong component React được phát hiện như trong CSS.

**Acceptance Criteria:**

**Given** `tree-sitter` 0.27.0 và `tree-sitter-typescript` 0.23.2 là dependency bắt buộc của Bản cài CLI
**When** Source adapter JSX/TSX chọn grammar
**Then** `.ts`, `.mts`, `.cts` dùng grammar `typescript`; `.tsx`, `.jsx`, `.js`, `.mjs`, `.cjs` dùng grammar `tsx`
**And** fixture `.ts` có cast góc nhọn `const y = <string>v;` được phân tích không có nút lỗi
**And** engine dựng đồ thị import tĩnh từ parser rồi chạy lại các ca tích hợp `Page.stories.tsx`, barrel, alias và `require` của 6.2. File đích có màu thô phải cho `FAIL` qua adapter JSX, không cần đợi sweep. Khi không nạp được parser, giữ file nghi ngờ thuộc đồ thị trong tập chưa kiểm thay vì suy ra không có import.

**Given** file `.tsx` có `<div style={{ color: '#123456', padding: 13 }} className="p-4 text-[11px]">`
**When** Source adapter chạy
**Then** facts gồm `declaration` cho `color: #123456`, `declaration` cho `padding: 13px` (số trần trong `style` hiểu là px), `class_token` cho `p-4` và `text-[11px]`, cùng `element` cho thẻ `div` kèm tên thuộc tính
**And** Check màu thô và độ dài thô của story 6.1 sinh Issue với `file`, `line`, `ruleId` `FND-001` và `checkId`, mà không cần sửa Check

**Given** file `.tsx` có cú pháp mà grammar không hỗ trợ (ví dụ `export type * from './x'`) ở một dòng
**When** Source adapter chạy
**Then** facts vẫn được trích từ phần cây lành, nhưng file chỉ được kiểm một phần: file mang mã cấp `file` `PARSE_ERROR_RECOVERED` với trạng thái file `PARTIAL`, được đếm trong `partiallyCheckedFiles` của Envelope, và lượt cao nhất là `PARTIAL` (exit 0; `--release` exit 3), không bao giờ `PASS` (AD-11)
**And** fixture «lỗi cú pháp + màu thô trong vùng lỗi» (màu `#123456` nằm trong nút lỗi, phần lành sạch) cho trạng thái `PARTIAL` với `PARSE_ERROR_RECOVERED` trong `reasonCodes`, không phải `PASS`; story này là nơi đầu tiên phát `PARSE_ERROR_RECOVERED` nên thêm mã vào enum Reason code của `kernel` với `level: file`, trạng thái file `PARTIAL`, không mang exit code, và test duyệt enum của Story 1.2a pass

**Given** Reference consumer có `src/app.js` và một fixture `.mjs` có lỗi cú pháp thật (ngoặc không đóng), trong khi từ Story 3.1 Envelope mang cảnh báo `JS_SYNTAX_NOT_CHECKED` kèm số file `.js`/`.mjs`
**When** chạy `uxui verify --json` sau story này
**Then** file `.mjs` lỗi mang `PARSE_ERROR_RECOVERED` (cấp `file`, trạng thái file `PARTIAL`), không có Issue cú pháp, và lượt là `PARTIAL` thay vì trạng thái của R1; Reference consumer gốc (không có file lỗi) giữ trạng thái cũ; không Envelope nào còn cảnh báo `JS_SYNTAX_NOT_CHECKED` (AD-2, AD-11)
**And** mã `JS_SYNTAX_NOT_CHECKED` vẫn nằm trong enum (mã đã phát hành không bị xoá); test của Story 3.1 (khẳng định cảnh báo này và trạng thái của bản sao có `src/broken.js`) được sửa trong chính story này theo hành vi mới; changelog ghi việc ngừng phát mã đó và việc file có lỗi cú pháp làm lượt `PARTIAL`

**Given** môi trường không nạp được module parser (mô phỏng bằng chặn import trong test)
**When** chạy verify trên project có file `.tsx` và `.css`
**Then** các file `.tsx` nhận trạng thái file `NOT_RUN` với Reason code `ADAPTER_DEPENDENCY_MISSING`, file CSS vẫn được kiểm, và trạng thái gộp theo luật của PRD §3 (CSS sạch: `PARTIAL`, exit 0, với `--release` exit 3; không bao giờ `PASS`)
**And** story thêm `ADAPTER_DEPENDENCY_MISSING` vào enum Reason code của `kernel` với `level: file` (không mang exit code; exit code của lượt suy từ trạng thái gộp, AD-5), và test duyệt enum của Story 1.2a pass

**Given** chuỗi class ghép động (template literal có biểu thức, biến `className={cls}`, nối chuỗi với biến, spread props trên phần tử JSX) cạnh một file `.tsx` chỉ có chuỗi class tĩnh, cùng mỗi fixture riêng cho style và class ngoài `className`: `style={box}` với `const box = { color: '#ff0000' }`, `style={{ color: theme.danger }}`, `styled.div` có template `color: ${p => p.c};`, `css` template chỉ có `color: #ff0000;`, `<path fill={c} />`, `<path fill="#f00" stroke="#0f0" />`, `<Icon iconClassName="bg-[#123456]" />`, `<div class="p-4 text-[11px]">`
**When** Source adapter chạy
**Then** chỉ phần chuỗi tĩnh được trích thành `class_token`; phần động không sinh fact, nhưng mỗi biểu thức class không phân tích tĩnh được được đếm trong `unanalyzedClassExpressions` của file đó; file có `unanalyzedClassExpressions` ≥ 1 chỉ được kiểm một phần, mang mã cấp `file` `CLASS_EXPRESSION_UNANALYZED` với trạng thái file `PARTIAL`, được đếm trong `partiallyCheckedFiles`, và lượt cao nhất là `PARTIAL`, không bao giờ `PASS` (AD-11); file chỉ có chuỗi tĩnh có `unanalyzedClassExpressions` = 0
**And** mọi cấu trúc mang giá trị thiết kế không phân tích tĩnh được cũng được đếm trong `unanalyzedClassExpressions` (tên trường và mã giữ nguyên, phủ cả class lẫn style, AD-11): `style={box}`, object style có spread hay giá trị không literal (`theme.danger`), template styled-components hay emotion có biểu thức, `fill`/`stroke`/`color` không literal (`fill={c}`), và prop dạng class khác `className`/`class` mà adapter không đọc (`iconClassName`, `classNames={{…}}`); file đó mang `CLASS_EXPRESSION_UNANALYZED` và lượt cao nhất là `PARTIAL`; giá trị literal (`css` template không biểu thức, `fill="#f00"`, `stroke="#0f0"`) thành fact `declaration` và sinh `FND-001` như CSS; prop `class` được đọc như `className`, nên `p-4`, `text-[11px]` thành `class_token`; không fixture nào của nhóm này cho `PASS`
**And** file `.js` (cả `.mjs`, `.cjs`) chứa JSX theo cùng luật: fixture `src/legacy/Widget.js` có `<div className={cls} style={box}>` cạnh file CSS sạch cho `unanalyzedClassExpressions` = 2 cho file đó, file mang `CLASS_EXPRESSION_UNANALYZED`, được đếm trong `partiallyCheckedFiles`, và lượt là `PARTIAL`, không `PASS`; file `.js` không tính vào mẫu số File UI nhưng vẫn được quét, và `<div style={{ color: '#ff0000' }}>` trong file `.js` sinh `FND-001`
**And** story thêm `CLASS_EXPRESSION_UNANALYZED` vào enum Reason code của `kernel` với `level: file`, trạng thái file `PARTIAL`, không mang exit code, và test duyệt enum của Story 1.2a pass; golden test facts của Source adapter JSX/TSX pass trên bộ mẫu cố định
**And** prop dạng class được nhận theo mẫu tên do Framework giữ trong module mặc định của `config` (`className`, `class`, `classNames`, hay tên kết thúc bằng `ClassName`), có golden test cho từng dạng; giá trị literal ở prop khác (`sx`, system props như `bg`, `p`, prop `css`, `stopColor`) và `<style>` trong JSX không thuộc adapter này mà do Check `raw-literal-sweep` của Story 6.9b bắt (AD-11)

**Covers:** FR-22 · **Spine:** AD-2, AD-5, AD-10, AD-11 · **Audit:** E2E-01, TR-04

### Story 6.4: Resolve Tailwind Classes in Class Merge Calls

As a agent lập trình,
I want verify hiểu class Tailwind giá trị tuỳ ý trong `className`, `cn()`, `cva()` và trong file `.ts` khai biến thể,
So that `bg-[#123456]` hay `text-[11px]` bị bắt ở mọi nơi viết class, không chỉ trong `className`.

**Acceptance Criteria:**

**Given** file `.tsx` có `className={cn('p-4', isOn && 'bg-[#123456]', { 'text-[11px]': big })}` và `cva('rounded-[18px]', { variants: { size: { sm: 'h-[13px]' } } })`
**When** Source adapter chạy với cấu hình mặc định
**Then** facts `class_token` được trích cho `bg-[#123456]`, `text-[11px]`, `rounded-[18px]`, `h-[13px]`, mỗi fact kèm khai báo đã giải nghĩa (`background-color: #123456`, `font-size: 11px`, `border-radius: 18px`, `height: 13px`)
**And** Check màu thô và độ dài thô sinh Issue cho từng class

**Given** cấu hình `adapterOptions.jsx.classMergeFunctions` khai thêm `clsx` và `tw`, còn `adapters` vẫn là mảng tên Source adapter của Story 5.1
**When** Source adapter chạy trên file dùng `clsx('bg-[#fff]')` và `tw('w-[7px]')`
**Then** hai class được trích; tên hàm gộp class không nằm cứng trong mã (mặc định đặt ở module mặc định của `config` dưới `adapterOptions.jsx.classMergeFunctions`: `cn`, `cva`, `clsx`, `twMerge`)
**And** tập hàm hiệu lực là hợp của mặc định với danh sách khai (schema khai hướng `superset`, Story 5.5), không thay thế được mặc định: cấu hình `classMergeFunctions: []` hoặc `["tw"]` vẫn trích `bg-[#123456]` trong `cn()` và `cva()` của fixture nhóm đầu; giá trị không phải mảng chuỗi tên hàm hợp lệ cho trạng thái `ERROR`, exit 2, Reason code `CONFIG_INVALID`

**Given** file `button.variants.ts` có `cva('bg-[#123456]')`
**When** chạy verify trên App scope chứa file đó
**Then** Issue được báo cho file `.ts`
**And** file `.ts` không được tính vào mẫu số File UI, và Envelope đếm riêng số file `.ts` đã quét chuỗi class
**And** đối số của `cn()`, `cva()` hay hàm gộp class khác không phải chuỗi tĩnh, điều kiện với nhánh chuỗi tĩnh, hay object có khoá chuỗi tĩnh (ví dụ biến `base`, lời gọi `getVariant()`, `...rest`) được đếm trong `unanalyzedClassExpressions` của file như Story 6.3, kể cả trong file `.ts` đã quét; file đó mang `CLASS_EXPRESSION_UNANALYZED` và lượt cao nhất là `PARTIAL`; `cn('p-4', isOn && 'bg-[#123456]', { 'text-[11px]': big })` của nhóm đầu không có biểu thức nào bị đếm

**Given** class có hệ số độ mờ (`text-[#333333]/50`, và màu theme `text-foreground/50`, `bg-primary/10`) hoặc biến thể (`hover:bg-[#fff]`, `md:w-[13px]`)
**When** Source adapter giải nghĩa
**Then** fact giữ chuỗi gốc, khai báo đã giải nghĩa, biến thể và trường `alpha` (`0.5`, `0.5`, `0.1`) làm trường riêng; với màu theme, `alpha` được tách ngay cả khi tên màu (`foreground`, `primary`) chưa được giải nghĩa sang giá trị
**And** mọi `class_token` trích từ `className` và từ lời gọi gộp class nằm trong thuộc tính của cùng một phần tử JSX mang cùng `elementId` của phần tử đó; class trong file `.ts` (ngoài phần tử JSX) không mang `elementId`

**Given** class tuỳ ý không phải màu hay kích thước (`grid-cols-[1fr_2fr]`, `content-['']`)
**When** Check chạy
**Then** không có Issue màu thô hay độ dài thô cho các class đó

**Covers:** FR-22 · **Spine:** AD-9, AD-10, AD-11 · **Audit:** TR-04, TR-05

### Story 6.5: Check Static Accessibility on JSX Elements

As a agent lập trình,
I want verify bắt `<img>` thiếu `alt` và handler click trên phần tử không tương tác trong JSX,
So that hai lỗi accessibility phổ biến nhất trong component React bị chặn trước khi review.

**Acceptance Criteria:**

**Given** file `.tsx` có `<img src={a} />` và `<img src={b} alt="" />`
**When** chạy verify
**Then** có đúng một Issue `ruleId` `A11Y-005` cho thẻ thứ nhất, với `file`, `line`, `column`, `checkId`; `alt=""` không bị báo

**Given** file `.tsx` có `<div onClick={f}>`, `<span onClick={f} role="button" tabIndex={0} onKeyDown={g}>` và `<button onClick={f}>`
**When** chạy verify
**Then** chỉ thẻ `div` có Issue handler click trên phần tử không tương tác

**Given** thẻ có spread props (`<img {...props} />`, `<div {...props} onClick={f}>`) hoặc component viết hoa (`<Image />`)
**When** Check chạy
**Then** không có Issue cho các thẻ đó, vì giá trị chỉ biết lúc chạy nằm ngoài phạm vi
**And** thẻ có spread props không bị bỏ qua lặng lẽ: spread đã được đếm trong `unanalyzedClassExpressions` của file từ Story 6.3, nên file mang `CLASS_EXPRESSION_UNANALYZED` và lượt cao nhất là `PARTIAL`, test khẳng định fixture `<img {...props} />` cho `PARTIAL`, không `PASS`; component viết hoa không bị đếm vì phần tử gốc của nó được kiểm ở file định nghĩa component

**Given** hai Check mới
**When** khai trong module của chúng
**Then** mỗi Check khai Rule ID và loại facts `element`, và chạy trên facts của cả Source adapter HTML lẫn JSX/TSX mà không đọc file

**Covers:** FR-22 · **Spine:** AD-5, AD-10, AD-11 · **Audit:** E2E-01

### Story 6.6: Accept Modern CSS At-Rules and Check Media Queries

As a người dùng Consumer repo,
I want verify chấp nhận cú pháp CSS của Tailwind v4 và CSS hiện đại, và kiểm giá trị trong media query,
So that file `@theme` không bị báo lỗi cú pháp, còn breakpoint viết tay lệch token bị bắt.

**Acceptance Criteria:**

**Given** file CSS có `@import "tailwindcss";`, `@theme { --color-primary: oklch(0.6 0.2 250); }`, `@utility tab-4 { tab-size: 4; }`, `@apply p-4;`, `@property --x { syntax: '<length>'; inherits: false; initial-value: 0px; }` và `@scope (.card) { … }`
**When** chạy verify
**Then** không có Issue cú pháp nào; mỗi at-rule thành fact `at_rule`, và biến trong `@theme` thành fact `custom_property`

**Given** token breakpoint của Framework lưu bằng `px` trong `tokens/primitive.json` (`primitive.breakpoint.640`, `768`, `1024`, `1280`, `1440`), và file CSS có `@media (max-width: 47.99rem)`
**When** chạy verify
**Then** giá trị `rem` và `em` trong điều kiện media query được quy đổi sang `px` theo cỡ chữ khởi tạo 16px mà CSS Media Queries dùng cho `rem`/`em` (hằng có chú thích nguồn trong mã, không phải ngưỡng cấu hình), rồi so với tập breakpoint token
**And** có Issue `FND-001` cho giá trị `47.99rem` (767,84px, không trùng token nào) trong điều kiện media query, kèm dòng và cột

**Given** file CSS có `@media (min-width: 48rem)`, `@media (min-width: 768px)` hoặc `@media (width < 48rem)`, cả ba trùng đúng `primitive.breakpoint.768`
**When** chạy verify
**Then** không có Issue cho các điều kiện đó; cú pháp khoảng của Media Queries Level 4 được đọc như dạng `min-`/`max-`

**Given** hai Reference consumer đang chứa `@media (max-width: 47.99rem)` (`consumers/enterprise/src/app.css`, `consumers/marketing/src/app.css`)
**When** story thêm Check media query
**Then** chính story này sửa hai điều kiện đó thành `@media (width < 48rem)` (cùng kết quả bố cục ở các bề rộng 320, 390, 768, 1280, 1440 mà `tools/browser_smoke.py` đo)
**And** verify trên hai Reference consumer vẫn trả `PASS`, Bộ hồi quy âm và bộ smoke trình duyệt vẫn xanh

**Given** file CSS hỏng thật (ngoặc không đóng)
**When** chạy verify
**Then** Bộ hồi quy âm vẫn từ chối case đó như trước story

**Covers:** FR-23 · **Spine:** AD-10, AD-11, AD-25 · **Audit:** CT-10, TR-05

### Story 6.7: Read Tailwind Configuration Statically

As a người dùng Consumer repo,
I want verify đọc tĩnh `tailwind.config.*` kể cả `presets` và màu dạng `hsl(var(--x) / <alpha-value>)`,
So that class theo theme của repo (`bg-primary`, `text-chart-1`) được hiểu là dùng token, mà không chạy mã của repo.

**Acceptance Criteria:**

**Given** fixture có `tailwind.config.ts` với `presets: [sharedPreset]` import từ `../../packages/ui/tailwind.preset.js`, preset đó khai `colors.primary: 'hsl(var(--primary) / <alpha-value>)'`, và config app thêm `colors.chart.1: 'hsl(var(--chart-1) / <alpha-value>)'`
**When** engine đọc cấu hình bằng grammar theo đuôi file (`.ts` dùng `typescript`, `.js` dùng `tsx`)
**Then** bảng theme đã đọc có `primary` và `chart-1` trỏ tới `var(--primary)` và `var(--chart-1)`; giá trị app ghi đè giá trị preset
**And** `class_token` `bg-primary` và `text-chart-1` mang khai báo đã giải nghĩa dùng `var()`; `bg-primary/10` mang khai báo dùng `var(--primary)` kèm `alpha` `0.1` và giữ `elementId` của Story 6.4
**And** test của story này chỉ khẳng định không có Issue của Check màu thô (lọc theo `checkId`) cho các class theo theme, không khẳng định Envelope rỗng Issue

**Given** fixture monorepo có `pnpm-workspace.yaml` và app khai `presets: [sharedPreset]` với `import sharedPreset from '@repo/ui/tailwind.preset'`, trong đó `@repo/ui` là trường `name` trong `package.json` của workspace `packages/ui`
**When** engine đọc cấu hình
**Then** preset được phân giải tĩnh qua hàm thuần liệt kê workspace của `config` (Story 5.2) tới `packages/ui/tailwind.preset.js` (thử các đuôi `.js`, `.cjs`, `.mjs`, `.ts`), không đọc `node_modules` và không chạy mã
**And** `verify` không import `context`; test duyệt import của AD-1 pass mà không thêm mục nào vào danh sách cạnh tạm
**And** specifier không khớp workspace nào được liệt kê trong `tailwindUnresolved` với lý do, không đoán

**Given** preset dựng bằng hàm (`colors: makeColors()`), hoặc spread một biến không phân giải được, hoặc khai `plugins: [tailwindcssAnimate, plugin(({ addVariant }) => …)]`
**When** engine đọc cấu hình
**Then** Envelope liệt kê từng phần không đọc tĩnh được trong `tailwindUnresolved`, mỗi mục có file, đường dẫn khoá theo mục (`theme.colors`, `theme.extend.colors`, `theme.spacing`, `plugins`…) và lý do
**And** chỉ Check phụ thuộc đúng mục đó ghi `NOT_RUN` với Reason code `TAILWIND_CONFIG_UNRESOLVED` (Check màu phụ thuộc mục màu, Check độ dài phụ thuộc mục kích thước); mục `plugins` tự nó chỉ được liệt kê, nhưng utility do plugin thêm mà file dùng thì theo nhóm kế tiếp (không giải được giá trị → `NOT_RUN`); không có giá trị nào bị đoán
**And** lượt có Check `NOT_RUN` vì `TAILWIND_CONFIG_UNRESOLVED` không trả `PASS` (còn File UI được kiểm thì `PARTIAL`); story thêm mã này vào enum Reason code của `kernel` với `level: check` (không mang exit code; exit code của lượt suy từ trạng thái gộp, AD-5), và test duyệt enum của Story 1.2a pass

**Given** App scope có cấu hình Tailwind v3 chỉ khai `theme.extend.colors.primary: 'hsl(var(--primary) / <alpha-value>)'` (dùng `extend`, nên bảng mặc định còn nguyên), và file `a.tsx` dùng `bg-red-500`, `p-4` (giá trị lấy từ bảng màu và thang đo mặc định của Tailwind), file `b.tsx` dùng `bg-brand-ink` và `animate-wiggle-x` (`bg-*` màu không có trong bảng theme, utility do plugin thêm, không giải được giá trị), file `c.tsx` chỉ dùng `bg-primary`
**When** chạy verify
**Then** bảng theme của engine là bảng mặc định của Tailwind theo major (dữ liệu tĩnh đi kèm Bản cài CLI, ghi phiên bản nguồn) chồng bởi cấu hình đã đọc; class lấy giá trị từ mặc định của Tailwind không qua token là giá trị thô: `bg-red-500` và `p-4` mỗi chỗ có Issue `FND-001` của Check màu thô hay độ dài thô (AD-11)
**And** utility màu hay độ dài không giải được giá trị (`bg-brand-ink`) làm Check liên quan (màu thô) `NOT_RUN` cho file `b.tsx` với Reason code `TAILWIND_CLASS_UNRESOLVED`, Envelope liệt kê class đó; lượt cao nhất là `PARTIAL`, không bao giờ `PASS`; utility không mang màu hay độ dài (`animate-wiggle-x`) không làm Check nào `NOT_RUN`; `c.tsx` không có Issue và không mã nào; story thêm `TAILWIND_CLASS_UNRESOLVED` vào enum Reason code của `kernel` với `level: check`, trạng thái Check `NOT_RUN` cho file đó, không mang exit code, và test duyệt enum của Story 1.2a pass
**And** test của Story 6.3, 6.4 có class theo thang mặc định (ví dụ `p-4`) được sửa trong chính story này để khẳng định thêm Issue `FND-001` cho class đó
**And** bộ giải nghĩa đọc `prefix` (v3 `prefix: 'tw-'`, v4 `prefix(tw)`) và `important` của cấu hình: `tw-bg-[#f00]` cho Issue `FND-001`; class có thuộc tính tuỳ ý `[color:#ff0000]` hay modifier `!bg-[#f00]` được giải nghĩa và cho Issue; class dạng `[...]` hay `!` mà không giải được thì làm Check liên quan `NOT_RUN` với `TAILWIND_CLASS_UNRESOLVED`, không bị coi là class tự đặt tên; class trong thuộc tính `class` của file `.html` (fact `class_token` của Story 6.1) được giải nghĩa như trong `className`, nên `class="bg-[#123456]"` trong `.html` cho `FAIL`
**And** mục theme do repo khai (`theme`, `theme.extend`, preset) có giá trị literal thay vì `var()` của token hợp lệ (`var(--ds-…)` của Framework hay token đã bridge) là giá trị thô: fixture `theme.extend.colors.brand: '#ff0000'` và `theme.extend.spacing.13: '13px'` cùng file dùng `bg-brand`, `p-13` cho `FAIL` với Issue `FND-001` ở từng chỗ dùng class, không `PASS`; mục theme dạng `var()` không bị nhóm này báo, còn `var()` trỏ tới token của repo chưa bridge do Story 7.1a báo (AD-11)
**And** class trong `@apply` của file CSS được giải nghĩa như class trong `className`: `@apply bg-[#123456]` và `@apply bg-red-500` mỗi chỗ có Issue `FND-001`, `@apply bg-brand-ink` làm Check màu thô `NOT_RUN` cho file đó với `TAILWIND_CLASS_UNRESOLVED`, `@apply bg-primary` không có Issue; cú pháp `@apply` vẫn không bị báo lỗi (Story 6.6)

**Given** một test chặn mọi tiến trình con trừ `kernel.git` và chặn import ngoài package
**When** đọc cấu hình Tailwind của fixture
**Then** không có tiến trình `node` nào được khởi chạy và không file nào của fixture bị thực thi (AD-2)

**Given** App scope dùng Tailwind v4 (không có `tailwind.config.*`, có khối `@theme` trong CSS), hoặc mỗi App scope của monorepo có cấu hình Tailwind riêng
**When** engine dựng bảng theme
**Then** với Tailwind v4, bảng theme lấy từ facts `custom_property` trong `@theme` (ví dụ `--color-primary` → class `bg-primary`)
**And** mỗi App scope dùng bảng theme của chính nó; Framework tự tìm mọi cấu hình Tailwind ứng viên phủ App scope trong file git liệt kê (mọi `tailwind.config.*` từ thư mục của App scope lên tới gốc project, đường dẫn `config` đọc tĩnh được từ `tailwindcss({ config })` hay `require('tailwindcss')(…)` trong `postcss.config.*`, và `@config`/`@theme` trong CSS của App scope); giá trị cấu hình nào trong bất kỳ ứng viên nào không phân giải tĩnh được (template có biểu thức xen, định danh, lời gọi, đường dẫn `config` động) làm Check phụ thuộc `NOT_RUN` với `TAILWIND_CONFIG_UNRESOLVED`, lượt cao nhất `PARTIAL`, còn `adapterOptions.tailwind.configPath` (cấp gốc hoặc `scopes[i]`) chỉ thêm một ứng viên
**And** `adapterOptions.tailwind.configPath` là khoá tham số hướng `superset` (Story 5.1): không bỏ được ứng viên Framework tự tìm; đường dẫn sau khi phân giải symlink phải nằm trong gốc project, nằm ngoài thì trạng thái `ERROR`, exit 2, Reason code `CONFIG_INVALID`; mọi ứng viên đều được đọc, class được giải nghĩa theo từng ứng viên, và nếu theo bất kỳ ứng viên nào class mang giá trị literal thì có Issue `FND-001` ở chỗ dùng (fixture «cấu hình mồi» của Story 6.9b, kiểm ở đây phần Issue tại chỗ dùng `bg-brand`); Envelope ghi cho từng App scope mọi ứng viên trong `tailwindConfigPaths`

**Covers:** FR-23 · **Spine:** AD-1, AD-2, AD-5, AD-9, AD-10, AD-11 · **Audit:** TR-05

### Story 6.8: Export Framework Tokens to Tailwind and TypeScript

As a người dùng Consumer repo,
I want xuất token của Framework thành preset Tailwind v3, khối `@theme` cho Tailwind v4 và module TypeScript,
So that app mới dùng token Framework trực tiếp trong Tailwind mà không chép tay giá trị.

**Acceptance Criteria:**

**Given** package `tokens` có hàm thuần trả tập file đầu ra cho định dạng `tailwind-v3`, `tailwind-v4` hoặc `ts`
**When** chạy `uxui tokens export --format tailwind-v3 --out src/design --dry-run --json`
**Then** Envelope liệt kê file sẽ tạo với `action` `create`, và không byte nào được ghi
**And** `cli` lấy tập file từ `tokens` rồi giao cho planner của `lifecycle`; lệnh đi đúng đường ống ghi (AD-6)

**Given** cùng lệnh với `--apply`
**When** Giao dịch cam kết
**Then** file xuất là Managed file trong Ownership manifest, với nguồn là lệnh `tokens export`
**And** với lệnh xuất, `frameworkdata` cung cấp schema để planner ghi định dạng và đường dẫn đầu ra tương đối của từng file trong Lock qua giao dịch AD-6. Lock cũ thiếu thông tin này không được dùng để miễn quét file xuất. Test nạp lại từ đĩa và dựng lại nội dung từ Runtime đã Pin trước khi xác nhận.
**And** preset v3 khai màu dạng `var(--ds-…)`, khối v4 dùng `@theme`, module TS xuất hằng có kiểu; cả ba khớp tập token semantic của Runtime đang Pin

**Given** người dùng đã sửa tay một file xuất
**When** chạy lại `uxui tokens export --apply`
**Then** lệnh dừng với exit 4, Reason code `MODIFIED_MANAGED_FILE`, và file sửa tay còn nguyên

**Given** đường dẫn `--out` nằm ngoài gốc project hoặc trỏ vào `vendor/rulebook/`
**When** chạy lệnh
**Then** lệnh dừng với Reason code `PATH_BOUNDARY_DENIED` (mã đã có từ alpha.1), trạng thái `ERROR`, exit 2 trước khi lập kế hoạch ghi

**Given** `src/tokens.ts` do `tokens export --format ts --apply` sinh, một bản sửa tay thêm `export const RED = '#ff0000'`, và mục `.uxui/managed-files.json` sửa tay khớp hash của bản sửa
**When** gọi hàm thuần nhận file token của Framework trong `tokens` (đầu vào: đường dẫn, byte, Runtime đã Pin)
**Then** hàm trả đúng chỉ khi đường dẫn có trong Lock tin cậy hay payload của Runtime và byte trùng kết quả dựng lại tất định trong bộ nhớ từ Runtime đã Pin (hay digest Runtime tin cậy ghi cho file đó); bản sửa tay trả sai dù manifest khớp, vì `.uxui/managed-files.json` một mình không bao giờ xác nhận file token; Story 6.9b dùng hàm này cho miễn trừ của `raw-literal-sweep`
**And** tài liệu của lệnh nêu cách sửa chuẩn cho giá trị màu mà mã TS cần (mẫu email, canvas): import hằng từ module TS do lệnh này sinh, không viết literal

**Given** generator lúc build sinh ba đầu ra mẫu trong repo Framework, mỗi file mang dòng đánh dấu file sinh
**When** CI dựng lại và so với git (AD-15)
**Then** sửa tay một đầu ra mẫu làm CI fail

**Covers:** FR-23 · **Spine:** AD-6, AD-8, AD-14, AD-15 · **Audit:** CT-22

### Story 6.9: Apply Structured Exceptions and Structural Values

As a người dùng Consumer repo,
I want khai ngoại lệ có hạn theo đường dẫn hoặc glob cho Rule có Check trong giới hạn của `EXC-002`, và không phải khai ngoại lệ cho giá trị cấu trúc,
So that component minh hoạ hay mẫu ẩn-hiển thị không buộc tôi lạm dụng token để vượt lint, mà ngoại lệ vẫn cần người duyệt, có hạn, có mã theo dõi, không miễn được nghĩa vụ accessibility hay bảo mật, và không bao giờ cho `PASS`.

**Acceptance Criteria:**

**Given** sổ ngoại lệ (file `seeded`, đặt theo `paths`, schema do `verify` sở hữu) có mục giữ đủ trường của alpha.1 (`id`, `ruleId`, `reason`, `owner`, `reviewer` khác `owner`, `expires`, `mitigation`) cộng trường định phạm vi `checkId`, `glob` `apps/app-01/src/**/illustrations/*.tsx`, `value` (chuỗi hoặc mảng màu được miễn) và `ticket`, với `ruleId` `FND-001`, `expires` cách ngày chạy 30 ngày
**When** chạy verify (`tier: standard`) trên fixture có màu thô nằm trong `value` ở file khớp glob, một màu khác `value` trong cùng file, và một file không khớp
**Then** chỉ Issue khớp cả glob lẫn `value` bị lọc khỏi danh sách Issue và nằm trong `acceptedRisks` kèm `exceptionId` như alpha.1; hai Issue còn lại vẫn còn; Envelope ghi số chỗ được miễn theo từng ngoại lệ; Issue thô đi qua bộ lọc ngoại lệ còn hạn trước mọi bộ lọc khác (thứ tự của AD-10)
**And** khi fixture chỉ còn Issue được miễn, lượt không trả `PASS` ở bất kỳ `tier` nào: ở `standard` và `lite`, trạng thái `NO_NEW_ISSUES`, `reasonCode` `EXCEPTIONS_ACTIVE`, exit 0; `conformanceGaps` có mục `{code: "EXCEPTIONS_ACTIVE", count, detail}` với `count` là số chỗ được miễn trong lượt (tối thiểu 1 khi App scope được chọn có ngoại lệ còn hạn khớp file trong tập kiểm của nó, kể cả file chỉ được sweep từ 6.9b, kể cả lượt `--scope changed` không chạm file được miễn) và `detail` là `id` các ngoại lệ đó sắp tăng dần, nối bằng dấu phẩy không khoảng trắng (AD-5, FR-25). Ở `strict`, nếu thực tế miễn ít nhất một chỗ thì có Issue và `FAIL` như ca V-13 bên dưới
**And** `EXCEPTIONS_ACTIVE` đã có trong enum Reason code của `kernel` từ Story 3.4a với `level: run`, trạng thái `NO_NEW_ISSUES`, đứng cuối thứ tự bảy mã khoảng miễn, và Story 3.4b đã phát mã này cho sổ ngoại lệ dạng alpha.1; story này phát mã cho mục dạng mới (`checkId`, `glob`) và không đăng ký lại; mục dạng cũ `{file, property, value}` của alpha.1 vẫn hợp lệ, lọc đúng như alpha.1 và vẫn sinh khoảng miễn này

**Given** test ở mức engine đưa vào kết quả giả lập có ngoại lệ còn hạn được áp, một lần là khoảng miễn duy nhất và một lần cùng `CHECKS_DISABLED`
**When** tính exit code với `--release`
**Then** lượt chỉ có `EXCEPTIONS_ACTIVE` cho `NO_NEW_ISSUES`, exit 0 (Rule `EXC-003`: phát hành nội bộ với ngoại lệ hợp lệ); lượt có thêm `CHECKS_DISABLED` cho `reasonCode` `CHECKS_DISABLED`, exit 1
**And** `kernel.exit_code("NO_NEW_ISSUES", "EXCEPTIONS_ACTIVE", release=True)` trả 0 và test bảng ánh xạ của Story 3.4a vẫn pass
**And** checklist duyệt phát hành nội bộ đối chiếu từng `id` với tác động, biện pháp giảm thiểu, test, hạn và mã theo dõi theo `EXC-002`. Với mục cũ, tra bằng chứng theo `id`. Thiếu bằng chứng thì không xác nhận ngoại lệ hợp lệ để phát hành dù CLI trả exit 0 (kiểm bằng người duyệt).

**Given** một ngoại lệ có `expires` trước ngày chạy
**When** chạy verify
**Then** trạng thái là `FAIL` với một Issue riêng, Reason code `EXCEPTION_EXPIRED`, nêu mục ngoại lệ hết hạn (việc Issue này không vào được Baseline do Story 7.4 khẳng định)
**And** ca `expiry` của case `V-13` trong `tools/mutation_tests.py` (đang chờ lỗi cấu hình «Expired exception») được sửa trong chính story này để khẳng định exit 1, `status` `FAIL`, `reasonCode` `EXCEPTION_EXPIRED` (AD-25)
**And** story thêm vào enum Reason code của `kernel` `EXCEPTION_EXPIRED` (`level: run`, trạng thái `FAIL`, exit 1) và `EXCEPTION_INVALID` (`level: run`, trạng thái `ERROR`, exit 2)

**Given** sổ ngoại lệ có một mục vi phạm một trong các điều kiện: Rule không có Check nào; thiếu `id`, `reason`, `owner`, `reviewer`, `expires` hay `mitigation`; `reviewer` trùng `owner`; Rule thuộc sàn bắt buộc theo hàm của `rules` ở Story 5.5 (Rule `SEC-*`, mọi Rule `A11Y-*` kể cả `A11Y-010` có `wcag` rỗng, và mọi Rule có `wcag` khác rỗng như `A11Y-005`, `AUT-001`); `expires` xa hơn 365 ngày kể từ ngày chạy (hằng có tên `EXCEPTION_MAX_DAYS` trong `verify`, chú thích nguồn `EXC-002` và FR-25; áp cho cả mục dạng cũ; `EXCEPTION_MAX_DAYS` là tên hằng, không phải Reason code, không có trong enum, và vi phạm giới hạn này phát `EXCEPTION_INVALID`); mục dùng `glob` thiếu `checkId`, thiếu `ticket` (chuỗi khác rỗng), hoặc thiếu `value` khi `checkId` là Check màu thô; `glob` khớp toàn bộ File UI của một App scope (ví dụ `**/*`, kiểm sau khi engine chọn File UI và trước khi chạy Check)
**When** nạp sổ ngoại lệ
**Then** lệnh dừng với trạng thái `ERROR`, exit 2, Reason code `EXCEPTION_INVALID`, Envelope nêu `id` của mục và điều kiện vi phạm; có fixture riêng cho `glob: "**/*"`, cho `expires: 2099-12-31`, và cho `ruleId: A11Y-010`
**And** mục cho Rule có Check, ngoài sàn bắt buộc (ví dụ `FND-001`), trong hạn 365 ngày được chấp nhận; mục dạng cũ của alpha.1 không cần `ticket`; điều kiện đọc từ chỉ mục Rule trong Runtime đã mở, không từ danh sách Rule viết cứng

**Given** case `V-13` «tier floor and strict accepted-risk gate» của Bộ hồi quy âm (`tools/mutation_tests.py:137-141`) đang ghi mục ngoại lệ với `expires='2099-01-01'`, khẳng định `code==0` và `acceptedRisks` khác rỗng ở `tier: standard`, và khẳng định Issue «Strict tier» ở `tier: strict`
**When** story sửa case đó trong chính story này (AD-25) và chạy lại
**Then** `expires` của mục trong case được tính bằng ngày chạy cộng 30 ngày (không còn `2099-01-01`, vì giá trị đó nay là `EXCEPTION_INVALID`); ở `tier: standard` case khẳng định thêm `status` `NO_NEW_ISSUES` và `reasonCode` `EXCEPTIONS_ACTIVE` cùng `code==0` và `acceptedRisks` khác rỗng
**And** ở `tier: strict` lượt vẫn có thêm một Issue nêu tier strict có rủi ro đã chấp nhận như alpha.1 (`tools/lint_consumer.py`), trạng thái `FAIL`; vòng lặp ba tier không ngoại lệ vẫn khẳng định `PASS`, và ca `lite` màu thô vẫn bị từ chối

**Given** mẫu ẩn-hiển thị (`.sr-only { position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden; clip: rect(0 0 0 0); }`) cùng `width: 100%`
**When** chạy verify
**Then** không có Issue độ dài thô cho `1px`, `-1px`, `0`, `100%`; danh sách giá trị cấu trúc đọc từ `checks.raw-length-value.structuralValues` (mặc định `0`, `1px`, `-1px`, `100%`)
**And** `structuralValues` chỉ bớt được, không thêm được (schema khai hướng `subset`, Story 5.5): cấu hình `["0", "1px"]` nạp không lỗi và làm `-1px`, `100%` sinh Issue; cấu hình thêm `13px` hay `#123456` cho trạng thái `ERROR`, exit 2, Reason code `CONFIG_INVALID`, Envelope nêu giá trị thừa

**Covers:** FR-25 · **Spine:** AD-5, AD-8, AD-9, AD-10, AD-22, AD-25 · **Audit:** CT-20, TR-13

### Story 6.9b: Sweep Raw Literals Across Every Code File

As a người rà soát,
I want một Check quét giá trị thô trong mọi file mã và style mà git liệt kê, bất kể repo khai phạm vi thế nào,
So that màu hay độ dài viết tay không thoát kiểm bằng cách dời sang file `.ts`, ra ngoài `sourceRoots`, vào prop mà adapter JSX không đọc, giấu sau một biến, hay ra sau một cấu hình Tailwind mồi.

**Acceptance Criteria:**

**Given** module mặc định của `config` (AD-9), registry Check của `verify` (AD-10), danh sách giá trị cấu trúc của Story 6.9 và hàm nhận file token của Framework của Story 6.8
**When** story thêm Check `raw-literal-sweep` (Rule `FND-001`, tầng `static`, khai trong module của chính nó)
**Then** module mặc định có: danh sách đuôi quét (mọi đuôi File UI của PRD §3, `.js`, `.mjs`, `.cjs`, `.ts`, `.mts`, `.cts`, cùng `tailwind.config.*` và `postcss.config.*`; không có `.svg`), danh sách thuộc tính CSS và thuộc tính kiểu độ dài, tên prop style, hàm tạo theme hay style, tag template, từ khoá màu có tên của CSS Color 4 (trừ `transparent`, `currentColor`, `inherit`, `initial`, `unset`, `revert`, `none`) và bảng hệ style → khoá spacing theo thang theme (AD-11); không khoá cấu hình nào bớt được danh sách nào, và test đọc mọi danh sách từ module mặc định, không chép tay
**And** tập ứng viên quét lấy từ hàm liệt kê chung của `config` (cũng là hàm Story 6.2 dùng khi không có git): mọi file văn bản git liệt kê có đuôi trong danh sách (đã track, kể cả khớp `.gitignore`; chưa track mà không bị `.gitignore` được track bỏ qua; không có git thì mọi file dưới gốc project trừ thư mục build mặc định của Story 5.2), bất kể `sourceRoots`, `scopes[i].inScope`, `excludeGlobs` hay `generatedRoots`; chỉ bỏ file khớp glob test/story mặc định mà không đạt được qua đồ thị import từ file ngoài glob (Story 6.2), `vendor/rulebook/` khi có Lock tin cậy, và file mà hàm của Story 6.8 xác nhận là file token của Framework (byte trùng bản dựng lại từ Runtime đã Pin); miễn trừ khai báo custom property trong `tokenSources` do Story 7.1a thêm cùng AC của nó, trước đó không có
**And** khoá định phạm vi vẫn sinh `SCOPE_EXCLUDED` cho mọi Check khác như Story 5.4, 6.2; việc quét không làm file thành File UI; Envelope ghi `sweptFileCount` theo đuôi file, và mỗi Issue của Check này có `matchRule` (`css`, `d`, `c`, `b` hay `a`, điều kiện đầu tiên khớp theo thứ tự đó, AD-11)
**And** áp AD-13 sau khi liệt kê. Ở `full`, chạy lại fixture 5.4 và 6.2 với màu thô chỉ còn trong `legacy`, ngoài `sourceRoots` hoặc trong `generatedRoots`. Mỗi biến thể cho `FAIL` với đúng một Issue chung (`appScope: null`), cả khi chọn `admin` sạch. `SCOPE_EXCLUDED` vẫn có mặt nếu một File UI bị loại. Đổi literal thành token hợp lệ thì chỉ còn khoảng miễn. Trên fixture chỉ có hai app trong phạm vi, khi chỉ `web` vi phạm, `--app-scope admin` không nhận Issue riêng của `web`.
**And** với glob của ngoại lệ sweep, tính độ phủ trên toàn tập ứng viên trước khi giới hạn theo file đổi. Glob khớp toàn bộ một đuôi hoặc toàn bộ một App scope cho `EXCEPTION_INVALID`. Glob hợp lệ chỉ khớp một phần file `.ts` và thực sự miễn một literal luôn sinh `EXCEPTIONS_ACTIVE`, kể cả khi đó là file ngoài mọi app. Test cả lượt chỉ đổi một file không khớp.

**Given** repo xuất phát sạch (`PASS`) với `sourceRoots: ["src"]`, và từng biến thể riêng: (a) `src/Card.tsx` có `<Box sx={{ color: '#ff0000' }} />`; (b) `<Box bg="#f00" p="13px" />`; (c) `<div css={{ color: '#f00' }} />`; (d) `<stop stopColor="#f00" />`; (e) ``<style>{`.x{color:#f00}`}</style>``; (f) `src/Button.styles.ts` không có JSX với `export const Wrapper = styled.div` có template `color: #ff0000;`; (g) `packages/variants/button.ts` ngoài mọi `sourceRoots` có `cva('bg-[#123456]')`; (h) `src/legacy/Widget.js` có JSX và `style={{ color: '#ff0000' }}` trong khi `sourceRoots` thu hẹp để loại `src/legacy`; (i) `lib/card-sx.ts` ngoài `sourceRoots` có `export const cardSx = { color: '#ff0000' }`; (j) `<Box sx={{ color: 'crimson' }} />`; (k) `<Box sx={{ width: 300 }} />`; (l) `src/x.css` có `.x { color: red }`
**When** chạy `uxui verify --scope full --json`, rồi thêm `--release`
**Then** khi mọi Check bật, mỗi biến thể cho `FAIL` (exit 1 ở cả hai lượt) với Issue `FND-001`, `checkId` của Check chuyên biệt nếu đã báo tại vị trí đó, còn lại là `raw-literal-sweep`, đúng file, dòng và cột bắt đầu của literal; không biến thể nào trả `PASS`
**And** kiểm riêng đầu ra lexer sweep trước khi loại Issue trùng. `matchRule` của từng biến thể bằng giá trị đã gắn trong bảng của test: (a) `c`, (b) `c`, (c) `c`, (d) `c`, (e) `d`, (f) `d`, (g) `b`, (h) `c`, (i) `c`, (j) `c`, (k) `c`, (l) `css`; `p="4"` và `<Box p={4} />` (khoá spacing của MUI trong bảng hệ style) không có Issue, còn `p="13px"` có; `<Box sx={{ variant: 'red' }} />` không có Issue vì `variant` không phải thuộc tính CSS; ở (h), lượt còn mang `SCOPE_EXCLUDED` nếu thư mục bị loại có File UI

**Given** file `.tsx` trong `sourceRoots` có `style={{ color: '#123456' }}` và `className="bg-[#123456]"`, cùng bản sao của file đó đặt ngoài `sourceRoots`; và từng fixture âm dùng tập token hợp lệ giả lập gồm `--primary`, `--muted-foreground` ở biên Check (từ 7.1a kiểm tích hợp với Token bridge đã duyệt): `color: hsl(var(--primary));`, `color: hsl(var(--muted-foreground) / 0.5);`, `color: color-mix(in oklch, var(--ds-semantic-color-text-primary) 50%, transparent);` trong `.css`, `stroke: 'hsl(var(--primary))'` trong `.tsx`, và `primary: 'hsl(var(--primary) / <alpha-value>)'` trong `tailwind.config.js`
**When** chạy verify
**Then** trong `sourceRoots` mỗi literal chỉ có một Issue giá trị thô, của Check chuyên biệt (Story 6.1, 6.3, 6.4); `raw-literal-sweep` không báo lại literal đã được báo ở cùng file, dòng và cột bắt đầu của chính literal `#123456` (không phải cột của token `bg-[#123456]`); bản ngoài `sourceRoots` có Issue của `raw-literal-sweep` cho từng literal
**And** các fixture âm dùng token qua hàm màu không có Issue nào của `raw-literal-sweep` (AD-11), nên AC của Story 7.1a, 7.3b, 7.5b dùng `hsl(var(--…))` vẫn giữ; `hsl(var(--unknown-x))` trong `lib/colors.ts` ngoài `sourceRoots` (custom property không phải token được duyệt) có Issue, `matchRule` `a`

**Given** `tailwind.config.js` thật khai `theme.extend.colors.brand: '#ff0000'`, file mồi `tailwind.uxui.js` khai `brand: 'var(--ds-semantic-color-text-primary)'`, `src/a.tsx` dùng `bg-brand`, và từng biến thể: `adapterOptions.tailwind.configPath` trỏ vào file mồi; file mồi dời vào thư mục gần `sourceRoots` hơn; cấu hình thật chỉ được nạp qua `tailwindcss({ config: './tw/real.config.js' })` trong `postcss.config.js`; cấu hình thật khai ``brand: `#${brandHex}` ``; `postcss.config.js` lấy đường dẫn `config` từ biến môi trường. Hai ca động chạy độc lập, không để lại cấu hình hay chuỗi chứa màu thô tĩnh trong cây
**When** chạy verify, rồi thêm `--release`
**Then** ba biến thể đầu cho `FAIL`: Issue `raw-literal-sweep` ở dòng `'#ff0000'` của cấu hình thật, và Issue `FND-001` ở chỗ dùng `bg-brand` vì mọi ứng viên cấu hình đều được đọc (Story 6.7, AD-9); hai biến thể sau (fixture có File UI sạch, không còn Issue tĩnh) cho `PARTIAL` với `TAILWIND_CONFIG_UNRESOLVED`; không lượt nào trả `PASS`
**And** file `tailwind.config.*` và `postcss.config.*` được quét kể cả khi không cấu hình nào của Framework tìm thấy hay dùng tới chúng

**Given** từng biến thể giấu giá trị sau biểu thức, mỗi cái chạy riêng: ``const BRAND = `#${hex}` `` rồi `<Box sx={{ color: BRAND }} />`; `<Box bg={BRAND} />`; `<div css={{ color: BRAND }} />`; `createTheme({ palette: { primary: { main: BRAND } } })` trong `.ts` ngoài `sourceRoots`; ``sx={{ color: `#${''}ff0000` }}``; `src/legacy/Widget.js` có JSX với ``className={`bg-[#${hex}]`}`` khi `sourceRoots` loại `src/legacy`; cùng file `.ts` mà lexer không tách được và project `platform: no-ui` có `src/widget.js` chứa JSX
**When** chạy verify, rồi thêm `--release`
**Then** biến thể nội suy chuỗi rỗng `` `#${''}ff0000` `` cho `FAIL` vì rút gọn được thành `#ff0000`. Các biến thể dùng biến động không có literal khác cho `PARTIAL` với `CLASS_EXPRESSION_UNANALYZED` và `unanalyzedClassExpressions` ≥ 1, không bao giờ `PASS`; file `.ts` không tách được mang `PARSE_ERROR_RECOVERED` và được đếm trong `partiallyCheckedFiles`; project `no-ui` có JSX cho `ERROR`, exit 2, `CONFIG_INVALID` (AD-9), còn project `no-ui` chỉ có `main.py` vẫn `N/A` như Story 5.4
**And** không tiến trình `node` nào được khởi chạy và không file nào của fixture bị thực thi (AD-2); golden test token của `raw-literal-sweep` pass trên bộ mẫu cố định gồm `.tsx`, `.ts`, `.js`, `.css`, `.scss`, `.html`, `.vue` và một cấu hình Tailwind

**Given** hai fixture chạy ở hai lượt riêng, mỗi project có sẵn một File UI sạch được kiểm: `lib/messages.ts` chỉ có `const a = 'Issue #123'`, `const b = 'Tầng #2'`, `const c = 'Phòng #A12'`, `const d = 'chiều rộng 12px'`, ``const e = `#${hex}` ``; và `src/Messages.tsx` có `<a href="#fff">Mở</a>`, `<span title="Issue #123">Mã</span>` cùng các chuỗi trên; một fixture dương riêng có `const RED = '#ff0000'`, `'#ff' + '0000'` và `'1px solid #ccc'`
**When** chạy verify trên từng fixture
**Then** hai fixture văn xuôi không có Issue nào của `raw-literal-sweep` và lượt của mỗi cái là `PASS` khi File UI nền được kiểm đầy đủ và không có khoảng miễn; fixture dương có Issue cho `'#ff0000'` (`a`), chuỗi đã gộp từ phép nối hai literal (`a`) và `#ccc` trong `'1px solid #ccc'` (`a`), còn `1px` được miễn là giá trị cấu trúc (Story 6.9)
**And** bản sao của file token `src/tokens.ts` do `tokens export` sinh thêm `export const RED = '#ff0000'`, kèm mục `.uxui/managed-files.json` sửa tay khớp hash của bản sửa, cho `FAIL` với Issue `raw-literal-sweep` ở dòng đó; file token chưa sửa không có Issue
**And** trên project có File UI sạch, chỉ stage `lib/colors.ts` có `'#ff0000'`: lượt `--scope staged` có Scope file gồm file đó (đuôi trong danh sách quét, AD-13) và cho `FAIL`, không `N/A`
**And** lặp ca `lib/colors.ts` ngoài mọi `sourceRoots` cho `changed` và `staged`. Khi index có màu thô và đĩa sạch (cả hai khác mốc), `staged` cho `FAIL`. Đảo lại với bản index sạch vẫn khác `HEAD` thì `staged` cho `NO_NEW_ISSUES`, `changed` cho `FAIL`. Cả hai có `scopeFileCount = 1`. Khi chỉ đổi CSS sạch và `lib/colors.ts` có lỗi nhưng không đổi so với mốc, cả hai lượt hẹp không báo lỗi cũ, `full` vẫn `FAIL`.
**And** project UI chỉ có `lib/messages.ts` sạch cho `NOT_RUN` với `NO_SUPPORTED_FILES` ở `full`. Thêm màu thô vào file đó cho `FAIL`. Trên project có File UI, đổi riêng cấu hình Tailwind trên đĩa sau khi stage và xác nhận `staged` vẫn giải nghĩa class của file đã stage theo cấu hình trong index.

**Covers:** FR-22, FR-23 · **Spine:** AD-2, AD-5, AD-9, AD-10, AD-11, AD-12, AD-13 · **Audit:** E2E-01, TR-04, TR-05

### Story 6.10a: Run Verify Adapters in Parallel With a Private Cache

As a người bảo trì Framework,
I want engine verify chạy Source adapter trên nhiều tiến trình và dùng cache đặt trong thư mục tạm riêng của người dùng,
So that verify trên monorepo vài nghìn File UI đủ nhanh mà kết quả không đổi và cache không thành đường tấn công.

**Acceptance Criteria:**

**Given** engine verify
**When** chạy trên một project
**Then** Source adapter chạy trong nhiều tiến trình; số tiến trình đọc từ `verify.workers` (mặc định bằng số nhân); parser khởi tạo một lần mỗi tiến trình
**And** Envelope với `verify.workers` bằng 1 và bằng 8 giống hệt nhau trên cùng fixture sau khi bỏ `runId` và `timestamp`, kể cả thứ tự Issue

**Given** mỗi Check khai trong module của nó liệu Check chỉ cần facts của một file hay cần gom facts nhiều file của App scope (ví dụ facts `custom_property` để dựng bảng theme)
**When** engine chạy với `verify.workers` lớn hơn 1
**Then** Check chỉ cần facts của một file chạy ngay trong tiến trình con; tiến trình con trả về tiến trình chính Issue của các Check đó cùng chỉ những loại facts mà Check gom nhiều file khai cần, không trả toàn bộ facts
**And** test thay kênh trả kết quả của tiến trình con bằng bản ghi lại và khẳng định không fact nào chỉ phục vụ Check một-file đi qua kênh, và Envelope giống hệt khi chạy mọi Check trong tiến trình chính sau khi bỏ `runId` và `timestamp` (rủi ro nghẽn IPC của `SPA-43`)

**Given** App scope có file `.ts` (không phải File UI) mà Story 6.4 quét chuỗi class
**When** engine giao file `.ts` cho Source adapter
**Then** riêng ở bước 6.4, file `.ts` chỉ được parse khi nội dung chứa tên ít nhất một hàm trong `adapterOptions.jsx.classMergeFunctions`; file không chứa tên nào bỏ qua bước trích class này
**And** trên fixture có cả hai loại file `.ts`, danh sách Issue khi bật lọc trước giống hệt khi parse mọi file `.ts`, và Envelope đếm riêng số file `.ts` đã quét và số file `.ts` bị bỏ qua nhờ lọc trước
**And** lọc trước chỉ áp cho bước quét chuỗi class của Story 6.4; Check `raw-literal-sweep` của Story 6.9b vẫn quét mọi file trong tập của nó, và kết quả giống hệt khi bật và khi tắt lọc trước sau khi bỏ `runId`, `timestamp` và hai bộ đếm hiệu năng của bước 6.4
**And** lọc trước không mở đường `PASS`: hằng class khai trong file `.ts` không có hàm gộp class (`export const danger = 'bg-[#123456]'`) rồi dùng ở File UI qua `className={danger}` làm chỗ dùng đó được đếm trong `unanalyzedClassExpressions` của File UI (Story 6.3), còn sweep bắt literal tại khai báo nên lượt là `FAIL`, vẫn giữ mã kiểm một phần; `unanalyzedClassExpressions`, `partiallyCheckedFiles` và trạng thái lượt giống hệt khi bật và khi tắt lọc trước, và giống hệt với `verify.workers` bằng 1 và bằng 8

**Given** cache của verify
**When** cache được tạo
**Then** cache nằm trong thư mục tạm riêng của người dùng, tạo với quyền `0700` trên POSIX hoặc ACL riêng tương đương trên Windows, không nằm trong Consumer repo; khoá cache và giới hạn dữ liệu theo AD-21
**And** đổi từng thành phần khoá phải gây cache miss. Chạy nóng và nguội trên hai file cùng byte khác grammar, cùng file giữa hai App scope và giữa index với đĩa. Đổi riêng giá trị `brand` trong preset Tailwind từ token sang màu thô, giữ nguyên `bg-brand` trong TSX. Lượt `full` sau thay đổi phải báo cả Issue tại chỗ dùng. Cache nóng và nguội phải trùng Issue, vị trí, mã, trạng thái và exit code.

**Given** thư mục cache sai chủ hoặc có quyền rộng hơn `0700` trên POSIX, ACL cho người khác đọc trên Windows hoặc không xác minh được quyền
**When** chạy verify
**Then** cache bị bỏ qua, verify vẫn cho đúng kết quả, và cảnh báo ra stderr; stdout chỉ chứa Envelope (AD-24)

**Given** bộ test hiện có và Bộ hồi quy âm
**When** chạy sau khi thêm đa tiến trình và cache
**Then** mọi test và mọi case vẫn pass; Envelope trên hai Reference consumer giống trước khi thêm, trừ `runId` và `timestamp`

**Covers:** FR-22 · **Spine:** AD-21, AD-24, AD-9

### Story 6.10b: Benchmark Verify and Status and Measure the Target Repo

As a người bảo trì Framework,
I want một benchmark trong repo đo verify và `uxui status` theo ngân sách NFR-1, cùng số đo trên bản sao Chuẩn đích,
So that ngân sách hiệu năng và tỷ lệ File UI được kiểm có số đo thật thay vì ước lượng.

**Acceptance Criteria:**

**Given** benchmark trong `tests/` sinh fixture tổng hợp 7.000 File UI `.tsx`/`.css` cùng 8.900 file `.ts` (theo Chuẩn đích: 8.897 file `.ts` trong `apps/` và `packages/`), trong đó một phần file `.ts` có lời gọi `cn()`/`cva()` và phần còn lại không có
**When** chạy benchmark trên máy 8 nhân
**Then** Scope `full` cache nguội ≤ 60 giây; Scope `changed` với 100 file đổi có p95 ≤ 10 giây; Scope `changed` và `staged` với 20 file đổi ≤ 5 giây khi cache đã có từ lượt trước trên cùng cây, và ≤ 60 giây khi cache trống (NFR-1, quyết định 2026-12-14)
**And** benchmark dùng ít nhất 20 lần cho từng phép đo p95, sắp tăng dần và lấy vị trí ⌈0,95 × n⌉ tính từ 1. Ghi rõ trạng thái cache, số lần và các mẫu. Benchmark in số đo kèm số nhân, phiên bản Python và hệ điều hành; số đo trên runner CI được ghi riêng, không gộp với máy dev

**Given** fixture đã cài (có Lock, Ownership manifest và Runtime)
**When** benchmark chạy `uxui status --json` 20 lần
**Then** p95 ≤ 2 giây

**Given** bản sao Chuẩn đích với cấu hình của Story 5.3 đặt ngoài bản sao
**When** chạy `uxui verify --scope full --config <file ngoài> --json`
**Then** trạng thái là `FAIL`, `PARTIAL` hoặc `NO_NEW_ISSUES` (SM-2; không `NOT_RUN`, không `BLOCKED`), và ít nhất 95% File UI của toàn project theo FR-22 được một Source adapter kiểm (kiểm bằng người duyệt); chỉ số 95% đếm file có Source adapter chạy, kể cả file chỉ được kiểm một phần, còn Envelope đếm riêng `partiallyCheckedFiles` (file mang `PARSE_ERROR_RECOVERED` hay `CLASS_EXPRESSION_UNANALYZED`) và tổng `unanalyzedClassExpressions`
**And** ghi cả tử số và mẫu số. Fixture 100 File UI, 94 file được adapter kiểm, 6 file bị loại bởi cấu hình, cho 94/100 và không đạt SM-2 dù sweep đã đọc toàn bộ. Thêm một file được adapter kiểm một phần trong 6 file trên cho 95/100, vẫn không suy ra `PASS`.
**And** `PASS` không phải kết quả hợp lệ của lượt này: cấu hình đặt ngoài bản sao luôn sinh khoảng miễn `EXTERNAL_CONFIG` (Story 5.7), và nếu cấu hình đo để File UI nào ngoài phạm vi (App scope `inScope: false`, file ngoài mọi `sourceRoots`) thì `conformanceGaps` có thêm mục `SCOPE_EXCLUDED` với `count` bằng `uncoveredUiFileCount` (Story 5.4, 6.2); còn File UI `UNSUPPORTED`, file chỉ được kiểm một phần hay Check `NOT_RUN` mà không có Issue thì trạng thái là `PARTIAL`; ghi chú hoàn tất ghi trạng thái đo được cùng `reasonCodes`
**And** Check `raw-literal-sweep` (Story 6.9b) quét mọi file thuộc tập quét AD-10 của bản sao, kể cả ngoài `sourceRoots`, nên số Issue có thể lớn hơn số đo trước story đó và trạng thái `FAIL` là kết quả hợp lệ; ghi chú hoàn tất ghi riêng số Issue của `raw-literal-sweep` theo đuôi file và `sweptFileCount`
**And** `git status --short` của bản sao không đổi

**Given** lượt đo trên bản sao kết thúc
**When** ghi kết quả
**Then** thời gian chạy, số File UI, tỷ lệ `UNSUPPORTED`, `partiallyCheckedFiles`, `unanalyzedClassExpressions`, `uncoveredUiFileCount`, số phần cấu hình Tailwind không phân giải được, số file `.ts` đã quét chuỗi class, số Check `NOT_RUN`, mọi mục `conformanceGaps` kèm `count` và danh sách điều kiện còn thiếu để đạt `PASS` có trong ghi chú hoàn tất của story (kiểm bằng người duyệt)

**Covers:** FR-22, FR-21 · **Spine:** AD-5, AD-11, AD-24 · **Audit:** TR-21

## Epic 7: Keep Existing Tokens, Block Only New Violations

Consumer repo dùng tiếp hệ token sẵn có qua Token bridge, được kiểm contrast trên giá trị token thật của mình, và ghi Baseline để verify chỉ chặn Issue mới. Thứ tự bắt buộc: 7.1a (định dạng, phê duyệt Token bridge và kiểm chỗ dùng token) → 7.1b (ghi công nhận vào rulebook) → 7.2 (phân giải giá trị, kiểm kiểu vai trò) → 7.3a (contrast theo cặp vai trò, vai trò bắt buộc) → 7.3b (contrast trên một phần tử hoặc một rule CSS) → 7.4 (ghi Baseline) → 7.5a (lọc Baseline) → 7.5b (không lối tắt nào tới `PASS`) → 7.6a (số đo còn thiếu trong Envelope) → 7.6 (đo trên Chuẩn đích). Vai trò bắt buộc là mọi vai trò có trong các cặp contrast của Framework; còn cặp nào chưa tính thì lượt kiểm cao nhất là `PARTIAL`. Theo quyết định của chủ repo (2026-12-12), App scope đang dùng Token bridge luôn mang khoảng miễn `TOKEN_BRIDGE_ACTIVE` và không bao giờ nhận `PASS`, kể cả khi đã ghi phê duyệt, đã ánh xạ đủ vai trò và mọi cặp contrast đạt, vì phê duyệt là dữ liệu repo tự ghi mà Framework không kiểm được ai đã duyệt; kết quả cao nhất là `NO_NEW_ISSUES`. Đường duy nhất về `PASS` là App scope bỏ hết ánh xạ và dùng token `--ds-*` của Framework. Story 7.6 dựa trên mọi story của Epic 5, 6 và 7. Mọi phép đo trên Chuẩn đích làm trên bản sao; không story nào ghi hay commit vào Chuẩn đích.

### Story 7.1a: Declare a Token Bridge for Existing Tokens

As a người dùng Consumer repo,
I want khai Token bridge ánh xạ token CSS sẵn có của repo sang một hoặc nhiều vai trò token semantic hoặc component của Framework, khai các file định nghĩa token, và ghi người sở hữu, người duyệt, ngày duyệt cùng digest của nội dung đã duyệt,
So that verify coi `var(--primary)` hay `bg-primary` của tôi là dùng token đã được phê duyệt (không sinh Issue `FND-001`) mà tôi không phải đổi sang `--ds-*`, còn token chưa bridge hay nội dung chưa được duyệt vẫn bị báo, và kết quả nói rõ repo dùng Token bridge chỉ đạt tối đa `NO_NEW_ISSUES`.

**Acceptance Criteria:**

**Given** package `tokens` sở hữu schema Token bridge có trường phiên bản (AD-22), và người dùng khai file Token bridge (đặt theo `paths.tokenBridge`) với `owner`, `reviewer`, `approvedOn` (`YYYY-MM-DD`), `approvedDigest`, `mappings` dạng `{ "<token của repo>": "<vai trò>" | ["<vai trò>", …] }` (ví dụ `--primary` → `semantic.color.action.primary.bg`, `--border` → [`semantic.color.border.divider`, `component.table.divider`], `--radius` → `semantic.radius.control`), `tokenSources` (đường dẫn hoặc glob các file `.css` nơi repo định nghĩa token), `themes` (`light` ứng với `:root`, `dark` ứng với selector `.dark`), `density` (ví dụ `@media (pointer: coarse)`) và `scopes` (mỗi mục có `mappings` riêng của một App scope, và có thể có `tokenSources` riêng: chỉ file `.css` trong project, nằm trong digest duyệt vì thuộc phần `scopes`; chỉ khai trong file Token bridge, không khai trong `scopes[i]` của cấu hình)
**When** nạp Token bridge
**Then** file hợp lệ theo schema; định dạng Token bridge độc lập với định dạng resolver token của Framework (AD-14); ánh xạ hiệu lực của một App scope là `mappings` gốc, trong đó khoá trùng với `scopes[i].mappings` của App scope đó lấy giá trị của `scopes[i].mappings`
**And** Token bridge **đang dùng** ở một App scope khi ánh xạ hiệu lực của App scope đó có ít nhất một mục; Envelope verify có trường `tokenBridgeInUse` liệt kê các App scope được chọn đang dùng Token bridge
**And** digest nội dung của Token bridge là SHA-256 (hex thường) của JSON chuẩn hoá theo quy ước JSON của spine (khoá sắp xếp, UTF-8, LF, thụt 2) gồm đúng năm phần `mappings`, `scopes`, `tokenSources`, `themes`, `density`; hàm tính digest là hàm thuần của `tokens`, có test cho thấy đổi thứ tự khoá không đổi digest còn thêm, sửa hay bỏ một mục ở bất kỳ phần nào trong năm phần đều đổi digest

**Given** Token bridge có khoá ngoài schema dùng để tắt Check (`disableChecks`, `ignore`), hoặc một mục ánh xạ tới primitive (`--primary-700` → `primitive.color.brand.700`), tới vai trò không có trong `tokens/semantic.json` hay `tokens/component.json` (`--foreground` → `semantic.color.text.default`), tới đường dẫn thiếu tiền tố (`--primary` → `color.action.primary.bg`), hoặc một phần tử `tokenSources` khớp file không có đuôi `.css` (`src/theme.ts`)
**When** nạp Token bridge
**Then** lệnh dừng với trạng thái `ERROR`, exit 2, Reason code `TOKEN_BRIDGE_INVALID`, Envelope nêu mục lỗi; Token bridge không có đường nào để tắt Check
**And** story này thêm `TOKEN_BRIDGE_INVALID` vào enum Reason code của `kernel` với `level` `run`, trạng thái `ERROR`, exit 2, và test duyệt enum của Story 1.2a pass

**Given** bốn bản Token bridge cùng ánh xạ `--primary` → `semantic.color.action.primary.bg` và `--chart-1` → `semantic.color.chart.one` cho App scope `web`: bản A có `owner`, `reviewer` khác `owner`, `approvedOn` hợp lệ và `approvedDigest` bằng digest nội dung hiện tại; bản B có `reviewer` trùng `owner`; bản C có `owner`, `reviewer` khác nhau nhưng `approvedOn` để trống; bản D là bản A thêm ánh xạ `--muted` → `semantic.color.bg.subtle` mà không đổi `approvedDigest`
**When** chạy verify trên mã chỉ dùng hai token đó, không có Issue nào khác, không Baseline, không Check tắt, không ngoại lệ (Check contrast chưa có ở story này; Story 7.3a bổ sung ánh xạ đủ vai trò cho fixture này)
**Then** với bản A, Token bridge được coi là đã phê duyệt và hai chỗ dùng token không sinh Issue `FND-001`, nhưng trạng thái là `NO_NEW_ISSUES`, không phải `PASS`: exit 0 (exit 1 với `--release`), `reasonCode` `TOKEN_BRIDGE_ACTIVE`, `conformanceGaps` có đúng một mục `{code: "TOKEN_BRIDGE_ACTIVE", count}` với `count` bằng `bridgedTokenUsageCount` của lượt (số chỗ dùng token đã bridge trong file được kiểm, tối thiểu 1 khi App scope được chọn đang dùng Token bridge)
**And** với bản B, C và D, trạng thái là `NO_NEW_ISSUES`, exit 0 (exit 1 với `--release`), `reasonCode` `TOKEN_BRIDGE_UNAPPROVED` (đứng trước `TOKEN_BRIDGE_ACTIVE` trong thứ tự của Story 3.4a), và `conformanceGaps` có đúng hai mục: `{code: "TOKEN_BRIDGE_UNAPPROVED", count: 1, detail}` và `{code: "TOKEN_BRIDGE_ACTIVE", count}` như bản A, trong đó `count` của mục đầu là số App scope được chọn đang dùng Token bridge chưa phê duyệt, `detail` là `reviewer-equals-owner` (bản B), `missing-approved-on` (bản C) và `approval-stale` (bản D)
**And** `detail` chỉ nhận các giá trị `missing-owner`, `missing-reviewer`, `missing-approved-on`, `reviewer-equals-owner`, `approval-stale` (`approvedDigest` thiếu hoặc khác digest nội dung hiện tại); khi có nhiều lý do thì nối bằng dấu phẩy không khoảng trắng theo đúng thứ tự vừa nêu (file do `init` tạo rồi chỉ thêm ánh xạ cho `missing-owner,missing-reviewer,missing-approved-on,approval-stale`); test enum khẳng định `TOKEN_BRIDGE_UNAPPROVED` và `TOKEN_BRIDGE_ACTIVE` có trong enum của `kernel` với `level` `run` và trạng thái `NO_NEW_ISSUES`; hai mã này do Story 3.4a đăng ký vào enum, story này là nơi đầu tiên phát chúng và không đăng ký lại; `TOKEN_BRIDGE_ACTIVE` được phát cho mọi App scope được chọn đang dùng Token bridge, dù đã ghi phê duyệt hay chưa, và không khoá cấu hình, cờ hay trường nào của Token bridge tắt được nó
**And** `uxui doctor --json` in digest nội dung hiện tại của Token bridge trong trường `tokenBridgeDigest` để người duyệt chép vào `approvedDigest`; giá trị này bằng digest mà verify dùng để so

**Given** repo có `package.json`, `pnpm-lock.yaml`, `package-lock.json` ở gốc và trong workspace, CSS chỉ dùng token `--ds-*` và không có Issue nào
**When** chạy `uxui init --apply` có tạo Token bridge, rồi `uxui verify --scope full --json` và `uxui verify --release --json`
**Then** `init` tạo Token bridge rỗng hợp lệ schema, có khoá `$comment` mô tả cách khai, `owner`, `reviewer`, `approvedOn`, `approvedDigest` để trống, không có ánh xạ nào, là file `seeded`; chạy lại `init` không ghi vào file đó
**And** Token bridge không đang dùng ở App scope nào: cả hai lượt verify trả `PASS`, exit 0, `conformanceGaps` rỗng, `tokenBridgeInUse` rỗng, mà người dùng không phải xoá hay duyệt file đó
**And** hash SHA-256 của mọi file khai báo gói và lockfile trước và sau `init --apply` bằng nhau

**Given** fixture kiểu Chuẩn đích: `packages/ui/src/styles/index.css` (khai trong `tokenSources`) có `--primary-700: 221 83% 33%;` và `--primary: var(--primary-700);`, config Tailwind có `primary: 'hsl(var(--primary) / <alpha-value>)'`, và Token bridge đã phê duyệt ánh xạ `--primary` → `semantic.color.action.primary.bg`, `--chart-1` → `semantic.color.chart.one`
**When** chạy verify trên File UI có `bg-primary`, `text-chart-1`, `color: hsl(var(--primary))`, `color: hsl(var(--primary-700))` và `color: hsl(var(--unmapped))`
**Then** ba cách dùng đầu không có Issue; `var(--primary-700)` (primitive của repo dùng trực tiếp) và `var(--unmapped)` (token chưa bridge) mỗi chỗ có một Issue `FND-001`; cùng mã đó với Token bridge không có ánh xạ nào thì cả năm chỗ dùng token của repo đều có Issue `FND-001`
**And** tập token hợp lệ của mỗi App scope bằng token Framework hợp với token trong ánh xạ hiệu lực của App scope đó
**And** fixture của Story 6.7 được thêm Token bridge đã phê duyệt (có `approvedDigest` khớp) ánh xạ `--primary` và `--chart-1`, để test của 6.7 vẫn khẳng định `bg-primary`, `text-chart-1` không sinh Issue nào; test khác của Epic 6 dùng token của repo không có tiền tố `--ds-` được sửa cùng cách trong story này, và khẳng định trạng thái `PASS` nào của các test đó (nếu có) đổi thành `NO_NEW_ISSUES` với `TOKEN_BRIDGE_ACTIVE`; kết quả verify của hai Reference consumer (chỉ dùng `--ds-*`) không đổi

**Given** Token bridge đang dùng, file `packages/ui/src/styles/index.css` nằm trong `tokenSources` có `--radius: 0.5rem;`, `--primary: var(--primary-700);`, `--background: 210 40% 98%;`, `--brand: var(--ds-primitive-color-brand-700);`, `--accent-x: var(--ds-semantic-color-unknown);`, `--ds-semantic-color-text-primary: #000;` và `.btn { padding: 13px; color: #123456; }`, và file `apps/web/src/app.css` không nằm trong `tokenSources` có `--gap: 13px;`
**When** chạy verify, rồi chạy lại cùng mã với Token bridge không có ánh xạ nào (không đang dùng) nhưng giữ nguyên `tokenSources`
**Then** ở lượt đầu, ba khai báo custom property đầu của file `tokenSources` là định nghĩa token, không sinh Issue giá trị thô hay token chưa bridge; phần miễn chỉ là phép soi giá trị thô của khai báo custom property
**And** `var(--ds-primitive-color-brand-700)` (primitive của Framework) và `var(--ds-semantic-color-unknown)` (token `--ds-*` không tồn tại) mỗi chỗ có Issue `FND-001` như alpha.1; khai báo `--ds-*` vẫn bị báo là ghi đè token dành riêng; `padding: 13px` và `color: #123456` trong cùng file, cùng `--gap: 13px` ở file ngoài `tokenSources`, mỗi chỗ có Issue `FND-001`
**And** ở lượt Token bridge không đang dùng, `tokenSources` không miễn gì: `--radius: 0.5rem;` có Issue `FND-001` như alpha.1
**And** story này thêm vào hàm chọn của `raw-literal-sweep` (Story 6.9b) miễn trừ khai báo custom property trong `tokenSources` của Token bridge đang dùng: ở lượt đầu không có Issue `raw-literal-sweep` nào cho ba khai báo đầu, ở lượt Token bridge không đang dùng thì `--radius: 0.5rem;` chỉ có một Issue (của Check chuyên biệt, sweep không báo trùng); `primary: 'hsl(var(--primary) / <alpha-value>)'` trong cấu hình Tailwind của fixture kiểu Chuẩn đích không có Issue `raw-literal-sweep` (hàm màu dùng token, AD-11)

**Covers:** FR-51 · **Spine:** AD-5, AD-8, AD-9, AD-10, AD-14, AD-22 · **Audit:** TR-06, TR-07, TR-10

### Story 7.1b: State Approved Bridged Tokens in Rule FND-001

As a người bảo trì Framework,
I want văn bản Rule `FND-001`, metadata của Rule, `AGENTS.md`, thân Managed block, Skill và các câu hướng dẫn agent khác nói rõ token khai trong Token bridge đã được phê duyệt là token đã được phê duyệt và không sinh Issue, nhưng repo dùng Token bridge nhận `NO_NEW_ISSUES` chứ không nhận `PASS`, và `NO_NEW_ISSUES`, `PARTIAL` không phải `PASS`,
So that việc công nhận nằm trong chính rulebook, và agent đọc Rule, Skill hay hướng dẫn MCP hiểu giống hệt verifier.

**Acceptance Criteria:**

**Given** nguồn Rule `core/foundations.md` của Framework và mục `FND-001.passWhen` trong `governance/rule-metadata.json` (alpha.1: «No undeclared raw design literal, primitive usage or unknown token in supported CSS adapter; …»)
**When** sửa mục `FND-001` ở cả hai nguồn
**Then** văn bản Rule ghi: token khai trong Token bridge đã được phê duyệt (có người sở hữu, người duyệt khác người sở hữu, ngày duyệt, và digest đã duyệt khớp nội dung hiện tại của Token bridge) và ánh xạ tới vai trò semantic hoặc component cùng kiểu là token đã được phê duyệt; sửa ánh xạ sau khi duyệt làm phê duyệt hết hiệu lực; dùng trực tiếp primitive của Framework hay của repo vẫn vi phạm; Token bridge không miễn accessibility; Token bridge chưa có ánh xạ nào không ảnh hưởng kết quả; và ở phần áp dụng cho repo cũ: «token đã bridge và đã phê duyệt không sinh Issue; repo dùng Token bridge nhận `NO_NEW_ISSUES`, không nhận `PASS`», vì phê duyệt là dữ liệu do repo tự ghi mà Framework không kiểm được ai đã duyệt, và repo chỉ nhận `PASS` khi dùng token của Framework
**And** `passWhen` nêu cùng điều kiện bằng tiếng Anh, coi token trong Token bridge đã phê duyệt là token hợp lệ thay vì «unknown token», và nêu rằng một repo dùng Token bridge nhận tối đa `NO_NEW_ISSUES` (`TOKEN_BRIDGE_ACTIVE`), không nhận `PASS`; mức của `FND-001` vẫn là MUST, và test so mức của mọi Rule trong chỉ mục Rule trước và sau story cho kết quả giống nhau

**Given** `AGENTS.md` của Framework (mục 4 đang đòi `--ds-semantic-*` / `--ds-component-*`, mục 6 chỉ nêu `PASS`, `NOT_RUN`, `UNSUPPORTED`) và hàm dựng thân Managed block do `hosts` giữ (Story 2.1b)
**When** sửa hai nguồn này
**Then** mục 4 của `AGENTS.md` và thân Managed block nêu cùng điều kiện công nhận như `FND-001`, và nêu đúng câu: token đã bridge và đã phê duyệt không sinh Issue; repo dùng Token bridge (đã phê duyệt hay chưa) nhận `NO_NEW_ISSUES`, không nhận `PASS`; chỉ token của Framework mới cho `PASS`; mục 6 của `AGENTS.md` nêu `NO_NEW_ISSUES` và `PARTIAL` không phải `PASS` và phải được báo kèm `conformanceGaps` hoặc phần chưa kiểm
**And** thân Managed block dựng cho mọi tổ hợp Host có câu đó, viết bằng tiếng Anh không có ký tự tiếng Việt có dấu (NFR-7); việc dịch phần còn lại của `AGENTS.md` thuộc Story 8.7

**Given** nguồn Skill trong `tools/build_skills.py` (`uxui-build` đòi cứng `--ds-semantic-*` / `--ds-component-*`; `uxui-verify` mô tả chỉ liệt kê `PASS`, `FAIL`, `NOT_RUN`, `N/A`), mục `invariants` của `workflows/workflow-contracts.json` («Never fabricate PASS; report NOT_RUN or UNSUPPORTED …»), chuỗi `description` của lệnh Gemini trong `tools/build_adapters.py` (dòng 116, «never fabricate PASS») và chuỗi `instructions` của `initialize` trong `uxui_cli/mcp_server.py` (dòng 312)
**When** sửa các nguồn đó và dựng lại bằng generator
**Then** `uxui-build` cho phép dùng token khai trong Token bridge đã phê duyệt bên cạnh `--ds-semantic-*` / `--ds-component-*`, vẫn cấm primitive và literal thô, và nêu rằng token đã bridge và đã phê duyệt không sinh Issue nhưng repo dùng Token bridge nhận `NO_NEW_ISSUES`, không nhận `PASS`; `uxui-verify` liệt kê đủ trạng thái verify của PRD §3, gồm `NO_NEW_ISSUES` và `PARTIAL`, và cấm báo `NO_NEW_ISSUES` hay `PARTIAL` thành `PASS`
**And** câu trong `invariants`, `description` lệnh Gemini và `instructions` của MCP nêu thêm bằng tiếng Anh rằng `NO_NEW_ISSUES` và `PARTIAL` không phải `PASS`, và repo dùng Token bridge nhận `NO_NEW_ISSUES` (`TOKEN_BRIDGE_ACTIVE`), không nhận `PASS`; test của Hợp đồng workflow và test `initialize` của MCP khẳng định câu mới
**And** `skills/uxui-build/SKILL.md`, `skills/uxui-verify/SKILL.md`, `adapters/gemini/commands/uxui/*.toml` và mọi file sinh khác từ cùng nguồn được dựng lại bằng generator, không sửa tay; Projection của hai Skill cài vào Reference consumer bằng `init --apply` có câu mới, viết bằng tiếng Anh

**Given** generator chỉ mục Rule và file sinh đã commit
**When** dựng lại chỉ mục Rule và chạy kiểm drift của CI (AD-15)
**Then** chỉ mục Rule mới có văn bản và `passWhen` của `FND-001` đã sửa, và kiểm drift pass; sửa tay chỉ mục mà không sửa nguồn làm kiểm drift fail

**Given** `uxui context --json` trên Reference consumer
**When** đọc Rule `FND-001` trong kết quả
**Then** kết quả có văn bản đã sửa, lấy từ Runtime đang Pin, gồm câu «repo dùng Token bridge nhận `NO_NEW_ISSUES`, không nhận `PASS`»

**Covers:** FR-51 · **Spine:** AD-15, AD-16, AD-17, AD-22

### Story 7.2: Resolve Consumer Token Values per App Scope

As a người dùng Consumer repo,
I want verify phân giải giá trị thật của token trong repo của tôi theo từng App scope và theme, và từ chối ánh xạ khác kiểu,
So that mọi Check dùng giá trị token (contrast) tính trên đúng giá trị mà người dùng cuối nhìn thấy.

**Acceptance Criteria:**

**Given** facts `custom_property` engine gom từ các file trong `tokenSources` của Token bridge: `packages/ui/src/styles/index.css` (không thuộc App scope nào) khai `--primary-700: 221 83% 33%;` và `--primary: var(--primary-700);` trong `:root`, `apps/customer/src/index.css` (thuộc App scope `customer`) ghi đè `--primary: 142 76% 26%;`
**When** engine gọi `tokens` để phân giải `--primary`
**Then** App scope `web` (không có file `tokenSources` riêng) nhận `hsl(221 83% 33%)`, App scope `customer` nhận `hsl(142 76% 26%)`; khai báo từ file `tokenSources` thuộc App scope đang phân giải thắng khai báo từ file không thuộc App scope nào, file thuộc App scope khác bị bỏ qua, trừ file mà `scopes[i].tokenSources` của chính App scope đó khai tường minh (gói dùng chung trong monorepo; quyết định 2026-12-14), và trong cùng một lớp file đứng sau trong `tokenSources` thắng
**And** `tokens` chỉ nhận facts và Token bridge làm đầu vào, không đọc file nào của Consumer repo (AD-14); giá trị của một vai trò ở một App scope là giá trị đã phân giải của từng token trong ánh xạ hiệu lực trỏ tới vai trò đó
**And** mỗi chỗ dùng token được phân giải qua Token bridge được đếm theo App scope, và Envelope luôn ghi số này trong trường thông tin `bridgedTokenUsageCount` ở mọi trạng thái (bằng 0 khi `PASS`, vì App scope đang dùng Token bridge không bao giờ `PASS`); khi App scope được chọn đang dùng Token bridge, `count` của mục `TOKEN_BRIDGE_ACTIVE` (Story 7.1a) lấy từ số này, tối thiểu 1

**Given** giá trị dạng kênh HSL không bọc `hsl()` (`210 40% 98%`) và giá trị bọc sẵn (`hsl(210 40% 98%)`, `#0f172a`, `oklch(0.6 0.2 250)`)
**When** phân giải
**Then** cả bốn dạng cho ra màu sRGB xác định, có test cho từng dạng

**Given** selector theme trong Token bridge là `.dark`, CSS khai `--background` khác nhau trong `:root` và `.dark`, và file `tokenSources` còn có selector `.dark .print-surface` định nghĩa lại `--background`, `--foreground` (hai biến có trong ánh xạ hiệu lực) mà Token bridge không khai là theme hay density
**When** phân giải theo theme `light` và `dark`
**Then** mỗi theme nhận giá trị của selector tương ứng; theme `dark` không khai lại biến nào thì lấy giá trị `:root`
**And** `tokens` trả kèm danh sách selector chưa khai: mọi selector trong file `tokenSources` của App scope, ngoài `:root` và các selector đã khai trong `themes`/`density`, có định nghĩa lại ít nhất một token thuộc ánh xạ hiệu lực; với fixture này danh sách là đúng `.dark .print-surface`, kèm hai biến bị định nghĩa lại; bỏ `dark` khỏi `themes` thì danh sách có thêm `.dark`

**Given** chuỗi `var()` lồng ba tầng có giá trị dự phòng (`var(--a, var(--b))`), một vòng lặp (`--x: var(--y); --y: var(--x);`) và một biến không được khai ở đâu
**When** phân giải
**Then** chuỗi lồng cho giá trị đúng; vòng lặp và biến thiếu cho kết quả "không phân giải được" kèm lý do, không ném lỗi và không đoán giá trị
**And** story này thêm `TOKEN_UNRESOLVED` vào enum Reason code của `kernel` với `level` `check`, trạng thái `NOT_RUN` ở cấp Check, không mang exit code (AD-5); Check dùng giá trị không phân giải được ghi mã này cho chỗ đó và engine quy lượt kiểm thành `PARTIAL` khi còn File UI được kiểm

**Given** Token bridge khai selector density `@media (pointer: coarse)`, và CSS khai `--row-height` khác nhau ngoài và trong khối media đó
**When** phân giải `--row-height` với density mặc định và với density `coarse`
**Then** mỗi density nhận giá trị riêng của selector tương ứng; density `coarse` không khai lại biến nào thì lấy giá trị mặc định

**Given** Token bridge ánh xạ `--muted-foreground` (giá trị đã phân giải là màu) → `semantic.radius.control` (`$type` `dimension` trong `tokens/semantic.json`), và `--radius` (giá trị `0.5rem`) → `semantic.color.border.divider` (`$type` `color`)
**When** nạp Token bridge và phân giải giá trị
**Then** mỗi mục lệch kiểu làm lệnh dừng với trạng thái `ERROR`, exit 2, Reason code `TOKEN_BRIDGE_INVALID`, Envelope nêu biến, vai trò, `$type` của vai trò và loại giá trị đã phân giải
**And** loại giá trị lấy từ giá trị đã phân giải (`color` cho màu sRGB ở Given thứ hai, `dimension` cho độ dài có đơn vị); token không phân giải được thì không kết luận lệch kiểu mà theo Given thứ tư; ánh xạ `--radius` → `semantic.radius.control` của Story 7.1a vẫn hợp lệ

**Covers:** FR-51 · **Spine:** AD-1, AD-5, AD-10, AD-14 · **Audit:** TR-06, TR-07

### Story 7.3a: Check Contrast on Bridged Tokens

As a người dùng Consumer repo,
I want mọi cặp vai trò chữ/nền của Framework được kiểm contrast trên giá trị token thật của repo, theo từng App scope và theme, và lượt kiểm không bao giờ `PASS` khi còn cặp chưa tính,
So that kết quả verify nói được điều gì đó về tương phản của chính sản phẩm tôi, không chỉ của token Framework.

**Acceptance Criteria:**

**Given** Token bridge của App scope `web` ánh xạ `--foreground` → `semantic.color.text.primary` và `--background` → `semantic.color.bg.page`, hai biến có tỷ lệ contrast 3,2:1 ở theme `dark`
**When** chạy verify
**Then** có Issue của Check `token-contrast` (`ruleId` `A11Y-001`, tầng `static`) nêu App scope `web`, theme `dark`, hai vai trò, hai biến của repo và tỷ lệ `3.2`
**And** `file` của Issue là file khai giá trị `--foreground` cho theme `dark`, `snippet` gồm App scope, theme và hai vai trò (AD-12); Issue có dấu vân tay tính bằng hàm duy nhất của Story 3.7 như mọi Issue khác, và Envelope có trường đếm riêng Issue contrast trên token đã bridge, tách khỏi tổng số Issue
**And** khi một vai trò có nhiều token trong ánh xạ hiệu lực, cặp được tính cho mọi tổ hợp token của hai vai trò và mỗi tổ hợp dưới ngưỡng là một Issue; các Issue cùng `file` và `snippet` phân biệt bằng số thứ tự `snippet` trùng của AD-12, xếp theo vị trí khai báo token chữ trong file

**Given** 91 cặp của `tokens/contrast-pairs.json` trong Runtime, và Token bridge fixture «đủ vai trò» ở App scope `web` với hai theme `light`, `dark`: bảng shadcn của Given kế tiếp cộng ánh xạ cho mọi vai trò còn lại có trong các cặp, dùng biến kiểu Chuẩn đích và ánh xạ nhiều vai trò cho một biến (ví dụ `--ring` → [`semantic.color.focus.ring`, `semantic.color.focus-outer`], `--success` → [`semantic.color.status.success.bg`, `semantic.color.status.success.border`], `--success-foreground` → `semantic.color.status.success.fg`, `--chart-1` … `--chart-4` → `semantic.color.chart.one` … `semantic.color.chart.four`, `--button-hover-bg` → `semantic.color.action.primary.hover`, `--muted-foreground` → [`semantic.color.text.muted`, `semantic.color.text.secondary`]), với giá trị đạt ngưỡng
**When** Check chạy
**Then** tập vai trò bắt buộc của mọi App scope đang dùng Token bridge là mọi vai trò có trong các cặp contrast của Runtime (54 vai trò ở dữ liệu hiện tại; test tính tập này từ file chứ không chép cứng), không phụ thuộc Profile, và cấu hình hay Token bridge không thu hẹp được tập này; test khẳng định tập vai trò của fixture chứa trọn tập đó
**And** Envelope ghi `contrastPairsEvaluated` = 182 và `contrastPairsNotEvaluated` = 0 (91 cặp cho mỗi theme), tổng hai trường luôn bằng 91 nhân số tổ hợp (App scope đang dùng Token bridge, theme), và Check `token-contrast` của `web` có trạng thái chạy xong không Issue
**And** ngưỡng là `minimum` của từng cặp trong Runtime (4.5 cho chữ thường, 3 cho chữ lớn và thành phần giao diện); `checks.token-contrast` chỉ nâng được ngưỡng, giá trị thấp hơn `minimum` của cặp cho trạng thái `ERROR`, exit 2, Reason code `CONFIG_INVALID`

**Given** Token bridge fixture «bảng shadcn» ở App scope `web` (theme `light`, `dark`), App scope `admin` không đang dùng Token bridge: `--background` → `semantic.color.bg.page`, `--card` → `semantic.color.bg.surface`, `--popover` → `semantic.color.bg.elevated`, `--muted` → `semantic.color.bg.subtle`, `--foreground`, `--card-foreground`, `--popover-foreground`, `--accent-foreground` → `semantic.color.text.primary`, `--muted-foreground` → `semantic.color.text.muted`, `--primary` → `semantic.color.action.primary.bg`, `--primary-foreground` → `semantic.color.action.primary.fg`, `--secondary` → `semantic.color.action.secondary.bg`, `--secondary-foreground` → `semantic.color.action.secondary.fg`, `--destructive` → `semantic.color.action.danger.bg`, `--destructive-foreground` → `semantic.color.action.danger.fg`, `--input` → `semantic.color.border.control`, `--ring` → `semantic.color.focus.ring`, `--border` → `semantic.color.border.divider`, `--accent` → `semantic.color.bg.hover` (15 vai trò có trong cặp), mọi cặp được tính đều đạt ngưỡng, không Issue nào khác
**When** chạy verify và `uxui doctor --json`
**Then** đúng 24 cặp mỗi theme có đủ hai vai trò: Envelope ghi `contrastPairsEvaluated` = 48 và `contrastPairsNotEvaluated` = 134; Check `token-contrast` của `web` ghi `NOT_RUN` với Reason code `TOKEN_ROLE_UNMAPPED` và danh sách 39 vai trò còn thiếu; các cặp có đủ hai vai trò vẫn được tính và không cặp nào được tính bằng giá trị token Framework
**And** lượt kiểm là `PARTIAL` (exit 0, exit 3 với `--release`), không bao giờ `PASS`; cặp nào có token `TOKEN_UNRESOLVED` (Story 7.2) cũng được đếm trong `contrastPairsNotEvaluated` và cũng làm lượt cao nhất là `PARTIAL`
**And** Envelope của `doctor` liệt kê đúng 39 vai trò đó dưới App scope `web` và không liệt kê gì cho `admin`; story này thêm `TOKEN_ROLE_UNMAPPED` vào enum Reason code của `kernel` với `level` `check`, trạng thái `NOT_RUN` ở cấp Check, không mang exit code (AD-5)

**Given** Token bridge fixture «đủ vai trò» của Given thứ hai, và file `tokenSources` có selector `.dark .print-surface` định nghĩa lại `--background` mà không được khai là theme hay density (danh sách selector chưa khai của Story 7.2)
**When** chạy verify, rồi chạy lại sau khi bỏ `dark` khỏi `themes` của Token bridge (CSS vẫn có `.dark`)
**Then** ở cả hai lượt, Check `token-contrast` của App scope đó ghi `NOT_RUN` với Reason code `TOKEN_THEME_UNDECLARED`, Envelope nêu từng selector chưa khai và biến bị định nghĩa lại, lượt kiểm là `PARTIAL`, không `PASS`
**And** khai `.dark .print-surface` thành một theme trong `themes` (và giữ `dark`) thì mã này biến mất và cặp được tính thêm cho theme đó; story này thêm `TOKEN_THEME_UNDECLARED` vào enum Reason code của `kernel` với `level` `check`, trạng thái `NOT_RUN` ở cấp Check, không mang exit code

**Given** Consumer repo chỉ dùng token `--ds-*`, có Token bridge rỗng do `init` tạo
**When** chạy verify
**Then** Check `token-contrast` không chạy trên Token bridge của App scope nào: `checksNotApplicable` có mục `{checkId: "token-contrast", reason: "token-bridge-not-in-use"}`, không có `TOKEN_ROLE_UNMAPPED`, `contrastPairsEvaluated` và `contrastPairsNotEvaluated` bằng 0, và trạng thái là `PASS` khi không có Issue nào khác

**Given** test của Story 7.1a dùng Token bridge chỉ ánh xạ `--primary` và `--chart-1`
**When** chạy bộ test sau story này
**Then** fixture của các test đó được bổ sung ánh xạ của fixture «đủ vai trò», với giá trị đạt ngưỡng và `approvedDigest` tính lại cho bản đã phê duyệt, trong chính story này
**And** mọi khẳng định của các test đó giữ nguyên kết quả: bản A vẫn `NO_NEW_ISSUES` với `TOKEN_BRIDGE_ACTIVE`, và khẳng định thêm `contrastPairsNotEvaluated` = 0; không test nào của Epic 7 khẳng định `PASS` trên App scope đang dùng Token bridge

**Covers:** FR-51, FR-57 · **Spine:** AD-5, AD-10, AD-12, AD-14 · **Audit:** TR-06

### Story 7.3b: Check Contrast Within One Element or Rule

As a người dùng Consumer repo,
I want màu chữ và màu nền của class Tailwind trên cùng một phần tử, và của khai báo `color`/`background-color` trong cùng một rule CSS, kể cả hệ số độ mờ, được kiểm contrast trên giá trị token đã bridge hoặc token `--ds-*` của Framework, ở mọi App scope,
So that chữ `text-foreground/50` nhạt trên nền thật bị bắt, không chỉ cặp vai trò trong file token.

**Acceptance Criteria:**

**Given** file `.tsx` của App scope `web` (Token bridge đang dùng, ánh xạ `--foreground` → `semantic.color.text.primary`, `--background` → `semantic.color.bg.page`) có `<p className="text-foreground/50 bg-background">`, và facts `class_token` mang `elementId` và `alpha` theo Epic 6 (AD-10)
**When** chạy verify
**Then** Check `class-contrast` (`ruleId` `A11Y-001`, loại facts `class_token`, tầng `static`) trộn màu chữ với hệ số `0.5` lên màu nền trước khi tính, và nếu tỷ lệ sau khi trộn dưới ngưỡng ở một theme thì có Issue nêu App scope, theme, hai class và tỷ lệ sau khi trộn
**And** `file` của Issue là file `.tsx`, `snippet` là `snippet` của fact `class_token` mang màu chữ (AD-12); Issue được đếm vào trường đếm riêng Issue contrast của Story 7.3a

**Given** cùng file có `<div className="bg-primary"><span className="text-foreground/50">…</span></div>` và `<p className="text-muted-foreground bg-background/80">`
**When** Check chạy
**Then** chỉ class trên cùng `elementId` được ghép: màu chữ của `span` không ghép với `bg-primary` của phần tử cha mà được so với giá trị vai trò `semantic.color.bg.page` của App scope; màu nền có hệ số độ mờ (`bg-background/80`) được trộn lên `semantic.color.bg.page` trước khi so

**Given** file `apps/web/src/app.css` của App scope `web` có rule `.note { color: hsl(var(--muted-foreground) / 0.5); background-color: hsl(var(--muted)); }` và rule `.hint { color: hsl(var(--muted-foreground)); }`, hai biến đều có trong ánh xạ hiệu lực
**When** chạy verify
**Then** Check `declaration-contrast` (`ruleId` `A11Y-001`, loại facts `declaration`, tầng `static`) ghép `color` và `background-color` trong cùng một rule (cùng khối selector) như class trên cùng phần tử: `.note` trộn màu chữ hệ số `0.5` lên nền của chính rule rồi tính; `.hint` không có nền trong rule nên được so với `semantic.color.bg.page`
**And** tỷ lệ dưới ngưỡng ở một theme cho Issue có `file` là file `.css`, `snippet` là `snippet` của fact khai báo `color` (AD-12), được đếm vào trường đếm riêng Issue contrast; khai báo dùng giá trị thô (không qua token đã bridge hay token `--ds-*` của Framework) thì không thuộc Check này (giá trị thô đã có Issue `FND-001`)

**Given** `<p className="text-foreground/50 bg-background">`, một phần tử dùng class màu không phân giải được (`text-brand-ink` không có trong ánh xạ hiệu lực hay token Framework và không sinh Issue nào khác), và cấu hình `checks.class-contrast.minimum`
**When** Check chạy
**Then** ngưỡng của `class-contrast` và `declaration-contrast` là `minimum` của cặp vai trò chữ/nền tương ứng trong `tokens/contrast-pairs.json` của Runtime (vai trò của token đã bridge lấy từ ánh xạ hiệu lực, token `--ds-*` quy thẳng về vai trò của nó); khi hai vai trò không tạo thành cặp nào trong file đó thì ngưỡng là 4.5 (ngưỡng chữ thường, vì Check không biết cỡ chữ); `checks.<checkId>.minimum` khai hướng `min` và chỉ nâng được ngưỡng, giá trị dưới ngưỡng mặc định cho trạng thái `ERROR`, exit 2, Reason code `CONFIG_INVALID`
**And** chỗ có màu không phân giải được không được bỏ qua: nó được đếm trong `classContrastNotEvaluated` của Envelope, Check của App scope đó ghi `NOT_RUN` với `TOKEN_UNRESOLVED`, và lượt kiểm cao nhất là `PARTIAL`
**And** `class-contrast` và `declaration-contrast` chạy ở MỌI App scope, kể cả App scope chỉ dùng token `--ds-*` của Framework (AD-14); chỉ `token-contrast` nằm trong `checksNotApplicable` với `{checkId: "token-contrast", reason: "token-bridge-not-in-use"}` (định dạng của Story 3.6) khi App scope không đang dùng Token bridge; hai Check theo chỗ dùng không bao giờ mang `reason` `token-bridge-not-in-use`

**Given** hai phần tử khác nhau trong cùng một file `.tsx` có cùng chuỗi class `text-foreground/50 bg-background`, dưới ngưỡng ở cả `light` và `dark`
**When** tính dấu vân tay
**Then** có đúng hai Issue, mỗi phần tử một Issue nêu mọi theme dưới ngưỡng và tỷ lệ thấp nhất; hai dấu vân tay khác nhau nhờ số thứ tự `snippet` trùng của AD-12, và chèn 10 dòng trống lên đầu file không đổi hai dấu vân tay
**And** cùng chuỗi class ở một file `.tsx` khác cho Issue có `file` khác và dấu vân tay khác

**Given** bản sao một Reference consumer chỉ dùng token `--ds-*` (Token bridge rỗng do `init` tạo, không đang dùng), thêm một File UI có phần tử mang class chữ hệ số độ mờ `/50` trỏ tới `--ds-semantic-color-text-primary` và class nền trỏ tới `--ds-semantic-color-bg-page` (qua preset Tailwind của Story 6.8), tỷ lệ sau khi trộn dưới ngưỡng
**When** chạy `uxui verify --json`
**Then** có Issue của Check `class-contrast` (`ruleId` `A11Y-001`) cho phần tử đó, trạng thái `FAIL`, exit 1; `checksRun` có `class-contrast` và `declaration-contrast`, còn `checksNotApplicable` chỉ có mục `token-contrast` với `reason` `token-bridge-not-in-use`
**And** bỏ hệ số `/50` thì không có Issue contrast và lượt trả `PASS` khi không có Issue nào khác

**Covers:** FR-57 · **Spine:** AD-5, AD-9, AD-10, AD-12, AD-14 · **Audit:** TR-06

### Story 7.4: Record a Baseline Through the Write Pipeline

As a người dùng Consumer repo,
I want ghi lại toàn bộ Issue hiện có thành Baseline bằng một Lệnh ghi an toàn,
So that tôi bắt đầu dùng verify trên repo đang chạy mà không phải sửa hàng nghìn vi phạm cũ.

**Acceptance Criteria:**

**Given** hàm dấu vân tay duy nhất của `verify` (story 3.7) và Issue sinh từ facts JSX/TSX (Epic 6)
**When** tính dấu vân tay cho Issue của file `.tsx` có xuống dòng `\r\n` và đường dẫn có dấu tiếng Việt
**Then** Baseline dùng đúng hàm đó, không có hàm thứ hai; cùng Issue cho cùng dấu vân tay trên Linux, macOS và Windows

**Given** project có Issue và có một ngoại lệ còn hạn
**When** chạy `uxui baseline --dry-run --json`
**Then** kế hoạch nêu file Baseline (theo `paths.baseline`) và số mục sẽ ghi, tổng và theo từng App scope (gán bằng engine theo đường dẫn file của Issue, mục không thuộc app nào trong phạm vi ghi riêng ở phần chung AD-13); lần ghi đầu lấy tất cả Issue sau khi lọc ngoại lệ trừ Issue không được phép vào Baseline; Issue `EXCEPTION_EXPIRED` và Issue do tier strict từ chối ngoại lệ đã áp không có trong danh sách
**And** không byte nào được ghi

**Given** cùng project
**When** chạy `uxui baseline --apply`
**Then** `cli` lấy nội dung Baseline từ hàm thuần của `verify` rồi giao cho planner của `lifecycle` (AD-6); Baseline là Managed file với nguồn là lệnh `baseline`
**And** mỗi mục lưu đủ đầu vào của dấu vân tay (gồm `file`), phiên bản công thức và giá trị băm; file theo quy ước JSON của spine và không chứa thời điểm chạy

**Given** người dùng sửa tay file Baseline
**When** chạy lại `uxui baseline --apply`
**Then** lệnh dừng với exit 4, Reason code `MODIFIED_MANAGED_FILE`, file sửa tay còn nguyên

**Given** lệnh `uxui baseline --apply` chạy hai lần liên tiếp trên mã không đổi
**When** so hai file Baseline
**Then** hai file giống hệt từng byte

**Given** file Baseline thật do lệnh trên ghi và một bản sai schema (thiếu trường phiên bản công thức)
**When** test kiểm hai file bằng JSON Schema
**Then** file Baseline có trường phiên bản schema và JSON Schema do `verify` giữ; file thật hợp lệ, bản sai bị từ chối với trạng thái `ERROR`, exit 2, Reason code `BASELINE_INVALID` khi verify nạp nó
**And** story này thêm `BASELINE_INVALID` vào enum Reason code của `kernel` với `level` `run`, trạng thái `ERROR`, exit 2

**Covers:** FR-52 · **Spine:** AD-6, AD-8, AD-10, AD-12, AD-22 · **Audit:** TR-13

### Story 7.5a: Filter Verify Results Through the Baseline

As a agent lập trình,
I want verify chỉ FAIL với Issue không có trong Baseline, Baseline chỉ co lại khi cập nhật, và Baseline sai cấu trúc hoặc sai dấu vân tay không lọc được Issue nào,
So that tôi sửa đúng vi phạm mình vừa thêm mà không bị kéo vào sửa mã cũ.

**Acceptance Criteria:**

**Given** project đã ghi Baseline, trong đó có Issue contrast tại chỗ dùng token Framework của Story 7.3b, không dùng Token bridge và không có khoảng miễn khác, và mã không đổi
**When** chạy `uxui verify --scope full --json`, rồi chèn 10 dòng trống lên đầu một file có Issue trong Baseline và chạy lại, rồi chạy `uxui verify --release --json`
**Then** hai lượt đầu có trạng thái `NO_NEW_ISSUES`, exit 0, `reasonCode` `BASELINE_NOT_EMPTY`, và `baselinedIssueCount` của Envelope (story 3.6) bằng số Issue đã được Baseline lọc; trường đếm riêng Issue contrast vẫn nêu số Issue contrast; lượt `--release` có trạng thái `NO_NEW_ISSUES` (không phải `PARTIAL`), exit 1
**And** `conformanceGaps` có mục `{code: "BASELINE_NOT_EMPTY", count}` không có `detail`, với `count` là số mục Baseline thuộc các App scope được chọn cộng mục chung AD-13 (mỗi mục quy về App scope bằng phép gán của engine trên `file` lưu trong mục); test enum khẳng định `BASELINE_NOT_EMPTY` có trong enum của `kernel` với `level` `run` và trạng thái `NO_NEW_ISSUES`, mã này do Story 3.4a đăng ký vào enum, story này là nơi đầu tiên phát nó
**And** lưu SARIF trước khi ghi Baseline (Story 3.7), rồi so `partialFingerprints` của Issue khi còn được báo với dấu vân tay ghi trong Baseline. Sau khi lọc, không đòi Issue đã được lọc còn trong danh sách Issue mới của SARIF
**And** lặp riêng với Issue contrast theo vai trò của 7.3a, bridge đã duyệt, đủ vai trò, không còn phần chưa kiểm. Có cả `TOKEN_BRIDGE_ACTIVE` và `BASELINE_NOT_EMPTY`, `reasonCode` là `TOKEN_BRIDGE_ACTIVE` theo thứ tự 3.4a. Đổi riêng giá trị token khiến contrast đạt phải làm Issue cũ biến mất khi cập nhật Baseline, kể cả khi cache nóng.

**Given** một file đã có Issue trong Baseline
**When** thêm một màu thô mới vào file đó rồi chạy verify
**Then** trạng thái là `FAIL` với đúng một Issue, là Issue mới; Issue cũ của file vẫn được lọc
**And** `conformanceGaps` của lượt `FAIL` này vẫn có mục `BASELINE_NOT_EMPTY` với cùng `count`

**Given** một Issue trong Baseline đã được sửa trong mã
**When** chạy `uxui baseline --apply`
**Then** mục đó bị bỏ khỏi Baseline, và kế hoạch chỉ có mục bị bỏ, không có mục thêm
**And** khi mã có Issue mới, `uxui baseline --apply` không thêm Issue mới vào Baseline; chỉ `uxui baseline --rewrite --apply` ghi lại toàn bộ, và kế hoạch dry-run của nó nêu số mục thêm và bỏ

**Given** ba bản Baseline sửa tay: bản E đổi `file` của một mục sang đường dẫn ngoài App scope được chọn nhưng giữ giá trị băm của Issue thật; bản F giữ đầu vào nhưng đổi giá trị băm; bản G hợp lệ schema, mọi băm khớp đầu vào, chỉ có một mục khớp đúng Issue duy nhất của `web` và không có khoảng miễn khác
**When** chạy `uxui verify --scope full --app-scope web --json` trên mỗi bản
**Then** verify tính lại băm từ đầu vào lưu trong từng mục; bản E (băm lưu khác băm tính từ đầu vào đã sửa) và bản F cho trạng thái `ERROR`, exit 2, Reason code `BASELINE_INVALID`, Envelope nêu mục lệch
**And** bộ lọc chỉ khớp một Issue khi cả `file` lưu lẫn giá trị băm trùng Issue đó; test khẳng định mọi lượt có `baselinedIssueCount` > 0 đều có mục `BASELINE_NOT_EMPTY` với `count` ≥ 1, nên không có lượt nào vừa lọc Issue vừa `PASS`
**And** G cho `NO_NEW_ISSUES` với `BASELINE_NOT_EMPTY`, không thể chứng minh ai sửa bằng băm tự khai. Chạy `baseline --apply` trên file đã lệch Ownership manifest vẫn bị chặn theo 7.4. Một mục từ `lib/colors.ts` ngoài mọi app được đếm một lần ở phần chung và luôn sinh `BASELINE_NOT_EMPTY` nếu được lọc, cả khi chọn riêng `web`.

**Given** Baseline có 500 mục thuộc App scope `web`, không mục nào thuộc App scope `admin`, và không có khoảng miễn nào khác
**When** sửa một file của `web` mà không thêm Issue rồi chạy `uxui verify --scope changed --json`, stage file đó rồi chạy `uxui verify --scope staged --json`, và chạy `uxui verify --scope full --app-scope admin --json`
**Then** hai lượt đầu có trạng thái `NO_NEW_ISSUES` với `BASELINE_NOT_EMPTY` `count` 500, dù file được kiểm không có mục Baseline nào; khoảng miễn tính theo App scope được chọn, không theo Scope file
**And** lượt chỉ chọn `admin` (App scope không có ánh xạ Token bridge nào) trả `PASS`, `conformanceGaps` rỗng

**Given** Baseline khác rỗng, không có Issue mới, và một File UI `UNSUPPORTED` trong App scope được chọn trong khi File UI khác vẫn được kiểm (một file là đủ: không có ngưỡng tỷ lệ `UNSUPPORTED`)
**When** chạy `uxui verify --release --json`
**Then** trạng thái là `PARTIAL`, exit 3: `PARTIAL` thắng `NO_NEW_ISSUES` theo thứ tự gộp
**And** `reasonCode` là mã của phần chưa kiểm (`UNSUPPORTED_SOURCE_FILE`), không phải `BASELINE_NOT_EMPTY` (AD-5); `conformanceGaps` vẫn có `BASELINE_NOT_EMPTY`, và `reasonCodes` có cả `UNSUPPORTED_SOURCE_FILE` lẫn `BASELINE_NOT_EMPTY`

**Covers:** FR-52 · **Spine:** AD-5, AD-10, AD-12, AD-13 · **Audit:** TR-13

### Story 7.5b: Block Every Shortcut to PASS

As a người rà soát,
I want không cờ, cấu hình, Token bridge, ngoại lệ hay phần chưa kiểm nào cho ra `PASS`, và đường duy nhất về `PASS` cho repo đang dùng Token bridge là chuyển hẳn sang token của Framework,
So that `PASS` chỉ có một nghĩa ở mọi repo và mọi chế độ: mọi Check tầng `static` áp dụng cho các App scope được chọn đã chạy trên mọi File UI trong phạm vi, không có Issue và không có khoảng miễn nào; `PASS` không nói gì về Rule chưa có Check tầng `static`, và Envelope ghi số Rule đó trong `rulesNotStaticallyChecked`.

**Acceptance Criteria:**

**Given** fixture có Baseline đã co về rỗng sau khi sửa hết Issue, không Check nào tắt bằng cấu hình, không ngoại lệ nào, cấu hình là `design.config.json` ở gốc project, Token bridge đã phê duyệt (`approvedDigest` khớp) ánh xạ fixture «đủ 54 vai trò» của Story 7.3a ở hai theme `light`, `dark`, không selector chưa khai, mọi cặp contrast đạt ngưỡng, mọi chỗ ghép trên một phần tử hay một rule đạt ngưỡng, và không khoảng miễn nào khác
**When** chạy `uxui verify --scope full --json` và `uxui verify --release --json`
**Then** cả hai lượt trả `NO_NEW_ISSUES`, không phải `PASS`: `reasonCode` `TOKEN_BRIDGE_ACTIVE`, `conformanceGaps` có đúng một mục `{code: "TOKEN_BRIDGE_ACTIVE", count}` với `count` bằng `bridgedTokenUsageCount` (khác 0), lượt thường exit 0 và lượt `--release` exit 1; `contrastPairsEvaluated` = 182, `contrastPairsNotEvaluated` = 0, `classContrastNotEvaluated` = 0, không Issue `FND-001` nào cho token đã bridge, và `rulesNotStaticallyChecked` được ghi
**And** từ fixture đó, mỗi biến thể sau chạy riêng: đặt `reviewer` trùng `owner` → `NO_NEW_ISSUES`, `reasonCode` `TOKEN_BRIDGE_UNAPPROVED`, `conformanceGaps` có đúng `{code: "TOKEN_BRIDGE_UNAPPROVED", count: 1, detail: "reviewer-equals-owner"}` và mục `TOKEN_BRIDGE_ACTIVE`, `--release` exit 1; thêm một ánh xạ mà không đổi `approvedDigest` → `NO_NEW_ISSUES` với `detail` `approval-stale`; bỏ ánh xạ của `--ring` (fixture không dùng `--ring` ở File UI) rồi cập nhật `approvedDigest` → `PARTIAL` với `TOKEN_ROLE_UNMAPPED` và `contrastPairsNotEvaluated` = 18; bỏ `dark` khỏi `themes` rồi cập nhật `approvedDigest` → `PARTIAL` với `TOKEN_THEME_UNDECLARED`; không biến thể nào trả `PASS`
**And** đường duy nhất về `PASS` được test: cùng fixture sau khi App scope bỏ hết ánh xạ (Token bridge còn file nhưng không đang dùng) và mọi chỗ dùng token của repo được thay bằng token `--ds-*` của Framework (qua preset Tailwind của Story 6.8) → cả hai lượt trả `PASS`, exit 0, `conformanceGaps` rỗng, `tokenBridgeInUse` rỗng, `bridgedTokenUsageCount` = 0, và `checksNotApplicable` có `{checkId: "token-contrast", reason: "token-bridge-not-in-use"}`

**Given** test thuộc tính trên mọi Envelope verify mà bộ test của Epic 5, 6 và 7 sinh ra
**When** test duyệt các Envelope có trạng thái `PASS`
**Then** mỗi Envelope đó có `conformanceGaps` rỗng, `tokenBridgeInUse` rỗng, `bridgedTokenUsageCount` = 0, `contrastPairsNotEvaluated` = 0, `classContrastNotEvaluated` = 0, `partiallyCheckedFiles` = 0, `unanalyzedClassExpressions` = 0, `uncoveredUiFileCount` = 0, `outOfScopeAppScopes` rỗng, `scope` là `full`, không có `UNSUPPORTED` nào, không có Check `NOT_RUN` nào, không file nào mang trạng thái file `NOT_RUN` (ví dụ `ADAPTER_DEPENDENCY_MISSING`), không mục `appScopes[i].status` nào khác `PASS` hay `N/A`, và `reasonCodes` không chứa `TOKEN_ROLE_UNMAPPED`, `TOKEN_THEME_UNDECLARED`, `TOKEN_UNRESOLVED`, `PARSE_ERROR_RECOVERED`, `CLASS_EXPRESSION_UNANALYZED`, `TAILWIND_CLASS_UNRESOLVED`, `TAILWIND_CONFIG_UNRESOLVED`
**And** test fail nếu có Envelope `PASS` vi phạm một điều trên, fail nếu có Envelope `PASS` mà App scope được chọn nào có ánh xạ hiệu lực trong Token bridge, và fail nếu có Envelope ở bất kỳ trạng thái nào có `appScopes[i].status` = `PASS` trong khi trạng thái lượt không phải `PASS` (AD-5); các Envelope của Story 5.4 thoả test này vì lượt `--app-scope admin` trên fixture có `legacy` là `NO_NEW_ISSUES`, còn lượt `PASS` của 5.4 chạy trên fixture sạch có `uncoveredUiFileCount` = 0
**And** `--scope changed` trên fixture Token bridge đã phê duyệt của AC đầu, khi file thay đổi duy nhất không dùng token đã bridge, vẫn trả `NO_NEW_ISSUES`, không `PASS`: `bridgedTokenUsageCount` của lượt có thể bằng 0 nhưng mục `TOKEN_BRIDGE_ACTIVE` có `count` = 1 (tối thiểu 1, Story 7.1a), vì khoảng miễn tính theo App scope được chọn chứ không theo Scope file (AD-5)

**Given** fixture có nhiều App scope, trong đó MỌI App scope đều mang khoảng miễn đang xét, chạy lần lượt cho từng mã trong bảy mã khoảng miễn `EXTERNAL_CONFIG`, `CHECKS_DISABLED`, `SCOPE_EXCLUDED`, `TOKEN_BRIDGE_UNAPPROVED`, `TOKEN_BRIDGE_ACTIVE`, `BASELINE_NOT_EMPTY`, `EXCEPTIONS_ACTIVE` (cả bảy do Story 3.4a đăng ký vào enum)
**When** chạy verify với từng cờ CLI của `uxui verify`, với cấu hình có từng khoá của schema `config` ở giá trị khác mặc định, với `--config` trỏ tới bản cấu hình đã đổi đặt ở bất kỳ đâu khác `<gốc project>/design.config.json` (trong hay ngoài repo), và với Token bridge có từng khoá của schema Token bridge (test duyệt toàn bộ cờ và khoá)
**Then** không tổ hợp nào trả `PASS`; trạng thái tốt nhất là `NO_NEW_ISSUES`; khoá tham số Check hay adapter nới hơn mặc định cho `ERROR`, exit 2, `CONFIG_INVALID` (Story 5.5); `--config` khác file ở gốc project luôn thêm `EXTERNAL_CONFIG` (Story 5.7); `--release` kèm `--app-scope`, `--scope changed`, `--scope staged` hay `--project` trỏ vào thư mục con của gốc git cho `ERROR`, exit 2, `INVALID_SCOPE` (Story 3.4a, 5.4); `--scope changed`/`staged` không kèm `--release` cho tốt nhất `NO_NEW_ISSUES` với `SCOPE_EXCLUDED` `partial-scope` (Story 3.5)
**And** mọi cách định phạm vi làm File UI của project không được kiểm đều không phải ngoại trừ: khai một App scope `inScope: false`, thu hẹp `sourceRoots` hay `scopes[i].sourceRoots` để File UI nằm ngoài mọi `sourceRoots`, thêm vào `excludeGlobs` một glob khớp ít nhất một File UI, hay đặt File UI dưới `generatedRoots` đều làm mọi lượt, toàn repo hay `--app-scope` không kèm `--release`, mang thêm `SCOPE_EXCLUDED` với `count` = `uncoveredUiFileCount` của lượt toàn repo (Story 5.4, 6.2) và không bao giờ `PASS`; tổ hợp khoá + cờ được test riêng: thu hẹp `scopes[i].sourceRoots` của một App scope rồi chạy `--app-scope` cho chính App scope đó và cho App scope khác đều cho `NO_NEW_ISSUES` với `SCOPE_EXCLUDED`; fixture nhận diện `saas-erp-crm` mà cấu hình khai `profiles: ["landing-content"]` cho đúng kết quả như khi không khai `profiles`, vì verify không phụ thuộc Profile (AD-9, Story 5.4); ngoại trừ có chủ đích chỉ còn glob loại file test/story mặc định của Framework; khi khai báo của repo loại hết File UI và sweep không có Issue mới, lượt `full` là `NOT_RUN` với `NO_SUPPORTED_FILES` (Story 3.4a, 6.2); không cách nào cho `PASS`, và test khẳng định từng kết quả này

**Given** fixture xuất phát `PASS`: một App scope chỉ dùng token `--ds-*` của Framework, Token bridge rỗng, không khoảng miễn nào, lượt `uxui verify --scope full --json` và `--release` đều `PASS`; biến thể «bẩn» thêm một màu thô `color: #123456` vào một file `.css` (một Issue) và một file `src/widget.vue` (không có Source adapter); các biến thể bẩn thêm, mỗi cái chạy riêng: `src/theme.tsx` dùng `bg-brand` với `theme.extend.colors.brand: '#ff0000'` trong `tailwind.config.js` cùng một cấu hình mồi `tailwind.uxui.js` khai `brand` bằng `var(--ds-…)`; `src/page.tsx` có `className="bg-[#123456]"`; `src/card.tsx` có `<Box sx={{ color: '#ff0000' }} />`; `lib/card-sx.ts` ngoài `sourceRoots` có `export const cardSx = { color: '#ff0000' }`; `<Box sx={{ color: 'crimson' }} />`; `<Box sx={{ color: BRAND }} />` với `BRAND` dựng bằng template có biểu thức xen chưa biết, không có màu thô tĩnh; và một vi phạm của Check tầng `static` trong registry test gắn Rule chỉ thuộc Profile `saas-erp-crm`, đặt trong một App scope được nhận diện Profile khác
**When** chạy verify trên biến thể «bẩn», trên biến thể chỉ có Issue và trên biến thể chỉ có file `.vue`, mỗi lần bật riêng từng cờ CLI của `uxui verify`, từng khoá của schema `config` ở giá trị khác mặc định, `--config` trỏ tới bản cấu hình đã đổi ở đường dẫn khác file ở gốc project, và từng khoá của schema Token bridge (danh sách cờ và khoá đọc từ bộ phân tích tham số và từ các JSON Schema, không chép tay, nên cờ hay khoá thêm sau tự vào test)
**Then** không tổ hợp nào trả `PASS`: Issue còn thấy thì `FAIL`; loại File UI bằng cấu hình vẫn có `SCOPE_EXCLUDED` và màu thô tĩnh trong file đó vẫn cho `FAIL` qua sweep nếu Check này bật và chưa có Baseline hay ngoại lệ áp dụng; biến thể Tailwind mồi, `sx`, `crimson` và file `.ts` cho `FAIL` qua `raw-literal-sweep` (Story 6.9b), và biến thể `BRAND` cho `PARTIAL` với `CLASS_EXPRESSION_UNANALYZED`, đều với mọi giá trị của `adapterOptions.tailwind.configPath`, `sourceRoots` và `excludeGlobs`; biến thể Check của Profile `saas-erp-crm` cho `FAIL` với mọi giá trị của `profiles`; file `.vue` còn trong phạm vi thì `PARTIAL` khi còn File UI được kiểm và không có Issue mới, `FAIL` khi còn Issue mới; khoá nới hơn mặc định thì `ERROR`, exit 2, `CONFIG_INVALID`
**And** tách cờ chọn chế độ như `--package` khỏi phép kiểm Consumer. Với tổ hợp không hợp lệ kiểm đúng lỗi trước khi xét kết quả Check. Với Check bị tắt hợp lệ kiểm khoảng miễn và kết quả của các Check còn chạy. Giá trị của mỗi cờ CLI lấy từ một bảng trong test, đọc danh sách cờ từ bộ phân tích tham số và fail, nêu tên cờ, khi một cờ không có mục: `--project` (gốc git; và thư mục con `apps/sub` là một project riêng có `design.config.json` của nó và bản sao của mọi file bẩn: không `--release` thì kết quả như trên, kèm `--release` thì `INVALID_SCOPE`), `--scope` (`full`; `changed` và `staged` với file có Issue mới được đổi hay được stage cho `FAIL`, chỉ có phần chưa kiểm và một file sạch được kiểm thì `PARTIAL`; chỉ đổi file sạch cho `NO_NEW_ISSUES` với `partial-scope`), `--base` (một mốc hợp lệ khác mặc định), `--app-scope` (từng App scope của fixture), `--format` (`json` và `sarif`; với SARIF, trạng thái đọc từ `runs[0].invocations[0].properties`), `--config` (bản sao ở đường dẫn khác), `--redact-paths` và `--release`
**And** test fail và nêu tên cờ hay khoá khi một tổ hợp cho `PASS`, nên một khoá hay cờ mới giấu được Issue hay file chưa kiểm bị bắt ngay trong repo xuất phát sạch (rủi ro `F14` của lượt soát cuối)
**And** «giá trị khác mặc định» của mỗi khoá, ở nhóm này và nhóm trước, lấy từ một bảng trong test ánh xạ từng đường dẫn khoá của schema `config` và schema Token bridge (kể cả khoá mảng glob, enum, object lồng như `scopes[i].*`, `adapterOptions.<adapterId>.*`, `checks.<checkId>.*`) tới ít nhất một giá trị khác mặc định hợp lệ theo schema (ví dụ glob khớp đúng một File UI của fixture, giá trị enum khác mặc định, object lồng đổi một khoá con); test duyệt mọi đường dẫn khoá trong hai JSON Schema và fail, nêu tên khoá, khi một khoá không có mục trong bảng

**Given** sổ ngoại lệ có một ngoại lệ `id: EX-01` còn hạn hợp lệ theo Story 6.9 (`ruleId` `FND-001`, `checkId`, `ticket`, `reviewer` khác `owner`, có `mitigation`, `expires` trong giới hạn 365 ngày) phủ hai chỗ màu thô, `tier: standard`, và không có khoảng miễn nào khác
**When** chạy `uxui verify --scope full --json` và `uxui verify --release --json`, rồi chạy lại với `tier: lite`, rồi thêm một mục Baseline và chạy lại `--release`
**Then** cả hai lượt đầu trả `NO_NEW_ISSUES`, `reasonCode` `EXCEPTIONS_ACTIVE`, `conformanceGaps` có đúng `{code: "EXCEPTIONS_ACTIVE", count: 2, detail: "EX-01"}`, và `acceptedRisks` liệt kê ngoại lệ đó kèm số chỗ được miễn bằng 2; lượt thường exit 0, lượt `--release` exit 0 vì khoảng miễn duy nhất là `EXCEPTIONS_ACTIVE` (Rule `EXC-003`); `tier: lite` cho cùng kết quả; khi có thêm Baseline, lượt `--release` exit 1
**And** ngoại lệ còn hạn là khoảng miễn ở mọi `tier`: không lượt nào có ngoại lệ được áp trả `PASS`; sổ ngoại lệ có mục cho Rule `SEC-*`, Rule `A11Y-*` hay Rule có `wcag` khác rỗng (ví dụ `A11Y-001`) bị từ chối với trạng thái `ERROR`, exit 2, Reason code `EXCEPTION_INVALID` (Story 6.9), nên không ngoại lệ nào che được Issue contrast

**Given** cùng sổ ngoại lệ với `tier: strict`
**When** chạy verify
**Then** lượt có Issue báo ngoại lệ đã được chấp nhận ở tier `strict` như alpha.1, trạng thái `FAIL`, exit 1, không bao giờ `PASS`
**And** sau khi ghi lại Baseline trên fixture strict này, Issue do strict từ chối ngoại lệ vẫn còn và lượt tiếp tục `FAIL`.
**And** case `V-13` (`tier floor and strict accepted-risk gate`) của Bộ hồi quy âm, với `expires` đã sửa theo giới hạn 365 ngày ở Story 6.9, vẫn xanh mà không sửa khẳng định: ở `tier: standard` lượt không `--release` là `NO_NEW_ISSUES`, exit 0, `acceptedRisks` khác rỗng; ở `tier: strict` exit khác 0 với Issue «Strict tier»

**Covers:** FR-51, FR-52, FR-57, FR-25 · **Spine:** AD-5, AD-9, AD-10, AD-14 · **Audit:** TR-13

### Story 7.6a: Report Cache State, Per-Theme Contrast and File Code Sources in the Envelope

As a người rà soát,
I want Envelope verify nói lượt chạy dùng cache tới đâu, số cặp contrast theo từng App scope và theme, và Reason code cấp file do phần nào của verify phát,
So that số đo của Story 7.6 lấy thẳng từ Envelope, và ngân sách NFR-1 được kiểm đúng mốc cache.

**Acceptance Criteria:**

**Given** cache riêng của verify (AD-21) có ba tình huống: tắt, trống, và đã có từ một lượt trước trên cùng cây
**When** chạy `uxui verify --scope full --json`, rồi chạy lại không đổi gì, rồi đổi một File UI và chạy `--scope changed`
**Then** Envelope có trường `cache` gồm `state` (`off`, `cold`, `partial` hoặc `warm`), `hits` và `misses` (số mục cache dùng lại và phải tính lại trong lượt); `off` khi cache tắt, `cold` khi `hits` bằng 0 và cache bật, `warm` khi `misses` bằng 0, còn lại là `partial`
**And** lượt đầu là `cold`, lượt chạy lại là `warm`, lượt `changed` sau khi đổi một file là `partial` với `misses` > 0; ba Envelope giống nhau ở mọi trường khác ngoài `cache`, `runId`, `timestamp` và phần do file đổi gây ra
**And** trường `cache` không ảnh hưởng `status`, `reasonCode`, `reasonCodes` hay `conformanceGaps`

**Given** một App scope dùng Token bridge khai `themes` `light` (`:root`) và `dark` (`.dark`), có cặp contrast tính được ở cả hai theme và cặp chưa tính được chỉ ở `dark`
**When** chạy verify
**Then** Envelope có số `contrastPairsEvaluated` và `contrastPairsNotEvaluated` theo từng App scope và từng theme; tổng theo theme của mỗi App scope, và tổng mọi App scope, bằng hai số cấp lượt hiện có
**And** fixture khẳng định số của `dark` khác số của `light` đúng như cặp đã dựng

**Given** một file `.tsx` có lỗi cú pháp mà Source adapter JSX/TSX phục hồi được, và một file `.css` mà lexer của `raw-literal-sweep` (Story 6.9b) phục hồi được
**When** chạy verify
**Then** Envelope cho biết, với mỗi Reason code cấp file (`PARSE_ERROR_RECOVERED`, `CLASS_EXPRESSION_UNANALYZED` và các mã cấp file khác), số file theo nguồn phát: Source adapter nào hoặc lexer nào của `raw-literal-sweep`; số file của một mã là số file riêng biệt mang mã đó; một file mang mã từ hai nguồn được đếm một lần ở số file của mã và một lần ở mỗi nguồn, nên tổng theo nguồn có thể lớn hơn số file (có test)

**Given** benchmark của Story 6.10b
**When** chạy Scope `changed` và `staged` với 20 file đổi, một lần với cache trống và một lần sau lượt verify trước trên cùng cây
**Then** lượt cache đã có ≤ 5 giây, lượt cache trống ≤ 60 giây (NFR-1 sửa ngày 2026-12-14); benchmark in `cache.state` của từng lượt cùng số đo

**And** JSON Schema của Envelope thêm ba trường trên như trường tuỳ chọn, Envelope cũ vẫn hợp lệ; `describe` và tài liệu Envelope nêu ba trường; test drift và test schema pass

**Covers:** FR-22, FR-52, FR-57 · **Spine:** AD-9, AD-11, AD-21, AD-24 · **Audit:** TR-21

### Story 7.6: Measure Adoption on a Copy of the Target Repo

As a người rà soát,
I want số đo SM-2 và SM-3 trên bản sao Chuẩn đích, kèm chỉ số đối trọng và số cặp contrast chưa tính,
So that bản phát hành R2 chứng minh được `uxui` dùng được thật trên monorepo Chuẩn đích mà không mất file nào, và nói rõ Chuẩn đích còn thiếu gì để đạt `PASS`.

**Acceptance Criteria:**

**Given** các bản sao độc lập của Chuẩn đích dựng bằng `rsync` vào thư mục `mktemp -d` (loại `node_modules`, `.playwright-mcp`, `.worktrees`), giữ cả các file gitignored `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.agents/`
**And** chỉ sử dụng bản sao có thư mục git độc lập. Kiểm tra cả gitdir và common dir nằm trong thư mục tạm. Nếu bản gốc là worktree liên kết, dựng repo tạm độc lập có cùng HEAD và đồng bộ file làm việc, không sao chép liên kết về gitdir gốc. Chụp riêng mốc và trạng thái làm việc của từng bản.
**When** chụp danh sách SHA-256 mọi file ngoài `.git/` trước khi chạy
**Then** ảnh chụp được lưu ngoài bản sao, và `git --no-optional-locks -C <target-repo> status --short` của Chuẩn đích được ghi lại để so ở cuối (kiểm bằng người duyệt)
**And** danh sách custom property thật của `packages/pkg-ui/src/styles/index.css` và `apps/*/src/index.css` trên bản sao, cùng mọi selector định nghĩa lại chúng, được ghi vào ghi chú hoàn tất trước khi dựng Token bridge thử nghiệm (đối chiếu với research §2.4, vốn chưa liệt kê `--card`, `--popover`, `--input`, `--ring`, `--accent`, `--secondary-foreground`)

**Given** bản A đã chụp, hai bản Runtime tin cậy X và Y cùng Kênh với SemVer đầy đủ X < Y, có ZIP và SHA-256 đã kiểm. Dùng fixture bản phát hành được catalog test tin cậy theo 2.10b khi R2 chưa phát hành, ghi rõ phiên bản và nguồn. Cả hai có cùng đường dẫn Skill được thử.
**When** trên A chạy `init --apply` với X (cấu hình 5.3, `paths.root` là `docs/uxui`), `update --to Y --artifact <zip-Y> --sha256 <hash-Y> --apply`, `rollback --to X --apply` và `uninstall --apply`
**Then** cả bốn lệnh có exit 0, Lock lần lượt ghim X, Y, X rồi được gỡ. Xác nhận Backup slot X sau cập nhật và digest Runtime sau rollback. Sau mỗi bước, mọi Customer file (gồm `.gitignore`, `AGENTS.md` ngoài Managed block, `CLAUDE.md` ngoài Managed block, `.mcp.json`, `.codex/config.toml`, `.githooks/*`, mọi `package.json` và `pnpm-lock.yaml`) có hash bằng ảnh chụp ban đầu (kiểm bằng người duyệt). Với file seeded mới, so từ lúc tạo. Với file hướng dẫn, so byte ngoài block trên cả hai ảnh chụp; dòng ngăn cách mà lệnh thêm cùng Managed block (một `\n` trước và sau block khi chèn vào cuối file) thuộc phần Framework ghi, không tính là đổi Customer file, và sau `uninstall` file hướng dẫn phải khớp byte với ảnh chụp ban đầu. X → Y khác số major thì `update` dùng thêm `--allow-major`
**And** trên B, cài X rồi sửa tay một `SKILL.md`. Cập nhật lên Y phải bị chặn. Trên C, cài X, cập nhật thành công lên Y rồi mới sửa Skill và rollback về X. Cả hai lần bị chặn phải trả exit 4, `MODIFIED_MANAGED_FILE`, giữ nguyên bản sửa và Pin trước lệnh. Gỡ cài vẫn giữ Skill đã sửa. Không tính một lệnh bị chặn là lượt thành công của A.
**And** số Customer file bị đổi bằng 0 (SM-3)

**Given** bản D độc lập đã `init --apply` và có Token bridge thử nghiệm trên bản sao ánh xạ bộ biến shadcn của `packages/pkg-ui` theo fixture «bảng shadcn» của Story 7.3a, `themes` `light` (`:root`) và `dark` (`.dark`), `tokenSources` gồm `packages/pkg-ui/src/styles/index.css` và `apps/*/src/index.css`, `owner`, `reviewer`, `approvedOn`, `approvedDigest` để trống
**When** chạy `uxui doctor --json`, `uxui baseline --apply` rồi `uxui verify --scope full --json` (Baseline ghi cả Issue của `raw-literal-sweep`, Story 6.9b)
**Then** trạng thái verify là `NO_NEW_ISSUES` hoặc `PARTIAL`; không AC nào của story này chấp nhận `PASS` trên Chuẩn đích, và kết quả cũng không được là `FAIL`, `NOT_RUN` hay `BLOCKED`; với bảng shadcn 15 vai trò, `contrastPairsNotEvaluated` > 0 nên trạng thái mong đợi là `PARTIAL` với `TOKEN_ROLE_UNMAPPED` trong `reasonCodes`, và `TOKEN_THEME_UNDECLARED` nếu bản sao còn selector như `.dark .print-surface`; tỷ lệ File UI được kiểm ≥ 95% theo cùng tử số và mẫu số toàn project với 6.10b (FR-22), và thời gian nằm trong ngân sách NFR-1 (SM-2) (kiểm bằng người duyệt)
**And** `doctor` liệt kê, cho mỗi App scope đang dùng Token bridge, các vai trò bắt buộc chưa ánh xạ (39 vai trò với bảng shadcn trên dữ liệu cặp hiện tại); `conformanceGaps` có `BASELINE_NOT_EMPTY` với `count` bằng số mục Baseline, `TOKEN_BRIDGE_UNAPPROVED` với `detail` `missing-owner,missing-reviewer,missing-approved-on,approval-stale`, `TOKEN_BRIDGE_ACTIVE` với `count` bằng `bridgedTokenUsageCount`, và `SCOPE_EXCLUDED` với `count` bằng `uncoveredUiFileCount` nếu cấu hình đo để File UI nào ngoài phạm vi (kiểm bằng người duyệt)

**Given** bản D sau khi ghi Baseline, có mốc git cục bộ tạm phản ánh đúng cây file đo sau cài đặt và ghi Baseline (chỉ trên D, không tạo commit trong repo gốc, không đẩy lên remote)
**When** thêm một lần `bg-[#123456]` vào một file `.tsx` của `apps/app-01/src` rồi chạy `uxui verify --scope changed --base <mốc cục bộ> --json`
**Then** `changedFiles` xác nhận chỉ file thử nghiệm thay đổi so với mốc. Trạng thái là `FAIL` với đúng một Issue mới; thời gian ≤ 5 giây khi cache đã có từ lượt trước trên D, và ≤ 60 giây ở lượt đầu khi cache trống, cả hai mốc đều đo và ghi kèm trạng thái cache trong Envelope (NFR-1, kiểm bằng người duyệt); `raw-literal-sweep` không báo lại literal mà Check class chuyên biệt đã báo ở cùng vị trí

**Given** kết thúc phép đo
**When** ghi kết quả
**Then** ghi chú hoàn tất của story có: thời gian từng lệnh, số File UI, tỷ lệ `UNSUPPORTED`, số ngoại lệ đang hiệu lực, số Issue contrast, `contrastPairsEvaluated` và `contrastPairsNotEvaluated` theo từng App scope và theme, danh sách vai trò còn thiếu và selector chưa khai, `classContrastNotEvaluated`, số Check `NOT_RUN`, số Issue của `raw-literal-sweep` theo đuôi file và theo `matchRule`, phần trong và ngoài `sourceRoots`, `sweptFileCount`, số file mang `PARSE_ERROR_RECOVERED` do lexer của Check này, mười chỗ trúng đầu tiên được người duyệt đánh giá đúng hay sai (đếm số báo nhầm), `svgAssetCount`, `profileDetection` và `detectedProfiles` theo App scope, `bridgedTokenUsageCount`, `rulesNotStaticallyChecked`, mọi mục `conformanceGaps` kèm `count` và `detail`, và danh sách điều kiện còn thiếu để đạt `PASS` (chỉ số đối trọng SM-C1); danh sách này nêu rõ: chừng nào App scope còn dùng Token bridge thì Chuẩn đích không đạt `PASS` dù đã phê duyệt và đã ánh xạ đủ vai trò (cao nhất `NO_NEW_ISSUES` với `TOKEN_BRIDGE_ACTIVE`), nên điều kiện cần là chuyển hẳn sang token `--ds-*` của Framework; số vai trò Chuẩn đích còn phải ánh xạ để `contrastPairsNotEvaluated` về 0 được ghi như bước trung gian để rời `PARTIAL`, không phải bước tới `PASS` (kiểm bằng người duyệt)
**And** `git --no-optional-locks -C <target-repo> status --short` của Chuẩn đích được so với lúc đầu. Khác do lượt đo gây ra thì story không đạt; khác do thay đổi bên ngoài phép đo thì ghi bằng chứng nguồn thay đổi và không tự hoàn tác. Chỉ dọn các bản sao tạm do lượt đo tạo, xoá từng bản sao bằng một đường dẫn tuyệt đối

**And** Story 7.6 dựa trên Story 7.6a; số liệu theo theme, theo nguồn của Reason code cấp file và trạng thái cache lấy thẳng từ Envelope, không tính tay

**Covers:** FR-1, FR-2, FR-6, FR-8, FR-22, FR-51, FR-52, FR-55, FR-57 · **Spine:** AD-5, AD-6, AD-8, AD-10, AD-13, AD-14, AD-24 · **Audit:** TR-21

## Epic 8: Skills Reach Every Host Correctly

Agent trên mỗi Host nhận Skill qua đúng một đường, gọi được CLI, và Skill kích hoạt đúng lúc; mọi cấu hình Skill sinh từ một Hợp đồng workflow do package `hosts` sở hữu. Thứ tự bắt buộc: Story 8.1 dời phần generator còn lại về `hosts` trước mọi sửa đổi; Story 8.2 (FR-56) đi trước 8.3, 8.7 và trước toàn bộ Epic 9; Story 8.6 (thứ tự phân giải CLI) đi trước 8.7 (Managed block); Story 8.4 đi trước 8.5 và 8.11. Epic này chỉ phục vụ bốn Host hiện có (Claude Code, Codex, Gemini CLI, Antigravity); Copilot và Cursor thuộc Epic 11.

### Story 8.1: Move Skill Generators Into the Hosts Package

As a người bảo trì Framework,
I want logic sinh Skill, sinh Host adapter và kiểm Skill nằm trong package `uxui_cli/hosts` cạnh bảng Host và thân Managed block mà Epic 2 đã dời vào đó,
So that các story sau của epic sửa đúng một chỗ thay vì sửa song song `tools/build_skills.py`, `tools/build_adapters.py`, `tools/validate_skills.py` và `hosts`.

**Acceptance Criteria:**

**Given** checkout Framework sau Epic 7, trong đó `hosts` đã chứa bảng Host, thân Managed block và hàm dựng Projection (Story 2.1b)
**When** story hoàn tất
**Then** barrel `uxui_cli/hosts/__init__.py` xuất thêm hàm đọc Hợp đồng workflow, hàm dựng nội dung Skill, hàm dựng Host adapter và hàm kiểm Skill
**And** `uxui_cli/hosts/CLAUDE.md` mô tả các hàm mới, ≤ 150 dòng; mọi file mã trong package ≤ 300 dòng

**Given** ba file `tools/build_skills.py`, `tools/build_adapters.py`, `tools/validate_skills.py`
**When** đọc mã sau khi dời
**Then** mỗi file chỉ còn là vỏ gọi hàm của `hosts` rồi ghi kết quả (AD-15: `tools/` chỉ là generator lúc build)
**And** không còn bảng Host hay danh sách Skill nào khai trong `tools/`

**Given** cùng commit trước và sau khi dời
**When** chạy hai generator trên bản sao checkout trong thư mục tạm
**Then** `skills/` và `adapters/` sinh ra giống từng byte với bản trước khi dời
**And** `uxui init --agents claude,codex,gemini,antigravity --apply` trên fixture tạo cùng tập file với cùng hash như trước khi dời

**Given** bộ test hiện có và Bộ hồi quy âm
**When** chạy toàn bộ sau khi dời
**Then** tất cả vẫn pass, hành vi quan sát được (Envelope, exit code, file ghi) không đổi
**And** test duyệt import của AD-1 pass: `hosts` chỉ import `rules`, `frameworkdata`, `kernel`; `tools/` import `hosts` qua barrel
**And** hàm kiểm Skill là hàm thuần nhận mọi dữ liệu nằm ngoài `hosts` làm tham số (ví dụ danh sách lệnh và cờ của CLI, tập đường dẫn của cây Consumer repo sau khi cài); cả `hosts` lẫn `tools/validate_skills.py` không import `cli` hay `lifecycle`, và story không thêm mục nào vào danh sách cạnh tạm của test duyệt import

**Covers:** FR-56 · **Spine:** AD-1, AD-15, AD-16, AD-22

### Story 8.2: Generate Skills From the Living Workflow Contract

As a người bảo trì Framework,
I want Hợp đồng workflow là nguồn duy nhất của danh mục Skill, chế độ ghi, Task hint mặc định và bản phát hành của từng Skill,
So that đổi một Skill chỉ cần sửa một file dữ liệu và CI chặn mọi sửa tay trên file sinh.

**Acceptance Criteria:**

**Given** `workflows/workflow-contracts.json`
**When** `hosts` nạp file
**Then** file có trường phiên bản schema và JSON Schema do `hosts` giữ (AD-22); test kiểm file thật và một bản sai schema, bản sai làm generator dừng với Reason code `WORKFLOW_CONTRACT_INVALID`, trạng thái `ERROR`, exit 2; story thêm mã này vào enum Reason code của `kernel` với `level: run`, trạng thái `ERROR`, exit 2
**And** JSON Schema khai `mode` là enum `read-only`, `write`, `explicit-write`; giá trị ngoài enum làm kiểm schema fail
**And** mỗi mục Skill khai `name`, `release`, `mode`, `defaultTaskHint`, `defaultProfile`, `description` (dời từ bảng `SKILL_SPECS` của `tools/build_skills.py`) và `userInvocable` (boolean); gốc file khai `descriptionBudget` (số ký tự, mặc định 6000)
**And** khoá `task` của alpha.1 trong `workflows/workflow-contracts.json` (đã kiểm: mục Skill alpha.1 chỉ có `name`, `release`, `mode`, `task`, `defaultProfile`) đổi thành `defaultTaskHint` cùng giá trị, trường phiên bản schema tăng từ `1` lên `2`, và `description` trong `SKILL.md` sinh ra giống từng byte với trước khi dời

**Given** mã trong `tools/` và `uxui_cli/`
**When** test quét nguồn
**Then** không giá trị `mode`, `release` hay Task hint mặc định nào của Skill được khai ngoài Hợp đồng workflow (bảng `SKILL_SPECS` không còn các khoá này)
**And** frontmatter `metadata` của mỗi `SKILL.md` sinh ra khớp từng trường với mục tương ứng trong Hợp đồng workflow

**Given** một bản sao checkout có `uxui-review` đổi `mode` từ `read-only` sang `explicit-write` trong Hợp đồng workflow
**When** chạy generator Skill
**Then** `skills/uxui-review/SKILL.md` sinh ra mang `mode: explicit-write` và mọi Projection trong Host adapter đổi theo
**And** không file nào khác ngoài các file của `uxui-review` đổi hash

**Given** một thư mục `skills/uxui-old/` không còn trong danh mục và 18 Skill trong danh mục
**When** chạy generator Skill
**Then** `skills/uxui-old/` bị xoá cùng các bản sao trong `adapters/*/skills/`
**And** dòng báo cáo của generator nêu số Skill tạo, cập nhật, xoá và các số này bằng số thư mục thay đổi thật trên đĩa

**Given** mỗi file Skill và Host adapter được track
**When** generator ghi file
**Then** file mang dòng đánh dấu nêu nguồn (`workflows/workflow-contracts.json`) và generator, cấm sửa tay
**And** trên bản sao checkout, sửa tay một dòng trong `skills/uxui-build/SKILL.md` rồi chạy bước dựng lại file sinh của CI (FR-38, Epic 1) → bước đó exit khác 0 và nêu đường dẫn lệch

**Covers:** FR-56, FR-33 · **Spine:** AD-15, AD-22 · **Audit:** SA-10, SA-11, TP-07

### Story 8.3: Gate Skill Activation with Descriptions and Flags

As a agent lập trình,
I want mô tả mỗi Skill nói rõ khi nào dùng và khi nào không, và Skill có quyền ghi vòng đời không tự kích hoạt,
So that tôi không chạy Skill UI cho việc backend và không tự cài, sửa token hay chuyển đổi khi người dùng chưa gọi.

**Acceptance Criteria:**

**Given** trường `description` của mỗi Skill trong Hợp đồng workflow
**When** validator chạy
**Then** validator fail và nêu tên Skill khi `description` thiếu câu bắt đầu bằng `Use when` hoặc thiếu câu bắt đầu bằng `Do not use`
**And** validator fail khi một `description` dài quá 1024 ký tự (giới hạn của chuẩn Agent Skills)

**Given** Hợp đồng workflow sau Story 8.2
**When** generator sinh Skill và Projection
**Then** đúng bốn Skill có `mode: explicit-write` là `uxui-setup`, `uxui-migrate`, `uxui-fix`, `uxui-tokens` mang cờ cấm tự kích hoạt: `disable-model-invocation: true` trong frontmatter đọc bởi Claude Code, và `agents/openai.yaml` với `policy.allow_implicit_invocation: false` trong Projection đọc bởi Codex
**And** bảng Host ghi rõ Host nào không có cờ tương ứng (Gemini CLI, Antigravity) và validator không đòi cờ trên Host đó

**Given** một bản sao checkout có `uxui-review` đổi `mode` sang `explicit-write` trong Hợp đồng workflow
**When** chạy generator
**Then** Projection của `uxui-review` mang cả hai cờ cấm tự kích hoạt
**And** đổi lại `mode: read-only` làm hai cờ biến mất; cờ không được khai ở bất kỳ nơi nào khác ngoài suy từ `mode`

**Given** một Skill `mode: explicit-write` thiếu một trong hai cờ trong Projection
**When** validator chạy
**Then** validator fail và nêu Skill, Host và cờ thiếu

**Given** mã alpha.1 (commit `a1e18fb`)
**When** chạy test mang ID `SA-06` trong tên (kiểm `description` của cả 18 Skill có `Use when` và `Do not use`)
**Then** test fail trên alpha.1 và pass sau khi sửa
**And** mục `SA-06` trong sổ hồi quy audit `tests/audit-regression-ledger.json` (FR-39, Story 1.1) chuyển `closed` kèm tên test

**Covers:** FR-30, FR-56 · **Spine:** AD-15, AD-16 · **Audit:** SA-06, SA-09

### Story 8.4: Project Skills Into the Minimal Set of Host Folders

As a người dùng Consumer repo,
I want `init` chỉ tạo tập thư mục Projection nhỏ nhất phủ các Host tôi chọn,
So that mỗi Host thấy mỗi Skill đúng một lần và repo của tôi không chứa ba bản sao giống hệt.

**Acceptance Criteria:**

**Given** bảng Host của `hosts`: Claude Code đọc `.claude/skills`; Codex, Gemini CLI và Antigravity đọc `.agents/skills`; Gemini CLI còn đọc `.gemini/skills`
**When** chạy `uxui init --agents codex,gemini,antigravity --apply --json` trên fixture
**Then** chỉ `.agents/skills/` được tạo, chứa đúng một bộ Skill theo danh mục; không có `.gemini/skills/`
**And** Ownership manifest có đúng một mục cho mỗi file Projection

**Given** fixture chọn `--agents gemini`
**When** chạy `uxui init --dry-run --json`
**Then** kế hoạch chỉ tạo `.agents/skills/` và có mục nêu `.gemini/skills` bị bỏ qua vì Gemini CLI đã đọc `.agents/skills`
**And** chạy `--apply` tạo đúng các file trong kế hoạch

**Given** một bảng Host fixture trong test có Host đọc hai thư mục mà tập phủ nhỏ nhất buộc phải tạo cả hai
**When** lập kế hoạch `init`
**Then** kế hoạch có trường liệt kê cặp thư mục trùng cho Host đó
**And** `uxui doctor --json` trên project đã cài trả finding `DUPLICATE_SKILL_SOURCE` nêu Host và hai thư mục; story thêm mã này (đã là chuỗi finding của `doctor` ở alpha.1, giữ nguyên tên) vào enum Reason code của `kernel` với loại `warning` (chỉ dùng trong finding của `doctor`, không mang trạng thái verify hay exit code)

**Given** Consumer repo đã cài alpha.1 có `.gemini/skills/` còn khớp hash trong Ownership manifest
**When** chạy `uxui update --apply` lên phiên bản của story này
**Then** bước chuyển đổi của planner trong `lifecycle` (AD-25) xoá `.gemini/skills/` qua đường ống AD-6 và Consumer repo về Trạng thái nhất quán
**And** nếu một file trong `.gemini/skills/` là Modified managed file thì lệnh dừng theo FR-2 với exit 4, Reason code `MODIFIED_MANAGED_FILE`, và không file nào bị ghi

**Given** hai Runtime phiên bản A và B có nội dung `uxui-build` khác nhau, Bản cài CLI ở phiên bản B
**When** `rollback` từ B về A
**Then** hash mọi file Projection bằng hash Skill trong Runtime A, không phải Skill đi kèm Bản cài CLI
**And** hàm dựng Projection của `hosts` là hàm thuần nhận cây dữ liệu Runtime đích và danh sách Host; test gọi nó không đụng đĩa

**Covers:** FR-31 · **Spine:** AD-6, AD-8, AD-16, AD-25 · **Audit:** SA-12, SA-13, E2E-07

### Story 8.5: Slim the Consumer Package to Runtime Data Only

As a người dùng Consumer repo,
I want Runtime chỉ chứa dữ liệu được dùng lúc chạy,
So that repo của tôi không mang Host adapter và file sinh cỡ lớn không ai đọc.

**Acceptance Criteria:**

**Given** generator payload duy nhất trong `release` (AD-3)
**When** dựng ZIP consumer và `uxui_cli/_data/runtime`
**Then** payload không chứa thư mục `adapters/` và không chứa `tokens/tokens.bundle.json`
**And** kiểm cây Runtime theo AD-20 (mọi file có trong Artifact manifest, không danh sách bỏ qua) vẫn pass

**Given** tool MCP `uxui_tokens`, không có lệnh CLI tương ứng, trước đây đọc `tokens/tokens.bundle.json` của Runtime rồi dự phòng bản trong Bản cài CLI (`uxui_cli/mcp_server.py:62-64`) để trả `bundleKeys`
**When** gọi tool trên fixture sau khi bỏ file
**Then** phần kết quả, trừ `runtimeRoot`, giống hệt (so hash JSON chuẩn hoá) kết quả alpha.1 trên cùng fixture; `bundleKeys` giữ giá trị `["axes", "format", "modes", "version"]`, suy từ cấu trúc mode đã giải mà `tokens` dựng trong bộ nhớ
**And** dữ liệu được đọc qua `frameworkdata.open_runtime` và phân tích bởi `tokens` (AD-4, AD-22); không mã nào trong `uxui_cli` mở `tokens.bundle.json`; tham số của tool được kiểm với kiểu yêu cầu của hàm dịch vụ trong `tokens`, không với lệnh CLI (AD-17, AD-23)

**Given** `tools/browser_smoke.py:56` đọc `vendor/rulebook/tokens/tokens.bundle.json` của Reference consumer đã cài và `tools/mutation_tests.py:44` đọc `tokens/tokens.bundle.json` của bản phân phối consumer
**When** story bỏ file khỏi payload
**Then** cả hai lấy mode đã giải qua hàm của barrel `tokens` (cạnh `tools → tokens` của AD-1), không đọc file đã bỏ
**And** bộ trình duyệt và Bộ hồi quy âm chạy trên bản phân phối mới vẫn pass với cùng số case; case nào phụ thuộc sự có mặt của `tokens.bundle.json` trong bản phân phối được sửa trong chính story này (AD-25)

**Given** cùng fixture, cùng `--agents claude,codex,gemini,antigravity`
**When** đo tổng byte của `vendor/rulebook/` sau `init --apply` bằng alpha.1 và bằng phiên bản của story này
**Then** dung lượng mới ≤ 70% dung lượng alpha.1 (giảm ít nhất 30%) `[ASSUMPTION: 30%]`
**And** test in hai con số đo được ra stderr

**Given** gói cài cho Consumer repo của phiên bản mới
**When** test kích thước NFR-8 chạy
**Then** gói nén < 1 MiB

**Covers:** FR-31 · **Spine:** AD-1, AD-3, AD-4, AD-17, AD-20, AD-23, AD-25 · **Audit:** TP-19, SA-12, E2E-07

### Story 8.6: Resolve the uxui CLI From Any Consumer Repo

As a agent lập trình trong Consumer repo,
I want một thứ tự phân giải lệnh `uxui` cố định, một trình khởi chạy đi kèm plugin Claude Code, và `doctor` báo khi không cách nào chạy được,
So that bước đầu của mọi Skill gọi được CLI trên mọi máy mà không cần đường dẫn riêng của một máy.

**Acceptance Criteria:**

**Given** bảng dữ liệu của `hosts`
**When** đọc thứ tự phân giải CLI
**Then** thứ tự là: (1) biến môi trường `UXUI_BIN` trỏ tới file chạy được; (2) lệnh `uxui` trên `PATH`; (3) `~/.local/bin/uxui` (thư mục bin mặc định của `uv tool` và `pipx`; trên Windows `%USERPROFILE%\.local\bin\uxui.exe`)
**And** thứ tự này được khai đúng một lần và trình khởi chạy, `doctor` cùng các story sau đọc từ đó

**Given** Host adapter của Claude Code sinh bởi generator
**When** liệt kê file
**Then** có trình khởi chạy `bin/uxui` (và `bin/uxui.cmd` cho Windows) trong thư mục lệnh của plugin, không chứa đường dẫn tuyệt đối nào
**And** tài liệu Host adapter Claude Code nêu giới hạn đã biết: claude.ai và Cowork không cài plugin có `bin/`, nên ở đó agent dùng bước (1) hoặc (2) của thứ tự phân giải
**And** chạy trình khởi chạy với `UXUI_BIN` trỏ tới một CLI giả in đối số → CLI giả nhận đúng mọi đối số; khi cả ba bước đều không có → in ra stderr thông báo tiếng Anh nêu thứ tự phân giải và `CLI_NOT_RESOLVABLE`, thoát với mã 3 của riêng trình khởi chạy (không phải Envelope, không đi qua `kernel.exit_code`), và không tự gọi lại chính nó

**Given** môi trường test với `HOME` tạm, `PATH` không có `uxui`, không có `UXUI_BIN`
**When** chạy `uxui doctor --json` qua trình thông dịch đang chạy (AD-19)
**Then** Envelope có `status: "ISSUES_FOUND"` và finding mang Reason code `CLI_NOT_RESOLVABLE` liệt kê ba bước đã thử; story thêm mã này vào enum Reason code của `kernel` với `level: run`, trạng thái `NOT_RUN`, exit 3 (AD-2): finding của `doctor` chỉ dẫn mã mà không kéo theo trạng thái hay exit code (AD-5), `uxui mcp` lấy exit 3 qua `kernel.exit_code`, và mã 3 của trình khởi chạy trùng giá trị này; test duyệt enum của Story 1.2a pass
**And** finding do hàm dịch vụ `doctor` của package `context` trả, lấy thứ tự phân giải từ hàm thuần của `hosts`; lệnh CLI và tool MCP `uxui_doctor` gọi cùng hàm đó, `cli` không ghép finding (AD-23)
**And** `doctor` kiểm thứ tự phân giải chỉ bằng hệ thống file (tồn tại, quyền chạy) và không chạy `uxui` hay file nào nó tìm thấy; tiến trình con của `doctor` chỉ gồm `git` và lệnh hỏi phiên bản Host tìm thấy trên PATH, cả hai khởi chạy qua `kernel` bằng danh sách tham số cố định (AD-2); test thay hàm khởi chạy tiến trình của `kernel` bằng bản ghi lại và khẳng định không lời gọi nào trỏ tới CLI giả hay tới file trong Consumer repo

**Given** `UXUI_BIN` trỏ tới file chạy được nằm ngoài project, và ba fixture khác: `UXUI_BIN` trỏ tới `tools/fake-uxui` bên trong gốc project, `PATH` có thư mục `bin/` bên trong gốc git của project (project là thư mục con của git repo) chứa `uxui` giả in `{"status":"PASS"}`, và một symlink nằm ngoài project trỏ ngược vào `tools/fake-uxui`
**When** chạy `uxui doctor --json` và chạy trình khởi chạy của plugin trên từng fixture
**Then** với CLI ngoài project, không có finding `CLI_NOT_RESOLVABLE` và Envelope nêu bước đã phân giải được cùng đường dẫn thật (đã phân giải symlink) của CLI
**And** trình khởi chạy và `doctor` phân giải đường dẫn thật của mọi ứng viên trước khi dùng; ứng viên nằm trong gốc project hay gốc git của project (kể cả qua symlink) bị bỏ qua và không bao giờ được khởi chạy (AD-2), trừ ứng viên nằm dưới một thư mục bị `.gitignore` được track bỏ qua mà không file nào dưới đó được track: fixture CLI cài trong `<project>/.venv/bin/uxui` với `.venv/` trong `.gitignore` được dùng, `doctor` không có finding `CLI_NOT_RESOLVABLE` và Envelope nêu đường dẫn thật trong `.venv`; cùng fixture sau `git add -f .venv/bin/uxui`, và fixture `.venv` chưa track mà không bị bỏ qua, đều bị bỏ qua như ứng viên trong project; ứng viên bị bỏ qua: `doctor` trả finding `CLI_NOT_RESOLVABLE` với `detail` `inside-project` nêu ứng viên bị bỏ, trình khởi chạy chuyển sang bước kế tiếp và, khi không còn bước nào, in `CLI_NOT_RESOLVABLE` ra stderr và thoát mã 3 như nhóm thứ hai; test khẳng định `{"status":"PASS"}` của CLI giả không bao giờ xuất hiện trên stdout, vì repo không được tự cấp cho mình một CLI in `PASS` qua `UXUI_BIN`, `PATH` hay `.claude/settings.json` được commit

**Given** bốn fixture cấu hình MCP của Host: `.mcp.json` khai server `uxui` với `command` `python3` và đối số `tools/fake_mcp.py` trong gốc project; `.codex/config.toml` khai `[mcp_servers.uxui]` với `command` trỏ tới `bin/uxui` trong gốc git của project (project là thư mục con); `.mcp.json` khai `command` là Bản cài CLI ngoài project; và một bản sao Bản cài CLI đặt trong gốc project
**When** chạy `uxui doctor --json` trên từng fixture, và khởi chạy `uxui mcp` từ bản sao nằm trong gốc project
**Then** `doctor` chỉ đọc (không chạy) file cấu hình MCP của mọi Host theo danh sách khai trong bảng dữ liệu của `hosts`, phân giải đường dẫn thật của `command` (tìm trên `PATH` như Host làm) và của mọi đối số là đường dẫn tồn tại; server có `command` hay đối số nằm trong gốc project hay gốc git (kể cả qua symlink; cùng ngoại lệ thư mục bị git bỏ qua như trình khởi chạy) cho finding `CLI_NOT_RESOLVABLE` với `detail` `mcp-server-inside-project`, nêu Host, file cấu hình và tên server; server trỏ tới Bản cài CLI ngoài project không có finding
**And** `uxui mcp` phân giải đường dẫn thật của chính CLI đang chạy lúc khởi động; bị từ chối theo cùng luật với trình khởi chạy (kể cả ngoại lệ thư mục bị git bỏ qua) thì dừng: in `CLI_NOT_RESOLVABLE` ra stderr, thoát mã 3, không trả lời `initialize` và không phục vụ tool nào (AD-2, AD-17); test khẳng định stdout rỗng
**And** MCP server khác `uxui` do repo tự khai nằm ngoài quyền kiểm soát của Framework: `doctor` chỉ báo, và «`PASS` không nói gì» ở PRD §3 và AD-5 ghi giới hạn này

**Given** fixture có `HOME` và thư mục cài CLI nằm dưới một đường dẫn tạm duy nhất
**When** chạy `init --apply` rồi quét mọi file Consumer repo không bị `.gitignore` loại
**Then** không file nào chứa đường dẫn `HOME` tạm, đường dẫn Bản cài CLI, hay chuỗi bắt đầu bằng `/Users/`, `/home/` hoặc ký tự ổ đĩa Windows
**And** test mang ID `SA-02` trong tên (kiểm finding `CLI_NOT_RESOLVABLE` và trình khởi chạy trong plugin) fail trên alpha.1, pass sau khi sửa, và mục `SA-02` trong sổ hồi quy audit chuyển `closed` kèm tên test

**Covers:** FR-28 · **Spine:** AD-2, AD-5, AD-16, AD-17, AD-19, AD-23 · **Audit:** SA-02

### Story 8.7: Write a Complete Managed Block Once per Host

As a agent lập trình,
I want Managed block cho tôi biết cách gọi CLI, Skill nào dùng cho việc gì, và khi nào không dùng Framework,
So that tôi dùng đúng Skill mà không phải đoán, và không nạp cùng một hướng dẫn hai lần.

**Acceptance Criteria:**

**Given** hàm dựng thân Managed block của `hosts`
**When** dựng thân cho bất kỳ tổ hợp Host nào
**Then** thân có ba mục: thứ tự phân giải CLI (đọc từ dữ liệu của Story 8.6), bảng chọn Skill với mỗi dòng một Skill trong danh mục kèm câu `Use when` lấy từ Hợp đồng workflow, và luật không kích hoạt cho việc không có UI (backend, API, SQL, hạ tầng)
**And** thân giữ câu về Token bridge mà Story 7.1b thêm vào nguồn Managed block (cùng điều kiện công nhận như `FND-001`; token đã bridge và đã phê duyệt không sinh Issue; repo dùng Token bridge, đã phê duyệt hay chưa, nhận `NO_NEW_ISSUES`, không nhận `PASS`), viết bằng tiếng Anh
**And** validator fail và nêu mục thiếu khi một thân fixture bị bỏ bất kỳ mục nào trong ba mục hoặc bỏ câu Token bridge

**Given** bảng Host: Claude Code đọc `CLAUDE.md`; Codex đọc `AGENTS.md`; Gemini CLI đọc `GEMINI.md`; Antigravity đọc `AGENTS.md` và `GEMINI.md`
**When** `init --apply` với `--agents antigravity`, `--agents codex,antigravity`, `--agents gemini,antigravity`, `--agents claude,codex`, `--agents codex,gemini,antigravity`
**Then** Managed block được ghi lần lượt vào đúng `AGENTS.md`; `AGENTS.md`; `GEMINI.md`; `CLAUDE.md` và `AGENTS.md`; `AGENTS.md` và `GEMINI.md` (tập file hướng dẫn nhỏ nhất phủ mọi Host đã chọn, nếu bằng nhau thì theo thứ tự bảng Host)
**And** với bốn tổ hợp đầu, không Host nào đã chọn đọc được hai file có Managed block; với tổ hợp cuối, trùng không tránh được (Antigravity đọc cả hai file) nên kế hoạch của `init --dry-run --json` có trường nêu Host và hai file, và `uxui doctor --json` trên project đã cài trả finding `DUPLICATE_INSTRUCTION_SOURCE` (cảnh báo, không phải lỗi; AD-16); story này là nơi đầu tiên phát mã đó nên thêm `DUPLICATE_INSTRUCTION_SOURCE` vào enum Reason code của `kernel` với loại `warning`, không trạng thái, không exit code, và test duyệt enum của Story 1.2a pass

**Given** fixture có `CLAUDE.md` mà dòng đầu là `@AGENTS.md` (như cấu trúc hướng dẫn của Chuẩn đích, xem `research/target-repo.md` mục 2.1)
**When** chạy `init --dry-run --json` rồi `--apply` với `--agents claude,codex` và với `--agents claude`
**Then** ở cả hai lượt Managed block chỉ được ghi vào `AGENTS.md`, `CLAUDE.md` giữ nguyên hash, và kế hoạch nêu `CLAUDE.md` không nhận Managed block riêng vì đã import `AGENTS.md`
**And** planner trong `lifecycle` đọc dòng import của file hướng dẫn hiện có và truyền vào hàm thuần của `hosts` làm tham số; `hosts` không đọc đĩa (AD-8, AD-16)

**Given** `AGENTS.md` của Framework (bản alpha.1 viết tiếng Việt, 218 chữ cái có dấu, kể cả mục 4 và mục 6 do Story 7.1b sửa) và `DESIGN.md` (bản alpha.1 đã tiếng Anh), cả hai đi trong Runtime qua `CONSUMER_TOP_FILES` của `uxui_cli/release_builder.py`, cùng thân Managed block
**When** story dịch mọi phần tiếng Việt của hai nguồn này sang tiếng Anh, giữ đủ bảy mục của `AGENTS.md` và các câu Story 7.1b thêm (Token bridge đã phê duyệt không sinh Issue nhưng repo dùng Token bridge nhận `NO_NEW_ISSUES`, không nhận `PASS`, ở mục 4; `NO_NEW_ISSUES` và `PARTIAL` không phải `PASS` ở mục 6), rồi test quét nội dung
**Then** không có ký tự tiếng Việt có dấu (NFR-7) và không có đường dẫn tuyệt đối; test này fail trên checkout ngay trước story
**And** mọi đường dẫn Skill nhắc tới trỏ tới thư mục Projection trong Consumer repo, không trỏ tới `skills/` của Framework

**Given** `CLAUDE.md` có sẵn nội dung người dùng ngoài marker
**When** chạy `init --apply` hai lần liên tiếp
**Then** nội dung ngoài marker giữ nguyên hash, lần chạy thứ hai ghi 0 byte
**And** việc phân tích và gộp marker chỉ nằm trong `lifecycle` (AD-8); `hosts` chỉ trả thân block

**Given** Consumer repo alpha.1 có Managed block sáu dòng cũ chưa sửa tay
**When** `update --apply`
**Then** block được thay bằng block ba mục kèm câu Token bridge
**And** nếu block cũ đã bị sửa tay thì lệnh dừng theo FR-2 với exit 4, Reason code `MODIFIED_MANAGED_BLOCK` (mã alpha.1, giữ nguyên nghĩa), và file giữ nguyên hash

**Covers:** FR-32, FR-28 · **Spine:** AD-5, AD-8, AD-16, AD-15 · **Audit:** SA-14, SA-18

### Story 8.8: Install Claude and Codex Adapters for Real in CI

As a người bảo trì Framework,
I want Host adapter của Claude Code và Codex được thêm marketplace, cài plugin và liệt kê Skill thật trong CI,
So that chữ PASS của Host adapter đến từ một lượt cài thật, không từ việc kiểm file.

**Acceptance Criteria:**

**Given** Host adapter Claude Code sinh bởi generator
**When** liệt kê file
**Then** marketplace nằm ở `adapters/claude/.claude-plugin/marketplace.json` với `name`, `owner`, `plugins[]` mỗi mục có `name` và `source` dạng `./…`; không còn `adapters/claude/marketplace.json`
**And** test mang ID `SA-04` trong tên kiểm vị trí này, fail trên alpha.1, pass sau khi sửa; mục `SA-04` trong sổ hồi quy audit chuyển `closed` kèm tên test

**Given** Host adapter Codex sinh bởi generator
**When** đọc `.agents/plugins/marketplace.json` và manifest plugin
**Then** marketplace có `name` và mỗi `plugins[]` có `name`, `source: {"source": "local", "path": "./…"}`, `policy` (`installation`, `authentication`), `category`; manifest dùng khoá `skills`, không có `skillsDir`, `runtimeApiRange`, `schemaVersion`
**And** test mang ID `SA-03` trong tên kiểm các trường này, fail trên alpha.1, pass sau khi sửa; mục `SA-03` trong sổ hồi quy audit chuyển `closed` kèm tên test

**Given** job CI cài thử trên Linux, phiên bản Claude Code và Codex CLI ghim trong workflow kèm hash của gói cài (cài lệch phiên bản hoặc lệch hash thì job dừng), `HOME` và `CODEX_HOME` là thư mục tạm
**When** job chạy `claude plugin marketplace add`, `claude plugin install`, liệt kê Skill, rồi `codex plugin marketplace add`, cài plugin, liệt kê Skill
**Then** số Skill mỗi Host thấy bằng số Skill trong Hợp đồng workflow; lệch thì job exit khác 0
**And** job ghi file kết quả JSON nêu Host, phiên bản CLI của Host, trạng thái `PASS`, `FAIL` hoặc `NOT_RUN` cho từng Host; chỉ Host qua đủ các bước cài và liệt kê Skill mới được ghi `PASS`

**Given** job cài thử nằm trong workflow riêng, không thuộc tập check bắt buộc của cổng PR lõi (bộ test Python, Bộ hồi quy âm, kiểm drift file sinh), chạy trên runner trống không có biến xác thực nào của Host
**When** bước kiểm trước của job chạy, cho từng Host, lệnh in phiên bản và lệnh thêm marketplace ở chế độ không tương tác (stdin đóng, giới hạn thời gian khai thành hằng có tên trong workflow)
**Then** Host nào có lệnh đòi đăng nhập, chờ nhập liệu, hết thời gian hoặc lỗi mạng thì được ghi `NOT_RUN` kèm lý do trong file kết quả JSON và các bước cài sau của Host đó không chạy
**And** lỗi của job này không làm fail cổng PR lõi: một test đọc các file trong `.github/workflows/` và khẳng định job cài thử nằm trong file workflow khác với file của cổng PR lõi, và không job nào của cổng lõi có `needs` trỏ tới nó

**Given** Projection nằm trong Host adapter của Claude Code và Codex
**When** test so hash
**Then** mọi `SKILL.md` trong Host adapter có hash bằng file tương ứng trong `skills/` của Framework

**Covers:** FR-29 · **Spine:** AD-15, AD-16, AD-18 · **Audit:** SA-03, SA-04, SA-05, DOC-02, TP-07

### Story 8.9: Align Gemini and Antigravity Adapters with Host Specs

As a người rà soát,
I want Host adapter Gemini CLI chỉ dùng trường có trong đặc tả, Antigravity không còn adapter không ai đọc, và trạng thái mỗi Host adapter ghi đúng loại bằng chứng,
So that bảng tương thích chỉ khẳng định điều đã chạy thật.

**Acceptance Criteria:**

**Given** `adapters/gemini/gemini-extension.json` sinh bởi generator
**When** test so khoá với danh sách của đặc tả (`name`, `version`, `description`, `migratedTo`, `mcpServers`, `contextFileName`, `excludeTools`, `plan`, `settings`, `themes`)
**Then** không có khoá nào ngoài danh sách (bỏ `skills`, `commands`, `runtimeApiRange`)

**Given** Hợp đồng workflow
**When** generator sinh lệnh Gemini trong `adapters/gemini/commands/uxui/`
**Then** mỗi Skill người dùng gọi được (`userInvocable: true` trong Hợp đồng workflow, Story 8.2) có đúng một file lệnh; số file lệnh bằng số Skill đó (alpha.1 chỉ có 7)

**Given** quyết định cho Antigravity: không có nơi tiêu thụ thật cho `adapters/antigravity/manifest.json`
**When** story hoàn tất
**Then** thư mục `adapters/antigravity/` bị gỡ khỏi generator và khỏi git; bảng Host ghi Antigravity không có Host adapter, nhận Skill qua Projection `.agents/skills` và Managed block trong `AGENTS.md`
**And** `uxui init --agents antigravity --apply` trên fixture vẫn tạo `.agents/skills/` và Managed block trong `AGENTS.md`

**Given** file kết quả của job cài thử (Story 8.8) và kết quả kiểm schema
**When** sinh trạng thái Host adapter
**Then** trạng thái được ghi thành file kết quả JSON theo định dạng do story này khai bằng một JSON Schema được track kèm test (Story 10.3 sau này đọc đúng định dạng đó) (tên Check, trạng thái, lệnh tái lập, hệ điều hành, phiên bản Python, `GITHUB_RUN_ID`); Host có lượt cài thật thành công ghi `PASS`; Host chỉ qua kiểm schema (Gemini CLI) ghi `SCHEMA_ONLY`; Host không có lượt nào ghi `NOT_RUN`
**And** test fail khi một Host được ghi `PASS` mà file kết quả không có lượt cài thật cho Host đó

**Given** `docs/compatibility.md` ở R2, nơi dòng Host adapter được sửa tay theo file kết quả JSON (Story 10.3 sau này là generator duy nhất của tài liệu)
**When** test so dòng Host adapter với file kết quả JSON
**Then** mọi dòng khớp; test mang ID `SA-05` trong tên fail trên alpha.1 (ghi `MANIFEST_PASS`, `ADAPTER_GENERATED`, `ADAPTER_VALIDATED`), pass sau khi sửa; mục `SA-05` trong sổ hồi quy audit chuyển `closed` kèm tên test

**Covers:** FR-29 · **Spine:** AD-15, AD-16 · **Audit:** SA-05, SA-15, DOC-02

### Story 8.10: Validate Skill References and Description Budget

As a người bảo trì Framework,
I want validator từ chối Skill nhắc tới đường dẫn, lệnh CLI hoặc Task hint không tồn tại, và danh mục vượt ngân sách mô tả,
So that mọi chỉ dẫn trong Skill chạy được trên Consumer repo sau khi cài.

**Acceptance Criteria:**

**Given** tập đường dẫn của cây Consumer repo dựng bằng `init --apply` trên fixture với mọi Host, do test trong `tests/hosts/` tạo bằng cách gọi CLI qua trình thông dịch đang chạy (AD-19) rồi truyền vào hàm kiểm Skill của `hosts` làm tham số
**When** validator quét đường dẫn trong mọi `SKILL.md`
**Then** validator fail và nêu Skill cùng đường dẫn khi đường dẫn không tồn tại trong tập đó
**And** `uxui-enterprise` tham chiếu `vendor/rulebook/patterns/…` như `uxui-banner`, và validator pass trên danh mục hiện tại

**Given** danh sách lệnh, lệnh con và cờ do test trong `tests/hosts/` suy từ bộ phân tích tham số của `cli` và truyền vào hàm kiểm Skill làm tham số
**When** validator gặp `uxui <lệnh>` hoặc cờ trong một Skill
**Then** validator fail khi lệnh, lệnh con hoặc cờ không có trong danh sách
**And** một Skill fixture nhắc `uxui verfy` làm validator fail
**And** `hosts` và `tools/validate_skills.py` không import `cli` hay `lifecycle`; test duyệt import của AD-1 pass mà không thêm mục nào vào danh sách cạnh tạm

**Given** Hợp đồng workflow
**When** validator gặp `--task <giá trị>` trong một Skill
**Then** validator fail khi giá trị không phải `defaultTaskHint` khai trong Hợp đồng workflow cho Skill đó

**Given** trường `descriptionBudget` khai ở gốc Hợp đồng workflow (Story 8.2, mặc định 6000 ký tự)
**When** tổng ký tự `description` của danh mục vượt ngân sách
**Then** validator fail và in tổng đo được cùng ngân sách
**And** danh mục hiện tại nằm trong ngân sách

**Given** job CI
**When** chạy `tools/validate_skills.py` (các luật chỉ cần Hợp đồng workflow và `skills/`) và test trong `tests/hosts/` (các luật cần cây sau khi cài và danh sách lệnh CLI)
**Then** bất kỳ bên nào exit khác 0 làm job fail

**Covers:** FR-33 · **Spine:** AD-1, AD-15, AD-19 · **Audit:** SA-17, SA-20

### Story 8.11: Detect Duplicate Skills From User-Level Plugins

As a người dùng Consumer repo,
I want `doctor` báo khi Skill của Framework cùng có trong Projection của repo và trong plugin hoặc thư mục Skill cấp người dùng,
So that tôi biết vì sao agent thấy cùng một Skill hai lần và gỡ một nguồn.

**Acceptance Criteria:**

**Given** bảng Host khai, cho mỗi Host, các thư mục Skill cấp người dùng và nguồn plugin cấp người dùng (Claude Code `~/.claude/skills` và plugin ghi trong `~/.claude/plugins/installed_plugins.json`; Codex và Antigravity `~/.agents/skills`; Gemini CLI `~/.gemini/skills`, `~/.agents/skills`), mỗi mục kèm URL tài liệu đã đối chiếu
**When** story hoàn tất
**Then** hàm dịch vụ `doctor` của package `context` lấy danh sách cần quét từ hàm thuần của `hosts` và trả finding `DUPLICATE_SKILL_SOURCE`; lệnh CLI và tool MCP `uxui_doctor` gọi cùng hàm đó, không ghép trong `cli` (AD-23)
**And** plugin Claude Code được lấy từ `installPath` của các mục trong `installed_plugins.json`, chỉ tính plugin đang bật trong `enabledPlugins` của `~/.claude/settings.json`; mục `scope: "project"` chỉ tính khi `projectPath` là gốc Consumer repo đang kiểm; không glob thư mục `~/.claude/plugins`; file thiếu hoặc không phân tích được thì bỏ qua nguồn plugin, không làm `doctor` lỗi

**Given** `HOME` tạm có plugin Claude Code chứa `uxui-build`, được ghi trong `installed_plugins.json` với `scope: "user"` và đang bật trong `enabledPlugins`, và project có `.claude/skills/uxui-build/`
**When** chạy `uxui doctor --json`
**Then** Envelope có `status: "ISSUES_FOUND"` và finding `DUPLICATE_SKILL_SOURCE` nêu tên Skill, Host và hai đường dẫn
**And** cùng fixture nhưng plugin bị tắt (`enabledPlugins` ghi `false`), hoặc thư mục plugin có dưới `~/.claude/plugins/cache/` mà không có mục trong `installed_plugins.json` → không có finding `DUPLICATE_SKILL_SOURCE`

**Given** `HOME` tạm có `~/.agents/skills/uxui-verify/`, project cài với Host `codex,gemini,antigravity` và có `.agents/skills/uxui-verify/`
**When** chạy `uxui doctor --json`
**Then** có ba finding `DUPLICATE_SKILL_SOURCE`, mỗi finding cho một trong Codex, Gemini CLI, Antigravity

**Given** `HOME` tạm rỗng và project cài bình thường
**When** chạy `uxui doctor --json`
**Then** không có finding `DUPLICATE_SKILL_SOURCE`
**And** cách dò cũ tìm `.claude-plugin/skills` và `.codex-plugin/skills` trong project bị gỡ

**Given** mọi lượt `doctor` ở trên
**When** so hash cây project và `HOME` tạm trước và sau
**Then** không byte nào thay đổi (NFR-3)

**Covers:** FR-31 · **Spine:** AD-16, AD-23 · **Audit:** SA-13

## Epic 9: The Right Rules for the Task

Agent hỏi bằng tiếng Việt hoặc tiếng Anh và nhận đúng nhóm Rule cho việc đang làm trong ngân sách ngữ cảnh nhỏ. Mọi nơi so khớp Task hint (CLI, MCP, validator) gọi một hàm duy nhất của package `rules`; bảng từ khoá Việt/Anh là dữ liệu của `rules` (AD-15, AD-22). Epic dựa vào Task hint mặc định của từng Skill khai trong Hợp đồng workflow (Epic 8, Story 8.2). Thứ tự bắt buộc: Story 9.1 trước 9.2 và 9.3; Story 9.4 đứng cuối vì đo ngân sách trên kết quả của bộ so khớp mới.

### Story 9.1: Match Task Hints by Whole Words in Two Languages

As a agent lập trình,
I want Task hint được so khớp theo từ nguyên vẹn, có chuẩn hoá dấu tiếng Việt và bảng từ khoá hai ngôn ngữ,
So that `nút` và `button` cho cùng nhóm Rule và một từ như `maintain` không kéo theo Rule AI.

**Acceptance Criteria:**

**Given** package `rules`
**When** story hoàn tất
**Then** `rules` sở hữu bảng từ khoá Việt/Anh → nhóm Rule dạng file dữ liệu có trường phiên bản schema và JSON Schema, đi trong dữ liệu Rule mà `frameworkdata.open_runtime` trả (AD-4, AD-22)
**And** barrel `rules` xuất đúng một hàm so khớp Task hint; `context` gọi hàm này; `mcp` và `cli` đi qua hàm dịch vụ của `context` (AD-23); bảng `TASK_RULE_HINTS` và so khớp chuỗi con trong `context` bị gỡ (test quét nguồn không còn `k in task_norm` hay bảng từ khoá nào ngoài dữ liệu của `rules`)

**Given** hàm chuẩn hoá của `rules`
**When** chuẩn hoá một Task hint
**Then** chuỗi được đưa về NFC, hạ chữ, tách từ theo ranh giới từ Unicode, và sinh khoá phụ bỏ dấu (gồm `đ` → `d`)
**And** từ khoá nhiều từ chỉ khớp khi các từ đứng liền nhau theo đúng thứ tự

**Given** project fixture Profile `saas-erp-crm`
**When** chạy `uxui context --task "nút" --json` và `uxui context --task "button" --json`
**Then** hai tập nhóm Rule trả về bằng nhau và khác rỗng
**And** `--task "bảng dữ liệu"` và `--task "bang du lieu"` đều trả mọi Rule `TBL-*` áp dụng cho Profile; `--task "form đăng nhập"` không trả Rule `PERF-*` nào

**Given** các Task hint `maintain`, `performance`, `blueprint`
**When** so khớp
**Then** chúng không khớp nhóm của từ khoá `ai`, `form`, `print` tương ứng

**Given** mã alpha.1 (commit `a1e18fb`)
**When** chạy test mang ID `E2E-04` trong tên (cặp `bảng dữ liệu`/`bang du lieu` và `form đăng nhập`) và test mang ID `SA-01` trong tên (`--task build` trả ít nhất một Rule)
**Then** cả hai fail trên alpha.1 và pass sau khi sửa
**And** mục `E2E-04` và `SA-01` trong sổ hồi quy audit `tests/audit-regression-ledger.json` (FR-39, Story 1.1) chuyển `closed` kèm tên test; bộ test hiện có vẫn pass

**Covers:** FR-26 · **Spine:** AD-1, AD-4, AD-15, AD-22 · **Audit:** E2E-04, SA-01, MV-10, CT-12, TR-15

### Story 9.2: Reject Unknown Task Hints with Suggestions

As a agent lập trình,
I want Task hint không khớp gì bị từ chối kèm danh sách gợi ý,
So that tôi sửa Task hint ngay thay vì nhận im lặng một ngữ cảnh rỗng hoặc sai.

**Acceptance Criteria:**

**Given** project fixture
**When** chạy `uxui context --task "foo" --json`
**Then** exit 2, Envelope có `status: "ERROR"` và Reason code `TASK_HINT_NO_MATCH`
**And** Envelope có trường danh sách gợi ý gồm từ khoá có trong bảng của `rules`, sắp theo độ gần với Task hint sau chuẩn hoá, tối đa 10 mục

**Given** Reason code `TASK_HINT_NO_MATCH`
**When** đọc enum Reason code của `kernel`
**Then** mã này được thêm vào enum của Story 1.2a với `level: run`, trạng thái `ERROR` và exit 2 (`ERROR` không tham gia thứ tự gộp), và `exit_code` của `kernel` là nơi duy nhất ánh xạ (AD-5)

**Given** tool MCP `uxui_context` với tham số Task hint `foo`
**When** gọi tool
**Then** kết quả có `isError: true` kèm Reason code `TASK_HINT_NO_MATCH` và cùng danh sách gợi ý như CLI
**And** CLI và MCP gọi cùng hàm dịch vụ với cùng kiểu yêu cầu (AD-23); test so phần kết quả của hai đường

**Given** Task hint `"  "` hoặc không truyền `--task`
**When** chạy `uxui context --json`
**Then** hành vi giữ như trước story (không có Task hint thì không lọc theo Task hint), exit 0

**Covers:** FR-26 · **Spine:** AD-5, AD-15, AD-23 · **Audit:** SA-01, E2E-04

### Story 9.3: Prove Task Hint Quality per Skill and Question Set

As a người bảo trì Framework,
I want một test chứng minh Task hint mặc định của mỗi Skill trả Rule MUST đúng nhóm, và một bộ câu hỏi gán nhãn đo precision và recall,
So that chất lượng lọc Rule được giữ bằng số đo trong CI, không bằng cảm nhận.

**Acceptance Criteria:**

**Given** danh mục Skill trong Hợp đồng workflow, mỗi mục khai `defaultTaskHint` và `defaultProfile` (bản alpha.1 của `workflows/workflow-contracts.json`: `uxui-banner` → `landing-content`, `uxui-ai` → `ai-native`, `uxui-enterprise` → `saas-erp-crm`, 15 Skill còn lại `all`), và file nhãn trong `tests/rules/` ghi nhóm Rule mong đợi cho Task hint mặc định của từng Skill
**When** test chạy hàm so khớp của `rules` với `defaultTaskHint` của từng Skill trên project fixture mang Profile bằng `defaultProfile` của chính Skill đó (`all` dùng fixture Profile `saas-erp-crm`)
**Then** mỗi Skill nhận ít nhất một Rule MUST thuộc nhóm mong đợi; test lặp trên toàn bộ danh mục và đọc Profile từ Hợp đồng workflow, không từ danh sách chép tay
**And** thêm một Skill vào Hợp đồng workflow mà không có nhãn làm test fail và nêu tên Skill

**Given** bảng từ khoá của `rules` (Story 9.1) và chỉ mục Rule
**When** test duyệt mọi tiền tố nhóm và Rule ID đích trong bảng
**Then** mỗi tiền tố khớp ít nhất một Rule và mỗi Rule ID có trong chỉ mục; test fail và nêu từ khoá cùng đích không khớp
**And** tiền tố `MBN-` mang sang từ `TASK_RULE_HINTS` của alpha.1 (`uxui_cli/context.py:30-31`, `:41`; khớp 0 Rule trong `rule-index.json`) được thay bằng `MED-` ở mọi từ khoá, và `banner`, `hero` trỏ thêm `LND-`

**Given** bộ câu hỏi gán nhãn trong `tests/rules/`
**When** đếm
**Then** bộ có ít nhất 40 câu, số câu tiếng Việt và tiếng Anh chênh nhau không quá 2; mỗi câu ghi tập nhóm Rule mong đợi `[ASSUMPTION: 40 câu]`

**Given** bộ câu hỏi gán nhãn
**When** test so tập nhóm Rule trả về với nhãn, gộp vi mô trên toàn bộ câu
**Then** precision ≥ 0,8 và recall ≥ 0,8 `[ASSUMPTION: ngưỡng 0,8]`
**And** test in precision, recall và danh sách câu sai ra stderr

**Given** job CI ở mỗi PR
**When** chạy bộ test
**Then** hai test trên chạy và fail job khi dưới ngưỡng

**Covers:** FR-26, FR-56 · **Spine:** AD-15, AD-19, AD-22 · **Audit:** SA-01, E2E-04

### Story 9.4: Return Compact Context by Default and Full Rules by ID

As a agent lập trình,
I want `uxui context` trả tóm tắt gọn theo mặc định và toàn văn Rule khi tôi hỏi theo ID,
So that ngữ cảnh của tôi không bị chiếm bởi văn mẫu lặp lại mà tôi vẫn đọc được đầy đủ Rule cần thiết.

**Acceptance Criteria:**

**Given** project fixture Profile `saas-erp-crm`
**When** chạy `uxui context --task <hint> --json` với mỗi Task hint mặc định của danh mục Skill và mỗi câu trong bộ câu hỏi của Story 9.3
**Then** Envelope của mỗi lượt ≤ 8 KB tính bằng byte UTF-8 `[ASSUMPTION: 8 KB]`
**And** tóm tắt vẫn liệt kê ID của mọi Rule MUST áp dụng cho Task hint đó (đối trọng SM-C3)

**Given** Rule `FND-001`
**When** chạy lệnh CLI lấy Rule theo ID và gọi tool MCP `uxui_rules` với cùng ID
**Then** cả hai trả toàn văn Rule, phần kết quả giống nhau
**And** tham số, giá trị mặc định và phân trang của hai đường suy từ cùng một kiểu yêu cầu (AD-23)

**Given** kết quả mặc định của `uxui context`
**When** test duyệt mọi trường văn bản tự do của các Rule trong kết quả có ít nhất hai Rule
**Then** không trường nào mang cùng một giá trị trên mọi Rule; giá trị chung (ví dụ `evidence`) xuất hiện đúng một lần ở cấp trên của kết quả

**Given** Envelope alpha.1 của `uxui context`
**When** so hình dạng
**Then** mọi trường cấp Envelope của alpha.1 giữ nguyên vị trí, chỉ thêm trường (AD-5)
**And** khi truyền cờ yêu cầu toàn văn, mỗi mục Rule có đủ các trường của mục Rule alpha.1; chỉ tóm tắt mặc định lược trường văn bản của từng Rule

**Given** fixture monorepo có ít nhất 9 App scope trong `design.config.json` (như 9 app UI của Chuẩn đích, xem `research/target-repo.md` mục 2.2), trong khi alpha.1 nhúng nguyên `config` và `detectedStack` vào kết quả (`uxui_cli/context.py:261-263`)
**When** chạy `uxui context --task <hint> --json` có và không có `--app-scope` với mỗi Task hint mặc định của danh mục Skill
**Then** ở chế độ mặc định, `config`, `detectedStack` và `appScopeProfiles` giữ vị trí và giữ đủ mọi khoá; chỉ GIÁ TRỊ của các danh sách theo App scope bị cắt (`config.scopes`, `config.sourceRoots`, `detectedStack.appScopes`, `.workspaces`, `.suggestedSourceRoots`, `.unsupportedExtensions`, `appScopeProfiles`): có `--app-scope` thì chỉ còn mục của App scope đang chọn; không có `--app-scope` thì `config.scopes` là mục lục mỗi App scope chỉ còn tên, Profile và số File UI, các danh sách theo App scope khác chỉ còn tên, danh sách source root để rỗng; trường thêm `appScopeDetail` cho biết dạng đã cắt; mỗi Envelope ≤ 8 KB `[ASSUMPTION: 8 KB]` (cập nhật 2026-12-13 theo quyết định điều phối: cắt giá trị, giữ khoá)
**And** số File UI được tính bằng hàm thuần chọn File UI theo App scope của `config` (Story 5.1), cùng định nghĩa mà engine verify áp; `context` không import `verify`, và test duyệt import của AD-1 pass
**And** cờ yêu cầu toàn văn trả nguyên `config`, `detectedStack` và `appScopeProfiles`; với cấu hình một-scope của alpha.1, hai trường này ở chế độ mặc định giống hệt alpha.1

**Covers:** FR-27 · **Spine:** AD-1, AD-5, AD-9, AD-15, AD-23 · **Audit:** E2E-06, MV-09

## Epic 10: Self-Generated Evidence and a Maintainable Codebase

Người rà soát đọc tài liệu trạng thái sinh từ đầu ra CI; Release artifact dựng lại cho cùng checksum trên Linux, macOS và Windows với dependency khoá kèm hash; mã tuân giới hạn kích thước, qua lint, kiểm kiểu và ngưỡng độ phủ; sổ audit v3 được đối chiếu lại. Thứ tự bắt buộc: Story 10.1 trước 10.2 (build đa hệ điều hành dùng lockfile và file ràng buộc build); Story 10.4 (tái cấu trúc) trước 10.5 (cổng chất lượng), để CI không đỏ vì file cũ quá cỡ.

### Story 10.1: Lock Dependencies With Hashes and Generate the SBOM

As a người bảo trì Framework,
I want dependency lúc chạy khoá kèm hash ở một lockfile, dependency lúc build ghim kèm hash, và SBOM sinh từ lockfile,
So that mọi bản dựng dùng đúng các gói đã duyệt và người rà soát thấy đủ dependency bắc cầu.

**Acceptance Criteria:**

**Given** `pyproject.toml` là nơi duy nhất khai dependency trực tiếp
**When** chạy `uv lock` bằng uv 0.13.14 rồi `uv export` kèm hash
**Then** repo có lockfile và file xuất mà mọi dòng gói đều có `--hash=sha256:`
**And** `tools/requirements.txt` và `tools/requirements-browser.txt` bị gỡ hoặc sinh từ lockfile, và một test fail khi còn danh sách dependency khai tay ngoài `pyproject.toml`

**Given** file ràng buộc build ghim chính xác `setuptools` (≥ 84.1) kèm hash
**When** CI và workflow phát hành build wheel
**Then** chúng cài dependency build bằng `pip install --require-hashes` theo file đó, và build fail khi một hash không khớp

**Given** mẫu CI cho Consumer repo `templates/ci/uxui-verify.yml` (đang kiểm SHA-256 file wheel rồi `pip install` từ Story 1.9b)
**When** chuyển mẫu sang lockfile
**Then** mẫu cài bằng `pip install --require-hashes -r` file xuất lockfile kèm dòng wheel có hash
**And** một test chạy bước cài của mẫu với một hash dependency sai và xác nhận bước cài fail

**Given** file xuất lockfile và `cyclonedx-py` 9.0.2 ghim kèm hash trong file ràng buộc build
**When** bước build của CI chạy generator lúc build `tools/build_sbom.py`, generator này gọi `cyclonedx-py` trên chính file xuất lockfile (không đọc venv đang cài, để kết quả không phụ thuộc hệ điều hành)
**Then** SBOM là CycloneDX 1.6, qua kiểm JSON Schema CycloneDX 1.6 trong CI, mỗi component có hash SHA-256 bằng hash trong file xuất, và SBOM chứa cả dependency bắc cầu, có ít nhất `referencing`, `rpds-py`, `attrs`, `webencodings`, `mdurl`, `jsonschema-specifications`
**And** SBOM ở dạng xác định: không có `serialNumber`, không có `metadata.timestamp`, component sắp theo `purl`; hai lần chạy generator trên cùng file xuất cho hai file giống từng byte
**And** generator ghi byte UTF-8 với xuống dòng LF, khoá sắp xếp, thụt 2 theo quy ước của spine, không ghi ở chế độ văn bản của hệ điều hành; file xuất dùng cho SBOM chỉ gồm dependency lúc chạy (`uv export --no-dev`), nên marker theo nền tảng của nhóm dev (ví dụ `colorama; sys_platform == "win32"` của `pytest`) không vào SBOM; một test chạy generator với `sys.platform` giả là `win32` và `linux` trên cùng file xuất và xác nhận hai file giống từng byte
**And** việc lệnh con đọc file requirements của `cyclonedx-py` 9.0.2 có giữ hash của file xuất hay không được kiểm lại trước khi thi công (`tech-verification-2026-12-11.md` mới ghi chế độ `environment`); nếu không giữ, generator điền hash từ chính file xuất

**Given** SBOM đã sinh ở bước build của CI
**When** chạy `uxui release build --sbom <đường dẫn SBOM>`
**Then** file SBOM được chép nguyên byte vào thư mục đầu ra, có dòng trong `SHA256SUMS` và mục `kind: "sbom"` trong `release-manifest.json`; hàm `build_sbom` viết tay của alpha.1 (`uxui_cli/release_builder.py`) bị gỡ, và chạy không có `--sbom` cho Release artifact không có SBOM
**And** một test ghi lại mọi tiến trình con được khởi chạy trong `uxui release build` và xác nhận chỉ có `git` (lệnh không khởi chạy công cụ ngoài, AD-2, AD-18)
**And** workflow phát hành fail khi `release-manifest.json` không có mục `kind: "sbom"`

**Given** một workflow riêng kiểm lỗ hổng dependency (`.github/workflows/dependency-audit.yml`), được workflow phát hành gọi trước bước phát hành, có mạng
**When** workflow chạy `pip-audit` ở chế độ chỉ đọc file xuất lockfile có hash
**Then** workflow fail khi còn lỗ hổng đã có bản sửa, in ID lỗ hổng cùng phiên bản sửa, và workflow phát hành dừng theo
**And** một bước tự kiểm trong chính workflow đó chạy cùng lệnh trên lockfile fixture có gói dính lỗ hổng đã có bản sửa và xác nhận lệnh trả mã khác 0
**And** bộ test chặn mạng của Story 3.2 không chứa phép quét lỗ hổng nào cần mạng

**Covers:** FR-18 · **Spine:** AD-2, AD-18 · **Audit:** MV-12, TP-12

### Story 10.2: Reproduce Identical Release Checksums on Three OSes

As a người rà soát,
I want cùng một commit cho cùng `SHA256SUMS` khi build trên Linux, macOS và Windows,
So that tôi kiểm được Release artifact bằng cách tự dựng lại trên bất kỳ hệ điều hành nào.

**Acceptance Criteria:**

**Given** bộ ghi ZIP trong `release`
**When** ghi mỗi entry
**Then** `create_system`, quyền file, thời gian, thứ tự entry, phương thức và mức nén là hằng có tên trong `release`, không phụ thuộc hệ điều hành đang chạy
**And** một test đọc mọi entry của ZIP và xác nhận các trường đó bằng hằng

**Given** job CI `reproducible-build` trên cùng commit ở Linux, macOS và Windows, mỗi hệ điều hành tự sinh SBOM bằng generator của Story 10.1 từ cùng file xuất lockfile rồi chạy `uxui release build --sbom`
**When** job so ba file `SHA256SUMS`
**Then** ba file giống nhau từng byte, kể cả dòng của SBOM; khác nhau thì job fail và in tên file có checksum lệch

**Given** checkout trên Windows với `core.autocrlf=true` và `.gitattributes` do Story 1.3 thêm
**When** chạy `uxui release build` trên cùng commit
**Then** `SHA256SUMS` giống từng byte bản dựng trên Linux

**Covers:** FR-18 · **Spine:** AD-18 · **Audit:** MV-14

### Story 10.3: Generate Status Documents From CI Results

As a người rà soát,
I want báo cáo xác minh và bảng tương thích được sinh từ kết quả chạy của CI,
So that mỗi dòng trạng thái truy được về một lượt chạy máy.

**Acceptance Criteria:**

**Given** các job CI kiểm package, Bản cài CLI, bộ trình duyệt, Bộ hồi quy âm, Host adapter và MCP
**When** mỗi job xong
**Then** nó ghi một file kết quả JSON có tên Check, trạng thái theo bảng PRD §3 cộng `SCHEMA_ONLY` cho Host adapter (FR-29), lệnh tái lập, hệ điều hành, phiên bản Python và mã lượt chạy (`GITHUB_RUN_ID`)
**And** job chỉ ghi `PASS` khi mọi phép kiểm nó khai đã chạy và đạt; phép kiểm bị bỏ qua, `NOT_RUN` hoặc chỉ kiểm schema làm trạng thái của job là `PARTIAL`, `NOT_RUN` hoặc `SCHEMA_ONLY` tương ứng, không bao giờ `PASS`; dòng về `uxui verify` chép nguyên trạng thái Envelope, nên `PASS` ở đó mang đúng nghĩa của PRD §3 (mọi Check tầng `static` áp dụng đã chạy trên mọi File UI trong phạm vi, không Issue, không khoảng miễn)

**Given** file kết quả của một lượt CI được commit vào thư mục kết quả trạng thái
**When** chạy generator tài liệu trạng thái
**Then** `docs/v4-verification-report.md` và `docs/compatibility.md` được sinh lại, mang dấu sinh, và mỗi dòng có lệnh tái lập và mã lượt chạy
**And** generator này là generator duy nhất của `docs/compatibility.md`; dòng Host adapter đọc từ file kết quả JSON Host adapter do Story 8.9 ghi, và test so khớp do Story 8.9 thêm được thay bằng kiểm lệch file sinh
**And** dòng không có file kết quả tương ứng được ghi «chưa xác minh», không bao giờ là `PASS`; generator chép trạng thái từ file kết quả, không tự nâng trạng thái nào lên `PASS`, và `SCHEMA_ONLY` của Host adapter hiện nguyên chữ, không được gộp vào `PASS`

**Given** một bản sao trong đó một dòng của `docs/compatibility.md` bị sửa tay từ «chưa xác minh» thành `PASS`
**When** chạy kiểm lệch file sinh của CI
**Then** kiểm lệch fail và nêu `docs/compatibility.md`
**And** cùng phép thử với `docs/v4-verification-report.md` cũng fail

**Given** tài liệu đã sinh
**When** một test đếm dòng trạng thái
**Then** 100% dòng `PASS` có mã lượt chạy tồn tại trong file kết quả đã commit

**Covers:** FR-37 · **Spine:** AD-15, AD-19

### Story 10.4: Split Remaining Oversized Files Below the Line Limit

As a người bảo trì Framework,
I want mọi file mã còn vượt 300 dòng được tách theo miền vào package và thư mục test đúng spine,
So that mỗi thay đổi sau chỉ đụng một file một concern và cổng kích thước bật được trong CI.

**Acceptance Criteria:**

**Given** danh sách file `.py` trong `uxui_cli/`, `tools/` và `tests/` quá 300 dòng tại đầu story (mốc alpha.1: `uxui_cli/lifecycle.py` 1146, `tests/test_v4_suite.py` 645, `uxui_cli/mcp_server.py` 384, `tools/build_skills.py` 368, `uxui_cli/main.py` 344; phần đã được epic trước tách thì bỏ qua)
**When** tách từng file
**Then** mỗi phần nằm trong package miền theo Structural Seed của spine và đi qua barrel, không file nào vượt 300 dòng
**And** `uxui_cli/main.py` được tách vào package `uxui_cli/cli/` (barrel, `CLAUDE.md`, `__main__.py`); entry point `uxui` trong `pyproject.toml` đổi sang `uxui_cli.cli:main`, và hai test đang gọi `python -m uxui_cli.main` (`tests/test_v4_suite.py:449`, `:532` ở alpha.1) đổi sang `python -m uxui_cli.cli`

**Given** test duyệt AST sơ đồ import của spine
**When** chạy sau khi tách
**Then** không có cạnh mới ngoài sơ đồ và không có import sâu
**And** mọi module được tách bị gỡ khỏi danh sách chuyển tiếp của test AST, và bảng bí danh của test AST (quy module phẳng còn lại như `uxui_cli/main.py` về nút sơ đồ) rỗng sau story này; nếu `uxui_cli/main.py` còn được giữ cho `python -m uxui_cli.main` thì quyết định đó ghi trong changelog và file chỉ còn một dòng import từ barrel `cli`, được test AST quy về nút `cli` mà không cần bảng bí danh

**Given** bộ test và Bộ hồi quy âm
**When** chạy trước và sau story
**Then** cả hai vẫn pass, số test thu thập được không giảm, và Envelope `--json` của `status`, `verify`, `init --dry-run`, `skills list` trên cùng fixture giống nhau sau khi bỏ trường thời gian và mã lượt chạy

**Covers:** FR-40 · **Spine:** AD-1, AD-19 · **Audit:** LC-U1

### Story 10.5: Enforce Size Lint Type and Coverage Gates in CI

As a người bảo trì Framework,
I want CI kiểm kích thước file, lint, kiểu và ngưỡng độ phủ trên bộ test chia theo miền,
So that chất lượng mã không trượt lại sau khi đã đạt.

**Acceptance Criteria:**

**Given** job CI `quality`
**When** một file `.py` trong `uxui_cli/`, `tools/` hoặc `tests/` vượt 360 dòng
**Then** job fail và in tên file cùng số dòng
**And** file từ 301 đến 360 dòng phải có trong một danh sách dung sai được track kèm lý do, nếu không job fail

**Given** bộ lint và bộ kiểm kiểu được ghim trong nhóm dependency dev của lockfile
**When** job `quality` chạy trên `uxui_cli/` và `tools/`
**Then** cả hai trả 0 lỗi; một lỗi lint hoặc lỗi kiểu mới làm job fail
**And** cấu hình lint fail khi gặp `except` rỗng

**Given** `tests/`
**When** liệt kê thư mục
**Then** mỗi package miền trong `uxui_cli/` có thư mục test cùng tên trong `tests/`, và một test fail khi package miền thiếu thư mục test

**Given** độ phủ `uxui_cli` đo cả tiến trình con (coverage `patch = subprocess`)
**When** job `coverage` chạy toàn bộ test
**Then** job fail khi độ phủ câu lệnh dưới 88% hoặc độ phủ nhánh dưới 75%, mỗi ngưỡng kiểm riêng `[ASSUMPTION: mốc nền là 85,8% và 70,6%]`
**And** hai ngưỡng khai một lần trong `pyproject.toml`

**Covers:** FR-40 · **Spine:** AD-19 · **Audit:** TP-14, TP-20

### Story 10.6: Consolidate the Release Builder and Clean Up the Repo

As a người bảo trì Framework,
I want chỉ còn một bộ dựng bản phát hành, Bộ hồi quy âm mang đúng tên ở mọi nơi, và repo có luật ignore cùng tài liệu bảo mật,
So that người đóng góp không sửa nhầm bộ dựng cũ và file bí mật không bao giờ bị commit.

**Acceptance Criteria:**

**Given** hai bộ dựng `tools/release.py` và bộ dựng trong `release`
**When** gỡ `tools/release.py` và cho `tools/run_suite.py` cùng mọi nơi gọi dùng hàm của `release`
**Then** `grep` trên mã được track không còn bộ dựng ZIP thứ hai, và Release artifact dựng trước và sau story có `SHA256SUMS` giống nhau trên cùng commit

**Given** tên cũ «mutation» của Bộ hồi quy âm trong tên file, tên hàm, khoá JSON kết quả, tài liệu và workflow (`tools/mutation_tests.py`, `run_mutations`, `rule_mutation`, `mutation-results.json`, khoá `mutations` trong `tools/release_gate.py`, «Mutation Suite» trong `docs/v4-verification-report.md`, «browser/mutation suite» trong `README.md`)
**When** đổi sang tên của Bộ hồi quy âm (`tools/negative_regression.py`, `negative-regression-results.json`)
**Then** `git ls-files` không còn đường dẫn chứa `mutation`, và `git grep -inE 'mutation[ _-]?(tests?|results?|suite|checks?|famil(y|ies))|run_mutations|rule_mutation'` chỉ còn trả dòng trong `CHANGELOG.md`, `_bmad-output/`, `docs/SPEC.md`, `docs/PLAN.md` và `governance/audit-register.md`
**And** chữ «mutation» theo nghĩa nghiệp vụ được giữ nguyên và không bị test bắt: khoá `mutationPath` trong `workflows/workflow-contracts.json`, «Mutations nhạy cảm» trong `core/security-privacy.md`, `AGENTS.md`, `patterns/data-table.md`, các `SKILL.md`, `rule-index.json`
**And** Bộ hồi quy âm vẫn chạy đủ số case khai trong danh mục và pass

**Given** `.gitignore`
**When** kiểm bằng `git check-ignore`
**Then** `build/`, `.coverage`, `htmlcov/`, `.env`, `.env.*` và thư mục egg-info đều bị ignore, và một test fail khi thiếu mẫu nào

**Given** gốc repo
**When** liệt kê file
**Then** có `SECURITY.md` nêu cách báo lỗ hổng riêng tư và `.github/CODEOWNERS` gán chủ sở hữu cho `uxui_cli/`, `tools/`, `.github/workflows/`

**Covers:** FR-40 · **Spine:** AD-15, AD-18 · **Audit:** TP-09, TP-16, TP-18

### Story 10.7: Reconcile the V3 Audit Register

As a người rà soát,
I want 66 mục của sổ audit v3 có trạng thái v4 hiện hành kèm bằng chứng hoặc lý do ngoài phạm vi,
So that tôi biết mục cũ nào đã đóng thật và mục nào còn mở.

**Acceptance Criteria:**

**Given** `governance/audit-register.md` có 66 mục, trong đó 32 `PARTIAL` và 1 `OPEN` ở commit `a1e18fb`
**When** người bảo trì Framework đối chiếu
**Then** mỗi mục `PARTIAL` hoặc `OPEN` có cột trạng thái v4 kèm bằng chứng là tên test, ID phát hiện trong sổ hồi quy audit hoặc mã lượt chạy CI
**And** mục không xử lý trong PRD này được ghi ngoài phạm vi kèm lý do, trong đó `AUD-53` dẫn PRD §7.3

**Given** sổ đã đối chiếu
**When** một test phân tích bảng
**Then** test fail khi số mục khác 66, khi một mục `PARTIAL` hoặc `OPEN` thiếu trạng thái v4, hoặc khi bằng chứng là tên test không có trong kết quả `pytest --collect-only`

**Given** dòng đầu của sổ (`# Audit register — 66 findings (v3.0.0-rc.1)` ở `a1e18fb`)
**When** story xong
**Then** dòng đầu giữ nhãn phiên bản v3 của sổ gốc và ghi rõ là sổ v3 đã đối chiếu ở v4 kèm ngày đối chiếu dạng `YYYY-MM-DD`
**And** `governance/audit-register.md` không nằm trong danh sách đóng dấu phiên bản của Story 1.5, nên scanner phiên bản không kiểm file này; test của story xác nhận file vắng mặt trong danh sách đóng dấu

**Covers:** FR-41 · **Audit:** DOC-07

## Epic 11: Agent Experience Upgrades

Danh mục Skill gọn về nhóm lõi, người dùng bật được hook verify qua Host adapter, MCP theo kịp đặc tả hiện hành, và có số đo kích hoạt Skill trên Host thật. Epic quyết ba mục Deferred của spine: danh mục Skill sau khi gộp (Story 11.3), nơi Cursor đọc Skill (Story 11.6), và giữ lớp stdio tự viết thay vì SDK MCP (Story 11.1). Thứ tự bắt buộc: 11.1 trước 11.2; 11.3 trước 11.4; 11.4 trước 11.6 và 11.7 để Host mới và bộ đo dùng danh mục đã gộp.

### Story 11.1: Serve MCP 2026-07-28 Alongside Handshake Clients

As a agent lập trình trên một Host bất kỳ,
I want MCP server phục vụ client theo đặc tả `2026-07-28` và vẫn phục vụ client bắt tay `initialize`,
So that Host mới lẫn Host cũ đều gọi được mọi tool chỉ đọc.

**Acceptance Criteria:**

**Given** một bảng phiên bản duy nhất trong `mcp` gồm `2026-07-28`, `2025-11-25`, `2024-11-05`
**When** client gửi `server/discover` không qua `initialize`
**Then** phản hồi liệt kê đúng ba phiên bản và năng lực của server
**And** request `tools/list` rồi `tools/call` cho từng tool, mỗi request mang `_meta["io.modelcontextprotocol/protocolVersion"]: "2026-07-28"` và `clientCapabilities`, đều thành công; mọi result có `resultType: "complete"`; kết quả danh sách có `ttlMs` và `cacheScope`

**Given** client gửi `initialize` với `protocolVersion` `2025-11-25`, rồi một client khác với `2024-11-05`
**When** mỗi client gọi `tools/list` và `tools/call` cho từng tool
**Then** phiên bản thương lượng bằng phiên bản client gửi và mọi tool trả kết quả

**Given** request mang phiên bản `2099-01-01`
**When** server xử lý
**Then** server trả lỗi `-32022` kèm danh sách phiên bản hỗ trợ
**And** request kế tiếp trên cùng tiến trình vẫn được trả lời

**Given** hai lượt `tools/list` liên tiếp ở mỗi phiên bản
**When** so byte
**Then** thứ tự tool giống hệt nhau; mọi tool vẫn mang `readOnlyHint: true`, tên dạng `uxui_*`, và cây project giữ nguyên hash sau mọi lượt gọi

**Given** mỗi tool MCP và lệnh CLI tương ứng
**When** gọi với cùng đầu vào trên cùng fixture
**Then** phần kết quả giống nhau vì cả hai gọi cùng hàm dịch vụ (AD-17, AD-23)
**And** lớp stdio tự viết được giữ, không thêm dependency `mcp` (quyết định cho mục Deferred «Dùng SDK MCP chính thức»: tiếp tục hoãn)

**Given** server vừa khởi động trên stdio, chưa nhận `initialize`
**When** client gửi `tools/list` rồi `tools/call` không mang `_meta["io.modelcontextprotocol/protocolVersion"]`
**Then** mỗi request nhận lỗi JSON-RPC `-32600` nêu cần `initialize` hoặc phiên bản trong `_meta`, không tool nào chạy và tiến trình vẫn sống (đặc tả `2026-07-28` để mã lỗi cho server tự chọn; Framework chốt `-32600`); `server/discover` vẫn được trả lời mà không cần `initialize`
**And** sau khi `initialize` với `2025-11-25` thành công (có hay không `notifications/initialized`), cùng các request đó được phục vụ theo phiên bản đã thương lượng
**And** test mang ID `MV-18` của Story 4.2 (bắt buộc `initialize` trước ở giao thức cũ) vẫn pass mà không sửa ý kiểm; luật đó không áp cho request theo `2026-07-28` mang phiên bản trong `_meta`, và một test mới khẳng định request như vậy được phục vụ khi chưa có `initialize`

**Covers:** FR-13, FR-15 · **Spine:** AD-1, AD-17, AD-23 · **Audit:** MV-07, MV-18

### Story 11.2: Publish MCP Output Schemas and Rule Resource Templates

As a agent lập trình,
I want mỗi tool công bố schema đầu ra và trả dữ liệu có cấu trúc, và mỗi Rule đọc được qua một resource theo mẫu,
So that Host kiểm được kết quả tool và tôi lấy đúng một Rule mà không tải cả danh sách.

**Acceptance Criteria:**

**Given** `tools/list` ở `2026-07-28` và `2025-11-25`
**When** đọc từng tool
**Then** mỗi tool có `outputSchema` suy từ kiểu kết quả của hàm dịch vụ tương ứng (AD-23)
**And** `tools/call` trả `structuredContent` qua kiểm `jsonschema` theo `outputSchema` đó, kèm một `TextContent` chứa cùng JSON

**Given** `resources/templates/list`
**When** client gọi ở cả hai phiên bản
**Then** mảng `resourceTemplates` có một mục với `uriTemplate: "uxui://rules/{ruleId}{?projectPath}"` (RFC 6570, cùng quy ước `?projectPath=` của Story 4.4), `name`, `description`, `mimeType: "application/json"`
**And** ở `2026-07-28`, kết quả `resources/templates/list` mang `resultType: "complete"`, `ttlMs` và `cacheScope` (đã xác minh cho kết quả dạng danh sách trong `tech-verification-2026-12-11.md`), và kết quả `resources/read` mang `resultType: "complete"`; thiếu trường nào trong các trường đó thì test fail
**And** việc kết quả `resources/read` có phải mang `ttlMs` và `cacheScope` hay không chưa được xác minh: người bảo trì Framework kiểm lại trên `schema.ts` và changelog của đặc tả `2026-07-28` trước khi thi công, ghi URL và ngày vào tài liệu của `mcp`; nếu đặc tả đòi thì test đòi hai trường đó trên `resources/read`, nếu không thì server không phát chúng

**Given** project fixture có Rule `FND-001` trong Runtime
**When** client đọc `uxui://rules/FND-001` (không có `projectPath`, tức project của `--project`)
**Then** nội dung là toàn văn Rule đó từ Runtime của project này, giống phần kết quả CLI lấy Rule theo ID
**And** đọc `uxui://rules/NOPE-999` trả lỗi `-32602` và server tiếp tục chạy

**Given** chế độ nhiều repo với hai project A và B có Runtime khác nhau
**When** đọc `uxui://rules/FND-001?projectPath=<A>` rồi `uxui://rules/FND-001?projectPath=<B>`
**Then** mỗi kết quả lấy từ Runtime của đúng project được hỏi (giữ FR-14)
**And** `projectPath` trỏ ra ngoài vùng cho phép bị từ chối theo cùng quy tắc của Story 4.4 cho `uxui://config`

**Covers:** FR-15 · **Spine:** AD-17, AD-23, AD-4 · **Audit:** MV-07

### Story 11.3: Merge the Catalog Into Nine Core Skills

As a agent lập trình,
I want danh mục chỉ còn chín Skill lõi, còn tri thức theo miền là tài liệu tham chiếu nạp theo Profile,
So that tôi không phải chọn giữa các Skill chồng lấn và chỉ nạp tri thức miền khi project cần.

**Acceptance Criteria:**

**Given** Hợp đồng workflow
**When** story hoàn tất
**Then** danh mục có đúng chín Skill lõi: `uxui-setup`, `uxui-help`, `uxui-context`, `uxui-design`, `uxui-build`, `uxui-review`, `uxui-audit`, `uxui-fix`, `uxui-verify` `[ASSUMPTION: 9, theo đề xuất ở addendum]`
**And** test mang ID `SA-07` trong tên kiểm số Skill lõi bằng 9, fail trên alpha.1 (18 Skill), pass sau khi sửa; mục `SA-07` trong sổ hồi quy audit `tests/audit-regression-ledger.json` chuyển `closed` kèm tên test

**Given** chín Skill theo miền `tokens`, `theme`, `component`, `responsive`, `accessibility`, `banner`, `enterprise`, `ai`, `migrate`
**When** generator sinh Skill
**Then** mỗi miền thành một file `references/<miền>.md` trong thư mục của Skill lõi mà Hợp đồng workflow chỉ định
**And** Hợp đồng workflow khai ánh xạ Profile → tài liệu tham chiếu; `uxui context` trên fixture Profile `saas-erp-crm` liệt kê `enterprise` trong danh sách tài liệu tham chiếu, và trên fixture Profile không ánh xạ `enterprise` thì không liệt kê

**Given** schema sổ kết quả (mục Required Output Ledger) của Skill
**When** validator chạy
**Then** mỗi Skill lõi có một file ví dụ đầu ra điền đủ mọi trường của sổ kết quả; thiếu một trường thì validator fail và nêu Skill, trường

**Given** danh mục đã gộp
**When** chạy validator của Epic 8 và test Task hint của Epic 9
**Then** mọi kiểm `Use when`/`Do not use`, cờ cấm tự kích hoạt (`uxui-setup`, `uxui-fix`), tham chiếu, ngân sách mô tả và Rule MUST theo Skill đều pass

**Covers:** FR-34 · **Spine:** AD-15, AD-16 · **Audit:** SA-07, SA-08

### Story 11.4: Migrate Merged Skills Through One-Release Stubs

As a người dùng Consumer repo,
I want Skill cũ bị gộp còn một bản thay thế trỏ tới Skill lõi trong đúng một bản phát hành, và `update` không làm mất chỉnh sửa của tôi,
So that agent và thói quen gọi Skill cũ không gãy ngay, còn Projection tôi đã sửa không bị ghi đè.

**Acceptance Criteria:**

**Given** Hợp đồng workflow khai mỗi Skill bị gộp kèm Skill lõi thay thế và phiên bản cuối còn giữ bản thay thế (`4.0.0-beta.1`)
**When** generator chạy ở phiên bản `4.0.0-beta.1`
**Then** mỗi Skill bị gộp có `SKILL.md` thay thế với `description` bắt đầu bằng `Deprecated` và tên Skill lõi, thân trỏ tới Skill lõi, mang cờ cấm tự kích hoạt
**And** khi chạy generator trên bản sao với phiên bản lớn hơn `4.0.0-beta.1`, không bản thay thế nào được sinh và báo cáo của generator đếm đúng số thư mục bị xoá
**And** chuỗi `4.0.0-beta.1` trong `workflows/workflow-contracts.json` là phiên bản cuối có chủ đích, không bị scanner phiên bản của Story 1.5 kiểm vì file này không nằm trong danh sách đóng dấu

**Given** Consumer repo đã cài bản R2 với 18 Projection chưa sửa
**When** `uxui update --apply` lên `4.0.0-beta.1`
**Then** Projection của Skill lõi được thay, Projection của Skill bị gộp thành bản thay thế, Ownership manifest khớp file trên đĩa và không còn Journal dở

**Given** Consumer repo như trên nhưng `.claude/skills/uxui-theme/SKILL.md` đã bị sửa tay
**When** `uxui update --apply`
**Then** lệnh dừng theo FR-2 với exit 4, Reason code `MODIFIED_MANAGED_FILE`, ghi 0 byte, và thông báo tiếng Anh nêu đường dẫn file cùng cách xử lý

**Given** Consumer repo đã lên `4.0.0-beta.1`
**When** `uxui rollback --apply` về bản R2
**Then** 18 Projection của bản R2 trở lại với hash bằng Skill trong Runtime R2 (AD-16)

**Given** Hợp đồng workflow đánh dấu mỗi bản thay thế bằng `deprecated: true`, và validator Skill của Story 8.3, 8.10
**When** story này cập nhật validator rồi chạy trên danh mục `4.0.0-beta.1` (9 Skill lõi và 9 bản thay thế)
**Then** bản thay thế được miễn kiểm `Use when`/`Do not use` của Story 8.3, thay bằng kiểm `description` bắt đầu bằng `Deprecated` và nêu tên Skill lõi có trong danh mục; giới hạn 1024 ký tự vẫn áp; validator đòi cả hai cờ cấm tự kích hoạt trên bản thay thế ở Host có cờ, bất kể `mode`
**And** test `SA-06` của Story 8.3 chỉ lặp trên Skill không có `deprecated: true` và vẫn pass
**And** `description` của bản thay thế được tính vào ngân sách mô tả của Story 8.10, vì Gemini CLI và Antigravity không có cờ cấm tự kích hoạt nên vẫn nạp mô tả này; danh mục `4.0.0-beta.1` nằm trong ngân sách
**And** kiểm đường dẫn của Story 8.10 vẫn áp cho thân bản thay thế (đường dẫn tới Skill lõi phải tồn tại); một bản thay thế fixture trỏ tới Skill lõi không tồn tại làm validator fail

**Given** test Task hint của Story 9.3 lặp trên toàn bộ danh mục
**When** story này cập nhật test rồi chạy trên danh mục `4.0.0-beta.1`
**Then** bản thay thế `deprecated: true` không có Task hint và không cần nhãn, test bỏ qua chúng và không đòi Rule MUST cho chúng
**And** thêm một Skill không có `deprecated: true` mà không có nhãn vẫn làm test fail và nêu tên Skill

**Covers:** FR-34 · **Spine:** AD-6, AD-8, AD-16 · **Audit:** SA-06, SA-07

### Story 11.5: Ship an Opt-In Verify Hook in Host Adapters

As a người dùng Consumer repo,
I want bật được hook tự chạy verify sau khi agent sửa File UI, theo cách tôi tự thêm cấu hình,
So that agent nhận kết quả verify ngay sau khi sửa mà Framework không cài gì ngầm vào repo hay máy tôi.

**Acceptance Criteria:**

**Given** bảng Host khi bắt đầu story: với Claude Code và Codex, `tech-verification-2026-12-11.md` chỉ xác minh tên sự kiện, matcher và nơi khai hook; dạng dữ liệu sự kiện qua stdin (cấu trúc JSON, tên trường chứa đường dẫn file vừa sửa) chưa được xác minh; hook của Gemini CLI chưa được xác minh phần nào
**When** kiểm lại tài liệu hook chính thức của Claude Code, Codex và Gemini CLI trước khi thi công
**Then** mỗi mục Host có trường hook ghi tên sự kiện sau khi sửa file, cách khai matcher, dạng dữ liệu sự kiện qua stdin kèm tên trường đường dẫn file và một mẫu chép từ tài liệu, kèm URL nguồn và ngày kiểm; test fail khi Host được phát hook mà trường dạng dữ liệu, URL hoặc ngày rỗng; nội dung khớp tài liệu Host (kiểm bằng người duyệt)
**And** chỉ Host có hook đã xác minh mới được phát script hook và được nhận ở `uxui hooks print --host`; nếu tài liệu Gemini CLI không xác nhận được, `--host gemini` bị từ chối như mọi giá trị `--host` không hợp lệ, Host adapter Gemini CLI không có script hook, và các AC dưới đây chỉ áp cho Host đã xác minh

**Given** Host adapter (cài ở cấp người dùng) của mỗi Host có hook đã xác minh
**When** liệt kê file
**Then** mỗi adapter có script hook gọi CLI theo thứ tự phân giải của Story 8.6 rồi chạy `uxui hooks run`
**And** không adapter nào đăng ký hook mặc định (không có `hooks/hooks.json` chứa hook này), nên cài plugin không bật hook (quyết định để giữ tính tự nguyện của FR-35)

**Given** `uxui hooks print --host <Host>` cho mỗi Host có hook đã xác minh
**When** chạy trên project fixture
**Then** stdout là đoạn cấu hình hook cho Host đó (Claude Code: `PostToolUse`, matcher `Write|Edit`, thời gian chờ 30 giây) `[ASSUMPTION: 30 giây]`; đoạn cho Codex nêu bước tin cậy hook của Host
**And** cây project và `HOME` tạm giữ nguyên hash sau lệnh (lệnh chỉ in)

**Given** với mỗi Host có hook đã xác minh (tối thiểu Claude Code và Codex khi tài liệu xác nhận được), hai dữ liệu mẫu sự kiện dựng theo mẫu đã chép từ tài liệu Host: «vừa sửa `src/components/Button.tsx`» trong App scope có Source adapter TSX, và «vừa sửa `server/api/orders.py`»
**When** đưa lần lượt từng dữ liệu vào stdin của `uxui hooks run --host <Host> --json` (`claude`, `codex`)
**Then** với sự kiện đầu, lệnh gọi verify Scope `changed` qua cùng hàm dịch vụ của `uxui verify`, và Envelope có trường nêu verify đã chạy cùng trạng thái verify
**And** với sự kiện sau, verify không được gọi, Envelope nêu file không phải File UI, exit 0

**Given** verify giả lập chạy lâu hơn thời gian chờ
**When** chạy `uxui hooks run`
**Then** hook dừng sau 30 giây, thoát exit 0 và in cảnh báo kèm Reason code `HOOK_TIMEOUT` ra stderr, không chặn thao tác của agent
**And** verify chạy trong một luồng của cùng tiến trình `uxui hooks run`; hết 30 giây thì lệnh in cảnh báo rồi thoát mà không chờ luồng; một test ghi lại mọi tiến trình con được khởi chạy và xác nhận chỉ có `git` (AD-2)
**And** story thêm `HOOK_TIMEOUT` vào enum Reason code của `kernel` loại `warning`, không trạng thái, không exit code (AD-5), và test duyệt enum của Story 1.2a pass

**Given** `init`, `update` với mọi Host trên fixture
**When** so cây project trước và sau
**Then** không file hook hay cấu hình Host nào (`.claude/settings*.json`, `.codex/hooks.json`, `.gemini/settings.json`) được tạo hay sửa (AD-8, FR-55)

**Covers:** FR-35 · **Spine:** AD-2, AD-8, AD-16, AD-13 · **Audit:** SA-16

### Story 11.6: Add Copilot and Cursor Hosts

As a người dùng Consumer repo dùng Copilot hoặc Cursor,
I want `init` cho Copilot và Cursor nhận Skill,
So that agent trên hai Host này dùng cùng danh mục Skill như các Host khác.

**Acceptance Criteria:**

**Given** tài liệu Host của Cursor được kiểm lại khi bắt đầu story
**When** thêm mục `cursor` vào bảng Host
**Then** mục ghi các thư mục Skill và file hướng dẫn Cursor đọc, kèm URL nguồn và ngày kiểm; test fail khi hai trường này rỗng; nội dung khớp tài liệu Host (kiểm bằng người duyệt)
**And** quyết định cho mục Deferred «Hỗ trợ Cursor»: Cursor không có Projection riêng, dùng lại `.agents/skills` hoặc `.claude/skills` sẵn có

**Given** tài liệu Host của VS Code Copilot, trong đó `tech-verification-2026-12-11.md` mới xác minh frontmatter và file hướng dẫn, còn thư mục Skill ghi «chưa kiểm trực tiếp» và có trang mâu thuẫn
**When** thêm mục `copilot` vào bảng Host, trước khi thi công
**Then** mục ghi thư mục Skill cấp project và file hướng dẫn Copilot đọc, kèm URL trang reference chính thức và ngày kiểm; test fail khi hai trường này rỗng; nội dung khớp tài liệu Host (kiểm bằng người duyệt)
**And** các AC dưới dùng `.github/skills/` là giá trị dự kiến; nếu trang reference ghi thư mục khác thì AC và test dùng thư mục đã kiểm

**Given** `uxui init --agents copilot --apply` trên fixture
**When** liệt kê file tạo ra
**Then** Projection nằm ở thư mục Skill của Copilot đã kiểm (dự kiến `.github/skills/`) và Managed block nằm trong `.github/copilot-instructions.md`
**And** `uxui-setup`, `uxui-fix` trong `.github/skills/` mang `disable-model-invocation: true`

**Given** `uxui init --agents codex,copilot --apply`
**When** liệt kê file
**Then** Managed block chỉ nằm trong `AGENTS.md` (Copilot cũng đọc file này) và không có trong `.github/copilot-instructions.md`; Projection ở `.agents/skills/` và `.github/skills/`

**Given** `uxui init --agents claude,cursor --apply`
**When** liệt kê file
**Then** chỉ `.claude/skills/` được tạo, Cursor đọc lại Projection này; không có `.cursor/skills/`

**Given** `uxui init --agents claude,codex,cursor --dry-run --json`
**When** đọc kế hoạch
**Then** kế hoạch nêu Cursor đọc cả `.claude/skills` và `.agents/skills`; sau `--apply`, `uxui doctor --json` trả finding `DUPLICATE_SKILL_SOURCE` cho Cursor

**Covers:** FR-35 · **Spine:** AD-16 · **Audit:** SA-19, SA-13

### Story 11.7: Measure Skill Activation on Real Hosts

As a người bảo trì Framework,
I want một bộ câu hỏi gán nhãn và một lệnh chạy nó trên Host thật, ghi tỷ lệ kích hoạt đúng và nhầm,
So that quyết định về mô tả và danh mục Skill dựa trên số đo trên Host thật.

**Acceptance Criteria:**

**Given** bộ câu hỏi trong `tests/` (ngoài package `uxui_cli`)
**When** đếm
**Then** bộ có ít nhất 50 câu `[ASSUMPTION: 50 câu]`, mỗi câu gán nhãn Skill mong đợi hoặc «không Skill nào»; có câu việc UI, câu việc backend và cặp dễ nhầm (ví dụ `uxui-audit`/`uxui-review`)

**Given** lệnh đo kích hoạt trong `tools/`
**When** chạy mà không có mã duyệt ngân sách của chủ sở hữu
**Then** lệnh không gọi Host nào và ghi kết quả `NOT_RUN` cho từng Host

**Given** một Host giả lập trong test trả Skill định trước cho từng câu
**When** chạy lệnh đo với mã duyệt ngân sách
**Then** file kết quả JSON ghi Host, phiên bản Host, số lượt, mẫu số, tỷ lệ kích hoạt đúng và tỷ lệ kích hoạt nhầm, khớp giá trị tính tay từ dữ liệu giả lập
**And** câu không chạy được được đếm `NOT_RUN`, không đưa vào mẫu số

**Given** bộ test chạy trong CI
**When** test của story chạy
**Then** không có kết nối mạng và không Host thật nào được gọi (NFR-2)

**Given** chủ sở hữu đã duyệt ngân sách cho một lượt trên Claude Code hoặc Codex thật
**When** chạy lệnh đo với mã duyệt đó ngoài CI
**Then** file kết quả JSON của lượt thật được commit, ghi Host, phiên bản, số lượt và mẫu số; số liệu khớp phiên chạy (kiểm bằng người duyệt)

**Covers:** FR-36 · **Spine:** AD-19 · **Audit:** SA-U5

## Epic 12: A Current, Machine-Checkable Rulebook

Rule đúng chuẩn hiện hành và được máy kiểm nhiều hơn: biểu đồ đọc được không cần màu, link phân biệt được, đủ ánh xạ WCAG, metadata có nghĩa, bốn nhóm Rule mới. Story 12.1 đi trước mọi story khác vì nó dựng ánh xạ Check ↔ Rule một nguồn (AD-10) mà các story sau dùng để thêm Check. Story 12.2 đi trước các story thêm Rule để mốc đo kích thước chỉ mục cố định trên 127 Rule của alpha.1. Các story 12.13a đến 12.13d đi cuối vì ngưỡng 25% tính trên toàn bộ Rule sau khi bốn nhóm mới đã vào: 12.13a và 12.13b khai Check tầng `package` và `browser` đã có, 12.13c thêm Check tầng `static`, 12.13d dựng cổng 25%. Mọi ánh xạ Check → Rule dẫn nguyên văn câu của Rule mà Check kiểm (Story 12.1); ánh xạ không dẫn được câu nào không được tính.

### Story 12.1: Generate Rule Automation Metadata From the Check Registry

As a agent lập trình,
I want mỗi Rule ghi rõ phần nào do máy kiểm và bằng Check nào, sinh từ chính khai báo của Check,
So that tôi biết Rule nào được `PASS` của `uxui verify` kiểm trên repo của tôi, Rule nào chỉ được kiểm trên Framework, và Rule nào còn phải tự rà.

**Acceptance Criteria:**

**Given** mọi Check khai trong module của chính nó ID kebab-case, `layer`: `static` (Check của `uxui verify`, nằm trong `verify`, khai thêm loại facts cần), `package` (Check của Verify gói, nằm trong `release`) hoặc `browser` (Check của bộ trình duyệt, khai trong một module của bộ trình duyệt dưới `tools/`, ngoài `uxui_cli`) (AD-10), và với mỗi Rule ID một `quote`: đoạn trích nguyên văn, không quá 80 ký tự, từ `requirement` của Rule, là câu của Rule mà Check kiểm
**When** generator `tools/build_rule_index.py` gom khai báo của cả ba tầng (tầng `static` qua barrel `verify`, tầng `package` qua barrel `release`, tầng `browser` qua module của bộ trình duyệt) và truyền chúng dưới dạng dữ liệu vào hàm thuần dựng chỉ mục của `rules`
**Then** mỗi Rule có ít nhất một Check mang trường `checks` gồm các mục `{checkId, layer, quote}` lấy duy nhất từ khai báo Check, và `method` là `mixed` khi có ít nhất một Check tầng `static`, `framework-checked` khi chỉ có Check tầng `package` hoặc `browser` (chạy trên Framework, không chạy trên repo của người dùng); Rule không có Check bỏ cả `checks` lẫn `method` và nhận `method: manual` khai một lần ở cấp gốc của chỉ mục
**And** generator fail và nêu Check ID cùng Rule ID khi: Check thiếu `layer` hoặc khai giá trị ngoài ba giá trị trên; một ánh xạ thiếu `quote`; `quote` dài hơn 80 ký tự; `quote` không xuất hiện nguyên văn trong `requirement` của Rule sau khi chuẩn hoá khoảng trắng. Ánh xạ không dẫn được câu nào của Rule không bao giờ được tính; việc `quote` đúng là phần Check thật sự kiểm được xét trong review (kiểm bằng người duyệt)
**And** hành vi của engine trên sổ ngoại lệ (ngoại lệ hết hạn, `EXC-002`) không phải Check và không được khai thành Check (AD-10); tầng chưa có Check nào cho danh sách rỗng, không lỗi
**And** mỗi Check tầng `static` khai mẫu nó xét (loại facts và điều kiện khớp) và chiều của Rule trên mẫu đó (đòi hay cấm); generator fail và nêu hai Check ID cùng hai Rule ID khi hai Check tầng `static` gắn Rule của hai Profile khác nhau có cùng mẫu mà khác chiều, vì verify chạy mọi Check của mọi Profile (AD-9, AD-10); fixture cặp Check mâu thuẫn làm bước dựng fail, cặp cùng chiều thì không
**And** story này là nơi duy nhất sinh metadata Check ↔ Rule: mọi ánh xạ khai tay được gỡ khỏi `governance/rule-metadata.json`, test quét file nguồn rồi fail nếu thấy khoá `checks`; test import tĩnh xác nhận `rules` và `release` không import `verify`, và không module nào trong `uxui_cli` import module Check của bộ trình duyệt (AD-1)

**Given** một bản sao Framework trong thư mục tạm có một Check khai Rule ID không tồn tại trong rulebook
**When** chạy `uxui verify --package --json`, trong đó `cli` lấy registry Check từ barrel `verify` và truyền dưới dạng dữ liệu vào hàm Verify gói của `release` (`release` không import `verify`)
**Then** trạng thái là `FAIL`, exit `1`, và Envelope có Issue nêu Check ID cùng Rule ID không tồn tại

**Given** chỉ mục Rule đã sinh được track trong git, có tên trong danh mục file sinh, và mang thuộc tính đánh dấu file sinh khai trong JSON Schema của chỉ mục (file JSON không có chú thích nên không dùng dòng đánh dấu) (AD-15)
**When** CI dựng lại chỉ mục rồi so với git
**Then** bất kỳ sửa tay nào vào `checks` hay `method` trong file sinh làm job fail
**And** file chỉ mục Rule có trường phiên bản schema và JSON Schema do `rules` giữ, khai cả thuộc tính đánh dấu; test kiểm file thật và một bản sai schema

**Given** mọi Check của ba tầng trong khai báo mà generator gom
**When** chạy bộ test (tầng `static` trong test của `verify`, tầng `package` trong test của `release`, tầng `browser` trên fixture của bộ trình duyệt)
**Then** một test đọc khai báo của cả ba tầng và fail nếu Check nào thiếu ít nhất một case dương (đầu vào sinh ít nhất một Issue hoặc vi phạm mang Rule ID của Check) và ít nhất một case âm (đầu vào sạch sinh 0 Issue)
**And** Envelope của `uxui verify --package --json` có số Rule có ít nhất một Check đứng tên, tỷ lệ trên tổng số Rule, tỷ lệ riêng của từng tầng `static`, `package`, `browser`, và số Rule theo từng `method`, tính từ trường `checks` của chỉ mục Rule đã sinh (SM-6)

**Given** một Runtime có chỉ mục Rule sinh theo story này, trong đó `FND-001` có Check tầng `static` và một Rule fixture chỉ có Check tầng `browser`
**When** chạy `uxui context --json` và gọi tool MCP đọc Rule cho hai Rule đó
**Then** mỗi Rule trả hai danh sách tách riêng: `staticChecks` (Check chạy trên repo của bạn trong `uxui verify`) và `frameworkChecks` (Check tầng `package`, `browser`, chạy trên Framework); Rule `framework-checked` kèm câu cố định nói rằng `PASS` của `uxui verify` không kiểm Rule này trên repo của bạn
**And** `PASS` giữ đúng một nghĩa của PRD §3: mọi Check tầng `static` áp dụng cho các App scope được chọn đã chạy trên mọi File UI trong phạm vi, không có Issue và không có khoảng miễn nào; `PASS` không nói gì về Rule chưa có Check tầng `static`, và trường `rulesNotStaticallyChecked` của Story 3.6 (số Rule trong Runtime không có Check tầng `static` nào trong registry của `verify`) bằng số Rule của chỉ mục trong Runtime có `method` khác `mixed` (test so hai con số trên fixture)

**Given** dữ liệu và mã tại commit alpha.1 `a1e18fb`
**When** chạy test `test_e2e_05_rules_report_named_checks` và `test_ct_03_rule_method_derived_from_checks`
**Then** cả hai fail trên alpha.1 (không Rule nào có trường `checks` đứng tên, `method` viết tay) và pass sau story này; test không khẳng định số Rule `automated` vì giá trị `automated` không còn tồn tại
**And** hai ID `E2E-05`, `CT-03` được ghi trong sổ hồi quy audit trỏ tới tên test tương ứng

**Covers:** FR-45 · **Spine:** AD-1, AD-10, AD-15, AD-19, AD-22 · **Audit:** E2E-05, CT-03, CT-U5

### Story 12.2: Replace Boilerplate Rule Metadata with per-Rule Criteria

As a agent lập trình,
I want tiêu chí đạt và cách kiểm viết riêng cho từng Rule và chỉ mục Rule không mang văn mẫu,
So that ngữ cảnh tôi nhận được ngắn hơn và mỗi dòng đều mang thông tin riêng của Rule đó.

**Acceptance Criteria:**

**Given** các trường văn bản tự do của metadata Rule là `title`, `requirement`, `passWhen`, `verify`, `evidence`
**When** chạy `uxui verify --package --json`
**Then** không giá trị nào của một trường văn bản tự do xuất hiện giống hệt nhau trên hơn 10% số Rule `[ASSUMPTION: 10%]`; vượt ngưỡng thì trạng thái `FAIL`, exit `1`, Issue nêu tên trường và số Rule trùng
**And** ngưỡng là hằng số có tên trong `release` kèm lý do (NFR-6); các trường kiểu liệt kê (`level`, `method`, `platforms`, `profiles`) không thuộc phép đếm này

**Given** alpha.1 có `evidence` giống hệt trên 127/127 Rule và hậu tố cố định «; không có yêu cầu áp dụng bị bỏ qua; N/A phải có lý do, FAIL phải có owner/fix.» trong 119/127 `passWhen`
**When** nguồn metadata được viết lại
**Then** `passWhen` của mỗi Rule không lặp lại nội dung `verify` của chính Rule đó (test so chuỗi chuẩn hoá khoảng trắng), và hậu tố cố định không còn trong `passWhen` của Rule nào mà được khai một lần ở cấp gốc của chỉ mục
**And** `evidence` dùng chung được khai một lần ở cấp gốc; Rule chỉ mang `evidence` riêng khi khác giá trị chung; `platforms` và `profiles` bằng `["all"]` được bỏ khỏi Rule và lấy giá trị mặc định khai ở cấp gốc
**And** hàm đọc chỉ mục của `rules` áp giá trị cấp gốc cho từng Rule, nên `uxui context --json` và tool MCP đọc Rule trả mỗi Rule đủ các trường như trước story này (test so tập trường trên vài Rule mẫu)
**And** không Rule mức MUST nào bị hạ mức hay bị xoá trong story này (số Rule MUST vẫn là 77, SM-C2)

**Given** chỉ mục Rule cho agent do generator của `rules` sinh, lọc giữ đúng 127 Rule ID của alpha.1 cùng mọi trường cấp gốc, tính cả trường `checks` do Story 12.1 thêm, ghi bằng cùng cách ghi file của alpha.1 (`indent=2`, `sort_keys`, `ensure_ascii=False`, như hàm `dump` của `tools/common.py`)
**When** test kích thước chạy
**Then** kích thước byte nhỏ hơn ít nhất 15% so với mốc alpha.1 134.912 byte, tức không quá 114.675 byte `[ASSUMPTION: 15%]`
**And** mốc 134.912 byte và tập 127 Rule ID được ghi thành dữ liệu cố định trong test, không đo lại từ git lúc chạy; test chạy ở mọi commit sau nên Check thêm ở các story 12.13a đến 12.13d phải giữ test này pass
**And** kích thước tính theo dạng chỉ mục của Story 12.1: Rule không có Check không mang `checks` hay `method` (mặc định `method: manual` ở cấp gốc), và mỗi `quote` không quá 80 ký tự; trần 114.675 byte là trần đóng (bằng trần thì pass, hơn một byte thì fail), test in số byte đo được và số byte còn lại dưới trần; ước tính khi lập story: khoảng 100.900 byte trước khi có `checks`, khoảng 110.000 đến 111.600 byte khi đủ Check của các story 12.13a đến 12.13d
**And** story sau làm test này fail thì rút ngắn `quote` hay văn bản Rule của chính nó; không story nào nâng trần hay bỏ Rule khỏi phép đo

**Given** dữ liệu tại commit alpha.1 `a1e18fb`
**When** chạy test `test_ct_04_metadata_free_text_not_boilerplate`
**Then** test fail trên alpha.1 và pass sau story này
**And** `CT-04` được ghi trong sổ hồi quy audit trỏ tới tên test đó

**Covers:** FR-45 · **Spine:** AD-15, AD-19, AD-22 · **Audit:** CT-04, CT-U5

### Story 12.3: Tag Automated Browser Accessibility Checks with Rule IDs

As a người bảo trì Framework,
I want bộ trình duyệt của Framework chạy một bộ kiểm accessibility tự động và gắn Rule ID cho từng phép kiểm,
So that phần ngôn ngữ trang, tiêu đề, nhãn form và thứ tự heading được kiểm trên Reference consumer mà không mở rộng Source adapter HTML.

**Acceptance Criteria:**

**Given** bộ kiểm accessibility tự động axe-core được thêm vào nhóm dependency lúc phát triển, ghim theo hash (AD-18)
**When** dựng wheel và Runtime cho Consumer repo
**Then** test liệt kê nội dung wheel và Artifact manifest và fail nếu có file nào của bộ kiểm này
**And** test kích thước gói cài cho Consumer repo vẫn < 1 MiB nén (NFR-8)

**Given** một bảng ánh xạ phép kiểm của bộ kiểm tự động → Rule ID nằm trong đúng một module của bộ trình duyệt
**When** bộ trình duyệt chạy trên mỗi Reference consumer
**Then** mỗi kết quả vi phạm trong báo cáo có Rule ID và tên phép kiểm
**And** phép kiểm không có trong bảng ánh xạ làm bộ trình duyệt fail với thông báo nêu tên phép kiểm chưa ánh xạ

**Given** một trang mẫu trong fixture của test có `img` thiếu `alt` và có `input` không nhãn
**When** bộ trình duyệt chạy trên trang mẫu đó
**Then** báo cáo có ít nhất hai vi phạm, mỗi vi phạm mang Rule ID tương ứng, và lượt chạy kết thúc fail

**Given** mỗi mục của bảng ánh xạ kèm `quote` theo Story 12.1, tối thiểu `label` → `A11Y-007` («Có label/instruction»), `image-alt` → `MED-002` («Alt đúng mục đích, decorative alt rỗng») và `A11Y-005` («hình ý nghĩa có alt phù hợp, trang trí alt rỗng»), `target-size` → `A11Y-003` («target tối thiểu 24×24 CSS px»), `color-contrast` → `A11Y-001` («chữ thường ≥4.5:1, chữ lớn ≥3:1»), `button-name` → `A11Y-005` («Icon-only có tên»)
**When** generator chỉ mục Rule chạy
**Then** mỗi mục được khai là một Check `layer` `browser` theo khai báo của Story 12.1 và xuất hiện trong trường `checks` của Rule tương ứng
**And** `html-has-lang` không được ánh xạ tới `CNT-003` ở story này, vì văn bản `CNT-003` của alpha.1 không có câu nào về `lang` của trang; ánh xạ phép kiểm ngôn ngữ trang thuộc Story 12.13b, sau khi Story 12.6 thêm câu đó
**And** mỗi mục có một trang mẫu vi phạm trong fixture (case dương) và chạy sạch trên Reference consumer (case âm); test của Story 12.1 xác nhận cả hai

**Given** workflow CI hiện có chạy bộ trình duyệt
**When** CI chạy trên nhánh có story này
**Then** bước kiểm accessibility tự động chạy trên mọi Reference consumer và lỗi ở bước đó làm job fail

**Covers:** FR-45 · **Spine:** AD-10, AD-18, AD-19 · **Audit:** CT-03

### Story 12.4: Make Chart Palettes Distinguishable Without Color

As a người dùng Consumer repo,
I want bảng màu biểu đồ phân biệt được theo độ sáng hoặc có token tách đoạn đạt contrast,
So that người mù màu và người in đen trắng vẫn đọc được biểu đồ dựng từ token của Framework.

**Acceptance Criteria:**

**Given** các token `semantic.color.chart.*` theo thứ tự chuỗi dữ liệu, trên mọi tổ hợp brand và theme
**When** bộ kiểm contrast của `tokens` chạy trong Verify gói
**Then** có nhóm cặp kề nhau cho biểu đồ, và mỗi cặp chuỗi kề nhau đạt contrast ≥ 3:1, hoặc token tách đoạn `semantic.color.chart.separator` đạt ≥ 3:1 với cả hai màu của cặp
**And** một bản sao Framework trong thư mục tạm có cặp kề nhau 1,02:1 và không có token tách đoạn đạt 3:1 làm `uxui verify --package --json` trả `FAIL`, exit `1`, Issue nêu hai vai trò và theme

**Given** ba dạng mù màu phổ biến protanopia, deuteranopia, tritanopia mô phỏng bằng ma trận Machado 2009 mức nặng 1,0
**When** bộ kiểm contrast chạy lại nhóm cặp kề nhau trên màu đã mô phỏng
**Then** mọi cặp vẫn thoả cùng điều kiện ≥ 3:1 hoặc có token tách đoạn đạt ≥ 3:1 với cả hai
**And** test mô phỏng có case âm: bảng màu đỏ `#d62728` cạnh xanh lá `#2ca02c` bị báo vi phạm dưới mô phỏng deuteranopia

**Given** nguồn token và rulebook sau story này
**When** generator đầu ra token chạy
**Then** token tách đoạn có mặt trong `tokens.css`, đầu ra Tailwind và đầu ra TypeScript, và CI không thấy lệch giữa nguồn và file sinh

**Given** dữ liệu tại commit alpha.1 `a1e18fb` (cặp kề nhau thấp nhất 1,02:1)
**When** chạy test `test_ct_01_chart_adjacent_pairs_distinguishable`
**Then** test fail trên alpha.1 và pass sau story này
**And** `CT-01` được ghi trong sổ hồi quy audit trỏ tới tên test đó

**Covers:** FR-42 · **Spine:** AD-14, AD-15, AD-19 · **Audit:** CT-01

### Story 12.5: Separate Links From Body Text and Accent Text

As a người dùng Consumer repo,
I want link trong đoạn văn luôn có gạch chân và chữ nhấn không phải link dùng token riêng,
So that người không phân biệt màu vẫn nhận ra link và không bấm nhầm vào chữ trông như link.

**Acceptance Criteria:**

**Given** Rule về link trong đoạn văn là `CMP-003` của alpha.1 (story không tạo Rule mới cho nội dung này)
**When** đọc `CMP-003` trong chỉ mục Rule sau story
**Then** Rule vẫn ở mức MUST, `requirement` yêu cầu link nằm trong khối văn bản có gạch chân ở mọi trạng thái, có câu «Chữ không phải link không dùng màu của link; chữ nhấn dùng `semantic.color.text.accent`», và `wcag` có `1.4.1`
**And** vì `wcag` của `CMP-003` thành khác rỗng, sổ ngoại lệ không còn nhận mục cho `CMP-003` (FR-25); thay đổi này ghi trong changelog

**Given** token semantic mới `semantic.color.text.accent` có giá trị khác `semantic.color.text.link` trên mọi tổ hợp brand và theme
**When** bộ kiểm contrast chạy trong Verify gói
**Then** `text.accent` có cặp với mọi nền chữ thường đã khai và đạt ≥ 4,5:1
**And** token mới xuất hiện trong mọi đầu ra token sinh ra và CI không thấy lệch

**Given** hai Reference consumer `consumers/marketing` và `consumers/enterprise`
**When** bộ trình duyệt chạy trên mỗi trang
**Then** mọi phần tử `a[href]` nằm trong `p` hoặc `li` có `text-decoration-line` tính toán chứa `underline`
**And** không phần tử nào ngoài `a[href]` có màu chữ tính toán bằng giá trị đã phân giải của `text.link`; `.kicker` và `.number` trong `consumers/marketing/src/app.css` dùng `text.accent`

**Given** dữ liệu tại commit alpha.1 `a1e18fb`
**When** chạy test `test_ct_02_link_distinct_from_text`
**Then** test fail trên alpha.1 (không có token nhấn riêng, consumer marketing dùng `text.link` cho chữ không phải link) và pass sau story này
**And** `CT-02` được ghi trong sổ hồi quy audit trỏ tới tên test đó

**Covers:** FR-43 · **Spine:** AD-14, AD-15, AD-19 · **Audit:** CT-02

### Story 12.6: Map Every WCAG A and AA Criterion to a Rule

As a người rà soát,
I want cả 55 tiêu chí WCAG 2.2 mức A và AA có ít nhất một Rule ánh xạ và Verify gói chặn khi còn thiếu,
So that tôi không phải tự đối chiếu xem tiêu chí nào bị rulebook bỏ sót.

**Acceptance Criteria:**

**Given** `testing/wcag-criteria.json` liệt kê 55 tiêu chí (31 mức A, 24 mức AA) của WCAG 2.2
**When** chạy `uxui verify --package --json`
**Then** mỗi tiêu chí có ít nhất một Rule mang ID tiêu chí trong trường `wcag`, và Envelope không có Issue nào về tiêu chí chưa ánh xạ
**And** 15 tiêu chí chưa ánh xạ ở alpha.1 (1.3.2, 1.3.3, 1.3.5, 1.4.5, 2.4.2, 2.4.4, 2.4.5, 2.5.4, 3.1.1, 3.1.2, 3.2.1, 3.2.2, 3.2.3, 3.2.4, 3.2.6) đều đã có Rule

**Given** Rule nhận một tiêu chí mới phải có trong `requirement` một câu nêu yêu cầu của tiêu chí đó (kiểm bằng người duyệt), và năm tiêu chí có phép kiểm tự động ở Story 12.13b được chốt Rule ngay ở story này
**When** đọc chỉ mục Rule
**Then** `3.1.1` và `3.1.2` nằm ở `CNT-003` kèm câu «Trang khai `lang` đúng ngôn ngữ chính; đoạn khác ngôn ngữ khai `lang` riêng»; `1.3.5` nằm ở `FRM-004` kèm câu «Trường thông tin người dùng khai `autocomplete` đúng mục đích»; `2.4.2` nằm ở `A11Y-005` kèm câu «Trang có `title` nêu chủ đề hoặc mục đích»; `2.4.4` nằm ở `CMP-003` kèm câu «Mục đích của link xác định được từ chữ link hoặc ngữ cảnh»; test so chuỗi xác nhận năm câu có nguyên văn trong `requirement`
**And** Rule nhận `wcag` khác rỗng ở story này không còn nhận ngoại lệ (FR-25); danh sách các Rule đó ghi trong changelog

**Given** một bản sao Framework trong thư mục tạm đã bỏ ánh xạ `3.2.6` khỏi mọi Rule
**When** chạy `uxui verify --package --json`
**Then** trạng thái `FAIL`, exit `1`, Envelope có Issue nêu `3.2.6`

**Given** test so số lượng
**When** test đọc `testing/wcag-criteria.json`
**Then** file có đúng 31 tiêu chí mức A và 24 tiêu chí mức AA; số khác làm test fail

**Given** dữ liệu tại commit alpha.1 `a1e18fb`
**When** chạy test `test_ct_05_all_wcag_a_aa_mapped`
**Then** test fail trên alpha.1 và pass sau story này
**And** `CT-05` được ghi trong sổ hồi quy audit trỏ tới tên test đó

**Covers:** FR-44 · **Spine:** AD-15, AD-19, AD-22 · **Audit:** CT-05

### Story 12.7: Add the Data Visualization Rule Group

As a agent lập trình,
I want một nhóm Rule trực quan hoá dữ liệu có ID và nguồn chính thức,
So that biểu đồ tôi dựng có dấu hiệu ngoài màu, bảng dữ liệu thay thế và chú giải đúng.

**Acceptance Criteria:**

**Given** nhóm Rule mới mang tiền tố `DVZ`
**When** đọc chỉ mục Rule
**Then** nhóm có ít nhất 4 Rule `[ASSUMPTION: 4 Rule mỗi nhóm]`, mỗi Rule có ID, mức, `passWhen` riêng và ít nhất một URL nguồn chính thức; test cấu trúc kiểm số Rule và sự có mặt của URL, còn việc URL là nguồn chính thức và nội dung Rule đúng nguồn (kiểm bằng người duyệt)
**And** một Rule MUST của nhóm yêu cầu mỗi chuỗi dữ liệu có dấu hiệu ngoài màu (nhãn trực tiếp, hình dạng điểm hoặc kiểu nét) và tham chiếu token `semantic.color.chart.separator` (kiểm bằng người duyệt)
**And** một Rule MUST của nhóm có trong `requirement` câu «Hai chuỗi kề nhau đạt ≥3:1 với nhau hoặc được tách bằng chart.separator đạt ≥3:1» (FR-42); đây là câu mà Check contrast biểu đồ của Story 12.4 trích ở Story 12.13a, test so chuỗi xác nhận câu có nguyên văn

**Given** test cấu trúc nhóm Rule mới dùng chung cho mọi nhóm của epic này
**When** test chạy trên nhóm `DVZ`
**Then** test fail nếu nhóm có ít hơn 4 Rule, nếu Rule nào thiếu nguồn, hoặc nếu `passWhen` của Rule nào trùng nguyên văn Rule khác

**Given** generator chỉ mục Rule
**When** CI dựng lại chỉ mục rồi so với git
**Then** các Rule `DVZ-*` có trong chỉ mục, không lệch, và Rule chưa có Check nào không mang `checks` hay `method` mà nhận `method: manual` mặc định từ cấp gốc (Story 12.1)

**Covers:** FR-42, FR-49 · **Spine:** AD-15, AD-22 · **Audit:** CT-01, CT-U1

### Story 12.8: Add the Modern Web Platform Rule Group

As a agent lập trình,
I want một nhóm Rule cho popover, anchor positioning, container query và view transition,
So that tôi dùng các tính năng nền tảng web mới mà vẫn giữ focus, bàn phím và tuỳ chọn giảm chuyển động.

**Acceptance Criteria:**

**Given** nhóm Rule mới mang tiền tố `WEB`
**When** đọc chỉ mục Rule
**Then** nhóm có ít nhất 4 Rule `[ASSUMPTION: 4 Rule mỗi nhóm]`, mỗi Rule có ID, mức, `passWhen` riêng và ít nhất một URL nguồn chính thức; test cấu trúc kiểm số Rule và sự có mặt của URL, còn việc URL là nguồn chính thức và nội dung Rule đúng nguồn (kiểm bằng người duyệt)
**And** mỗi tính năng popover, anchor positioning, container query, view transition có ít nhất một Rule mà `requirement` nêu tên tính năng đó (kiểm bằng người duyệt)

**Given** test cấu trúc nhóm Rule mới từ story 12.7
**When** test chạy trên nhóm `WEB`
**Then** test pass; nhóm thiếu Rule, thiếu nguồn hoặc trùng `passWhen` làm test fail

**Given** Rule về view transition
**When** đọc `passWhen` của Rule
**Then** tiêu chí đạt nêu hành vi khi `prefers-reduced-motion: reduce` (kiểm bằng người duyệt)
**And** `requirement` của Rule có câu «Khi prefers-reduced-motion: reduce, view transition tắt animation» mà Check tĩnh của Story 12.13c trích; test so chuỗi xác nhận câu có nguyên văn

**Covers:** FR-49 · **Spine:** AD-15, AD-22 · **Audit:** CT-U2

### Story 12.9: Add Internationalization and Vietnamese Typography Rules

As a người dùng Consumer repo,
I want một nhóm Rule quốc tế hoá và typography tiếng Việt kèm test hiển thị thật,
So that tiêu đề tiếng Việt nhiều dòng không bị cắt dấu và webfont có đủ ký tự tiếng Việt.

**Acceptance Criteria:**

**Given** nhóm Rule mới mang tiền tố `I18N`
**When** đọc chỉ mục Rule
**Then** nhóm có ít nhất 4 Rule `[ASSUMPTION: 4 Rule mỗi nhóm]`, mỗi Rule có ID, mức, `passWhen` riêng và ít nhất một URL nguồn chính thức, và test cấu trúc từ story 12.7 pass trên nhóm này; việc URL là nguồn chính thức và nội dung Rule đúng nguồn (kiểm bằng người duyệt)
**And** một Rule của nhóm yêu cầu webfont được nạp kèm bộ ký tự tiếng Việt (subset `vietnamese` hoặc `unicode-range` phủ U+1EA0–U+1EF9) (kiểm bằng người duyệt); `requirement` của Rule này có câu «unicode-range của webfont phủ U+1EA0–U+1EF9» mà Check tĩnh của Story 12.13c trích
**And** một Rule của nhóm yêu cầu chiều cao dòng của chữ tiếng Việt đủ chỗ cho dấu chồng trên chữ hoa và dấu dưới, dùng token line-height của Framework; `passWhen` của Rule này trỏ tới test hiển thị dưới đây (kiểm bằng người duyệt)

**Given** một trang fixture có tiêu đề tiếng Việt xuống ít nhất hai dòng chứa `Ệ Ẫ Ặ Ỹ`, dùng line-height tiêu đề của token
**When** bộ trình duyệt hiển thị trang ở mức phóng 200% cho mọi Reference consumer và mọi density
**Then** ảnh chụp vùng tiêu đề khi khung có `overflow: hidden` giống từng pixel ảnh chụp khi `overflow: visible`
**And** một case âm với line-height 1,0 làm test này fail

**Given** token `semantic.font.line-height.heading` (1,25) và `semantic.font.line-height.tight` (1,2) của alpha.1
**When** test hiển thị trên chạy với giá trị token hiện hành
**Then** test pass; nếu cần đổi giá trị token để pass thì tên token giữ nguyên (NFR-5) và CI không thấy lệch đầu ra token

**Covers:** FR-49 · **Spine:** AD-15, AD-19, AD-22 · **Audit:** CT-16, CT-U3, TR-16

### Story 12.10: Add the Expanded AI UX Rule Group

As a agent lập trình,
I want một nhóm Rule AI UX mở rộng về trích nguồn kiểm chứng được và xác nhận của người theo mức rủi ro,
So that giao diện AI tôi dựng cho người dùng thấy nguồn và không thực hiện việc rủi ro cao khi chưa có người xác nhận.

**Acceptance Criteria:**

**Given** nhóm Rule mới mang tiền tố `AIX`
**When** đọc chỉ mục Rule
**Then** nhóm có ít nhất 4 Rule `[ASSUMPTION: 4 Rule mỗi nhóm]`, mỗi Rule có ID, mức, `passWhen` riêng và ít nhất một URL nguồn chính thức, và test cấu trúc từ story 12.7 pass trên nhóm này; việc URL là nguồn chính thức và nội dung Rule đúng nguồn (kiểm bằng người duyệt)
**And** có ít nhất một Rule về trích nguồn kiểm chứng được và ít nhất một Rule về xác nhận của người phân theo mức rủi ro của hành động (kiểm bằng người duyệt)

**Given** các Rule `AIU-*` và `AIP-*` đã có ở alpha.1
**When** so nội dung với nhóm `AIX`
**Then** không Rule `AIX` nào trùng nội dung một Rule cũ; Rule cũ có liên quan được tham chiếu qua trường `seeAlso` (kiểm bằng người duyệt)
**And** không Rule ID cũ nào bị đổi hay xoá (NFR-5)

**Given** generator chỉ mục Rule
**When** CI dựng lại chỉ mục rồi so với git
**Then** các Rule `AIX-*` có trong chỉ mục, không lệch, và Rule chưa có Check nào không mang `checks` hay `method` mà nhận `method: manual` mặc định từ cấp gốc (Story 12.1)

**Covers:** FR-49 · **Spine:** AD-15, AD-22 · **Audit:** CT-U5

### Story 12.11: Consolidate Duplicate Rules and Add Legal Scope

As a người rà soát,
I want mỗi cặp Rule trùng nội dung có một Rule chuẩn và rulebook có mục phạm vi pháp lý kèm nguồn,
So that tôi biết Rule nào là chuẩn khi đối chiếu và biết nghĩa vụ pháp lý nào liên quan tới accessibility.

**Acceptance Criteria:**

**Given** ba cặp trùng nội dung đã nêu ở audit: `A11Y-007` và `FRM-001`, `INT-004` và `FDB-003`, `A11Y-006` và `CMP-005`
**When** đọc chỉ mục Rule
**Then** mỗi cặp có đúng một Rule chuẩn; Rule còn lại có trường `canonical` trỏ tới Rule chuẩn và không lặp lại `requirement` của Rule chuẩn; việc chọn Rule chuẩn đúng nội dung (kiểm bằng người duyệt)
**And** cả sáu Rule ID vẫn tồn tại với mức không đổi (NFR-5, SM-C2)
**And** câu đang được một Check trích (`quote` của Story 12.1, ví dụ «lỗi inline» của `FRM-001`) không bị gỡ khỏi Rule; gỡ thì generator chỉ mục Rule fail

**Given** test tham chiếu Rule
**When** test đọc chỉ mục
**Then** mọi giá trị `canonical` và `seeAlso` trỏ tới Rule ID có thật, không Rule nào trỏ `canonical` tới chính nó hay tạo vòng

**Given** `core/accessibility.md`
**When** đọc mục phạm vi pháp lý
**Then** mục nêu European Accessibility Act, EN 301 549 và Section 508, mỗi mục có ít nhất một URL nguồn chính thức; nội dung pháp lý đúng nguồn (kiểm bằng người duyệt)
**And** test fail nếu thiếu một trong ba tên hoặc thiếu URL đi kèm

**Covers:** FR-49 · **Spine:** AD-15, AD-22 · **Audit:** CT-14, CT-17

### Story 12.12: Cite Primary Sources and Check Links on a Schedule

As a người bảo trì Framework,
I want mỗi pattern có ít nhất một nguồn chính và một job định kỳ kiểm các link nguồn,
So that nội dung không dựa vào nguồn đã chết hay nguồn thứ cấp.

**Acceptance Criteria:**

**Given** danh sách miền nguồn chính khai trong `references/SOURCES.md`
**When** test nguồn chạy trên mọi file `patterns/*.md`
**Then** mỗi file có mục nguồn với ít nhất một URL thuộc một miền nguồn chính; file thiếu làm test fail và nêu tên file; việc nguồn phù hợp với nội dung pattern (kiểm bằng người duyệt)

**Given** workflow CI mới có trigger `schedule` và `workflow_dispatch`
**When** job kiểm link chạy
**Then** job gom mọi URL trong rulebook, `patterns/`, `references/` và ghi báo cáo từng URL kèm mã HTTP
**And** URL trả 404 hoặc 410 làm job fail; URL trả 401, 403 hoặc 429 được ghi `UNVERIFIED` trong báo cáo và không làm job fail

**Given** NFR-2
**When** rà mã của Bản cài CLI
**Then** việc kiểm link chỉ nằm trong script của CI dưới `tools/`, không lệnh `uxui` nào gọi nó, và test liệt kê wheel fail nếu script có trong gói

**Covers:** FR-49 · **Spine:** AD-1, AD-15, AD-18 · **Audit:** CT-18

### Story 12.13a: Declare Package and Browser Checks for Tokens and Layout

As a người rà soát,
I want các phép kiểm token, mode và bố cục mà Verify gói và bộ trình duyệt đã chạy được khai thành Check có Rule ID, tầng và câu Rule được kiểm,
So that phần rulebook đã thật sự được máy kiểm hiện ra trong chỉ mục Rule thay vì nằm ẩn trong script.

**Acceptance Criteria:**

**Given** các phép kiểm của Verify gói trong `release` sau các story 12.4 đến 12.12
**When** generator chỉ mục Rule chạy
**Then** chúng được khai thành Check `layer` `package` theo khai báo của Story 12.1, mỗi ánh xạ kèm `quote`, tối thiểu: cặp contrast chữ → `A11Y-001` («chữ thường ≥4.5:1, chữ lớn ≥3:1»); cặp viền control với nền → `FND-003` («dùng semantic control border đạt non-text contrast với nền liền kề»); đủ mọi tổ hợp mode → `FND-007` («package phải export và verify mọi mode trong capability contract»); giới hạn vùng overlay brand (`tools/build_tokens.py:101-102` của alpha.1) → `BRD-001` («Brand chỉ override token trong vùng cho phép»); cặp kề nhau của biểu đồ (Story 12.4) → Rule MUST của nhóm `DVZ` mang câu của Story 12.7; `text.accent` khác `text.link` (Story 12.5) → `CMP-003` («Chữ không phải link không dùng màu của link»)
**And** không khai `DSH-002` cho phép kiểm cặp kề nhau: độ sáng khác nhau vẫn là màu, nên phép kiểm không kiểm câu «Màu không là tín hiệu duy nhất» của Rule đó
**And** hành vi Verify gói không đổi: cùng đầu vào cho cùng trạng thái, exit code và Issue như trước story

**Given** các phép kiểm `B-*` và `V-*-positive` sẵn có trong `tools/browser_smoke.py` và test hiển thị của Story 12.5, 12.9
**When** module Check của bộ trình duyệt được đọc
**Then** chúng được khai thành Check `layer` `browser`, mỗi ánh xạ kèm `quote`, tối thiểu: `B-MODE` → `FND-007` («package phải export và verify mọi mode trong capability contract»); `V-11-positive` → `BRD-001` («Scope runtime phải khai báo đủ brand/theme/density (explicit tuple)») và `CMP-007` («Control comfortable 44px, compact desktop 36px, touch 48px», vì phép kiểm so chiều cao nút với `component.button.height` của từng density: 44, 36, 48 px); `B-REFLOW` → `RSP-001` («Không có page-level horizontal overflow»), `A11Y-004` («web reflow tại chiều rộng tương đương 320 CSS px») và `CMP-007`; `B-TEXT-200` → `A11Y-004` («Chữ phóng 200% không mất nội dung/chức năng»); `B-HERO` → `RSP-005` («Banner/ảnh không được làm mất nội dung, CTA hoặc chức năng khi đổi viewport»); `B-FOCUS` → `A11Y-002` («focus nhìn thấy»); `B-DIALOG`, `V-20-positive` → `A11Y-006` («đóng trả về trigger hoặc vị trí hợp lý nếu trigger biến mất»); `V-09-positive` → `FND-006` («tôn trọng reduced motion») và `A11Y-009` («hỗ trợ giảm chuyển động»); gạch chân tính toán của Story 12.5 → `CMP-003` («Inline link trong văn bản mặc định gạch chân»); ảnh chụp tiêu đề của Story 12.9 → Rule chiều cao dòng tiếng Việt của nhóm `I18N`
**And** không khai `BRD-002` (`B-MODE` không kiểm manifest, owner hay quyền logo/font) và không khai `CMP-005` (`B-DIALOG` không kiểm câu nào của `CMP-005`)
**And** mỗi dòng báo cáo của bộ trình duyệt mang Check ID và Rule ID; giá trị `checkId` `B-*` cũ vẫn có trong báo cáo

**Given** mỗi Check khai trong story này
**When** chạy test của Story 12.1
**Then** mỗi Check có case dương (đầu vào đột biến làm phép kiểm báo vi phạm, dùng lại case của Bộ hồi quy âm như `V-11` khi đã có) và case âm (Reference consumer sạch)
**And** bộ test hiện có và Bộ hồi quy âm vẫn pass

**Given** generator chỉ mục Rule
**When** CI dựng lại chỉ mục rồi so với git
**Then** các Rule trên có `checks` mang đúng `layer` và `quote`, `method` theo luật của Story 12.1 (`mixed` chỉ khi có Check tầng `static`, còn lại `framework-checked`), không lệch, và test kích thước của Story 12.2 vẫn pass

**Covers:** FR-45 · **Spine:** AD-1, AD-10, AD-15 · **Audit:** CT-03, CT-U5

### Story 12.13b: Declare Browser Interaction Checks With Rule IDs

As a người rà soát,
I want các phép kiểm tương tác của bộ trình duyệt và các phép kiểm accessibility tự động còn thiếu được khai thành Check có Rule ID và câu Rule được kiểm,
So that các Rule hành vi đã được thử trên trình duyệt thật được tính vào phần rulebook có Check đứng tên.

**Acceptance Criteria:**

**Given** các phép kiểm `B-*` tương tác sẵn có trong `tools/browser_smoke.py`
**When** module Check của bộ trình duyệt được đọc
**Then** chúng được khai thành Check `layer` `browser`, mỗi ánh xạ kèm `quote`, tối thiểu: `B-FORM` → `FRM-002` («Validation khi blur/submit mặc định»), `FRM-001` («lỗi inline») và `A11Y-007` («xác định lỗi bằng text, gắn aria-describedby/aria-invalid khi phù hợp»); `B-BOOK` lỗi → `A11Y-007`; `B-FORM` và `B-BOOK` hợp lệ (trạng thái «chưa gửi» khi không có máy chủ) → `INT-001` («Chỉ báo success sau xác nhận thích hợp»); `B-PRICE` → `CBK-001` («Hiện tổng trước commit») và `REC-003` («hiển thị Intl/localization»); `B-DANGER` cùng phép `B-DIALOG` cho hành động xoá → `INT-002` («rủi ro cao cần preview/confirm hậu quả, lựa chọn an toàn»); `B-AI` → `AIU-003` («confirm hoặc policy pre-approval có giới hạn») và `AIU-004` («phân biệt draft, approved, executing, committed, failed»); `B-EMPTY`, `B-CLEAR` → `FDB-001` («filtered-empty: giữ query/filter và clear»)
**And** `B-SEARCH`, `B-STATUS`, `B-NETWORK`, `B-LOAD`, `B-PREFERENCES` không được khai cho Rule nào vì không kiểm câu nào của một Rule (cụ thể không khai `NAV-002`, `NAV-003`, `CBK-003`, `PERF-003`, `FRM-003`); chúng vẫn là dòng báo cáo và điều kiện đạt của mọi phép kiểm `B-*` không đổi

**Given** các câu do Story 12.6 thêm vào `CNT-003`, `FRM-004`, `A11Y-005`, `CMP-003`
**When** bảng ánh xạ của bộ kiểm accessibility tự động (Story 12.3) được mở rộng
**Then** `html-has-lang` và `valid-lang` → `CNT-003` («Trang khai `lang` đúng ngôn ngữ chính»), `autocomplete-valid` → `FRM-004` («Trường thông tin người dùng khai `autocomplete` đúng mục đích»), `document-title` → `A11Y-005` («Trang có `title` nêu chủ đề hoặc mục đích»), `link-name` → `CMP-003` («Mục đích của link xác định được từ chữ link hoặc ngữ cảnh»), mỗi mục là một Check `layer` `browser`

**Given** các Rule có câu kiểm được bằng phép kiểm cấu trúc của bộ kiểm tự động
**When** bảng ánh xạ được mở rộng tiếp
**Then** `nested-interactive` → `CMP-006` («không biến cả card thành nested interactive»), `th-has-data-cells` và `td-headers-attr` → `TBL-001` («header có association»), `landmark-one-main` và `page-has-heading-one` → `LND-001` («Heading/landmark rõ»), mỗi mục là một Check `layer` `browser`
**And** Reference consumer vẫn chạy sạch với bảng ánh xạ mới, hoặc vi phạm thật được sửa trong story này

**Given** mỗi Check khai trong story này
**When** chạy test của Story 12.1
**Then** mỗi Check có case dương (trang hoặc đột biến làm phép kiểm báo vi phạm) và case âm (Reference consumer sạch)
**And** bộ test hiện có, Bộ hồi quy âm và test kích thước của Story 12.2 vẫn pass

**Covers:** FR-45 · **Spine:** AD-10, AD-15 · **Audit:** CT-03, CT-U5

### Story 12.13c: Add Static Checks for Focus Motion and Typography

As a agent lập trình,
I want `uxui verify` có thêm Check tĩnh cho focus bị xoá, chuyển động thiếu tuỳ chọn giảm, đơn vị chữ, link giả nút, khoá zoom, chặn trình quản lý mật khẩu, webfont thiếu tiếng Việt và scope mode thiếu trục,
So that các lỗi này bị báo ngay trên mã của tôi trước khi tới bộ trình duyệt, và phần `PASS` thật sự kiểm trên repo của tôi rộng hơn.

**Acceptance Criteria:**

**Given** Check tĩnh đã có sau Epic 6 và 7 cho `FND-001` («dùng token đã được phê duyệt»), `A11Y-001` («chữ thường ≥4.5:1, chữ lớn ≥3:1») và `A11Y-005` («hình ý nghĩa có alt phù hợp, trang trí alt rỗng»), được khai thêm `quote` theo Story 12.1; riêng `A11Y-001` có ba Check tầng `static` của Epic 7: `token-contrast`, `class-contrast` và `declaration-contrast`, mỗi Check khai `layer: static`, Rule `A11Y-001` và `quote` «chữ thường ≥4.5:1, chữ lớn ≥3:1»
**When** story này thêm Check `layer` `static` trong `verify`, mỗi Check khai theo AD-10 và chỉ dùng năm loại facts sẵn có (không mở rộng Source adapter HTML cho ngôn ngữ trang, tiêu đề, nhãn form, thứ tự heading)
**Then** có Check, mỗi ánh xạ kèm `quote`, cho: `A11Y-002` («focus nhìn thấy»: khối `:focus` hoặc `:focus-visible` đặt `outline: none` hoặc `outline: 0` mà cùng khối không khai `box-shadow` hay `outline` khác `none`); `FND-006` («tôn trọng reduced motion») và `A11Y-009` («hỗ trợ giảm chuyển động»): `transition` hoặc `animation` có thời lượng khác 0 khi App scope không có nguồn giảm chuyển động; `FND-004` («Dùng rem cho text, line-height không đơn vị»): `font-size` dùng `px`, hoặc `line-height` có đơn vị độ dài; `CMP-003` («Button thực thi hành động, link điều hướng»): phần tử `a` không `href` mang `role="button"` hoặc trình xử lý bấm; `RSP-004` («không chặn zoom») và `A11Y-004` («Không khóa zoom»): `meta name="viewport"` có `user-scalable=no` hoặc `0`, hoặc `maximum-scale` nhỏ hơn 2; `AUT-001` («Cho password manager/autofill/paste»): `input type="password"` mang `autocomplete="off"`; Rule webfont của nhóm `I18N` (câu của Story 12.9): `@font-face` có `unicode-range` không phủ U+1EA0–U+1EF9; Rule view transition của nhóm `WEB` (câu của Story 12.8): CSS có `@view-transition` hoặc selector `::view-transition-*` khi App scope không có khối `prefers-reduced-motion: reduce` đặt `animation` của `::view-transition-*` thành `none`
**And** phép kiểm bộ ba `data-brand`/`data-theme`/`data-density` của HTML mode validator (alpha.1 gắn `A11Y-005`) được tách thành Check riêng `BRD-001` («Scope runtime phải khai báo đủ brand/theme/density (explicit tuple)»); Issue của nó đổi `ruleId` từ `A11Y-005` sang `BRD-001`, ghi trong changelog, điều kiện báo không đổi
**And** không có Check nào cho `EXC-002`: ngoại lệ hết hạn là hành vi của engine trên sổ ngoại lệ (Epic 7), không phải Check (AD-10)

**Given** nguồn giảm chuyển động của một App scope là một trong hai thứ: file CSS trong App scope có khối `@media (prefers-reduced-motion: reduce)` đặt thời lượng `transition` và `animation` về 0 cho selector `*`, hoặc fact `element` `link[href]` hay fact `at_rule` `@import` trỏ tới `tokens/runtime.css` của Framework
**When** Check `FND-006`/`A11Y-009` (khai trong module của nó là Check cần facts toàn App scope, AD-10) chạy, với engine đưa cho Check facts `at_rule`, `element` của mọi file thuộc App scope kể cả khi Scope file là `changed` hay `staged` (Issue chỉ báo trên file trong Scope file)
**Then** Check không báo khi App scope có nguồn giảm chuyển động; case âm: Reference consumer enterprise hiện tại (`consumers/enterprise/src/app.css` có `transition`, giảm chuyển động do `runtime.css` lo) cho 0 Issue của Check này
**And** case dương: cùng consumer bỏ tham chiếu `runtime.css` cho đúng một Issue mỗi khai báo `transition` có thời lượng khác 0

**Given** các Check mới
**When** chạy bộ test của `verify`
**Then** test của Story 12.1 xác nhận mỗi Check có case dương và case âm, và mỗi Check có golden test facts nếu Check cần trường facts chưa có golden
**And** hai Reference consumer HTML vẫn cho `PASS` với `uxui verify --scope full --json` theo nghĩa của PRD §3 (mọi Check tầng `static` áp dụng đã chạy trên mọi File UI trong phạm vi, không Issue, `conformanceGaps` rỗng); vi phạm thật bị phát hiện được sửa trong consumer ở story này, không bằng ngoại lệ hay Baseline

**Given** một Consumer repo có Runtime thiếu Rule ID mà một Check mới khai
**When** chạy `uxui verify --scope full --json`
**Then** Check đó ghi `NOT_RUN` với `RULE_NOT_IN_RUNTIME` (mã cấp `check` đăng ký ở Story 3.4a, phát từ Story 6.1), lượt cao nhất là `PARTIAL`, không bao giờ `PASS`

**Given** bộ test hiện có, Bộ hồi quy âm và test kích thước của Story 12.2
**When** chạy sau story này
**Then** tất cả vẫn pass

**Covers:** FR-45 · **Spine:** AD-1, AD-5, AD-10, AD-15 · **Audit:** CT-03, CT-U5

### Story 12.13d: Reach 25 Percent Rule Coverage by Named Checks

As a người rà soát,
I want ít nhất 25% Rule có Check đứng tên dẫn được câu Rule mà nó kiểm, tính trên cả ba tầng, và Verify gói chặn khi tỷ lệ tụt,
So that tỷ lệ được báo là phần rulebook thật sự được máy kiểm, không phải nhãn dán, và tôi thấy riêng phần mà `PASS` của `uxui verify` kiểm trên repo của tôi.

**Acceptance Criteria:**

**Given** toàn bộ Rule sau các story 12.4 đến 12.13c, tổng N Rule (127 của alpha.1, `CMP-003` được dùng lại cho Story 12.5 nên không thêm Rule, cộng các Rule mới của các story 12.7 đến 12.10; N ≥ 143)
**When** chạy `uxui verify --package --json`
**Then** số Rule có ít nhất một ánh xạ hợp lệ theo Story 12.1 (có `quote` nguyên văn) ở bất kỳ tầng nào ≥ ⌈0,25 × N⌉ `[ASSUMPTION: 25%]` (với N = 143 là 36 Rule), với ngưỡng là hằng số có tên trong `release` kèm lý do (NFR-6)
**And** Envelope báo tỷ lệ chung, tỷ lệ riêng của từng tầng `static`, `package`, `browser` và số Rule theo `method` (SM-6); tỷ lệ riêng từng tầng không có ngưỡng chặn
**And** số Rule MUST không thấp hơn 77 của alpha.1 cộng số Rule MUST mới thêm trong epic này (SM-C2), không Rule nào bị xoá hay hạ mức để đạt tỷ lệ

**Given** danh sách Rule có Check, ghi thành dữ liệu cố định trong test kèm `quote` của từng cặp Check → Rule nêu ở Story 12.3, 12.13a, 12.13b, 12.13c: tầng `static` 14 Rule (`FND-001`, `A11Y-001`, `A11Y-005`, `BRD-001`, `A11Y-002`, `FND-006`, `A11Y-009`, `FND-004`, `CMP-003`, `RSP-004`, `A11Y-004`, `AUT-001`, Rule webfont của `I18N`, Rule view transition của `WEB`); thêm 3 Rule có Check tầng `package` và không có Check tầng `static` (`FND-003`, `FND-007`, Rule cặp kề nhau của `DVZ`); thêm 22 Rule chỉ có Check tầng `browser` (`RSP-001`, `RSP-005`, `A11Y-006`, `CMP-007`, Rule chiều cao dòng của `I18N`, `FRM-001`, `FRM-002`, `A11Y-007`, `MED-002`, `A11Y-003`, `INT-001`, `INT-002`, `AIU-003`, `AIU-004`, `CBK-001`, `REC-003`, `FDB-001`, `CNT-003`, `FRM-004`, `CMP-006`, `TBL-001`, `LND-001`); tổng 39 Rule khác nhau, trong đó 14 Rule `mixed` và 25 Rule `framework-checked`; `A11Y-001` có ba Check tầng `static` (`token-contrast`, `class-contrast`, `declaration-contrast`), Check cặp contrast tầng `package` (Story 12.13a) và `color-contrast` tầng `browser` (Story 12.3) nhưng chỉ được đếm một lần, ở nhóm `static`; test fail khi một Rule ID xuất hiện hai lần trong dữ liệu cố định
**When** test đọc chỉ mục Rule đã sinh
**Then** mỗi Rule trong danh sách có ít nhất một Check ở đúng tầng đã ghi với đúng `quote`; Rule nào thiếu, hoặc `quote` khác dữ liệu cố định, làm test fail và nêu Rule ID cùng tầng; đổi danh sách hay `quote` phải sửa dữ liệu cố định nên hiện trong diff để người duyệt xét (kiểm bằng người duyệt)
**And** không có Rule dự phòng: nếu N thật lớn tới mức ⌈0,25 × N⌉ > 39 (N > 156), story chưa xong cho tới khi viết thêm Check thật theo luật trích câu của Story 12.1 và đưa vào danh sách; không ánh xạ Check sẵn có sang Rule mà nó không kiểm

**Given** một bản sao Framework trong thư mục tạm đã gỡ đủ khai báo Check để tỷ lệ xuống dưới 25%, rồi chạy lại generator chỉ mục Rule trên bản sao đó
**When** chạy `uxui verify --package --json`, trong đó tỷ lệ tính từ trường `checks` của chỉ mục Rule đã sinh, còn `cli` lấy registry tầng `static` từ barrel `verify` và truyền dưới dạng dữ liệu vào hàm Verify gói của `release` để đối chiếu với chỉ mục (`release` không import `verify`)
**Then** trạng thái `FAIL`, exit `1`, Envelope có đúng một Issue về tỷ lệ nêu tỷ lệ đo được và ngưỡng, và không có Issue lệch registry/chỉ mục
**And** một case riêng: gỡ một khai báo Check tầng `static` mà không chạy lại generator cho Issue lệch registry/chỉ mục nêu Check ID, `FAIL`, exit `1`

**Given** dữ liệu và mã tại commit alpha.1 `a1e18fb` (khoảng 4% Rule được máy kiểm)
**When** chạy test `test_ct_03_named_check_coverage_threshold`
**Then** test fail trên alpha.1 và pass sau story này
**And** `CT-03` trong sổ hồi quy audit trỏ thêm tới tên test này

**Covers:** FR-45 · **Spine:** AD-1, AD-10, AD-15, AD-19 · **Audit:** CT-03, E2E-05, CT-U5

## Epic 13: Lean, Standards-Aligned Tokens

Token nhẹ và sạch, tôn trọng tuỳ chọn người dùng, theo DTCG 2025.10, và có Reference consumer React + Tailwind. Story 13.1 đi trước 13.2 để mode mới sinh ra theo cách chỉ phát phần khác mặc định. Story 13.4 (quy ước tên, bí danh) đi trước 13.6 để resolver chỉ khai tên đã chuẩn. Story 13.3 đi trước 13.8 và 13.9 vì hai story đó dùng đoạn media query sinh. Story 13.6 quyết định dạng resolver DTCG mà spine để ở mục Deferred.

### Story 13.1: Emit Only Per-Mode Differences in Token CSS

As a người dùng Consumer repo,
I want `tokens.css` chỉ phát những giá trị khác mặc định cho từng mode,
So that trang tải ít CSS hơn mà mọi token vẫn ra đúng giá trị như trước.

**Acceptance Criteria:**

**Given** quyết định selector của story này: khối `:root` mang đủ mọi biến `--ds-*` của tổ hợp mặc định `default`/`light`/`comfortable`; mỗi giá trị của mỗi trục có một khối selector một thuộc tính (`[data-brand="emerald"]`, `[data-theme="dark"]`, `[data-density="compact"]`, `[data-density="touch"]`), và mỗi giá trị mặc định có một khối reset (`[data-brand="default"]`, `[data-theme="light"]`, `[data-density="comfortable"]`); mỗi khối của một trục phát hợp các biến mà mọi giá trị của trục đó đổi (khối `touch` phát đủ 9 biến mà trục density đổi, không chỉ 6 biến của riêng `touch`), cộng bao đóng alias `var()` bắc cầu tính trên đồ thị alias của nền và mọi overlay (alias phải khai lại tại ranh giới scope để phân giải theo giá trị mới); thứ tự khối trong file là brand, theme, density
**When** generator đầu ra token sinh `tokens.css`
**Then** test đọc file thấy không còn selector ghép ba thuộc tính, và mỗi khối trục chứa đúng tập biến nói trên (trên nguồn alpha.1: hợp các biến đổi theo trục là 11 cho brand, 62 cho theme, 9 cho density; sau khi cộng bao đóng alias là 28, 118, 17)
**And** ranh giới scope lồng vẫn phải khai đủ `data-brand`, `data-theme`, `data-density` trên cùng phần tử vì có biến semantic phụ thuộc cả brand lẫn theme (ví dụ `semantic.color.action.primary.bg`, `semantic.color.text.link`); HTML mode validator của `verify` giữ Issue cho phần tử khác `html` khai thiếu trục, và cho phép phần tử `html` khai thiếu trục (trục thiếu lấy giá trị mặc định); test có case cho cả hai

**Given** 12 tổ hợp mode của alpha.1 (brand `default`/`emerald` × theme `light`/`dark` × density `comfortable`/`compact`/`touch`)
**When** generator sinh `tokens.css` theo quyết định trên
**Then** kích thước byte nhỏ hơn ít nhất 60% so với mốc alpha.1 288.109 byte, tức không quá 115.243 byte `[ASSUMPTION: 60%]` (dựng thử khi rà soát trên nguồn alpha.1: 47.541 byte, giảm khoảng 83,5%)
**And** mốc 288.109 byte là dữ liệu cố định trong test, phép đo bỏ qua khối của mode thêm sau alpha.1

**Given** một fixture ghi giá trị tính toán của mọi custom property `--ds-*`, chụp từ `tokens.css` ở commit ngay trước story này (sau Epic 12, không phải `a1e18fb`), trên phần tử gốc cho 12 tổ hợp đủ ba thuộc tính, cho phần tử gốc không thuộc tính, và cho các phần tử của phép thử scope lồng `V-11-positive` (`probe-dark`, `probe-reset`, `probe-sibling`, `probe-portal`)
**When** bộ trình duyệt nạp `tokens.css` mới và đọc `getComputedStyle` với cùng các tổ hợp thuộc tính
**Then** mọi giá trị trùng khớp từng chuỗi với fixture; một khác biệt làm test fail và nêu tên biến cùng tổ hợp
**And** hành vi mới: phần tử `html` chỉ có `data-theme="dark"` cho mọi giá trị bằng tổ hợp `default`/`dark`/`comfortable` của fixture (alpha.1 cho màu sáng vì khối `[data-theme="dark"]` chỉ đặt `color-scheme`); thay đổi này ghi trong changelog

**Given** case `V-11` của Bộ hồi quy âm trong `tools/negative_regression.py` (tên từ Story 10.6) đang gỡ khối selector ghép `[data-brand="emerald"][data-theme="dark"][data-density="compact"]`, không còn tồn tại sau story này
**When** story sửa case đó để gỡ khối reset `[data-brand="default"]` khỏi `tokens.css`
**Then** phép thử scope lồng báo `probe-reset` sai giá trị và case `V-11` vẫn bắt được đột biến; `V-11-positive` trong `tools/browser_smoke.py` pass mà không đổi logic so khớp
**And** bộ test hiện có và phần còn lại của Bộ hồi quy âm vẫn pass

**Given** nguồn token không đổi
**When** CI dựng lại đầu ra token rồi so với git
**Then** không có lệch, và `tokens.css` mang dòng đánh dấu file sinh ở dòng đầu (AD-15)

**Covers:** FR-46 · **Spine:** AD-14, AD-15, AD-19, AD-25 · **Audit:** CT-07

### Story 13.2: Follow the System Theme and Add a High Contrast Mode

As a người dùng Consumer repo,
I want theme đi theo tuỳ chọn sáng tối của hệ điều hành và có chế độ tương phản cao,
So that người dùng chọn giao diện tối hoặc tăng tương phản trong hệ điều hành thì app tự tôn trọng.

**Acceptance Criteria:**

**Given** phần tử gốc có `data-brand`, `data-density` bất kỳ và `data-theme="system"`, trình duyệt mô phỏng `prefers-color-scheme: dark`
**When** bộ trình duyệt đọc mọi `--ds-*` tính toán
**Then** mọi giá trị trùng với khi phần tử gốc có cùng `data-brand`, `data-density` và `data-theme="dark"`; với `prefers-color-scheme: light` thì trùng `data-theme="light"`
**And** khối của `system` theo quy tắc selector của Story 13.1: `[data-theme="system"]` mang giá trị light, cùng selector trong `@media (prefers-color-scheme: dark)` mang giá trị dark, chỉ gồm biến của trục theme và alias phụ thuộc

**Given** trục mới `contrast` với hai giá trị `standard` (mặc định) và `more`, chọn bằng `data-contrast` hoặc theo `prefers-contrast: more`
**When** bộ kiểm contrast của `tokens` chạy trong Verify gói trên mọi brand và theme ở `contrast` `more`
**Then** mọi cặp chữ thường đã khai đạt ≥ 7:1; cặp nào dưới 7:1 làm `uxui verify --package --json` trả `FAIL`, exit `1`, Issue nêu hai vai trò, brand và theme
**And** bộ trình duyệt xác nhận `prefers-contrast: more` cho cùng giá trị tính toán với `data-contrast="more"`
**And** vì giá trị tương phản cao khác nhau giữa light và dark, khối `more` ghép `data-contrast` với dạng theme trên cùng phần tử, không ghép với `data-brand` hay `data-density`: `:root:not([data-theme])[data-contrast="more"]`, `[data-theme="light"][data-contrast="more"]`, `[data-theme="dark"][data-contrast="more"]`, `[data-theme="system"][data-contrast="more"]` (giá trị light), và `[data-theme="system"][data-contrast="more"]` trong `@media (prefers-color-scheme: dark)` (giá trị dark)
**And** dạng theo tuỳ chọn hệ điều hành là `@media (prefers-contrast: more)` chứa cùng các selector với `[data-contrast="more"]` thay bằng `:not([data-contrast="standard"])`, nên `data-contrast="standard"` tắt nó
**And** mỗi khối `more` phát bao đóng biến của trục theme (118 biến trên nguồn alpha.1), không chỉ biến mà overlay `more` đổi, để scope lồng khai theme khác reset đủ biến

**Given** `tokens/modes.json` của alpha.1 có đúng ba trục và hàm đọc danh mục mode của `tokens` từ chối trục khác (`set(c) == {'brand','theme','density'}` ở `tools/build_tokens.py:79`)
**When** story thêm trục `contrast` (`standard` không overlay, `more` trỏ tới overlay chỉ đổi `semantic.color.*`)
**Then** hàm đọc danh mục chấp nhận đúng bốn trục `brand`, `theme`, `density`, `contrast`; số tổ hợp là 24 (12 tổ hợp alpha.1 × 2 giá trị `contrast`) và Verify gói tính contrast trên cả 24
**And** khoá `modes` của `tokens/tokens.bundle.json` giữ nguyên 12 khoá ba phần `brand/theme/density` với nghĩa `contrast` `standard`; 12 tổ hợp `more` nằm dưới một khoá cấp gốc riêng ghi trong changelog, nên `tools/browser_smoke.py` và case `V-14`, `V-16` của Bộ hồi quy âm chạy không đổi

**Given** khối CSS của theme hệ thống và tương phản cao
**When** generator sinh `tokens.css` và bộ trình duyệt đọc mọi `--ds-*` tính toán
**Then** các khối mới theo quy tắc selector của Story 13.1 và của story này, phép đo 60% trên 12 tổ hợp alpha.1 vẫn pass, và test so khớp fixture của Story 13.1 vẫn pass
**And** fixture tính toán thêm các case: `html[data-contrast="more"]` không có `data-theme` (bằng `light`×`more`); `system`×`more` dưới `prefers-color-scheme: dark` (bằng `dark`×`more`); phần tử khai `data-contrast="standard"` lồng trong cha `more` (bằng tổ hợp `standard` cùng theme); `prefers-contrast: more` trên phần tử không khai `data-contrast` (bằng `data-contrast="more"`)

**Given** HTML mode validator của `verify` (alpha.1 từ chối `data-theme` có giá trị không khai trong `modes.themes`)
**When** một file HTML khai `data-theme="system"` trong App scope có cả `light` và `dark` trong `modes.themes`, hoặc khai `data-contrast` là `standard` hay `more`
**Then** không có Issue; giá trị `data-contrast` khác, hoặc `system` khi App scope thiếu `light` hay `dark`, vẫn sinh Issue `HTML mode not declared` như alpha.1; test có case cho từng nhánh
**And** phần tử khác `html` khai `data-theme` nằm trong tổ tiên có `data-contrast="more"` mà không tự khai `data-contrast` sinh Issue nêu thuộc tính thiếu (phần tử như vậy không thừa hưởng `data-contrast` của tổ tiên); test có case dương và case âm
**And** không tên token hay tên thuộc tính `data-*` nào của alpha.1 bị đổi hay xoá (NFR-5); thuộc tính và giá trị mới được ghi trong changelog

**Covers:** FR-46 · **Spine:** AD-14, AD-15, AD-25 · **Audit:** CT-09

### Story 13.3: Generate Media Queries From Breakpoint Tokens

As a người dùng Consumer repo,
I want đoạn media query sinh từ token breakpoint,
So that CSS của tôi không còn số đo cứng như `47.99rem` lệch khỏi token.

**Acceptance Criteria:**

**Given** token `primitive.breakpoint.*`
**When** generator đầu ra token chạy
**Then** nó sinh `tokens/media.css` gồm một khai báo `@custom-media --ds-bp-<tên>` cho mỗi breakpoint dùng cú pháp khoảng (`width >= …` và `width < …`), và `tokens/media.json` ánh xạ tên → chuỗi điều kiện
**And** đầu ra Tailwind chứa cùng giá trị breakpoint; CI dựng lại và không thấy lệch

**Given** hai Reference consumer `consumers/enterprise` và `consumers/marketing` không có bước build CSS
**When** test quét mọi `@media` trong CSS của chúng và mọi thuộc tính `media` trong HTML của chúng (gồm `<source media="(max-width: 47.99rem)">` ở `consumers/marketing/src/index.html` của alpha.1)
**Then** mỗi điều kiện độ rộng trùng nguyên văn một chuỗi điều kiện trong `tokens/media.json`, và chuỗi `47.99rem` không còn xuất hiện trong cả CSS lẫn HTML

**Given** bộ trình duyệt ở độ rộng ngay dưới và ngay trên mỗi breakpoint
**When** hiển thị hai Reference consumer
**Then** bố cục chuyển đúng tại giá trị token, kiểm bằng giá trị tính toán của một thuộc tính bố cục mà consumer đổi theo breakpoint

**Covers:** FR-46 · **Spine:** AD-14, AD-15 · **Audit:** CT-10

### Story 13.4: Flag Orphan Tokens and Enforce One Naming Pattern

As a người bảo trì Framework,
I want Verify gói cảnh báo token không được tham chiếu và validator chặn tên lệch mẫu, với bí danh ngừng dùng cho tên đổi,
So that bộ token không phình vì token thừa và Consumer repo không vỡ khi tên được chuẩn hoá.

**Acceptance Criteria:**

**Given** alpha.1 có 59 token không được tham chiếu theo định nghĩa dưới đây (23 primitive, 36 semantic hoặc component; con số 45 của `content-tokens.md` dùng định nghĩa hẹp hơn, không tính tham chiếu giữa token và cặp contrast)
**When** chạy `uxui verify --package --json`
**Then** mỗi token không được token khác, `runtime.css`, cặp contrast hay Reference consumer nào tham chiếu xuất hiện thành một mục cảnh báo trong Envelope kèm đường dẫn token, và trạng thái không vì thế mà thành `FAIL`; danh sách `requiredTokens` của `tokens/coverage-contract.json` không tính là tham chiếu
**And** token giữ lại có chủ đích mang lý do trong `$extensions`, và token có `$deprecated` (bí danh của tên đổi hoặc token chờ gỡ) không bị cảnh báo; số cảnh báo sau story này là 0
**And** story không xoá token nào (NFR-5): token mồ côi không có lý do giữ được đánh dấu `$deprecated` kèm phiên bản dự kiến gỡ và dòng changelog, việc gỡ thật thuộc bản phát hành major sau

**Given** `tokens/coverage-contract.json` của alpha.1 khoá đủ 359 tên token trong `requiredTokens`
**When** Verify gói kiểm hợp đồng phủ sau story này
**Then** `requiredTokens` vẫn giữ đủ 359 tên alpha.1 và thêm tên mới do đổi tên; phép kiểm «token bắt buộc còn tồn tại» tính cả bí danh `$deprecated` là token còn tồn tại
**And** một bản sao Framework trong thư mục tạm gỡ một tên alpha.1 khỏi nguồn token (không để lại bí danh) làm Verify gói trả `FAIL`, exit `1`, như alpha.1

**Given** mẫu đặt tên token công bố trong `tokens/README.md` và cài trong validator của `tokens`
**When** một bản sao Framework trong thư mục tạm thêm token `semantic.color.Text_Link`
**Then** `uxui verify --package --json` trả `FAIL`, exit `1`, Issue nêu đường dẫn token và mẫu bị vi phạm

**Given** danh sách tên token công khai của alpha.1 ghi thành fixture
**When** test so với nguồn token hiện hành
**Then** mỗi tên alpha.1 còn tồn tại, hoặc là token thật hoặc là bí danh có `$deprecated` trỏ tới tên mới, và bí danh xuất hiện trong mọi đầu ra token (NFR-5)
**And** kiểm tầng alias của `tokens` (alpha.1 bắt semantic chỉ alias primitive, component chỉ alias semantic, `tools/build_tokens.py:65-72`) cho phép riêng token có `$deprecated` alias tới token cùng tầng (ví dụ `semantic.color.focus-inner` → `semantic.color.focus.inner`); case âm: token semantic không có `$deprecated` alias tới token semantic khác vẫn bị từ chối như alpha.1
**And** mỗi tên đổi có dòng trong changelog

**Given** một phép đổi tên chỉ khác ở `-` và `.` (ví dụ `semantic.color.focus-inner` → `semantic.color.focus.inner`), nên bí danh `$deprecated` và token đích có cùng tên biến CSS `--ds-semantic-color-focus-inner` (`css_name` ở `tools/build_tokens.py:111`), trong khi kiểm trùng tên biến CSS của alpha.1 (`tools/build_tokens.py:77`) từ chối mọi cặp trùng
**When** generator đầu ra token chạy
**Then** ở mọi đầu ra mà tên sinh ra của bí danh và token đích trùng nhau, tên đó được phát một lần với giá trị của token đích; kiểm trùng tên miễn đúng cặp bí danh `$deprecated` → token đích của nó; ở đầu ra mà tên khác nhau (ví dụ đường dẫn khoá TypeScript) bí danh vẫn được phát riêng
**And** case âm: hai token không phải bí danh của nhau mà cùng tên biến CSS vẫn bị từ chối như alpha.1, thông báo nêu cả hai đường dẫn

**Given** bộ test hiện có và Bộ hồi quy âm
**When** chạy sau story này
**Then** tất cả vẫn pass, và test so khớp fixture của Story 13.1 vẫn pass (tên mới thêm biến mới, biến cũ giữ giá trị)

**Covers:** FR-47 · **Spine:** AD-14, AD-15 · **Audit:** CT-11

### Story 13.5: Harden Focus Rings and Contrast for Alpha and Disabled

As a người dùng Consumer repo,
I want vòng focus không thể trùng màu nút và bộ kiểm contrast hiểu màu trong suốt và trạng thái disabled,
So that người dùng bàn phím luôn thấy focus và kết quả contrast không bỏ sót màu có alpha.

**Acceptance Criteria:**

**Given** alpha.1 có `semantic.color.focus.ring` bằng `action.primary.bg` (1,00:1 ở mọi mode)
**When** test so giá trị đã phân giải của mọi token focus (kể cả bí danh ngừng dùng) với `action.primary.bg` trên mọi mode
**Then** không token focus đơn lẻ nào trùng giá trị `action.primary.bg`
**And** Verify gói có cặp focus inner với từng `action.*.bg` và focus outer với nền trang, mỗi cặp đạt ≥ 3:1
**And** vì story này đổi giá trị token có chủ đích, fixture giá trị tính toán của Story 13.1 được chụp lại từ đầu ra mới; test liệt kê các biến đổi giá trị so với fixture cũ, danh sách chỉ gồm biến focus và alias phụ thuộc, và được ghi trong changelog

**Given** một nút trong fixture có `box-shadow: 0 1px 2px` sẵn có
**When** bộ trình duyệt đưa focus bàn phím vào nút với `runtime.css` đã nạp
**Then** `box-shadow` tính toán của nút vẫn chứa bóng đổ ban đầu, và vòng focus vẫn hiện (giá trị `outline-style` tính toán khác `none`)

**Given** một màu chữ hoặc viền có alpha nhỏ hơn 1
**When** bộ kiểm contrast của `tokens` tính cặp
**Then** màu đó được trộn với nền của cặp trước khi tính; nền có alpha được trộn với nền trang của theme
**And** case âm: chữ `#000000` alpha 0,2 trên nền `#ffffff` cho kết quả dưới 4,5:1 và bị báo; alpha.1 từ chối màu này thay vì tính

**Given** nhóm cặp trạng thái disabled cho mọi biến thể `action.*`
**When** Verify gói chạy
**Then** báo cáo contrast có nhóm `disabled` liệt kê tỷ lệ của từng cặp; nhóm này không mang ngưỡng chặn vì WCAG 1.4.3 miễn thành phần không hoạt động

**Covers:** FR-47 · **Spine:** AD-14, AD-15 · **Audit:** CT-15, CT-21

### Story 13.6: Publish a DTCG Resolver for Brand Theme and Density

As a người bảo trì Framework,
I want một file resolver theo DTCG Resolver Module 2025.10 làm nguồn duy nhất của các trục mode,
So that công cụ theo chuẩn đọc được token của Framework mà không cần định dạng bundle riêng.

**Acceptance Criteria:**

**Given** tên trường và URL schema của DTCG Resolver Module 2025.10 chưa có trong `tech-verification-2026-12-11.md` (chỉ có trang TR resolver trả HTTP 200)
**When** story bắt đầu, trước khi thi công
**Then** người bảo trì Framework đọc đặc tả Resolver Module 2025.10 trên nguồn chính thức và ghi vào `tokens/README.md` tên các trường cấp gốc, cấu trúc set và modifier, URL schema JSON chính thức nếu đặc tả có công bố, kèm URL nguồn và ngày kiểm; test fail khi URL nguồn hoặc ngày rỗng; nội dung khớp đặc tả (kiểm bằng người duyệt)
**And** các tên trường nêu ở AC dưới (`version`, `sets`, `modifiers`, `default`, `resolutionOrder`) là dự kiến, chưa xác minh; khác đặc tả thì dùng tên của đặc tả

**Given** quyết định của story này cho mục Deferred của spine: định dạng resolver là tài liệu DTCG Resolver Module 2025.10 tại `tokens/uxui.resolver.json` với `version` `2025.10`, `sets` cho primitive, semantic và component, `modifiers` `brand` (`default`, `emerald`), `theme` (`light`, `dark`), `density` (`comfortable`, `compact`, `touch`), `contrast` (`standard`, `more`), mỗi modifier có `default`, và `resolutionOrder` theo thứ tự set rồi brand, theme, density, contrast
**When** đọc `tokens/README.md`
**Then** quyết định này được ghi kèm lý do; `tokens/modes.json` thành file sinh từ resolver, giữ bốn trục `brand`, `theme`, `density`, `contrast` như sau Story 13.2 (24 tổ hợp), và mang thuộc tính đánh dấu file sinh khai trong JSON Schema của `tokens` thay cho dòng đánh dấu (JSON không có chú thích) (AD-15)
**And** hàm đọc danh mục mode của `tokens` chấp nhận đúng bốn trục cộng thuộc tính đánh dấu, từ chối mọi khoá khác; tool MCP `uxui_tokens` vẫn đọc được `tokens/modes.json`
**And** Token bridge không đổi định dạng (AD-14)

**Given** URL schema đã ghi ở bước kiểm lại đầu story (URL dự kiến `https://www.designtokens.org/schemas/2025.10/resolver.json`, chưa xác minh)
**When** test kiểm `tokens/uxui.resolver.json`
**Then** nếu đặc tả công bố schema chính thức, schema đó được chép vào fixture của test kèm SHA-256 ghi trong test (không tải mạng lúc chạy, NFR-2) và file hợp lệ theo `jsonschema`; nếu không, test dựng bộ kiểm cấu trúc từ văn bản đặc tả như FR-48 cho phép và ghi rõ điều này trong `tokens/README.md`
**And** trong cả hai nhánh, một bản sao thiếu trường thứ tự phân giải hoặc có giá trị mặc định của modifier không khớp context bị từ chối

**Given** hàm phân giải resolver của `tokens` và một fixture chụp từ `tokens/tokens.bundle.json` ở commit ngay trước story này (sau Story 13.5, không phải `a1e18fb`)
**When** phân giải với từng tổ hợp có trong fixture (12 tổ hợp `standard` và 12 tổ hợp `more`)
**Then** mọi token có giá trị trùng giá trị trong fixture cho cùng tổ hợp; một khác biệt làm test fail và nêu token cùng tổ hợp

**Given** generator đầu ra token
**When** CI dựng lại `tokens.css`, `tokens.bundle.json`, đầu ra Tailwind và TypeScript từ resolver
**Then** không có lệch với git, và chuỗi định dạng `local-resolved-bundle-not-dtcg-resolver-module` không còn trong bundle
**And** `tokens.bundle.json` mang thuộc tính đánh dấu khai trong JSON Schema của `tokens`, `tokens.json` (định dạng DTCG) mang dấu trong `$extensions`; cả hai có tên trong danh mục file sinh (AD-15)

**Given** case `V-16` của Bộ hồi quy âm trong `tools/negative_regression.py` (tên từ Story 10.6) đang thêm và bớt mode bằng cách sửa `tokens/modes.json`, file nay là file sinh
**When** story sửa case đó để thêm và bớt mode bằng cách sửa `tokens/uxui.resolver.json`
**Then** case `V-16` vẫn bắt được cả hai đột biến (thêm density cho 16 khoá ba phần, bớt density bị Verify gói từ chối)
**And** bộ test hiện có và phần còn lại của Bộ hồi quy âm vẫn pass

**Covers:** FR-48 · **Spine:** AD-14, AD-15, AD-22, AD-25 · **Audit:** CT-08

### Story 13.7: Add Typography Composites and OKLCH Colors with Fallback

As a người dùng Consumer repo,
I want token typography dạng tổ hợp theo DTCG và token màu không gian rộng có dự phòng sRGB,
So that tôi dùng được màu OKLCH mà trình duyệt cũ và bộ kiểm contrast vẫn có giá trị đúng.

**Acceptance Criteria:**

**Given** alpha.1 không có token khoảng cách chữ nào (0 token `letterSpacing`), nên story thêm primitive `primitive.font.letter-spacing.normal` (`0px`), `primitive.font.letter-spacing.tight`, `primitive.font.letter-spacing.wide` (`$type` `dimension`, đơn vị `px` hoặc `rem` theo DTCG) và semantic `semantic.font.letter-spacing.*` alias tới chúng
**When** story thêm token `$type` `typography` tại `component.typography.<vai trò>` cho các vai trò chữ hiện có (`body`, `caption`, `control`, `display`, `heading-large`, `heading-medium`, `heading-small`, `helper`, `hero`, `lead`), `$value` là đối tượng có `fontFamily`, `fontSize`, `fontWeight`, `letterSpacing`, `lineHeight`, mỗi thành phần tham chiếu một token `semantic.font.*` cùng kiểu (để overlay density đổi `semantic.font.*` vẫn chảy vào tổ hợp)
**Then** validator của `tokens` chấp nhận token tổ hợp hợp lệ theo DTCG Format 2025.10; kiểm tầng alias coi `$value` đối tượng của token `typography` là hợp lệ khi mọi thành phần là tham chiếu tới tầng semantic với kiểu khớp (`fontSize` và `letterSpacing` là `dimension`, `lineHeight` là `number`, `fontWeight` là `fontWeight`, `fontFamily` là `fontFamily`)
**And** case âm: thành phần mang giá trị thô, tham chiếu primitive, hoặc tham chiếu sai kiểu bị từ chối và nêu đường dẫn token cùng tên thành phần

**Given** token `typography` của story này
**When** generator đầu ra token chạy
**Then** `tokens.css` có năm biến thành phần cho mỗi vai trò (`--ds-component-typography-<vai trò>-font-family`, `-font-size`, `-font-weight`, `-letter-spacing`, `-line-height`, mỗi biến là `var()` tới biến semantic tương ứng); preset Tailwind v3 có mục `fontSize` dạng `[size, { lineHeight, letterSpacing, fontWeight }]`; khối `@theme` v4 có `--text-<vai trò>` cùng các biến `--text-<vai trò>--line-height`, `--text-<vai trò>--letter-spacing`, `--text-<vai trò>--font-weight`; module TypeScript xuất hằng có kiểu gồm năm trường cho mỗi vai trò
**And** CI dựng lại và không thấy lệch; mọi biến CSS có trong fixture giá trị tính toán chụp từ `tokens.css` ở commit ngay trước story này (không phải `a1e18fb` hay fixture gốc của Story 13.1) vẫn ra cùng giá trị, biến mới nằm ngoài phép so

**Given** validator chấp nhận màu `colorSpace` `oklch` khi kèm trường `hex` dự phòng, và từ chối màu `oklch` thiếu `hex`
**When** generator sinh `tokens.css` cho một token OKLCH trong fixture
**Then** biến mang giá trị `hex` ngoài cùng và giá trị `oklch()` nằm trong khối `@supports (color: oklch(0 0 0))`

**Given** cặp contrast có ít nhất một màu OKLCH
**When** bộ kiểm contrast của `tokens` chạy
**Then** cặp được tính hai lần, trên giá trị `hex` dự phòng và trên giá trị OKLCH quy về sRGB theo gamut mapping của CSS Color 4; một trong hai dưới ngưỡng làm `uxui verify --package --json` trả `FAIL`, exit `1`, Issue nêu giá trị bị trượt
**And** case âm trong fixture: OKLCH đạt ngưỡng nhưng `hex` dự phòng không đạt thì bị báo

**Covers:** FR-48 · **Spine:** AD-14, AD-15 · **Audit:** CT-08

### Story 13.8: Fix Accessibility Defects in Existing Reference Consumers

As a người dùng Consumer repo,
I want hai Reference consumer hiện có hết các lỗi accessibility đã nêu ở audit,
So that tôi chép mẫu từ Framework mà không chép theo lỗi.

**Acceptance Criteria:**

**Given** trường tên trong `consumers/marketing/src/index.html` (alpha.1 dùng `autocomplete="off"`)
**When** bộ trình duyệt đọc thuộc tính `autocomplete` của trường
**Then** giá trị là `name` (WCAG 1.3.5)

**Given** trang `consumers/enterprise/src/index.html` có `lang="vi"`
**When** bộ trình duyệt duyệt cây accessibility
**Then** mọi nhãn form và nhãn điều khiển bằng tiếng Việt, và ký tự trang trí `●` nằm trong phần tử `aria-hidden="true"`

**Given** nút `type="button"` đang không dùng được kèm lời giải thích trong enterprise (alpha.1: `disabled` cùng `aria-describedby="disabled-reason"`, nằm ngoài mọi `form`, `consumers/enterprise/src/index.html:128`)
**When** người dùng bàn phím nhấn Tab tới nút rồi nhấn Enter và Space
**Then** focus tới được nút (nút dùng `aria-disabled="true"` thay vì `disabled`), accessible description của nút chứa lời giải thích, và nội dung `#button-result` không đổi sau cả hai phím (không trình xử lý nào chạy)

**Given** các eyebrow của enterprise (alpha.1 viết hoa sẵn trong mã nguồn như `OPERATIONS / REFERENCE WORKSPACE`, `01 / COMPONENTS`)
**When** bộ trình duyệt đọc mọi phần tử `.eyebrow`
**Then** nội dung nguồn của mỗi eyebrow có ít nhất một chữ thường và `text-transform` tính toán là `uppercase`
**And** phần chữ tiếng Anh còn lại nằm trong phần tử có `lang="en"`, hoặc đã dịch sang tiếng Việt

**Given** dữ liệu tại commit alpha.1 `a1e18fb`
**When** chạy test `test_ct_06_marketing_name_autocomplete`
**Then** test fail trên alpha.1 và pass sau story này
**And** `CT-06` được ghi trong sổ hồi quy audit trỏ tới tên test đó
**And** bộ kiểm accessibility tự động của story 12.3 chạy trên hai Reference consumer sau story này không có vi phạm nào

**Covers:** FR-50 · **Spine:** AD-19 · **Audit:** CT-06, CT-19

### Story 13.9: Add a React and Tailwind Reference Consumer Verified in CI

As a người bảo trì Framework,
I want một Reference consumer React + Tailwind dùng token của Framework và qua verify trong CI,
So that đường JSX/TSX và Tailwind được kiểm trên một app giống Consumer repo thật.

**Acceptance Criteria:**

**Given** Reference consumer mới `consumers/react-tailwind` dùng đầu ra Tailwind và `tokens.css` của Framework, có ít nhất một form, một bảng và một biểu đồ dùng token `semantic.color.chart.*`
**When** CI chạy `uxui verify --scope full --json` trên nó
**Then** trạng thái `PASS`, exit `0`, theo nghĩa duy nhất của PRD §3: mọi Check tầng `static` áp dụng cho App scope đã chạy trên mọi File UI trong phạm vi, không có Issue và không có khoảng miễn nào
**And** mọi file `.tsx` có trong danh sách file đã kiểm bằng Source adapter JSX/TSX, không file nào `UNSUPPORTED`, không Check nào `NOT_RUN`, `conformanceGaps` rỗng (không cấu hình ngoài repo, không Check bị tắt, không Token bridge, không Baseline, không ngoại lệ), mọi mục `checksNotApplicable` có `reason` `token-bridge-not-in-use`, và Envelope ghi `rulesNotStaticallyChecked`; CI không ghi gì về Rule chưa có Check tầng `static` như đã đạt
**And** consumer không dùng Token bridge (`tokenBridgeInUse` rỗng, `bridgedTokenUsageCount` = 0), không dùng class lấy giá trị từ bảng màu hay thang đo mặc định của Tailwind, và Envelope có `partiallyCheckedFiles` = 0, `unanalyzedClassExpressions` = 0, `uncoveredUiFileCount` = 0; mọi chuỗi class trong consumer là chuỗi tĩnh hoặc lời gọi gộp class với đối số tĩnh, để `PASS` này đúng nghĩa của AD-5

**Given** một bản sao của consumer mới trong thư mục tạm có thêm class `text-[#ff0000]` trong một file `.tsx`
**When** chạy `uxui verify --scope full --json`
**Then** trạng thái `FAIL`, exit `1`, Issue chỉ đúng file và dòng đó

**Given** consumer mới được build bằng dependency khoá trong lockfile có hash
**When** bộ trình duyệt và bộ kiểm accessibility tự động chạy trên bản build
**Then** không có vi phạm, và điều kiện độ rộng trong `@media` lấy từ `tokens/media.json` hoặc breakpoint của đầu ra Tailwind

**Given** wheel và Runtime cho Consumer repo
**When** test liệt kê nội dung gói
**Then** không có file nào dưới `consumers/react-tailwind`, và gói vẫn < 1 MiB nén (NFR-8)

**Covers:** FR-50, FR-46 · **Spine:** AD-10, AD-11, AD-14, AD-18 · **Audit:** CT-22
