# Foundations · Màu, chữ, spacing, motion

Áp dụng cho mọi sản phẩm. Giá trị mặc định là thiết kế khởi đầu, không phải số liệu pháp lý hoặc chuẩn bắt buộc cho mọi UI. Đọc [Tokens](../tokens/README.md) trước khi đổi brand; repo đã có token riêng đọc [Token bridge](../governance/token-bridge.md).

### FND-001 — MUST — Token và nguồn chuẩn

Màu, typography, khoảng cách, radius, border, shadow, motion, lớp overlay dùng token đã được phê duyệt. Primitive giữ giá trị; semantic mang ý nghĩa; component alias semantic khi cần. Không dùng primitive trực tiếp trong UI sản phẩm. Ngoại lệ: giá trị do dữ liệu sinh, CSS cấu trúc, hình ảnh brand, thuật toán đồ thị hoặc platform API; ghi quyết định và kiểm tra an toàn.

Token khai trong Token bridge đã được phê duyệt (có người sở hữu, người duyệt khác người sở hữu, ngày duyệt, và digest đã duyệt khớp nội dung hiện tại của Token bridge) và ánh xạ tới vai trò semantic hoặc component cùng kiểu là token đã được phê duyệt. Sửa ánh xạ sau khi duyệt làm phê duyệt hết hiệu lực. Dùng trực tiếp primitive của Framework hay của repo vẫn vi phạm. Token bridge không miễn accessibility. Token bridge chưa có ánh xạ nào không ảnh hưởng kết quả.

Áp dụng cho repo cũ: token đã bridge và đã phê duyệt không sinh Issue; repo dùng Token bridge nhận `NO_NEW_ISSUES`, không nhận `PASS`. Lý do: phê duyệt là dữ liệu do repo tự ghi mà Framework không kiểm được ai đã duyệt; repo chỉ nhận `PASS` khi dùng token của Framework.

**Verify:** Build token; kiểm tra diff CSS/JS; không có literal thiết kế mới ngoài nguồn token hoặc ngoại lệ ghi nhận.

### FND-002 — SHOULD — Palette có mục đích

Dùng neutral, brand và success/warning/danger/info khi có nhu cầu; thang brand và neutral 50–950 là mẫu 11 bước. OKLCH hỗ trợ thiết kế palette nhưng không đảm bảo gamut, độ đồng đều tuyệt đối hay contrast. Màu trạng thái có foreground/background/border theo vai trò; không đồng nhất brand và info chỉ vì cùng xanh.

**Verify:** Kiểm tra từng cặp màu thực tế trong mọi theme và state; xem cả gamut, alpha, nền và màu trong forced colors.

### FND-003 — MUST — Phân biệt border

Border trang trí khác border control và focus ring. Khi boundary cần để nhận diện input/control, dùng semantic control border đạt non-text contrast với nền liền kề. Disabled có ngoại lệ WCAG nhưng vẫn cần dễ hiểu.

**Verify:** Chạy contrast matrix và kiểm tra control trên surface thực; không thay border control bằng divider.

### FND-004 — SHOULD — Typography semantic

Thang 12/14/16/18/20/24/30/36/48 CSS px tương đương ở root 16px, là thang thực dụng (không gọi là tỷ lệ 1.25 chính xác). Body 16px mặc định, compact desktop 14px khi đọc được; caption 12px chỉ cho thông tin phụ. Dùng rem cho text, line-height không đơn vị, weight có chủ đích, font hỗ trợ tiếng Việt; ưu tiên 1–2 family nhưng cho phép fallback đa ngôn ngữ.

**Verify:** Test resize 200%, text spacing, tiếng Việt có dấu, số tabular và nội dung dài; so sánh 14/16px bằng task test.

### FND-005 — SHOULD — Spacing, radius, shadow

Base 4px, spacing 0/2/4/8/12/16/24/32/48/64/96; 2px dùng cho vi chi tiết. Radius 4/8/12/16/full, shadow 3 mức tham khảo; không dùng shadow thay boundary cần contrast. Semantic cho control, card, section, density. Dòng văn dài 45–75 ký tự là heuristic, không bắt buộc trên mobile, bảng, CJK.

**Verify:** Review layout ở compact/comfortable/touch; không cắt dấu hoặc chồng nội dung.

### FND-006 — MUST — Motion và overlay

Motion 0/100/200/300ms mặc định, có easing token; tôn trọng reduced motion, tránh flash nguy hiểm và chuyển động không cần thiết. Dùng lớp overlay có chủ đích, ưu tiên top layer native khi phù hợp; z-index không tự giải quyết stacking context.

**Verify:** Kiểm thử reduced motion, nested overlay, focus, vùng cuộn; không có overlay che thao tác chính.

### FND-007 — SHOULD — Theme và density độc lập

Consumer chọn mode theo scope; package phải export và verify mọi mode trong capability contract. Light là mặc định; dark, high contrast/forced colors tùy nền tảng. Theme đổi alias semantic, density đổi kích thước không làm đổi ý nghĩa. Không ép dark bằng filter invert. Giữ tùy chọn người dùng nếu có.

**Verify:** Build toàn bộ tổ hợp mode đã công bố; browser xác minh alias trong scope đầy đủ và reset, sibling isolation; consumer chỉ khai báo mode được test; không đánh đồng compact với touch.

### FND-008 — SHOULD — Một bộ icon

Một sản phẩm dùng một bộ icon đã phát hành, cùng độ dày nét và kiểu góc; không tự vẽ từng cái. Ghi tên bộ, phiên bản và giấy phép vào `iconSet` của `design.config.json`. Trạng thái đang chọn đổi sang bản đặc của cùng bộ.

**Verify:** Rà `consistencySignals.handDrawnIcons`; so các icon cạnh nhau ở cùng cỡ; đối chiếu giấy phép của bộ.

### FND-009 — SHOULD — Một icon một nghĩa

Hai hành động khác hậu quả không dùng chung một icon, hoặc hai icon gần giống nhau, khi không có chữ đi kèm.

**Verify:** Liệt kê icon và hành động của từng màn; mỗi icon không chữ chỉ có một nghĩa.

### FND-010 — SHOULD — Một chỗ dừng chuyển động

Trang có nhiều khối tự chạy dùng một chỗ điều khiển cho cả trang, đặt ở chân trang hoặc phần cài đặt, có nhãn rõ và tới được bằng bàn phím; không lặp nút ở từng khối. Khối tạm dừng vì người xem chạm, rê hoặc focus vào thì tự chạy lại khi họ rời đi, trừ khi họ đã bấm dừng. Điều này chỉ nói về chỗ đặt: nội dung tự chạy quá 5 giây cạnh nội dung khác vẫn phải dừng, tắt hoặc ẩn được (`A11Y-009`, WCAG 2.2.2). Bỏ hẳn điều khiển thì không đạt, dù trang đã theo `prefers-reduced-motion`.

**Verify:** Đếm nút dừng trên trang; bấm dừng bằng bàn phím và xem mọi khối tự chạy đều dừng và vẫn dừng khi con trỏ rời đi.

## Thang mẫu và hình minh họa

_Illustration withheld pending provenance review: Mô hình token ba lớp._

_Illustration withheld pending provenance review: Màu và vai trò._

_Illustration withheld pending provenance review: Thang chữ._

_Illustration withheld pending provenance review: Spacing và density._

Font mẫu: system-ui với fallback hỗ trợ tiếng Việt; không đóng gói font. Không mặc định font-weight 300 bị cấm; chọn theo legibility. Các hình là minh họa, token JSON mới là nguồn giá trị.

[Quay về Rulebook](../RULEBOOK.md)
