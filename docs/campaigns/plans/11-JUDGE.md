# JUDGE · Rà soát benchmark trước khi dùng Judge

Đọc ../START.md và áp dụng giới hạn chung. Khi được giao đúng phạm vi, thực hiện các bước sau và ghi bằng chứng theo ../templates/HANDOFF.md.

Giữ bộ cũ nguyên trạng. Với dữ liệu phát triển được phép, kiểm trùng, dấu hiệu lộ nhãn và tương quan giữa source, loại lỗi, tên file, thứ tự. Chạy baseline chỉ nhìn ứng viên, không nhìn nguồn. Với mẫu đối chứng mới dùng cùng một câu ứng viên và hai nguồn thật sự khác nghĩa làm đổi nhãn. Không ghi sẵn phán xét vào câu. Chia theo cảnh, giấu gold, đóng băng input và raw predictions độc lập trước tính điểm. Tách ca mơ hồ, tính confusion matrix, precision/recall và ví dụ lỗi. Nếu chỉ đoán theo khuôn cũng đúng hết, gắn FIXTURE_ONLY. Thiếu cách cô lập thì báo EXPLORATORY. Không gọi model trả phí và không chỉnh benchmark khóa.
