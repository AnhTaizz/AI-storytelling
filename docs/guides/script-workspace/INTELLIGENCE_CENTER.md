# Trí nhớ truyện · Phase 10

Mở **Thế giới truyện → Sự kiện và bằng chứng** trong Studio. Đây là bàn đọc bộ nhớ và bằng chứng
cục bộ, không phải hệ thống tự hiểu toàn bộ truyện. Không cần API, model hay GPU.
Ứng dụng không tự viết lại kịch bản, xác nhận sự thật hoặc đồng bộ vào bộ nhớ pipeline.

[Bảng ngữ cảnh](VIET_VOI_STUDIO.md) đọc đúng kết quả truy xuất hoặc gói đang mở;
query và engine thật được hiển thị, rank/score và binding nằm trong nâng cao.

## Nhập và chọn bộ nhớ

1. Trong **Nguyên tác**, nhập đúng các chương vào bộ nguồn/edition và lưu các
   revision chính xác cho tập. Trong **Trí nhớ truyện**, tải metadata, chọn bộ nguồn
   và chương cuối được biết rồi nhấn **Áp dụng phạm vi**.
2. Mở phần nhập, chọn tối đa 25 JSON mỗi lô: Chapter Story Brief v0 hoặc wrapper
   `story_memory/v0`. Chọn riêng revision nguồn và loại byte **gốc** hoặc **đã
   chuẩn bị** cho từng tệp. Nút đề xuất chỉ điền khi đúng một revision khớp chương
   và hash; vẫn cần bạn kiểm tra edition/stream.
3. `source_version` phải là SHA-256 của đúng byte input M3 ban đầu. Không lấy
   hash Brief, fingerprint setup, corpus hay bản chuẩn bị thay thế. Với Brief trần,
   chỉ điền hash khi có metadata gốc; chưa biết thì để trống. Hash không khớp bị từ
   chối. Thiếu metadata nguồn giữ artifact **chưa xác minh**, không đưa vào delivery.
4. Đọc báo cáo binding rồi xác nhận. Byte gốc/BOM/xuống dòng và SHA-256 được giữ
   nguyên; có nút tải lại nguyên artifact. Nhập lại cùng tên tệp, byte và binding không tạo
   bản trùng. Hai Brief khác nhau cùng chương là hai bản độc lập: chọn rõ một bản
   mỗi chương, không tự gộp hoặc mặc định lấy bản mới nhất.

![Xem trước binding nguồn](screenshots/phase10/intelligence-import.png)

Đổi truyện/tập hoặc phạm vi hỏi trước khi bỏ biểu mẫu chưa lưu. Hủy hoặc tải lỗi
giữ lại phạm vi cũ, tệp đã chọn, bản xem trước và ghi chú. Chỉ đổi trang Studio không
xóa lời dẫn, metadata hay bản xem trước trong Workbench/Nguyên tác/Chất lượng.
Sau khi đổi phạm vi thành công, chọn lại tệp và xem trước trong phạm vi mới.

## Đọc sự kiện, nhân vật và quan hệ

Đánh dấu artifact rồi chọn **Xem các bản đã chọn**. Lọc loại mục, trạng thái hoặc
nhân vật. Mỗi mục giữ mã gắn với đúng artifact, chương, nhãn EXPLICIT/REPORTED/
APPEARANCE/UNKNOWN và passage nguồn. Nhấn **Đọc passage** để đối chiếu ngay trong
cột chỉ đọc. Đúng locator không chứng minh diễn giải đúng. Thứ tự kể theo chương
không phải thứ tự thời gian thực, nhất là hồi tưởng.

**Phiếu mục này** cho phép ghi quan sát, cần kiểm tra/tranh luận/đã đọc và đánh dấu
callback, mạch mở hoặc gợi mở khả dĩ. Đây là ghi chú thủ công; không suy ra quan hệ
nhân quả. Mapping nhân vật phải chọn mã Nhân vật rõ ràng; alias trùng không tự gộp.
Tên, đại từ và facts đã xác nhận trong Nhân vật không bị sửa. Lịch sử quan hệ giữ
các quan sát theo chương, không thay hết bằng trạng thái cuối.

Phiếu gắn với cutoff hiện tại. Ghi chú sau không xuất hiện trong cửa sổ sớm hơn;
không thể hạ cutoff rồi sửa một phiếu đã biết đến chương sau. Nếu cửa sổ khác đã
lưu, bản nháp được giữ và yêu cầu tải lại thay vì ghi đè revision mới.

![Timeline và bằng chứng](screenshots/phase10/intelligence-timeline.png)

## Truy xuất và lưu gói ngữ cảnh

Nhập câu hỏi/tên rồi chọn baseline lexical BM25 hoặc dossier tên. Baseline cần đủ
một Brief đã xác minh cho **mọi chương 1..cutoff**. Chương thiếu báo lỗi, không được
điền giả. Khớp từ khác ngôn ngữ có giới hạn. Rank/điểm BM25 là kết quả thực, không
phải xác suất đúng. Dossier không có rank/score. Tín hiệu đầy đủ bằng chứng chỉ là
tham khảo; bị thiếu passage do budget được báo rõ, không cắt nửa đoạn trong im lặng.

![Kiểm tra truy xuất và budget](screenshots/phase10/intelligence-retrieval.png)

Chọn ghim nguồn tập hiện tại nếu cần: cutoff phải đúng chương cuối tập và bộ nguồn
phải khớp lựa chọn đã lưu. Gói tách nguồn hiện tại đầy đủ khỏi recap lịch sử,
evidence truy xuất, cấu hình và ghi chú. Đọc bản xem trước rồi xác nhận lưu snapshot.
Ô **Tôi đã đọc/duyệt lựa chọn** không xác nhận sự thật, sản xuất hay M1/M9.

Nếu bộ nhớ và nguồn đã chọn cùng chứa một chương, chúng phải trỏ đến **cùng mã
document và cùng revision nguồn**, kể cả chương lịch sử. Khác revision sẽ bị từ chối
trước khi lưu gói/tạo run; thông báo ghi chương và hai mã revision. Hãy chủ động chọn
lại revision nguồn tương thích hoặc một Brief phù hợp. Ứng dụng không tự gắn lại,
tái sinh hay thay Brief cũ. Vẫn có thể đọc bộ nhớ độc lập và tải gói lịch sử.

Cùng revision có thể có byte **gốc** và **đã chuẩn bị** khác hash, cách chia đoạn
khác nhau. Điều này được phép khi binding khai báo đúng loại byte. Nhãn như `2.1`
chỉ có nghĩa trong đúng document/revision/loại byte: hai đoạn cùng nhãn có thể chứa
văn bản khác nhau. Nút đọc đoạn và chi tiết locator ghi revision, loại byte, hash
và canonical reference; gói/run có ID locator riêng cho từng danh tính nguồn đó.

Mở gói đã lưu rồi **Tải ZIP và checksum**. ZIP có `context.json`, nguyên byte từng
artifact trong `memory/` và `manifest.json` chứa SHA-256/độ dài từng tệp. Nhập nguồn,
Brief hay ghi chú mới không đổi ZIP cũ. Nếu preview đã stale thì xem lại trước khi
lưu. Tổng gói, kể cả manifest, giới hạn 8 MiB; giảm phạm vi/budget khi báo vượt,
không có tự cắt narration/ghi chú.

Khi tạo hoặc mở gói B, snapshot đầy đủ và ID/SHA-256 của B được hiển thị cùng nhau.
Bản xem trước tác vụ và tham chiếu run của gói A được xóa khỏi màn hình; các run
đã lưu vẫn còn trong Workbench. Nếu đang có preview/run, ứng dụng hỏi trước khi đổi
gói. Hủy hoặc tải lỗi giữ nguyên gói, lựa chọn, nội dung, preview và đích ghi trước
đó. Không thể xác nhận preview của A trong khi B đang hiển thị.

Ô đọc/duyệt được bỏ chọn khi sửa query, budget, artifact, ghi chú/phiếu hoặc khi
phát hiện lựa chọn nguồn đã đổi. Preview mới có phiếu/evidence thay đổi từ cửa sổ
khác cũng bỏ chọn ô này. Sau khi đổi gói thành công, ô được reset cho lần tạo gói
kế tiếp. Cờ đã lưu bên trong gói cũ không thay đổi. Đọc lại evidence
và đánh dấu rõ ràng trước khi lưu một gói đã duyệt lựa chọn mới.

![Gói ngữ cảnh bất biến](screenshots/phase10/intelligence-context.png)

Có thể chọn **Đính kèm tường minh vào một tác vụ offline mới** với mẫu Direct
Writer. Chỉ gói đã đọc/duyệt lựa chọn, chứa đủ nguồn hiện tại và đúng scope tập mới
được dùng. Xem prompt rồi xác nhận tạo run mới. Workbench giữ ID/hash gói; run cũ
và prompt mặc định không đổi. Không có gọi LLM hay tự đưa kết quả vào kịch bản.

## Phạm vi và nâng cấp

Mỗi trang hiển thị 50 artifact/mục/lịch sử; chọn qua nhiều trang được giữ. Mỗi lô
nhập tối đa 6 MiB, mỗi JSON 2 MiB; tối đa 1.000 artifact được chọn, 6 MiB bộ nhớ,
32 MiB nguồn. Budget truy xuất tối đa 50 kết quả, 100 passage, 200.000 ký tự.
Danh sách gói gần đây có 50 gói, mẫu Direct đã lưu có 100 mẫu gần đây.

Lọc cutoff diễn ra trước lập chỉ mục và tính điểm; artifact tương lai không được
đưa vào kết quả/gói. Tuy nhiên một Brief có thể sai hoặc chứa spoiler được gán
nhầm vào chương cũ: bạn vẫn cần đối chiếu nguồn. Nguồn gốc không rõ không được coi
là đã xác minh chỉ vì đã chọn một tệp cùng tên/chương. Không khẳng định provider
đã dùng input chỉ từ hash do người nhập cung cấp.

Phase 10 dùng schema **v8**, cần đồng ý riêng để nâng thư viện v7 trở xuống.
**Dừng mọi workspace cũ trước**, giữ đường dẫn thư viện và backup, rồi mới chạy:

```powershell
python -m tools.script_workspace.server --database "D:\AI-Storytelling\library.sqlite3" --migrate
```

Không chạy lệnh trên với thư viện thật nếu chưa phê duyệt migration. Tệp backup
nhất quán được tạo trước giao dịch; lỗi/ngắt trước commit rollback schema và dữ
liệu. Không mở lại thư viện v8 bằng code cũ. Thư viện nghiệm thu Phase 6 được giữ
nguyên. Tạo thư viện thử mới ở đường dẫn chưa tồn tại bằng `-Create` để khám phá.

M4 chưa chọn extractor; M5 còn prototype; M6 có baseline; M9 vẫn tạm dừng/chưa
đánh giá chính thức. Mốc sản phẩm này không hoàn tất các mốc nghiên cứu đó.
Nghiệm thu trải nghiệm thực tế của chủ sở hữu vẫn đang chờ.
