# Chuẩn đích: khảo sát monorepo cho PRD UXUI Engineering

Ngày 11/12/2026. Bản tóm tắt ẩn danh của khảo sát chỉ đọc. Tám mục chưa được Git theo dõi vẫn giữ nguyên trước và sau khảo sát. Các con số dưới đây là số đo lịch sử, không phải kết quả kiểm lại trên kho gốc.

## 1. Kết luận

Chỉ đọc 501 tệp đầu tiên khiến CLI chọn sai công nghệ, thư mục nguồn và profile. Cần phát hiện theo manifest của từng workspace, kiểm tra riêng từng App scope và đọc token hiện có thay vì yêu cầu thay hệ giao diện. Đánh giá sai cả ba yếu tố có thể khiến lệnh thành công mà không kiểm được phần UI chính.

## 2. Cơ sở kỹ thuật

### 2.1 Hướng dẫn dự án

Có hai tệp hướng dẫn cục bộ, một tệp tham chiếu tệp kia. Cài đặt phải giữ nguyên nội dung, không chèn cùng một khối hai lần. Một mô tả công nghệ lệch một phiên bản major so với bản cài. Luật cục bộ có ưu tiên cao hơn gợi ý mặc định của Framework.

### 2.2 Bố cục monorepo

pnpm 10 quản lý 12 thư mục ứng dụng, 17 gói và một nhóm dịch vụ. Có **9 ứng dụng giao diện**, 8 gói có UI, trong đó hai gói dùng chung có 156 và 101 tệp TSX. Không có thư mục nguồn chung ở cấp gốc; cần xét cả ứng dụng lẫn gói dùng chung.

### 2.3 Stack

Tám ứng dụng dùng React 19, Vite 8 và Tailwind 3; một ứng dụng dùng React 18 và Vite 5, không dùng gói UI chung. shadcn dùng CSS variables theo kiểu default; không suy diễn phiên bản khi không có bằng chứng. Có 27 gói Radix, Lucide, Recharts, React Hook Form, Zod 4, TanStack Table 8 và Virtual 3. Tailwind dùng cấu hình JS/TS và preset chung; không đòi cú pháp riêng của Tailwind 4. Chỉ ứng dụng chính có manifest shadcn.

### 2.4 Token và chủ đề

Nguồn token chung có 1.261 dòng, trong đó 273 dòng khai biến. Ứng dụng chính bổ sung 107 biến. Token màu có cả bộ ba kênh HSL và tham chiếu qua `var()`, có thang sắc độ, biểu đồ và biến cục bộ. Các ứng dụng có thể ghi đè cùng một vai trò. Tám ứng dụng đổi giao diện bằng class `.dark`, một ứng dụng cố định giao diện tối. Mật độ phụ thuộc loại con trỏ; không thể giả định thuộc tính dữ liệu cho thương hiệu hoặc mật độ. Không tìm thấy họ `--ds-*`. Cần kiểm phông chữ thực sự được nạp và hỗ trợ tiếng Việt.

### 2.5 Số liệu

| Phép đếm | Kết quả |
|---|---|
| Tệp giao diện và mã trong ứng dụng + gói | 9.079 TSX, 8.897 TS, 22 CSS, 0 SCSS, 18 HTML |
| Trong nguồn ứng dụng chính | 6.836 TSX, 6.128 TS, 9 CSS, 0 HTML |
| Tệp TSX test/spec | 2.182 |
| Hex ngoài test | 782 lượt trong 59 tệp TSX, 310 lượt trong CSS |
| Màu tùy ý / kích thước tùy ý trong lớp Tailwind | 144 / 3.167 lượt, trong đó 1.829 lượt kích thước ở ứng dụng chính |
| Style nội tuyến / màu RGB(A) trong TSX | 458 lượt (299 ở ứng dụng chính) / 77 lượt |
| TSX ngoài test vượt 300 dòng trong ứng dụng chính | 294 tệp; hai tệp dài nhất 832 và 818 dòng |

Đây là phép đếm thô. Hai cụm minh họa SVG có 58 và 42 lượt hex. Không được quy mọi màu minh họa thành lỗi UI hoặc quy mọi kích thước tính động của bộ ảo hóa thành lỗi style.

### 2.6 Quản trị

Cần thống nhất quy tắc nhập, phân lớp và ngưỡng; đối chiếu catalog với API TypeScript và thành phần đã sử dụng. Sáu bên tiêu thụ cần kiểm build và kiểu riêng; build không bảo đảm kiểm kiểu. Kiểm từng biến thể theo theme, responsive, bàn phím và lớp phủ. Có nhiều ngưỡng dòng tệp khác nhau; cấu hình phải thể hiện rõ ngưỡng nào áp dụng.

### 2.7 Khả năng cùng tồn tại

Hai vị trí cài đã có 2 và 31 skill, không trùng 18 skill dự kiến. Có cấu hình MCP cục bộ (`supabase_<project>`), hook và đích bị Git bỏ qua. Không thay cấu hình hay bật hook tự động.

### 2.8 Kiểm tra dự án

Đã có 85 script kiểm, 26 lệnh UI và 4 luật ESLint tùy chỉnh. Hỗ trợ đối chiếu theo phần thay đổi và theo cây đầy đủ, phối hợp với bộ kiểm có sẵn. Dự án có kiểm thử đơn vị và kiểm thử trình duyệt.

### 2.9 Nội dung giao diện

Cả 9 ứng dụng đều dùng tiếng Việt. Ứng dụng chính có 34 mô-đun, 647 tệp dùng lưới dữ liệu, 319 tệp dùng biểu mẫu và 41 tệp dùng biểu đồ. Cần bao quát bảng dữ liệu, dashboard, dialog, tab dày và thao tác cảm ứng.

### 2.10 Trạng thái ban đầu

Không phát hiện dấu vết cài Framework trong vùng khảo sát.

### 2.11 Thử CLI chỉ đọc

`init --dry-run` mất 3,62 giây, thoát 0 nhưng bị cắt ở 501 tệp; không phát hiện framework hay thư mục component, chỉ nhận diện 3 HTML và 2 MJS, gợi ý `landing-content`, adapter `css-html` và một nguồn không tồn tại. Có 43 tệp dự kiến, trong đó 2 tệp có thể va chạm. `doctor` mất 0,18 giây, thoát 1 với `UNINITIALIZED`, không dùng mạng.

## 3. Yêu cầu rút ra cho Framework

- TR-01 Nhận diện workspace từ manifest, liệt kê ít nhất 9 ứng dụng UI với thư mục nguồn tương ứng và cả gói UI dùng chung (§2.2).
- TR-02 Không giới hạn nhận diện stack ở 501 tệp đầu; báo đúng React 19, Vite 8, Tailwind 3 của ứng dụng chính trong dưới 10 giây (§2.3, §2.11).
- TR-03 Gợi ý `saas-erp-crm` cho ứng dụng nghiệp vụ, không dùng `landing-content` cho cả kho; cho phép `--profile` theo từng ứng dụng (§2.9).
- TR-04 Adapter TSX/TS đọc `className`, `cn()`, `cva()` và style nội tuyến; phải trả PASS/FAIL thay vì NOT_RUN khi đủ bằng chứng (§2.5).
- TR-05 Đọc tĩnh cấu hình và preset Tailwind 3, nhận class tùy ý cho màu và kích thước, màu HSL có alpha; không bắt buộc `@theme` (§2.3–2.5).
- TR-06 Cầu token ánh xạ họ `--ds-*` tới kênh HSL, thang màu và đồ thị tham chiếu hiện hữu. Giữ token gốc, sinh mapping và kiểm thử mapping (§2.4).
- TR-07 Mô tả được theme theo class, brand theo ứng dụng và density theo con trỏ; không giả định thuộc tính cố định (§2.4).
- TR-08 Chỉ thêm khối có marker vào hướng dẫn có sẵn; dry-run tách merge và create cho từng tệp (§2.1, §2.11).
- TR-09 Cho phép nhập quy tắc dự án làm nguồn ưu tiên, bao gồm stack, thành phần dùng chung và ngưỡng tệp (§2.1, §2.6).
- TR-10 Không thêm dependency runtime cho bên dùng; sau apply, manifest và lockfile của họ không đổi (§2.6).
- TR-11 Xuất JSON/SARIF, hỗ trợ hook chạy theo `--changed` và `--staged`, không phụ thuộc nhà cung cấp CI (§2.8).
- TR-12 Cho phép tắt hoặc ánh xạ từng Check trùng với ESLint hay bộ kiểm cục bộ, tránh báo trùng (§2.8).
- TR-13 Dùng Baseline để chặn lỗi mới, cho phép ngoại lệ glob có kiểm soát với SVG minh họa và ảo hóa (§2.5).
- TR-14 Đọc ngưỡng dòng từ cấu hình, không viết cứng 300/360/500; xác nhận khả năng áp dụng riêng (§2.5–2.6).
- TR-15 Truy vấn tác vụ tiếng Việt có dấu và không dấu phải trả đúng nhóm rule về bảng, biểu mẫu và dashboard (§2.9).
- TR-16 Kiểm subset tiếng Việt cho phông web cùng chiều cao dòng đủ cho dấu (§2.4).
- TR-17 `doctor` báo `duplicateSkillConflicts` cho cả hai vị trí cài và nhận diện xung đột trước khi ghi (§2.7).
- TR-18 Cảnh báo khi đích cài bị Git bỏ qua và nêu hệ quả với người nhận bản clone (§2.7).
- TR-19 Cho phép đặt cấu hình quản trị, kiểm thử và trạng thái trong thư mục được chọn thay cho cấp gốc đã có 78 mục (§2.11).
- TR-20 Không sửa cấu hình MCP, cài đặt host hoặc hook đã tồn tại (§2.7).
- TR-21 Trên máy phát triển, mục tiêu cho khoảng 18.000 tệp TS/TSX là ≤60 giây khi kiểm toàn bộ và ≤5 giây khi kiểm thay đổi (§2.5).
- TR-22 `doctor` so sánh phiên bản mô tả trong tài liệu với manifest để phát hiện chênh lệch (§2.1).
- TR-23 Cho phép đánh dấu ngoài phạm vi từng ứng dụng có stack, thành phần hoặc preset khác (§2.3).

## 4. Giới hạn

Khảo sát không chạy verify đầy đủ, lint, test hoặc build trên kho tham chiếu. Không xác nhận từng script, cấu hình công cụ, giao diện của dịch vụ, cây làm việc phụ hay khả năng tiếp cận trên trình duyệt. Đối chiếu riêng kết quả đo trên **bản sao** ở Story 7.6.
