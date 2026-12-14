# Addendum — chiều sâu kỹ thuật cho bước kiến trúc

Tài liệu này giữ nội dung đáng giữ nhưng không thuộc PRD: cơ chế, phương án đã cân nhắc, số liệu nền. Bước kiến trúc quyết định; đây chỉ là đầu vào. Cách sửa từng phát hiện nằm trong `../../research/audit-2026-12-11/`.

## 1. Số liệu nền (commit `a1e18fb`)

| Chỉ số | Giá trị |
|---|---|
| Test | 12 test, 18 giây; độ phủ `uxui_cli` tính cả tiến trình con: 85,8% theo câu lệnh, 70,6% theo nhánh (verifier thấp nhất) |
| Rule | 127 (77 MUST, 49 SHOULD, 1 MAY); `method`: 69 manual, 58 mixed, 0 automated |
| Token | 359 token nền, 12 tổ hợp mode, 1.092 phép kiểm contrast, thấp nhất 3,62 |
| `tokens.css` | 4.308 khai báo, 921 khác `:root`; 288 KB thô |
| `rule-index.json` | 135 KB; `uxui context` không Task hint trả 115 KB |
| Cài vào consumer | 289 file, `vendor/` 2,8 MB, 3 bộ Projection giống nhau |
| File quá cỡ | `lifecycle.py` 1.146, `test_v4_suite.py` 645, `mcp_server.py` 384, `build_skills.py` 368, `main.py` 344 |
| Chuẩn đích | 9 app; `.tsx` 9.079, `.ts` 8.897, `.css` 22, `.scss` 0; `-[px/rem]` 3.167 lần, `-[#hex]` 144, `style={{` 458, hex trong tsx 782 |

## 2. Cơ chế đề xuất theo nhóm FR

### Vòng đời (FR-1…FR-9)
- Một đường ống chung cho mọi Lệnh ghi: ảnh chụp trạng thái → kế hoạch (hàm thuần) → lấy khoá → chụp lại và so dấu vân tay → cam kết → kiểm hậu điều kiện. Mọi chốt (va chạm, drift, hạ phiên bản, kênh) nằm ở bước kế hoạch, dùng chung (`LC-U2`).
- Journal phiên bản 2 có schema: mã giao dịch, danh sách file tạo mới, danh sách file bị thay, cờ preimage đủ. Ghi qua file tạm + đổi tên nguyên tử + fsync (`LC-U3`).
- Tách `lifecycle.py` theo việc: khoá, journal, artifact, kế hoạch, cam kết, backup, và mỗi lệnh một file (`LC-U1`).
- Manifest sở hữu ghi thêm: Host đã chiếu, thư mục do Framework tạo, số cặp marker của từng Managed block (`LC-U4`).

### Verify đáng tin (FR-10…FR-12)
- Mã verifier luôn lấy từ bản cài CLI. Runtime chỉ cung cấp dữ liệu (chỉ mục Rule, token, schema) sau khi digest khớp Lock.
- Scope `changed`: so cây làm việc với điểm rẽ nhánh của mốc (`git diff --name-only -z --diff-filter=ACMR --relative --merge-base <base>`) cộng file chưa track (`git ls-files -z --others --exclude-standard`). Cách `<base>...HEAD` bị loại vì bỏ sót file đã sửa chưa commit.
- Scope `staged`: `git diff --cached --name-only -z --diff-filter=ACMR`, đọc nội dung từ index (`git show :<path>`).
- Trust catalog: danh mục digest đi kèm Bản cài CLI là bắt buộc, vì không nên phụ thuộc vào khả năng lấy pin từ nhánh gốc.

### Source adapter JSX/TSX và Tailwind (FR-21…FR-23, FR-51)

| Phương án | Ưu | Nhược |
|---|---|---|
| Thư viện phân tích cú pháp gọi từ Python (ví dụ tree-sitter) | Không cần Node; chạy trong tiến trình; nhanh | Thêm dependency có mã native; phải có wheel cho ba hệ điều hành |
| Công cụ Node chạy qua tiến trình con | Hệ sinh thái sẵn cho TSX và Tailwind | Cần Node trên máy; phải bảo đảm không nạp cấu hình hay plugin từ Consumer repo (trái FR-10) |
| Quét chuỗi bằng biểu thức chính quy | Không dependency; rất nhanh | Sai với chuỗi ghép động, comment, template literal lồng |

- Ràng buộc chọn: không mạng, ba hệ điều hành, không chạy mã của Consumer repo, 18.000 file trong 60 giây.
- Đọc cấu hình Tailwind v3 (`tailwind.config.*` + `presets`) là đọc file JavaScript của Consumer repo: phải phân tích tĩnh, không `require`/thực thi.
- Token bridge: file khai báo trong Consumer repo, ánh xạ `tên token của repo → vai trò token của Framework`, kèm cách đổi theme/brand/density. Verifier dùng nó để mở rộng tập token hợp lệ.

### Baseline (FR-52)
- Mỗi issue có dấu vân tay ổn định qua việc dịch dòng: Rule ID + đường dẫn + băm đoạn mã đã chuẩn hoá. Cùng ý tưởng với baseline của các linter phổ biến và trường `partialFingerprints` của SARIF.
- Cập nhật Baseline chỉ được phép bỏ bớt mục, trừ khi người dùng ghi lại toàn bộ một cách tường minh.

### App scope (FR-53)
- Mở rộng cấu hình schema v2 bằng một mảng scope; cấu hình không có mảng này được hiểu là một scope duy nhất. Nếu cần đổi nghĩa trường cũ thì lên schema v3 kèm migration.

### Ngữ cảnh Rule (FR-26, FR-27)
- So khớp theo token: tách từ theo Unicode, hạ chữ, bỏ dấu để tạo khoá phụ; bảng từ khoá Việt/Anh → nhóm Rule nằm trong dữ liệu (cạnh hợp đồng workflow), không nằm trong mã.
- Bộ câu hỏi gán nhãn sống trong repo, chạy trong CI.

### Phát hành (FR-16…FR-20)
- Danh sách file từ `git ls-files -z`; `ZipInfo.create_system` cố định; `.gitattributes` ép LF.
- Lockfile có hash (uv hoặc pip-compile); SBOM CycloneDX sinh từ lockfile.
- Dữ liệu Framework đi cùng package (package-data), truy cập qua `importlib.resources`.

### MCP (FR-13…FR-15)
- Hai hướng: giữ server tự viết và bổ sung thương lượng phiên bản, annotations, schema đầu ra; hoặc chuyển sang SDK chính thức. Hướng hai thêm dependency nhưng giảm rủi ro lệch đặc tả.

### Skill (FR-30, FR-34)
- Đề xuất nhóm lõi: `setup`, `help`, `context`, `design`, `build`, `review`, `audit`, `fix`, `verify`. Các Skill theo miền (`tokens`, `theme`, `component`, `responsive`, `accessibility`, `banner`, `enterprise`, `ai`, `migrate`) thành tài liệu tham chiếu nạp theo profile.
- Hợp đồng workflow sinh ra: cấu hình Skill, bảng Task hint, cờ không tự kích hoạt cho từng Host.

## 3. Phương án đã loại

- **Viết lại CLI bằng Node** để dùng hệ sinh thái TSX: loại, vì bỏ nền lifecycle đã kiểm và trái quyết định D-04 (Python trước).
- **Bắt Consumer repo đổi sang `--ds-*`**: loại, vì SPEC của Chuẩn đích cấm thiết kế lại token; thay bằng Token bridge.
- **Chỉ sửa tài liệu cho khớp (không sửa lỗi)**: loại, vì các lỗi `LC-01`, `LC-02`, `MV-01` gây mất dữ liệu và chạy mã tuỳ ý.
- **Gộp tất cả vào một bản phát hành**: loại, vì R2 mời repo thật dùng Lệnh ghi khi lỗi an toàn chưa đóng.
- **Chạy cấu hình Tailwind của Consumer repo để lấy theme đã phân giải**: loại, vì là chạy mã của repo bị kiểm.

## 4. Phát hiện nhỏ gom theo FR (để epics không sót)

- FR-9: `LC-19` khoá trên Windows chỉ thử lại với lỗi tranh chấp.
- FR-33: `SA-20` validator kiểm tổng độ dài mô tả Skill.
- FR-31: `TP-19` file sinh cỡ lớn (`tokens.bundle.json` 1,23 MB) không cần nằm trong gói cài; `adapters/` chỉ chiếm khoảng 13–14% gói, nên mốc giảm 30% cần cả hai.
- FR-33: `TP-07` công cụ sinh không xoá Skill cũ và báo sai số lượng; cần kiểm hash Projection trong Host adapter so với bản gốc.
- FR-40: `TP-18` thiếu `SECURITY.md`, `CODEOWNERS`, cập nhật tự động dependency; `TP-20` không có lint, kiểm kiểu, pre-commit.
- FR-47: `CT-15` `runtime.css` đặt `box-shadow` khi focus, ghi đè shadow sẵn có.
- FR-50: `CT-19` nhãn tiếng Anh trong trang `lang="vi"`, ký tự trang trí bị đọc thành tiếng, nút disabled có mô tả không tới được người dùng.

## 5. Kết quả xác minh công nghệ (2026-12-11)

Chi tiết và nguồn ở `../../research/tech-verification-2026-12-11.md`.

- Phân tích TSX: `tree-sitter` 0.27.0 + `tree-sitter-typescript` 0.23.2 + `tree-sitter-css` 0.25.0 chạy được trên Python 3.12; thiếu wheel musllinux aarch64. Dự phòng `ast-grep-py` 0.51.3 (wheel khoảng 5,5 MB, không có musllinux). Không có parser Python thuần còn bảo trì hỗ trợ TSX.
- Tailwind: v3 mới nhất 3.4.19, v4 mới nhất 4.3.5. Không có cách chính thức lấy theme đã phân giải mà không chạy JavaScript của dự án.
- MCP: đặc tả hiện hành `2026-07-28` (bỏ `initialize`, phiên bản theo từng request, bắt buộc `server/discover`); bản trước `2025-11-25`. SDK `mcp` 2.3.0 kéo theo 28 gói, khoảng 27 MB.
- Baseline: SARIF 2.1.0 `partialFingerprints`; dấu vân tay không dựa số dòng.
- Đóng gói: `package-data` + `importlib.resources.files`; `uv export` kèm hash; SBOM bằng `cyclonedx-py` 9.0.2 (CycloneDX tới 1.7).
- GitHub: attestation không dùng được cho repo private ngoài Enterprise Cloud; `actions/checkout` v7, `actions/setup-python` v7.
- Host: thư mục Skill dùng chung `.agents/skills/`; cờ `disable-model-invocation: true` (Claude, Cursor, VS Code), `policy.allow_implicit_invocation: false` (Codex); marketplace của Claude ở `.claude-plugin/marketplace.json`.

## 6. Kết quả reviewer gate (2026-12-11)

Bảy reviewer độc lập: sáu lượt đối chiếu nguồn (`reconcile-*.md`) và một lượt chấm rubric (`review-rubric.md`). Mọi nguồn đạt 100% ID được phủ. Các sửa đã áp vào PRD: kéo FR-17, FR-19, FR-20, FR-38, FR-39 về R1; thêm FR-56 (hợp đồng sống), FR-57 (contrast cho token đã bridge), FR-58 (tài liệu không khẳng định quá mức); định nghĩa File UI và bảng trạng thái kết quả; bắt buộc Trust catalog cho FR-10; viết lại hệ quả của FR-3, FR-5, FR-7, FR-8, FR-11, FR-13, FR-16, FR-28, FR-34, FR-35.
