# API-PREP · Lập kế hoạch kiểm tra API ở chế độ offline

Đọc ../START.md và áp dụng giới hạn chung. Khi được giao đúng phạm vi, thực hiện các bước sau và ghi bằng chứng theo ../templates/HANDOFF.md.

Chỉ kiểm tra sơ đồ đường gọi và dự toán. Không nạp khóa, không gọi mạng provider, không cấp ngân sách. Truy vết guard tới biên transport, kiểm lỗi migration, vượt dự phòng, retry, chi phí chưa biết, đa tiến trình và restart bằng test double. Đếm lượt định gọi, chứng minh không dispatch. Tách token input, cache, reasoning và output theo giả định tránh đếm hai lần. Thiếu giá xác minh thì để biến. Lập đề xuất một smoke test gồm mẫu tổng hợp, trần chi do owner quyết định riêng, stop condition, log khử nhạy cảm, checklist preflight repo. Không biến file kế hoạch thành quyền chạy live.
