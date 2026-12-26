# Forms · Nhập liệu và xác nhận

Dùng cùng [Accessibility](../core/accessibility.md), [Security](../core/security-privacy.md).

### FRM-001 — MUST — Anatomy và lỗi

Label, required/instructions, input, helper/error liên kết; lỗi inline và summary có link tới field khi nhiều lỗi. Nêu cách sửa, không báo lỗi chỉ bằng màu. Giữ dữ liệu đúng đã nhập.

**Verify:** Test required, invalid, server error, keyboard và AT; lỗi summary đưa focus hợp lý.

### FRM-002 — SHOULD — Timing validation

Validation khi blur/submit mặc định; validate live khi có ích như password criteria, sau lỗi sửa hoặc search. Không báo đỏ khi IME/gõ chưa xong; debounce async và loại bỏ kết quả stale. Submit thường enable để chỉ ra lỗi; disabled khi rủi ro/pending và có lý do. Nút đang chạy dùng `aria-disabled` và chặn trong hàm xử lý, kể cả khi gửi bằng Enter: `disabled` làm mất focus.

**Verify:** Test IME/paste, blur, async race, repeated submit (bấm đôi, Enter), focus còn ở nút khi đang gửi, và error correction.

### FRM-003 — MUST — State và completion

Form dài giữ state giữa bước, progress khi hữu ích, save/resume an toàn. Thành công quan trọng có receipt/trạng thái rõ, dữ liệu và bước tiếp theo đã được xác minh; không hứa SLA không có. Việc đã xong thì tải lại, Back hay mở lại địa chỉ cũ nên vẫn hiện đã xong, cho đúng người đã làm (`AUT-001`).

**Verify:** Test back, refresh, expired auth, timeout, success, duplicate, missing receipt.

### FRM-004 — SHOULD — Dữ liệu chuyên biệt

Money nhập theo locale, decimal precision theo currency; date hỗ trợ nhập/keyboard phù hợp, timezone rõ; phone có tel/autocomplete, không giả định mọi số 10 chữ số nếu quốc tế. Không dùng type=number cho mã định danh có leading zero.

**Verify:** Test leading zero, paste, invalid date, locale/currency và lịch sử nhập.

_Illustration withheld pending provenance review: Form anatomy._

[Quay về Rulebook](../RULEBOOK.md)
