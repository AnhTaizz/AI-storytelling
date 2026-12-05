# Bàn biên tập kịch bản

Từ thư mục gốc của nhánh có tính năng này, dùng Python 3.13 trở lên. Nếu môi trường đã có `jsonschema` theo requirements của repo, có thể chạy ngay lệnh thứ hai.

```sh
python -m pip install -r requirements-canonical-story.txt -r requirements-media-ingest.txt
python -m tools.script_workspace.server
```

Mở **http://127.0.0.1:8766/** trên máy đang chạy ứng dụng. Dùng `--port 8767` nếu cổng đã có người dùng. Nhấn Ctrl+C ở terminal để dừng. Ứng dụng chạy cục bộ và không cần khóa API.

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

Nhân vật và chân dung được lưu theo mã trong metadata SQLite. Schema v3 tạo ranh giới tương thích để workspace Phase 2 từ chối mở thư viện đã nâng cấp, bảo vệ dữ liệu nhân vật khi sửa thông tin truyện. Mọi dữ liệu và bản ghim Phase 1/2 được giữ lại.

## Nâng cấp thư viện lên schema v3

Ứng dụng dùng `PRAGMA user_version=3`. Thư viện Phase 1 hoặc schema v2 (bao gồm bản Phase 3 trước sửa lỗi này) cần đồng ý chuyển đổi trước khi khởi động. Sau khi chủ sở hữu phê duyệt đúng tệp cần chuyển, **dừng tất cả workspace cũ đang dùng tệp trước khi nâng cấp** rồi chạy:

```powershell
python -m tools.script_workspace.server --database "D:\KichBan\library.sqlite3" --migrate
```

Lệnh tạo bản sao SQLite nhất quán cạnh tệp gốc trước khi chuyển: `library.sqlite3.phase1-<id>.bak` cho Phase 1, hoặc `library.sqlite3.schema2-<id>.bak` cho schema v2. Nâng v2 lên v3 chỉ đổi dấu phiên bản schema trong giao dịch, giữ nguyên mọi hàng dữ liệu, metadata, nhân vật, cách đọc, chân dung và hồ sơ sản xuất. Các tập Phase 1 được đưa vào mùa **Di sản Phase 1** của từng truyện. Mã tập, mã phiên bản, byte nhập gốc, nội dung, bản cha và tham chiếu khôi phục được giữ nguyên. Nếu gián đoạn trước khi hoàn tất giao dịch, SQLite phục hồi về schema trước khi chuyển khi mở lại; bản sao vẫn dùng để phục hồi.

**Không mở lại thư viện đã nâng cấp bằng workspace cũ**, kể cả từ worktree khác. Tiến trình cũ đã mở thư viện trước khi nâng cấp không có cơ hội kiểm tra lại phiên bản schema; vì vậy phải dừng trước. Để kiểm tra hoặc quay lại bản cũ, dừng ứng dụng rồi dùng bản sao `.bak` phù hợp với checkout cũ, giữ riêng thư viện v3. Bản cũ không có các thay đổi được lưu sau nâng cấp. Ứng dụng từ chối tệp không phải thư viện tương thích hoặc schema mới hơn.

Trong công việc triển khai này, mọi kiểm tra chuyển đổi đều dùng dữ liệu giả lập trong thư mục tạm. Thư viện thật của chủ sở hữu cần phê duyệt riêng trước khi chuyển.

## Kiểm thử cục bộ

```sh
python -m tools.ci.run_tests --suite script_workspace
```

Trên Windows, với Edge và Node.js 22 trở lên, `node tests/script_workspace/browser_smoke.mjs` chạy thử bằng dữ liệu minh họa trong thư mục tạm. Thêm đường dẫn thư mục ảnh làm đối số để lưu ảnh các luồng chính. Biến môi trường `WORKSPACE_PYTHON` có thể trỏ đến Python của môi trường dự án.

Đặt `WORKSPACE_MIGRATION=1` để chạy nghiệm thu trình duyệt với thư viện Phase 1 giả lập, hoặc `WORKSPACE_MIGRATION=2` cho thư viện v2 có nhân vật, cách đọc và bản ghim sản xuất. Bộ Python kiểm tra mọi hàng dữ liệu trước/sau chuyển, bản sao, lỗi schema tương lai, loader Phase 2 đã duyệt từ commit `b4a74a8`, và tiến trình bị dừng trước khi giao dịch hoàn tất.
