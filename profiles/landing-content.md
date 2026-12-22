# Profile · Landing & Content

Chọn cho nội dung public, marketing, tài liệu. Responsive/mobile ưu tiên nếu phù hợp; body 16px trở lên, line length hợp lý.

### LND-001 — MUST — Nội dung thật và CTA

Heading/landmark rõ, CTA mô tả đích, claims/giá/review có nguồn, form có privacy notice thích hợp; không fake scarcity hay blocking overlay.

**Verify:** Test links, form, heading/AT, long text, language và mobile.

### LND-002 — SHOULD — Public discoverability

SEO technical có phạm vi public, metadata/canonical/structured data chính xác, performance budget LCP/CLS/INP; llms.txt chỉ khi consumer yêu cầu.

**Verify:** Test crawl/index config, slow network, source truth; không mở private content để lấy SEO.


## Dựng landing: thứ tự và phiếu tự chấm

Phần này là hướng dẫn, không phải Rule: `uxui verify` không chấm thẩm mỹ và kết quả ở đây không đổi status của nó. Lỗi đích CTA thì thuộc LND-001.

### 1. CTA có đích thật trước khi vẽ

Lập bảng khả năng từ code/route/backend đang có; chưa có bằng chứng thì CTA đó chưa được hứa.

| CTA | Đích | Bằng chứng | Khi chưa có |
|---|---|---|---|
| Nhãn nói đúng việc xảy ra (“Đặt lịch tư vấn”) | Route, form, `tel:`/`mailto:` hoặc file có thật | Đường dẫn file/route, hoặc kết quả bấm thử | Đổi sang việc làm được ngay, hoặc bỏ CTA; không dùng `href="#"` hay thông báo thành công giả |

Một CTA chính cho mỗi màn hình đầu. CTA phụ (nếu có) nhẹ hơn và dẫn tới đích khác.

### 2. Nền đặc trước, hiệu ứng sau

1. Dựng toàn trang trên nền đặc, chưa có kính, gradient hay chuyển động; thứ bậc phải đọc được ở bước này.
2. Hero máy tính chia khoảng 7/5: cột chữ rộng hơn, một điểm nhấn thị giác ở cột còn lại. Mobile xếp một cột, tiêu đề và CTA đứng trước hình.
3. Tính năng: một khối lớn cho lợi ích chính và hai khối nhỏ, thay cho lưới thẻ giống hệt nhau. Các đoạn kế tiếp đổi nhịp (nền, bề rộng hoặc tỷ lệ), không lặp cùng một bố cục.
4. Chiều sâu lấy từ token (`--ds-semantic-color-bg-*`, `--ds-semantic-shadow-*`). Kính chỉ cho thanh điều hướng hoặc lớp điều khiển nổi trong hero, có `data-ds-glass` ([hợp đồng token](../tokens/README.md)); không đặt kính lên thẻ nội dung, form hay bảng. Chữ và link trên kính chỉ dùng `--ds-semantic-color-text-primary`.
5. Nạp CSS theo thứ tự: `tokens.css` → `presets/<tên>/preset.css` (nếu dùng) → CSS của app → `runtime.css`.

### 3. Tiêu đề tiếng Việt

Dấu chồng (“Ệ Ẫ Ặ Ỹ”) cần chỗ phía trên: không ép line-height sát 1, không `overflow: hidden` trên khối tiêu đề. Thử tiêu đề dài có các chữ này ở 320px với cỡ chữ 200%: không cắt dấu, không tràn ngang.

### 4. Phiếu tự chấm sáu mục

Ghi vào phần Findings sẵn có của báo cáo, mỗi mục một trong ba giá trị: **Đạt**, **Cần sửa** (kèm vị trí và cách sửa) hoặc **NOT_RUN** (kèm lý do). Không render được thì mục cần nhìn ảnh là NOT_RUN, không suy từ mã nguồn.

| Mục | Đạt khi |
|---|---|
| CTA | Mọi CTA có đích thật theo bảng ở bước 1 |
| Điểm nhấn hero | Nhìn lướt thấy một điểm nhấn và một CTA chính, không có hai khối tranh nhau |
| Nhịp nội dung | Các đoạn kề nhau khác vai trò và khác bố cục; không phải chuỗi lưới thẻ giống nhau |
| Thứ bậc chữ | Tiêu đề, dẫn nhập, thân bài tách bậc rõ ở 1280×800 và 375×812 |
| Chiều sâu | Lớp nổi có lý do chức năng; chữ trên lớp đó vẫn đạt tương phản |
| Hiểu khi bỏ hiệu ứng | Tắt kính, bóng và chuyển động vẫn hiểu trang nói gì và bấm vào đâu |

[Quay về Rulebook](../RULEBOOK.md)
