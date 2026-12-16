# Frontend architecture · Từ cây thư mục đến nơi cần sửa

Câu hỏi kiểm chứng: **đổi màu hoặc hành vi ở đâu để đúng tất cả nơi dùng, mà không làm đổi nơi khác?**
Bắt đầu từ luồng người dùng và lần tới nguồn, không bắt đầu bằng danh sách thư mục “chuẩn”.

## Đọc đúng thước đo

| Căn cứ | Cách dùng |
|---|---|
| Cơ chế của nền tảng | Xác nhận đúng framework, phiên bản, router, môi trường build và cấu hình đang dùng; xem nguồn bên dưới. Không biến ví dụ của một công cụ thành chuẩn ngành. |
| Thực hành kỹ thuật | ARC-001…006 là **SHOULD**, rà thủ công cho web UI. Đánh giá khả năng thay đổi, tái sử dụng và kiểm thử; nêu chi phí và phản ví dụ. Tên, số tầng, số dòng, số lần dùng không tự quyết định chất lượng. |
| Chính sách dự án | Chỉ gọi một giới hạn kiến trúc là **MUST của dự án** khi có quy định được thông qua: dẫn nguồn, phạm vi, ngoại lệ, chủ sở hữu và hạn nếu có. Việc liệt kê `projectRules` không có nghĩa CLI đã kiểm. Áp dụng thứ tự [ưu tiên](../governance/exceptions.md); không hạ sàn bảo mật, trợ năng, pháp luật hoặc chính sách Host. |

### ARC-001 — SHOULD — Bản đồ sở hữu

Lập cây **thực tế** theo app: route/entry → layout/template → feature hoặc section → component → style/token. Gắn từng lớp với trách nhiệm, nơi khai báo, nơi dùng, chủ sở hữu nếu biết và phần còn thiếu. Route có thể ghép UI, nạp dữ liệu và nối môi trường theo framework. Đặt helper, state, test và style riêng gần tính năng; tách khi có hợp đồng độc lập hoặc lý do thay đổi khác nhau. Một trang nhỏ không cần đủ tầng. Tệp dài chỉ là tín hiệu để kiểm tra trách nhiệm, không tự thành lỗi.

**Verify:** Chọn một thay đổi cụ thể. Dẫn `file:line` từ điểm vào tới nơi sửa, liệt kê các nơi chịu ảnh hưởng và phần chưa lần được; so cây hiện tại với phương án tối thiểu hoặc giải thích vì sao giữ nguyên.

### ARC-002 — SHOULD — Chiều phụ thuộc

Mũi tên là **bên import → bên được import**, không phải chiều dữ liệu. Điểm ghép app có thể nối feature với adapter; feature dùng UI nền và hợp đồng dữ liệu. UI dùng chung nên nhận dữ liệu, slot hoặc callback thay vì biết router, store, quyền, API hay biến môi trường **của một app**. Tách adapter khi cần, không cấm API nền tảng mà component cần. Phân biệt dùng chung trong một miền với dùng chung toàn sản phẩm. Kiểm tra ranh giới client/server trước khi kết luận có dữ liệu đi qua.

**Verify:** Lần một cạnh đúng và mọi cạnh nghi đảo chiều trong mẫu tới đích cuối; ghi nguồn → đích, runtime/kiểu, lý do, tác động và cách đảo bằng props/adapter nếu hợp lý. Không kết luận rò dữ liệu từ tên thư mục.

### ARC-003 — SHOULD — API công khai và vòng phụ thuộc

Tại ranh giới module/package, ưu tiên entry point được công bố. Đối chiếu `exports`, điều kiện môi trường, tài liệu API hoặc quy ước nội bộ; đường dẫn dài không nhất thiết là deep import sai. Đọc alias của compiler **và** bundler, workspace và các re-export qua barrel. Tách `import type` bị xóa khi biên dịch, import runtime tĩnh, side effect, nạp động và test. Kiểm tra vòng bằng chuỗi cạnh khép kín, không đánh đồng vòng kiểu với lỗi khởi tạo.

**Verify:** Ghi specifier, cấu hình phân giải, từng bước re-export và đích thực. Ví dụ `@org/ui/button` hợp lệ nếu được export; `@org/ui/src/x` chỉ là nghi vấn khi chưa biết hợp đồng. Với vòng A → B → A, ghi dòng của cả hai cạnh và tác động thực tế; alias chưa giải hoặc `import(expr)` chưa biết đích là khoảng trống, không phải PASS.

### ARC-004 — SHOULD — Dùng chung theo hành vi

So sánh ít nhất hai nơi dùng nếu có: cấu trúc, nội dung, tương tác, focus, bàn phím, trạng thái, quyền và nền tảng. Chia sẻ primitive nếu vai trò tương tác giống nhau; layout/template giữ khung, slot và nhịp dàn trang lặp lại, feature giữ nghiệp vụ và dữ liệu. Hai nút “Tiếp tục” giống nhau có thể dùng cùng Button nhưng không nên buộc thanh toán và đăng ký chung một workflow. Một chuỗi cờ theo tên app thường báo hiệu nên tách wrapper, không phải thêm biến thể.

**Verify:** Ghi cặp nơi dùng, phần chung/khác và hợp đồng đề xuất; chỉ ra thay đổi nào lan tới đâu, kiểm tra cả nơi cần giữ khác. Nếu chỉ có một nơi dùng, cân nhắc giữ tại chỗ thay vì tạo abstraction dự phòng.

### ARC-005 — SHOULD — Truy nguồn giao diện

Lần giá trị hiển thị ngược qua CSS cascade, theme, biến thể component và semantic token tới nguồn được duyệt ([FND-001](foundations.md)). Phân biệt override có chủ ý, literal lặp, bản sinh tự động và nguồn thật; không sửa file sinh để chữa triệu chứng. Việc dùng một giá trị màu hôm nay không đủ để gộp hai vai trò có thể đổi độc lập, ví dụ thương hiệu và cảnh báo.

**Verify:** Với một thay đổi giả định của màu hành động, chỉ ra token và các consumer dự kiến đổi/không đổi, override làm đứt chuỗi, theme và trạng thái cần so. Tách dự đoán từ mã khỏi bằng chứng trình duyệt; không sửa token trong audit.

### ARC-006 — SHOULD — Đồng nhất Shell, Hệ mặt phẳng và Nhận diện liên App

- **Shell Parity:** Mọi route trong cùng một `appScope` nên dùng chung một Shell (`<header>`/`<nav>`/`<footer>`) và giữ cùng vị trí cho các điều khiển toàn cục (chuyển theme Light/Dark, đăng nhập, tìm kiếm). Việc ẩn hoặc thay shell chung (ví dụ `:has(...) > .site-header { display: none }`) phải là ngoại lệ thiết kế được ghi rõ lý do (như `/login`), không làm ngầm trong CSS của từng feature.
- **Template & Surface Parity:** Các trang cùng loại trong một `appScope` dùng chung thang mở đầu (`PageHero`), một hệ mặt phẳng thẻ (`Card / Surface` mặc định + tối đa 1–2 biến thể có mục đích rõ như highlight/callout) và một độ rộng khung nội dung chuẩn.
- **Role-to-Surface Discipline:** Không dùng màu trạng thái (`status-success-bg`) hoặc màu vùng chọn (`selection-bg`) làm màu nền thẻ marketing tùy tiện giữa các trang mà không ghi rõ vai trò trong Design System của app.
- **Cross-App Brand Coherence (Monorepo nhiều app):** Khi ≥ 2 `appScope` dùng chung `brand`, tách rõ phần được phép khác (mật độ `comfortable` so với `compact`, bố cục marketing so với workspace nhiều cột) và phần nên nhất quán (logo mark, tên sản phẩm từ gói brand dùng chung, bảng màu thương hiệu, quy ước trạng thái thành công/cảnh báo/lỗi).

**Verify:** Đối chiếu ảnh chụp đặt cạnh nhau của ≥ 2 route đại diện ở cùng bộ viewport (`1280×800` và `375×812`, Light/Dark nếu hỗ trợ) trên 5 trục: Header/Footer, `PageHero`, `Card/Surface`, mật độ chữ/`max-width`, và vị trí nút/điều khiển toàn cục. Nếu không thể render trình duyệt, ghi rõ `Visual Cross-Route Consistency: NOT_RUN` ngay đầu báo cáo.

## Mẫu tham chiếu, không phải scaffold

- **Next.js App Router:** `app/(shop)/layout.tsx` dùng chung khung; `app/(shop)/cart/page.tsx` ghép `_components/Cart.tsx` với dữ liệu. Đặt logic riêng gần route là hợp lệ. Kiểm tra biên `'use client'` theo đồ thị module; truyền Server Component dưới dạng slot khác với import trực tiếp module server từ client.
- **React/Vite:** ví dụ `src/main.tsx` → router của app → `features/cart/Cart.tsx` → `ui/Button.tsx`. Nếu không có router, bắt đầu từ nơi mount. Không yêu cầu đổi `views` thành `features` hoặc tạo package chỉ vì dùng Vite.
- **Nhiều app:** `apps/shop` và `apps/admin` có thể cùng dùng `packages/ui` và `packages/tokens` qua API công khai. Nếu hợp đồng và lịch phát hành khác nhau, chia sẻ token/primitive trước, giữ template riêng. Không giả định mọi thư mục trong workspace có cùng chính sách.

## Báo cáo chỉ đọc

1. Ghi pin, app, phạm vi được phép, mẫu/độ phủ (đã đọc/tổng nếu biết), chiến lược chọn mẫu và loại trừ. Tách code sản phẩm, test/fixture, generated, vendor và legacy. Kiểm điểm tiếp giáp nếu code thật phụ thuộc chúng. Không chạy cấu hình hay script không tin cậy để giải alias.
2. Vẽ cây và bảng cạnh. Phân biệt **đã quan sát** (thủ công hoặc công cụ + lệnh, phiên bản, phạm vi và kết quả), **suy luận** và **chưa biết**. `uxui verify` không chấm tự động ARC. Đánh dấu `NOT_RUN` cho phần thiếu bằng chứng, `N/A` kèm lý do nếu không có web UI; không suy rộng mẫu thành PASS toàn repo.
3. Theo EXC-003: P0 cho tác hại nghiêm trọng có bằng chứng, P1 cho luồng quan trọng bị cản trở hoặc vi phạm MUST, P2 cho khuyến nghị SHOULD. Tách độ tin cậy khỏi mức ảnh hưởng. Không xếp P0 chỉ vì sai tên thư mục. Nêu cả điểm tốt, chi phí đổi, lựa chọn giữ nguyên và việc ngoài phạm vi.

Ví dụ giả lập, không phải kết quả kiểm repo:

| Luồng / nơi sửa | Bằng chứng và loại | Căn cứ / kết luận | Khuyến nghị và kiểm lại |
|---|---|---|---|
| Checkout → Payment → Button | `checkout/page.tsx:8` → `Payment.tsx:14` → `ui/Button.tsx:3` → `checkout/store.ts:7`; runtime, đọc tay. Hai app dùng Button. | ARC-002, SHOULD, P2: Button phụ thuộc store checkout nên app còn lại phải dựng store. | Nhận `onPress`; nối store ở Payment. So cả hai app khi pending và lỗi; giữ quyền xử lý ở feature. |
| Theme → Button | `theme.css:9` → `button.css:4`; `promo.css:18` ghi đè. Đọc tay, chưa render. | ARC-005, P2: chưa biết override là ngoại lệ hay lệch màu. | Xác nhận với chủ theme trước khi gỡ; Light/Dark và focus: NOT_RUN. |

Với repo cũ, ưu tiên điểm dùng chung có tác động cao. Đề xuất trình tự: chốt hợp đồng và test đặc trưng → thêm entry tương thích → chuyển từng consumer → so hành vi và giao diện → bỏ đường cũ khi không còn nơi dùng. Nêu cách quay lại từng bước. Nếu dự án yêu cầu Visual Acceptance Matrix, liệt kê từng màn hình × trạng thái tab/modal/sidebar × viewport × theme với bằng chứng hoặc khoảng trống. Không tự di chuyển file, cài công cụ hay sửa cấu hình khi audit.

## Nguồn và giới hạn

- [Next.js: tổ chức dự án](https://nextjs.org/docs/app/getting-started/project-structure) và [ranh giới server/client](https://nextjs.org/docs/app/getting-started/server-and-client-components): quy ước App Router và khả năng đặt chung file; không bắt buộc cây tầng ở trên.
- [Node.js: package entry points](https://nodejs.org/api/packages.html#package-entry-points): subpath và conditional exports; không phải hàng rào an ninh. [TypeScript: modules](https://www.typescriptlang.org/docs/handbook/modules/reference.html): type-only import và `paths`; alias kiểu không tự viết lại đường dẫn runtime.
- [Nx: module boundaries](https://nx.dev/docs/features/enforce-module-boundaries): ví dụ ràng buộc theo tag dự án. [ESLint: no-restricted-imports](https://eslint.org/docs/latest/rules/no-restricted-imports): phạm vi import tĩnh, không phải bằng chứng toàn đồ thị. Hai công cụ là ví dụ, không phải phụ thuộc bắt buộc.

[Quay về Rulebook](../RULEBOOK.md)
