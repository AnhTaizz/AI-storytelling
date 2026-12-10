"""Transactional library of episodes and immutable Script v0 snapshots."""
import base64
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from jsonschema import Draft202012Validator

from .schema import initialize
from .management import chapter_range, check_scope, manage
from . import characters, sources, handoff, studio, batch, workbench, quality

from tools.story_pipeline.checks import count_words, script_text, split_units

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = Draft202012Validator(json.loads(
    (ROOT / "schemas/story_pipeline/script_v0.schema.json").read_text(encoding="utf-8")))
WPM = 220
LIMIT = 2 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(script):
    error = next(SCHEMA.iter_errors(script), None)
    if error:
        field = ".".join(map(str, error.path)) or "Script"
        raise ValueError(f"{field} không đúng định dạng Script JSON ({error.validator}).")
    ids = [section["beat_id"] for section in script["sections"]]
    require(len(set(ids)) == len(ids), "Mã đoạn bị trùng.")
    require(script["title_idea"].strip(), "Thiếu tiêu đề.")
    for section in script["sections"]:
        require(section["text"].strip(), f"Đoạn {section['beat_id']} đang trống.")
    raw = encode(script)
    require(len(raw) <= LIMIT and b"\\u0000" not in raw, "Kịch bản quá lớn hoặc chứa ký tự rỗng.")
    return script


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def snapshot(db, episode, version):
    row = db.execute("SELECT script FROM versions WHERE episode=? AND id=?", (episode, version)).fetchone()
    require(row, "Không tìm thấy phiên bản của tập.")
    return json.loads(row[0])


class Workspace:
    def __init__(self, path, migrate=False, *, create=False):
        self.path = path
        initialize(path, migrate, create=create)

    def execute(self, action, data):
        # Runtime requests must never recreate a moved or missing library.
        with closing(sqlite3.connect(self.path.resolve().as_uri() + "?mode=rw", uri=True)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN" if action in {"library", "read", "history", "studio_summary", "studio_info", "studio_measure", "studio_context"} else "BEGIN IMMEDIATE")
            if action.startswith("workbench_"):
                return workbench.execute(db,action,data)
            if action.startswith("quality_"):
                return quality.execute(db,action,data)
            if action.startswith("intelligence_"):
                from . import intelligence
                return intelligence.execute(db,action,data)
            if action.startswith("batch_"):
                return batch.execute(db, action, data)
            if action == "studio_measure":
                texts,rate = data["texts"],data.get("wpm",WPM)
                require(isinstance(texts,list) and all(isinstance(t,str) for t in texts),"Danh sách lời dẫn không hợp lệ.")
                require(sum(len(t.encode("utf-8")) for t in texts)<=LIMIT and type(rate) is int and rate>0,"Lời dẫn hoặc tốc độ không hợp lệ.")
                words = count_words("\n\n".join(texts))
                return dict(words=words,seconds=round(words*60/rate))
            if action == "studio_summary":
                return studio.overview(db)
            if action == "studio_context":
                return studio.selected_context(db,data)
            if action == "studio_info":
                return dict(application="AI Storytelling Studio",version=studio.APP_VERSION,
                            database=str(self.path.resolve()),schema=db.execute("PRAGMA user_version").fetchone()[0])
            if action.startswith("handoff_"):
                return handoff.execute(db,action,data)
            if action.startswith("source_"):
                return sources.execute(db,action,data)
            if action in {"characters", "character_save", "character_archive", "character_preview", "character_apply",
                          "character_scan", "pronunciation_preview", "pronunciation_export", "glossary_export"}:
                return characters.execute(db, action, data)
            if action in {"stories", "story", "archive", "cover", "seasons", "season", "episode", "production"}:
                return manage(db, action, data)
            if action == "library":
                return [dict(row) for row in db.execute("""SELECT e.*,
                    (SELECT max(id) FROM versions WHERE episode=e.id) AS latest
                    FROM episodes e ORDER BY story,season,ordering,number""")]
            if action == "catalog":
                story = data["story_id"]
                require(isinstance(story, str) and re.fullmatch(r"[\w.:-]{1,200}", story), "Mã truyện không hợp lệ.")
                db.execute("INSERT OR IGNORE INTO stories(id,title) VALUES(?,?)", (story, story))
                season = data.get("season")
                if season is None:
                    seasons = db.execute("SELECT id,title FROM seasons WHERE story=?", (story,)).fetchall()
                    require(not seasons or (len(seasons) == 1 and seasons[0]["title"] == "Di sản Phase 1"),
                            "Chọn rõ mùa để nhập danh mục.")
                    if not seasons:
                        season = db.execute("INSERT INTO seasons(story,title) VALUES(?,?)",
                                            (story, "Di sản Phase 1")).lastrowid
                    else:
                        season = seasons[0]["id"]
                require(db.execute("SELECT 1 FROM seasons WHERE id=? AND story=?", (season, story)).fetchone(),
                        "Mùa không thuộc truyện.")
                rows = data["episodes"]
                require(isinstance(rows, list) and rows, "Thiếu danh sách tập.")
                for row in rows:
                    number, chapters = row["episode"], row.get("chapters", [])
                    require(type(number) is int and 0 < number <= 999999, "Số tập không hợp lệ.")
                    require(isinstance(chapters, list) and (not chapters or (
                        len(chapters) == 2 and all(type(n) is int and n > 0 for n in chapters)
                        and chapters[0] <= chapters[1])), "Phạm vi chương không hợp lệ.")
                    label = chapter_range("–".join(map(str, chapters)))
                    existing = db.execute("SELECT id,chapters FROM episodes WHERE season=? AND number=?",
                                          (season, number)).fetchone()
                    if existing and label:
                        check_scope(db, existing["id"], label)
                        require(not existing["chapters"] or chapter_range(existing["chapters"]) == label,
                                "Tập đã có phạm vi chương khác. Chọn tập mới / mùa thay thế.")
                    db.execute("""INSERT INTO episodes(story,season,number,chapters,ordering) VALUES(?,?,?,?,?)
                        ON CONFLICT(season,number) DO UPDATE SET chapters=excluded.chapters
                        WHERE excluded.chapters != '' AND episodes.chapters = ''""", (story, season, number, label, number))
                    existing = db.execute("SELECT chapters FROM episodes WHERE season=? AND number=?",
                                          (season, number)).fetchone()[0]
                    require(not label or chapter_range(existing) == label, "Tập đã có phạm vi chương khác.")
                return {"season": season}
            episode = data["episode"]
            require(db.execute("SELECT 1 FROM episodes WHERE id=?", (episode,)).fetchone(), "Chưa chọn tập.")
            if action == "read":
                script = snapshot(db, episode, data["version"])
                words = count_words(script_text(script))
                return dict(script=script, words=words, seconds=round(words * 60 / WPM), wpm=WPM)
            if action == "history":
                return [dict(row) for row in db.execute("""SELECT id,parent,restored,kind,filename,created
                    FROM versions WHERE episode=? ORDER BY id DESC""", (episode,))]
            return write_version(db, action, data)


def parse_import(data):
    kind, filename = data["kind"], data["filename"]
    require(kind in {"generated", "external"}, "Nguồn không hợp lệ.")
    require(isinstance(filename, str) and re.fullmatch(r"[^/\\:\x00-\x1f]{1,255}", filename),
            "Tên tệp không hợp lệ.")
    original = base64.b64decode(data["bytes"], validate=True)
    require(len(original) <= LIMIT, "Tệp vượt quá 2 MiB.")
    content = original.decode("utf-8-sig")
    if filename.lower().endswith(".txt"):
        script = {"title_idea": Path(filename).stem, "sections": [
            {"beat_id": f"B{i}", "text": unit["text"]}
            for i, unit in enumerate(split_units(content), 1)]}
    else:
        require(filename.lower().endswith(".json"), "Chọn tệp .json hoặc .txt.")
        script = json.loads(content)
    validate(script)
    return kind, filename, original, script


def write_version(db, action, data):
    episode = data["episode"]
    head = db.execute("SELECT max(id) FROM versions WHERE episode=?", (episode,)).fetchone()[0]
    require(head == data["parent"], "Tập đã có bản mới. Hãy tải lại trước khi lưu.")
    original = filename = restored = None
    if action == "import":
        kind, filename, original, script = parse_import(data)
    elif action == "edit":
        kind = "manual"
        script = snapshot(db, episode, head)
        texts = data["texts"]
        require(isinstance(texts, list) and len(texts) == len(script["sections"]), "Sai số đoạn.")
        for section, value in zip(script["sections"], texts):
            section["text"] = value
    elif action == "restore":
        kind, restored = "restore", data["version"]
        script = snapshot(db, episode, restored)
    else:
        raise ValueError("Thao tác không hợp lệ.")
    validate(script)
    cursor = db.execute("""INSERT INTO versions(episode,parent,restored,kind,filename,original,script)
        VALUES(?,?,?,?,?,?,?)""", (episode, head, restored, kind, filename, original, encode(script).decode()))
    return {"version": cursor.lastrowid}
