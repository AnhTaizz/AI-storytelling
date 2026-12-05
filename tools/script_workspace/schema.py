"""Versioned local schema with explicit, backed-up legacy upgrades."""
import sqlite3
from contextlib import closing
from uuid import uuid4

VERSION = 3
LEGACY_EPISODES = """CREATE TABLE episodes(
 id INTEGER PRIMARY KEY, story TEXT NOT NULL, number INTEGER NOT NULL,
 chapters TEXT NOT NULL, UNIQUE(story,number))"""
EPISODES = """CREATE TABLE episodes(
 id INTEGER PRIMARY KEY, story TEXT NOT NULL REFERENCES stories(id),
 season INTEGER NOT NULL REFERENCES seasons(id), number INTEGER NOT NULL,
 chapters TEXT NOT NULL, title TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
 ordering INTEGER NOT NULL DEFAULT 0, production TEXT NOT NULL DEFAULT '{}',
 UNIQUE(season,number))"""
STORIES = """CREATE TABLE stories(id TEXT PRIMARY KEY, title TEXT NOT NULL,
 metadata TEXT NOT NULL DEFAULT '{}', archived INTEGER NOT NULL DEFAULT 0,
 cover BLOB, cover_type TEXT)"""
SEASONS = """CREATE TABLE seasons(id INTEGER PRIMARY KEY,
 story TEXT NOT NULL REFERENCES stories(id), title TEXT NOT NULL)"""
VERSIONS = """CREATE TABLE versions(
 id INTEGER PRIMARY KEY, episode INTEGER NOT NULL REFERENCES episodes(id),
 parent INTEGER REFERENCES versions(id), restored INTEGER REFERENCES versions(id),
 kind TEXT NOT NULL, filename TEXT, original BLOB, script TEXT NOT NULL,
 created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"""


def inspect(db):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    expected = {"episodes", "versions"} if version == 0 else {"stories", "seasons", "episodes", "versions"}
    if version not in (0, 2, VERSION) or tables != expected:
        raise sqlite3.DatabaseError("Thư viện không tương thích hoặc phiên bản mới hơn.")
    with closing(sqlite3.connect(":memory:")) as reference:
        for statement in ((LEGACY_EPISODES, VERSIONS) if version == 0
                          else (STORIES, SEASONS, EPISODES, VERSIONS)):
            reference.execute(statement)
        for table in expected:
            if db.execute(f"PRAGMA table_info({table})").fetchall() != reference.execute(
                    f"PRAGMA table_info({table})").fetchall():
                raise sqlite3.DatabaseError("Cấu trúc thư viện không tương thích.")
    db.execute("SELECT id,story,number,chapters FROM episodes LIMIT 0")
    db.execute("SELECT id,episode,parent,restored,kind,filename,original,script,created FROM versions LIMIT 0")
    if version in (2, VERSION):
        db.execute("SELECT id,title,metadata,archived,cover,cover_type FROM stories LIMIT 0")
        db.execute("SELECT id,story,title FROM seasons LIMIT 0")
        db.execute("SELECT season,title,notes,ordering,production FROM episodes LIMIT 0")
    if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
        raise sqlite3.DatabaseError("Thư viện bị lỗi. Hãy phục hồi bản sao lưu.")
    return version


def initialize(path, migrate=False):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(STORIES)
            db.execute(SEASONS)
            db.execute(EPISODES)
            db.execute(VERSIONS)
            db.execute("CREATE INDEX episode_history ON versions(episode,id)")
            db.execute(f"PRAGMA user_version={VERSION}")
        return
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        version = inspect(db)
    if version == VERSION:
        return
    if not migrate:
        raise ValueError("Thư viện cần sao lưu và nâng lên schema v3. Dừng workspace cũ, rồi chạy --migrate sau khi đồng ý.")
    # Lock writers across backup and migration. The reader copies the committed snapshot.
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        previous = inspect(db)
        if previous == VERSION:
            return
        backup = path.with_name(path.name + (".phase1-" if previous == 0 else ".schema2-") + uuid4().hex + ".bak")
        with closing(sqlite3.connect(path)) as source, closing(sqlite3.connect(backup)) as target:
            source.backup(target)
        if previous == 2:
            # A version boundary protects the JSON character records from older
            # story editors. No existing table or payload needs rewriting.
            db.execute(f"PRAGMA user_version={VERSION}")
            return
        db.execute(STORIES)
        db.execute(SEASONS)
        for (story,) in db.execute("SELECT DISTINCT story FROM episodes").fetchall():
            db.execute("INSERT INTO stories(id,title) VALUES(?,?)", (story, story))
            db.execute("INSERT INTO seasons(story,title) VALUES(?,?)", (story, "Di sản Phase 1"))
        db.execute(EPISODES.replace("CREATE TABLE episodes(", "CREATE TABLE episodes_new("))
        db.execute("""INSERT INTO episodes_new(id,story,season,number,chapters,ordering)
            SELECT e.id,e.story,s.id,e.number,e.chapters,e.number FROM episodes e
            JOIN seasons s ON s.story=e.story""")
        db.execute("DROP TABLE episodes")
        db.execute("ALTER TABLE episodes_new RENAME TO episodes")
        db.execute("CREATE INDEX IF NOT EXISTS episode_history ON versions(episode,id)")
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise sqlite3.DatabaseError("Liên kết phiên bản không hợp lệ.")
        db.execute(f"PRAGMA user_version={VERSION}")
