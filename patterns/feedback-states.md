# Feedback · Loading, empty, error, pending

Mỗi state có điều kiện vào/ra, không nhầm dữ liệu không có với lỗi tải.

### FDB-001 — MUST — Phân biệt trạng thái

First-run: giải thích và CTA nếu có; filtered-empty: giữ query/filter và clear; no-data thật: nêu phạm vi; forbidden: không lộ data; error/offline: retry hoặc phương án; stale: timestamp. Lapsed-user chỉ khi phù hợp. Illustration tùy chọn, không bắt buộc.

**Verify:** Test API 200 empty/403/500/offline, stale cache, filters; AT đọc trạng thái.

### FDB-002 — MUST — Pending và partial

Có thể thao tác tiếp nếu an toàn; batch hiện count thành công/thất bại/pending, chỉ retry phần hợp lệ. Unknown commit cần đối soát; tránh false success. Progress xác định khi có số liệu, indeterminate khi không biết.

**Verify:** Test timeout, partial failure, retry từng phần, cancel nếu backend hỗ trợ.

### FDB-003 — SHOULD — Không giật và không spam

Skeleton tương ứng layout, giữ dữ liệu cũ khi refresh nếu không gây hiểu sai; lỗi quan trọng ở content. Toast ngắn cho thông báo không quan trọng, có pause/close phù hợp; không đẩy thông báo liên tục cho screen reader.

**Verify:** Test nhanh/chậm, layout shift, live region, focus và multiple messages.

### FDB-004 — SHOULD — Vùng báo trạng thái rỗng

Vùng báo trạng thái (`role="status"`, `aria-live`) chưa có chữ không tạo khoảng trống thấy được, kể cả khoảng cách của lưới hoặc flex chứa nó. Vùng vẫn nằm trong trang và không bị `display: none`, để trình đọc màn hình nhận lần báo đầu; ví dụ `[role="status"]:empty { position: absolute; }`.

**Verify:** Đo `emptyStatus` và `unheardStatus` bằng `testing/layout-probe.md` khi chưa có thông báo; nghe lần báo đầu bằng trình đọc màn hình.



[Quay về Rulebook](../RULEBOOK.md)
