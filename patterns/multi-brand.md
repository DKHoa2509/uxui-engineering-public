# Multi-brand và white-label

Áp dụng theo profile và feature scope, không ép mọi repo triển khai pattern này.

### BRD-001 — MUST — Override giới hạn và scope rõ

Brand chỉ override token trong vùng cho phép; semantic và component giữ vai trò. Scope runtime phải khai báo đủ brand/theme/density (explicit tuple), kể cả portal render ngoài parent. Không trộn tenant branding với authorization.

**Verify:** Build mọi tổ hợp công bố; test nested reset/sibling, alias parity và portal scope; mọi required contrast pair đạt.

### BRD-002 — SHOULD — Brand lifecycle

Quản lý brand manifest, owner, logo/font quyền sử dụng, version và rollback; thay palette không được tự đổi nghiệp vụ hoặc bỏ focus.

**Verify:** Test brand khác default, reload/cache, rollback và compare screenshot per theme.

[Quay về Rulebook](../RULEBOOK.md)
