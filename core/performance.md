# Performance · Field, Lab và budget

Web Core Web Vitals là chỉ số trải nghiệm web. Không dùng làm duy nhất cho ứng dụng native hoặc nghiệp vụ SPA dài phiên. Nguồn: [Web Vitals](https://web.dev/articles/vitals), [TBT](https://web.dev/articles/tbt).

### PERF-001 — SHOULD — Core Web Vitals

Mục tiêu tốt: LCP ≤2.5s, INP ≤200ms, CLS ≤0.1, field p75 tách mobile/desktop và phạm vi route/origin phù hợp. Nếu thiếu mẫu, ghi insufficient data, không suy ra PASS. Lab LCP/CLS hữu ích để debug; TBT ≤200ms là budget lab khởi đầu, không phải INP.

**Verify:** RUM/CrUX nếu đủ mẫu; ghi thời kỳ, device, route, p75, sample count. Lab chạy nhiều lần cùng profile, lưu median và raw.

### PERF-002 — MUST — Budget theo nghiệp vụ

Mọi production scope phải có budget, method và owner. Lighthouse performance ≥90 là mục tiêu tùy profile, không phải chuẩn WCAG hay gate tuyệt đối mọi trang. Đặt budget bundle, request, long task và regression theo baseline; ERP đo time-to-task, p95 API, filter/scroll/submit latency, startup/cold cache. Không đặt số KiB unused JS chung cho mọi ứng dụng.

**Verify:** Lưu baseline và budget trước khi merge; so sánh cùng device/network/fixtures; điều tra regression vượt budget.

### PERF-003 — MUST — Tài nguyên và cache an toàn

Giảm JS không cần; tránh layout shift do media; chỉ ưu tiên/preload LCP khi đo thấy cần. Cache dài immutable cho asset có hash, không cache dữ liệu riêng tư/shared response tùy tiện. Bảo vệ session và dữ liệu khi offline.

**Verify:** Network waterfall, bundle analyzer, cache-control test, reload/slow network, logout và stale data.

### PERF-004 — SHOULD — SEO có phạm vi

Chỉ public content cần index mới áp dụng SEO: title, canonical, crawl/index, structured data đúng nội dung và accessibility. Private app không cần điểm SEO 100; noindex không thay authorization. llms.txt tùy consumer thật; Google Search không dùng nó như tín hiệu xếp hạng.

**Verify:** Kiểm tra URL public/indexability, structured data, sitemap khi dùng; private route yêu cầu auth thật. Xem [Google AI search guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide).



[Quay về Rulebook](../RULEBOOK.md)
