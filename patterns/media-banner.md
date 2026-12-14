# Media, banner và social asset

Áp dụng theo profile và feature scope, không ép mọi repo triển khai pattern này.

### MED-001 — SHOULD — Kích thước hiển thị và ảnh nguồn

Phân biệt logical display size, source pixels, aspect ratio, DPR, safe area và art direction. Hero homepage desktop 440–640 CSS px cao, mobile 240–360; campaign 240–400 / 160–260; category 160–280 / 120–200. Đây là điểm khởi đầu, không phải cap; nội dung dài có thể làm tăng chiều cao. ERP notice tự co theo tác vụ.

Full container hoặc full bleed theo chủ đích; ví dụ placement 1440×480 và 390×280 có thể dùng asset 2880×960 và 780×560 ở DPR 2 nếu budget cho phép. Không dùng cùng crop nếu mất subject. Không tự động lấy kích thước website làm kích thước Facebook cover; kiểm tra spec nền tảng và preview desktop/mobile tại thời điểm xuất.

**Verify:** Đo layout ở 320/390/768/1280/1440; ảnh đủ resolution theo DPR/budget, không stretch/crop ngoài safe area; CTA và heading không bị che.

### MED-002 — MUST — Nội dung, quyền sử dụng và hiệu năng ảnh

Ảnh có quyền sử dụng và provenance; không đưa PII vào demo. Alt đúng mục đích, decorative alt rỗng; thông điệp/CTA quan trọng bằng HTML. Đặt width/height hoặc aspect-ratio để giữ chỗ, srcset/sizes hoặc picture cho crop; lazy-load dưới fold, đo LCP trước preload. Carousel nếu dùng có pause/keyboard và reduced motion.

**Verify:** Lưu license/owner evidence hoặc chưa duyệt; test asset thật, alt, crop, contrast, CLS/LCP và keyboard.

[Quay về Rulebook](../RULEBOOK.md)
