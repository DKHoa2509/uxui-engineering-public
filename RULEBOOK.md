# Universal UX/UI Rulebook v4.0.0-alpha.12

**Phiên bản:** 27/12/2026 · Tiếng Việt · Human & AI Ready · Bộ chuẩn tham chiếu áp dụng theo repo.

**Nguyên tắc vàng:** Tokens, not values. Patterns, not inventions. One source of truth, verified by evidence — not by memory.

## 0. Cách dùng

1. Điền design.config.json theo [DESIGN.md](DESIGN.md) theo sản phẩm; chọn một hoặc nhiều profile, chỉ định owner, thiết bị, density, scope accessibility, KPI và budget.
2. Đọc Core và profile/pattern liên quan; kiểm tra contract component, source data, failure paths trước khi thiết kế. Dùng [templates](templates/README.md) cho feature mới.
3. Repo ứng dụng dùng [tokens](tokens/README.md) có sẵn hoặc ánh xạ token riêng qua [Token bridge](governance/token-bridge.md); không sửa `vendor/rulebook/`. Thêm hay đổi brand/theme của Framework chỉ làm trong repo nguồn của Framework: sửa JSON, chạy build/verify, không sửa generated CSS.
4. Triển khai, test và lưu bằng chứng theo [PR](testing/pr-checklist.md), [release](testing/release-checklist.md), [accessibility](testing/accessibility-checklist.md). Chạy package + consumer verifier; repo ứng dụng vẫn phải có E2E, security và accessibility evidence riêng.
5. Nếu xung đột dùng [exceptions](governance/exceptions.md), không tự làm yếu Core MUST.

**MUST** = bắt buộc trong scope; **SHOULD** = mặc định có thể thay bằng quyết định có lý do; **MAY** = tùy chọn. Tất cả điều khoản đánh số ổn định; [rule-index.json](rule-index.json) sinh từ các định nghĩa canonical. Profile thêm điều kiện nghiệp vụ, không viết đè Core. Bản archived không normative.

## 1. Core — tất cả sản phẩm

| Tài liệu | Nội dung |
|---|---|
| [Foundations](core/foundations.md) | Màu, typography, spacing, theme, motion |
| [Accessibility](core/accessibility.md) | WCAG 2.2 AA web và nền tảng native |
| [Components](core/components.md) | API, state, behavior, component contract |
| [Frontend architecture](core/frontend-architecture.md) | Cấu trúc, chiều import, ranh giới module và nguồn UI dùng chung |
| [Interaction](core/interaction.md) | Loading, error, pending, recovery |
| [Responsive](core/responsive.md) | Reflow, device, density, banner/hero sizing |
| [Content](core/content.md) | Sự thật, ngôn ngữ, localization |
| [Performance](core/performance.md) | Field, lab, budget, SEO scope |
| [Security & privacy](core/security-privacy.md) | Quyền, dữ liệu, integrity |
| [UX research](core/research.md) | IA, wireframe, usability, metrics |
| [AI readiness](core/ai-readiness.md) | Handoff người/agent, machine-readable |

## 2. Product Profiles

| Profile | Device / density mặc định | Patterns trọng tâm |
|---|---|---|
| [E-commerce](profiles/ecommerce.md) | Mobile / comfortable | Discovery, checkout, stock, price |
| [Booking & Services](profiles/booking-services.md) | Mobile / comfortable | Slot, confirm, reschedule |
| [SaaS / ERP / CRM](profiles/saas-erp-crm.md) | Desktop / compact | Table, workspace, permission, realtime |
| [Landing & Content](profiles/landing-content.md) | Responsive / comfortable | IA, content, public SEO |
| [Mobile App / POS](profiles/mobile-pos.md) | Touch / touch | Transaction, device, offline |
| [AI-native](profiles/ai-native.md) | Theo profile gốc | Draft, approval, tool, handoff, eval |

Các số 14–16px, 36/44/48px và device ưu tiên là default có điều kiện, không phải chuẩn quốc tế. Repo đa profile đặt scope theo route/workspace; ví dụ public landing và private CRM có budget/SEO khác nhau.

## 3. Patterns

- [Forms](patterns/forms.md), [Feedback states](patterns/feedback-states.md), [Navigation / Search / Filters](patterns/navigation.md)
- [Data table](patterns/data-table.md), [Dashboard](patterns/dashboard.md), [Realtime workspace](patterns/realtime.md)
- [Commerce & Booking](patterns/commerce-booking.md), [Data operations](patterns/data-operations.md), [AI interactions](patterns/ai-interactions.md)

- [Media/banner](patterns/media-banner.md), [Auth/account](patterns/auth-account.md), [Upload](patterns/upload-media.md), [Notifications](patterns/notifications.md), [Print](patterns/print-documents.md), [Multi-brand](patterns/multi-brand.md), [Recovery/locale](patterns/operational-recovery.md), [Native guidance](patterns/native-mobile.md)

## 4. Governance và verify

- [Contribution, versioning, distribution](governance/contribution.md), [Exceptions & release gates](governance/exceptions.md), [Decisions](governance/decisions.md), [Adoption](governance/adoption.md), [Anti-patterns](governance/anti-patterns.md)
- [PR checklist](testing/pr-checklist.md), [Release checklist](testing/release-checklist.md), [Accessibility checklist](testing/accessibility-checklist.md), [Test matrix](testing/test-matrix.md)
- [Release status](RELEASE.md), [Migration map v1→v2](references/migration-map.md), [2.x→3.x](references/migration-v2-v3.md), [Sources](references/SOURCES.md), [Changelog](CHANGELOG.md)

## 5. Asset và giới hạn

Hình SVG là minh họa tham chiếu. Demo và evidence nằm trong source/evidence release riêng, không phải production component. Bản v1.2 và v2.0 được lưu nguyên vẹn trong evidence package, không dùng làm rule hiện hành.
