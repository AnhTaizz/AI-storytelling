import importlib.util
import sqlite3
import subprocess
import sys
import unittest
from contextlib import closing

from test_intelligence import MemoryFixture
from tools.script_workspace.workspace import Workspace


class MigrationTests(unittest.TestCase):
    def test_v7_consent_backup_interruption_all_records_and_old_loader(self):
        f=MemoryFixture(self);w=f.w;path=f.path
        scope=dict(story="book",episode=1)
        req=dict(**scope,origin="historical_unknown")
        p=w.execute("workbench_prepare_preview",req)
        run=w.execute("workbench_prepare",dict(**req,token=p["token"],confirm=True))
        req=dict(**scope,target=dict(kind="editorial",id=f.pin),expected=1,use_saved_context=True,config={})
        p=w.execute("quality_preview",req)
        report=w.execute("quality_create",dict(**req,token=p["token"],confirm=True))
        w.execute("quality_review",dict(**scope,report=report["id"],revision=0,issues={},semantic={}))
        req=dict(**scope,mode="selected_references")
        p=w.execute("handoff_preview",req);w.execute("handoff_create",dict(**req,token=p["token"],confirm=True))
        with closing(sqlite3.connect(path)) as db,db:
            for table in ("memory_reviews","memory_contexts","memory_artifacts"):db.execute("DROP TABLE "+table)
            db.execute("PRAGMA user_version=7")
        def rows(candidate):
            with closing(sqlite3.connect(candidate)) as db:
                names=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'") if not r[0].startswith("memory_")]
                return {name:db.execute("SELECT * FROM "+name+" ORDER BY rowid").fetchall() for name in names}
        before,raw=rows(path),path.read_bytes()
        with self.assertRaisesRegex(ValueError,"--migrate"):Workspace(path)
        self.assertEqual(path.read_bytes(),raw)
        code="""
import os,sys
from pathlib import Path
from tools.script_workspace import schema
old=schema.sqlite3.connect
def connect(*args,**kwargs):
    db=old(*args,**kwargs)
    db.set_trace_callback(lambda sql:os._exit(7) if sql.startswith(sys.argv[2]) else None)
    return db
schema.sqlite3.connect=connect
schema.initialize(Path(sys.argv[1]),migrate=True)
"""
        for statement in ("CREATE TABLE memory_reviews","COMMIT"):
            with self.subTest(statement=statement):
                result=subprocess.run([sys.executable,"-c",code,str(path),statement],capture_output=True)
                self.assertEqual(result.returncode,7,result.stderr)
                self.assertEqual(rows(path),before)
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],7)
                    self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE name LIKE 'memory_%'").fetchall(),[])
        for backup in path.parent.glob("*.schema7-*.bak"):self.assertEqual(rows(backup),before)
        upgraded=Workspace(path,migrate=True);self.assertEqual(rows(path),before)
        old=path.parent/"phase9_schema.py"
        old.write_bytes(subprocess.check_output(["git","show","6655104:tools/script_workspace/schema.py"]))
        spec=importlib.util.spec_from_file_location("phase9_schema",old)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        raw=path.read_bytes()
        with self.assertRaises(sqlite3.DatabaseError):module.initialize(path,migrate=True)
        self.assertEqual(path.read_bytes(),raw)
        self.assertEqual(upgraded.execute("quality_read",dict(**scope,report=report["id"]))["payload"],report["payload"])
        self.assertEqual(upgraded.execute("workbench_read",dict(**scope,id=run["id"]))["payload"],run["payload"])
        self.assertEqual(upgraded.execute("intelligence_catalog",dict(story="book",cutoff=3))["total"],0)
