# Review đối kháng — lượt 2

- **Đầu vào:** `ARCHITECTURE-SPINE.md` bản viết lại (25 AD, `status: final`), đã đọc trọn; đối chiếu với `reviews/review-adversarial.md`.
- **Bốn quyết định cố ý được tôn trọng, không báo lại như lỗ hổng:**
  1. Runtime ở `vendor/rulebook/`.
  2. Baseline là file `managed`.
  3. `_data` do generator dựng từ cây nguồn.
  4. Giữ bản giao thức `2024-11-05`.
- Phần B chỉ tấn công những chỗ các quyết định này tự tạo xung khắc mới.

## A. Đối chiếu lượt 1

Kết quả: **20 ĐÃ ĐÓNG, 3 ĐÓNG MỘT PHẦN, 0 CHƯA ĐÓNG.**

| ID | Kết luận | Bằng chứng / phần còn hở |
| --- | --- | --- |
| A1 | ĐÃ ĐÓNG | AD-20: «`frameworkdata` sở hữu schema Lock…, hàm tính digest Runtime và hàm kiểm cây Runtime; `release`, `lifecycle` và kiểm tin cậy đều gọi đúng các hàm này»; «Kiểm cây không có danh sách bỏ qua». AD-22 giao Lock và Artifact manifest cho `frameworkdata`. |
| A2 | ĐÃ ĐÓNG | AD-3: «Payload Runtime có đúng một generator, nằm trong `release`… cùng một cây cho ZIP consumer và cho `_data/runtime`»; «CI giải nén ZIP và so digest với `_data`». AD-4: Trust catalog «nằm ngoài payload». AD-20: «`init` từ payload và `install` từ ZIP… giống nhau từng byte». |
| A3 | ĐÃ ĐÓNG | AD-8 thêm lớp `seeded`: «không Lệnh ghi nào sửa hay xoá chúng». AD-9: `design.config.json` «là file `seeded`… phiên bản và Pin chỉ nằm trong Lock». Baseline là `managed` theo quyết định cố ý; hệ quả mới xem R2-1. |
| A4 | ĐÃ ĐÓNG | AD-10: «schema facts có phiên bản với năm loại»; «giải nghĩa class Tailwind là việc của adapter»; «Engine là nơi duy nhất chọn file»; «golden test». |
| A5 | ĐÃ ĐÓNG | AD-16: «hàm thuần nhận cây dữ liệu Runtime đích… không tự lấy Skill từ Bản cài CLI». AD-8: «phân tích và gộp marker Managed block chỉ nằm trong `lifecycle`». |
| A6 | ĐÃ ĐÓNG | AD-12: «App scope, đường dẫn tương đối so với gốc project dạng POSIX chuẩn hoá NFC, `snippet` của fact»; «Issue contrast trên token lấy file khai giá trị vai trò chữ làm `file`». Việc thêm App scope vào dấu vân tay sinh hệ quả mới, xem R2-2. |
| A7 | ĐÃ ĐÓNG | AD-8: «Vị trí cố định, không cấu hình được… `paths` chỉ di dời file `seeded` và Baseline, tính tương đối so với gốc project». Runtime ở `vendor/rulebook/` theo quyết định cố ý. |
| A8 | ĐÃ ĐÓNG | AD-5: «`exit_code(status, reason_code, release)`; chỉ hàm này xử lý `--release`»; «Trạng thái có ba cấp»; «`reasonCodes` là danh sách đầy đủ». |
| B1 | ĐÃ ĐÓNG | AD-16: «Framework không ghi hook vào Consumer repo… lệnh bật hook chỉ in đoạn cấu hình». Từ đây AD-16 và AD-8 nhất quán. |
| B2 | MỘT PHẦN | AD-6 đã phủ ghi Baseline và xuất token, sơ đồ đã có `cli → tokens`, còn `status` và `doctor` thuộc `cli`. **Còn hở:** AD-6 chỉ nêu «hàm thuần của `verify` hoặc `tokens`». `init` cần đề xuất App scope từ nhận diện stack trong `context`, nhưng `lifecycle` không được import `context`. Đội `init` vì vậy vẫn có thể chép lại bộ nhận diện vào `lifecycle` hoặc `config`. **Rule bổ sung:** «Nội dung `design.config.json` do `init` tạo được `cli` lấy từ hàm thuần của `context` rồi giao cho planner như mọi tập file mong muốn khác. Nhận diện stack chỉ nằm trong `context`.» |
| B3 | MỘT PHẦN | AD-21 đã phủ đọc lại Lock, `TRANSACTION_IN_PROGRESS`, khoá cache và ghi nguyên tử; AD-17 phủ việc phân giải lại ở mỗi lời gọi. **Còn hở:** «thư mục tạm riêng của người dùng» không có kiểm quyền. Trên Linux, thư mục tạm của hệ thống dùng chung, nên người dùng khác tạo trước thư mục cache cùng tên và đặt kết quả PASS giả. **Rule bổ sung:** «Thư mục cache được tạo với quyền 0700. Nếu nó đã tồn tại mà không thuộc người chạy hoặc quyền rộng hơn 0700 thì verify bỏ qua cache và ghi cảnh báo ra stderr.» |
| B4 | ĐÃ ĐÓNG | AD-4: «Mọi lệnh đọc dữ liệu Framework… gọi đúng một hàm `frameworkdata.open_runtime(project)`». AD-10: «Check ghi `NOT_RUN` với `RULE_NOT_IN_RUNTIME`». |
| B5 | MỘT PHẦN | AD-10 đã cố định «Thứ tự lọc cố định: Issue thô → ngoại lệ còn hạn → Baseline» và «Ngoại lệ hết hạn sinh một Issue riêng không vào được Baseline». **Còn hở:** chưa nói lệnh ghi Baseline lấy tập Issue ở bước nào. Đội ghi tập Issue thô làm Baseline phình. Đội ghi sau bước Baseline thì xoá mất mục cũ khi ghi lại toàn bộ. **Rule bổ sung:** «Lệnh baseline ghi đúng tập Issue còn lại sau bước lọc ngoại lệ còn hạn, trước bước lọc Baseline.» |
| B6 | ĐÃ ĐÓNG | AD-9: «một JSON Schema duy nhất và một module mặc định duy nhất»; khoá theo miền; «App scope thắng cấp gốc»; `packagePath` «chỉ được đọc khi chuyển đổi». Quy ước Hằng số đã được sửa khớp. |
| B7 | ĐÃ ĐÓNG | AD-4: «Planner của Lệnh ghi gọi cùng hàm tin cậy trên cây sắp cài và dừng khi không tin được, trừ khi có cờ cho phép tường minh». |
| C1 | ĐÃ ĐÓNG | AD-23: «Giá trị mặc định khai trên kiểu yêu cầu. Tham số CLI và schema đầu vào của tool MCP đều suy từ kiểu yêu cầu đó. Phân trang… do hàm dịch vụ thực hiện». |
| C2 | ĐÃ ĐÓNG | AD-15: «Task hint mặc định của từng Skill» nằm trong Hợp đồng workflow; «Bảng từ khoá Việt/Anh… thuộc dữ liệu của `rules`; mọi nơi so khớp Task hint gọi một hàm của `rules`». |
| C3 | ĐÃ ĐÓNG | AD-5: «Mỗi Reason code khai đúng một trạng thái và một exit code; mã đã phát hành không bị đổi tên hay xoá». Quy ước Tên: «thêm tiền tố miền khi trùng chữ». |
| C4 | ĐÃ ĐÓNG | AD-9: «scope có `sourceRoot` dài nhất chứa file; hai scope trùng `sourceRoot` là lỗi cấu hình». AD-13: «File đổi không thuộc App scope nào được đếm riêng». |
| C5 | ĐÃ ĐÓNG | AD-6 bắt đầu bằng «phục hồi Journal dở». AD-7: «`RUNTIME_SWAPPED` gồm cả trường hợp gỡ Runtime». AD-25: chuyển trạng thái alpha.1 là «một bước của planner trong `lifecycle`»; chuyển cấu hình là «hàm thuần trong `config`». |
| C6 | ĐÃ ĐÓNG | AD-14: «Engine gom facts `custom_property` từ adapter CSS rồi gọi `tokens`… `tokens` không đọc file của Consumer repo». |
| D1 | ĐÃ ĐÓNG | AD-12: «File do Framework sinh không chứa thời điểm chạy». Quy ước: «ngày nghiệp vụ do người dùng khai dạng `YYYY-MM-DD`». |
| D2 | ĐÃ ĐÓNG | AD-16: «trùng không tránh được thì kế hoạch nêu rõ và `doctor` báo `DUPLICATE_SKILL_SOURCE`». |

## B. Tấn công lượt 2

Chỉ trên phần mới: AD-20…AD-25, lớp `seeded`, bảng AD-22 và bốn quyết định cố ý. Có năm cặp, xếp theo mức nghiêm trọng.

### R2-1 (Nghiêm trọng) — Baseline `managed`: lỗ hổng A3 quay lại qua cửa sau

- **Cặp:** Epic Baseline (FR-52, `verify` sở hữu file theo AD-22) × Epic Vòng đời (planner, FR-2, FR-8).
- **Bên Vòng đời, đúng AD-8 và FR-2:**
  - Tính danh sách xoá là «mục `managed` trong manifest trừ đi trạng thái mong muốn», như alpha.1 làm (`lifecycle.py` dòng 893). Trạng thái mong muốn của `update` lấy từ `hosts` và Runtime, nên không có Baseline. Kết quả: `update` **xoá Baseline**.
  - `update` dừng khi có Modified managed file, mà người dùng được phép tự bỏ mục khỏi Baseline (FR-52: «Cập nhật Baseline chỉ bỏ bớt mục»). Kết quả: sửa tay Baseline làm mọi `update` sau đó bị chặn.
  - Người dùng đổi `paths.baseline` trong file cấu hình `seeded`. Manifest còn đường dẫn cũ, nên `uninstall` xoá file cũ còn file mới thành `unmanaged`.
- **Bên Baseline:** hiểu câu «chỉ nguồn đó được thay nó» (AD-8) là chỉ lệnh baseline được ghi; chữ «thay» không nói gì về việc xoá hay chặn.
- **Rule siết (AD-8):**
  > Planner của một lệnh chỉ lập kế hoạch tạo, thay hoặc xoá cho các mục `managed` có nguồn là chính lệnh đó; mục `managed` của nguồn khác không bị xoá và không làm lệnh dừng khi lệch hash. Lệnh baseline đọc đường dẫn hiện hành từ `paths` và chuyển mục manifest sang đường dẫn mới trong cùng Giao dịch; chỉ `uninstall` xoá Baseline.

### R2-2 (Cao) — Dấu vân tay chứa App scope và có phiên bản, nhưng Baseline không chuyển đổi được

- **Cặp:** Epic Baseline (`verify`) × Epic App scope (FR-53, cấu hình `seeded`) × Epic Phát hành (nâng CLI).
- **Bên Baseline, đúng AD-12:** Baseline chỉ lưu giá trị băm, khoá mang hậu tố phiên bản.
- **Hai đường làm vỡ Baseline:**
  - **Nâng CLI.** Bản CLI mới đổi công thức dấu vân tay (tăng phiên bản). Baseline cũ không khớp gì, nên mọi Issue cũ thành Issue mới và kết quả là FAIL. Verify thì chỉ đọc, còn AD-25 không liệt kê Baseline trong danh sách chuyển đổi, nên không ai chuyển được.
  - **Thêm App scope.** Người dùng thêm một App scope có `sourceRoot` dài hơn, theo đúng luật gán của AD-9. File đổi App scope thì đổi dấu vân tay, nên Baseline vỡ dù mã không đổi. Chuẩn đích sẽ gặp việc này khi tách package UI dùng chung.
- **Rule siết (AD-12):**
  > Mỗi mục Baseline lưu cả đầu vào của dấu vân tay (Rule ID, Check ID, App scope, đường dẫn, `snippet`, số thứ tự) bên cạnh giá trị băm, để bản CLI mới tính lại được mà không cần mã nguồn cũ. Với Issue gắn vị trí trong file, App scope không thuộc dấu vân tay; App scope chỉ nằm trong `snippet` của Issue contrast trên token.

### R2-3 (Cao) — `open_runtime` trả dữ liệu mà ba package khác sở hữu schema

- **Cặp:** Epic Verify đáng tin (`frameworkdata.open_runtime`, AD-4) × Epic Skill (`hosts` sở hữu Hợp đồng workflow, AD-22) × Epic Ngữ cảnh Rule (`rules` sở hữu chỉ mục Rule) × Epic Token (`tokens`).
- AD-4 nói `open_runtime` «trả dữ liệu (Rule, token, cặp contrast, Hợp đồng workflow)». Sơ đồ lại cho `frameworkdata` chỉ được import `kernel`, còn AD-22 nói «package khác chỉ đọc ghi qua hàm của package sở hữu».
  - **Đội `frameworkdata`:** tự phân tích bốn định dạng thành dict, tạo ra bộ phân tích thứ hai, trái AD-22.
  - **Đội `hosts`:** đọc thẳng file trong Runtime để phân tích, tức là bỏ qua kiểm tin cậy, trái AD-4.
- **Rule siết (AD-4, AD-22):**
  > `open_runtime` chỉ trả một đối tượng Runtime đã kiểm: các byte đã nạp theo đường dẫn tương đối, cùng mức tin cậy và Pin. Package sở hữu theo AD-22 phân tích các byte đó bằng hàm của mình. Không package nào mở file Runtime trên đĩa ngoài `frameworkdata`.

### R2-4 (Cao) — `design.config.json` là `seeded` trong khi cấu hình là nguồn sự thật cho Host và Kênh

- **Cặp:** Epic Vòng đời (`init`, `update`, cờ `--hosts`, `--channel`; FR-4, FR-8) × Epic Cấu hình (AD-9, AD-25).
- **Bên Vòng đời:** cấu hình là `seeded` nên không được ghi. Cờ `update --channel preview` hay `init --hosts codex` chạy lại vì vậy chỉ ghi vào Lock. Lock và cấu hình lệch nhau, trái FR-8 («Lock và cấu hình khớp nhau»). `update` kế tiếp không có cờ đọc cấu hình rồi quay lại Kênh cũ.
- **Bên Cấu hình:** AD-25 nói chuyển cấu hình là hàm thuần, nhưng file `seeded` không bao giờ được ghi lại. Cấu hình alpha.1 (`schemaVersion` 1) vì vậy ở mãi trên đĩa.
  - Đội `config` chuyển đổi trong bộ nhớ mỗi lần đọc.
  - Đội `doctor` báo «schema cũ» mãi mãi.
  - Đội vòng đời tự ghi lại file khi `update`, phạm AD-9.
- **Rule siết (AD-9):**
  > Khi `design.config.json` đã tồn tại, Lệnh ghi từ chối cờ `--hosts` và `--channel` với Reason code `CONFIG_IS_SOURCE` và chỉ người dùng phải sửa cấu hình. Chuyển đổi cấu hình alpha.1 chỉ diễn ra trong bộ nhớ ở mỗi lần đọc, không bao giờ ghi ra đĩa; `doctor` nêu nó là thông tin, không phải finding.

### R2-5 (Trung bình) — `_data` dựng từ cây làm việc: «cũ hơn nguồn» và «ZIP bằng `_data`» được hiểu hai cách

- **Cặp:** Epic Phát hành (AD-3, AD-18) × Epic Bằng chứng/CI (FR-38) × Epic Verify đáng tin (mức `local-dev`).
- **«Cũ hơn nguồn» (AD-3) không có định nghĩa:**
  - Đội A so thời điểm sửa file, nên sai trên checkout mới và trên Windows.
  - Đội B so digest đầu ra của generator.
- **«CI giải nén ZIP và so digest với `_data`»:** ZIP dựng từ git, còn `_data` dựng từ cây làm việc theo quyết định cố ý số 3. Trên máy dev có thay đổi chưa commit, test này luôn fail. Đội test vì vậy hoặc tắt test hoặc dựng `_data` từ git, trái quyết định cố ý.
- **`local-dev`:** checkout editable dựng lại `_data` sau mỗi lần sửa nguồn. Repo thử nghiệm đã `init` trước đó chuyển sang `UNTRUSTED_RUNTIME` mà không có gợi ý nào.
- **Rule siết (AD-3):**
  > `_data` cũ khi digest đầu ra mà generator tính lại từ nguồn hiện hành khác digest của `_data`; thời điểm sửa file không được dùng. Phép so ZIP với `_data` chỉ chạy khi cây làm việc sạch và bỏ qua kèm lý do khi không sạch. Khi Runtime lệch payload của một Bản cài CLI editable, `UNTRUSTED_RUNTIME` kèm gợi ý chạy lại `init`.

## Ghi chú (dưới ngưỡng)

- **Reason code dùng chung giữa hai từ vựng trạng thái.** AD-5 giữ từ vựng trạng thái alpha.1 cho lệnh không phải verify, đồng thời đòi «mỗi Reason code khai đúng một trạng thái». `UNTRUSTED_RUNTIME` xuất hiện ở cả planner (AD-4) lẫn verify (`BLOCKED`). Nên ghi rõ rằng trạng thái khai cho mã là trạng thái của verify, còn lệnh khác chỉ dùng exit code của mã.
