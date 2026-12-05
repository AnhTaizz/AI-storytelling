# Bàn biên tập kịch bản

Từ thư mục gốc của nhánh có tính năng này, dùng Python 3.13 trở lên. Nếu môi trường đã có `jsonschema` theo requirements của repo, có thể chạy ngay lệnh thứ hai.

```sh
python -m pip install -r requirements-canonical-story.txt
python -m tools.script_workspace.server
```

Mở **http://127.0.0.1:8766/** trên máy đang chạy ứng dụng. Dùng `--port 8767` nếu cổng đã có người dùng. Nhấn Ctrl+C ở terminal để dừng. Ứng dụng chạy cục bộ và không cần khóa API.

1. Trong **Thêm truyện và tập**, mở `season.json` do `run_story` tạo để lấy mã truyện, số tập và phạm vi chương. Với một tập độc lập, điền mã truyện từ `scope.story_id` trong manifest và số tập muốn biên tập. Chọn truyện và tập ở cột trái.
2. Trong **Nhập kịch bản**, chọn nguồn gốc rồi chọn tệp UTF-8, tối đa 2 MiB. Chọn **Pipeline tạo** cho `script_v1.json`, các bản Script JSON tiếp theo hoặc `script_final.txt` từ thư mục chạy. Chọn **Nhập từ bên ngoài** cho kịch bản tự mang vào. Tệp JSON cần đúng schema Script v0. Tệp TXT lấy tên tệp làm tiêu đề và tách đoạn theo dòng trắng.
3. Đọc và sửa từng đoạn, rồi chọn **Lưu bản chỉnh sửa**. Pipeline đếm đơn vị lời dẫn theo khoảng trắng, bỏ qua cụm chỉ gồm dấu câu. Thời lượng ước tính dùng tốc độ tạm tính 220 đơn vị/phút. Chỉnh **Tốc độ đọc** theo giọng kể của bạn. Trình duyệt ghi nhớ lựa chọn cho địa chỉ workspace đang mở. Khi một cửa sổ khác đã lưu trước, sao chép phần đang sửa rồi tải lại trang để xem bản mới nhất.
4. Trong **Lịch sử phiên bản**, chọn hai bản để đối chiếu theo mã đoạn. Ô màu vàng nhạt đánh dấu lời dẫn khác nhau. **Khôi phục thành bản mới** sao chép phiên bản ở ô bên trái và ghi nhận cả bản cha lẫn bản được khôi phục.
5. Trong **Lời dẫn**, chọn **Xuất TXT** để lấy lời dẫn hoặc **Xuất JSON** để giữ tiêu đề, mã đoạn và thông tin đại từ. Hai định dạng đều dùng UTF-8 và xuất từ bản đã lưu hiện tại.

![Màn hình sửa lời dẫn với dữ liệu minh họa](editor.png)

![Đối chiếu hai phiên bản của một tập](history.png)

Thư viện nằm ở `.local/script_workspace/library.sqlite3` trong checkout đang chạy. Mỗi lần nhập lưu cả byte gốc và bản kịch bản dùng để biên tập. Tên tệp nhập chỉ dùng làm nhãn. Để sao lưu, dừng ứng dụng rồi sao chép cơ sở dữ liệu này. Có thể mở lại toàn bộ lịch sử sau khi khởi động lại.

Để dùng chung thư viện giữa các Git worktree, truyền cùng đường dẫn tuyệt đối khi khởi động từng worktree. Ví dụ trên Windows:

```powershell
python -m tools.script_workspace.server --database "D:\KichBan\library.sqlite3"
```

Để tiếp tục dùng dữ liệu hiện có, trỏ đến chính tệp thư viện trong checkout cũ. Một đường dẫn mới tạo thư viện trống. Việc đổi đường dẫn không di chuyển dữ liệu.

**Giới hạn khi có nhiều mùa.** `run_story` đánh số tập từ 1 cho mỗi mùa. Trong Phase 1, cặp mã truyện và số tập xác định tập trong thư viện. Hai mùa cùng mã truyện có thể trùng tập và dùng chung lịch sử, hoặc bị từ chối nếu phạm vi chương khác nhau. Hãy dùng một tệp thư viện riêng cho mỗi mùa trong trường hợp này. Định danh theo mùa được dành cho Phase 2.

## Kiểm thử cục bộ

```sh
python -m tools.ci.run_tests --suite script_workspace
```

Trên Windows, với Edge và Node.js 22 trở lên, `node tests/script_workspace/browser_smoke.mjs` chạy thử bằng dữ liệu minh họa trong thư mục tạm. Thêm đường dẫn thư mục ảnh làm đối số để lưu hai ảnh chụp. Biến môi trường `WORKSPACE_PYTHON` có thể trỏ đến Python của môi trường dự án.
