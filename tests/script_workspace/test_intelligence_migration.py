import importlib.util
import base64
import json
import sqlite3
import subprocess
import sys
import unittest
from contextlib import closing

from test_intelligence import MemoryFixture
from tools.script_workspace.workspace import Workspace
from release_verify import inventory


class MigrationTests(unittest.TestCase):
    def test_v8_consistent_backup_restore_preserves_all_histories_blobs_reviews_and_incomplete_tasks(self):
        f=MemoryFixture(self);w=f.w;scope=dict(story='book',episode=1)
        ids=[f.imported(n) for n in (1,2,3)]
        w.execute('intelligence_review',dict(story='book',id=ids[0],cutoff=3,revision=0,items={},identities={}))
        request=f.selection(ids,cutoff=3,query='Minh',strategy='entity_dossier',include_current=True,owner_reviewed=True,expected=1)
        p=w.execute('intelligence_context_preview',request)
        package=w.execute('intelligence_context_create',dict(**request,token=p['token'],confirm=True))
        request=dict(**scope,collection=f.collection,cutoff=3,id=package['id'],expected=1,
                     template='builtin-direct-v1',committed_package=dict(id=package['id'],sha256=package['sha256']))
        p=w.execute('intelligence_task_preview',request)
        run=w.execute('intelligence_task_create',dict(**request,token=p['token'],confirm=True))
        saved=w.execute('read',dict(episode=1,version=f.pin))['script']
        request=dict(**scope,run=run['id'],committed_run=run['id'],file=dict(filename='candidate.json',bytes=base64.b64encode(json.dumps(saved).encode()).decode()))
        p=w.execute('workbench_output',request)
        candidate=w.execute('workbench_output',dict(**request,token=p['token'],confirm=True))
        request=dict(**scope,origin='historical_unknown')
        p=w.execute('workbench_prepare_preview',request)
        incomplete=w.execute('workbench_prepare',dict(**request,token=p['token'],confirm=True))
        request=dict(**scope,target=dict(kind='editorial',id=f.pin),expected=1,use_saved_context=True,config={})
        p=w.execute('quality_preview',request)
        report=w.execute('quality_create',dict(**request,token=p['token'],confirm=True))
        w.execute('quality_review',dict(**scope,report=report['id'],revision=0,issues={},semantic={}))
        request=dict(**scope,mode='selected_references')
        p=w.execute('handoff_preview',request);w.execute('handoff_create',dict(**request,token=p['token'],confirm=True))
        child=w.execute('edit',dict(episode=1,parent=f.pin,texts=['Changed narration','Another section']))['version']
        restored=w.execute('restore',dict(episode=1,parent=child,version=f.pin))['version']
        backup=f.path.with_suffix('.backup');copy=f.path.with_suffix('.restored')
        with closing(sqlite3.connect(f.path.resolve().as_uri()+'?mode=ro',uri=True)) as db,closing(sqlite3.connect(backup)) as target:
            before=inventory(db);db.backup(target)
        copy.write_bytes(backup.read_bytes())
        for path in (backup,copy):
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute('PRAGMA integrity_check').fetchone(),('ok',))
                self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
                self.assertEqual(inventory(db),before)
            reopened=Workspace(path)
            self.assertEqual(reopened.execute('history',dict(episode=1))[0]['id'],restored)
            self.assertEqual(json.loads(reopened.execute('library',{})[0]['production'])['version'],f.pin)
            self.assertEqual(reopened.execute('workbench_read',dict(**scope,id=candidate['id']))['sha256'],candidate['sha256'])
            self.assertEqual(reopened.execute('workbench_read',dict(**scope,id=run['id']))['review']['status'],'imported')
            self.assertEqual(reopened.execute('workbench_read',dict(**scope,id=incomplete['id']))['review']['status'],'prepared')
            self.assertEqual(reopened.execute('quality_read',dict(**scope,report=report['id']))['payload'],report['payload'])
            self.assertEqual(reopened.execute('intelligence_context_read',dict(story='book',collection=f.collection,cutoff=3,id=package['id']))['sha256'],package['sha256'])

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
