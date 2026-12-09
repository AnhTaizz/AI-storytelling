# Studio RC 11A · ghi chú và nghiệm thu sau

Ứng viên kỹ thuật, chờ independent review. Không phải bản phát hành production.
[Đặc tả chủ sở hữu](../../engineering/STUDIO_PHASE11A_RELEASE_READINESS_V1.md),
[cài đặt/mở/sao lưu](QUICK_START.md), [audit và số đo](../../engineering/STUDIO_RC11A_AUDIT.md).

## Phiên bản và thay đổi

Nền đã review: merge Phase 10 `12b95d36eddcfb17cfcd6b7056edd3a3f0906996`.
Parent `ca1a29c6473ea406dd65f92234690db2a66dca40` + accepted HEAD
`879285f0e249a5a37eb54ba0bf9d2a4d9d2a5a04`; tree hai phía đều
`2970c969e4a8ed76530775680a0dbdd356a4236b`. CI trước merge `48029522350`,
sau merge `48045002841` thành công. Branch Phase 10 được khôi phục đúng accepted HEAD.

RC thêm ba sửa lỗi nhỏ: request không tạo lại database bị mất; chiếm cổng trước khi
tạo/nâng cấp thư viện; từ chối liên kết foreign key lỗi trước khi mở/migrate.
Ctrl+C đóng máy chủ sạch. Không đổi schema v8, prompt mặc định hay logic sinh truyện.
Thêm fixture/browser journey, kiểm tra phục hồi và tài liệu. Không thêm tính năng sản phẩm.

Follow-up F1 sau review `8482f25`: truyền rõ ý định mở/tạo/nâng cấp tới initializer.
Mở thường/nâng cấp chỉ kết nối file đã có; tạo mới chiếm tên file độc quyền ngay tại
biên khởi tạo và từ chối file vừa xuất hiện ở cửa sổ khác. Không tự xóa file của lần
tạo bị ngắt. Backup cũng dùng đích độc quyền; khóa/transaction migration và kiểm tra
foreign key được giữ. Fixture tổng hợp dùng `create=True` rõ ràng; không còn mặc định
tạo ngầm trong `Workspace`. Schema vẫn v8, không thay đổi dữ liệu đã lưu.

Commit chính xác của ứng viên là HEAD của PR 11A. Bản cục bộ được pin bằng detached
checkout và file `RC11A.json` ghi full SHA/tree, phiên bản Python/phụ thuộc và hash
thư viện synthetic. Kiểm tra `git rev-parse HEAD` khớp manifest trước khi dùng.
Sau khi review thay đổi HEAD, dựng **checkout mới** từ revision mới, không âm thầm cập nhật RC.

## Bản cục bộ đã chuẩn bị

Các vị trí dưới đây thuộc máy phát triển; không đưa database vào Git:

- Checkout F1 tách biệt: `E:/ProjectDE/AI-storytelling/.local/studio-rc-phase11a-f1`.
- Python sạch: `E:/ProjectDE/AI-storytelling/.local/studio-rc11a-f1-env/Scripts/python.exe`.
- Thư viện tổng hợp: `E:/ProjectDE/AI-storytelling/.local/studio-rc11a-f1-demo-02/shared library.sqlite3`.
- Dữ liệu nhập/backup phục hồi/exports/evidence: các thư mục `materials`, `downloads`
  và file `recovery.json`, `journey.json`, `RC11A.json` bên cạnh thư viện.
- Launcher tiện dụng: `E:/ProjectDE/AI-storytelling/.local/Start-Studio-RC11A-F1.ps1`.

```powershell
powershell -NoProfile -ExecutionPolicy RemoteSigned -File E:/ProjectDE/AI-storytelling/.local/Start-Studio-RC11A-F1.ps1
```

URL **http://127.0.0.1:8812/**, Ctrl+C để dừng. RC dùng cổng riêng, khác mặc định8766
của workspace thông thường. Không mở database owner hay môi trường
Phase 6. Manifest cùng checkout và demo tồn tại ngoài worktree phát triển 11A.

RC cũ `studio-rc-phase11a` ở `8482f25`, môi trường `studio-rc11a-env`, demo
`studio-rc11a-demo-04` và launcher `Start-Studio-RC11A.ps1` (cổng8811) vẫn giữ nguyên.
F1 có checkout, môi trường, thư viện và manifest riêng; không cập nhật đè bản cũ.

## Dựng lại demo độc lập

Từ checkout RC, cài phụ thuộc theo quick-start. Muốn tự nhập bằng tay, tạo **đích mới**:

```powershell
& ./.venv/Scripts/python.exe tests/script_workspace/release_fixture.py 'E:/StudioLibraries/rc-inputs-new'
```

Không tạo database. Builder từ chối thư mục đã tồn tại; `checksums.json` ghi mọi byte
đã tạo. Khởi tạo truyện mã **rc-rain**, ngôn ngữ **vi**; nhập `manifest.json` cùng
327 TXT trong `chapters`; tập 1 chương **2–3**, tập 2 **4–6**. Ghim nguồn tập 2,3 và
lịch sử 1; roster/Brief là tổng hợp. Chọn `memory_1..3.json`, đề xuất binding theo
hash rồi xem lại trước xác nhận. `narration-30m.json`/`60m.json` là phản hồi tổng hợp
để nhập Workbench, không phải sản phẩm LLM hay minh chứng chất lượng.

Để tự động dựng đúng journey đã kiểm chứng, dùng Node 22+ và Edge cài sẵn:

```powershell
$env:PYTHONUTF8='1'
$env:WORKSPACE_PYTHON="$PWD/.venv/Scripts/python.exe"
$env:WORKSPACE_RELEASE_ROOT='E:/StudioLibraries/rc-journey-new'
node tests/script_workspace/browser_smoke.mjs .local/rc-screenshots
Remove-Item Env:WORKSPACE_RELEASE_ROOT
```

Đích phải chưa tồn tại. Harness tạo **một** truyện qua UI, 19 mốc có assertion, giữ
SQLite, source/response bytes, backup/restore, ZIP và số đo; khởi động lại máy chủ
thật rồi kiểm tra tác vụ Critic chưa nhập phản hồi. API chỉ đọc để assertion/export;
khởi tạo/nhập/lưu/promotion/pin đi qua các nút và form Studio. Không gọi LLM.
Các bài kiểm thử Phase 1–10 bình thường không dùng biến này và vẫn chạy nguyên vẹn.

## Checklist 11B · chỉ chủ sở hữu đánh giá

Các ô để trống. Kết quả tự động synthetic không thay chủ sở hữu chấp nhận UX.

- [ ] Cài/mở/dừng/khởi động lại đúng thư viện; đọc được lỗi tiếng Việt.
- [ ] Tạo/tìm/sửa/lưu trữ truyện; hai mùa cùng tập 1 tách lịch sử.
- [ ] Nhập nhiều chương, xem missing/duplicate/layout, tiếp tục lô và đọc đúng revision.
- [ ] Nhân vật/alias/đại từ/cách đọc: xử lý conflict, xác nhận, giới hạn chương và xuất riêng.
- [ ] Nhập Script JSON/TXT và phản hồi độc lập; nhìn rõ xuất xứ và input không biết.
- [ ] Biên tập, đối chiếu nguồn, so sánh/khôi phục version; nháp được bảo vệ khi chuyển/lỗi.
- [ ] Đọc timeline/quan hệ/evidence theo cutoff; xác nhận task đúng package ID/hash.
- [ ] Planner → Writer, Compression, Quality Center và Critic offline dễ hiểu; không lẫn M1/M9.
- [ ] Chọn chính xác pin sản xuất; bản nháp mới không thay pin, thay pin có xác nhận/reset.
- [ ] TXT/JSON/handoff ZIP đúng version; validator độc lập thành công.
- [ ] Tự chuyển TXT và từ điển sang AI-Voice-Studio nếu muốn; không có importer ZIP tự động.
- [ ] Dùng bàn phím, màn hình laptop/điện thoại; ghi bất tiện và lỗi thực tế trước chấp nhận.

## Giới hạn đã biết

Local single-owner server, chưa là server đa người dùng có auth. Cần sao lưu thư viện,
giữ nháp trước restart; bản nháp chưa lưu không bền vững. Không tự phục hồi lịch sử bị lỗi.
327 chương test ngắn theo fixture, không đại diện mọi corpus/ảnh/độ dài chương;
preview toàn bộ vẫn cần chờ, apply theo ≤25 chương/3 MiB và chọn lại để resume.
Narration dài lặp có chủ ý để đo tải; chưa kiểm chứng giọng kể hay độ trung thành thật.
Kiểm tra tên/đại từ/critic đều advisory; thông tin unknown bị giữ conservative.
Chưa có benchmark tốc độ/SLA, screen-reader audit thủ công hoặc UX owner thực tế.
Không tự tải model, gọi provider, TTS, xử lý video hoặc điều phối nhiều ứng dụng.

11A xong kỹ thuật vẫn chờ review; **11B và 11C pending**, M9 paused/formally unevaluated.

## Ảnh từ cùng journey tổng hợp

Hai candidate dài được đọc song song:

![So sánh candidate synthetic trên desktop](release-readiness/rc-candidates-desktop.png)

Nháp mới nhất #2 và pin sản xuất #1 được phân biệt:

![Bản sản xuất và gói bàn giao đúng version](release-readiness/rc-production-desktop.png)

Màn hình hẹp390px, chữ Việt không làm tràn document:

![Candidate trên màn hình hẹp](release-readiness/rc-mobile.png)
