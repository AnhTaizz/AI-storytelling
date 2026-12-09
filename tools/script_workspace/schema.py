"""Versioned local schema with explicit, backed-up legacy upgrades."""
import sqlite3
from contextlib import closing
from uuid import uuid4

VERSION = 8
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
SOURCE_TABLES = (
    """CREATE TABLE source_collections(id TEXT PRIMARY KEY, story TEXT NOT NULL REFERENCES stories(id),
    title TEXT NOT NULL, language TEXT NOT NULL, edition TEXT NOT NULL, reference TEXT NOT NULL,
    notes TEXT NOT NULL, stream TEXT)""",
    """CREATE TABLE source_documents(id TEXT PRIMARY KEY, collection TEXT NOT NULL REFERENCES source_collections(id),
    chapter INTEGER NOT NULL, canonical_id TEXT NOT NULL, UNIQUE(collection,chapter), UNIQUE(collection,canonical_id))""",
    """CREATE TABLE source_revisions(id INTEGER PRIMARY KEY, document TEXT NOT NULL REFERENCES source_documents(id),
    fingerprint TEXT NOT NULL, original BLOB NOT NULL, prepared BLOB NOT NULL, original_sha256 TEXT NOT NULL,
    prepared_sha256 TEXT NOT NULL, settings TEXT NOT NULL, provenance TEXT NOT NULL, passages TEXT NOT NULL,
    created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE(document,fingerprint))""",
    """CREATE TABLE source_links(id INTEGER PRIMARY KEY, episode INTEGER NOT NULL REFERENCES episodes(id),
    script_version INTEGER NOT NULL REFERENCES versions(id), section TEXT NOT NULL,
    revision INTEGER NOT NULL REFERENCES source_revisions(id), passage TEXT NOT NULL, locator TEXT NOT NULL,
    notes TEXT NOT NULL, UNIQUE(script_version,section,revision,passage))""",
    """CREATE TABLE source_selections(episode INTEGER PRIMARY KEY REFERENCES episodes(id),
    selection TEXT NOT NULL, revision INTEGER NOT NULL)""",
)


def create_sources(db):
    for statement in SOURCE_TABLES:
        db.execute(statement)
    for operation in ("UPDATE", "DELETE"):
        db.execute(f"""CREATE TRIGGER source_revision_{operation.lower()} BEFORE {operation} ON source_revisions
            BEGIN SELECT RAISE(ABORT,'Source revisions are immutable'); END""")


def create_handoffs(db):
    db.execute("""CREATE TABLE handoffs(id TEXT PRIMARY KEY, episode INTEGER NOT NULL REFERENCES episodes(id),
        script_version INTEGER NOT NULL REFERENCES versions(id), inputs TEXT NOT NULL, manifest TEXT NOT NULL,
        archive BLOB NOT NULL CHECK(length(archive)<=8388608), sha256 TEXT NOT NULL,
        created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    for operation in ("UPDATE", "DELETE"):
        db.execute(f"""CREATE TRIGGER handoff_{operation.lower()} BEFORE {operation} ON handoffs
            BEGIN SELECT RAISE(ABORT,'Handoff snapshots are immutable'); END""")


def create_workbench(db):
    db.execute("""CREATE TABLE workbench_artifacts(id TEXT PRIMARY KEY,
        story TEXT NOT NULL REFERENCES stories(id), episode INTEGER REFERENCES episodes(id),
        kind TEXT NOT NULL CHECK(kind IN ('template','run','plan','candidate','assessment','promotion')),
        parent TEXT REFERENCES workbench_artifacts(id), payload TEXT NOT NULL,
        original BLOB, sha256 TEXT NOT NULL, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    db.execute("""CREATE TABLE workbench_reviews(artifact TEXT PRIMARY KEY REFERENCES workbench_artifacts(id),
        revision INTEGER NOT NULL, data TEXT NOT NULL)""")
    db.execute("CREATE INDEX workbench_episode ON workbench_artifacts(story,episode,kind)")
    for operation in ("UPDATE", "DELETE"):
        db.execute(f"""CREATE TRIGGER workbench_artifact_{operation.lower()} BEFORE {operation} ON workbench_artifacts
            BEGIN SELECT RAISE(ABORT,'Workbench artifacts are immutable'); END""")


def create_quality(db):
    db.execute("""CREATE TABLE quality_reports(id TEXT PRIMARY KEY,
        story TEXT NOT NULL REFERENCES stories(id), episode INTEGER NOT NULL REFERENCES episodes(id),
        target_kind TEXT NOT NULL CHECK(target_kind IN ('editorial','candidate')), target_id TEXT NOT NULL,
        payload TEXT NOT NULL, sha256 TEXT NOT NULL, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    db.execute("""CREATE TABLE quality_reviews(report TEXT PRIMARY KEY REFERENCES quality_reports(id),
        revision INTEGER NOT NULL, data TEXT NOT NULL)""")
    db.execute("CREATE INDEX quality_episode ON quality_reports(story,episode)")
    for operation in ("UPDATE", "DELETE"):
        db.execute(f"""CREATE TRIGGER quality_report_{operation.lower()} BEFORE {operation} ON quality_reports
            BEGIN SELECT RAISE(ABORT,'Quality reports are immutable'); END""")


def create_intelligence(db):
    db.execute("""CREATE TABLE memory_artifacts(id TEXT PRIMARY KEY, story TEXT NOT NULL REFERENCES stories(id),
        chapter INTEGER NOT NULL, collection TEXT REFERENCES source_collections(id), source_revision INTEGER REFERENCES source_revisions(id),
        status TEXT NOT NULL CHECK(status IN ('verified','unverified')), payload TEXT NOT NULL, original BLOB NOT NULL,
        sha256 TEXT NOT NULL, payload_sha256 TEXT NOT NULL, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    db.execute("CREATE INDEX memory_story_chapter ON memory_artifacts(story,chapter)")
    db.execute("""CREATE TABLE memory_reviews(artifact TEXT NOT NULL REFERENCES memory_artifacts(id), revision INTEGER NOT NULL,
        known_through INTEGER NOT NULL, data TEXT NOT NULL, PRIMARY KEY(artifact,revision))""")
    db.execute("""CREATE TABLE memory_contexts(id TEXT PRIMARY KEY, story TEXT NOT NULL REFERENCES stories(id), collection TEXT NOT NULL REFERENCES source_collections(id),
        episode INTEGER REFERENCES episodes(id), cutoff INTEGER NOT NULL, payload TEXT NOT NULL, payload_sha256 TEXT NOT NULL,
        archive BLOB NOT NULL CHECK(length(archive)<=8388608), sha256 TEXT NOT NULL, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    for table in ("memory_artifacts","memory_reviews","memory_contexts"):
        for operation in ("UPDATE","DELETE"):
            db.execute(f"CREATE TRIGGER {table}_{operation.lower()} BEFORE {operation} ON {table} BEGIN SELECT RAISE(ABORT,'Memory history is immutable'); END")


def inspect(db):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    expected = {"episodes", "versions"} if version == 0 else {"stories", "seasons", "episodes", "versions"}
    if version in (4, 5, 6, 7, VERSION):
        expected |= {"source_collections", "source_documents", "source_revisions", "source_links", "source_selections"}
    if version in (5, 6, 7, VERSION):
        expected.add("handoffs")
    if version in (6, 7, VERSION):
        expected |= {"workbench_artifacts", "workbench_reviews"}
    if version in (7, VERSION):
        expected |= {"quality_reports", "quality_reviews"}
    if version == VERSION:
        expected |= {"memory_artifacts","memory_reviews","memory_contexts"}
    if version not in (0, 2, 3, 4, 5, 6, 7, VERSION) or tables != expected:
        raise sqlite3.DatabaseError("Thư viện không tương thích hoặc phiên bản mới hơn.")
    with closing(sqlite3.connect(":memory:")) as reference:
        for statement in ((LEGACY_EPISODES, VERSIONS) if version == 0
                          else (STORIES, SEASONS, EPISODES, VERSIONS)):
            reference.execute(statement)
        if version in (4, 5, 6, 7, VERSION):
            create_sources(reference)
        if version in (5, 6, 7, VERSION):
            create_handoffs(reference)
        if version in (6, 7, VERSION):
            create_workbench(reference)
        if version in (7, VERSION):
            create_quality(reference)
        if version == VERSION:
            create_intelligence(reference)
        for table in expected:
            if db.execute(f"PRAGMA table_info({table})").fetchall() != reference.execute(
                    f"PRAGMA table_info({table})").fetchall():
                raise sqlite3.DatabaseError("Cấu trúc thư viện không tương thích.")
    db.execute("SELECT id,story,number,chapters FROM episodes LIMIT 0")
    db.execute("SELECT id,episode,parent,restored,kind,filename,original,script,created FROM versions LIMIT 0")
    if version in (2, 3, 4, 5, 6, 7, VERSION):
        db.execute("SELECT id,title,metadata,archived,cover,cover_type FROM stories LIMIT 0")
        db.execute("SELECT id,story,title FROM seasons LIMIT 0")
        db.execute("SELECT season,title,notes,ordering,production FROM episodes LIMIT 0")
    if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
        raise sqlite3.DatabaseError("Thư viện bị lỗi. Hãy phục hồi bản sao lưu.")
    if db.execute("PRAGMA foreign_key_check").fetchone():
        raise sqlite3.DatabaseError("Liên kết dữ liệu bị lỗi. Hãy phục hồi bản sao lưu; không tự sửa thư viện.")
    return version


def initialize(path, migrate=False, *, create=False):
    if create and migrate:
        raise ValueError("Chọn tạo mới hoặc nâng cấp thư viện, không dùng cả hai.")
    uri = path.resolve().as_uri()
    if create:
        path.parent.mkdir(parents=True, exist_ok=True)
        # O_EXCL at the actual boundary: never open an existing destination as creation.
        # Hold the reservation through commit; leave interrupted files for inspection.
        with path.open("xb"), closing(sqlite3.connect(uri + "?mode=rw", uri=True)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("PRAGMA user_version").fetchone()[0] or db.execute("SELECT name FROM sqlite_master").fetchone():
                raise sqlite3.DatabaseError("Đích tạo mới đã có dữ liệu; giữ nguyên và chọn đường dẫn khác.")
            db.execute(STORIES)
            db.execute(SEASONS)
            db.execute(EPISODES)
            db.execute(VERSIONS)
            create_sources(db)
            create_handoffs(db)
            create_workbench(db)
            create_quality(db)
            create_intelligence(db)
            db.execute("CREATE INDEX episode_history ON versions(episode,id)")
            db.execute(f"PRAGMA user_version={VERSION}")
        return
    with closing(sqlite3.connect(uri + "?mode=ro", uri=True)) as db:
        version = inspect(db)
    if version == VERSION:
        return
    if not migrate:
        raise ValueError("Thư viện cần sao lưu và nâng lên schema v8. Dừng workspace cũ, rồi chạy --migrate sau khi đồng ý.")
    # Lock writers across backup and migration. The reader copies the committed snapshot.
    with closing(sqlite3.connect(uri + "?mode=rw", uri=True)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        previous = inspect(db)
        if previous == VERSION:
            return
        backup = path.with_name(path.name + (".phase1-" if previous == 0 else f".schema{previous}-") + uuid4().hex + ".bak")
        with closing(sqlite3.connect(uri + "?mode=ro", uri=True)) as source, backup.open("xb"), \
                closing(sqlite3.connect(backup.resolve().as_uri() + "?mode=rw", uri=True)) as target:
            source.backup(target)
        if previous in (2, 3, 4, 5, 6, 7):
            if previous not in (4, 5, 6, 7):
                create_sources(db)
            if previous not in (5, 6, 7):
                create_handoffs(db)
            if previous not in (6, 7):
                create_workbench(db)
            if previous != 7:
                create_quality(db)
            create_intelligence(db)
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
        create_sources(db)
        create_handoffs(db)
        create_workbench(db)
        create_quality(db)
        create_intelligence(db)
        db.execute(f"PRAGMA user_version={VERSION}")
