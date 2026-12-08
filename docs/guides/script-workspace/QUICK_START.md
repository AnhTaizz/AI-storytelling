# Bắt đầu với Studio · bản ứng viên 11A

Studio chạy cục bộ trên Windows, lưu SQLite schema **v8**. Không cần tài khoản LLM,
model, GPU hoặc dịch vụ âm thanh. Các phiên Workbench chỉ chuẩn bị/tải gói offline.
Nghiệm thu trải nghiệm của chủ sở hữu (11B) và chất lượng truyện thật (11C) **chưa thực hiện**.

## Cài lần đầu

Cài Python 3.13 trở lên và Git. RC được kiểm tra với Windows 11, Python 3.14.2;
Edge/Node chỉ cần khi chạy kiểm thử trình duyệt, không cần để dùng Studio.
Mở PowerShell trong checkout đã chọn:

```powershell
$env:PYTHONUTF8 = '1'
python -m venv .venv
& ./.venv/Scripts/python.exe -m pip install -r docs/guides/script-workspace/requirements-rc11a.txt
& ./.venv/Scripts/python.exe -m tools.script_workspace.server --help
```

Danh sách khóa chỉ gồm jsonschema, PyYAML, Pillow và các phụ thuộc của jsonschema.
Không dùng requirements nghiên cứu/ML. Các manifest gốc `requirements-canonical-story.txt`
và `requirements-media-ingest.txt` vẫn là ràng buộc tương thích; bản khóa ghi bộ đã cài thử.

## Tạo thư viện và mở lại

Chọn một đường dẫn bền vững **ngoài worktree dùng thử**. Ví dụ dưới đây là thư viện
mới; không dùng `-Create` cho thư viện đã có:

```powershell
powershell -NoProfile -ExecutionPolicy RemoteSigned -File ./Start-Studio.ps1 `
  -Python "$PWD/.venv/Scripts/python.exe" -Database 'E:/StudioLibraries/demo/library.sqlite3' -Create
```

Mở **http://127.0.0.1:8766/**. Giữ cửa sổ PowerShell đang chạy.
Lần sau dùng cùng lệnh và bỏ `-Create`. Launcher dùng được từ thư mục khác nếu
truyền đường dẫn tuyệt đối tới launcher, Python và database. Có thể dùng `-Port 8767`.
Lưu các bản nháp trong Studio trước khi đóng; nhấn **Ctrl+C** tại cửa sổ máy chủ để dừng.
Khởi động lại mở đúng thư viện cũ và các tác vụ đã lưu. Bản nháp chưa lưu chỉ ở trong trang.

Trong **Cài đặt**, kiểm tra đường dẫn thư viện và schema trước khi nhập dữ liệu.
Chọn sai đường dẫn hoặc database bị chuyển đi sẽ báo lỗi; không tự tạo thư viện rỗng.
Không di chuyển file SQLite khi Studio còn chạy.

Ý định mở/tạo/nâng cấp được kiểm tra tại lúc mở SQLite, sau khi giữ cổng. Nếu file
biến mất giữa hai bước, mở thường và `--migrate` đều thất bại, không tạo file thay
thế hoặc backup giả. `-Create` chỉ chiếm một tên file chưa tồn tại bằng thao tác độc
quyền; nếu cửa sổ khác vừa tạo file đó, lệnh từ chối và giữ nguyên byte của cửa sổ kia.
Kiểm tra đúng thư viện trước khi bỏ `-Create` để mở lại. Nếu quá trình tạo mới bị ngắt,
file chưa khởi tạo có thể được giữ để kiểm tra; không tự xóa/ghi đè, hãy dùng một đích
mới chưa tồn tại. Nâng cấp vẫn cần backup nhất quán và xác nhận rõ như dưới đây.

## Thư viện cũ và nâng cấp v8

v8 mở trực tiếp. Các phiên bản được hỗ trợ: Phase 1/v0, v2, v3, v4, v5, v6, v7.
Ứng dụng từ chối database khác loại, schema tương lai và liên kết dữ liệu bị lỗi.
**Dừng mọi workspace cũ**, sao lưu, và chỉ chạy sau khi chủ thư viện đồng ý:

```powershell
& ./.venv/Scripts/python.exe -m tools.script_workspace.server `
  --database 'E:/StudioLibraries/demo/library.sqlite3' --migrate
```

Lệnh tạo backup nhất quán `.schemaN-<id>.bak` (Phase 1: `.phase1-<id>.bak`) bên cạnh
database, rồi nâng cấp trong transaction. Không xóa backup. Không mở lại thư viện
nâng cấp bằng workspace cũ. Loader cũ từ chối v8 để tránh mất dữ liệu.
Launcher không tự nâng cấp; không có schema v9 trong RC này.

## Sao lưu và phục hồi

Lưu công việc, dừng mọi Studio đang dùng cùng database. Dùng SQLite backup để chụp
nhất quán; đích phải chưa tồn tại. Chạy từ checkout có môi trường đã cài:

```powershell
@'
import sqlite3,sys
from pathlib import Path
from contextlib import closing
source,target=map(Path,sys.argv[1:])
with closing(sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True)) as a:
    with target.open('xb'), closing(sqlite3.connect(target.resolve().as_uri()+'?mode=rw',uri=True)) as b:
        a.backup(b)
        assert b.execute('PRAGMA integrity_check').fetchone()==('ok',)
        assert not b.execute('PRAGMA foreign_key_check').fetchall()
'@ | & ./.venv/Scripts/python.exe - 'E:/StudioLibraries/demo/library.sqlite3' 'E:/StudioLibraries/demo/backup-20261208.sqlite3'
```

Để phục hồi: dừng Studio; giữ database lỗi cùng journal/WAL nếu có để kiểm tra sau;
**sao chép backup sang tên mới chưa tồn tại** rồi mở đường dẫn phục hồi bằng Studio
tương thích. Không ghi đè/xóa bản gốc. Backup schema cũ cần đồng ý nâng cấp bản sao.
Nếu ngắt lúc migration, mở lại vẫn yêu cầu `--migrate`; backup giữ snapshot trước nâng cấp.
Đừng đổi `user_version` bằng tay hoặc tự sửa liên kết để ép mở.

## Thử dữ liệu tổng hợp và cập nhật

Xem [RC 11A](RELEASE_CANDIDATE.md) để mở thư viện demo đã chuẩn bị hoặc dựng lại
327 chương qua chính giao diện. Demo có nhãn synthetic; thao tác duyệt trong demo
không phải nghiệm thu của chủ sở hữu.

Khi cập nhật: lưu/dừng ứng dụng, sao lưu thư viện, checkout **commit đã được review**
trong thư mục riêng, cài đúng phụ thuộc, kiểm tra đường dẫn và schema rồi mở lại.
Giữ checkout cũ để tham chiếu, không hạ schema hoặc mở database mới bằng code cũ.
Không dùng `git reset --hard`, xóa worktree hoặc database để cập nhật.

## Khi gặp lỗi

| Hiện tượng | Cách xử lý |
| --- | --- |
| Không tìm thấy thư viện | Kiểm tra đường dẫn tuyệt đối; bỏ `-Create` nếu muốn mở thư viện cũ. Không tạo mới để chữa lỗi đường dẫn. |
| Không thể mở cổng | Dừng Studio cũ hoặc chọn cổng khác; lần khởi động thất bại không tạo/migrate database. |
| Không thể truy cập / thư viện đang bận | Giữ nháp trong trang; kiểm tra file/quyền ghi, dừng workspace khác rồi thử lại. |
| Cần nâng cấp / không tương thích | Kiểm tra phiên bản code; sao lưu, dừng loader cũ và xác nhận rõ trước `--migrate`. |
| Liên kết dữ liệu bị lỗi | Giữ bản lỗi, phục hồi backup sang đường dẫn mới; không tự sửa lịch sử. |
| Thiếu PIL/jsonschema/yaml | Dùng đúng `-Python` của môi trường đã cài bản khóa. |
| Chữ Việt lỗi khi xuất log | Đặt `$env:PYTHONUTF8='1'` trong cửa sổ hiện tại rồi chạy lại; không đổi dữ liệu. |
| PowerShell chặn file | Dùng lệnh `-ExecutionPolicy RemoteSigned` ở trên cho lần chạy; không đổi policy toàn máy. |
| Preview cũ / cửa sổ khác đã lưu | Giữ nháp, đọc lại đích đã lưu và xem trước lại; không bỏ qua revision/token. |

Chỉ dùng URL loopback đã in; server không phải dịch vụ công cộng có tài khoản.
Các gói/tệp xuất do người dùng chủ động bàn giao. Xem giới hạn và checklist còn chờ
trong [ghi chú RC](RELEASE_CANDIDATE.md).
