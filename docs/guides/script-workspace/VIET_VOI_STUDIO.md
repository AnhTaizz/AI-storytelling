# Viết và biên tập trong Studio

Giao diện Phase 11B-UX ưu tiên lời dẫn và bằng chứng nguồn. Việc nghiệm thu cá nhân
của owner vẫn còn chờ. [Cách mở/dừng và sao lưu](QUICK_START.md) không đổi; không
nâng cấp hoặc mở thử thư viện thật khi chưa được phép. Các bản RC ghim trước vẫn
có giao diện cũ, không tự cập nhật theo nhánh UX này.

## Chọn việc cần làm

- **Thư viện truyện:** tìm truyện, tạo truyện có hướng dẫn, quản lý mùa/tập, lập
  danh mục và nhập/xuất hàng loạt. Mã nguồn cố định nằm trong phần danh tính nâng cao.
- **Nguyên tác:** nhập chương, đọc và tìm nguồn, chọn đúng bản nguồn cho tập.
  Lần mở đầu có thể đọc ngay bản đã ghim; không tự đổi sang bản mới hơn.
- **Thế giới truyện:** tab nhân vật/cách đọc và tab sự kiện/bằng chứng từ Brief.
  Chọn rõ bộ nguồn và chương cuối được biết. Nhập ngoài chưa phải sự thật đã xác minh.
- **Viết với AI:** chuẩn bị tác vụ, nhận phản hồi ngoài ứng dụng, đọc và so sánh.
- **Bản thảo:** sửa lời dẫn từng đoạn, lưu bản mới, xem lịch sử và khôi phục.
- **Duyệt chất lượng:** kiểm tra đúng bản đã lưu, đọc phát hiện và ghi phiếu thủ công.
- **Xuất bản thảo:** ghim bản sản xuất, ghi tiến độ thủ công và tạo gói bàn giao.

Thanh chọn truyện/mùa/tập ở phía trên luôn xác định đích đang làm việc. Chuyển
không gian giữ nguyên nháp, tệp và preview. Đổi tập khi có thay đổi chưa lưu sẽ hỏi;
hủy hoặc tải lỗi giữ lựa chọn và nội dung cũ.

Tên file, chương, ngày tạo và tên truyện/tập là nhãn chính. Nếu trùng tên, Studio
thêm **bản ghi 1/2…**; bản thảo dùng **Bản lưu 1/2…**, nguồn dùng **bản nguồn 1/2…**.
Đây là số thứ tự cục bộ trong danh mục đang xem, có thể khác ở danh mục/trang khác;
không phải mã database, thứ tự thử nghiệm hay bằng chứng hai bản có cùng danh tính.
Chọn bản dựa vào tên, phạm vi và nội dung. Studio vẫn gửi đúng ID gốc bên trong.

Mở **Danh tính…**, **Danh tính input và revision quy tắc**, hoặc chi tiết tương ứng
để xem nguyên ID, SHA-256, binding nguồn và provenance. Các mục này mặc định thu gọn.
Báo lỗi có định danh kỹ thuật giữ nguyên nội dung đầy đủ ở **Chi tiết lỗi**; dòng
thông báo chính vẫn nêu nguyên nhân/phạm vi để xử lý. Thông tin nguồn, cảnh báo thiếu
bằng chứng và query/engine truy xuất không bị bỏ đi.

File ZIP/JSON/TXT và manifest xuất ra giữ nguyên hợp đồng tương thích, byte, tên
artifact và checksum; thay nhãn giao diện không đổi nội dung gói hay bản ghim.

![Bản thảo mặc định với dữ liệu tiếng Việt tổng hợp](screenshots/phase11b-ux/manuscript.png)

## Làm việc với lời dẫn

Mở Studio sẽ vào **Bản thảo**. Nhấn mục lục bên trái để đến một đoạn. Sửa xong dùng
**Lưu bản mới** hoặc Ctrl+S. Mỗi lần lưu tạo phiên bản mới, giữ bản cha và bản gốc.
Thống kê thời lượng là ước tính; tốc độ đọc chỉnh trong Cài đặt.

**Chế độ tập trung** thu các bảng phụ. Escape thoát tập trung; Escape lần nữa đóng
bảng ngữ cảnh đang mở. Trên màn hình nhỏ, bảng ngữ cảnh nằm trong luồng trang để
không che các thao tác. Tab bàn phím có viền focus; liên kết đầu trang đi đến bản thảo.

**So sánh & lịch sử** chỉ xuất/khôi phục bản đã tải thành công. Khôi phục tạo một
bản mới. **Xuất đúng bản nháp đã lưu** xuất nội dung đã lưu, không lấy chữ chưa lưu.
Bản sản xuất có điều khiển xuất TXT/JSON riêng trong Xuất bản thảo.

## Viết với AI theo ba bước

1. **Chuẩn bị:** chọn cách viết và độ dài mục tiêu; giọng kể/định dạng/giới hạn nằm
   trong nâng cao. Kiểm tra phạm vi và nguồn, xem trước rồi xác nhận lưu phiên.
2. **Nhận phản hồi:** sao chép prompt hoặc tải TXT/gói input. Bạn tự chọn nơi gửi.
   Chọn đúng phiên đã lưu và tệp phản hồi; kiểm tra rồi xác nhận lưu bản độc lập.
3. **Đọc & so sánh:** chọn 2–6 bản cùng phạm vi. Tên tệp là nhãn; tệp trùng tên có
   số lần nhận để phân biệt. Danh tính/hash đầy đủ nằm trong chi tiết của mỗi thẻ.
   Đưa vào biên tập vẫn cần preview/xác nhận; không tự chọn người thắng hay đổi pin.

Với kịch bản cũ, dùng **Nhập bản cũ — chưa rõ input gốc**. Nếu thực sự có tệp input
gốc, chọn chế độ tương ứng và tự xác nhận xuất xứ. Không dùng prompt dựng lại để
giả làm input đã sinh phản hồi. Provider/model trống vẫn là chưa biết.

Input JSON giữ snapshot và dữ liệu kiểm toán; prompt.txt là prompt đã chuẩn bị để
bạn tự gửi. Không mặc định tải cả ZIP lên một dịch vụ ngoài. Studio chưa xác minh
provider đã dùng dữ liệu, kể cả khi bạn ghi tên model/ngày thực hiện.

## Kiểm tra nguồn và ngữ cảnh

Nút **Nguồn & ngữ cảnh** mở bảng đọc riêng. Chọn rõ loại đang kiểm tra:

- Nguồn đã lưu cho tập hiện tại: kiểm tra revision kỳ vọng, không sửa lựa chọn.
- Bản xem trước hoặc tác vụ đã lưu đang hiển thị: giữ đúng input của phiên đó.
- Kết quả truy xuất: đúng query/engine trả về, chưa tự đi vào một tác vụ.
- Gói bằng chứng đang xem trước/đã mở: giữ đúng snapshot và cutoff của gói.
- Nguồn của báo cáo chất lượng: không giả là input đã dùng để sinh bản lịch sử.

Bảng cho đọc toàn bộ nguồn hiện tại, nguyên tác chương trước hoặc recap được nhập,
nhân vật trong cutoff, các sự kiện/facts/passages và lý do bị bỏ. Nhãn “nguyên tác
chương trước” không đồng nghĩa recap đã sinh. Không có dữ liệu thì nói rõ thiếu;
không bổ sung từ trạng thái mới vào tác vụ cũ.

Kích thước ghi bằng ký tự Unicode và byte UTF-8 của nội dung; prompt đầy đủ đo riêng.
Đây không phải token provider, mức liên quan hay độ tin cậy. Rank/score thật, giới
hạn, locator, revision nguồn, hash và prompt đầy đủ nằm trong phần nâng cao.

Tìm trong bảng chỉ dùng đúng các bản nguồn đã ghim. Đọc một passage có thể mở nguyên
chương gốc mà không đổi đích biên tập. Nguồn gốc và bản chuẩn bị có thể khác bố cục;
hai nhãn đoạn giống nhau không chứng minh cùng một đoạn.

Nếu nguồn thay đổi hoặc đọc lỗi, bảng báo cũ/không tải được và giữ phần đã đọc trước.
Chọn **Đọc lại đúng dữ liệu đã lưu**; nếu revision ở cửa sổ này đã cũ, quay về nguồn
và tải lại sau khi xử lý nháp. Đổi cutoff thành công sẽ ẩn nội dung của phạm vi cũ.
Chỉ dẫn/preview không còn hợp lệ phải được xem lại trước khi xác nhận.

![Tìm đoạn nguồn trong bảng ngữ cảnh, dữ liệu tổng hợp](screenshots/phase11b-ux/context.png)

[Ảnh màn hẹp khi revision nguồn đã cũ](screenshots/phase11b-ux/mobile-stale.png)
minh họa trạng thái cần tải lại, không phải xác nhận dùng nguồn cũ để ghi dữ liệu.

## Khi có lỗi và khi bàn giao

Thông báo nêu lỗi và cách xử lý bằng tiếng Việt; **Chi tiết lỗi** giữ nguyên lỗi
kỹ thuật để điều tra. Mất phản hồi không chứng minh thao tác chưa lưu: kiểm tra
lịch sử trước khi làm lại. Không tự gửi lại yêu cầu ghi.

Chữ NFC/NFD được giữ nguyên trong bản gốc và lời dẫn; không chuyển mã để làm đẹp
giao diện. Nếu còn thấy dấu lệch trên máy owner, giữ tệp gốc và ghi lại font/IME/
zoom đang dùng. Fixture hiện tại chưa tái hiện được mọi trường hợp của owner.

Bản mới hơn không thay pin sản xuất. Duyệt thủ công là ghi nhận của người dùng,
không phải cổng chất lượng M1/M9. Tạo handoff ZIP cần preview/xác nhận; tải lại gói
cũ lấy đúng byte đã lưu. AI-Voice-Studio vẫn nhận TXT/từ điển theo thao tác thủ công
riêng. Studio không gọi TTS, tạo video hoặc xuất bản tự động.

MCP mới có [đặc tả cho PR sau](../../product/MCP_BRIDGE_SPEC_V1.md). Chưa có kết nối
ChatGPT đang chạy. Sao chép/xuất/nhập thủ công vẫn dùng được khi chưa triển khai MCP.

## Ảnh kiểm tra nhãn với dữ liệu tổng hợp

- [Hai candidate trùng tên, vẫn chọn riêng](screenshots/phase11b-ux/identity-candidates.png).
- [Báo cáo đúng candidate, không lộ ID mặc định](screenshots/phase11b-ux/identity-quality.png).
- [Phiếu bộ nhớ và mapping nhân vật](screenshots/phase11b-ux/identity-mapping.png).
- [Nguồn có nhiều bản và kết quả tìm](screenshots/phase11b-ux/identity-source.png).
- [Gói nhớ và tác vụ ngoại tuyến](screenshots/phase11b-ux/identity-package.png).
- [Lịch sử bàn giao đúng bản sản xuất](screenshots/phase11b-ux/identity-handoff.png).
