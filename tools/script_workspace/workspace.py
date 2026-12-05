"""Transactional library of episodes and immutable Script v0 snapshots."""
import base64
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from jsonschema import Draft202012Validator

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
    def __init__(self, path):
        self.path = path
        if path.exists():
            with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
                db.execute("SELECT id,story,number,chapters FROM episodes LIMIT 0")
                db.execute("SELECT id,episode,parent,restored,kind,filename,original,script,created FROM versions LIMIT 0")
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS episodes(
                    id INTEGER PRIMARY KEY, story TEXT NOT NULL, number INTEGER NOT NULL,
                    chapters TEXT NOT NULL, UNIQUE(story,number));
                CREATE TABLE IF NOT EXISTS versions(
                    id INTEGER PRIMARY KEY, episode INTEGER NOT NULL REFERENCES episodes(id),
                    parent INTEGER REFERENCES versions(id), restored INTEGER REFERENCES versions(id),
                    kind TEXT NOT NULL, filename TEXT, original BLOB, script TEXT NOT NULL,
                    created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
                CREATE INDEX IF NOT EXISTS episode_history ON versions(episode,id);
            """)

    def execute(self, action, data):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN" if action in {"library", "read", "history"} else "BEGIN IMMEDIATE")
            if action == "library":
                return [dict(row) for row in db.execute("SELECT * FROM episodes ORDER BY story,number")]
            if action == "catalog":
                story = data["story_id"]
                require(isinstance(story, str) and re.fullmatch(r"[\w.:-]{1,200}", story), "Mã truyện không hợp lệ.")
                rows = data["episodes"]
                require(isinstance(rows, list) and rows, "Thiếu danh sách tập.")
                for row in rows:
                    number, chapters = row["episode"], row.get("chapters", [])
                    require(type(number) is int and 0 < number <= 999999, "Số tập không hợp lệ.")
                    require(isinstance(chapters, list) and (not chapters or (
                        len(chapters) == 2 and all(type(n) is int and n > 0 for n in chapters)
                        and chapters[0] <= chapters[1])), "Phạm vi chương không hợp lệ.")
                    label = "–".join(map(str, chapters))
                    db.execute("""INSERT INTO episodes(story, number, chapters) VALUES(?,?,?)
                        ON CONFLICT(story,number) DO UPDATE SET chapters=excluded.chapters
                        WHERE excluded.chapters != '' AND episodes.chapters = ''""", (story, number, label))
                    existing = db.execute("SELECT chapters FROM episodes WHERE story=? AND number=?",
                                          (story, number)).fetchone()[0]
                    require(not label or existing == label, "Tập đã có phạm vi chương khác.")
                return {}
            episode = data["episode"]
            require(db.execute("SELECT 1 FROM episodes WHERE id=?", (episode,)).fetchone(), "Chưa chọn tập.")
            if action == "read":
                script = snapshot(db, episode, data["version"])
                words = count_words(script_text(script))
                return dict(script=script, words=words, seconds=round(words * 60 / WPM), wpm=WPM)
            if action == "history":
                return [dict(row) for row in db.execute("""SELECT id,parent,restored,kind,filename,created
                    FROM versions WHERE episode=? ORDER BY id DESC""", (episode,))]
            head = db.execute("SELECT max(id) FROM versions WHERE episode=?", (episode,)).fetchone()[0]
            require(head == data["parent"], "Tập đã có bản mới. Hãy tải lại trước khi lưu.")
            original = filename = restored = None
            if action == "import":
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
