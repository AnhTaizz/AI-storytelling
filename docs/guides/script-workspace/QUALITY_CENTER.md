# Trung tâm chất lượng kịch bản · Phase 9

Mở Studio bằng [hướng dẫn khởi động](README.md), chọn đúng truyện/mùa/tập rồi chọn
**Duyệt chất lượng** ở thanh bên. Đây là công cụ kiểm tra và ghi nhận biên tập thủ công;
không tự viết lại lời dẫn, không chấm điểm AI, không phê duyệt M1/M9.
AI-storytelling dừng ở kịch bản lời dẫn. Voice Studio và ứng dụng video là những
ứng dụng độc lập; bàn giao `STORYTELLING_HANDOFF/v1` hiện có vẫn được giữ nguyên.

Ngưỡng và cấu hình ít dùng được thu gọn. Nút **Nguồn đúng báo cáo đang mở** đọc
snapshot của báo cáo, giữ nhãn cũ/thiếu bằng chứng; không thay bằng nguồn hiện tại.
Xem [hướng dẫn Studio mới](VIET_VOI_STUDIO.md).

## Kiểm tra một input chính xác

1. Nhấn **Tải danh mục**. Chọn **Script Version #…** đã lưu hoặc một **Candidate**
   độc lập của Workbench. Nháp chưa lưu trong editor không được đem kiểm tra; hãy
   lưu thành version nếu muốn kiểm tra chính nháp đó. Kiểm tra candidate không
   đưa candidate vào lịch sử biên tập.
2. Khai báo cả giới hạn tối thiểu/tối đa nếu biết mục tiêu; không biết thì để trống
   cả hai. Tốc độ mặc định 220 đơn vị lời dẫn/phút chỉ là tạm tính và có thể sửa.
   Ngưỡng đoạn ngắn/dài mặc định 8/700 là gợi ý. Thuật ngữ tùy chọn dùng JSON,
   ví dụ `{"smartphone":"điện thoại"}`: chỉ khai báo quy tắc thực sự muốn kiểm tra.
3. Nếu cần đọc nguồn/phản biện, giữ **Ghim lựa chọn nguồn đã lưu**. Chỉ dùng nguồn
   đã lưu của đúng phạm vi; nguồn không có hoặc không khớp sẽ được báo rõ.
   Ngữ cảnh chọn hôm nay không được coi là input đã sinh một phản hồi lịch sử.
4. Nhấn **Kiểm tra và xem trước**, mở phần kết quả rồi đọc danh tính/hash, phạm vi,
   số đơn vị, ước tính thời lượng và cảnh báo. Nhấn **Xác nhận lưu báo cáo bất biến**.
   Nếu head, nguồn, nhân vật hoặc quy tắc đổi sau preview, cần kiểm tra lại.

![Báo cáo và điều tra cùng nguyên văn đã ghim](phase9/phase9-inspection.png)

**Vi phạm quy tắc xác định** chứng minh điều kiện kỹ thuật/chính sách đã khai báo,
ví dụ Script sai schema, lệch beat của plan hoặc có tham chiếu tương lai. Nó không
chứng minh sai ngữ nghĩa. **Gợi ý heuristic** cần tự xác minh: điệp ngữ, trích dẫn Nhật,
đại từ hoặc từ lặp có thể hoàn toàn có chủ ý. **Chưa đủ dữ liệu** không phải chứng
nhận đạt. Số đoạn có liên kết nguồn không đo độ chính xác nội dung.

## Điều tra, ghi nhận và sửa thủ công

Nhấn **Đến đúng đoạn / nguồn** để đọc nguyên văn đã kiểm tra trong ô chỉ đọc cạnh
phát hiện. Vị trí Unicode, đoạn nguồn/locator có sẵn và bằng chứng được giữ theo
đúng report. Không tải bản mới đè lên editor đang sửa. Tham chiếu tương lai hoặc
không xác minh được chỉ hiện cảnh báo, không xuất văn bản/ghi chú tương lai.

Trong **Phiếu thủ công**, mỗi phát hiện có trạng thái **Chưa xử lý / Đã xác nhận
thủ công / Đã bác bỏ / Đã sửa**, cùng bằng chứng, quan sát và đề xuất sửa. Chín
tiêu chí ngữ nghĩa phải do người đọc nguồn đánh giá. **Đã sửa** là ghi nhận của bạn,
bản đã kiểm tra vẫn giữ nguyên. Muốn sửa thật, quay lại Kịch bản và lưu version mới.
Nhấn **Lưu trạng thái và phiếu thủ công**. Nếu cửa sổ khác đã lưu trước, Studio giữ
nháp và từ chối ghi đè; tải/mở lại khi đã giữ riêng ghi chú cần thiết.

![Phiếu ngữ nghĩa thủ công](phase9/phase9-manual-review.png)

## Lịch sử, đối chiếu và xuất

Mở lại báo cáo bằng danh sách **Báo cáo đã lưu**. Sau thay đổi, nhấn **Tải danh mục /
cập nhật trạng thái** để thấy các nhãn head, nguồn, nhân vật hoặc revision quy tắc
đã khác. Báo cáo cũ vẫn thuộc input cũ; không tự chạy lại hoặc đổi nội dung.
Chọn version mới và kiểm tra lại một cách chủ động. Phiếu mới bắt đầu chưa xử lý.

**Đối chiếu phát hiện** chỉ nối trường hợp duy nhất có cùng quy tắc, nội dung đoạn,
vị trí và bằng chứng. Trùng vị trí/nội dung mơ hồ hoặc đổi quy tắc không được coi là
cùng lỗi. Trạng thái cũ chỉ tham khảo, không tự chuyển. **Xuất JSON** giữ snapshot,
hash, bằng chứng, phiếu và nhận xét tham khảo; **Xuất TXT** dùng để đọc/gửi review.
Xuất report không đổi pin sản xuất, script, hoặc ZIP bàn giao đã lưu.

![Đối chiếu lịch sử](phase9/phase9-history.png)

## Chuẩn bị phản biện ngoài ứng dụng

Lưu phiếu trước. Trong phần **Phản biện LLM ngoài ứng dụng**, chọn revision mẫu
review, xem trước rồi lưu run. Cần Script đọc được, nguồn đúng phạm vi và report
chưa cũ. Prompt ghim report/hash, input chính xác, chương, nguồn, glossary, phát hiện,
phiếu đã lưu và revision chỉ dẫn. Studio không gửi prompt hoặc gọi API.

Liên kết nguồn cũng được theo dõi theo **đúng version đã kiểm tra**, độc lập với
lựa chọn bộ nguồn. Thêm liên kết, sửa ghi chú hoặc thay locator/trạng thái phân giải
sẽ hiện **Liên kết nguồn của đúng version đã đổi** sau khi cập nhật trạng thái.
Liên kết thuộc version khác không làm cũ báo cáo này. Bằng chứng và số đoạn có
liên kết trong báo cáo cũ vẫn giữ nguyên; chọn lại đúng version rồi kiểm tra/lưu
báo cáo mới để thấy dữ liệu mới. Báo cáo cũ chưa có fingerprint liên kết ghi rõ
**Liên kết nguồn chưa được ghim**; cần kiểm tra lại trước khi tạo run phản biện.
Không có cập nhật bằng chứng âm thầm trong báo cáo đã lưu.

Trước khi cho xác nhận run phản biện, Studio kiểm tra đúng toàn bộ gói xuất:
`input.json` (có cả prompt trong snapshot), `prompt.txt` riêng và `manifest.json`
kèm checksum. Tổng nội dung các tệp chưa nén phải không quá **8 MiB**. Gói quá lớn
bị chặn trước khi lưu run; giảm nguồn, ghi chú hoặc độ dài chỉ dẫn rồi xem trước
lại. Studio không tự cắt lời dẫn, nguồn, phát hiện hay phiếu thủ công. Run đã xem
trước và xác nhận hợp lệ có thể xuất nguyên gói bằng Workbench như bình thường.

Nhấn **Mở run trong Workbench**, xuất prompt/input rồi tự dùng công cụ ngoài nếu
muốn. Hợp đồng `STUDIO_QUALITY_CRITIQUE/v1` có sẵn trong prompt. Nhập JSON qua ô
phản hồi của đúng run: ID report/hash phải đúng, số đoạn bắt đầu từ 0, excerpt phải
chép nguyên văn đoạn. Sai hợp đồng bị cách ly và vẫn giữ byte gốc. Tải nhận xét về
Quality Center bằng **Tải nhận xét đã nhập**. Mọi nhận xét AI vẫn chỉ tham khảo;
không tự thành sự thật, không tự xác nhận/sửa một phát hiện. Xem [quy tắc và mẫu JSON](../../engineering/STUDIO_QUALITY_RULES_V1.md).

![Chuẩn bị critic trong Workbench](phase9/phase9-offline-critic.png)

## Giới hạn và an toàn thư viện

Chi tiết kiểm tra tối đa 500 đoạn, 4.000 câu phù hợp, 500 phát hiện; nhãn giới hạn
có nghĩa phần còn lại chưa được kiểm tra. Danh mục hiện 200 mục mới nhất, không
xóa lịch sử. Không có kiểm chứng ngữ nghĩa tự động. Hai false positive cố ý trong
[fixture tổng hợp](phase9/synthetic-evidence.json) là điệp ngữ và trích dẫn Nhật,
đều được gắn heuristic. Không dùng các số này như độ chính xác chung.

Phase 9 dùng schema v7, cần chủ thư viện cho phép riêng trước khi nâng từ v6 hoặc
cũ hơn. **Dừng mọi máy chủ cũ trước**, tạo/sử dụng bản sao lưu nhất quán theo
[hướng dẫn migration](README.md#nâng-cấp-thư-viện-lên-schema-v7). Không mở lại v7
bằng checkout cũ. Trong triển khai chỉ dùng thư viện tổng hợp; không mở/nâng thư
viện thật hoặc môi trường nghiệm thu Phase 6. Nghiệm thu trải nghiệm thực tế của
chủ sở hữu vẫn đang chờ; kiểm thử tự động không thay cho việc đó.

![Giao diện nhỏ](phase9/phase9-mobile.png)
