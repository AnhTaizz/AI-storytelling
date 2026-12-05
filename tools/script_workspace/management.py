"""Story metadata, season identity and manual production records."""
import base64
import io
import json
import re
from datetime import datetime, timezone

from PIL import Image

STAGES = ("script", "review", "audio", "video", "publication")
STATES = ("todo", "doing", "done")


def text(value, limit=2000):
    if not isinstance(value, str) or len(value) > limit or "\0" in value:
        raise ValueError("Nội dung không hợp lệ hoặc quá dài.")
    return value.strip()


def required(value):
    value = text(value, 200)
    if not value:
        raise ValueError("Cần nhập tên.")
    return value


def story_id(value):
    value = required(value)
    if not re.fullmatch(r"[\w.:-]{1,200}", value):
        raise ValueError("Mã truyện không hợp lệ.")
    return value


def image_payload(encoded):
    raw = base64.b64decode(encoded, validate=True)
    if len(raw) > 2 * 1024 * 1024:
        raise ValueError("Ảnh vượt quá 2 MiB.")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            if image.format not in ("PNG", "JPEG") or image.width * image.height > 16_000_000:
                raise ValueError("Chọn ảnh PNG/JPEG tối đa 16 triệu điểm ảnh.")
            mime = "image/png" if image.format == "PNG" else "image/jpeg"
            image.verify()
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("Không đọc được ảnh.") from exc
    return raw, mime


def chapter_range(value):
    value = text(value, 100)
    if not value:
        return ""
    match = re.fullmatch(r"([1-9]\d*)(?:\s*[–-]\s*([1-9]\d*))?", value)
    if not match:
        raise ValueError("Phạm vi chương không hợp lệ.")
    first, last = int(match[1]), int(match[2] or match[1])
    if first > last:
        raise ValueError("Phạm vi chương bị đảo.")
    return str(first) if first == last else f"{first}–{last}"


def check_scope(db, episode, chapters):
    row = db.execute("SELECT chapters FROM episodes WHERE id=?", (episode,)).fetchone()
    if row is None:
        raise ValueError("Không tìm thấy tập.")
    if chapter_range(row[0]) != chapters and db.execute(
            "SELECT 1 FROM versions WHERE episode=? LIMIT 1", (episode,)).fetchone():
        prefix = "Phạm vi chưa khai báo, nguồn chưa được xác minh. " if not row[0] else ""
        raise ValueError(prefix + "Tập đã có kịch bản. Giữ nguyên phạm vi hoặc tạo tập mới / mùa thay thế.")


def manage(db, action, data):
    if action == "stories":
        rows = [dict(r) for r in db.execute("""SELECT id,title,metadata,archived,
            cover IS NOT NULL AS has_cover FROM stories ORDER BY title,id""")]
        for row in rows:
            metadata = json.loads(row["metadata"])
            metadata.pop("character_workspace", None)
            row["metadata"] = json.dumps(metadata, ensure_ascii=False)
        return rows
    if action == "story":
        identity = story_id(data["id"])
        if data.get("create") and db.execute("SELECT 1 FROM stories WHERE id=?", (identity,)).fetchone():
            raise ValueError("Mã truyện đã tồn tại. Chọn truyện để sửa thông tin.")
        title = required(data["title"])
        previous = db.execute("SELECT metadata FROM stories WHERE id=?", (identity,)).fetchone()
        metadata = json.loads(previous[0]) if previous else {}
        metadata.update({key: text(data.get(key, "")) for key in
                         ("alternatives", "language", "source_type", "description", "reference")})
        db.execute("""INSERT INTO stories(id,title,metadata) VALUES(?,?,?)
            ON CONFLICT(id) DO UPDATE SET title=excluded.title,metadata=excluded.metadata""",
                   (identity, title, json.dumps(metadata, ensure_ascii=False)))
        return {"story": identity}
    if action == "archive":
        if type(data["archived"]) is not bool:
            raise ValueError("Trạng thái lưu trữ không hợp lệ.")
        if not db.execute("UPDATE stories SET archived=? WHERE id=?",
                          (data["archived"], data["id"])).rowcount:
            raise ValueError("Không tìm thấy truyện.")
        return {}
    if action == "cover":
        raw, mime = image_payload(data["bytes"])
        if not db.execute("UPDATE stories SET cover=?,cover_type=? WHERE id=?",
                          (raw, mime, data["id"])).rowcount:
            raise ValueError("Không tìm thấy truyện.")
        return {}
    if action == "seasons":
        return [dict(r) for r in db.execute("SELECT * FROM seasons ORDER BY id")]
    if action == "season":
        title = required(data["title"])
        identity = story_id(data["story"])
        if data.get("id"):
            if not db.execute("UPDATE seasons SET title=? WHERE id=? AND story=?",
                              (title, data["id"], identity)).rowcount:
                raise ValueError("Mùa không thuộc truyện.")
            return {"season": data["id"]}
        cursor = db.execute("INSERT INTO seasons(story,title) VALUES(?,?)", (identity, title))
        return {"season": cursor.lastrowid}
    if action == "episode":
        chapters = chapter_range(data.get("chapters", ""))
        check_scope(db, data["episode"], chapters)
        ordering = data["ordering"]
        if type(ordering) is not int or not 0 <= ordering <= 999999:
            raise ValueError("Thứ tự không hợp lệ.")
        if not db.execute("UPDATE episodes SET title=?,notes=?,chapters=?,ordering=? WHERE id=?",
                          (text(data.get("title", ""), 200), text(data.get("notes", "")),
                           chapters, ordering, data["episode"])).rowcount:
            raise ValueError("Không tìm thấy tập.")
        return {}
    if action == "production":
        row = db.execute("SELECT production FROM episodes WHERE id=?", (data["episode"],)).fetchone()
        if row is None:
            raise ValueError("Không tìm thấy tập.")
        previous = json.loads(row[0])
        expected_version = data.get("expected_version", data.get("replace_from"))
        if expected_version != previous.get("version") or data.get("replace_from", expected_version) != expected_version:
            raise ValueError("Cần xác nhận bản sản xuất hiện tại hoặc tải lại trước khi lưu.")
        production = {key: data.get(key, "todo") for key in STAGES}
        if any(value not in STATES for value in production.values()):
            raise ValueError("Trạng thái không hợp lệ.")
        version = data.get("version")
        if version is not None and (type(version) is not int or version <= 0):
            raise ValueError("Chọn mã phiên bản hợp lệ.")
        if version is not None and not db.execute("SELECT 1 FROM versions WHERE id=? AND episode=?",
                                                   (version, data["episode"])).fetchone():
            raise ValueError("Phiên bản không thuộc tập.")
        production.update(version=version, url=text(data.get("url", "")), notes=text(data.get("notes", "")))
        if production["url"] and not re.match(r"^https?://[^\s]+$", production["url"]):
            raise ValueError("URL cần bắt đầu bằng http:// hoặc https://.")
        history = previous.get("history", [])
        if previous.get("version") is not None and version != previous["version"]:
            if data.get("confirm_replace") is not True or data.get("replace_from") != previous["version"]:
                raise ValueError("Cần xác nhận thay phiên bản sản xuất. Tải lại nếu phiên bản đã đổi.")
            history = [*history, {
                "replaced_at": datetime.now(timezone.utc).isoformat(),
                "record": {key: value for key, value in previous.items() if key != "history"},
            }]
            production.update({key: "todo" for key in STAGES if key != "script"})
            production.update(url="", notes="")
        if history:
            production["history"] = history
        if not db.execute("UPDATE episodes SET production=? WHERE id=?",
                          (json.dumps(production, ensure_ascii=False), data["episode"])).rowcount:
            raise ValueError("Không tìm thấy tập.")
        return {}
    raise ValueError("Thao tác không hợp lệ.")
