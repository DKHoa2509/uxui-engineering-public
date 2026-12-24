# Responsive · Thiết bị và mật độ

Ưu tiên thiết bị theo profile, hỗ trợ các viewport đã cam kết. Breakpoint tham khảo 640/768/1024/1280/1440px; ưu tiên container/content-driven. Không dùng breakpoint để bỏ accessibility.

### RSP-001 — MUST — Reflow có kiểm soát

Không có page-level horizontal overflow ngoài nội dung thực sự cần hai chiều theo WCAG. Với bảng/chart/map, vùng cuộn cục bộ có tên/hướng dẫn, focus và cách tiếp cận thông tin; không cắt dữ liệu. Chữ ẩn khỏi mắt vẫn chiếm bề rộng của nó trong khung cuộn: `position: absolute; clip-path: inset(50%)` phải đi cùng `width: 1px` và `overflow: hidden`, hoặc dùng `[data-ds-visually-hidden]` của `runtime.css`.

**Verify:** Test 320, 360/390, 768, 1024, 1280, 1440 và zoom; kiểm tra scrollbar cục bộ và keyboard; khung cuộn dọc có chữ ẩn không cuộn ngang (`scrollWidth` không lớn hơn `clientWidth`).

### RSP-002 — SHOULD — Thiết bị ưu tiên

Consumer/booking ưu tiên mobile; ERP thường desktop; POS ưu tiên touch; xác nhận bằng nghiên cứu. Grid 4/12 cột là mặc định, không ép mọi layout. Chuyển đổi card/table/sheet/dialog dựa tác vụ.

**Verify:** Test device/viewport thật, pointer coarse/fine, landscape, split view, long text và density.

### RSP-003 — MUST — Không che tác vụ

Sticky header, bottom CTA, FAB, safe area, bàn phím ảo và overlay không che dữ liệu/điều khiển cần dùng. Tôn trọng vùng an toàn và vùng cuộn. Khung cao bằng màn hình dùng `100dvh` hoặc `100svh`; `100vh` chỉ là dự phòng đứng ngay trước. Hộp thoại có chiều cao tối đa theo khung nhìn động và cuộn tới được nút cuối.

**Verify:** Cuộn đầu/cuối, focus trường cuối, mở keyboard, zoom, xoay màn hình; ở 844×390 và 375×400, `elementFromPoint` tại tâm từng nút của lớp đang mở trả về chính nút đó.

### RSP-004 — SHOULD — Form và tài nguyên

Input text 16px khi con trỏ chính là cảm ứng để giảm zoom focus không mong muốn ở Safari, ví dụ `font-size: max(16px, var(--ds-component-input-font-size))`; không chặn zoom. Dùng inputmode/autocomplete phù hợp; ảnh srcset/sizes, width/height, ưu tiên tài nguyên LCP thực tế, lazy ảnh dưới fold. Không mặc định preload mọi hero.

**Verify:** Test Safari/Android theo matrix, download size và network waterfall; không lazy-load LCP.



### RSP-005 — SHOULD — Media responsive theo ngữ cảnh

Banner/ảnh không được làm mất nội dung, CTA hoặc chức năng khi đổi viewport. Không áp đặt chiều cao marketing lên workspace. Dùng nguyên tắc responsive chung; kích thước, safe area, crop và art direction xem [Media & banner](../patterns/media-banner.md).

**Verify:** So sánh khung hiển thị với container; tại viewport 320/390/768/1280/1440 không có overflow ngoài vùng cuộn được duyệt, CTA còn sử dụng được, ảnh quan trọng không bị crop ngoài chủ đích.

### RSP-006 — MUST — Bàn phím ảo và ô soạn ghim đáy

Màn có ô soạn ghim đáy phải vừa phần `visualViewport` khi bàn phím mở; tiêu đề của việc đang làm vẫn thấy, thanh điều hướng dưới nhường chỗ. `interactive-widget=resizes-content` chỉ có tác dụng trên Android; iOS cần theo dõi `visualViewport`.

**Verify:** Giả lập `visualViewport` thu nhỏ và trượt (`testing/phone-probe.md`) ở 375×667 và 390×760, kèm một lượt trên máy iPhone thật; lượt chưa chạy ghi `NOT_RUN`.

### RSP-007 — SHOULD — Số hàng của đầu trang và thanh nút

Đầu trang và thanh nút giữ số hàng đã thiết kế từ 320px; thiếu chỗ thì rút nhãn hoặc gộp vào menu, không để một nút rơi xuống hàng riêng.

**Verify:** Đếm số hàng của đầu trang và thanh nút bằng trình duyệt ở 320, 375 và 844×390, với nhãn tiếng Việt dài nhất.

### RSP-008 — SHOULD — Truy vấn media mới

Không bật kiểu bằng `@media not (…)` với truy vấn mới; đặt mặc định rồi tắt khi truy vấn khớp. Trình duyệt không biết truy vấn trả về sai cho cả hai dạng, nên kiểu bật bằng `not` không bao giờ hiện.

**Verify:** Rà `consistencySignals.negatedMediaQueries`; mở trang trên WebKit và so với Chromium.

### RSP-009 — SHOULD — Nhóm thao tác trên một hàng

Các nút của một dòng hoặc một thanh công cụ nằm trên một hàng khi trong khung hoặc ở cột bên cạnh còn chỗ. Hết chỗ thì giữ thao tác hay dùng, phần còn lại vào menu «…». Ô nhập đi cùng nút thì co được, không chiếm trọn hàng.

**Verify:** Đo `wrapped` bằng `testing/layout-probe.md` ở 375, 768, 1024 và 1440, với nhãn dài nhất và dòng có nhiều nút nhất.

### RSP-010 — SHOULD — Hàng cuối của lưới thẻ

Biết trước số thẻ thì chọn số cột chia hết, không để `auto-fit` tạo hàng cuối thiếu thẻ và ô trống. Danh sách có số thẻ đổi theo dữ liệu không thuộc điều này.

**Verify:** Đo `unevenGrids` bằng `testing/layout-probe.md` ở 768, 1024 và 1440; mỗi lưới còn trong danh sách phải là danh sách theo dữ liệu.

### RSP-011 — SHOULD — Thứ tự nhường chỗ khi hẹp

Khi khung hẹp, bỏ bớt theo thứ tự: gợi ý phím tắt, nút đang tắt, câu phụ. Nút chính và tên của đối tượng đang xem giữ tới cuối; không ép câu chữ thành cột hẹp. Nút đang tắt bị bỏ thì lý do vẫn có chỗ khác để biết (`CMP-003`).

**Verify:** Thu hẹp từng khung (không chỉ cửa sổ) tới cỡ nhỏ nhất đã khai; ghi thứ tự các phần biến mất; nút chính còn trên hàng của nó và tên đối tượng còn đọc được (`CNT-005`).

[Quay về Rulebook](../RULEBOOK.md)
