# QA-01 · Quy định quản trị bằng chứng kiểm chứng (Evidence Governance)

Áp dụng cho mọi chiến dịch trong `docs/campaigns/`.

## 1. Bảng ánh xạ bằng chứng bắt buộc

Mỗi tiêu chí nghiệm thu khi báo cáo phải ghi đủ 10 trường:
- `requirement_id`
- `status` (`PASS`, `FAIL`, `BLOCKED`, `SKIPPED`, `NOT_EVALUATED`)
- `evidence_type` (theo bậc xác minh mục 2)
- `evidence_path`
- `tested_commit`
- `tested_tree`
- `command` (hoặc thao tác tái lập)
- `exit_code` (nếu áp dụng)
- `observed_result`
- `limitations`

## 2. Thang bậc xác minh (không tự suy rộng lên bậc cao hơn)

1. `IMPLEMENTED` — Mã nguồn tồn tại, chưa có test xác minh.
2. `UNIT_TESTED` — Đã chạy unit/module test cục bộ.
3. `INTEGRATION_TESTED` — Đã chạy đầy đủ `tools.ci.check` và `--coverage --base origin/main` trên cây tích hợp.
4. `BROWSER_TESTED` — Đã thao tác trực tiếp qua trình duyệt thật (Playwright/CDP), gồm restart và đọc lại byte thực tế.
5. `REAL_DATA_VERIFIED` — Đã kiểm chứng trên artifact dữ liệu thật đủ binding (không dùng fixture thay thế).
6. `OWNER_ACCEPTED` — Chủ dự án trực tiếp nghiệm thu và ký duyệt (AI không được tự gắn nhãn này).

## 3. Tám điều cấm bắt buộc

1. Không dùng silent fallback khi thiếu artifact đầu vào (phải báo `MISSING_ARTIFACT`).
2. Không tự tạo bằng chứng nguồn (`source_refs`, `source_excerpts` giả hoặc tin boolean `source_binding_verified` từ client).
3. Không dùng fixture (`MOCK`, `SYNTHETIC_REPLAY`) làm bằng chứng dữ liệu thật (`VERIFIED_REPLAY`).
4. Không công nhận kết quả ước lượng thủ công là đo thực tế (`actual_compression_pct = null`, `reference_status = NOT_EVALUATED` khi thiếu mẫu đối chứng cùng phạm vi).
5. Không suy ra tích hợp cộng dồn thành công từ CI từng PR riêng lẻ.
6. Không công nhận owner approval từ đánh giá AI.
7. Không công nhận `PASS` khi thiếu bằng chứng kiểm chứng cụ thể.
8. Không thay đổi tiêu chí nghiệm thu sau khi thấy kết quả để hợp thức hóa thất bại.

## 4. Checklist độc lập trước khi đóng chiến dịch

- [ ] Toàn bộ finding `CRITICAL`/`HIGH` đã có test hồi quy và bằng chứng trước/sau.
- [ ] Mọi cổng CI bắt buộc chạy trên đúng `HEAD` cuối và cây tích hợp cộng dồn.
- [ ] Phân tách rõ `ENGINEERING_STATUS`, `REPLAY_STATUS`, `OWNER_PILOT_STATUS`, `INTEGRATION_STATUS`.
- [ ] Gói bàn giao ZIP đã giải nén thử vào đường dẫn có khoảng trắng và khớp 100% SHA-256 trong manifest.
- [ ] Không có dữ liệu riêng tư, DB, secret hoặc đường dẫn cá nhân trong Git hoặc ZIP bàn giao.
