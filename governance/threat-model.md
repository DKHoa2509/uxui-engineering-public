# Threat model — tooling và supply chain (RC)

| Trust boundary | Threat | Control / evidence | Residual risk |
|---|---|---|---|
| Source author → generated package | Sửa token/contract/index đồng thời để vượt gate | Source review, required coverage, deterministic build, V-01..05, V-12, V-16 | Hash không thay chữ ký hay code review; tác giả độc hại có thể sửa checker |
| Distribution → consumer | Thay artifact, symlink/path traversal, drift | External pin, exact file manifest, staged install, V-15 | Digest phải đến từ kênh tin cậy. Bản phát hành có SBOM (CycloneDX) và chứng thực nguồn gốc của GitHub (`gh attestation verify`) khi ghi chú phát hành nói vậy; không có chữ ký riêng của tác giả, chưa lên kho gói |
| Authored docs/SVG → renderer | Active XML, external resource, broken links | Allowlist XML parser, Markdown AST + local reference checks, V-06/07 | Không sanitizer tổng quát cho HTML/SVG bên ngoài; không render untrusted SVG |
| Fixture → headless browser | Inline boundary, remote requests | Trusted local fixture only, Base64 resource attributes, CSP, network interception, V-08 | Browser emulation không phải sandbox cho mã untrusted; không cấp secret, chạy disposable environment |
| Consumer source → lint | Omit roots, CSS bypass, unsupported syntax | Explicit roots, syntax parser, fail on unsupported framework/empty scan, V-04/05/18 | HTML, CSS và JSX/TSX/JS được đọc; chỗ không đọc được là `PARTIAL` hoặc `UNSUPPORTED` (Vue, Svelte, Astro, MDX, tệp mẫu). `innerHTML`, `el.style` không được nhận ra: cần người xem |
| Evidence → promotion | Missing/stale/altered job | Report digest and run timestamp binding, V-19 | Báo cáo kiểm không được ký; độc lập audit/owner approval cần ngoài local suite |

Các ứng dụng mẫu không có backend, auth server, thanh toán, dữ liệu khách hàng hoặc gửi AI thật. Không đưa chúng vào production hoặc coi static security rules là security test của dịch vụ. Chạy CI với quyền tối thiểu, không cấp secrets cho PR không tin cậy; kiểm dependency và license trước external distribution.
