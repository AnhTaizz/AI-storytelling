# Kể chuyện tuần tự với Narrative V4

Đây là mẫu Direct Writer tùy chọn cho [Workbench](WORKBENCH.md). Mẫu giữ cách kể tuần tự và nén chọn lọc. V4 là phiên bản lời hướng dẫn, không thay đổi Script/v0, mẫu mặc định hay tiêu chuẩn M9.

## Dùng trong Studio

1. Chọn đúng truyện, tập, bản nguồn và chương cuối. Trong **Viết với AI**, chọn mẫu Direct Writer tiếng Việt và đầu ra JSON.
2. Tại **Tạo / sửa mẫu**, đặt tên “Narrative V4 · Kể tuần tự”. Thay toàn bộ chỉ dẫn bằng nội dung [NARRATIVE_V4.txt](NARRATIVE_V4.txt), giữ chiến lược Direct Writer rồi lưu phiên bản mới.
3. Nhập ba mốc độ dài theo bảng. Kiểm tra lại tham số và phạm vi trong prompt đã xuất. Tạo tác vụ mới cho mỗi cấu hình. Với lần thử trực tiếp, để trống bộ nhớ và ghi chú bổ sung.
4. Dùng prompt ở nơi được phép xử lý nguồn. Lưu JSON gốc trước khi chỉnh sửa. Nhập vào đúng tác vụ, chạy Duyệt chất lượng rồi đối chiếu lời kể với nguồn.

## Chọn độ dài

Đếm theo khoảng trắng trong lời kể tiếng Việt. Với bản dịch đầy đủ cùng phạm vi dài N đơn vị, dùng tối thiểu làm tròn lên 0,40 × N, mục tiêu gần 0,50 × N và tối đa làm tròn xuống 0,60 × N. Nếu chưa có bản dịch, ghi rõ ước tính. Không suy ra phần trăm sự kiện được giữ từ độ dài.

| Cấu hình F1 minh họa | Tối thiểu | Mục tiêu | Tối đa | Phút tại mục tiêu, 220 đơn vị/phút |
|---|---:|---:|---:|---:|
| Giữ 40–60% với N ước tính 19.250 | 7.700 | 9.625 | 11.550 | 43,8 |
| Giới hạn thời lượng với tốc độ giả định 220 | 4.400 | 5.000 | 5.600 | 22,7 |

Dòng thứ hai chỉ đạt khoảng 26% tại mục tiêu. Để vừa giữ 40–60% vừa thử 20–30 phút, chọn mạch truyện ngắn hơn rồi tính lại N. Đo thời lượng thực tế bằng bản đọc. Với 180 đơn vị/phút, 5.600 đơn vị đã vượt 31 phút.

## Tạo prompt riêng từ bản xuất X1 trên Windows

Chạy tại gốc repo trong PowerShell với Python 3.13. Đoạn dưới chỉ đọc bản xuất Direct Writer tiếng Anh đã có trong thư mục cá nhân. Nó giữ nguyên schema và dữ liệu nguồn, tạo hai tệp mới cạnh bản cũ. Không gọi API. Không đưa tệp riêng vào Git. Nếu đổi số chương, hãy tạo lại bản xuất và cập nhật số đếm tương ứng.

```powershell
@'
import json
from pathlib import Path

folder = Path(".local/research/x1_roshidere/prompts")
src = (folder / "F1_EN_DIRECT.txt").read_text(encoding="utf-8-sig")
guide = Path("docs/guides/script-workspace/NARRATIVE_V4.txt").read_text(encoding="utf-8-sig")
lines = src.splitlines(keepends=True)
indices = [i for i, line in enumerate(lines) if line.startswith("{") and '"target"' in line and '"minimum"' in line and '"maximum"' in line]
if len(indices) != 1:
    raise SystemExit("Expected exactly one X1 parameter line")
i = indices[0]
params = json.loads(lines[i])
tail = "".join(lines[i+1:])
data = json.loads(tail.rstrip().splitlines()[-1])
if (data["scope"]["fixture"] != "F1" or params.get("source_language") != "en"
        or params.get("output") != "json" or not data["current"].strip()
        or "story_pipeline/script_v0" not in tail):
    raise SystemExit("Check F1 source, scope and schema")
for mode, low, goal, high in [("ratio",7700,9625,11550),("short",4400,5000,5600)]:
    config = dict(params, minimum=low, target=goal, maximum=high, wpm=220)
    output = folder / ("F1_V4_" + mode + ".txt")
    body = guide.rstrip() + "\n\n" + lines[i-1] + json.dumps(config, ensure_ascii=False) + "\n" + tail
    if output.exists():
        if output.read_text(encoding="utf-8") != body:
            raise SystemExit("Different output already exists: " + str(output))
        print("Unchanged:", output)
        continue
    with output.open("x", encoding="utf-8", newline="\n") as f:
        f.write(body)
    print(output)
'@ | py -3.13 -
```

Ưu tiên đọc thử `F1_V4_ratio.txt` nếu mục tiêu là độ cô đọng. Để so sánh phong cách giữa các phiên bản, giữ cùng nguồn, model, ba mốc độ dài và điều kiện chạy. Hai cấu hình trên đo hai yêu cầu độ dài khác nhau. Không gộp điểm.

## Phiếu duyệt một bản

Ghi phiên bản nguồn, chương cuối, model, cấu hình, ngày chạy, số đơn vị lời kể, N thực hoặc ước tính, thời lượng đọc và số phút sửa. Lưu bản thô riêng. Mỗi lỗi ghi mã đoạn B, vị trí nguồn, câu cần sửa và lý do.

- **Kiểm tra bắt buộc**. JSON hợp lệ theo Script/v0, lời kể trong khoảng đã chọn. So từng cảnh với nguồn. Đánh dấu cần sửa nếu thêm sự kiện hoặc thoại, sai người nói, biến suy nghĩ thành lời nói, đảo trình tự hay lộ bí mật sớm. Ví dụ, nhân vật nghĩ bạn mình không hiểu ngoại ngữ thì lời kể không được xác nhận suy nghĩ đó là sự thật.
- **Đọc thành tiếng**. Chấm riêng từ 1 đến 5 cho mở đầu đúng cảnh mà vẫn cuốn, giọng kể tự nhiên, lời bình duyên dáng đúng lúc, câu dễ đọc và nhịp cảnh. Mức 1 cần viết lại, 3 cần sửa cục bộ, 5 có thể giữ nguyên. Ghi câu làm người nghe muốn tua qua hoặc hụt hơi.
- **Kiểm tra nén**. Thử bỏ một đoạn phụ. Nếu mất nguyên nhân của phản ứng sau đó, khôi phục chi tiết cốt lõi. Nếu đoạn chỉ nhắc lại điều người nghe đã hiểu, rút gọn. Nghe lại đoạn kết để kiểm tra thời điểm tiết lộ.

Điểm cảm nhận không thay thế đối chiếu nguồn hoặc nghiệm thu cá nhân. Nếu đầu ra bị cắt, ghi nhận lượt đó chưa hoàn tất và giữ nguyên bản gốc.
