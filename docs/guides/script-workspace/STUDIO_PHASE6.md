# Phase 6 — Product Integration & UX

Phạm vi đã triển khai để chủ sở hữu nghiệm thu MVP thủ công: hợp nhất năm module
thành AI Storytelling Studio. Bảy mục điều hướng mở không gian thực, dùng lại DOM
và domain logic hiện có; không tạo nguồn dữ liệu hay workflow cạnh tranh.

Base là merge `81b0d19`, cây giống HEAD Phase 5 đã duyệt `17d66b2`;
[post-merge CI 47631388006](https://github.com/AnhTaizz/AI-storytelling/actions/runs/47631388006) PASS.
Nhánh Phase 5 đã được giữ lại đúng reference. Nhánh Phase 6 tách riêng, không sửa
checkout M6, nghiên cứu, artifacts hay thư viện thật của chủ sở hữu.

Không thay schema v5, migration, pin, định danh, original payload, snapshot ZIP,
source revision, cutoff hoặc hợp đồng STORYTELLING_HANDOFF/v1. Endpoint tổng quan
chỉ đọc; đo lời dẫn dùng bộ đếm pipeline hiện có và không ghi văn bản vào thư viện.
Launcher và CLI yêu cầu thư viện tồn tại, trừ khi có `-Create` / `--create` rõ ràng.

## Kiểm tra bằng thư viện tổng hợp

- Toàn bộ các workflow browser Phase 1–5 được giữ, gồm nhập/xuất, Unicode, lineage,
  restore, mùa/tập, pin, nguồn, nhân vật, xung đột tên, preview token, phạm vi chương,
  stale selection và kiểm tra ZIP/checksum độc lập.
- Studio acceptance dùng click chuột qua Chrome DevTools trên control đang hiển thị,
  kiểm tra bảy không gian, bản nháp lời dẫn/metadata/nguồn/nhân vật, tệp đã chọn và
  preview nhập nhân vật/nguồn/bàn giao qua nhiều lần chuyển không gian.
- Hủy và lỗi tải sớm/muộn phải giữ toàn bộ snapshot UI. Sau lỗi, lưu vẫn vào đúng
  tập; lịch sử tập khác giữ nguyên. Khôi phục/lưu nháp không đổi production pin.
- Kịch bản tổng hợp 48 đoạn, khoảng 50 phút ở 220 đơn vị/phút; mục lục đưa focus
  vào đoạn cuối. Nguồn 100 đoạn và editor cuộn độc lập; đọc bản nguồn mới không
  chuyển bộ revision đã ghim.
- 1920×1080, 1366×768 và 390×844: kiểm tra mọi không gian không tràn ngang.
  Kiểm tra Tab/focus, Esc thoát tập trung, giao diện và sidebar/tốc độ còn sau reload.
- CLI/PowerShell được thử bằng đường dẫn có dấu cách và dữ liệu tạm; gõ sai đường
  dẫn không tạo thư viện trống, tạo mới không ghi đè, thư viện v5 không cần migrate.

Chạy các lệnh ở thư mục gốc checkout:

```powershell
python -m tools.ci.run_tests --suite script_workspace
$env:WORKSPACE_PYTHON = "C:\MoiTruong\Scripts\python.exe"
node tests/script_workspace/browser_smoke.mjs .local/studio-screenshots
# Chạy lại với WORKSPACE_MIGRATION = 1, 2, 3, 4 cho thư viện cũ tổng hợp.
python -m tools.ci.check
python -m tools.ci.check --coverage --base origin/main
```

Kết quả tập trung: 50 Python tests PASS; mọi workflow browser Phase 1–5 và Studio
acceptance PASS; cả bốn chế độ migration browser tổng hợp PASS. Ảnh bìa được nạp
và đọc lại từ SQLite; lưới/danh sách đều được kiểm tra bằng click thực trên trình duyệt.
Kiểm tra launcher Windows gồm mở v5, từ chối đường dẫn sai/tạo đè và kết thúc đúng
cây tiến trình thử nghiệm. Trong sandbox hạn chế quyền dừng tiến trình Windows,
chạy kiểm tra native bằng quyền người dùng thông thường; không bỏ assertion.

Hai repository gates đều PASS: 1.495 tests được đếm, không có failure; chín
environment gates đã khai báo do thiếu sáu nhóm phụ thuộc ML tùy chọn và ba fixture
nghiên cứu/private corpus. Không có workspace test nào bị gated hoặc bỏ qua.
Coverage của diff đã commit và GitHub CI được ghi trong PR cùng revision cụ thể.
Ảnh trong hướng dẫn là ảnh render thật của các dữ liệu tổng hợp, không phải mockup.

## Ranh giới nghiệm thu thủ công

Chủ sở hữu vẫn cần đánh giá sự thoải mái khi biên tập dài, bố cục với dữ liệu thực
và kích thước màn hình/cỡ chữ đang dùng. Mọi lần mở hoặc migrate thư viện thật cần
do chủ sở hữu chủ động chọn; triển khai không thực hiện điều đó. Ứng dụng không
thẩm định nội dung truyện, chất lượng giọng hay phê duyệt cổng M1/M9. Chuyển TXT
và cặp từ điển sang AI-Voice-Studio vẫn thủ công; native ZIP importer là việc khác.
Không inference, API trả phí, TTS/GPU, rendering, publication, PFS-03 hay nghiên cứu
mới. DEC-009 giữ nguyên. PR Phase 6 cần review độc lập và không tự merge.
