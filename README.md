# Story Intelligence Platform

Studio helps editors turn long-form sources into grounded Vietnamese narration scripts. See [current product and research status](docs/PROJECT_STATE.md#current-milestone) and the [coding task map](docs/engineering/AGENT_WORKFLOW.md#task-map).

## Bắt đầu nhanh

Studio chạy cục bộ, không cần khóa API. Làm theo [hướng dẫn cài đặt](docs/guides/script-workspace/QUICK_START.md) và [quy trình viết](docs/guides/script-workspace/VIET_VOI_STUDIO.md). Trên Windows, dùng [Start-Studio.ps1](Start-Studio.ps1) với `-Database` trỏ tới thư viện ngoài worktree. Chỉ thêm `-Create` để tạo thư viện mới. Mở địa chỉ máy chủ in ra (mặc định http://127.0.0.1:8766/).

### Chạy một tập từ dữ liệu mẫu

[Pipeline thử nghiệm](docs/research/pipeline/STORY_PIPELINE_PROTOTYPE_V0.md) có thể gọi nhà cung cấp. Chỉ chạy khi đã được phép.

Từ thư mục gốc repo, dùng Python 3.13 trở lên. Nếu chưa có `.env`, tạo từ [`.env.example`](.env.example). Cấu hình `GEMINI_API_KEY_1` và `GEMINI_MODEL` cục bộ. Không commit `.env`. Lệnh dưới chạy một tập gồm chương 1 theo [manifest mẫu tiếng Nhật](data/sample/otonari_no_tenshi/wn_jp/LIGHT_NOVEL_SOURCE_MANIFEST_SAMPLE_V0.yaml). Xem cách chọn model trong [hướng dẫn pipeline](docs/guides/HUONG_DAN_PIPELINE.md).

```sh
python -m pip install -r requirements-canonical-story.txt -r requirements-story-extraction-gemini.txt
python -m tools.story_pipeline.run_pipeline --provider gemini --chapters 1
```

### Tìm bản nháp và báo cáo duyệt

Mở thư mục lần chạy trong `.local/story_pipeline_runs/<id>/`. Đường dẫn cụ thể được in ở dòng `run dir:`.

- `script_final.md` chứa bản nháp kịch bản. `script_final.txt` chỉ chứa lời dẫn.
- `report.md` ghi kết quả kiểm tra và lý do nếu bản nháp **Cần duyệt**.
- `review.html` là trang duyệt để đọc kịch bản cạnh brief và nguyên văn nguồn.

### Tìm code và chạy test offline

Mã pipeline nằm trong [`tools/story_pipeline/`](tools/story_pipeline/), với [`run_pipeline.py`](tools/story_pipeline/run_pipeline.py) là điểm chạy một tập. Bộ test offline nằm trong [`tests/story_pipeline/`](tests/story_pipeline/) và chạy bằng mô hình giả.

```sh
python -m tools.ci.run_tests --suite story_pipeline
```

## Foundation Documents

- [Product Vision](docs/PRODUCT_VISION.md)
- [MVP Scope](docs/MVP_SCOPE.md)
- [Architectural Principles](docs/ARCHITECTURAL_PRINCIPLES.md)
- [Target Architecture](docs/TARGET_ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Decisions](docs/DECISIONS.md)
- [Project State](docs/PROJECT_STATE.md)
