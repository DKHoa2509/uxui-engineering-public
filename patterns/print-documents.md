# Print, PDF, invoice và receipt

Áp dụng theo profile và feature scope, không ép mọi repo triển khai pattern này.

### PRT-001 — MUST — Tài liệu chính thức và bản nháp

Print/export dùng dữ liệu chính thức, locale, currency, timezone, số tài liệu và version; phân biệt draft/final. Phạm vi xuất và quyền được server kiểm; không làm lộ dữ liệu qua print CSS.

**Verify:** Đối chiếu tổng và ID với server; test unauthorized export, bản nhiều trang, locale và draft/final.

### PRT-002 — SHOULD — Bố cục in và PDF

Ẩn navigation không thiết yếu; không cắt cột, lặp header bảng, tránh chia một hàng khi có thể, page breaks có chủ đích. Mã QR/watermark nếu cần nghiệp vụ; PDF accessibility theo yêu cầu sản phẩm.

**Verify:** Kiểm A4/receipt theo thiết bị, print preview và PDF thật, text dài, trang tiếp theo và contrast grayscale.

[Quay về Rulebook](../RULEBOOK.md)
