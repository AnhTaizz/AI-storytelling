# Bản đồ AI-storytelling

Mốc đối chiếu main 1f5a8c32. Đây là bản đồ chọn lọc, không phải danh sách toàn bộ file. Kiểm lại nhánh thực tế trước khi code. Xem thêm [kiến trúc đích](../TARGET_ARCHITECTURE.md), [roadmap](../ROADMAP.md), [trạng thái](../PROJECT_STATE.md), [quy trình agent](../engineering/AGENT_WORKFLOW.md).

## Cấu trúc vật lý

```text
AI-storytelling/
├── README.md
├── AGENTS.md, CLAUDE.md
├── Start-Studio.ps1
├── .github/workflows/ci.yml
├── docs/
│   ├── PROJECT_STATE.md, ROADMAP.md, DECISIONS.md, TARGET_ARCHITECTURE.md
│   ├── engineering/               quy trình agent, CI, review
│   ├── product/                   chuẩn UX
│   ├── guides/script-workspace/   cách dùng Studio, mẫu kể chuyện
│   ├── contracts/                 hợp đồng, có vùng khóa
│   ├── research/                  giao thức và nghiên cứu dùng chung
│   └── campaigns/                 MỚI · prompt và kế hoạch cho agent
│       ├── START.md, README.md, ARCHITECTURE_VI.md, QUEUE.json
│       ├── plans/
│       └── templates/
├── tools/
│   ├── script_workspace/          Studio, server.py, workspace.py
│   ├── story_pipeline/            prototype Brief → Plan → Script → Critic → Revision
│   ├── llm_infra/                 hạ tầng provider và routing
│   ├── story_extraction/          nghiên cứu trích xuất
│   ├── canonical_story/           tham chiếu đã đóng băng
│   ├── story_ingestion/           tham chiếu đã đóng băng
│   └── ci/                        policy và quality gates
├── tests/
│   ├── TEST_CATALOG.md
│   ├── script_workspace/          có browser_smoke.mjs
│   └── story_pipeline/
├── schemas/                       schema dùng chung
├── benchmarks/                    bộ đánh giá, có vùng khóa
├── data/sample/                   fixture và corpus theo chính sách từng nguồn
└── .local/                        Git bỏ qua
    ├── research/x1_roshidere/      giữ lịch sử nghiên cứu và pilot cũ
    ├── story_pipeline_runs/       đầu ra prototype
    └── campaigns/                 MỚI · agent tự tạo lúc chạy
        ├── ACTIVE.json
        ├── proposals/<id>/TASK.md
        └── runs/<group>/<run-id>/
            ├── spec/
            ├── STATE.json, LEDGER.jsonl, RESUME.md
            ├── evidence/
            └── owner_review/
```

Thư viện SQLite thật và DB thử ở hai vị trí riêng ngoài worktree. Không sao chép vào docs. Git không bỏ qua toàn bộ data/sample. Không git add hàng loạt.

## Phân tách trách nhiệm

- docs/campaigns chứa chỉ thị điều phối, không phải prompt Writer lúc runtime. Mẫu Yuna giữ đúng nơi quản lý trong guides hoặc code. Không tạo bản thứ hai dễ lệch.
- Studio local-first là điểm vào sản phẩm. Browser → server.py → workspace.py → thư viện SQLite → bản lưu → Quality Center → owner duyệt → xuất tệp. Offline Workbench cho phép chuẩn bị tác vụ, nhận phản hồi thủ công. Prototype story_pipeline là nhánh thử nghiệm riêng có thể gọi provider khi được phép.
- Trên PR #87 tại mốc kiểm tra, pilot_workflow.py và Start-P1Pilot.ps1/Stop-P1Pilot.ps1 là phần thử. Phải chứng minh đường gọi Studio thực trước khi nhận đã tích hợp. Kiểm lại #83–86 cho hướng dẫn và các tiện ích chưa vào main.
- Voice và Media là ứng dụng riêng, không dùng chung DB. Sidecar thử nghiệm không tự thay hợp đồng export.
- Lộ trình chính thức R0 → R1/R2/R3 → R4 → R5. X1–X3 là lịch sử thí nghiệm. P1 là công việc kỹ thuật hỗ trợ R0. Đọc DEC-048 và DEC-050 trước đề xuất thay đổi.
- Khi chuyển worktree, chỉ các file đã được theo dõi và hiện diện trên nhánh đó đi theo Git. Trỏ agent về checkout điều phối để tiếp tục checkpoint riêng. Không commit ACTIVE hoặc kết quả để chia sẻ trạng thái.
