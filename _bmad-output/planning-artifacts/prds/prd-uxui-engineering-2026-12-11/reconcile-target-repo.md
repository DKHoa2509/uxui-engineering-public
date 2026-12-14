# Input reconciliation — khảo sát Chuẩn đích (TR-*) ↔ PRD nháp

Ngày: 2026-12-11. Nguồn: `../../research/target-repo.md` (TR-01…TR-23) đối chiếu `prd.md` + `addendum.md` cùng thư mục. Chuẩn đích chỉ được đọc; `git -C <target-repo> status --short | wc -l` = 8 trước và sau. Số đo mới trong tài liệu này ghi kèm lệnh.

**Verdict:** PRD phủ đủ 23/23 TR. Nếu thi công đúng như viết thì `uxui` vẫn CHƯA dùng được thật trên Chuẩn đích. Có 5 chỗ chặn: mẫu số "file UI" chưa định nghĩa, 3.875 file `.tsx` bên thứ ba trong `docs/ui-audit/`, preset Tailwind phải phân tích tĩnh, chưa có đường tin cậy và tích hợp cho môi trường cục bộ, và chưa có cách đo SM-2/SM-3 mà không ghi vào Chuẩn đích.

## 1. Bảng TR → nơi phủ

| TR | Nội dung | Nơi phủ | Đánh giá |
|---|---|---|---|
| TR-01 | Nhận diện monorepo | FR-24, FR-53 | Đủ |
| TR-02 | Phát hiện qua manifest, không cắt | FR-24 | Đủ; thiếu loại trừ thư mục mã bên thứ ba (xem G-2) |
| TR-03 | Profile đúng theo app | FR-24, FR-53 | Mâu thuẫn nhẹ: FR-24 ghi một profile `saas-erp-crm` cho cả repo (xem 3.2) |
| TR-04 | Adapter TSX/TS | FR-21, FR-22 | Thiếu `.ts` (xem G-4) |
| TR-05 | Tailwind v3 | FR-23 | Đủ chữ; khả thi phụ thuộc G-3 |
| TR-06 | Cầu token | FR-51 | Thiếu giải chuỗi `var()` và định dạng kênh HSL (xem G-5) |
| TR-07 | Theme/brand/density thực tế | FR-51 | Đủ |
| TR-08 | Gộp `AGENTS.md`/`CLAUDE.md` | FR-55, FR-1, FR-8 | Đủ |
| TR-09 | Luật dự án đứng trước | FR-54 | Đủ; xung đột ngân sách 8 KB của FR-27 (xem G-6) |
| TR-10 | Không thêm dependency | FR-51 (hệ quả cuối) | Đủ |
| TR-11 | Chạy từ hook theo diff, SARIF | FR-11, FR-12 | Đủ phần lệnh; thiếu phần tích hợp (xem G-1) |
| TR-12 | Không báo trùng gate | FR-54 | Đủ; chưa có danh sách ánh xạ mặc định cho Chuẩn đích |
| TR-13 | Baseline + ngoại lệ glob | FR-52, FR-25 | Đủ |
| TR-14 | Ngưỡng từ config | FR-54 | Đủ |
| TR-15 | Lọc task tiếng Việt | FR-26 | Đủ |
| TR-16 | Typography tiếng Việt | FR-49 | Đủ nhưng nằm ở R4, sau R2 |
| TR-17 | Không trùng tên Skill | FR-55, FR-31 | Đủ |
| TR-18 | Cảnh báo đích gitignored | FR-55 | Đủ |
| TR-19 | Chọn thư mục file sinh | FR-55 | Đủ một phần: chưa nói Lock, `vendor/rulebook`, Baseline, Token bridge |
| TR-20 | Không sửa MCP/hook | FR-55 | Đủ; mâu thuẫn với FR-5 (xem G-7) |
| TR-21 | Ngân sách hiệu năng | NFR-1 | Phủ; con số cần chỉnh (mục 4) |
| TR-22 | Lệch phiên bản trong tài liệu | §7.2 ngoài phạm vi | Chấp nhận, có lý do |
| TR-23 | App ngoài phạm vi | FR-53 | Đủ |

Không TR nào THIẾU hẳn. Các khoảng trống dưới đây là chỗ đã phủ trên giấy nhưng vẫn chưa thi công được.

## 2. FR-21…FR-27 và FR-51…FR-55: còn chặn gì trên Chuẩn đích

- **G-1 Gốc tin cậy và tích hợp (FR-10, FR-11, FR-55).** Để kiểm cục bộ, CLI cần mang sẵn danh mục digest thay vì chỉ dựa vào đối chiếu nhánh gốc. PRD chưa bắt buộc phương án này. FR-55 cấm `init` sửa hook; nên cung cấp lệnh in đoạn hook mẫu để người dùng tự tích hợp `--scope staged` (FR-11).
- **G-2 Mã bên thứ ba trong repo (FR-24, FR-21).** `find docs/ui-audit -name '*.tsx' | wc -l` = 3.875 (mã nguồn antd/chakra để tham khảo, kèm `biome.json`, `.prettierrc` riêng). FR-24 chỉ loại thư mục build (`.next`, `dist`…). Nhận diện stack, Scope `changed` (nếu có người sửa docs) và tỷ lệ `UNSUPPORTED` của FR-21 đều có thể bị lệch. Đề xuất hệ quả: "thư mục ngoài `sourceRoots` của mọi App scope không được quét; nhận diện bỏ qua cây con có `package.json`/config riêng không thuộc workspace".
- **G-3 Preset Tailwind là JS/TS có logic (FR-23).** `packages/pkg-ui/tailwind.preset.js` dùng `export default` 294 dòng; `apps/app-01/tailwind.config.ts` import preset bằng đường dẫn tương đối, và một plugin gọi `plugin(({ addVariant }) => …)`. Addendum cấm thực thi cấu hình, nên verifier phải phân tích tĩnh. PRD chưa nói phải làm gì khi phân tích tĩnh không giải được (hàm, spread, import). Đề xuất: phần không giải được → Check phụ thuộc theme ra `NOT_RUN` có Reason code, không đoán; `doctor` báo mức giải được.
- **G-4 Mẫu số "file UI" và file `.ts` (FR-21, FR-22, SM-2).** 9.079 `.tsx` gồm 2.182 file tên test/spec; `.tsx` không test trong `src`, bỏ `__tests__` = 6.893. Có 51 file `.ts` chứa `className`/`cn(`/`cva(` (quét Python ở mục 4), mà FR-22 chỉ nói JSX/TSX. PRD chưa định nghĩa "file UI", nên mốc 95% có thể đạt bằng cách đổi mẫu số; SM-C1 chỉ canh App scope, không canh định nghĩa. Đề xuất định nghĩa trong §3: `.tsx`/`.jsx`/`.css`/`.html` trong `sourceRoots`, trừ test theo glob cấu hình; `.ts` có chuỗi class được adapter TSX đọc.
- **G-5 Token kênh HSL và chuỗi `var()` (FR-51).** Token gốc ở dạng `--background: 210 40% 98%` và `--primary: var(--primary-700)` (`packages/pkg-ui/src/styles/index.css`); app ghi đè `--primary` riêng (`apps/app-06/src/index.css`, `apps/app-02/src/index.css`). FR-51 chỉ nói "không bị báo". Chưa có hệ quả nào cho việc: Token bridge giải chuỗi `var()`, đọc được bộ ba HSL không bọc `hsl()`, và bản ghi đè theo App scope thắng preset. Thiếu những điểm này thì mọi Check contrast hoặc "token hợp lệ" trên Chuẩn đích chỉ đúng trên danh nghĩa.
- **G-6 Luật dự án dài vs ngân sách 8 KB (FR-54, FR-27).** Chép toàn văn quy định dễ vượt ngân sách. Đặt tham chiếu tài liệu và mục ưu tiên trước hướng dẫn Framework, không nhúng nội dung; kiểm kết quả ≤ 8 KB.
- **G-7 FR-5 ghi `.gitignore` của khách.** FR-5 yêu cầu `init` ghi luật ignore cho thư mục Giao dịch. `.gitignore` của Chuẩn đích là file đã track (Customer file, 5,8 KB). Điều này đụng tinh thần FR-1/FR-55 nhưng không có trong `plannedFiles` của dry-run alpha.1. Đề xuất: đặt `.gitignore` riêng trong thư mục Giao dịch thay vì sửa `.gitignore` gốc, hoặc liệt kê nó trong kế hoạch dưới dạng Managed block.
- **G-8 Bảo toàn phần cũ (FR-52, FR-30/32).** Baseline tránh FAIL vì lỗi cũ nhưng chưa ngăn Skill đề xuất sửa phần chưa được giao. Kiểm việc `uxui-fix` và `uxui-review` chỉ đề xuất sửa lỗi mới, trừ khi người dùng yêu cầu rõ.
- **G-9 Gate sẵn có (FR-54).** Có 85 script kiểm và 26 lệnh UI, gồm cả luật ESLint tùy chỉnh. Cho phép tắt Check kèm tên gate là đủ; nên công bố bảng đối chiếu Check với loại gate thường gặp. Không chặn.
- **G-10 Trường hợp tốt.** FR-22 đã ghi `cn()`/`cva()`; FR-23 đã ghi `presets` và `hsl(var(--x) / <alpha-value>)`; FR-55 đã phủ thư mục gitignored. Ba điểm này khớp sự thật Chuẩn đích.

## 3. Hệ quả kiểm được sai sự thật hoặc không đo được

- 3.1 UJ-1 "chín app Vite + React + Tailwind 3": đúng (9 app có `index.html` + `vite.config.ts` + `tailwind.config.*`). Lưu ý `app-09` dùng React 18/Vite 5, không dùng pkg-ui.
- 3.2 FR-24 không nên áp một profile `saas-erp-crm` cho cả Chuẩn đích. Các ứng dụng `app-09`, `app-08` và `app-06` có nhu cầu khác. Theo FR-53, gợi ý profile riêng từng App scope; `apps/app-01` → `saas-erp-crm`.
- 3.3 FR-24 "liệt kê đủ chín app UI với đường dẫn `apps/<app>/src`": đúng, nhưng bỏ sót package có UI. `packages/pkg-ui/src` (156 tsx, nguồn token) và `packages/app-13/src` (101 tsx) không nằm dưới `apps/`. Cần thêm "và package UI dùng chung".
- 3.4 FR-22 "khoảng 9.000 file `.tsx`" và NFR-1 "khoảng 18.000 file `.ts`/`.tsx`": đúng nếu tính cả test (9.079 / 17.976). Mốc 95% không đo được vì thiếu mẫu số (G-4).
- 3.5 FR-24 "báo đúng … thư viện component": chỉ `apps/app-01/components.json` tồn tại. Các app khác dùng shadcn/Radix gián tiếp qua `pkg-ui`. Hệ quả cần nói rõ kết quả mong đợi cho app không có `components.json`.
- 3.6 FR-51 "Sau `init --apply`, không `package.json` hay lockfile nào thay đổi": đo được bằng so hash. Cần thêm `.gitignore` vào danh sách theo dõi (G-7).
- 3.7 FR-52 "Ghi Baseline trên Chuẩn đích rồi chạy verify không đổi mã → PASS": đo được, nhưng phải ghi file Baseline vào repo (xem mục 5).
- 3.8 FR-26 "`bảng dữ liệu`/`bang du lieu` → `TBL-*`": đo được. Nên thêm từ vựng thật của Chuẩn đích vào bộ 40 câu: "lưới", "bộ lọc", "phiếu", "màn bán hàng POS".
- 3.9 Addendum §1 dòng Chuẩn đích: khớp khảo sát.

## 4. NFR-1 có thực tế không

Số đo trên máy dev 8 nhân. Lệnh `python3 -I scan.py <target-repo>`: một luồng, đọc mọi `.ts`/`.tsx` trong `apps/` + `packages/` (bỏ `node_modules`, `dist`, `.next`, `playwright-report`, `test-results`) và chạy 3 regex. Kết quả: 17.976 file, 85,9 MB đọc, 10,5 s lần đầu, 17,6 s lần hai (máy đang tải). `git diff --name-only origin/main...HEAD` mất 0,04 s.

- **Full ≤ 60 s:** regex thuần một luồng đã tốn 10–18 s. Parser AST (tree-sitter hay Node) cộng duyệt cây bằng Python dự kiến chậm hơn nhiều lần (ước lượng, chưa đo; `tree_sitter` chưa cài trên máy). 60 s chỉ thực tế khi có đa tiến trình và cache theo hash nội dung, hoặc khi mẫu số chỉ là `sourceRoots` không test (khoảng 6.900 `.tsx` + CSS). Đề xuất NFR-1 ghi rõ: đo trên máy chuẩn 8 nhân, cache nguội, mẫu số theo định nghĩa G-4, và cho phép cache.
- **Changed/staged ≤ 5 s:** thực tế cho ≤ 100 file, vì git tốn khoảng 0,04 s. Chi phí cố định nằm ở nạp chỉ mục Rule (135 KB), phân tích tĩnh preset Tailwind và Token bridge. Phần này phải tính trước một lần và cache theo hash config. Cần định nghĩa "changed" so với mốc nào: so `origin/main` trên nhánh lớn có thể ra hàng trăm file.
- Rủi ro: G-2 (3.875 `.tsx` trong `docs/ui-audit`) làm phình gần 22% nếu bị quét.

## 5. Đo SM-2 và SM-3 trên Chuẩn đích mà không vi phạm luật repo

Ràng buộc: chỉ khảo sát ở chế độ đọc. `init --apply`, `update`, `rollback`, `uninstall` và ghi Baseline tạo tệp nên phải thực hiện trên bản sao độc lập.

- **Bản sao làm việc, không dùng worktree.** `git worktree add` ghi vào `<target-repo>/.git`, nên không dùng. Dùng `rsync -a --exclude node_modules --exclude .playwright-mcp --exclude .worktrees <target-repo>/ "$(mktemp -d)"/target/`. Bản sao giữ được các file gitignored quyết định va chạm (`AGENTS.md`, `CLAUDE.md`, `.claude/`, `.agents/`), thứ mà `git clone` làm mất. Đo trên bản sao, xoá bằng một đường dẫn tuyệt đối.
- **SM-3:** trên bản sao, chụp `find . -type f -not -path './.git/*' -print0 | xargs -0 shasum -a 256 | sort` trước và sau mỗi bước `init --apply` → sửa tay 1 Skill → `update` → `rollback` → `uninstall --apply`. Đạt khi mọi Customer file (kể cả `.gitignore`, `AGENTS.md`, `CLAUDE.md`, `package.json`, `pnpm-lock.yaml`) cùng hash. Đồng thời kiểm `git -C <target-repo> status --short` của repo thật không đổi.
- **SM-2:** `verify` cần `design.config.json`, Lock và Baseline nằm trong repo, nên cũng chạy trên bản sao. Đề xuất thêm vào FR-53 hoặc FR-52 tuỳ chọn `--config <đường dẫn ngoài repo>`. Có tuỳ chọn này thì SM-2 chạy thẳng trên repo thật ở chế độ chỉ đọc, và NFR-3 (0 byte) kiểm được cùng lúc. Ghi kèm SM-C1: tỷ lệ `UNSUPPORTED`, số App scope ngoài phạm vi, số issue Baseline.
- Kết quả đo lưu vào `_bmad-output/` của Framework, không vào Chuẩn đích.

## 6. Đề xuất sửa PRD (người soạn quyết)

1. §3 thêm định nghĩa "File UI" (G-4); FR-22 và SM-2 dẫn tới định nghĩa này.
2. FR-24: thêm loại trừ mã bên thứ ba ngoài `sourceRoots` (G-2), sửa hệ quả profile thành theo App scope (3.2), thêm package UI dùng chung (3.3).
3. FR-23: hệ quả "phân tích tĩnh không giải được → `NOT_RUN` có Reason code" (G-3).
4. FR-51: hệ quả giải `var()`, kênh HSL, ghi đè theo App scope (G-5).
5. FR-10/FR-11/FR-55: bắt buộc danh mục digest trong CLI để xác minh cục bộ; in được đoạn hook mẫu (G-1).
6. FR-5: không sửa `.gitignore` gốc, hoặc liệt kê nó trong kế hoạch (G-7).
7. FR-27/FR-54: luật dự án nêu bằng tham chiếu (G-6); FR-30: Skill fix tôn trọng Baseline (G-8).
8. FR-52/FR-53: tuỳ chọn `--config` ngoài repo; NFR-1: điều kiện đo (mục 4, mục 5).
9. Cân nhắc kéo Rule typography tiếng Việt của FR-49 (TR-16) lên R2 vì Chuẩn đích 100% `lang="vi"`.

## 7. Chưa kiểm

- Chưa đo parser AST thật (tree-sitter/Node) trên Chuẩn đích; con số trong mục 4 là regex.
- Chưa thử phân tích tĩnh `tailwind.preset.js`/`tailwind.config.ts` bằng công cụ cụ thể.
- Chưa đọc các file audit `research/audit-2026-12-11/` để đối chiếu ID `LC/MV/…` ghi trong FR.
- Chưa thử quy trình rsync ở mục 5 (theo ràng buộc của lượt này).
