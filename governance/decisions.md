# Decision log — v2.0 baseline

| ID | Quyết định | Lý do / hệ quả |
|---|---|---|
| ADR-001 | Core + profiles; không một bộ số cho mọi app | Hỗ trợ consumer/enterprise/POS/AI; owner chọn scope |
| ADR-002 | DTCG 2025.10 subset sRGB, explicit type/description, simple aliases | Dễ validate không dependency; không claim full resolver module; JSON layers được merge bằng generator |
| ADR-003 | Theme overlay semantic, density độc lập | Runtime CSS aliases, contrast test; không sửa primitive theo theme |
| ADR-004 | CSS name mới `--ds-*` | Breaking change có migration; divider khác control |
| ADR-005 | Giữ archive nguyên văn | Truy vết; không normative, không re-verify nguồn cộng đồng |
| ADR-006 | Demo synthetic, offline, không production backend | Smoke test hữu hạn, không security/accessibility certification |
| ADR-007 | Profile và thresholds là default nội bộ | Cần pilot với user/real data trước production |

Dùng [decision template](../templates/decision.md) cho quyết định tiếp theo.

## v3.0 RC — 11 quyết định mặc định

Quyết định thiết kế của tác giả trong phạm vi người dùng giao triển khai; không thay thế phê duyệt CTO/owner về license, security hay rollout thực tế.

| ID | Quyết định | Giới hạn / việc cần duyệt |
|---|---|---|
| ADR-101 | Web-first: marketing/e-commerce/booking, SaaS/ERP/CRM; native guidance | POS/native implementation chưa được xác nhận |
| ADR-102 | Source, thin consumer, evidence tách riêng, version + SHA-256 | Không publish registry; quyền phân phối cần owner xác nhận |
| ADR-103 | Python explicit UTF-8, CSS AST tinycss2, JSON Schema, Playwright/Node syntax; optional Stylelint/ESLint | Npm registry không dùng được trong môi trường test; preset chưa execute; lock transitive và supply-chain review pending |
| ADR-104 | Apache-2.0 cho toàn repository, do owner chọn 2026-12-14 (`LICENSE`, `NOTICE`, `LICENSE-NOTICE.md`) | Owner xác nhận là tác giả tài liệu v1.2/v2.0; hình minh họa v1.2 chưa đưa vào bản phát hành (chờ xác nhận nguồn gốc); dependency giữ license riêng, cần SBOM khi phát hành ra ngoài |
| ADR-105 | Markdown canonical multiline + metadata + generated index | Manual applicability/passWhen review tiếp; không coi mọi rule tự động enforce được |
| ADR-106 | Chromium Linux làm local executed baseline; CI OS matrix là mẫu | Windows/macOS/Safari/Firefox/AT và browser zoom thật NOT RUN |
| ADR-107 | Hai brand minh họa, light/dark, 3 density; scope full tuple và explicit portal/reset | Không nhận bất kỳ override tenant ngoài catalog chưa kiểm |
| ADR-108 | WCAG 2.2 normative; APCA bổ sung tùy chọn | Không tuyên bố APCA conformance, threshold phải theo type/context |
| ADR-109 | Guidance tiếng Việt, API/code English | Chưa review toàn bộ bản dịch cũ; không hứa bilingual hoàn chỉnh |
| ADR-110 | Breaking change dùng v3.0.0-rc.1; chưa production | Chỉ promote sau release gates và version migration thực |
| ADR-111 | Standard mặc định, lite cho marketing, strict cho critical systems; controlled pilot trước rollout | Tier không miễn MUST; deeper evidence do owner phê duyệt; independent audit và pilot thực chưa chạy |
