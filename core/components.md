# Components · Contract và thư viện

Xây component đúng nhu cầu. Chọn nền tảng component đã được kiểm thử; không copy ví dụ ARIA rồi giả định production-ready.

### CMP-001 — MUST — Component contract

Component có contract tỷ lệ với rủi ro. Minimal: mục đích, API, token, states áp dụng, responsive và acceptance. Interactive: thêm focus/keyboard/ARIA, event, errors và interaction tests. High-risk: thêm authorization/data integrity, rollback/retry, approval và evidence E2E. Không bắt một heading tĩnh phải có controlled/uncontrolled API; không tạo variant không có case.

**Verify:** Chọn một contract tier, ghi rõ các mục không áp dụng; mỗi state thực tế có test/evidence; với interactive/high-risk, critical interaction và error/recovery phải chạy được trước release.

### CMP-002 — SHOULD — Tái sử dụng đúng ngữ nghĩa

Ưu tiên Button/Input/Select/Dialog/Toast/Tabs/Table/Badge/Tooltip/Card khi dự án cần; consumer thêm Image/Filter/Search, booking thêm Date/Time/Price. Không bắt buộc đúng 10, không gộp hai component chỉ vì giống hình; tái sử dụng khi hành vi, meaning và evolution phù hợp. Prop-driven và composable có thể cùng tồn tại với quy ước rõ. Mỗi component có một nơi sở hữu: nơi khác import bản đó, hoặc thêm biến thể vào nó, không chép CSS hay markup. Khác hành vi thật thì tách và ghi lý do.

**Verify:** Audit trùng lặp theo hành vi; giải thích thay đổi công khai và chi phí migration. Ghi đường dẫn nơi sở hữu và số nơi đổi theo khi sửa một chỗ.

### CMP-003 — MUST — Button và link

Button thực thi hành động, link điều hướng. Inline link trong văn bản mặc định gạch chân (chính sách nội bộ), hoặc dấu hiệu thị giác khác đáp ứng WCAG 1.4.1. Không ép gạch chân navigation/CTA dạng button nếu đã có dấu hiệu nhận diện. Nhãn động từ + đối tượng; ưu tiên một primary mỗi nhóm tác vụ, không cấm nhiều vùng độc lập. Nút chính dùng `--ds-component-button-primary-*`, không dùng `bg.inverse` hay màu chữ làm nền. Focus/hover/active/disabled/loading có behavior rõ; loading chống submit trùng; disabled lý do nằm cạnh control, không phụ thuộc tooltip không focus được.

**Verify:** Keyboard, click, async lỗi/thành công; đo hit area; kiểm tra button type trong form.

### CMP-004 — MUST — Field và lựa chọn

Input/Select/Textarea có accessible name và instruction; chọn native theo nhu cầu. Money, date, search là pattern riêng, có thể dùng chung primitive. Không tự ép định dạng khi gõ gây mất caret, hỗ trợ IME/paste. Select nhiều lựa chọn cân nhắc search nếu giúp tìm. `select` có viền hoặc nền riêng phải đặt `appearance: none`, tự vẽ dấu mở, giữ chiều cao theo token và trả về `appearance: auto` khi `forced-colors`. Nếu không, để nguyên kiểu của trình duyệt.

**Verify:** Đo chiều cao `select` trên WebKit; kiểm tra tiếng Việt IME, autocomplete, lỗi, required, read-only, disabled, keyboard và screen reader.

### CMP-005 — MUST — Overlay và feedback

Dialog/Drawer/Sheet chọn theo task, không theo breakpoint cứng. Toast là feedback tạm thời; lỗi quan trọng hoặc hành động cần đọc phải tồn tại ở vùng nội dung, kể cả ở chế độ thu gọn: thu gọn không ẩn lỗi hay cảnh báo; thông báo không che focus/CTA. Tabs có quan hệ panel và keyboard; tooltip chỉ bổ trợ.

**Verify:** Test focus/close/route, tab state, timeouts, live region; không dùng toast thay receipt quan trọng.

### CMP-006 — SHOULD — Card, badge, media

Card là nhóm nội dung, không biến cả card thành nested interactive. Badge có text, icon khi hữu ích; không giới hạn số loại tùy tiện. Ảnh có alt, aspect/dimensions, responsive; carousel có điều khiển và pause nếu autoplay. Thông tin quyết định hiện đúng vị trí. Nhãn mang trạng thái dùng cặp nền và chữ `status-*` kèm chữ nêu trạng thái; màu trung tính dành cho nhãn không mang trạng thái hoặc trạng thái không cần chú ý, như bản nháp. Trong một màn, một màu giữ một nghĩa. Biểu tượng trạng thái nằm trên nền thường dùng `--ds-semantic-color-status-*-icon`.

**Verify:** Check semantic, overflow, mobile, image loading, no JS/slow network; contrast badge. Xem màn ở thang xám: trạng thái vẫn đọc được bằng chữ; đối tượng đã huỷ, lỗi không lẫn với đối tượng bình thường.

### CMP-007 — SHOULD — Kích thước mặc định

Control comfortable 44px, compact desktop 36px, touch 48px; small control chỉ dùng khi phù hợp hit area WCAG. Label/body theo density. Không suy ra hit area từ kích thước icon; đừng giảm font cho vừa layout. Token chiều cao control lớn lên theo ngón tay, nên không dùng cho thứ không phải control: ảnh đại diện, logo dùng `size.avatar`, ảnh nhỏ dùng `size.thumbnail`. Điều khiển một dòng nằm cạnh nhau dùng cùng một chiều cao; ngoại lệ là ô nhiều dòng, nhãn xuống dòng, checkbox/radio, link trong câu và nút chính cố ý lớn hơn.

**Verify:** Test cả 3 density và zoom; thiết bị cảm ứng không dùng compact mặc định nếu thao tác khó. Đo `unevenRows` bằng `testing/density-probe.md`, gồm cả ô ngày giờ.

### CMP-008 — SHOULD — Thứ tự nút trong hộp thoại

Mọi hộp thoại của một sản phẩm xếp nút theo một thứ tự: nút phụ trước, nút chính sau cùng. Thứ tự Tab trùng thứ tự nhìn thấy; không đảo bằng `row-reverse` hay `order`.

**Verify:** Mở từng hộp thoại, so thứ tự nút với nhau và với thứ tự Tab.

### CMP-009 — SHOULD — Vai trò và trạng thái của nút

Mỗi nút có một vai trò: chính, phụ, lặng, nguy hiểm hoặc đang chọn; hai vai trò khác nhau trong cùng một vùng không vẽ giống nhau. Mỗi nhóm việc có nhiều nhất một nút chính tô đậm; vùng chỉ để đọc hoặc để chọn có thể không có nút chính nào. Trong thanh công cụ và đầu khung, nút phụ dùng kiểu lặng: không nền, vẫn nhận ra qua biểu tượng hoặc nhãn, hiện nền khi hover, focus, nhấn hoặc đang mở. Viền vẽ để tạo dáng nút theo `FND-003`. «Đang chọn» chỉ dùng khi thật sự đang bật, có thuộc tính trạng thái theo role (`aria-pressed`, `aria-selected`, `aria-checked` hoặc `aria-current`) và có dấu hiệu ngoài màu. Mục đang chọn trong một lớp nổi (menu, danh sách) cần thêm viền, vạch hoặc dấu chọn, ví dụ `--ds-semantic-color-selection-border`, vì riêng nền chọn quá nhạt. Tắt là trạng thái, không phải vai trò: nút chính lúc tắt giữ dáng nút với `--ds-component-button-disabled-*` và khác hẳn lúc bấm được; khi nào nên tắt theo `FRM-002`. Nút nguy hiểm đặt trên trang dùng `--ds-component-button-danger-quiet-*` (chữ, viền, hover, nhấn), kiểu tô đặc để dành cho bước xác nhận; chữ nguy hiểm ngoài nút dùng `--ds-semantic-color-text-danger`. Không lấy `status-danger-fg`, màu dành cho chữ trên nền đỏ. Bỏ nền hàng loạt thì nút cảnh báo vẫn phải khác nút trung tính.

**Verify:** Đo `sameLook` và hai trạng thái của nút chính bằng `testing/density-probe.md` ở nền sáng và tối; đọc số nút chính của từng vùng và giải thích vùng có từ hai nút trở lên.

_Illustration withheld pending provenance review: Trạng thái button._

| Nhóm | Dùng khi | Không dùng khi |
|---|---|---|
| Button / Link | Hành động / điều hướng | Dùng div onclick thay native |
| Dialog / Sheet | Tác vụ tập trung, cần chặn nền có lý do | Chỉ thông báo nhẹ |
| Toast / Banner | Phản hồi tạm / vấn đề tồn tại | Che trạng thái nguồn hoặc lỗi field |
| Table / Grid | Dữ liệu có quan hệ / bảng chỉnh sửa | Dùng grid role cho bảng đọc thường |
| Skeleton / Spinner | Chờ nội dung / chờ thao tác | Giả tiến độ phần trăm không biết |
| Date/Time Picker | Chọn ngày/slot, có input thay thế khi hợp lý | Ép calendar cho ngày sinh hoặc nhập ngày nhanh |

[Quay về Rulebook](../RULEBOOK.md)
