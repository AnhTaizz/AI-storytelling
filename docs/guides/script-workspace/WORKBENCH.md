# AI Workbench · làm việc với AI ngoài Studio

Giao diện mới nằm ở **Viết với AI**, theo ba bước **Chuẩn bị → Nhận phản hồi →
Đọc & so sánh**. Xem [luồng Studio và bảng ngữ cảnh](VIET_VOI_STUDIO.md).
Danh tính, JSON và prompt đầy đủ vẫn có trong phần nâng cao; các quy tắc dưới đây
về input lịch sử, phiên độc lập, kiểm tra và xác nhận vẫn áp dụng.

Workbench chuẩn bị và lưu dữ liệu cục bộ. Bạn tự chọn website, dán prompt và gửi;
Studio không đăng nhập, mở browser của nhà cung cấp, gọi API hay tạo âm thanh.
Mẫu là hướng dẫn biên tập, **không phải baseline nghiên cứu đã được phê duyệt**.
Duyệt thủ công ở đây không phải Cổng chất lượng M1/M9. Nghiệm thu MVP của chủ sở hữu
vẫn đang chờ.

## Mở thư viện thử riêng

Từ checkout Phase 8, dùng môi trường đã có dependencies:

```powershell
.\Start-Studio.ps1 -Python "E:\ProjectDE\AI-storytelling\.local\m7-qa-venv\Scripts\python.exe" -Database "D:\Studio\thu-vien-thu-phase8.sqlite3" -Create -Port 8768
```

Mở `http://127.0.0.1:8768/#workbench`. Bỏ `-Create` khi mở lại. Lệnh tạo từ chối
tệp đã có; không dùng thư viện nghiệm thu Phase 6 hoặc thư viện thật để thử tính năng.
Không cần khóa API. [Hướng dẫn Studio và dependencies](README.md).

## Chuẩn bị tác vụ

1. Chọn truyện, mùa và tập. Tập cần phạm vi chương đã khai báo. Trong **Nguyên tác**,
   nhập nguồn, chọn chính xác revision cho mọi chương hiện tại, tùy chọn các chương
   lịch sử trước tập, rồi lưu lựa chọn. Chương tương lai bị từ chối.
2. Mở **AI Workbench → Mở / tải lại Workbench của tập**. Chọn revision mẫu:
   Direct Writer, Planner, Writer với plan đã duyệt, Compression hoặc đánh giá thủ công.
3. Chỉnh ngôn ngữ, ngôi thứ ba, mục tiêu/tối thiểu/tối đa đơn vị lời dẫn, giọng kể,
   thoại, bình luận, căn cứ, spoiler và JSON/TXT. Planner dùng Narrative Plan v0 JSON;
   đánh giá xuất TXT. Tốc độ đọc mặc định 220 đơn vị/phút, có thể chỉnh; thời lượng
   luôn là **ước tính**. Không suy phần trăm nén từ số ký tự tiếng Nhật.
4. Chọn có kèm lịch sử và glossary hay không. Glossary dùng cutoff chương cuối tập,
   loại toàn bộ nhân vật có thông tin tương lai hoặc không xác minh được mốc.
   Ghi chú tự cung cấp được ghi là chưa xác minh; bạn phải tự kiểm tra không có spoiler.
5. **Xem trước tác vụ**: đọc phạm vi, collection, revision nguồn, fingerprint, revision
   lựa chọn, cutoff nhân vật, số ký tự nguồn, mục tiêu lời dẫn và prompt chính xác.
   Nguồn hiện tại/lịch sử/ghi chú nằm trong dữ liệu JSON riêng, không được thực thi.
6. **Xác nhận lưu phiên độc lập**. Mỗi lần xác nhận tạo run ID mới, kể cả input giống
   nhau. Chỉ xuất gói input sau khi lưu run tương ứng với prompt đang hiển thị.
7. Sao chép / tải TXT, hoặc tải ZIP input có `prompt.txt`, `input.json`, `manifest.json`
   và SHA-256. Studio không tự gửi nguồn đi đâu. Việc chia sẻ ra website là thao tác
   bạn chủ động làm bên ngoài Studio.

Muốn đổi mẫu: sửa tên/chỉ dẫn trong **Tạo / sửa mẫu**, rồi **Lưu revision mẫu mới**.
Bản trước không bị thay thế. Run đã chuẩn bị giữ nguyên prompt, revision và ngữ cảnh;
đổi nguồn hoặc mẫu sau này không thay input cũ.

## Ghi phiên và nhập phản hồi

Trong **Phiên thực hiện**, mở đúng run ID rồi ghi trạng thái. Provider, model, ngày,
tokens và thời gian là **tự khai**, không được provider xác minh. Để trống khi không
biết; Studio không tự điền số token, giá tiền hoặc khẳng định đã chạy thành công.
Trạng thái nhập phản hồi phản ánh thao tác nhập cục bộ, không chứng minh provider đã chạy.

Chọn Script v0 JSON hoặc lời dẫn TXT UTF-8, tối đa 2 MiB. Trước khi xác nhận luôn
kiểm tra run ID đang mở. Tạo/mở run khác hỏi trước khi bỏ metadata hoặc phản hồi chưa
lưu; hủy hoặc lỗi giữ nguyên run, tệp, preview và revision cũ. Sau chuyển thành công,
preview phản hồi cũ và tệp/provenance của run trước bị xóa; không áp dụng sang run mới.
**Kiểm tra phản hồi** hiển thị
cấu trúc, số đơn vị lời dẫn, thời lượng ước tính, phạm vi và hash. Không tự bỏ code
fence, sửa JSON, sửa tên hoặc điền metadata thiếu. Bản sai có thể được xác nhận lưu
trong trạng thái **không hợp lệ** để giữ byte gốc. Sai schema không được dùng như
candidate hợp lệ. Đúng schema nhưng sai hợp đồng đầu ra vẫn có thể đọc/so sánh với
nhãn rõ ràng; không được đưa vào biên tập. Không tự sửa bản sai thành bản đúng.

### Ba loại xuất xứ input

Trong **Cấu hình tác vụ → Xuất xứ input**, chọn rõ:

- **Tác vụ chuẩn bị trong Studio**: giữ nguyên nguồn/mẫu/plan đã ghim như trên.
  Đây là input đã chuẩn bị, không phải chứng cứ provider thực sự dùng input này.
- **Phản hồi lịch sử · không biết input gốc**: ghi điều đã biết, để metadata không
  biết trống. Không gán mẫu, nguồn hay prompt hiện tại làm input gốc. Gói xuất chỉ
  chứa bản ghi và nhãn không biết input; không tạo `prompt.txt` giả.
- **Phản hồi lịch sử · có tệp input gốc**: chọn tối đa tám tệp TXT/JSON/ZIP gốc và
  xác nhận rõ chúng không phải bản dựng lại. Studio giữ đúng byte/hash từng tệp,
  xuất tại `supplied/<tên tệp>`. Tệp được coi là dữ liệu bất động, không thực thi,
  không tự suy schema/nguồn hay xác minh provider đã dùng. Giới hạn gói vẫn 8 MiB.

Đây là cách nhập Script/TXT đã thu hồi từ thử nghiệm cũ. Không khôi phục hay bịa
provider/model/ngày/tokens còn thiếu. Phạm vi tập của phản hồi lịch sử là ánh xạ
thủ công chưa xác minh, không phải context chương đã được Studio kiểm tra. Không
trộn tệp lịch sử vào context hiện tại hoặc dùng nó để vượt cutoff nguồn. Muốn tạo
tác vụ mới với nguồn dựng lại, dùng một run Studio riêng, không gọi nó là run gốc.

So sánh, manifest gói xuất và bản ghi đưa vào biên tập đều giữ loại xuất xứ này.
Hai phản hồi cùng byte vẫn là hai candidate độc lập. Run v1 đã lưu được đọc nguyên
trạng là input từng chuẩn bị trong Studio; không tự suy lịch sử từ ghi chú. Có thể
đăng ký lại phản hồi lịch sử đúng loại, giữ nguyên mọi bản cũ. Các run không biết
context gốc không tự làm đầu vào cho chuỗi Writer/Compression cần context ghim.

### Refresh và thay đổi đồng thời

**Mở / tải lại Workbench** cập nhật danh mục; biểu mẫu sạch nhận toàn bộ metadata và
revision mới cùng lúc. Biểu mẫu đang sửa giữ nguyên mọi giá trị **và revision gốc**.
Nếu cửa sổ khác đã lưu, lần lưu tiếp theo bị từ chối, không ghi đè. Với metadata run,
mở lại đúng run và xác nhận bỏ bản sửa để đọc phiên bản mới; với đánh giá candidate,
chọn **Đọc ghi chú**. Hủy hoặc đọc lỗi giữ nguyên biểu mẫu cũ. Quy tắc áp dụng cả
provider/model/ngày/tokens/ghi chú và các tiêu chí/checkbox đối chiếu candidate.

Mỗi xác nhận phản hồi tạo artifact ID riêng, giữ nguyên byte/hash gốc. Cùng byte ở
hai run vẫn là hai candidate độc lập; không tự gộp. Nếu gửi lại sau mất phản hồi HTTP,
kiểm tra danh sách bản đã lưu trước khi xác nhận lần nữa để tránh lưu hai bản chủ ý.

Đóng/mở ứng dụng: mở đúng thư viện, chọn lại tập và run. Các run và phản hồi đã lưu
vẫn còn; tệp đang chọn và nội dung biểu mẫu chưa lưu không tồn tại qua đóng trang.
Điều hướng giữa các workspace giữ biểu mẫu; đổi tập có xác nhận bỏ thay đổi và chỉ
đổi đích sau khi tải tập thành công. Lỗi đọc run giữ run đang hiển thị và đích ghi.

## Planner → Writer và Compression

Planner trả Narrative Plan v0 theo schema hiện có. Workbench kiểm tra cấu trúc, beat
ID trùng và chương tham chiếu tương lai. Không có xác minh sự kiện tự động: event ref
và các khẳng định trong plan vẫn cần bạn đọc nguồn để kiểm tra. Không tạo fact canon.

Chọn plan trong **So sánh và đánh giá**, **Đọc ghi chú**, ghi nhận **Đã duyệt thủ công**.
Chọn mẫu Writer và đúng plan ID đã duyệt rồi chuẩn bị run. Writer ghim ID/hash plan
và input của run Planner, kể cả khi nguồn hiện tại đã đổi. Không dùng plan chưa duyệt.

Schema validity và tuân thủ yêu cầu là hai kết quả riêng. Writer JSON được đối chiếu
với **đúng beat ID và thứ tự của plan đã ghim**, phát hiện thiếu/trùng/thừa/đảo thứ tự.
Script đúng schema nhưng sai format yêu cầu hoặc sai beat vẫn bị chặn đưa vào biên
tập; duyệt thủ công không bỏ qua lỗi này. Candidate v1 cũ cũng được kiểm tra lại
khi đọc/đưa vào biên tập, không viết lại artifact hay byte gốc.

Nếu run yêu cầu TXT, định dạng có thể đúng nhưng alignment với plan không xác minh
được tự động. Đọc đúng plan, ghi **Đã duyệt thủ công** và đánh dấu **Tôi đã đối chiếu
thủ công TXT với đúng plan đã ghim** trước khi đưa vào biên tập. Nếu run yêu cầu JSON
mà nhập TXT thì vẫn sai format; checkbox này không cho phép vượt hợp đồng JSON.

Để nén: chọn mẫu Compression và candidate hợp lệ làm đầu vào, đặt độ dài mong muốn.
Run mới ghim candidate ID/hash và input gốc. Nhập kết quả thành candidate con mới;
bản gốc và các bản độc lập khác giữ nguyên. Đánh giá biên tập thủ công dùng tương tự,
nhưng phản hồi được lưu thành nhận xét, không phải kịch bản.

## So sánh và đưa vào biên tập

Chọn 2–6 candidate hợp lệ cùng tập và cùng phạm vi đã xem. **Đọc song song** hiển thị
provider/model tự khai, chiến lược, độ dài, thời lượng ước tính, số đoạn, mục tiêu,
toàn bộ lời dẫn và provenance input. Beat ID của hai bản độc lập không được coi là
cùng sự kiện. Ghi nhận căn cứ, giữ chi tiết, mạch kể, tiếng Việt, cảm xúc, độ gọn và
sức hút bằng nhận xét thủ công. Không có điểm AI hay kết luận thắng/thua tự động.

**Đưa vào biên tập · xem trước** cho biết candidate/hash, đích truyện/mùa/tập/phạm vi,
head biên tập hiện tại và lineage dự kiến. Xác nhận tạo Script Version bất biến mới,
giữ tham chiếu bền tới candidate/run. Nếu tập/phạm vi/head đã đổi, phải xem trước lại.
Nháp đang mở được giữ nguyên, có thể đã cũ; tải lại tập qua điều hướng có bảo vệ khi
sẵn sàng. Không thay pin sản xuất, phê duyệt, lựa chọn nguồn hoặc gói handoff đã lưu.

## Tương thích và giới hạn

Schema v6 thêm artifact bất biến và ghi chú/trạng thái có revision khóa lạc quan.
**Dừng mọi workspace cũ trước khi nâng**; không mở lại v6 bằng checkout Phase 1–7.
Nâng v5 cần đồng ý riêng và tạo backup SQLite nhất quán `.schema5-<id>.bak` trước
giao dịch; v0/v2/v3/v4 giữ các bước chuyển trước rồi thêm bảng Workbench. Lỗi/gián
đoạn trước commit trả về schema cũ, backup vẫn phục hồi được. Không tự nâng thư viện.
Chỉ sau khi có phê duyệt đúng tệp, dừng máy chủ và dùng:

```powershell
python -m tools.script_workspace.server --database "D:\Studio\thu-vien-da-phe-duyet.sqlite3" --migrate --port 8768
```

Không thực hiện lệnh này với thư viện chủ sở hữu hoặc nghiệm thu Phase 6 trong đợt
triển khai này. Để quay lại bản cũ, dùng bản `.bak` với checkout cũ ở đường dẫn riêng;
bản sao không chứa thay đổi lưu sau nâng cấp.

Phản hồi ≤2 MiB; chỉ dẫn mẫu ≤50.000 ký tự; ghi chú ≤20.000 ký tự; snapshot+prompt
và gói xuất ≤8 MiB; so sánh ≤6 bản/8 MiB. Danh sách tải tối đa 200 artifact gần nhất
của tập/mẫu truyện, bỏ nội dung dài khỏi danh sách; mở run/so sánh mới đọc toàn bộ.
API đọc theo ID giữ khả năng truy cập bản cũ. Gói input là định dạng Workbench v1,
không phải native importer của Voice Studio hay một baseline nghiên cứu. Không có
tokenizer được xác minh nên không hiển thị số token ước tính như số thực đo.

Ảnh tổng hợp từ ứng dụng đang chạy: [Workbench](phase8-workbench.png),
[ngữ cảnh ghim](phase8-input.png), [đọc song song](phase8-comparison.png),
[màn hình hẹp](phase8-mobile.png).

[Nhãn xuất xứ và hợp đồng sau review](phase8-review-provenance.png).
