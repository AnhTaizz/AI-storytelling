import sqlite3
import base64
import json
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
import test_handoff as handoff_fixtures
from contextlib import closing
from pathlib import Path

from tools.script_workspace import schema
from tools.script_workspace.workspace import Workspace


class SchemaTests(unittest.TestCase):
    def test_explicit_creation_is_exclusive_and_ordinary_open_never_creates(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'new parent'/'library.sqlite3'
            for kwargs in ({},{'migrate':True}):
                with self.subTest(kwargs=kwargs),self.assertRaises(sqlite3.OperationalError):
                    Workspace(path,**kwargs)
                self.assertFalse(path.parent.exists())
            with self.assertRaises(ValueError):Workspace(path,create=True,migrate=True)
            self.assertFalse(path.parent.exists())
            barrier=Barrier(2)
            def create():
                barrier.wait()
                try:
                    w=Workspace(path,create=True)
                    w.execute('story',dict(id='winner',title='First creator'))
                    return 'created'
                except FileExistsError:
                    return 'refused'
            with ThreadPoolExecutor(max_workers=2) as pool:
                results=list(pool.map(lambda _:create(),range(2)))
            self.assertCountEqual(results,['created','refused'])
            original=path.read_bytes()
            for kwargs in ({},{'migrate':True}):
                self.assertEqual(Workspace(path,**kwargs).execute('stories',{})[0]['id'],'winner')
                self.assertEqual(path.read_bytes(),original)
            with self.assertRaises(FileExistsError):Workspace(path,create=True)
            self.assertEqual(path.read_bytes(),original)
            self.assertEqual(list(path.parent.glob('*.bak')),[])
            # A writer which ignores the exclusive claim must not have its data
            # treated as an empty newly owned schema either.
            contested=path.with_name('contested.sqlite3');connect=sqlite3.connect;winner=[]
            def write_before_schema(database,*args,**kwargs):
                with closing(connect(database,*args,**kwargs)) as db,db:
                    db.execute('CREATE TABLE retained(payload BLOB)')
                    db.execute('INSERT INTO retained VALUES(?)',(b'unchanged competing payload',))
                winner.append(contested.read_bytes())
                return connect(database,*args,**kwargs)
            with patch.object(schema.sqlite3,'connect',side_effect=write_before_schema), \
                 self.assertRaisesRegex(sqlite3.DatabaseError,'Đích tạo mới đã có dữ liệu'):
                Workspace(contested,create=True)
            self.assertEqual(contested.read_bytes(),winner[0])
            self.assertEqual(list(path.parent.glob('*.bak')),[])

    def test_disappearing_migration_connections_do_not_create_replacements_or_backups(self):
        for stage in ('writer','backup_reader'):
            with self.subTest(stage=stage),tempfile.TemporaryDirectory() as temp:
                path=Path(temp)/'legacy.sqlite3';saved=path.with_suffix('.retained')
                with closing(sqlite3.connect(path)) as db,db:
                    db.execute(schema.LEGACY_EPISODES);db.execute(schema.VERSIONS)
                original=path.read_bytes();connect=sqlite3.connect;reads=0
                def raced(database,*args,**kwargs):
                    nonlocal reads
                    if database==path.resolve().as_uri()+'?mode=ro':reads+=1
                    if stage=='writer' and database==path.resolve().as_uri()+'?mode=rw':
                        path.rename(saved)
                    if stage=='backup_reader' and reads==2:
                        raise sqlite3.OperationalError('Source disappeared before backup')
                    return connect(database,*args,**kwargs)
                with patch.object(schema.sqlite3,'connect',side_effect=raced),self.assertRaises(sqlite3.OperationalError):
                    Workspace(path,migrate=True)
                self.assertEqual(list(path.parent.glob('*.bak')),[])
                if stage=='writer':
                    self.assertFalse(path.exists());self.assertEqual(saved.read_bytes(),original)
                else:
                    self.assertEqual(path.read_bytes(),original)

    def test_broken_foreign_keys_refused_before_open_or_migration_without_modification(self):
        for version in (0,7,8):
            with self.subTest(version=version),tempfile.TemporaryDirectory() as temp:
                path=Path(temp)/'broken.sqlite3'
                if version:
                    Workspace(path,create=True)
                with closing(sqlite3.connect(path)) as db,db:
                    if not version:
                        db.execute(schema.LEGACY_EPISODES);db.execute(schema.VERSIONS)
                    if version==7:
                        for table in ('memory_reviews','memory_contexts','memory_artifacts'):
                            db.execute('DROP TABLE '+table)
                    db.execute('INSERT INTO versions(episode,kind,original,script) VALUES(999,?,?,?)',
                               ('external',b'original payload','{}'))
                    db.execute(f'PRAGMA user_version={version}')
                before=path.read_bytes()
                for migrate in (False,True):
                    with self.assertRaisesRegex(sqlite3.DatabaseError,'Liên kết dữ liệu'):
                        Workspace(path,migrate=migrate)
                    self.assertEqual(path.read_bytes(),before)
                    self.assertEqual(list(Path(temp).glob('*.bak')),[])

    def test_phase8_v6_backup_recovery_all_artifacts_and_old_loader_refusal(self):
        import test_workbench as workbench_fixtures
        fixture=workbench_fixtures.WorkbenchTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        run=fixture.prepare();candidate=fixture.output(run)
        fixture.mark(candidate,notes="Retained manual candidate review")
        request=dict(story="book",episode=1,mode="selected_references")
        p=fixture.w.execute("handoff_preview",request)
        fixture.w.execute("handoff_create",dict(**request,token=p["token"],confirm=True))
        path=fixture.path
        with closing(sqlite3.connect(path)) as db,db:
            [db.execute("DROP TABLE "+table) for table in ("memory_reviews","memory_contexts","memory_artifacts")]
            db.execute("DROP TABLE quality_reviews");db.execute("DROP TABLE quality_reports");db.execute("PRAGMA user_version=6")
        def rows(candidate):
            with closing(sqlite3.connect(candidate)) as db:
                names=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'") if not r[0].startswith(("quality_","memory_"))]
                return {name:db.execute(f"SELECT * FROM {name} ORDER BY rowid").fetchall() for name in names}
        before,original=rows(path),path.read_bytes()
        with self.assertRaisesRegex(ValueError,"--migrate"):Workspace(path)
        self.assertEqual(path.read_bytes(),original)
        code="""
import os,sys
from pathlib import Path
from tools.script_workspace import schema
old=schema.sqlite3.connect
def connect(*args,**kwargs):
    db=old(*args,**kwargs);db.set_trace_callback(lambda sql:os._exit(7) if sql.startswith(sys.argv[2]) else None);return db
schema.sqlite3.connect=connect
schema.initialize(Path(sys.argv[1]),migrate=True)
"""
        for statement in ("CREATE TABLE quality_reviews","COMMIT"):
            with self.subTest(statement=statement):
                result=subprocess.run([sys.executable,"-c",code,str(path),statement],capture_output=True)
                self.assertEqual(result.returncode,7,result.stderr)
                self.assertEqual(rows(path),before)
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],6)
                    self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE name LIKE 'quality_%'").fetchall(),[])
        for backup in path.parent.glob("*.schema6-*.bak"):self.assertEqual(rows(backup),before)
        workspace=Workspace(path,migrate=True)
        self.assertEqual(rows(path),before)
        old=path.parent/"phase8_schema.py";old.write_bytes(subprocess.check_output(["git","show","56941e7:tools/script_workspace/schema.py"]))
        upgraded=path.read_bytes()
        code="""
import importlib.util,sys,sqlite3
from pathlib import Path
s=importlib.util.spec_from_file_location('old',sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
try:m.initialize(Path(sys.argv[2]),migrate=True)
except sqlite3.DatabaseError:sys.exit(0)
sys.exit(1)
"""
        result=subprocess.run([sys.executable,"-c",code,str(old),str(path)],capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(path.read_bytes(),upgraded)
        self.assertEqual(workspace.execute("workbench_read",dict(story="book",episode=1,id=candidate["id"]))["original_bytes"],candidate["original_bytes"])

    def test_phase7_v5_opt_in_backup_interruption_and_old_schema_refusal(self):
        fixture=handoff_fixtures.HandoffTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        request=dict(story="book",episode=1,mode="selected_references")
        preview=fixture.workspace.execute("handoff_preview",request)
        fixture.workspace.execute("handoff_create",dict(**request,token=preview["token"],confirm=True))
        path=fixture.path
        with closing(sqlite3.connect(path)) as db,db:
            [db.execute("DROP TABLE "+table) for table in ("memory_reviews","memory_contexts","memory_artifacts")]
            db.execute("DROP TABLE quality_reviews")
            db.execute("DROP TABLE quality_reports")
            db.execute("DROP TABLE workbench_reviews")
            db.execute("DROP TABLE workbench_artifacts")
            db.execute("PRAGMA user_version=5")
        def contents(candidate):
            with closing(sqlite3.connect(candidate)) as db:
                tables=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'") if not r[0].startswith(("workbench_","quality_","memory_"))]
                return {name:db.execute(f"SELECT * FROM {name} ORDER BY rowid").fetchall() for name in tables}
        original,before=path.read_bytes(),contents(path)
        with self.assertRaisesRegex(ValueError,"--migrate"):Workspace(path)
        self.assertEqual(path.read_bytes(),original)
        code="""
import os,sys
from pathlib import Path
from tools.script_workspace import schema
original=schema.sqlite3.connect
def connect(*args,**kwargs):
    db=original(*args,**kwargs)
    db.set_trace_callback(lambda sql: os._exit(7) if sql.startswith(sys.argv[2]) else None)
    return db
schema.sqlite3.connect=connect
schema.initialize(Path(sys.argv[1]),migrate=True)
"""
        for interruption in ("CREATE TABLE workbench_reviews","COMMIT"):
            with self.subTest(interruption=interruption):
                result=subprocess.run([sys.executable,"-c",code,str(path),interruption],capture_output=True)
                self.assertEqual(result.returncode,7,result.stderr)
                self.assertEqual(contents(path),before)
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],5)
                    self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE name LIKE 'workbench_%'").fetchall(),[])
        for backup in path.parent.glob("*.schema5-*.bak"):self.assertEqual(contents(backup),before)
        Workspace(path,migrate=True)
        self.assertEqual(contents(path),before)
        old=path.parent/"phase7_schema.py"
        old.write_bytes(subprocess.check_output(["git","show","ace01b8:tools/script_workspace/schema.py"]))
        upgraded=path.read_bytes()
        code="""
import importlib.util,sqlite3,sys
from pathlib import Path
spec=importlib.util.spec_from_file_location('phase7_schema',sys.argv[1]);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
try:module.initialize(Path(sys.argv[2]),migrate=True)
except sqlite3.DatabaseError:sys.exit(0)
sys.exit(1)
"""
        result=subprocess.run([sys.executable,"-c",code,str(old),str(path)],capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(path.read_bytes(),upgraded)
        self.assertEqual(contents(path),before)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "library.sqlite3"

    def legacy(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE episodes(id INTEGER PRIMARY KEY,story TEXT NOT NULL,
                number INTEGER NOT NULL,chapters TEXT NOT NULL,UNIQUE(story,number))""")
            db.execute(schema.VERSIONS)
            for ep, story in [(7, "vn:one"), (12, "vn:two")]:
                db.execute("INSERT INTO episodes VALUES(?,?,1,'1–3')", (ep, story))
            script = '{"title_idea":"Ngày mưa","sections":[{"beat_id":"B1","text":"Đèn sáng."}]}'
            for identity, ep, parent, restored in [(30, 7, None, None), (31, 7, 30, None),
                                                   (35, 7, 31, 30), (40, 12, None, None)]:
                db.execute("""INSERT INTO versions(id,episode,parent,restored,kind,filename,original,script)
                    VALUES(?,?,?,?,?,?,?,?)""", (identity, ep, parent, restored, "external", "Đêm.txt",
                                                b"\xef\xbb\xbfsource\r\n", script))

    def contents(self, path):
        with closing(sqlite3.connect(path)) as db:
            return (db.execute("SELECT id,story,number,chapters FROM episodes ORDER BY id").fetchall(),
                    db.execute("SELECT * FROM versions ORDER BY id").fetchall())

    def phase2(self):
        workspace = Workspace(self.path,create=True)
        workspace.execute("catalog",dict(story_id="book",episodes=[dict(episode=1,chapters=[1,3])]))
        first = workspace.execute("import",dict(episode=1,parent=None,kind="external",filename="Đêm.txt",
            bytes=base64.b64encode("\ufeffĐèn sáng.\r\n".encode()).decode()))["version"]
        second = workspace.execute("edit",dict(episode=1,parent=first,texts=["Đêm mới."]))["version"]
        workspace.execute("restore",dict(episode=1,parent=second,version=first))
        workspace.execute("production",dict(episode=1,version=first,review="done",notes="Đã duyệt"))
        workspace.execute("character_save",dict(story="book",revision=0,character=dict(
            display="Nhân vật",first_chapter=1,known_through=1,
            pronunciation=dict(hint="Cách đọc",confirmed=True))))
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE stories SET cover=?,cover_type='image/png'",(b"opaque-original-cover",))
            for table in ("memory_reviews","memory_contexts","memory_artifacts","quality_reviews","quality_reports","workbench_reviews","workbench_artifacts","handoffs","source_selections","source_links","source_revisions","source_documents","source_collections"):
                db.execute(f"DROP TABLE {table}")
            db.execute("PRAGMA user_version=2")

    def rows(self, path):
        with closing(sqlite3.connect(path)) as db:
            return {table:db.execute(f"SELECT * FROM {table} ORDER BY id").fetchall()
                    for table in ("stories","seasons","episodes","versions")}

    def test_phase2_upgrade_preserves_all_rows_and_older_workspace_refuses_it(self):
        self.phase2()
        before, original = self.rows(self.path), self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "--migrate"):
            Workspace(self.path)
        self.assertEqual(self.path.read_bytes(), original)
        Workspace(self.path,migrate=True)
        self.assertEqual(self.rows(self.path), before)
        backup = next(self.path.parent.glob("*.schema2-*.bak"))
        self.assertEqual(self.rows(backup), before)
        with closing(sqlite3.connect(backup)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],2)
        # Execute the reviewed Phase 2 loader, including its actual constructor.
        package = self.path.parent / "old" / "phase2"
        package.mkdir(parents=True)
        schema_path = self.path.parent / "schemas/story_pipeline/script_v0.schema.json"
        schema_path.parent.mkdir(parents=True)
        schema_path.write_bytes(subprocess.check_output([
            "git","show","b4a74a8:schemas/story_pipeline/script_v0.schema.json"]))
        (package / "__init__.py").write_text("",encoding="utf8")
        for module in ("schema","management","workspace"):
            source = subprocess.check_output(["git","show",f"b4a74a8:tools/script_workspace/{module}.py"])
            (package / f"{module}.py").write_bytes(source)
        after = self.path.read_bytes()
        code = """
import sys,sqlite3
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from phase2.workspace import Workspace
try:
    Workspace(Path(sys.argv[2]))
except sqlite3.DatabaseError:
    sys.exit(0)
sys.exit(1)
"""
        result = subprocess.run([sys.executable,"-c",code,str(package.parent),str(self.path)],capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(self.path.read_bytes(),after)
        self.assertEqual(self.rows(self.path),before)
        Workspace(self.path,migrate=True)
        self.assertEqual(len(list(self.path.parent.glob("*.schema2-*.bak"))),1)

    def test_phase2_upgrade_interruption_restores_version_and_data(self):
        self.phase2()
        before = self.rows(self.path)
        code = """
import os,sys
from pathlib import Path
from tools.script_workspace import schema
original=schema.sqlite3.connect
def connect(*args,**kwargs):
    db=original(*args,**kwargs)
    db.set_trace_callback(lambda sql: os._exit(7) if sql == 'COMMIT' else None)
    return db
schema.sqlite3.connect=connect
schema.initialize(Path(sys.argv[1]),migrate=True)
"""
        result = subprocess.run([sys.executable,"-c",code,str(self.path)],capture_output=True)
        self.assertEqual(result.returncode,7,result.stderr)
        self.assertEqual(self.rows(self.path),before)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],2)
        self.assertEqual(self.rows(next(self.path.parent.glob("*.schema2-*.bak"))),before)
        Workspace(self.path,migrate=True)
        self.assertEqual(self.rows(self.path),before)

    def test_opt_in_backup_and_full_preservation(self):
        self.legacy()
        before = self.contents(self.path)
        raw = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "--migrate"):
            Workspace(self.path)
        self.assertEqual(self.path.read_bytes(), raw)
        Workspace(self.path, migrate=True)
        self.assertEqual(self.contents(self.path), before)
        backups = list(self.path.parent.glob("*.bak"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(self.contents(backups[0]), before)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], schema.VERSION)
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(db.execute("SELECT title FROM seasons").fetchall(), [("Di sản Phase 1",)] * 2)
        Workspace(self.path, migrate=True)
        self.assertEqual(len(list(self.path.parent.glob("*.bak"))), 1)
        workspace = Workspace(self.path)
        workspace.execute("production", dict(episode=7,version=35,review="done"))
        workspace.execute("character_save", dict(story="vn:one",revision=0,character={
            "display":"Nhân vật cũ","first_chapter":1,"known_through":1}))
        workspace = Workspace(self.path)
        self.assertEqual(self.contents(self.path),before)
        self.assertEqual(len(workspace.execute("characters",dict(story="vn:one"))["characters"]),1)
        self.assertIn('"version": 35',workspace.execute("library",{})[0]["production"])

    def test_phase3_backup_interruption_recovery_and_old_loader_refusal(self):
        self.phase2()
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("PRAGMA user_version=3")
        before,original = self.rows(self.path),self.path.read_bytes()
        with self.assertRaisesRegex(ValueError,"--migrate"):
            Workspace(self.path)
        self.assertEqual(self.path.read_bytes(),original)
        code = """
import os,sys
from pathlib import Path
from tools.script_workspace import schema
original=schema.sqlite3.connect
def connect(*args,**kwargs):
    db=original(*args,**kwargs)
    db.set_trace_callback(lambda sql: os._exit(7) if sql.startswith('CREATE TABLE source_revisions') else None)
    return db
schema.sqlite3.connect=connect
schema.initialize(Path(sys.argv[1]),migrate=True)
"""
        result = subprocess.run([sys.executable,"-c",code,str(self.path)],capture_output=True)
        self.assertEqual(result.returncode,7,result.stderr)
        self.assertEqual(self.rows(self.path),before)
        backup = next(self.path.parent.glob("*.schema3-*.bak"))
        self.assertEqual(self.rows(backup),before)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],3)
            self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE name LIKE 'source_%'").fetchall(),[])
        workspace = Workspace(self.path,migrate=True)
        self.assertEqual(self.rows(self.path),before)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],schema.VERSION)
        package = self.path.parent/"old3"/"phase3"
        package.mkdir(parents=True)
        fixture_schema = self.path.parent/"schemas/story_pipeline/script_v0.schema.json"
        fixture_schema.parent.mkdir(parents=True)
        fixture_schema.write_bytes(subprocess.check_output(["git","show","6f8e890:schemas/story_pipeline/script_v0.schema.json"]))
        (package/"__init__.py").write_text("",encoding="utf8")
        for module in ("schema","management","characters","workspace"):
            (package/f"{module}.py").write_bytes(subprocess.check_output(["git","show",f"6f8e890:tools/script_workspace/{module}.py"]))
        original = self.path.read_bytes()
        code = """
import sys,sqlite3
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from phase3.workspace import Workspace
try:
    Workspace(Path(sys.argv[2]))
except sqlite3.DatabaseError:
    sys.exit(0)
sys.exit(1)
"""
        result = subprocess.run([sys.executable,"-c",code,str(package.parent),str(self.path)],capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(self.path.read_bytes(),original)
        self.assertEqual(len(workspace.execute("characters",dict(story="book"))["characters"]),1)
        self.assertEqual(json.loads(workspace.execute("library",{})[0]["production"])["version"],1)

    def test_process_interruption_rolls_back_and_backup_recovers(self):
        self.legacy()
        before = self.contents(self.path)
        code = """
import os,sys
from pathlib import Path
from tools.script_workspace import schema
original=schema.sqlite3.connect
def connect(*args,**kwargs):
    db=original(*args,**kwargs)
    db.set_trace_callback(lambda sql: os._exit(7) if sql.startswith('ALTER TABLE') else None)
    return db
schema.sqlite3.connect=connect
schema.initialize(Path(sys.argv[1]),migrate=True)
"""
        result = subprocess.run([sys.executable, "-c", code, str(self.path)], capture_output=True)
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertEqual(self.contents(self.path), before)
        self.assertEqual(self.contents(next(self.path.parent.glob("*.bak"))), before)
        Workspace(self.path, migrate=True)
        self.assertEqual(self.contents(self.path), before)

    def test_rejects_unrelated_and_future_databases_without_changes(self):
        for version in (0, schema.VERSION+1):
            with self.subTest(version=version):
                with closing(sqlite3.connect(self.path)) as db:
                    db.execute("CREATE TABLE IF NOT EXISTS notes(text)")
                    db.execute(f"PRAGMA user_version={version}")
                before = self.path.read_bytes()
                with self.assertRaises(sqlite3.DatabaseError):
                    Workspace(self.path, migrate=True)
                self.assertEqual(self.path.read_bytes(), before)

    def test_phase4_upgrade_preserves_source_library_recovers_interruption_and_refuses_old_loader(self):
        self.phase2()
        workspace=Workspace(self.path,migrate=True)
        collection=workspace.execute("source_collection",dict(story="book",title="Legacy source",language="ja"))["collection"]
        request=dict(story="book",collection=collection,layout="keep",files=[dict(path=f"chapter_{n}.txt",order=n,
            bytes=base64.b64encode(("\ufeff第"+str(n)+"章\r\n\r\nSource 😀\r\n").encode()).decode()) for n in range(4)])
        preview=workspace.execute("source_preview",request)
        ids=workspace.execute("source_apply",dict(**request,token=preview["token"]))["revisions"]
        workspace.execute("source_select",dict(story="book",episode=1,expected=0,
            selection=dict(collection=collection,current=ids[1:],history=ids[:1])))
        source=workspace.execute("source_read",dict(story="book",collection=collection,revision=ids[1]))
        workspace.execute("source_link",dict(story="book",episode=1,collection=collection,revision=ids[1],
            script_version=1,section="B1",passage=source["passages"][0]["id"]))
        with closing(sqlite3.connect(self.path)) as db,db:
            [db.execute("DROP TABLE "+table) for table in ("memory_reviews","memory_contexts","memory_artifacts")]
            db.execute("DROP TABLE quality_reviews")
            db.execute("DROP TABLE quality_reports")
            db.execute("DROP TABLE workbench_reviews")
            db.execute("DROP TABLE workbench_artifacts")
            db.execute("DROP TABLE handoffs")
            db.execute("PRAGMA user_version=4")
        tables=("stories","seasons","episodes","versions","source_collections","source_documents","source_revisions","source_links","source_selections")
        def rows(path):
            with closing(sqlite3.connect(path)) as db:
                return {table:db.execute(f"SELECT * FROM {table} ORDER BY rowid").fetchall() for table in tables}
        before,original=rows(self.path),self.path.read_bytes()
        with self.assertRaisesRegex(ValueError,"--migrate"):
            Workspace(self.path)
        self.assertEqual(self.path.read_bytes(),original)
        code="""
import os,sys
from pathlib import Path
from tools.script_workspace import schema
original=schema.sqlite3.connect
def connect(*args,**kwargs):
    db=original(*args,**kwargs)
    db.set_trace_callback(lambda sql: os._exit(7) if sql.startswith('CREATE TRIGGER handoff_delete') else None)
    return db
schema.sqlite3.connect=connect
schema.initialize(Path(sys.argv[1]),migrate=True)
"""
        result=subprocess.run([sys.executable,"-c",code,str(self.path)],capture_output=True)
        self.assertEqual(result.returncode,7,result.stderr)
        self.assertEqual(rows(self.path),before)
        backup=next(self.path.parent.glob("*.schema4-*.bak"))
        self.assertEqual(rows(backup),before)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],4)
            self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE name LIKE 'handoff%'").fetchall(),[])
        workspace=Workspace(self.path,migrate=True)
        self.assertEqual(rows(self.path),before)
        package=self.path.parent/"old4"/"phase4";package.mkdir(parents=True)
        fixture_schema=self.path.parent/"schemas/story_pipeline/script_v0.schema.json"
        fixture_schema.parent.mkdir(parents=True,exist_ok=True)
        fixture_schema.write_bytes(subprocess.check_output(["git","show","492e9cf:schemas/story_pipeline/script_v0.schema.json"]))
        (package/"__init__.py").write_text("",encoding="utf8")
        for module in ("schema","management","characters","sources","workspace"):
            (package/f"{module}.py").write_bytes(subprocess.check_output(["git","show",f"492e9cf:tools/script_workspace/{module}.py"]))
        original=self.path.read_bytes()
        code="""
import sys,sqlite3
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from phase4.workspace import Workspace
try:
    Workspace(Path(sys.argv[2]))
except sqlite3.DatabaseError:
    sys.exit(0)
sys.exit(1)
"""
        result=subprocess.run([sys.executable,"-c",code,str(package.parent),str(self.path)],capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(self.path.read_bytes(),original)
        self.assertEqual(rows(self.path),before)
        self.assertEqual(workspace.execute("source_links",dict(story="book",episode=1))[0]["status"],"resolved")
        preview=workspace.execute("handoff_preview",dict(story="book",episode=1,mode="selected_references"))
        result=workspace.execute("handoff_create",dict(story="book",episode=1,mode="selected_references",token=preview["token"],confirm=True))
        self.assertEqual(result["script_version"],1)
