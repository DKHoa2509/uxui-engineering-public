# Responsive · Thiết bị và mật độ

Ưu tiên thiết bị theo profile, hỗ trợ các viewport đã cam kết. Breakpoint tham khảo 640/768/1024/1280/1440px; ưu tiên container/content-driven. Không dùng breakpoint để bỏ accessibility.

### RSP-001 — MUST — Reflow có kiểm soát

Không có page-level horizontal overflow ngoài nội dung thực sự cần hai chiều theo WCAG. Với bảng/chart/map, vùng cuộn cục bộ có tên/hướng dẫn, focus và cách tiếp cận thông tin; không cắt dữ liệu.

**Verify:** Test 320, 360/390, 768, 1024, 1280, 1440 và zoom; kiểm tra scrollbar cục bộ và keyboard. `fieldset` không tự co dưới bề rộng nội dung: đặt `min-inline-size: 0` khi khung hẹp.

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

Màn có ô soạn ghim đáy phải vừa phần `visualViewport` khi bàn phím mở; tiêu đề của việc đang làm vẫn thấy, thanh điều hướng dưới nhường chỗ. `interactive-widget=resizes-content` chỉ có tác dụng trên Android; iOS cần theo dõi `visualViewport`. Hộp thoại và tấm trượt có ô nhập cũng vậy: lớp nằm trọn trong `visualViewport` khi bàn phím mở, ô đang gõ thấy được, nút kết thúc tới được bằng cuộn trong lớp.

**Verify:** Giả lập `visualViewport` thu nhỏ và trượt (`testing/phone-probe.md`) ở 375×667 và 390×760, kèm một lượt trên máy iPhone thật; lượt chưa chạy ghi `NOT_RUN`.

### RSP-007 — SHOULD — Số hàng của đầu trang và thanh nút

Đầu trang và thanh nút giữ số hàng đã thiết kế từ 320px; thiếu chỗ thì rút nhãn hoặc gộp vào menu, không để một nút rơi xuống hàng riêng.

**Verify:** Đếm số hàng của đầu trang và thanh nút bằng trình duyệt ở 320, 375 và 844×390, với nhãn tiếng Việt dài nhất.

### RSP-008 — SHOULD — Truy vấn media mới

Không bật kiểu bằng `@media not (…)` với truy vấn mới; đặt mặc định rồi tắt khi truy vấn khớp. Trình duyệt không biết truy vấn trả về sai cho cả hai dạng, nên kiểu bật bằng `not` không bao giờ hiện.

**Verify:** Rà `consistencySignals.negatedMediaQueries`; mở trang trên WebKit và so với Chromium.

<!-- RSP-009, RSP-010 và RSP-011 để dành cho các luật bố cục của PR #24; không dùng cho việc khác. -->

### RSP-012 — SHOULD — Mở một đối tượng trên điện thoại

Khi một đối tượng (hội thoại, đơn, hồ sơ) mở toàn màn trên điện thoại, phần lớn chiều cao dành cho nội dung của nó. Điều hướng chung và thanh tên tổ chức có thể nhường chỗ nếu đầu khung còn tên đối tượng và nút quay lại có nhãn. Báo mất kết nối, lỗi và thiếu quyền vẫn phải thấy. Các đối tượng cùng loại cư xử như nhau ở mọi màn; phần điều hướng còn hiện giữ nguyên thứ tự. Back đóng lớp trên cùng trước: `<dialog>`, `popover`, `CloseWatcher` làm sẵn ở nơi trình duyệt hỗ trợ, nơi khác cần một mục lịch sử. Đầu khung và ô soạn ghim không che phần đang focus (`A11Y-002`).

**Verify:** Đo `mainShare` bằng `testing/density-probe.md` ở 375×667 và 375×812 rồi so với mức đã khai; quay lại bằng nút và bằng cử chỉ hoặc nút Back, cả khi có lớp đang mở; ngắt mạng khi đối tượng đang mở.

[Quay về Rulebook](../RULEBOOK.md)
