# STORYTELLING_HANDOFF/v1

Gói bàn giao biên tập ngoại tuyến. Producer là Script Workspace; chưa có native importer cho gói này trong AI-Voice-Studio. Không chứa lệnh chạy, âm thanh, bản chia đoạn TTS hoặc quyền tạo giọng.

## Tệp và giới hạn

ZIP chỉ cho phép các tên ở bảng dưới, không thư mục, đường dẫn, symlink, mã hóa hay tên trùng. Tối đa 8 MiB ZIP và 12 MiB tổng nội dung giải nén. Lời dẫn tối đa 1 triệu code point Unicode / 4 MiB UTF-8, theo giới hạn importer đã kiểm tra của Voice Studio. Workspace từ chối khi vượt giới hạn; không tự chia hoặc rút gọn.

| Tệp | Nội dung |
| --- | --- |
| `manifest.json` | Bắt buộc. `format`, `package_id`, `created`, các định danh và checksum bên dưới. |
| `narration.txt` | Bắt buộc. UTF-8; nối nguyên văn `sections[].text` bằng đúng hai LF. Không trim, chuẩn hóa Unicode, thay tên hay thêm newline cuối. Newline đã có trong từng đoạn được giữ. |
| `script.json` | Bắt buộc. Script v0 của đúng bản sản xuất; giữ thứ tự và beat IDs. |
| `pronunciation.json` | Khi chọn và có quy tắc đủ điều kiện. `STORYTELLING_PRONUNCIATION/v1`; snapshot revision/library_revision, rules và conflicts theo chính sách Character Workspace. `entries` chứa cặp `source` / `target` tương thích các trường của từ điển Voice Studio; không phải tệp bulk-import native. |
| `references.json` | Khi có tham chiếu đủ điều kiện. `STORYTELLING_REFERENCES/v1`; tách `current` và `historical`. Chỉ tham chiếu đúng script version, phân giải được, thuộc phạm vi và đúng revision trong bộ nguồn đã ghim. Mỗi mục chứa section_id, source_revision, collection_id và SOURCE_PASSAGE_REF_V0. |
| `glossary.json` | Tùy chọn. STORY_GLOSSARY/v0 theo chương cuối tập; bỏ source_refs/import_sources để không bàn giao đường dẫn/provenance cục bộ. |

Không kèm nguyên tác, đoạn trích nguồn, byte nguồn gốc, tên tệp nhập, đường dẫn SQLite, source root, ghi chú sản xuất hay ghi chú tham chiếu. Lời dẫn/kịch bản do chủ sở hữu cung cấp vẫn được giữ nguyên; producer không tự biên tập nội dung đó.

## Manifest

| Nhóm | Trường |
| --- | --- |
| Định danh | `story_id`, `season_id`, `episode_id`, `episode_number`, `chapter_range`, `script_version`, `production_version`, `section_ids` |
| Nguồn | `source_selection_revision`, `source_collection`, `source_revisions[]` với role/current hoặc historical, revision, document_id, chapter, collection_id, document_version (SHA256 văn bản chuẩn bị), fingerprint |
| Cách đọc | `pronunciation_revision`, `character_revision`, `pronunciation_rules_fingerprint` |
| Trạng thái | `manual_review`, `formal_m1_m9_gate: not_evaluated_by_workspace` |
| Minh bạch | `verification.mode`, `factual_correctness: not_verified`, `source_selection_valid`, `uncovered_sections`, `excluded_references` |
| Thống kê | `narration_units` theo bộ đếm pipeline hiện có, `estimated_seconds`, `options.wpm`; chỉ là ước tính |
| Tệp | `files[filename].sha256` và `.bytes` kiểm tra đúng byte xuất; manifest không tự chứa hash của chính nó |
| Consumer | Repository/ref đã kiểm tra, `native_package_import: false`, luồng TXT và từ điển thủ công |

`manual_unverified` luôn mang nhãn nguồn chưa xác minh; không kèm references.json. Không có phạm vi chương thì cũng không kèm cách đọc theo chương hoặc glossary. `selected_references` cần bộ nguồn đã ghim hợp lệ, nhưng định vị cơ học không xác minh đúng sự kiện. Các đoạn không có tham chiếu luôn được liệt kê. Tham chiếu tương lai, chưa phân giải, chưa xác minh hoặc ngoài bộ nguồn đã ghim bị loại và đếm riêng. Tên dùng chung bởi nhiều nhân vật bị loại khỏi quy tắc phát âm, kể cả khi chỉ một người có hint đã xác nhận.

SHA256 của toàn ZIP lưu ngoài gói trong lịch sử SQLite và trả về khi tải. Mỗi lần xác nhận tạo ra snapshot mới. Các byte ZIP được lưu nguyên khối; tải lại không dựng từ metadata hiện tại. Production pin không tự đổi. Dữ liệu đầu vào có token xem trước; pin, tiến độ duyệt, lựa chọn nguồn, thư viện cách đọc, tham chiếu được kèm hoặc tùy chọn thay đổi sẽ yêu cầu xem trước/xác nhận lại. Bản nháp mới đơn thuần không thay bản ghim và không làm token của bản ghim hết hiệu lực.

## Consumer đề xuất và bằng chứng tương thích

Đã kiểm tra remote main AI-Voice-Studio tại `734db825436b24903233c5f32a2212642819097c`, đúng reference chủ sở hữu cung cấp:

- [CreatePage.importFile](https://github.com/AnhTaizz/AI-Voice-Studio/blob/734db825436b24903233c5f32a2212642819097c/frontend/src/main.tsx#L1017): TXT/Markdown tối đa 4 MiB, TextDecoder UTF-8 strict, đưa vào draft; không đọc ZIP hay Script JSON.
- [prepare_creation](https://github.com/AnhTaizz/AI-Voice-Studio/blob/734db825436b24903233c5f32a2212642819097c/src/voice_studio/ui_inputs.py#L8): TXT/Markdown UTF-8, tối đa 1 triệu ký tự.
- [Workspace.dictionary](https://github.com/AnhTaizz/AI-Voice-Studio/blob/734db825436b24903233c5f32a2212642819097c/src/voice_studio/workspace.py#L133) và [DictionaryPage](https://github.com/AnhTaizz/AI-Voice-Studio/blob/734db825436b24903233c5f32a2212642819097c/frontend/src/main.tsx#L2333): từng cặp source/target, scope global/channel/project, scope_id bắt buộc cho phạm vi không global; tên và target được chuẩn hóa NFC tại consumer.
- [Pronunciation Lab](https://github.com/AnhTaizz/AI-Voice-Studio/blob/734db825436b24903233c5f32a2212642819097c/frontend/src/quality.tsx#L1216) có JSON ứng viên schema v1 / Builder v2 riêng, gắn voice/model/scope và bước Owner duyệt. `pronunciation.json` của handoff không giả làm schema đó và không tự chuyển thành lựa chọn đã duyệt cho một giọng.

[Fixture ZIP tổng hợp](../../../tests/script_workspace/fixtures/storytelling-handoff-v1.zip) và [consumer proposal](../../../tests/script_workspace/fixtures/voice-studio-consumer-proposal-v1.json) là dữ liệu giả lập để xây importer sau này. Proposal yêu cầu consumer xác thực gói/hash/định danh trước khi tạo draft, giữ producer IDs làm provenance, chọn scope bằng AVS project/channel IDs, giữ văn bản gốc riêng và để consumer sở hữu segmentation/application. Đó là follow-up riêng ở AI-Voice-Studio, chưa triển khai trong PR này.

Validator hiện kiểm tra cấu trúc, danh mục đường dẫn, hash, định danh liên quan, phạm vi cơ học và round-trip lời dẫn. Không có nguyên tác trong ZIP nên validator ngoại tuyến không thể xác minh lại ý nghĩa sự kiện hoặc trích đoạn với toàn bộ nguồn. Snapshot chỉ ghi nhận các kiểm tra cơ học producer đã thực hiện tại lúc tạo.

Checksum đúng không thay thế kiểm tra nội dung. Validator tự nhóm tên phát âm theo chuẩn hóa NFC, chữ hoa/thường và khoảng trắng: một tên không được thuộc nhiều danh tính, và mọi quy tắc của cùng danh tính phải thống nhất hint cùng biến thể engine. Các dạng viết tương đương của cùng nhân vật vẫn được giữ; hint tương đương NFC được chấp nhận. Danh sách `conflicts` không phải căn cứ duy nhất để phát hiện xung đột.

Từng nhân vật glossary phải có `first_chapter` và `known_through` là số nguyên dương, theo thứ tự và không vượt chương cuối tập. Mốc chưa rõ, tham chiếu không xác định được chương hoặc bằng chứng sau mốc thông tin đều bị từ chối, kể cả khi `through_chapter` của tài liệu và mọi hash đều hợp lệ. Định dạng v1 và các gói hợp lệ hiện có không thay đổi; không cần nâng schema thư viện.

```powershell
python -m tools.script_workspace.handoff "D:\BanGiao\handoff-<id>.zip"
Get-FileHash -Algorithm SHA256 "D:\BanGiao\handoff-<id>.zip"
```

Đối chiếu checksum ZIP với lịch sử. Lệnh validator không mở/migrate thư viện và không gọi Voice Studio. Một validator PASS không phải Script Quality Gate PASS, phê duyệt giọng hay quyền dispatch TTS/GPU.
