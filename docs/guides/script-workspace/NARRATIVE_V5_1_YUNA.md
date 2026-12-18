# Narrative V5.1 (Yuna) — Mẫu kể chuyện tiếng Việt dài 200 đơn vị/phút

Đây là mẫu Direct Writer tùy chọn cho [Workbench](WORKBENCH.md), tối ưu cho các tập kể chuyện dài 25–30 phút (mốc tham khảo `5200 / 5800 / 6400` đơn vị ở tốc độ đọc 200 đơn vị/phút). Mẫu không thay đổi schema `Script/v0`, mẫu mặc định trong Studio hay chuẩn M9.

## Điểm bổ sung ở V5.1

- **Rào chắn chính xác mức khẳng định (Claim-level Fidelity):** giữ đủ điều kiện ngoại lệ trong quy định nguồn, không tự thêm tính từ cực đại ngoài nguồn, tránh trùng đại từ ngôi thứ ba khi thuật lại thoại gián tiếp.
- **Sẵn sàng TTS:** cấm kéo dài chữ cái, hạn chế câu quá 35 từ, tránh từ tượng thanh/thuật ngữ ngoại khó đọc thô.
- **Độ dài chuẩn 200 đơn vị/phút:** hỗ trợ rõ cho cả chạy một lượt (20–30 phút) và chạy phân đoạn kèm tóm tắt nối tiếp (~350 từ) cho các tập 45–60 phút.

## Dùng trong Studio Workbench

1. Trong **Viết với AI**, chọn mẫu Direct Writer tiếng Việt và đầu ra `json`.
2. Mở **Tạo / sửa mẫu · lưu revision bất biến**, đặt tên `Narrative V5.1 · Yuna`.
3. Dán nội dung [NARRATIVE_V5_1_YUNA.txt](NARRATIVE_V5_1_YUNA.txt), giữ chiến lược Direct Writer và bấm **Lưu revision mẫu mới**.
4. Nhập mốc `minimum: 5200`, `target: 5800`, `maximum: 6400`, `wpm: 200` (hoặc điều chỉnh theo phạm vi chương thực tế).
