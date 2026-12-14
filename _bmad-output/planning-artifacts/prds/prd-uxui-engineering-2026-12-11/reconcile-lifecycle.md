# Đối chiếu đầu vào: audit lifecycle ↔ PRD nháp

- Ngày: 2026-12-11
- Nguồn: `_bmad-output/planning-artifacts/research/audit-2026-12-11/lifecycle.md` (LC-01..LC-19, LC-U1..LC-U5)
- Đối chiếu với: `prd.md` §3, §4.1 (FR-1..FR-9), FR-39, FR-40, §5, §7, §9; `addendum.md` §2 «Vòng đời», §4.
- Verdict: PRD phủ đủ 24/24 ID, nhưng 4 «Hệ quả kiểm được» sai kỹ thuật hoặc không kiểm được (FR-3, FR-7, FR-8, FR-5), và mấy mục mức low bị đặt ngang critical trong cổng R1.

## 1. Bảng phủ ID

| ID | Mức | Nơi phủ | Đánh giá |
|---|---|---|---|
| LC-01 | critical | FR-1 bullet 1 | Đủ |
| LC-02 | critical | FR-2 bullet 1 | Đủ. Rollback còn cần kiểm va chạm Customer file; FR-1 ghi «mọi Lệnh ghi» nên phủ gián tiếp |
| LC-03 | high | FR-3 | Phủ, nhưng bullet 1 sai (xem C-1) |
| LC-04 | high | FR-4 bullet 1 | Thiếu một nửa: không đòi tạo Backup slot khi init/install chạy lại (C-6) |
| LC-05 | high | FR-5 bullet 1, 4 | Phủ. Thiếu quy tắc cho journal hợp lệ của alpha.1 (C-4) |
| LC-06 | high | FR-1 bullet 2, 3 | Đủ |
| LC-07 | high | FR-6 bullet 1, 3 | Đủ. Không nêu prune loại trùng phiên bản (nhỏ) |
| LC-08 | high | FR-7 bullet 1 | Sai kỳ vọng (C-2) |
| LC-09 | medium | FR-5 bullet 2 | Thiếu: recovery best-effort, khôi phục vendor trước, không đổi mode file, ghi atomic + fsync (C-5) |
| LC-10 | medium | FR-5 bullet 3, FR-8 bullet 2 | Bullet «16 điểm cam kết» không kiểm được (C-3) |
| LC-11 | medium | FR-8 bullet 1 | Mơ hồ: không nói người dùng đổi Host bằng cách nào (C-7) |
| LC-12 | medium | FR-7 bullet 2, 3 | Bullet 3 yếu: pass ngay trên alpha.1 (C-8) |
| LC-13 | medium | FR-4 bullet 2, 3 | Thiếu provenance: `commitSha` khi cây bẩn, `assetSha256` của bản build cục bộ đang là SHA manifest (FR-16 chỉ phủ `release build`) |
| LC-14 | medium | FR-9 bullet 1, 2 | Đủ. Ca ZIP có file trùng tên thư mục (exit 5) chưa có bullet (nhỏ) |
| LC-15 | low | FR-6 bullet 2 | Đủ |
| LC-16 | low | FR-7 bullet 4 | Đủ. Nên liệt kê cả ký tự cấm `<>:"|?*` và ADS `:` |
| LC-17 | low | FR-8 bullet 3 | Mâu thuẫn với `init`/`install` (C-9) |
| LC-18 | low | FR-8 bullet 4 | Mơ hồ về ranh giới an toàn (C-10) |
| LC-19 | low | addendum §4 (FR-9) | Đủ |
| LC-U1 | đề xuất | FR-40, NFR-6, addendum §2 | Đủ |
| LC-U2 | đề xuất | addendum §2 | Đủ. Nhưng FR-3 bullet 1 lại mô tả cơ chế khác (C-1) |
| LC-U3 | đề xuất | addendum §2 | Đủ ở addendum; FR chưa đòi atomic/fsync (C-5) |
| LC-U4 | đề xuất | addendum §2 | Đủ. Chưa nói migration manifest cũ (C-11) |
| LC-U5 | đề xuất | FR-39 | Đủ |

Không có ID nào THIẾU hoàn toàn.

## 2. Hệ quả sai, yếu hoặc mâu thuẫn

**C-1. FR-3 bullet 1 sai về hành vi và trói buộc cơ chế.**
- Bullet ghi «Hai `update` song song tới hai phiên bản khác nhau: một cái cam kết, cái còn lại exit 4 với Reason code `STALE_PLAN`».
- Sai trong thực tế: nếu alpha.2 cam kết trước rồi mới tới alpha.3, đó là nâng bậc hợp lệ và cả hai đều được cam kết. Chỉ thứ tự alpha.3 → alpha.2 mới phải bị chặn.
- Trói cơ chế: theo pipeline addendum (LC-U2: lập kế hoạch lại trong khoá), lệnh thứ hai trả `DOWNGRADE_REFUSED` hoặc `CONCURRENT_LOCK` (hết 5 giây chờ khoá), không bao giờ trả `STALE_PLAN`. Bullet ép phương án «so dấu vân tay», trái với addendum.
- Viết lại: «Hai Lệnh ghi đồng thời cho kết quả giống hệt khi chạy tuần tự theo một thứ tự nào đó. Không Giao dịch nào cam kết dựa trên trạng thái đã cũ. Lệnh bị chặn trả exit 4 với một trong các mã `CONCURRENT_LOCK`, `STALE_PLAN`, `DOWNGRADE_REFUSED`. Sau cùng Lock khớp Runtime, và không có hạ bậc nếu thiếu `--allow-downgrade`.» Test: chạy cặp alpha.3/alpha.2 lặp N lần với cả hai thứ tự khởi chạy.

**C-2. FR-7 bullet 1 sai kỹ thuật.**
- Bullet ghi «Tráo file ZIP sau bước băm → bị từ chối».
- Với cách sửa đúng (đọc artifact đúng một lần, hash và giải nén từ cùng một bộ đệm), việc tráo file sau khi băm không bị từ chối mà đơn giản là không có tác dụng, vì CLI không đọc lại file trên đĩa.
- Viết lại: «Nội dung được giải nén là chính các byte đã băm; tráo file trên đĩa sau bước băm không làm thay đổi nội dung được cài.» Test cần một cách chèn hook giữa bước băm và bước mở (ví dụ monkeypatch như `tools/toctou.py`). Nên ghi rõ để người viết test không phải đoán.

**C-3. FR-5 bullet 3 không kiểm được.**
- Bullet ghi «Gián đoạn ở bất kỳ điểm nào trong 16 điểm cam kết đã thử».
- «16» là số lần `kill -9` theo thời gian trong buổi audit, không phải 16 điểm trong giao dịch. Code chỉ có khoảng 7 điểm.
- Viết lại: liệt kê các điểm có tên: sau ghi journal PREPARED, sau khi chuyển vendor cũ, giữa lúc copy vendor mới, sau FILES_WRITTEN, sau khi ghi manifest sở hữu, sau khi ghi Lock, sau COMMITTED nhưng trước khi dọn. Mỗi điểm có một điểm tiêm lỗi; kèm một bài `kill -9` ngẫu nhiên N lần.
- Hậu điều kiện: Lock khớp Runtime, Customer file trùng hash, không còn `pre-*` hay `vendor-pre-*`.

**C-4. FR-5 bullet 1 thiếu quy tắc chuyển đổi.**
- Bullet ghi «Journal giả liệt kê `README.md` → lệnh ghi kế tiếp exit 4».
- Thiếu hai thứ:
  - (a) Journal hợp lệ do CLI alpha.1 để lại sau crash không có `createdFiles`. CLI mới phải xử lý được loại này, không coi nó là giả. Vướng NFR-5.
  - (b) Đã exit 4 thì phải có đường ra, nếu không người dùng bị kẹt; điều này nối với bullet 2.
- Đề xuất: Reason code riêng (`JOURNAL_UNTRUSTED`). Recovery cho journal alpha.1 chỉ khôi phục từ preimage có sẵn, không xoá file nào. Lệnh sửa chữa có tên cụ thể (xem C-5).

**C-5. FR-5 bullet 2 mơ hồ và thiếu một nửa LC-09.**
- Bullet «có lệnh sửa chữa» không nói lệnh nào, làm gì, và «nhất quán» nghĩa là gì.
- Thiếu hẳn ca đã tái hiện: recovery gặp lỗi ở một file (file read-only) thì bỏ dở, vendor không được trả về, và `copy2` khôi phục cả mode 444 khiến lần sau lại hỏng.
- Bổ sung hệ quả:
  - «Recovery lỗi ở một file vẫn khôi phục Runtime và các file còn lại, báo danh sách file chưa khôi phục, exit 5.»
  - «Recovery không đổi quyền file.»
  - «Ghi Journal, Lock và manifest sở hữu là nguyên tử: gián đoạn giữa lúc ghi không để lại file JSON cắt cụt.»
  - Đặt tên lệnh, ví dụ `uxui doctor --repair`, và nêu trạng thái đích: Lock khớp Runtime, không còn Journal.

**C-6. FR-4 thiếu Backup.**
- Trên alpha.1, `init` chạy lại vừa hạ bậc vừa không tạo Backup slot. FR-4 chỉ đòi các chốt.
- Ca cần làm rõ: `init --apply` chạy lại cùng phiên bản phải là no-op hợp lệ (exit 0, không bị coi là lỗi). Hiện bullet «exit 4, không đổi gì» chỉ nói ca hạ bậc.
- Thêm: «Khi `init`/`install` thay Runtime đã cài, Backup slot của bản cũ được tạo như `update`.»

**C-7. FR-8 bullet 1 không nói cách đổi Host.**
- Bullet ghi «Đổi danh sách Host rồi `update`».
- Lỗi LC-11 sinh ra từ `init --agents` trên config v2 không ghi `hosts` vào config. Cần chốt kênh đổi Host: `init --agents` ghi vào config (có diff trong kế hoạch), hoặc người dùng sửa config rồi `update`.
- `update --channel` cũng phải được ghi lại hoặc bị cấm. Hiện chỉ có câu chung «cấu hình là nguồn duy nhất».

**C-8. FR-7 bullet 3 không bắt được hồi quy.**
- Bullet ghi «Thêm một file lạ vào `vendor/rulebook/` sau khi cài → `status` báo Runtime không khớp pin».
- alpha.1 đã phát hiện được file lạ ở thư mục thường. Lỗ hổng chỉ nằm ở `node_modules/`, `.git/`, `__pycache__/`, `.venv/`, `.pytest_cache/`. Test viết theo câu chữ hiện tại sẽ pass trên alpha.1, trái FR-39.
- Viết lại: «… kể cả file nằm trong `node_modules/` hoặc `.git/`.»

**C-9. FR-8 bullet 3 mâu thuẫn với chính định nghĩa Lệnh ghi.**
- Bullet ghi «Lệnh ghi trên thư mục chưa cài … → exit 2».
- Theo §3, `init` và `install` là Lệnh ghi, và chúng phải chạy được trên thư mục chưa cài.
- «Thư mục con của repo đã cài → exit 2» va với FR-53: monorepo có App scope, người dùng có thể đứng trong `apps/x`.
- Viết lại: chỉ `update`, `rollback`, `uninstall`, và chúng yêu cầu `--project` trỏ đúng gốc có Lock; không đi ngược lên thư mục cha. `init` trong thư mục con của repo đã cài thì báo xung đột, không lặng lẽ tạo bản cài thứ hai.

**C-10. FR-8 bullet 4 mơ hồ về an toàn.**
- Mọi thành phần symlink hiện bị chặn có chủ đích (chống ghi ra ngoài repo, NFR-3).
- Cần nói rõ phạm vi cho phép: chỉ symlink một tầng, trỏ tới một file thường trong gốc repo, mà file đích cũng là file hướng dẫn được quản lý. Mọi symlink khác vẫn exit 4 `SYMLINK_FORBIDDEN`.
- Thiếu câu này, người thi công có thể nới `safe_inside` một cách chung chung.

**C-11. Tương thích ngược của dữ liệu lifecycle (NFR-5) chưa nói.**
- Manifest sở hữu thêm trường (LC-U4), Journal v2 (LC-U3), retention lấy từ config, luật ignore thư mục Giao dịch: tất cả phải áp được cho repo đã cài alpha.1 qua `update`, không chỉ qua `init`.
- FR-5 bullet 4 chỉ nói `init`.
- FR-8 bullet 2 (xoá thư mục rỗng do Framework tạo) không làm được với bản cài alpha.1, vì khi đó chưa ghi lại thư mục nào. Cần quy tắc suy ra, ví dụ thư mục chứa Projection đã từng có trong manifest.

## 3. Đòi hỏi khó khả thi hoặc mơ hồ cho người thi công

- FR-3 bullet 1: không xác định được (C-1).
- FR-5 bullet 3: «16 điểm» không xác định (C-3).
- FR-5 bullet 2: lệnh sửa chữa không có tên, không có trạng thái đích (C-5).
- FR-7 bullet 1: kỳ vọng «bị từ chối» không xảy ra được với cách sửa đúng (C-2).
- FR-8 bullet 2, 3, 4: thiếu quy tắc cho bản cài cũ, mâu thuẫn với `init`, ranh giới symlink (C-9, C-10, C-11).
- FR-3 bullet 2 «tự hoàn tác và exit 5»: khả thi, nhưng chỉ kiểm được bằng tiêm lỗi sau bước ghi Lock. Nên ghi rõ test cần điểm tiêm lỗi `after_lock_write`.
- FR-9: SPEC dùng exit 5 cho cả «internal» và «transaction failure». PRD ghi «exit 5 chỉ dành cho lỗi nội bộ», trong khi FR-3 dùng exit 5 cho hoàn tác sau cam kết. Cần một câu chốt: hoàn tác giao dịch = exit 5 với Reason code `TRANSACTION_ROLLED_BACK`.

## 4. Ý định bị làm phẳng

- **Cổng R1 trộn critical với low.** §7.1 buộc R1 «đạt» toàn bộ FR-1..FR-9 trước khi R2 bắt đầu. FR-8 gộp LC-10/LC-11 (medium) với LC-17/LC-18 (low; LC-18 công M và đụng ranh giới an toàn). Một mục tiện dụng mức low có thể chặn R2.
  - Đề xuất: cổng R1 = mọi hệ quả đóng ID critical/high (LC-01..LC-08) và LC-09; LC-15..LC-19 là «nên» trong R1, cho phép trượt sang R2. Hoặc tách LC-18 thành FR riêng gắn R2.
- **Mức nghiêm trọng biến mất ở cấp FR.** FR không mang nhãn mức. SM-1 đếm theo mức critical/high, nên người lập epic cần biết bullet nào đóng ID critical. Đề xuất ghi mức cạnh ID, ví dụ `LC-01 (critical)`.
- **Thứ tự trong R1.** LC-01, LC-02 (mất dữ liệu khách, công S) nên là story đầu. LC-U2 (pipeline chung, công M) đóng cùng lúc LC-01..04 và LC-07, nên là nền kiến trúc ngay sau đó. PRD không nêu thứ tự nội bộ R1; nên thêm một câu.
- **Bối cảnh LC-05.** Mức high là vì `.uxui/transactions/` có thể bị commit và đến từ PR (vector chuỗi cung ứng), không chỉ «journal giả». FR-5 bullet 4 có nêu ignore nhưng mất lý do. Nên giữ lý do để không ai hạ ưu tiên mục này.
- **Điểm đứng vững chưa được khoá.** Dry-run 0 byte của mọi Lệnh ghi, chặn traversal/symlink/casefold/zip bomb, phục hồi sau `kill -9`: PRD §1 khen nhưng không FR nào đòi test hồi quy giữ chúng. NFR-3 chỉ nói «lệnh chỉ đọc». Đề xuất thêm vào FR-39 hoặc NFR-3: «dry-run của mọi Lệnh ghi ghi 0 byte trong Consumer repo; bộ ZIP độc của audit nằm trong bộ hồi quy».
