# Đối chiếu đầu vào: audit nội dung/token (CT-*) với PRD nháp

- Ngày: 2026-12-11
- Nguồn audit: `_bmad-output/planning-artifacts/research/audit-2026-12-11/content-tokens.md` (CT-01…CT-23, CT-U1…CT-U5)
- PRD đối chiếu: `prd.md` và `addendum.md` trong cùng thư mục
- Nguồn phụ đã đọc: `_bmad-output/planning-artifacts/research/target-repo.md` (mục 2.4 và TR-05…TR-10)
- Cách kiểm:
  - Đọc toàn văn PRD và addendum.
  - Tính lại số liệu khả thi bằng script trên `rule-index.json` và `tokens/tokens.bundle.json` tại commit `a1e18fb`.
  - Tính contrast cho token mặc định của shadcn bản HSL dùng với Tailwind 3 (không phải token thật của Chuẩn đích).

## Kết luận

PRD phủ đủ cả 23 phát hiện và đủ 5 đề xuất ở mức tiêu đề. Phần hệ quả có nhiều chỗ cần sửa:

- Hai hệ quả không thể đạt nếu giữ nguyên câu chữ: FR-45 «không trường metadata nào giống hệt nhau trên hơn 10% Rule» và FR-46 «hai consumer mẫu không còn breakpoint viết tay».
- Một mốc sẽ tự mâu thuẫn khi thêm mode mới: FR-46 «`tokens.css` nhỏ hơn 60%».
- FR-51 có lỗ hổng lớn nhất: token đã bridge được coi là hợp lệ, nhưng không có bước kiểm contrast nào chạy trên chúng.
- Rơi khỏi PRD: phần AI UX của CT-U5, xuất Figma Variables (CT-U4), kiểm thị lực màu (CVD) cho bảng màu chart (CT-U1), kiểm link định kỳ (CT-18), cặp contrast cho disabled (CT-21), mô tả token có nghĩa (CT-04).

## 1. Bảng phủ ID

| ID | Nơi phủ | Đánh giá |
|---|---|---|
| CT-01 | FR-42 | Phủ. Thiếu kiểm CVD (xem mục 2) |
| CT-02 | FR-43 | Phủ đủ |
| CT-03 | FR-45 | Phủ. Mốc 25% cần định nghĩa lại (mục 2) |
| CT-04 | FR-45, FR-27 | Phủ một phần. Hệ quả viết sai phạm vi; `$description` của token không được nhắc |
| CT-05 | FR-44 | Phủ. Có thể đạt bằng cách gắn nhãn hình thức (mục 2) |
| CT-06 | FR-50 | Phủ đủ |
| CT-07 | FR-46 | Phủ. Mốc 60% xung đột với mode mới (mục 2) |
| CT-08 | FR-48 | Phủ. Hệ quả contrast OKLCH chưa chặt (mục 2) |
| CT-09 | FR-46 | Phủ. Không nêu tên `prefers-contrast` và `light-dark()` |
| CT-10 | FR-23 (lint media query), FR-46 | Phủ. Hệ quả FR-46 không khả thi với CSS thuần (mục 2) |
| CT-11 | FR-47 | Phủ. Xung đột với NFR-5 khi đổi tên token (mục 2) |
| CT-12 | FR-26 | Phủ. Thiếu test cụ thể cho prefix `MBN-` không tồn tại |
| CT-13 | FR-17 | Phủ đủ |
| CT-14 | FR-49 | Phủ đủ |
| CT-15 | FR-47, addendum §4 | Phủ đủ |
| CT-16 | FR-49 | Phủ đủ (có test render 200%) |
| CT-17 | FR-49 | Phủ. Hệ quả không nêu EAA, EN 301 549, Section 508 |
| CT-18 | FR-49 | Phủ một phần. Bỏ mất «kiểm link định kỳ có User-Agent hợp lệ» |
| CT-19 | FR-50, addendum §4 | Phủ. Không có hệ quả kiểm được riêng |
| CT-20 | FR-25 | Phủ đủ |
| CT-21 | FR-47 | Phủ một phần. Có alpha, thiếu cặp disabled «informational» |
| CT-22 | FR-23, FR-50 | Phủ đủ |
| CT-23 | §1 Tầm nhìn, addendum §1 | Ghi nhận. Câu «ánh xạ WCAG chính xác» ở §1 nói quá (mục 2) |
| CT-U1 | FR-42, FR-49 | Phủ một phần. Thiếu CVD, thiếu điều hướng bàn phím trong chart |
| CT-U2 | FR-49 | Phủ ở mức tiêu đề. Hệ quả không nêu `popover`, anchor positioning, container query, view transition, `light-dark()` |
| CT-U3 | FR-49 | Phủ ở mức tiêu đề. Hệ quả chỉ có tiêu đề tiếng Việt và webfont; thiếu logical properties, `dir`, Intl, IME |
| CT-U4 | FR-48, FR-23, FR-46 | Phủ một phần. THIẾU xuất Figma Variables |
| CT-U5 | FR-45, FR-44 | Phủ một phần. THIẾU mở rộng AI UX (streaming kèm citation xác minh được, HITL theo mức rủi ro, nguồn RAG) |

## 2. Hệ quả yếu, sai lệch hoặc mâu thuẫn

### R-01 — FR-45 «Không trường metadata nào giống hệt nhau trên hơn 10% số Rule» không thể đạt

- Đã chạy: các trường có tập giá trị đóng lặp rất nhiều theo bản chất:
  - `platforms` = `["all"]` ở 115/127 Rule
  - `level` = MUST ở 77/127
  - `profiles` = `["all"]` ở 77/127
  - `method` = manual ở 69/127
- Đề xuất: giới hạn câu này cho các trường văn bản tự do (`passWhen`, `evidence`, `verify`, `requirement`).

### R-02 — FR-45 mốc 25% khả thi nhưng định nghĩa còn hở

- 25% của 127 Rule là 32 Rule. Hiện tại khoảng 4–5 Rule (CT-03).
- Khả thi theo ước tính: các Rule có thể kiểm tĩnh hoặc bằng trình duyệt nằm chủ yếu ở A11Y-001…009, FND-001/003/005/006/007, CMP-003/004/007, RSP-001/003/004, TBL-001, FRM-001, MED-002, cộng các check contrast và token. Tổng khoảng 30–35 Rule.
  - Đây là ước tính theo nội dung Rule, chưa dựng từng Check.
  - Các nhóm GOV, EXC, UXR, AIU, AGR, OPS chủ yếu là quy trình, khó máy kiểm.
- Ba chỗ hở:
  - (a) «Check đứng tên» chạy ở đâu chưa rõ: trong CI của Framework trên consumer mẫu (FR-38), hay trong `uxui verify` trên Consumer repo. Đề xuất đếm riêng hai con số.
  - (b) Không có tiêu chí chất lượng cho Check, nên một Check hình thức cũng được tính. SM-C2 chỉ chặn việc hạ mức hoặc xoá Rule. Đề xuất mỗi Check phải có ít nhất một case âm trong bộ hồi quy âm.
  - (c) axe-core là thư viện JS dùng license MPL-2.0. Vendor vào gói chạm vào câu hỏi license đang chờ (`AUD-53`) và NFR-8 (< 1 MiB nén). Cần quyết ở bước kiến trúc.

### R-03 — FR-45 «Chỉ mục Rule nhỏ hơn ít nhất 30%» khả thi nhưng tự kéo ngược

- Đã chạy:
  - Bỏ `evidence`: 134.912 → 118.020 byte (−12,5%).
  - Bỏ thêm `passWhen` ở 119 Rule nơi nó chỉ chép lại `verify`: 91.729 byte (−32%).
  - JSON gọn (không thụt lề): 75.131 byte (−44%).
- Mâu thuẫn trong chính FR-45: yêu cầu viết `passWhen` riêng, đo được cho từng Rule sẽ làm chỉ mục phình lại. FR-49 thêm nhóm Rule mới cũng vậy.
- Đề xuất: đo mốc 30% trên đầu ra mặc định của `uxui context` (đã có ngân sách 8 KB ở FR-27), hoặc tách toàn văn ra file riêng.

### R-04 — FR-46 mốc 60% đúng với 12 tổ hợp cũ, nhưng xung đột với mode mới trong chính FR-46

- Đã chạy:
  - Hiện tại: 359 khai báo ở `:root` + 4.308 khai báo trong 12 tổ hợp = 4.667 khai báo, 288.109 byte (khoảng 62 byte mỗi khai báo).
  - Nếu chỉ phát token có giá trị đã resolve khác `:root`: 359 + 921 = 1.280 khai báo, khoảng 79 KB, giảm khoảng 72%. Như vậy mốc 60% khả thi với 12 tổ hợp.
- FR-46 đồng thời thêm theme `system` và theme tương phản cao:
  - Ước tính: 2 brand × 3 density × (dark lặp lại trong `@media (prefers-color-scheme)` + high-contrast) thêm khoảng 1.500 khai báo, tổng khoảng 2.800 khai báo (≈174 KB).
  - Mức giảm khi đó chỉ khoảng 40%.
  - Đây là ước tính theo số khai báo trung bình, chưa dựng thật.
- Đề xuất:
  - Ghi rõ mốc đo trên đúng 12 tổ hợp alpha.1; mode mới đo riêng.
  - Hoặc dùng `light-dark()` cho theme `system` để không phải lặp khối dark.
- Ghi chú đúng: hệ quả «giá trị tính toán ở cả 12 tổ hợp không đổi» là cách kiểm đúng và cần giữ.

### R-05 — FR-46 «Hai consumer mẫu không còn giá trị breakpoint viết tay» có thể không khả thi

- Custom property không dùng được trong điều kiện `@media`.
- `@custom-media` cần bước build (PostCSS). Tôi chưa kiểm trình duyệt nào đã hỗ trợ sẵn tại 12/2026.
- Hai consumer mẫu là HTML/CSS tĩnh, không có bước build.
- Đề xuất: chọn một trong ba hướng:
  - Framework sinh sẵn file CSS theo breakpoint.
  - Cho phép giá trị breakpoint trùng với token, kiểm bằng lint (FR-23 đã có «giá trị thô trong media query được kiểm»).
  - Chuyển sang container query với đơn vị cố định khai trong token.

### R-06 — FR-47 «tên theo một quy ước» mâu thuẫn với NFR-5

- NFR-5 không cho đổi nghĩa tên token công khai.
- Đổi tên các token như `focus-inner`, `ghost-bg`, `gray444` là thay đổi phá vỡ.
- Đề xuất thêm hệ quả: tên cũ giữ làm alias có `$deprecated` ít nhất một bản; có migration và dòng changelog.
- Thêm nữa, «cảnh báo token không được tham chiếu» cần định nghĩa phạm vi. Token công khai cho Consumer repo (ví dụ `semantic.layer.*`) không có tham chiếu nội bộ là chuyện bình thường. Đề xuất đánh dấu `$extensions` public/internal, và chỉ cảnh báo token internal.

### R-07 — FR-48 «kiểm contrast trên giá trị sRGB» của màu OKLCH chưa chặt

- Giá trị `hex` dự phòng do người viết tự nhập, có thể khác kết quả gamut-mapping mà trình duyệt thực sự hiển thị.
- Đề xuất:
  - Kiểm contrast trên cả `hex` và giá trị OKLCH đã chuyển sang sRGB bằng thuật toán gamut-map của CSS Color 4.
  - Fail khi hai kết quả lệch nhau qua ngưỡng.
  - Hoặc yêu cầu OKLCH nằm trong gamut sRGB.
- «File resolver qua được kiểm theo schema của đặc tả»: chưa kiểm Resolver Module 2025.10 có công bố JSON Schema hay không. Nếu không có, hệ quả này cần đổi thành test theo các ví dụ trong đặc tả.

### R-08 — FR-42 đúng chuẩn, nhưng nhánh «mọi cặp kề nhau ≥ 3:1» gần như không đạt được

- Đánh giá theo phép tính: muốn 4 màu kề nhau đôi một ≥ 3:1 và mỗi màu ≥ 3:1 với nền thì cần dải luminance rất rộng, không còn chỗ cho màu thứ tư.
  - Ví dụ: hiện tại cặp tốt nhất chỉ 1.33 (two/three, light).
  - Trên thực tế nhánh «token tách đoạn đạt 3:1 với cả hai» là đường duy nhất. Hệ quả nên nói thẳng điều này.
- Thiếu hệ quả kiểm bảng màu dưới mô phỏng CVD (deuteranopia, protanopia, tritanopia), và Rule bắt buộc dấu hiệu ngoài màu (nhãn trực tiếp, marker, pattern). Đây là phần của CT-U1.

### R-09 — FR-44 có thể đạt bằng cách gắn nhãn hình thức

- Gắn mã tiêu chí vào A11Y-010 là đủ để «có ít nhất một Rule ánh xạ».
- Đề xuất: mỗi tiêu chí ánh xạ phải xuất hiện trong văn bản `requirement` hoặc `verify` của Rule đó; verify gói kiểm điều này.

### R-10 — §1 Tầm nhìn: «ánh xạ WCAG chính xác» nói quá

- Đúng: danh sách 55 tiêu chí trong `testing/wcag-criteria.json` đúng mức.
- Nhưng ánh xạ Rule → tiêu chí còn thiếu 15 tiêu chí (CT-05).
- Đề xuất đổi câu thành «danh sách tiêu chí WCAG 2.2 A/AA chính xác».

### R-11 — FR-26 không có test chặn prefix rỗng

- `MBN-` ở `uxui_cli/context.py:30`, `:31`, `:41` không khớp Rule nào.
- Đề xuất thêm hệ quả: mọi prefix trong bảng Task hint phải khớp ít nhất một Rule trong `rule-index.json`.

### R-12 — Kiểm lại các con số trong PRD và addendum: khớp audit

- Addendum §1: 127 Rule (77/49/1); `method` 69 manual, 58 mixed, 0 automated; 1.092 phép kiểm contrast, thấp nhất 3,62; `tokens.css` 4.308 khai báo, 921 khác `:root`, 288 KB; `rule-index.json` 135 KB. Tất cả khớp số đã chạy.
- Tên chuẩn đúng:
  - FR-44: WCAG 2.2 A/AA, 55 tiêu chí.
  - FR-46: mức 7:1 cho chữ thường là ngưỡng của 1.4.6 (AAA). Đúng, nhưng nên ghi tên tiêu chí 1.4.6 và nêu `prefers-contrast: more`.
  - FR-48: DTCG 2025.10.

## 3. FR-51 Token bridge: lỗ hổng contrast và kiểm chứng

Hệ quả hiện tại chỉ nói «class và biến dùng token đã ánh xạ không bị báo». Kết quả là bảng màu của Consumer repo đi vòng qua toàn bộ bộ kiểm contrast của Framework (`tools/verify.py`, `tokens/contrast-pairs.json`, `coverage-contract.json` `requiredPairs`). Chữ PASS khi đó không nói gì về contrast, trái với tinh thần FR-12 và FR-37.

### B-01 — Bridge phải kích hoạt kiểm contrast trên token của Consumer repo

- Với mỗi vai trò đã ánh xạ, theo từng theme (`:root` và `.dark`) và từng App scope:
  - Phân giải giá trị tĩnh từ CSS của repo.
  - Đổi kênh HSL `210 40% 98%` sang sRGB.
  - Chạy đúng các cặp `requiredPairs` của Framework.
- Không phân giải tĩnh được (chuỗi `var()` qua nhiều file, `color-mix()`, `calc()`) → `NOT_RUN`/`PARTIAL` cho cặp đó, không phải PASS.

### B-02 — Phân giải theo App scope là bắt buộc

- Khảo sát Chuẩn đích cho thấy: `--primary: var(--primary-700)` (`packages/pkg-ui/src/styles/index.css`), mỗi app ghi đè `--primary` trong `src/index.css` riêng (`app-06/src/index.css`, `app-02/src/index.css`), dark bằng class `.dark`.
- Contrast phải tính trên tổ hợp App scope × theme (9 app × 2 theme = 18 tổ hợp), theo thứ tự cascade của các file import. Kiểm một lần ở `pkg-ui` là không đủ.

### B-03 — Vai trò của shadcn không khớp 1:1 với vai trò của Framework

- Đã tính trên giá trị mặc định shadcn bản HSL (CHƯA đọc giá trị thật của Chuẩn đích):
  - `--border`/`--input` (214.3 31.8% 91.4%) trên nền trắng = 1.23.
    - Nếu repo dùng `--input` làm viền control thì không đạt 1.4.11 (3:1).
    - Framework tách `border.control` (3:1) và `border.divider` (trang trí). Bridge phải bắt khai rõ token nào là viền control.
  - `--destructive-foreground` (trắng) trên `--destructive` (0 84.2% 60.2%) = 3.76 < 4.5.
  - `--muted-foreground` trên nền trắng = 4.75: đạt, nhưng sát ngưỡng.
  - `--chart-1..5` mặc định:
    - Cặp kề nhau: 1/2 = 1.07, 4/5 = 1.22, 1/5 = 1.52, 2/4 = 1.98, 1/4 = 1.86, 2/5 = 1.63; chỉ 1/3, 3/4, 3/5 đạt 3:1; 2/3 = 2.99.
    - Với nền trắng: chart-4 = 1.67, chart-5 = 2.04.
    - Cùng loại lỗi với CT-01. Chuẩn đích có `--chart-1..8`, chưa kiểm giá trị thật.

### B-04 — Opacity modifier của Tailwind làm giảm contrast mà không ai kiểm

- Ví dụ: `text-muted-foreground/70`, `border-input/50`, `bg-primary/90`, đi qua `hsl(var(--x) / <alpha-value>)` (`apps/app-01/tailwind.config.ts`).
- FR-47 chỉ trộn alpha cho token của Framework.
- Đề xuất: adapter JSX/TSX (FR-22) báo hoặc tính contrast sau khi trộn alpha cho class chữ, viền và nền gắn với vai trò đã bridge.

### B-05 — File bridge do Consumer repo tự viết, nên dễ dùng để tắt lỗi

- Ánh xạ sai vai trò (ví dụ gán `text.muted` cho một token trang trí) sẽ làm biến mất cả issue lẫn cặp contrast cần kiểm.
- Đề xuất:
  - Envelope nêu digest của bridge và danh sách vai trò bắt buộc chưa ánh xạ (không chỉ ở `doctor`).
  - Vai trò bắt buộc chưa ánh xạ → `PARTIAL` ở `--release`.
  - Thay đổi file bridge được đếm vào chỉ số đối trọng SM-C1.

### B-06 — Baseline (FR-52) không được nuốt lỗi contrast của bảng màu

- Một lỗi contrast của token là lỗi hệ thống, không phải lỗi theo từng dòng mã.
- Đề xuất: issue contrast của bridge không được ghi vào Baseline. Nếu chấp nhận rủi ro thì phải đi qua ngoại lệ có hạn (FR-25).

### B-07 — Density theo `pointer: coarse` (TR-07) cần nối với Rule hit-target

- Framework đang kiểm `semantic.size.hit-target` ≥ 24px trong từng mode (`tools/verify.py:51`).
- Bridge cần khai token kích thước control tương ứng để giữ check này. Nếu không khai được → `NOT_RUN`.

## 4. Nội dung đề xuất bị PRD làm rơi hoặc làm mỏng

1. **AI UX (CT-U5):** streaming kèm citation xác minh được, xác nhận human-in-the-loop theo mức rủi ro, hiển thị nguồn RAG. Không FR nào nhắc. Hiện chỉ có AIU-001…005 và AIP-*.
2. **Xuất Figma Variables (CT-U4):** FR-23 chỉ có Tailwind v3/v4 và TypeScript.
3. **Kiểm CVD cho bảng màu chart (CT-U1):** FR-42 chỉ có contrast.
4. **Web platform 2026 (CT-U2):** FR-49 gộp chung thành «nền tảng web hiện đại». Không có hệ quả cho `popover`, anchor positioning, container query, view transition, `light-dark()`, và không nhắc `prefers-contrast` trong FR-46.
5. **i18n (CT-U3):** thiếu logical properties, `dir`/bidi, Intl (plural, list, relative time), IME, text expansion.
6. **Pháp lý (CT-17):** FR-49 có «mục phạm vi pháp lý» nhưng không nêu EAA (mốc 28/06/2025 lấy từ hiểu biết sẵn có, chưa tra lại), EN 301 549, Section 508.
7. **Kiểm link định kỳ (CT-18):** bị rơi. Nên đưa vào FR-38 (CI) với User-Agent hợp lệ và danh sách domain chặn bot (w3.org trả 403).
8. **Cặp contrast disabled «informational» (CT-21):** bị rơi. Hiện disabled đạt 6.10/8.33, gần giống trạng thái enabled.
9. **`$description` của token (CT-04):** 80/359 token có mô tả chỉ là tên đường dẫn. FR-45 chỉ nói về Rule.
10. **Hệ quả kiểm được cho CT-19:** chỉ nằm ở addendum §4. Nên thêm một dòng vào FR-50 (nhãn đúng `lang`, ký tự trang trí `aria-hidden`).

## 5. Đề xuất sửa PRD (gọn)

- FR-45: giới hạn hệ quả «10%» cho trường văn bản tự do; tách đếm Check theo nơi chạy (CI Framework / verify Consumer); mỗi Check cần một case âm; quyết license của axe-core.
- FR-46: mốc 60% đo trên 12 tổ hợp alpha.1; thêm `prefers-contrast: more` (1.4.6) và `light-dark()`; đổi hệ quả breakpoint theo R-05.
- FR-47: alias `$deprecated` khi đổi tên (NFR-5); token public/internal; thêm cặp disabled.
- FR-48: kiểm contrast trên cả `hex` và giá trị đã gamut-map; xác minh Resolver có JSON Schema trước khi viết hệ quả.
- FR-51: thêm B-01…B-07 làm hệ quả kiểm được, hoặc tách thành FR mới «Contrast cho token đã bridge» (R2).
- FR-42: nêu thẳng nhánh separator; thêm kiểm CVD.
- FR-49: tách thành các FR con có hệ quả riêng cho web platform, i18n, pháp lý, AI UX.
- §1: sửa câu «ánh xạ WCAG chính xác».
