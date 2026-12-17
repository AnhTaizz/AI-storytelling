# Kể chuyện tiếng Việt dài với Narrative V5 (tùy chọn)

Đây là mẫu Direct Writer tùy chọn cho [Workbench](WORKBENCH.md), mở rộng cho các tập Light Novel dài (20–30 phút). Mẫu không thay đổi schema `Script/v0`, mẫu mặc định trong Studio hay chuẩn M9.

## Điểm nâng cấp chính của V5

- **Giữ thoại trực tiếp chọn lọc ở các cao trào** (đặc biệt thoại ngoại ngữ kèm lời đánh lạc hướng) để tránh tình trạng nén quá tay thành bản tóm tắt khô khan hoặc tạo ra beat trắng thoại.
- **Tách tiền đề (setup) và cú chốt (punchline)** thành các câu riêng có nhịp nghỉ dễ đọc thành tiếng.
- **Bảo toàn ranh giới tin đồn / phỏng đoán:** mọi tin đồn hoặc lời nghe kể phải giữ nguyên lời quy thuộc, không viết thành sự thật khẳng định.
- **Phân bổ dung lượng thích ứng (Adaptive Allocation):** ưu tiên dung lượng cho tương tác nhân vật chính và cao trào thay vì dàn đều cơ học.
- **Bộ ví dụ tổng hợp đi kèm:** [STYLE_EXAMPLES_V1.md](STYLE_EXAMPLES_V1.md) (hoàn toàn dùng tình huống giả định độc lập, ~4,8 KB).

## Dùng trong Studio Workbench

1. Chọn đúng truyện, tập và phạm vi chương. Trong **Viết với AI**, chọn mẫu Direct Writer tiếng Việt và đầu ra `json`.
2. Mở **Tạo / sửa mẫu · lưu revision bất biến**, đặt tên `Narrative V5 · Kể tuần tự + Ví dụ`.
3. Dán nội dung [NARRATIVE_V5.txt](NARRATIVE_V5.txt) (kèm [STYLE_EXAMPLES_V1.md](STYLE_EXAMPLES_V1.md) nếu muốn tăng độ ổn định giọng kể), giữ chiến lược Direct Writer và bấm **Lưu revision mẫu mới**.
4. Nhập ba mốc độ dài (`minimum`, `target`, `maximum`), xem trước prompt và xác nhận lưu phiên.

## Kiểm tra định lượng cục bộ sau khi sinh kịch bản

Có thể dùng module `tools.script_workspace.narration_metrics` để đo nhanh (không gọi LLM):

- Tổng số đơn vị lời kể, tỷ lệ thoại trực tiếp toàn bài và từng beat, danh sách beat không có thoại trực tiếp.
- Phân bố độ dài câu (trung bình, p90, số câu > 35 từ) và tần suất lặp cụm chuyển ý / tên nhân vật.
- Ước tính thời lượng đọc ở 180, 200 và 220 đơn vị/phút (luôn là ước tính, không thay thế bản đo âm thanh thực tế).
