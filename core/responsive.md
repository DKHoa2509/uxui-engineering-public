# Responsive · Thiết bị và mật độ

Ưu tiên thiết bị theo profile, hỗ trợ các viewport đã cam kết. Breakpoint tham khảo 640/768/1024/1280/1440px; ưu tiên container/content-driven. Không dùng breakpoint để bỏ accessibility.

### RSP-001 — MUST — Reflow có kiểm soát

Không có page-level horizontal overflow ngoài nội dung thực sự cần hai chiều theo WCAG. Với bảng/chart/map, vùng cuộn cục bộ có tên/hướng dẫn, focus và cách tiếp cận thông tin; không cắt dữ liệu.

**Verify:** Test 320, 360/390, 768, 1024, 1280, 1440 và zoom; kiểm tra scrollbar cục bộ và keyboard.

### RSP-002 — SHOULD — Thiết bị ưu tiên

Consumer/booking ưu tiên mobile; ERP thường desktop; POS ưu tiên touch; xác nhận bằng nghiên cứu. Grid 4/12 cột là mặc định, không ép mọi layout. Chuyển đổi card/table/sheet/dialog dựa tác vụ.

**Verify:** Test device/viewport thật, pointer coarse/fine, landscape, split view, long text và density.

### RSP-003 — MUST — Không che tác vụ

Sticky header, bottom CTA, FAB, safe area, bàn phím ảo và overlay không che dữ liệu/điều khiển cần dùng. Tôn trọng vùng an toàn và vùng cuộn.

**Verify:** Cuộn đầu/cuối, focus trường cuối, mở keyboard, zoom, xoay màn hình.

### RSP-004 — SHOULD — Form và tài nguyên

Input text mobile 16px mặc định để giảm zoom focus không mong muốn ở Safari; không chặn zoom. Dùng inputmode/autocomplete phù hợp; ảnh srcset/sizes, width/height, ưu tiên tài nguyên LCP thực tế, lazy ảnh dưới fold. Không mặc định preload mọi hero.

**Verify:** Test Safari/Android theo matrix, download size và network waterfall; không lazy-load LCP.



### RSP-005 — SHOULD — Media responsive theo ngữ cảnh

Banner/ảnh không được làm mất nội dung, CTA hoặc chức năng khi đổi viewport. Không áp đặt chiều cao marketing lên workspace. Dùng nguyên tắc responsive chung; kích thước, safe area, crop và art direction xem [Media & banner](../patterns/media-banner.md).

**Verify:** So sánh khung hiển thị với container; tại viewport 320/390/768/1280/1440 không có overflow ngoài vùng cuộn được duyệt, CTA còn sử dụng được, ảnh quan trọng không bị crop ngoài chủ đích.

[Quay về Rulebook](../RULEBOOK.md)
