# AI-storytelling · Sổ tay điều phối

Giải nén tại Git root để có docs/campaigns/README.md. Nếu công cụ tạo thêm thư mục mang tên ZIP, chuyển đúng thư mục docs/campaigns vào repo. Không ghi đè phiên bản đã chỉnh. Đây là bộ tài liệu, không có tác vụ tự khởi động. Có thể dùng ngay trong checkout chứa thư mục này. Muốn dùng ở mọi worktree, đưa riêng docs/campaigns qua PR tài liệu theo quy trình repo.

## Gửi cho Gemini Neon Orchestrator

Dán một dòng trong cửa sổ chat của agent. Các từ in hoa là chỉ dẫn cho agent, không phải lệnh PowerShell.

- Đọc docs/campaigns/START.md và thực hiện STATUS.
- Đọc docs/campaigns/START.md và thực hiện RUN PILOT.
- Đọc docs/campaigns/START.md và thực hiện RESUME.
- Đọc docs/campaigns/START.md và thực hiện NEXT.
- Đọc docs/campaigns/START.md và thực hiện REVIEW PILOT.
- Đọc docs/campaigns/START.md và thực hiện PLAN cho yêu cầu sau, chỉ soạn kế hoạch tại chỗ. Mục tiêu của tôi là cải thiện thao tác so sánh hai revision trong Studio.

Nếu phiên mới đang ở worktree không chứa bộ này, mở checkout đã giải nén hoặc đưa cho agent đường dẫn tuyệt đối tới START.md. Không cần tải prompt mới cho từng đợt.

## Đọc theo nhu cầu

- [Điều phối và quyền](START.md) · [Kiến trúc repo](ARCHITECTURE_VI.md) · [Danh sách công việc](QUEUE.json)
- [Sửa pilot](plans/01-P1-01-F1.md) → [Tích hợp](plans/02-P1-02.md) → [Thử trình duyệt](plans/03-P1-03A.md). Ba việc này tạo nhóm PILOT.
- [R0 và tích hợp](plans/04-R0.md) · [R1 tập đầu](plans/05-R1.md) · [R2 nghe thử](plans/06-R2.md) · [R3 cải tiến](plans/07-R3.md)
- [R4 thử 60 phút](plans/08-R4.md) · [R5 mở rộng](plans/09-R5.md) · [Chuẩn bị API offline](plans/10-API-PREP.md) · [Kiểm tra Judge](plans/11-JUDGE.md)
- [Quản trị bằng chứng QA-01](EVIDENCE_GOVERNANCE.md) · [Khắc phục PILOT](plans/12-P1-03A-F1.md) · [Kế hoạch QA-01](plans/13-QA-01.md)
- [Mẫu tác vụ](templates/TASK.md) · [Mẫu bàn giao](templates/HANDOFF.md) · [Mẫu trạng thái](templates/STATE.json)

## Cách vận hành lâu dài

Chỉ danh sách việc và đặc tả dùng chung được đề xuất theo dõi bằng Git. Giữ kết quả, log, dữ liệu nguồn và thông tin phê duyệt ngoài docs/. Không sao chép các đặc tả nghiên cứu riêng cũ vào Git. Không thay đổi AGENTS.md khi cài. Nếu muốn tự phát hiện, đề xuất qua review riêng đúng một dòng trong hướng dẫn agent của repo, yêu cầu đọc docs/campaigns/START.md khi người dùng gọi tên chiến dịch. Không tự động chạy hàng đợi chỉ vì mở repo.

Mã P1 là tên gói kỹ thuật phục vụ R0. Các mốc R0–R5 theo roadmap. Bộ này không thay đổi quyết định dự án, không tự đánh dấu mốc đã qua và không cấp quyền chi tiền.
