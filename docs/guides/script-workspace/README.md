# AI Storytelling Studio

[Bắt đầu nhanh · cài đặt, mở/dừng, backup và phục hồi](QUICK_START.md) ·
[Ứng viên RC 11A và checklist owner còn chờ](RELEASE_CANDIDATE.md).

[Hướng dẫn trải nghiệm mới · Bản thảo, Viết với AI và kiểm tra ngữ cảnh](VIET_VOI_STUDIO.md).

Ứng dụng biên tập tiếng Việt chạy cục bộ, mở ở **Bản thảo**. Thanh bên gom bảy mục theo công việc: Thư viện truyện, Nguyên tác, Thế giới truyện, Viết với AI, Bản thảo, Duyệt chất lượng và Xuất bản thảo. Tổng quan/Cài đặt là tiện ích riêng. [Workbench](WORKBENCH.md), [chất lượng](QUALITY_CENTER.md) và [dữ liệu truyện](INTELLIGENCE_CENTER.md) giữ các quy tắc kiểm tra hiện có. Dùng Python 3.13 trở lên; không cần khóa API.

```sh
python -m pip install -r requirements-canonical-story.txt -r requirements-media-ingest.txt
```

Trong PowerShell, mở **đúng thư viện đã tồn tại** bằng đường dẫn tuyệt đối. Nên giữ thư viện ngoài các feature worktree dùng tạm:

```powershell
.\Start-Studio.ps1 -Database "D:\AI-Storytelling\library.sqlite3"
```

Launcher dùng `WORKSPACE_PYTHON`, `.venv` hoặc môi trường `.local/m7-qa-venv` của checkout nếu có, rồi Python trên PATH. Có thể chỉ định môi trường đã cài dependencies bằng `-Python "C:\MoiTruong\Scripts\python.exe"`. Launcher không tự cài thư viện, chuyển dữ liệu, nâng schema hoặc tạo thư viện khi gõ sai đường dẫn.

Nếu PowerShell mặc định chặn mọi script cục bộ, có thể chạy script repo đã tin cậy trong **một tiến trình** cho phép script cục bộ. Lệnh này không thay chính sách thường trực và vẫn tôn trọng chính sách quản trị máy:

```powershell
powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\Start-Studio.ps1 -Database "D:\AI-Storytelling\library.sqlite3"
```

Chỉ khi **chủ động tạo thư viện trống mới**, dùng:

```powershell
.\Start-Studio.ps1 -Database "D:\AI-Storytelling\thu-vien-moi.sqlite3" -Create
```

`-Create` từ chối nếu tệp đã tồn tại. Không dùng lệnh này để mở lại thư viện cũ. Nếu thư viện đang nằm trong checkout trước, truyền chính đường dẫn đó; đổi đường dẫn không tự di chuyển dữ liệu.

Mở **http://127.0.0.1:8766/** trên máy đang chạy ứng dụng. Dùng `-Port 8767` nếu cổng đã có người dùng. Nhấn Ctrl+C ở terminal để dừng. Trên các hệ điều hành khác hoặc khi dùng Python trực tiếp:

```sh
python -m tools.script_workspace.server --database "/duong-dan/library.sqlite3"
# Chỉ tạo mới: thêm --create ở một đường dẫn chưa tồn tại.
```

Không có `--create`, máy chủ từ chối đường dẫn không tồn tại, kể cả đường dẫn mặc định `.local/script_workspace/library.sqlite3`. Thư viện schema v8 mở trực tiếp. Thư viện v7 trở xuống cần phê duyệt riêng trước khi chạy `--migrate`; **dừng mọi workspace cũ trước và không mở lại thư viện nâng cấp bằng code cũ**. Xem [nâng cấp v8](INTELLIGENCE_CENTER.md#phạm-vi-và-nâng-cấp). Trong triển khai, mọi dữ liệu dùng thử đều là dữ liệu tổng hợp; không mở thư viện thật hoặc thư viện nghiệm thu Phase 6 của chủ sở hữu.

## Làm việc trong Studio

### Khởi tạo và thao tác hàng loạt · Phase 7

Trong **Thư viện truyện**, mở **Tạo truyện có hướng dẫn** hoặc **Khởi tạo truyện và thao tác hàng loạt**.
Trình khởi tạo hướng dẫn nhập mã nguồn cố định, tên hiển thị, ngôn ngữ, tham chiếu,
mùa và bộ nguồn đầu tiên; xem lại rồi xác nhận tạo mới. Mã đã có bị từ chối, không ghi đè.
Owner đã hoãn nghiệm thu MVP; các chức năng mới vẫn chờ review/nghiệm thu riêng.

**Đích lô đã chọn rõ** độc lập với tập đang biên tập. Tải danh sách rồi chọn đúng
truyện, mùa và bộ nguồn. Chuyển đích vô hiệu preview và ánh xạ cũ, giữ tệp đã chọn;
cần ánh xạ lại trước khi lưu. Các thao tác lô không tải lại editor hoặc bỏ nháp,
metadata, tệp/preview của các không gian khác. **Mở đích trong Studio** là điều hướng
chủ động: vẫn hỏi trước khi bỏ bản nháp và giữ đích đang mở nếu tải lỗi.

1. **Nhập nhiều chương:** chọn TXT UTF-8, tối đa 2.000 tệp / 64 MiB tổng, 2 MiB/tệp.
   Không có manifest, số cuối tên tệp chỉ là đề xuất số chương; sửa bảng nếu cần.
   Có manifest `LIGHT_NOVEL_INGESTION/v0`, chọn JSON/YAML (≤2 MiB) và đủ TXT khớp
   chính xác đường dẫn tương đối, hash, ngôn ngữ, stream và ID tài liệu. Chương/ID
   lấy từ manifest; không tự đổi thành nhập TXT thuần khi manifest lỗi. Có thể chọn
   thư mục (lấy toàn bộ TXT); ô tiền tố chỉ bỏ thư mục gốc do bạn chỉ định. Ví dụ
   đường dẫn được chọn `wn_jp/raw/chapter_001.txt`, manifest ghi `raw/chapter_001.txt`
   thì nhập tiền tố `wn_jp/`. Xem kỹ đường dẫn và chương sau xác minh.
   Hệ thống kiểm tra toàn bộ lựa chọn và xác minh byte của **mọi lô trước khi cho
   ghi lô đầu**. Tệp thiếu/thừa, hash sai ở lô cuối, ID xung đột, chương trùng hoặc
   khoảng chương vượt 10.000 bị chặn trước khi nhập. Preview hiện chương thiếu,
   cảnh báo bố cục và đầy đủ metadata bộ nguồn đã xem (kể cả tham chiếu/ghi chú).
   Sau đó xác nhận từng lô tối đa 25 chương / 3 MiB phía giao diện.
   Backend vẫn giới hạn 25 tệp / 6 MiB mỗi request. Màn hình phân biệt chương mới,
   revision mới và bản giống hệt, kèm SHA-256. Các revision cũ và nguồn đã ghim được giữ.
   Byte giống nhau ở số chương khác được cảnh báo để kiểm tra ánh xạ, không tự gộp
   danh tính chương. Có thể là lặp có chủ đích; chỉ xác nhận sau khi đã đọc cảnh báo.
   Cảnh báo trùng byte giữa các lô được giữ theo kế hoạch đã xem. Lô đã lưu trong
   chính kế hoạch không làm các lô sau hết hiệu lực; thay đổi từ cửa sổ khác hoặc
   sửa metadata bộ nguồn thì bắt buộc xem trước lại. Không tự xin token mới để
   chấp thuận metadata khác. Nếu mất phản hồi sau commit, nhấn lại lô đó để nhận
   đúng các revision đã lưu, không tạo trùng.
   Nếu lỗi hoặc dừng, lô đã commit vẫn còn, lô chưa lưu không ghi dở. Sau khi đóng
   trình duyệt, chọn lại cùng tệp/số chương/bố cục và xem trước; bản giống hệt đã lưu
   được bỏ qua. Trình duyệt không tự lưu byte tệp hay quyền truy cập thư mục.
   Máy chủ giữ tối đa 8 kế hoạch preview gần nhất trong bộ nhớ của tiến trình;
   khởi động lại hoặc bị thay thế thì cần chọn lại tệp và xem trước toàn bộ. SQLite
   là nguồn dữ liệu bền vững duy nhất. Manifest gốc được lưu đúng byte một lần
   trong provenance của revision mới; các revision tiếp theo tham chiếu revision
   đó cùng SHA-256, và giữ subset manifest thực dùng cho từng lô. Không thay xuất xứ
   revision cũ. Nếu mọi revision đã tồn tại nhưng không lưu đúng manifest này,
   chọn bộ nguồn riêng để nhập, thay vì gắn manifest mới âm thầm vào dữ liệu cũ.
2. **Lập danh mục nhiều tập:** nhập chương đầu/cuối, số chương mỗi tập và số tập
   bắt đầu, nhấn đề xuất. Sửa từng dòng `số tập | chương hoặc đầu–cuối | tên tập`,
   xem trước rồi xác nhận. Tối đa 100 tập mỗi lô. Đây là lập danh mục thủ công,
   không gọi narrative Planner. Tập cùng mùa/số/phạm vi chuẩn hóa được giữ nguyên,
   kể cả metadata; phạm vi khác bị từ chối, cần tập mới hoặc mùa thay thế.
   Preview liệt kê chương thiếu và chương chồng lặp, tính cả phạm vi đã khai báo
   trong mùa. Chương thiếu được tính giữa chương nhỏ nhất và lớn nhất đã khai báo,
   không phải cam kết mọi chương nguyên tác đã được lập tập. Chồng lặp cần đánh dấu
   **Chồng lặp chương có chủ đích**, xem trước lại rồi xác nhận; không thay phạm vi
   tập đã có script. Mùa/nhóm thay thế thích hợp cho các cách chia tập độc lập.
3. **Nhập nhiều kịch bản:** tối đa 25 JSON/TXT / 6 MiB. Chọn rõ một tập riêng và
   nguồn **Nhập ngoài / Pipeline tạo** cho từng tệp; tên tệp không tự quyết định tập.
   Preview kiểm tra schema/UTF-8, số đoạn, đơn vị narration, hash byte gốc, bản cha
   và **phạm vi chương chuẩn hóa đang lưu**. Nhãn tập cập nhật theo đúng scope vừa
   preview; scope chưa có ghi rõ **Chưa khai báo · nguồn chưa xác minh**. Nếu phạm
   vi đổi sau preview, kể cả tập vẫn chưa có script/bản cha, thao tác lưu bị từ chối.
   Xác nhận ghi cả lô trong một giao dịch. Lỗi một tệp không ghi một phần. Nhập lại
   cùng tập + tên tệp + byte gốc + xuất xứ dùng lại version trước, không tạo bản trùng.
   Chỉ bản **biên tập nối tiếp** cùng tập mới được tạo con mới: đánh dấu xác nhận
   ý định trước khi preview. Pin sản xuất không đổi. **Candidate thử nghiệm độc lập**
   (ví dụ A0/A1, B0/B1) phải ánh xạ tới tập hoặc mùa/nhóm riêng, có thể cùng số tập
   và cùng phạm vi chương; không nhập các candidate độc lập như revision kế tiếp.
   Không đánh dấu biên tập nối tiếp chỉ để bỏ qua cảnh báo. Cửa sổ khác lưu trước
   sẽ làm preview hết hiệu lực. Các lô tiếp nhau chỉ dành cho sửa biên tập thực sự.
4. **Xuất nhiều bản:** tải danh sách version mới, đánh dấu tập và chọn chính xác
   version đã lưu hoặc pin sản xuất. Có thể kèm context từ lựa chọn nguồn đã lưu,
   hiển thị rõ revision. Xem trước manifest/checksum rồi tải ZIP (≤25 mục / 12 MiB).
   Gói có `episode-ID/version-ID/narration.txt`, `script.json`, tùy chọn `context.zip`,
   cùng `manifest.json` ghi SHA-256 và số byte từng tệp. Checksum SHA-256 toàn ZIP được
   hiển thị sau tải. Member dùng mã nội bộ an toàn, không dùng tên upload làm đường dẫn.
   Nháp mới không đổi version đã chọn. Pin sản xuất hoặc lựa chọn context đổi thì
   từ chối xuất bằng preview cũ. Context giữ nguyên các quy tắc cutoff/spoiler hiện có.
   Xuất lô là **tất cả hoặc không có gói**: một mục sai version, scope context,
   revision nguồn hoặc vượt giới hạn sẽ làm cả yêu cầu thất bại, không tải ZIP một
   phần. Bỏ/chỉnh mục lỗi rồi xem trước toàn bộ lại. Không tạo lịch sử Handoff bằng
   thao tác xuất thư viện này.

Ví dụ kiểm tra gói batch đã tải bằng Python chuẩn (thay đường dẫn thật):

```python
import hashlib, json, zipfile
with zipfile.ZipFile("studio-batch-export.zip") as archive:
    manifest = json.loads(archive.read("manifest.json"))
    for name, expected in manifest["files"].items():
        raw = archive.read(name)
        assert len(raw) == expected["bytes"]
        assert hashlib.sha256(raw).hexdigest() == expected["sha256"]
```

Gói batch phục vụ xuất thư viện cục bộ; Handoff sản xuất giữ định dạng và validator
riêng. Không coi batch ZIP là native importer của Voice Studio. Phase 7 dùng v5;
Phase 8 nâng ranh giới tương thích lên v6 cho Workbench; Phase 9 dùng v7 và Phase 10 dùng v8 như hướng dẫn bên dưới.
Môi trường nghiệm thu Phase 6 không bị dùng để thử Phase 7–9.
[Đặc tả và tiêu chí kiểm tra](../../engineering/STUDIO_PHASE7_BATCH_BOOTSTRAP.md).

![Khởi tạo truyện theo hướng dẫn, không bỏ editor đang sửa](phase7-bootstrap.png)

![327 chương tổng hợp với các lô có thể tiếp tục](phase7-chapters.png)

[Ánh xạ kịch bản theo tập](phase7-script-import.png) · [Xuất đúng version và ngữ cảnh đã lưu](phase7-batch-export.png).

[Manifest lớn đã xác minh](phase7-manifest-review.png) · [Cảnh báo phạm vi tập](phase7-scope-review.png).
Ảnh chụp ứng dụng thật bằng dữ liệu tổng hợp; dòng đích lô phân biệt rõ với editor đang mở.

Thanh chọn trên cùng luôn cho biết tác phẩm, mùa và tập. Nhãn bên cạnh tên không gian cho biết nháp mới nhất và bản sản xuất đã ghim. Thanh bên thu gọn bằng nút cuối thanh; trên màn hình hẹp, các mục trở thành thanh điều hướng ngang có thể cuộn.

| Không gian | Công việc |
| --- | --- |
| **Tổng quan** | Số tác phẩm đang hoạt động, số tập, tập có kịch bản, tập có bản ghim được duyệt thủ công và gói bàn giao. Số liệu chỉ tính tác phẩm chưa lưu trữ; công việc gần đây mở đúng tập để tiếp tục. Không suy ra phê duyệt M1/M9. |
| **Tác phẩm** | Tìm theo tên/mã/thông tin, hiện tác phẩm lưu trữ, đổi lưới bìa/danh sách, thêm tác phẩm/mùa/tập và nhập season.json. Chọn **Mở tác phẩm** để xem thông tin, rồi **Mở kịch bản** ở một tập. |
| **Kịch bản** | Nhập JSON/TXT, sửa lời dẫn, đi thẳng đến đoạn bằng mục lục, lưu bản mới, đối chiếu/khôi phục và xuất bản nháp chính xác. Nút lưu luôn ở thanh công cụ; Ctrl+S cũng lưu bản đang sửa. |
| **Nguyên tác** | Chọn bộ nguồn, đọc chương/bản nguồn, tìm cục bộ, tải byte gốc. Mở riêng các phần thông tin bộ nguồn, nhập/xem trước, tham chiếu và bộ nguồn đã ghim của tập. |
| **Nhân vật** | Danh sách/lọc bên trái và chi tiết bên phải trên màn hình rộng. Phần **Nhập dữ liệu, kiểm tra và xuất theo chương** chứa các luồng nhập, kiểm tra tên, xem trước cách đọc và xuất. |
| **Sản xuất** | Tiến độ thủ công, bản ghim chính xác, phạm vi chương, nguồn đã chọn, xem trước bàn giao và lịch sử ZIP bất biến. Nháp mới không thay pin. |
| **Cài đặt** | Giao diện sáng/tối, thu gọn thanh bên, tốc độ đọc; phiên bản ứng dụng, đường dẫn SQLite đang dùng và schema. Cài đặt trình duyệt được ghi nhớ cho địa chỉ Studio. |
| **AI Workbench** | Chuẩn bị input/prompt ngoài ứng dụng, giữ candidate độc lập, provenance và review thủ công; không gọi provider. |
| **Chất lượng** | Kiểm tra version/candidate chính xác, đọc phát hiện và nguồn, ghi phiếu thủ công, giữ lịch sử, chuẩn bị critic tham khảo và xuất JSON/TXT. |
| **Trí nhớ truyện** | Nhập Brief có binding rõ ràng, đọc timeline/quan hệ và nguồn theo cutoff, ghi quan sát thủ công, truy xuất lexical và lưu gói evidence bất biến. |

Trong **Nhân vật**, nếu đang sửa mà chọn lọc rồi hủy bỏ thao tác, cả bốn ô lọc trở về phạm vi đã áp dụng; nhân vật đang mở, ghi chú, cách đọc và lời dẫn chưa lưu được giữ nguyên. Xác nhận bỏ thay đổi mới áp dụng bộ lọc mới.

Candidate trong **AI Workbench**, danh sách phụ thuộc/đánh giá và **Chất lượng** hiện tên tệp bên cạnh ID đầy đủ. Tên tệp chỉ là nhãn giúp nhận ra bản; ID, SHA256, provenance và đích ghi vẫn xác định bản chính xác. Hai tệp trùng tên vẫn là hai candidate riêng.

Khi tự chuẩn bị tác vụ ngoài ứng dụng, **Tải prompt TXT** chứa prompt đã ghim. **Tải gói input có checksum** còn chứa snapshot và hồ sơ kiểm toán để lưu trữ, nên kích thước ZIP giải nén không phải lượng ngữ cảnh của prompt. Không cộng snapshot, prompt lặp và metadata kiểm toán thành token sử dụng thực tế; thông tin provider chưa biết phải để trống. Giữ gói đầy đủ để truy nguyên. Prompt mới dựng từ nguồn hiện tại không phải input gốc của phản hồi lịch sử.

Chuyển không gian trong **cùng tập** giữ lời dẫn, metadata, biểu mẫu nguồn/nhân vật, tệp đã chọn và bản xem trước. Đổi tác phẩm/mùa/tập vẫn hỏi trước khi bỏ bản nháp. Nếu hủy hoặc tải lỗi, lựa chọn đã mở và mọi bản nháp vẫn ở đúng đích ghi. Những thao tác lưu hoặc thay dữ liệu có cảnh báo riêng tiếp tục dùng xác nhận cũ; chuyển trang không tự lưu.

Sau khi tạo gói bàn giao, số liệu Tổng quan được cập nhật riêng. Khi lưu bộ nguồn của tập, phần tóm tắt Sản xuất cập nhật đúng revision đã lưu. Các lần đọc này không tải lại tập, không dựng lại biểu mẫu và không bỏ bản nháp/tệp/bản xem trước ở không gian khác. Nếu không tải được, phần tóm tắt ghi rõ **chưa cập nhật / đã cũ**; mở lại Tổng quan hoặc Sản xuất để thử đọc lại. Một lần đọc tóm tắt lỗi không hoàn tác dữ liệu đã lưu.

Trong **Lịch sử phiên bản**, chỉ khi cả hai bản đọc thành công thì lựa chọn đang hiển thị, phần đối chiếu, lineage, liên kết xuất và đích khôi phục mới cùng đổi. Nếu một lần đọc lỗi, hai ô chọn trở về cặp đã hiển thị thành công gần nhất, cùng đúng URL xuất và đích khôi phục của cặp đó. Khi chưa có bản đối chiếu hợp lệ, xuất bản đang đối chiếu và khôi phục bị khóa. Lời dẫn chưa lưu và tập đang chọn được giữ.

Trong Kịch bản, **Đọc cùng nguyên tác** mở cùng bộ đọc nguồn đang dùng, không tạo bản sao hoặc ghim nguồn mới. Hai vùng đọc/sửa cuộn độc lập. Đến Nguyên tác để chọn bộ nguồn hoặc nhập chương; quay về vẫn giữ lời dẫn. **Chế độ tập trung** ẩn điều hướng; Esc hoặc **Thoát tập trung** đưa thanh bên trở lại. Mục lục đưa con trỏ trực tiếp vào đoạn cần sửa. Thống kê bản nháp gọi lại bộ đếm xác định hiện có; chỉ là ước tính, không sửa hay lưu lời dẫn.

![Tổng quan từ thư viện tổng hợp](studio-overview-1920.png)

![Editor và nguyên tác ở màn hình laptop](studio-editor-1366.png)

![Studio ở màn hình hẹp](studio-mobile-390.png)

![Cài đặt giao diện tối và thông tin thư viện](studio-settings-dark.png)

[Editor trước](studio-before-editor.png) / [sau](studio-editor-1366.png) và [thư viện trước](studio-before-library.png) / [sau](studio-library-1366.png) là ảnh chụp ứng dụng thật bằng dữ liệu tổng hợp. [Kết quả nghiệm thu Phase 6](STUDIO_PHASE6.md).

1. Trong **Thêm truyện**, nhập mã nguồn cố định và tên hiển thị. Dùng `scope.story_id` từ manifest nếu đã có truyện trong pipeline. Chọn truyện rồi tạo mùa hoặc nhóm tập, sau đó thêm tập bằng số tập. Có thể mở `season.json` trong **Thêm truyện và tập** sau khi chọn đúng truyện và mùa đích. Nhập lại vào cùng mùa giữ nguyên mã tập và lịch sử.
2. Trong **Nhập kịch bản**, chọn nguồn gốc rồi chọn tệp UTF-8, tối đa 2 MiB. Chọn **Pipeline tạo** cho `script_v1.json`, các bản Script JSON tiếp theo hoặc `script_final.txt` từ thư mục chạy. Chọn **Nhập từ bên ngoài** cho kịch bản tự mang vào. Tệp JSON cần đúng schema Script v0. Tệp TXT lấy tên tệp làm tiêu đề và tách đoạn theo dòng trắng.
3. Đọc và sửa từng đoạn, rồi chọn **Lưu bản chỉnh sửa**. Pipeline đếm đơn vị lời dẫn theo khoảng trắng, bỏ qua cụm chỉ gồm dấu câu. Thời lượng ước tính dùng tốc độ tạm tính 220 đơn vị/phút. Chỉnh **Tốc độ đọc** theo giọng kể của bạn. Trình duyệt ghi nhớ lựa chọn cho địa chỉ workspace đang mở. Khi một cửa sổ khác đã lưu trước, sao chép phần đang sửa rồi tải lại trang để xem bản mới nhất.
4. Trong **Lịch sử phiên bản**, chọn hai bản để đối chiếu theo mã đoạn. Ô màu vàng nhạt đánh dấu lời dẫn khác nhau. **Khôi phục thành bản mới** sao chép phiên bản ở ô bên trái và ghi nhận cả bản cha lẫn bản được khôi phục.
5. Trong **Lời dẫn**, chọn **Xuất TXT nháp mới nhất** hoặc **Xuất JSON nháp mới nhất** để xuất bản nháp đã lưu gần nhất. JSON giữ tiêu đề, mã đoạn và thông tin đại từ. Trong phần sản xuất có hai nút xuất riêng cho chính xác phiên bản đang được ghim. Các định dạng đều dùng UTF-8.

![Màn hình sửa lời dẫn với dữ liệu minh họa](editor.png)

![Đối chiếu hai phiên bản của một tập](history.png)

Thư viện nằm ở `.local/script_workspace/library.sqlite3` trong checkout đang chạy. Mỗi lần nhập lưu cả byte gốc và bản kịch bản dùng để biên tập. Tên tệp nhập chỉ dùng làm nhãn. Để sao lưu, dừng ứng dụng rồi sao chép cơ sở dữ liệu này. Có thể mở lại toàn bộ lịch sử sau khi khởi động lại.

Để dùng chung thư viện giữa các Git worktree, truyền cùng đường dẫn tuyệt đối khi khởi động từng worktree. Ví dụ trên Windows:

```powershell
python -m tools.script_workspace.server --database "D:\KichBan\library.sqlite3"
```

Để tiếp tục dùng dữ liệu hiện có, trỏ đến chính tệp thư viện trong checkout cũ. Một đường dẫn mới tạo thư viện trống. Việc đổi đường dẫn không di chuyển dữ liệu.

## Truyện, mùa và tiến độ

**Thông tin truyện** cho phép sửa tên hiển thị, tên khác, ngôn ngữ, loại nguồn, mô tả và tham chiếu nguồn. Mã nguồn được giữ cố định. Có thể nhập ảnh bìa PNG/JPEG tối đa 2 MiB và 16 triệu điểm ảnh. Ảnh nằm trong cùng SQLite, gắn với mã truyện.

Ô **Tìm truyện** tìm theo mã, tên và thông tin truyện. **Lưu trữ truyện** yêu cầu xác nhận và giữ toàn bộ tập, ảnh, phiên bản. Bật **Hiện truyện lưu trữ** để xem và mở lại truyện.

Mỗi mùa hoặc nhóm tập có mã ổn định riêng. Hai mùa cùng chứa Tập 1 có hai mã tập khác nhau và lịch sử riêng. Tạo nhóm thay thế bằng một mùa mới, chọn nhóm đích rồi nhập danh mục. Khi phạm vi chương đã khác danh mục nhập, ứng dụng báo lỗi để bạn chọn lại mùa. Đổi tên mùa không thay đổi định danh.

Trong **Thông tin tập**, sửa tên, ghi chú và thứ tự hiển thị. Số thứ tự nhỏ đứng trước. Khai báo phạm vi chương trước khi nhập kịch bản đầu tiên. Khi tập đã có phiên bản kịch bản, chỉ cho phép phạm vi tương đương sau chuẩn hóa, chẳng hạn `1 - 3` và `1–3`, hoặc `3–3` và `3`. Để dùng phạm vi khác, tạo tập mới hoặc mùa thay thế.

Phạm vi để trống nghĩa là chưa khai báo và chưa xác minh nguồn. Nếu tập đã có kịch bản, tiếp tục giữ trống hoặc tạo tập / mùa mới để khai báo phạm vi khác. Phạm vi nhập thủ công là thông tin người dùng khai báo; việc nhập phạm vi không xác minh nội dung nguồn của các kịch bản.

Bộ lọc **Chuẩn bị kịch bản** giúp xem tập chưa làm, đang làm hoặc hoàn tất. Khi bạn huỷ điều hướng hoặc yêu cầu tải dữ liệu lỗi, ô tìm kiếm, lựa chọn hiện truyện lưu trữ và bộ lọc trở về giá trị đã áp dụng gần nhất. Lời dẫn và thông tin đang sửa được giữ lại cùng đúng truyện, mùa và tập đang mở.

**Theo dõi sản xuất thủ công** có năm trạng thái riêng cho kịch bản, chủ sở hữu duyệt, âm thanh, video và xuất bản. Chọn chính xác một phiên bản đã lưu để dùng sản xuất rồi lưu tiến độ. Bản nháp mới hoặc thao tác khôi phục giữ nguyên lựa chọn này. Có thể ghi URL xuất bản và ghi chú. Duyệt thủ công là ghi nhận của chủ sở hữu. Cổng chất lượng M1/M9 tiếp tục dùng quy trình đánh giá chính thức riêng.

Khi thay hoặc bỏ một bản sản xuất đã ghim, bạn cần xác nhận rõ. Ứng dụng đặt lại tiến độ duyệt, âm thanh, video, xuất bản, URL và ghi chú của bản thay thế. Trạng thái chuẩn bị kịch bản vẫn theo lựa chọn bạn lưu. **Hồ sơ sản xuất trước** giữ phiên bản, trạng thái, URL và ghi chú trước khi thay để tham khảo. Sau khi đổi bản, ghi nhận tiến độ mới bằng một lần lưu riêng.

**Xuất TXT bản sản xuất** và **Xuất JSON bản sản xuất** luôn dùng bản ghim đã lưu, kể cả khi có bản nháp mới hơn hoặc bạn đang chọn một bản thay thế chưa lưu. Dòng **Bản sản xuất đã lưu** ghi rõ mã phiên bản dùng cho hai nút này.

![Thư viện nhiều mùa và tiến độ](library.png)

![Chọn phiên bản và ghi nhận tiến độ thủ công](production.png)

## Nhân vật và cách đọc

Mở **Nhân vật** trong truyện đang chọn. Mỗi nhân vật có mã riêng ổn định trong truyện, độc lập với mã `P1`, `P2` của roster. Nhập tên gốc, tên Latin, tên kể chuyện ưu tiên, tên khác, biệt danh, đại từ, chương xuất hiện đầu, tham chiếu và ghi chú. Có thể thêm chân dung PNG/JPEG cục bộ theo cùng giới hạn với ảnh bìa.

Tên khác và biệt danh trong biểu mẫu là những tên được phép dùng trong lời kể. Nguồn gốc **Nhập tay** hoặc **Nhập từ tệp** được hiển thị cùng trạng thái chủ sở hữu xác nhận. Sửa thông tin nhập tay không tự biến nó thành thông tin đã xác nhận. Đánh dấu **Chủ sở hữu xác nhận tên và đại từ** sau khi kiểm tra. Thao tác này yêu cầu xác nhận lại khi lưu.

Tìm tên, chọn loại thông tin, hiện lưu trữ hoặc giới hạn đến chương rồi chọn **Lọc danh sách**. Lưu trữ giữ nguyên dữ liệu. Bật **Hiện lưu trữ** để mở lại nhân vật. Khi thay truyện mà tải dữ liệu thất bại, biểu mẫu đang sửa và truyện cũ được giữ nguyên.

### Nhập có xem trước

Chọn tệp roster JSON do `memory_v0.build_roster` tạo, phần nhân vật trong `story_memory_recap/v0`, hoặc tệp JSON/YAML `STORY_GLOSSARY/v0`. Điền tham chiếu bản nguồn ổn định và chương chứa toàn bộ thông tin trong tệp. Tệp không ghi mã truyện sẽ được nhập vào truyện đang chọn theo yêu cầu của bạn. Nếu tệp đã ghi nhận các chương muộn hơn, ứng dụng yêu cầu khai báo phạm vi bao phủ các chương đó.

**Xem trước nhập** liệt kê tên, đại từ, phạm vi và cách xử lý từng mục. Tệp mới trùng tên hoặc alias với nhân vật có sẵn mặc định được bỏ qua để bạn chọn **Tạo nhân vật riêng** hoặc mã nhân vật đích. Khóa roster được giữ làm tham chiếu, không dùng làm định danh chung.

Nhập lại cùng nguồn và danh tính gốc đề xuất cập nhật đúng nhân vật đã nhập. Tham chiếu khác hoặc danh tính không rõ cần lựa chọn lại. **Áp dụng các lựa chọn** kiểm tra thư viện chưa đổi từ lúc xem trước. Nhập lặp lại nội dung giống nhau giữ nguyên mã và phiên bản thư viện.

Tên và đại từ chủ sở hữu đã xác nhận được giữ khi áp dụng bản cập nhật. Trạng thái `confirmed` bên trong tệp chỉ được ghi nhận là tuyên bố của nguồn nhập. Chủ sở hữu cần xác nhận lại trong workspace. Cách đọc hiện có luôn được giữ khi nhập.

Tên và đại từ của nguồn đã khai `confirmed: true` cũng được bảo vệ khỏi những lần nhập ghi đè sau. Chúng vẫn mang nhãn xác nhận từ nguồn cho đến khi chủ sở hữu kiểm tra trong workspace.

![Xem trước nhập và xử lý danh tính trùng](character-import.png)

### Phạm vi chương và quyền sở hữu

**Xuất hiện đầu ở chương** chỉ thời điểm nhân vật xuất hiện. **Toàn bộ thông tin này được biết đến chương** chỉ mốc biết được những tên, biệt danh, ghi chú và cách đọc hiện tại. Khi nhập hoặc bổ sung thông tin chương sau, mốc này phải bao phủ toàn bộ thông tin mới.

Mốc thông tin đã lưu chỉ có thể giữ nguyên hoặc tăng. Sửa tên, ghi chú hay xóa tham chiếu trong biểu mẫu không cho phép hạ mốc để đưa thông tin muộn vào bản xuất sớm hơn. Ứng dụng kiểm tra chương trong `refs` / `source_refs`, gồm mã `c8.CH1`, `story::8::passage` và đối tượng JSON có `chapter`, `chapter_order`, `chapters` hoặc `chapter_range`. Tham chiếu có cấu trúc được giữ nguyên dưới dạng JSON; biểu mẫu cho phép mỗi tham chiếu một dòng.

Xuất glossary, xuất từ điển, kiểm tra tên và xem trước cách đọc đều cần một chương giới hạn rõ ràng. Chỉ nhân vật có cả hai mốc không vượt giới hạn được đưa vào. Nhân vật lưu trữ và thông tin chưa rõ chương được loại khỏi bản xuất. Khi một nhân vật được cập nhật bằng thông tin tương lai, toàn bộ bản ghi hiện tại sẽ ẩn khỏi phạm vi sớm hơn. Workspace chưa phục dựng từng trường thông tin theo lịch sử chương.

Nguồn nhập cũ chưa ghi bằng chứng phạm vi, hoặc tham chiếu không xác định được chương, làm toàn bộ bản ghi bị loại khỏi phạm vi xuất. Xác nhận tên hay sửa thông thường không xác minh được nguồn đó. Có thể xem trước và nhập lại đúng nguồn với bằng chứng chương rõ ràng; tham chiếu chưa xác minh còn giữ trong bản ghi vẫn khiến bản ghi bị loại. Dòng dưới biểu mẫu hiển thị mốc tối thiểu và trạng thái chưa xác minh để bạn kiểm tra.

Kiểm tra kịch bản từ một tập có phạm vi chương sẽ từ chối giới hạn vượt chương cuối của tập. Với tập chưa khai báo phạm vi, bạn cần chọn giới hạn theo nguồn đã kiểm tra. Đây là khai báo của người dùng.

Thư viện nhân vật dùng cho biên tập tại workspace. Các thao tác ở đây không ghi vào canonical facts, roster hay `glossary.yaml` đang dùng bởi pipeline. Khi muốn bàn giao quy tắc tên, chọn **Xuất glossary theo chương**, kiểm tra tệp và chủ động quyết định bản nào sẽ được dùng ở pipeline. Giữ một bản glossary hoạt động sau khi bàn giao, đối chiếu thay đổi trước khi nhập lại.

![Chi tiết nhân vật và trạng thái xác nhận](characters.png)

### Kiểm tra và từ điển phát âm

Chọn một **Phiên bản kịch bản để kiểm tra** rồi chạy **Kiểm tra tên và đại từ**. Workspace dùng các kiểm tra glossary và bộ đại từ tiếng Việt hiện có. Kết quả đi cùng từng đoạn của bản đã lưu, có nhãn cho tên lệch quy tắc đã xác nhận, tên chưa xác nhận, tên mơ hồ và cảnh báo đại từ theo ngữ cảnh. Đọc lại nguồn trước khi sửa thủ công.

**Cách đọc tiếng Việt** được lưu riêng với tên kể chuyện. Nhập gợi ý, tên thay thế cần đọc theo gợi ý và các biến thể tùy chọn theo dạng `engine=cách đọc`. Chỉ cách đọc được chủ sở hữu xác nhận mới được dùng trong **Xem trước cách đọc** và **Xuất từ điển phát âm v1**. Biến thể engine được xuất để tham khảo về sau. Bản xem trước dùng gợi ý chung. Tên dùng chung bởi nhiều nhân vật trong phạm vi được giữ nguyên, kể cả khi chỉ một nhân vật có gợi ý đã xác nhận hoặc các gợi ý giống nhau.

**Xem trước cách đọc** chỉ tạo nội dung xem trên màn hình. Bản kịch bản, lịch sử và bản ghim sản xuất được giữ nguyên. Từ điển xuất có định dạng `PRONUNCIATION_DICTIONARY/v1`, mã truyện, chương giới hạn, phiên bản thư viện và mã phiên bản SHA256 của nội dung. Đây là tệp bàn giao độc lập cho tích hợp tương lai.

Danh sách `rules` chỉ chứa quy tắc thay thế không mơ hồ; `conflicts` ghi tên chuẩn hóa và các mã nhân vật tranh chấp. Chính sách `exclude_shared_identity_names` áp dụng giống bản xem trước. Danh sách `characters` cũng loại tên hiển thị mơ hồ và alias xung đột. Khi sử dụng từ điển về sau, dùng `rules` làm danh sách thay thế, đối chiếu `conflicts` để xử lý thủ công.

![Xem trước cách đọc và giữ nguyên tên dùng chung bởi nhiều nhân vật](character-pronunciation.png)

![Gợi ý tên và đại từ cạnh từng đoạn](character-check.png)

Nhân vật và chân dung được lưu theo mã trong metadata SQLite. Ranh giới tương thích schema tiếp tục bảo vệ dữ liệu khỏi workspace cũ. Mọi dữ liệu và bản ghim Phase 1–4 được giữ lại khi nâng lên v5.

## Nguồn truyện

Mở **Nguồn truyện · đọc và chuẩn bị ngữ cảnh** trong truyện đang chọn. Tạo **Bộ nguồn / ấn bản** với tên, mã ngôn ngữ (`ja`, `ko`, `zh-Hant`, `vi`...), ấn bản, tham chiếu và ghi chú. Mỗi bộ có mã riêng. Dùng bộ khác cho ấn bản hoặc cách đánh số chương khác. Sau khi nhập, ngôn ngữ và stream nguồn được giữ cố định; tên và ghi chú vẫn sửa được.

### Nhập và xem trước

Chọn một hay nhiều tệp TXT UTF-8. Kiểm tra số chương từng dòng: một nhóm số trong tên tệp chỉ tạo gợi ý, không đánh lại số. Tên không rõ số cần nhập tay. Số chương 0 được giữ cho phần mở đầu. Không gộp hai tệp cùng số chương trong một lần nhập. Mỗi tệp tối đa 2 MiB, mỗi lần tối đa 100 tệp và 6 MiB byte gốc.

Với manifest `LIGHT_NOVEL_INGESTION/v0` JSON/YAML hiện có, chọn manifest riêng rồi chọn các chương theo đúng đường dẫn tương đối. Nếu manifest ghi `raw/chapter_001.txt`, chọn thư mục chứa `raw`, không chọn chính thư mục `raw`. Bộ chọn thư mục chỉ tải các tệp TXT, bỏ qua manifest và hồ sơ chuẩn bị. Có thể chọn từng tệp nếu manifest dùng tên tệp ở gốc. Workspace không tự đọc đường dẫn trên ổ đĩa từ manifest: chỉ dùng các tệp bạn đã chọn. Tất cả chương trong manifest phải có; hash, mã truyện, ngôn ngữ và stream phải khớp. Manifest đầu tiên có thể xác lập stream của bộ nguồn mới. Danh tính tài liệu đã lưu không thể đổi sang số chương khác trong cùng bộ.

Mã truyện trong nguồn phải theo quy tắc định danh canonical hiện có: chữ Latin, số và `._:-`, tối đa 128 ký tự. Một manifest với mã khác không tự tạo hoặc đổi truyện. Chọn đúng truyện trước khi nhập.

**Giữ nguyên byte văn bản** là mặc định. **Phát hiện xuống dòng tự động** và **Mỗi dòng thành một đoạn** tái sử dụng các hàm chuẩn bị nguồn hiện có. Chuẩn bị không sửa byte gốc. **Xem trước nhập nguồn** hiển thị số chương theo thứ tự, khoảng thiếu giữa các chương đã có / đang nhập, cảnh báo bố cục, số đoạn trước/sau và hash gốc. Chương trùng bị từ chối. Chỉ **Áp dụng bản xem trước** mới ghi vào thư viện. Nếu thư viện hoặc yêu cầu đổi, cần xem trước lại.

![Xem trước một bản nguồn thay đổi](source-import.png)

Nhập lại byte và cách chuẩn bị giống nhau giữ nguyên mã phiên bản. Thay nội dung hoặc cách chuẩn bị tạo bản bất biến mới. Byte gốc, hash gốc, văn bản chuẩn bị, hash chuẩn bị, thiết lập và provenance nằm riêng trong SQLite; manifest gốc được giữ nguyên byte trong provenance khi có. **Tải byte nguồn gốc** lấy đúng bản đang đọc. Thay metadata của bộ nguồn không sửa provenance đã ghi trong phiên bản cũ.

### Đọc và ghi tham chiếu

Chọn chương, rồi chọn **Phiên bản nguồn đã chọn**. Mỗi lựa chọn ghi rõ mã bản và hash. Chọn chương lần đầu dùng bản mới nhất để đọc, không ghim bản đó cho tập. Bạn có thể quay lại bản cũ trong cùng danh sách. Bộ tìm cục bộ tìm theo chuỗi, không suy luận ý nghĩa, trong bản đã chọn cho từng chương; chương chưa mở dùng bản mới nhất và kết quả ghi rõ mã bản.

Đoạn nguồn dùng đúng phân đoạn `PARAGRAPH_SEGMENT_V0` từ adapter M3, có nhãn `[chương.đoạn]`, mã segment và `TEXT_RANGE_V0` với hash / vị trí byte. Văn bản hiển thị là bản chuẩn bị của chính phiên bản đó. Chọn một bản kịch bản đã lưu để đọc ở cột bên cạnh; số đơn vị lời dẫn dùng nguyên bộ đếm pipeline hiện có.

Trong **Ghi tham chiếu thủ công**, chọn mã đoạn kịch bản và đoạn nguồn đang đọc rồi lưu. Tham chiếu gắn với mã phiên bản kịch bản, phiên bản nguồn, mã document, hash và locator chính xác. Nhập nguồn mới hoặc lưu / khôi phục kịch bản không chuyển tham chiếu. Khi đọc bản khác, dòng tham chiếu báo **Khác phiên bản đang đọc; giữ tham chiếu gốc**. Tham chiếu không phân giải được báo **Chưa giải quyết**, không tự đoán đoạn thay thế. Đây là ghi chú thủ công, không xác nhận đúng sự kiện hay tự căn chỉnh ý nghĩa.

Nhãn phạm vi tách riêng **Lịch sử** (chương trước tập), **Hiện tại** (chương thuộc tập), **Tương lai** (sau chương cuối tập) và **Chưa xác minh** (phạm vi chưa rõ hoặc tham chiếu không phân giải được). Có thể ghi thủ công lịch sử hoặc hiện tại. Nút lưu bị khóa và backend từ chối ghi mới tham chiếu tương lai hoặc tập chưa có phạm vi rõ ràng. Với tập đã có kịch bản nhưng chưa khai báo phạm vi, dùng tập / mùa thay thế có phạm vi đúng. Bản ghi cũ vẫn được giữ nguyên để đối chiếu và mang nhãn cảnh báo tương ứng; phân giải đúng locator không xác nhận tính đúng sự kiện.

![Đọc nguồn bên cạnh kịch bản và ghi tham chiếu](source-reader.png)

Điều hướng truyện, mùa và tập tiếp tục bảo vệ lời dẫn và metadata chưa lưu. Đổi bộ nguồn hoặc bản đang đọc hỏi về biểu mẫu nguồn có thể bị thay thế. Khi tải lỗi, lựa chọn cũ, văn bản và các ghi chú chưa lưu được giữ lại. Đọc nguồn hoặc xuất gói không sửa kịch bản hay bản ghim sản xuất.

Sau khi đồng ý đổi bộ nguồn hoặc tạo bộ mới, workspace xóa trạng thái của bộ trước: chương / bản đang đọc, cột kịch bản và mã đoạn, kết quả tìm, ghi chú tham chiếu, tệp TXT / thư mục / manifest đã chọn, lựa chọn chuẩn bị và bản xem trước nhập. Chọn lại tệp rồi xem trước trong đúng bộ nguồn mới. Hủy hoặc tải thất bại giữ nguyên trạng thái đã mở, bản xem trước và các bản nháp. Lời dẫn đang sửa được giữ khi chỉ đổi bộ nguồn. Sửa metadata bộ nguồn cũng yêu cầu xem trước nhập lại.

### Xuất ngữ cảnh cho tập

Khai báo phạm vi chương của tập trước khi nhập kịch bản đầu tiên. Trong **Bộ nguồn chính xác cho tập**, chọn rõ một bản cho từng chương của tập. Không tự dùng bản mới nhất. Chương trước có ô lịch sử tùy chọn; chương tương lai bị khóa. Nhấn **Lưu bộ phiên bản nguồn của tập** để ghim. Bộ đã ghim có tên và danh sách mã riêng. Nhập thêm bản nguồn không thay bộ này. Thay lựa chọn cần lưu rõ ràng; ứng dụng từ chối cửa sổ có lựa chọn cũ hơn.

**Tải gói ngữ cảnh ZIP từ lựa chọn đã lưu** luôn xuất bộ đã ghim, kể cả khi bộ đang đọc hoặc các ô chưa lưu khác bộ đã ghim. Gói gồm:

- `current.txt`: đúng các chương thuộc tập, UTF-8, nhãn đoạn theo `Chapter.render` hiện có.
- `history.txt`: chỉ có khi bạn chủ động chọn chương trước; giữ riêng khỏi nguồn tập hiện tại.
- `glossary.json`: tùy chọn, glossary tương thích theo chương cuối tập; áp dụng bảo vệ phạm vi toàn bản ghi của Character Workspace.
- `manifest.json`: mã truyện / tập / bộ nguồn, phạm vi, bộ revision chính xác, fingerprint, hash gốc và chuẩn bị, thiết lập, locator đoạn, số ký tự và SHA256 / độ dài của từng tệp nội dung xuất. Hash của bản thân manifest không tự nhúng trong nó.

Dòng bộ đã ghim hiển thị mã **Lựa chọn #n**. Khi xuất, workspace gửi đúng mã đã hiển thị và backend yêu cầu `expected` là số nguyên khớp revision đã lưu. Nếu cửa sổ khác thay bộ đã ghim, yêu cầu cũ bị từ chối trước khi tạo ZIP; không tải bộ mới trong im lặng. Tải lại thư viện nguồn, kiểm tra bộ đã ghim rồi xuất lại. Việc sửa metadata trong lúc biểu mẫu ngữ cảnh chưa lưu không tự nâng mã kỳ vọng lên bản chưa được hiển thị. Có thể đổi bộ nguồn rồi chọn lại để tải trạng thái mới, sau khi đồng ý xử lý các biểu mẫu nguồn chưa lưu; lời dẫn vẫn giữ nguyên.

Gói bị từ chối khi tập chưa khai báo phạm vi, thiếu chương, nhiều bản của cùng chương, khác truyện / bộ nguồn hoặc có chương tương lai. Số ký tự nguồn là số code point Unicode (gồm BOM và xuống dòng nếu có), không phải số từ tiếng Việt. Khi chọn kịch bản đọc bên cạnh, manifest ghi số đơn vị lời dẫn của đúng bản đã lưu đó. Hai phép đếm không dùng để suy ra tỷ lệ nén đã hiệu chỉnh.

![Chọn bộ phiên bản và tải ngữ cảnh theo tập](source-context.png)

Gói dùng ngoại tuyến để bạn tự mang vào ChatGPT Web hoặc tích hợp pipeline sau này. Workspace không gọi LLM, tạo plan, thay retrieval hoặc ghi vào bộ nhớ pipeline. Phạm vi hiện tại chỉ là nguồn TXT Light Novel / Web Novel cục bộ.

## Bàn giao sản xuất ngoại tuyến

1. Trong **Theo dõi sản xuất thủ công**, chọn và lưu chính xác bản kịch bản dùng sản xuất. Bản nháp mới nhất không tự thay bản này. Nếu chưa có pin, màn hình bàn giao yêu cầu quay lại chọn bản.
2. Mở **Bàn giao sản xuất · gói ngoại tuyến**. Chọn **Văn bản thủ công · nguồn chưa xác minh**, hoặc **Kèm định vị theo bộ nguồn đã ghim · chưa xác minh sự kiện**. Chế độ định vị cần nguồn đã ghim hợp lệ; chương lịch sử chỉ được kèm khi đã chọn trong bộ nguồn. Có thể chụp cách đọc và glossary theo phạm vi. Không biết phạm vi thì không kèm cách đọc theo chương/glossary.
3. Chọn **Xem trước bản ghim và dữ liệu bàn giao**. Kiểm tra mã bản sản xuất, mã mùa/tập, revision lựa chọn nguồn, revision cách đọc, số đơn vị lời dẫn, thời lượng ước tính và trạng thái duyệt thủ công. Đọc lời dẫn nguyên văn theo từng beat ID. Danh sách đoạn thiếu tham chiếu và số tham chiếu bị loại luôn hiển thị; locator đúng không có nghĩa nội dung đúng sự kiện. Duyệt thủ công không thay M1/M9 Script Quality Gate.
4. Chọn **Xác nhận tạo gói bàn giao** rồi xác nhận hộp thoại với đúng bản ghim và nguồn vừa xem. Nếu pin, tiến độ duyệt, nguồn, cách đọc hoặc tham chiếu đã đổi, thao tác bị từ chối và cần xem trước lại. Bản nháp mới chỉ làm lịch sử báo có bản nháp mới hơn; gói vẫn dùng pin. Lời dẫn/metadata đang sửa không bị lưu hay bỏ khi xem trước hoặc tạo gói.
5. Trong **Lịch sử gói bất biến**, nhấn **Tải đúng gói đã lưu · ZIP**. Mỗi gói giữ nguyên ZIP và checksum trong SQLite. **Cập nhật lịch sử và so sánh dữ liệu hiện tại** báo khi pin, bản nháp, nguồn hoặc từ điển đã khác. Tải lại gói cũ vẫn đúng byte cũ; muốn bàn giao dữ liệu mới, xem trước và xác nhận tạo gói mới.

![Xem trước chính xác bản sản xuất và cảnh báo bàn giao](handoff-preview.png)

![Lịch sử gói và khác biệt so với dữ liệu mới](handoff-history.png)

Gói `STORYTELLING_HANDOFF/v1` chứa `narration.txt`, `script.json`, manifest và các tệp tùy chọn đủ điều kiện. Lời dẫn giữ nguyên từng section, nối bằng hai LF; không trim hay áp dụng phiên âm. Không chia đoạn theo engine. Chỉ kèm tham chiếu đúng bản ghim, phân giải cơ học được, thuộc phạm vi và các revision nguồn đã ghim; chương trước nằm riêng trong nhóm historical. Gói không chứa nguyên tác, đoạn trích nguồn hay đường dẫn cục bộ từ metadata. Snapshot được giới hạn 8 MiB ZIP / 12 MiB nội dung; cần sao lưu SQLite cùng lịch sử.

### Mang sang AI-Voice-Studio

Đã kiểm tra main của AI-Voice-Studio tại `734db825`. Ứng dụng chưa có native importer cho gói ZIP này. Giải nén gói đã kiểm tra checksum; tại **Tạo giọng → Nhập tệp**, chọn `narration.txt` UTF-8, kiểm tra draft và đợi tự lưu. Đây chỉ là nhập văn bản; không nhấn **Tạo giọng đọc** như một phần nghiệm thu bàn giao.

Nếu có `pronunciation.json`, `entries` cung cấp từng cặp `source` / `target`. Trong **Từ điển → Thêm cách đọc**, nhập **Từ trong kịch bản** và **Cách đọc**, chọn rõ **Áp dụng cho** và project/channel hiện có của Voice Studio. Không dùng mã tập của Script Workspace làm AVS project ID và không mặc định áp dụng toàn ứng dụng. Nếu chưa có AVS project, để việc gắn scope cho workflow AVS riêng sau này. Từ điển của hai ứng dụng không tự đồng bộ. Pronunciation Lab có schema JSON ứng viên riêng, cần mapping/voice/scope và Owner duyệt; không dán nguyên tệp handoff vào đó rồi coi là tương thích.

Workspace chỉ chụp những hint đã được xác nhận tại đây; tính đúng phát âm cho giọng cụ thể vẫn do Owner kiểm tra trong Voice Studio. Voice Studio tiếp tục sở hữu segmentation, áp dụng cách đọc, voice direction, sinh/regenerate audio, nghe duyệt và WAV/SRT. PR này không thay repo đó hoặc thực hiện các thao tác ấy. [Định dạng, validator, bằng chứng contract và fixture tổng hợp](HANDOFF_V1.md).

## Nâng cấp thư viện lên schema v8

Ứng dụng dùng `PRAGMA user_version=8`. Thư viện Phase 1, schema v2/v3/v4/v5/v6/v7 cần đồng ý chuyển đổi trước khi khởi động. V8 chỉ thêm ba bảng artifact bộ nhớ, lịch sử phiếu và gói evidence bất biến, chỉ mục và trigger bảo vệ; không thay các bảng Phase 1–9. Ranh giới tương thích ngăn workspace cũ mở nhầm thư viện mới. Sau khi chủ sở hữu phê duyệt đúng tệp cần chuyển, **dừng tất cả workspace cũ đang dùng tệp trước khi nâng cấp** rồi chạy:

```powershell
python -m tools.script_workspace.server --database "D:\KichBan\library.sqlite3" --migrate
```

Lệnh tạo bản sao SQLite nhất quán cạnh tệp gốc trước khi chuyển: `library.sqlite3.phase1-<id>.bak` cho Phase 1 hoặc `.schema2-<id>.bak` đến `.schema7-<id>.bak` tương ứng. V7 chỉ được thêm các bảng Trí nhớ truyện; mọi hàng dữ liệu cũ, báo cáo chất lượng, byte phản hồi, pin, nguồn gốc/chuẩn bị, locator, metadata và lịch sử được giữ. V6 thêm các bảng chất lượng, v5 thêm Workbench, v4 thêm handoff, v2/v3 thêm bảng nguồn như trước; tất cả có thêm bảng Trí nhớ truyện, Phase 1 vẫn vào mùa **Di sản Phase 1**. Mọi chuyển đổi chạy trong giao dịch sau backup. Nếu gián đoạn trước khi commit, SQLite phục hồi về schema trước khi chuyển; bản sao vẫn dùng để phục hồi. Không có xóa hay ghi đè gói cũ tự động.

**Không mở lại thư viện đã nâng cấp bằng workspace cũ**, kể cả từ worktree khác. Tiến trình cũ đã mở thư viện trước khi nâng cấp không có cơ hội kiểm tra lại phiên bản schema; vì vậy phải dừng trước. Để kiểm tra hoặc quay lại bản cũ, dừng ứng dụng rồi dùng bản sao `.bak` phù hợp với checkout cũ, giữ riêng thư viện v8. Bản cũ không có các thay đổi được lưu sau nâng cấp. Ứng dụng từ chối tệp không phải thư viện tương thích hoặc schema mới hơn. Loader Phase 9 tại `6655104` được kiểm tra từ chối v8 mà không sửa byte thư viện; các kiểm tra loader cũ hơn vẫn được giữ.

Trong công việc triển khai này, mọi kiểm tra chuyển đổi đều dùng dữ liệu giả lập trong thư mục tạm. Thư viện thật của chủ sở hữu cần phê duyệt riêng trước khi chuyển.

## Kiểm thử cục bộ

```sh
python -m tools.ci.run_tests --suite script_workspace
```

Trên Windows, với Edge và Node.js 22 trở lên, `node tests/script_workspace/browser_smoke.mjs` chạy thử bằng dữ liệu minh họa trong thư mục tạm. Thêm đường dẫn thư mục ảnh làm đối số để lưu ảnh các luồng chính. Biến môi trường `WORKSPACE_PYTHON` có thể trỏ đến Python của môi trường dự án.

Đặt `WORKSPACE_MIGRATION=1` cho Phase 1 giả lập, `2` cho v2, `3` cho v3, `4` cho v4, `5` cho v5, `6` cho v6 có phản hồi Workbench hoặc `7` cho v7 có báo cáo chất lượng. Bộ Python kiểm tra mọi hàng dữ liệu trước/sau chuyển, backup, loader cũ, lỗi schema tương lai và tiến trình bị dừng trước khi giao dịch hoàn tất. Browser kiểm tra ZIP thực tải xuống, checksum độc lập, từ chối cửa sổ stale và tải lại đúng gói sau khi dữ liệu mới đã khác; sau nâng từ v7 mở được Trí nhớ truyện và giữ báo cáo/candidate/pin cũ.
