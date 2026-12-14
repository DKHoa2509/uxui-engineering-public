# Audit nội dung rulebook, design token và consumer mẫu

- Ngày: 2026-12-11
- Commit: `a1e18fb` (nhánh `main`; package `4.0.0-alpha.1`)
- Chế độ: chỉ đọc; không sửa file nào khác trong repo.

## Phạm vi đã soi

- Nội dung chuẩn: `RULEBOOK.md`, `DESIGN.md`, `core/*.md`, `patterns/*.md`, `profiles/*`, `governance/*` (`rule-metadata.json`, `rule-baseline.json`, `audit-register.md`…), `rule-index.json`, `testing/*` (`wcag-criteria.json`, `accessibility-checklist.md`…), `references/SOURCES.md`.
- Token: `tokens/primitive.json`, `tokens/semantic.json`, `tokens/component.json`, `tokens/themes/dark.json`, `tokens/brands/emerald.json`, `tokens/density/*.json`, `tokens/modes.json`, `tokens/contrast-pairs.json`, `tokens/tokens.css`, `tokens/runtime.css`, `tokens/tokens.bundle.json`, `tools/build_tokens.py`, phần contrast trong `tools/verify.py`.
- Consumer mẫu: `consumers/enterprise/src/*`, `consumers/marketing/src/*`.
- Liên quan tới khả năng dùng cho agent: `uxui_cli/context.py`, `tools/lint_consumer.py`, `tools/browser_smoke.py`.

## Cách kiểm

- Đọc file thật. Đếm bằng script Python (`.venv/bin/python`) trên `rule-index.json`, `governance/rule-metadata.json` và `tokens/tokens.bundle.json`.
- Tự tính lại contrast theo công thức WCAG 2.x (luminance sRGB, ngưỡng 0.04045, hệ số 0.2126/0.7152/0.0722) cho cả 12 mode (2 brand × 2 theme × 3 density). Tính cả 91 cặp có sẵn lẫn các cặp ngoài danh sách.
- Chạy thử `uxui_cli.context.query_rules` với nhiều task khác nhau.
- Kiểm link bằng WebFetch và `curl` (User-Agent chung). Các trang w3.org trả 403 cho bot nên ghi «chưa kiểm».
- Script tạm nằm ngoài repo, trong thư mục `mktemp -d`.

## Phát hiện

### CT-01 — Bảng màu chart không phân biệt được nếu chỉ nhìn màu

- Mức: cao
- Vị trí: `tokens/semantic.json:184` (`semantic.color.chart.one..four`); `tokens/contrast-pairs.json`; rule DSH-002.
- Lỗi:
  - Bốn màu chart có độ sáng gần như bằng nhau, nên đổi sang thang xám thì không phân biệt được.
  - `contrast-pairs.json` chỉ kiểm từng màu chart với nền, không kiểm các màu chart với nhau.
  - Hậu quả: biểu đồ cột chồng hoặc biểu đồ tròn vi phạm 1.4.11, hoặc buộc phải dựa vào màu, trái với DSH-002.
- Bằng chứng (đã tính, thứ tự default light / default dark / emerald light / emerald dark):
  - one/two: 1.22 / 1.18 / 1.22 / 1.18
  - two/three: 1.33 / 1.11 / 1.33 / 1.11
  - three/four: 1.05 / 1.05 / 1.05 / 1.05
  - one/three: 1.09 / 1.07 / 1.09 / 1.07
  - one/four: 1.04 / 1.02 / 1.04 / 1.02
  - two/four: 1.27 / 1.16 / 1.27 / 1.16
  - Hex ở light: `#1d4ed8`, `#047857`, `#9a3412`, `#7e22ce`. Hex ở dark: `#93c5fd`, `#6ee7b7`, `#fdba74`, `#d8b4fe`.
  - Mỗi màu chart so với `bg.surface` thì đạt (5.48–11.64).
- Cách sửa:
  - Thêm token tách đoạn (`chart.separator`, khe trống 2px).
  - Đặt độ sáng các màu chart theo bậc so le.
  - Thêm cặp kiểm adjacency vào `contrast-pairs.json`.
  - Viết rule cho pattern/marker.
- Công sức: M

### CT-02 — Hệ token không có cách nào làm link khác chữ thường bằng contrast

- Mức: cao
- Vị trí: `semantic.color.text.link` (`tokens/semantic.json:340`), so với `semantic.color.text.primary`; rule CMP-003; `consumers/marketing/src/app.css:19`, `consumers/marketing/src/app.css:36`.
- Lỗi:
  - `text.link` so với `text.primary` dưới 3:1 ở mọi mode, nên link không gạch chân không đạt mức kỹ thuật G183.
  - CMP-003 cho phép "dấu hiệu khác đáp ứng 1.4.1", nhưng token hiện tại không cho dấu hiệu nào như vậy.
  - Marketing dùng `text.link` làm màu nhấn cho phần chữ không phải link (`.kicker`, `.number`), nên càng lẫn giữa link và chữ.
- Bằng chứng: đã tính 2.65 (default light), 1.73 (default dark), 2.31 (emerald light), 1.46 (emerald dark).
- Cách sửa:
  - Ghi rõ trong CMP-003 rằng link trong đoạn văn phải gạch chân.
  - Thêm token `text.accent` riêng.
  - Thêm cặp link/primary vào danh sách cặp "informational".
- Công sức: S

### CT-03 — Chỉ khoảng 4% số rule thật sự được máy kiểm

- Mức: cao
- Vị trí: `governance/rule-metadata.json` (trường `method`); `tools/lint_consumer.py:71`, `tools/lint_consumer.py:162`; `tools/verify.py:39-53`; `tools/browser_smoke.py`.
- Lỗi:
  - Không rule nào có `method` automated.
  - Code thực sự kiểm: FND-001 (lint giá trị thô), A11Y-001 (cặp token), A11Y-005 (chỉ alt, ID trùng, anchor), và mức sàn hit-target 24px. Tức khoảng 4–5 rule, tương đương 3–4%.
  - `lint_consumer.py:162` gán mọi lỗi HTML (inline CSS, tài nguyên bên ngoài, inline script…) vào A11Y-005, kể cả lỗi không liên quan đến semantics.
  - `browser_smoke.py` có kiểm reflow, dialog, form, focus và forced-colors, nhưng không map sang rule ID và không chạy axe-core.
- Bằng chứng: đã chạy script trên 127 rule: 69 manual, 58 mixed, 0 automated. Đã grep rule ID trong `tools/` và `uxui_cli/`.
- Cách sửa:
  - Thêm `method: automated|partial` kèm tên check cụ thể trong metadata.
  - Chạy axe-core trong `browser_smoke.py`.
  - Gắn rule ID vào từng check B-*.
- Công sức: M

### CT-04 — Metadata rule đang dùng văn mẫu lặp lại

- Mức: cao
- Vị trí: `governance/rule-metadata.json` (các trường `evidence`, `passWhen`); `rule-index.json`; `$description` trong `tokens/*.json`; `tools/build_tokens.py:31` (bắt buộc có description).
- Lỗi:
  - Trường `evidence` giống hệt nhau ở mọi rule.
  - Phần lớn `passWhen` chỉ là bản sao dòng Verify, cộng thêm hậu tố cố định.
  - Nhiều `$description` của token chỉ là tên đường dẫn viết lại.
  - Hậu quả: tiêu chí đạt không đo được, và `rule-index.json` phình to, tốn token khi agent nạp.
- Bằng chứng (đã chạy):
  - `evidence` giống hệt ở 127/127 rule: "Test record theo scope/version; observed vs expected, steps, reviewer; code/browser artifact nếu automatable."
  - 119/127 `passWhen` kết thúc bằng "; không có yêu cầu áp dụng bị bỏ qua; N/A phải có lý do, FAIL phải có owner/fix."
  - 80/359 `$description` trùng tên đường dẫn (ví dụ `"semantic color focus-inner"`).
  - `rule-index.json` nặng 134.912 byte; ước khoảng 35–40k token cho agent (ước tính, chưa đếm bằng tokenizer).
- Cách sửa:
  - Viết `passWhen` thành điều kiện đo được cho từng rule.
  - Đưa `evidence` chung ra một default ở cấp file.
  - Bỏ yêu cầu `$description`, hoặc bắt nội dung phải có nghĩa.
- Công sức: M

### CT-05 — 15/55 tiêu chí WCAG 2.2 A/AA không gắn với rule nào

- Mức: cao
- Vị trí: `governance/rule-metadata.json` (trường `wcag`); `testing/wcag-criteria.json`.
- Lỗi:
  - 15 tiêu chí chưa map: 1.3.2, 1.3.3, 1.3.5, 1.4.5, 2.4.2, 2.4.4, 2.4.5, 2.5.4, 3.1.1, 3.1.2, 3.2.1, 3.2.2, 3.2.3, 3.2.4, 3.2.6.
  - Chỉ 12/127 rule có trường `wcag`.
  - Bản thân `testing/wcag-criteria.json` đúng: đủ 31 A + 24 AA, đúng mức, không có tiêu chí thừa (4.1.1 đã bỏ đúng theo 2.2).
- Bằng chứng: đã chạy script so sánh với danh sách chuẩn WCAG 2.2 A/AA.
- Cách sửa:
  - Map các tiêu chí còn thiếu vào A11Y-005/007/010, CNT-003, NAV-*.
  - Cho verify fail khi còn tiêu chí chưa map.
- Công sức: S

### CT-06 — Consumer marketing vi phạm 1.3.5 (Identify Input Purpose)

- Mức: cao
- Vị trí: `consumers/marketing/src/index.html:52`.
- Lỗi: trường tên người dùng đặt `autocomplete="off"`, chặn trình duyệt tự điền tên.
- Bằng chứng: đã đọc file. Trường `id="name"` có nhãn "Tên hiển thị (bắt buộc)".
- Cách sửa:
  - Đổi thành `autocomplete="name"` (hoặc `nickname`).
  - Thêm lint cho input thu thập thông tin cá nhân mà thiếu autocomplete.
- Công sức: S

### CT-07 — `tokens.css` phình 4,7 lần

- Mức: trung bình
- Vị trí: `tools/build_tokens.py:127-136`; `tokens/tokens.css` (4.696 dòng).
- Lỗi:
  - Mỗi selector tuple khai báo lại đủ 359 token.
  - Block `default/light/comfortable` trùng hoàn toàn với `:root`.
  - Số selector tăng theo tích brand × theme × density: thêm 1 brand là thêm 6 block.
- Bằng chứng (đã chạy):
  - 12 × 359 = 4.308 khai báo, nhưng chỉ 921 giá trị thật sự khác `:root`.
  - Số giá trị khác `:root` theo mode: default dark 116/133/126; default light 0/17/10; emerald dark 127/144/137; emerald light 28/45/38 (thứ tự comfortable/compact/touch).
  - `tokens.css` nặng 288.109 byte raw, 8.609 byte gzip.
- Cách sửa:
  - Mỗi tuple chỉ phát ra token đã resolve mà giá trị khác `:root` (kèm các alias bị ảnh hưởng).
  - Bỏ block mặc định trùng lặp.
- Công sức: M

### CT-08 — Chưa dùng DTCG 2025.10 đúng mức

- Mức: trung bình
- Vị trí: `tools/build_tokens.py:39` (chỉ nhận `srgb`); `tools/build_tokens.py:140` (bundle tự chế); `tokens/*.json`.
- Lỗi:
  - Chỉ chấp nhận màu `srgb`.
  - Không có token composite `typography`, `border`, `transition`, `strokeStyle`; không dùng `$extends`.
  - Mode được ghép bằng cơ chế riêng (`"format":"local-resolved-bundle-not-dtcg-resolver-module"`), không theo Resolver Module.
- Bằng chứng (đã kiểm web):
  - Color Module có 14 colorSpace, gồm `oklch` và `display-p3`; `hex` là trường fallback tuỳ chọn (`https://www.designtokens.org/TR/2025.10/color/`).
  - Format Module có `$extends`, `$ref`, `$deprecated` và các kiểu composite; dimension chỉ cho `px`/`rem` (`https://www.designtokens.org/TR/2025.10/format/`).
  - Trang Format tự ghi hai trạng thái lệch nhau: "Final Community Group Report" ở đầu trang và "Candidate Recommendation" ở mục Status.
  - Resolver Module 2025.10 đã có: `https://www.designtokens.org/TR/2025.10/resolver/` trả HTTP 200.
- Cách sửa:
  - Phát thêm `resolver.json` với brand/theme/density làm modifier.
  - Thêm token composite typography.
  - Cho phép `oklch` kèm `hex` làm fallback, và tính contrast trên giá trị đã chuyển về sRGB.
- Công sức: L

### CT-09 — Thiếu hỗ trợ tuỳ chọn người dùng ở mức token

- Mức: trung bình
- Vị trí: `tools/build_tokens.py:138-139`; `tokens/runtime.css`; `tokens/modes.json`; rule FND-007; `consumers/enterprise/src/index.html:2`, `consumers/marketing/src/index.html:2`.
- Lỗi:
  - Có `forced-colors` và `prefers-reduced-motion`, nhưng không có `prefers-contrast`, `prefers-color-scheme` hay `light-dark()`.
  - Theme chỉ đổi được qua `data-theme`; cả 2 consumer cố định `light` và không đọc tuỳ chọn của hệ điều hành, trái với FND-007 ("giữ tùy chọn người dùng").
  - Không có mode tăng contrast.
- Bằng chứng: đã grep: 0 lần xuất hiện `prefers-contrast`, `prefers-color-scheme`, `light-dark` trong token, runtime, consumer và nội dung rule.
- Cách sửa:
  - Thêm theme `high-contrast` (mức 7:1) và ánh xạ `prefers-contrast: more`.
  - Thêm chế độ theme `system`.
  - Cập nhật consumer mẫu.
- Công sức: M

### CT-10 — Breakpoint token không dùng được

- Mức: trung bình
- Vị trí: `primitive.breakpoint.640/768/1024/1280/1440`; `consumers/enterprise/src/app.css:68`; `consumers/marketing/src/app.css:44`; `tools/lint_consumer.py`.
- Lỗi:
  - Không có token breakpoint nào được tham chiếu, vì custom property không dùng được trong `@media`.
  - Cả hai consumer phải viết tay `47.99rem`, và linter vẫn cho qua.
- Bằng chứng: đã chạy script tìm token mồ côi và đã đọc CSS của consumer.
- Cách sửa:
  - Sinh `@custom-media` hoặc snippet media/container query.
  - Lint cả giá trị trong media query.
- Công sức: S

### CT-11 — Token mồ côi và tên đặt lệch nhau

- Mức: trung bình
- Vị trí: `tokens/primitive.json` (ví dụ `primitive.json:466` `gray444`, `primitive.json:1000` `layer`); `tokens/semantic.json:206-219` (focus); `tokens/component.json:128` (`ghost-bg`); `tools/build_tokens.py:139` (`runtime.css` gọi thẳng semantic).
- Lỗi và bằng chứng (đã chạy script):
  - 23 primitive không được base hay overlay nào tham chiếu: `breakpoint.640`, `breakpoint.768`, `breakpoint.1024`, `breakpoint.1280`, `breakpoint.1440`, `color.black`, `color.brand.400`, `color.brand.500`, `color.brand.950`, `color.danger.200`, `color.danger.500`, `color.gray444`, `color.info.200`, `color.success.200`, `color.warning.200`, `font.line-height.relaxed`, `size.24`, `size.40`, `space.0`, `space.4`, `space.32`, `space.64`, `space.96` (tất cả thuộc `primitive.`).
  - 45 token semantic/component không được ai dùng, kể cả consumer và `runtime.css`. Chỉ 117/207 token semantic+component có người dùng.
    - semantic: `color.bg.active`, `color.bg.elevated`, `color.bg.hover`, `color.bg.inverse`, `color.chart.one..four`, `color.text.inverse`, `font.family.display`, `font.line-height.tight`, `layer.content/dropdown/fab/modal/sticky/toast/tooltip`, `motion.base`, `motion.ease-in-out`, `motion.instant`, `motion.slow`, `radius.pill`, `shadow.md`, `size.chart-min`, `size.control-large`, `size.control-small`, `size.hero-mobile-max`, `size.sidebar`, `space.hero-gap`, `space.large-gap`, `space.touch-gap`.
    - component: `badge.info.bg/border/fg`, `button.ghost-active/bg/fg/hover`, `focus.inner`, `focus.outer`, `focus.ring`, `input.helper`, `table.selected-bg`, `table.selected-fg`.
    - Lưu ý: một số token semantic trong nhóm này được tham chiếu trong `contrast-pairs.json`, nhưng không có UI nào dùng.
  - `component.focus.*` không được dùng vì `runtime.css` gọi thẳng `semantic.color.focus-outer/inner`.
  - Tên lệch:
    - `semantic.color.focus.ring` nằm cạnh `semantic.color.focus-inner`.
    - `component.button.ghost-bg` nằm cạnh `component.button.primary.bg`.
    - `primitive.color.gray444`.
    - `primitive.color.danger.dark-default` (đưa theme vào tên primitive).
  - 27 primitive đặt tên theo mục đích, ví dụ `primitive.space.badge-padding-x`, `primitive.size.hero-desktop-max`, `primitive.size.workspace-max`.
  - `semantic.layer.*` chỉ chép 1:1 `primitive.layer.*` (7 token).
- Cách sửa:
  - Chuẩn hoá theo dạng `{category}.{role}.{variant}.{state}`.
  - Cho `runtime.css` đi qua lớp component.
  - Thêm check "token không được dùng" (mức cảnh báo).
- Công sức: M

### CT-12 — Bộ lọc rule theo task của agent cho kết quả sai

- Mức: trung bình
- Vị trí: `uxui_cli/context.py:21-42` (`TASK_RULE_HINTS`); `uxui_cli/context.py:156-176` (`query_rules`).
- Lỗi:
  - So khớp bằng chuỗi con (`k in task_norm`, `w in hay`), nên task bị lẫn hint không liên quan.
  - Prefix `MBN-` ở dòng 30, 31, 41 không khớp rule nào, vì rule thật là `MED-001`/`MED-002`. Task "banner" vẫn ra MED chỉ nhờ khớp tên file `media-banner.md`.
- Bằng chứng (đã chạy `query_rules`):
  - `performance`: 13 rule thuộc A11Y, CMP, FRM, LND, PERF, RSP, SEC. FRM lọt vào vì "perFORMance".
  - `email template`: 13 rule thuộc AGR, AIP, AIU, SEC. AI lọt vào vì "emAIl"; thiếu FRM/CNT.
- Cách sửa:
  - Khớp theo từ nguyên (token boundary).
  - Đổi `MBN-` thành `MED-`.
  - Viết test cho bảng hint.
- Công sức: S

### CT-13 — Nhiều chỗ còn ghi phiên bản cũ

- Mức: trung bình
- Vị trí: `RULEBOOK.md:1`; `tokens/README.md:1`; `governance/audit-register.md:1`; `consumers/enterprise/src/index.html:375`; `consumers/marketing/src/index.html:59`.
- Lỗi:
  - `RULEBOOK.md` ghi "v3.0.0-rc.1"; `tokens/README.md` ghi "v3 RC"; `audit-register.md` ghi v3.
  - Footer của hai consumer ghi "Rulebook 3.0 RC".
  - Trong khi `rule-index.json` và `tokens.bundle.json` đều là `4.0.0-alpha.1` (`tools/common.py:6`).
- Bằng chứng: đã grep.
- Cách sửa:
  - Lấy version từ `common.VERSION`.
  - Cho verify fail khi chuỗi version lệch.
- Công sức: S

### CT-14 — Rule trùng nội dung, khó biết rule nào là chuẩn

- Mức: trung bình
- Vị trí: A11Y-007 và FRM-001; INT-004 và FDB-003; A11Y-006 và CMP-005.
- Lỗi:
  - A11Y-007 và FRM-001 trùng về label, error summary và lỗi không chỉ bằng màu.
  - INT-004 và FDB-003 trùng về skeleton và chống flicker.
  - A11Y-006 và CMP-005 trùng về overlay và tooltip.
- Bằng chứng: đã đọc nội dung rule. Đánh giá trùng là nhận định biên tập.
- Cách sửa: giữ một rule chuẩn; rule còn lại chỉ tham chiếu (`seeAlso`).
- Công sức: S

### CT-15 — `focus.ring` trùng màu `action.primary.bg`

- Mức: trung bình
- Vị trí: `tokens/semantic.json:207` (`semantic.color.focus.ring`); `component.focus.ring`; `tools/build_tokens.py:139` (`runtime.css`, `:focus-visible`).
- Lỗi:
  - Hiện vẫn an toàn vì `runtime.css` dùng vòng focus kép outer/inner.
  - Ai dùng `component.focus.ring` đơn lẻ cho nút primary sẽ có vòng focus không nhìn thấy.
  - `runtime.css` đặt `box-shadow` trên `:focus-visible`, nên ghi đè shadow sẵn có của phần tử khi focus.
- Bằng chứng (đã tính, thứ tự default light / default dark / emerald light / emerald dark):
  - focus.ring trên action.primary.bg: 1.00 ở mọi mode.
  - focus.ring trên action.danger.bg: 1.25 / 3.49 / 1.18 / 4.12.
  - focus-outer trên action.primary.bg: 3.90 / 1.80 / 3.67 / 1.52.
  - focus-inner trên action.primary.bg: 5.17 / 11.17 / 5.48 / 13.21.
  - focus-outer trên bg.page: 19.27–20.13.
- Cách sửa:
  - Bỏ hoặc deprecate `focus.ring`.
  - Thêm cặp kiểm focus-inner/outer với các nền action.
- Công sức: S

### CT-16 — Line-height của tiêu đề có thể làm dấu tiếng Việt bị cắt

- Mức: trung bình
- Vị trí: `semantic.font.line-height.heading` = 1.25 và `semantic.font.line-height.tight` = 1.2 (`tokens/semantic.json:441`, `tokens/semantic.json:446`); `consumers/enterprise/src/app.css:6`, `consumers/enterprise/src/app.css:59`; rule FND-004.
- Lỗi:
  - Dấu chồng (Ệ, Ẫ, Ặ) dễ đè lên dòng trên khi chữ xuống dòng, hoặc bị cắt khi có `overflow:hidden`.
  - Enterprise dùng line-height heading cho số liệu `.metrics strong`, đồng thời đặt `overflow-wrap:anywhere`.
- Bằng chứng: heuristic, chưa kiểm bằng ảnh chụp render.
- Cách sửa:
  - Thêm test render tiếng Việt nhiều dòng ở 200%.
  - Tiêu đề tiếng Việt dùng line-height ≥1.3.
  - Bổ sung FND-004.
- Công sức: S

### CT-17 — Thiếu bối cảnh pháp lý về accessibility

- Mức: trung bình
- Vị trí: `core/accessibility.md`; `references/SOURCES.md`.
- Lỗi: không nhắc European Accessibility Act (áp dụng từ 28/06/2025), EN 301 549 hay Section 508. Sản phẩm bán vào EU cần biết những chuẩn này.
- Bằng chứng:
  - Đã grep: 0 lần xuất hiện "EAA", "European Accessibility Act", "EN 301 549", "Section 508".
  - Mốc 28/06/2025 lấy từ hiểu biết sẵn có, chưa tra lại nguồn trong lần audit này.
- Cách sửa: thêm một mục "phạm vi pháp lý" trong `core/accessibility.md` kèm nguồn chính thức.
- Công sức: S

### CT-18 — Nguồn dẫn mỏng, nhiều chủ đề không có nguồn chính

- Mức: trung bình
- Vị trí: `references/SOURCES.md:5-23`.
- Lỗi:
  - Chỉ khoảng 8 nguồn chính.
  - Không có nguồn cho AI UX, auth/passkey, data viz, i18n; Core Web Vitals INP chỉ dẫn trang vitals chung.
  - Mô tả trạng thái DTCG trong repo cần ghi chú về việc trang nguồn tự ghi hai trạng thái lệch nhau (xem CT-08).
- Bằng chứng (đã kiểm):
  - Trả 200: `https://web.dev/articles/vitals`, `https://web.dev/articles/tbt`, `https://www.designsystems.one/`.
  - `https://developers.google.com/search/docs/fundamentals/ai-optimization-guide` trả 200. Nội dung đúng: Google Search không dùng llms.txt.
  - `https://www.designtokens.org/TR/2025.10/format/` sống, ngày 28/10/2025.
  - Trả 403 cho bot, chưa kiểm được:
    - `https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/`
    - `https://www.w3.org/WAI/ARIA/apg/patterns/combobox/`
    - `https://www.w3.org/WAI/ARIA/apg/patterns/grid/`
    - `https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast`
    - `https://www.w3.org/WAI/WCAG22/Understanding/resize-text.html`
  - Chưa kiểm: `https://www.w3.org/TR/WCAG22/`, Carbon, Primer, GOV.UK, Material, Apple HIG, Stylelint, ESLint.
- Cách sửa:
  - Thêm nguồn cho từng pattern.
  - Chạy kiểm link định kỳ có User-Agent hợp lệ.
- Công sức: S

### CT-19 — Lỗi nhỏ về accessibility và nội dung ở consumer enterprise

- Mức: thấp
- Vị trí: `consumers/enterprise/src/index.html:31`, `:42`, `:72`, `:20`, `:128`.
- Lỗi:
  - Nhãn "Theme"/"Density" bằng tiếng Anh trong trang `lang="vi"` (3.1.2).
  - Ký tự "●" trong badge bị screen reader đọc thành "black circle".
  - Eyebrow viết hoa sẵn trong mã nguồn ("OPERATIONS / REFERENCE WORKSPACE"), nên dùng `text-transform`.
  - Nút disabled có `aria-describedby`, nhưng nút disabled không focus được nên lời giải thích khó tới người dùng.
- Bằng chứng: đã đọc file. Cách screen reader đọc "●" là heuristic, chưa thử bằng AT.
- Cách sửa:
  - Bọc phần tiếng Anh bằng `lang="en"`, hoặc dịch sang tiếng Việt.
  - Đặt `aria-hidden` cho ký tự trang trí.
  - Dùng `text-transform` thay cho chữ viết hoa sẵn.
  - Hiện lý do disabled thành chữ nhìn thấy cạnh nút.
- Công sức: S

### CT-20 — Consumer dùng sai token để vượt lint

- Mức: thấp
- Vị trí: `consumers/enterprise/src/app.css:51`; `consumers/marketing/src/app.css:42`; `tools/lint_consumer.py`.
- Lỗi: `.skip`/`.sr-only` lấy `--ds-semantic-border-control-width` làm kích thước 1px. Linter đang buộc người dùng lạm dụng ý nghĩa token.
- Bằng chứng: đã đọc CSS.
- Cách sửa: allowlist các giá trị cấu trúc (1px, 0, 100%) trong lint.
- Công sức: S

### CT-21 — Không kiểm alpha/overlay và disabled trong contrast

- Mức: thấp
- Vị trí: `tools/verify.py:34-37`; `semantic.color.overlay.backdrop` (alpha 0.55); `semantic.color.action.disabled.*`; `semantic.color.input.disabled-*`.
- Lỗi:
  - Hàm `lum` từ chối mọi màu có alpha, nên mọi token có alpha bị loại khỏi kiểm contrast.
  - Disabled không có cặp kiểm nào, và contrast đang quá giống trạng thái enabled, có thể gây hiểu nhầm.
- Bằng chứng: đã tính disabled fg/bg = 6.10 (light) và 8.33 (dark), áp dụng cho cả action và input.
- Cách sửa:
  - Thêm bước compositing (alpha trên nền) trước khi tính contrast.
  - Thêm cặp disabled kiểu "informational" để vẫn phân biệt được với enabled.
- Công sức: S

### CT-22 — Mẫu consumer chưa đại diện đủ

- Mức: thấp
- Vị trí: `consumers/enterprise`, `consumers/marketing`; `governance/audit-register.md:70` (AUD-64).
- Lỗi:
  - Chỉ có HTML/CSS/JS thuần. Không có mẫu React/Tailwind v4/shadcn, trong khi agent sinh code chủ yếu cho các stack này.
  - Export Tailwind/TS chưa làm (AUD-64 ghi PARTIAL).
- Bằng chứng: đã liệt kê file consumer và đọc AUD-64.
- Cách sửa: thêm mẫu React + Tailwind v4 dùng `@theme` ánh xạ `--ds-*`, kèm một component Radix/shadcn có contract.
- Công sức: L

### CT-23 — Phần công thức và ngưỡng WCAG đúng

- Mức: không cần sửa
- Vị trí: `tools/verify.py:34-37`; `core/accessibility.md:7`, `:19`, `:25`; `core/performance.md:7`; `testing/wcag-criteria.json`.
- Nội dung xác nhận:
  - Luminance dùng ngưỡng 0.04045 và hệ số 0.2126/0.7152/0.0722, tức đúng công thức WCAG 2.x.
  - Ngưỡng chữ lớn 18,67/24 CSS px đúng.
  - Mức 24px của 2.5.8 đúng; 44px được ghi là mặc định nội bộ, không phải AA.
  - Ngưỡng 320/256 CSS px của 1.4.10 đúng.
  - INP ≤200ms, LCP ≤2.5s, CLS ≤0.1 (p75) đúng.
  - `testing/wcag-criteria.json` đúng 55 tiêu chí.
- Bằng chứng: đã tính 1.092 phép kiểm (91 cặp × 12 mode).
  - Không có cặp nào FAIL hay sát ngưỡng dưới 0.5.
  - Cặp chặt nhất: `status.danger.border` trên `status.danger.bg` ở dark = 3.62 (mức 3).
  - Tiếp theo: `border.control` trên `bg.active` ở light = 3.905 (mức 3); `status.danger.border` trên `status.danger.bg` ở light = 3.953 (mức 3); `action.primary.fg` trên `action.primary.bg` ở default light = 5.169 (mức 4.5); `status.danger.fg` trên `status.danger.bg` ở light = 5.296 (mức 4.5); `text.link` trên `bg.active` ở default light = 5.413 (mức 4.5).
  - Các cặp ngoài danh sách cũng đạt: `text.muted` trên `selection.bg` 6.19–7.03; `border.control` trên `input.readonly-bg` 4.39/5.78; `status.danger.fg` trên `bg.page` 6.19/16.48; `ai.accent` trên `bg.surface` 6.70–11.64.
- Cách sửa: không cần.
- Công sức: —

## 5 đề xuất nâng cấp nội dung lớn nhất

### CT-U1 — Pattern data-viz đầy đủ, viết thành rule DVZ-*

- Bảng màu categorical, sequential và diverging đã kiểm chứng với người mù màu.
- Marker/pattern và khe tách đoạn.
- Bảng thay thế và tóm tắt bằng chữ.
- Điều hướng bàn phím trong chart.
- Cặp kiểm adjacency tự động (giải quyết CT-01).

### CT-U2 — Gói "web platform 2026"

- `popover` và anchor positioning thay cho z-index; `<dialog>`/top layer.
- Container queries.
- View transitions có tính đến reduced-motion.
- `light-dark()`, `prefers-contrast`, `@custom-media`.
- Mỗi mục kèm rule và snippet trong `runtime.css` (liên quan CT-09, CT-10).
- Bằng chứng: đã grep, 0 lần xuất hiện popover, anchor positioning, container query, view transition.

### CT-U3 — i18n/RTL và typography tiếng Việt

- Logical properties; `dir`/bidi.
- Định dạng Intl (plural, list, relative time); text expansion.
- Line-height và font fallback cho dấu tiếng Việt; IME.
- Test render tiếng Việt tự động.
- Hiện tại RTL chỉ được nhắc một lần trong Verify của CNT-003.

### CT-U4 — Đưa token lên DTCG 2025.10 đầy đủ

- Resolver module cho brand/theme/density.
- Token composite typography/border/transition.
- OKLCH/P3 kèm fallback sRGB.
- Xuất Figma Variables, Tailwind v4 `@theme` và TS.
- CSS chỉ phát phần khác `:root` (giải quyết CT-07, CT-08).

### CT-U5 — Tăng phần máy kiểm được và cắt văn mẫu trong metadata

- `passWhen` đo được cho từng rule.
- axe-core cùng các check B-* map sang rule ID.
- Map đủ 55/55 tiêu chí WCAG.
- Mở rộng AI UX: streaming kèm citation có thể xác minh, xác nhận human-in-the-loop theo mức rủi ro, hiển thị nguồn RAG.
- Mục tiêu: đưa tỉ lệ máy kiểm từ khoảng 4% lên 25–30%, đồng thời giảm `rule-index.json` khoảng 30–40% cho agent (liên quan CT-03, CT-04, CT-05).
