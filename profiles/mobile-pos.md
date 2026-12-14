# Profile · Mobile App / POS

Chọn cho điện thoại/tablet/tại quầy. Touch density 48px khởi đầu; native theo platform, web theo WCAG. Ưu tiên tốc độ giao dịch và môi trường shared device.

### POS-001 — MUST — Touch và môi trường quầy

Hit area phù hợp nền tảng; thao tác chính không bị keyboard/safe area che, đọc dưới ánh sáng thực tế, barcode scanner/keyboard có fallback nhập tay; trạng thái thiết bị rõ.

**Verify:** Test thiết bị thật, one-hand/touch/gloves nếu liên quan, scanner unplug, orientation, zoom/AT.

### POS-002 — MUST — Giao dịch và offline

Giá/thuế/discount/payment/reprint có trạng thái đúng; offline queue chỉ khi nghiệp vụ cho phép, reconcile trước retry, không đánh dấu paid khi chưa xác nhận; shared login/role/receipt bảo mật.

**Verify:** Test duplicate payment, disconnect, unknown transaction, refund, printer failure, cash rounding và logout.

### POS-003 — SHOULD — Năng suất

Đo time-to-sale, error/correction, queue wait và offline recovery; chế độ compact chỉ khi phù hợp input và accessibility.

**Verify:** Usability test nhân viên, stress test và kiểm tra theo ca.



[Quay về Rulebook](../RULEBOOK.md)
