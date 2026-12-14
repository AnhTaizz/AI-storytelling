import base64
import http.client
import json
import os
import subprocess
import sys
import socket
import time
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch
import io
import tempfile
import threading
import unittest
from pathlib import Path
from PIL import Image

from tools.script_workspace import server
from tools.script_workspace.workspace import Workspace


class ServerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.http = server.server(Workspace(Path(tmp.name)/"library.db",create=True), 0)
        self.addCleanup(self.http.server_close)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.addCleanup(self.http.shutdown)
        self.client = http.client.HTTPConnection(*self.http.server_address)
        self.addCleanup(self.client.close)

    def request(self, path, data=None, **headers):
        body = json.dumps(data) if data is not None else None
        self.client.request("POST" if body else "GET", path, body, {"Content-Type":"application/json", **headers})
        response = self.client.getresponse()
        return response.status, response.read()

    def test_editor_workflow_exports_saved_versions(self):
        for asset in ("/","/app.js","/app.css","/manage.js","/sources.js","/handoff.js","/studio.js","/studio.css","/presentation.js","/experience.js","/experience.css"):
            self.assertEqual(self.request(asset)[0], 200)
        self.assertEqual(self.request("/api/catalog", {"story_id":"mua","episodes":[{"episode":1}]})[0], 200)
        _, body = self.request("/api/library", {})
        ep = json.loads(body)[0]["id"]
        raw = "Trên bến.\r\n\r\nMưa rơi.".encode()
        _, body = self.request("/api/import", dict(episode=ep,parent=None,kind="external",filename="Mưa.txt",
                                                   bytes=base64.b64encode(raw).decode()))
        first = json.loads(body)["version"]
        self.assertEqual(self.request("/api/production", dict(episode=ep,version=first,review="done"))[0],200)
        self.assertEqual(self.request("/api/episode", dict(episode=ep,chapters="1–3",ordering=1))[0],400)
        _, body = self.request("/api/edit", dict(episode=ep,parent=first,texts=["Sương sớm.","Mưa rơi."]))
        edited = json.loads(body)["version"]
        _, body = self.request("/api/library", {})
        self.assertEqual(json.loads(json.loads(body)[0]["production"])["version"],first)
        def export(ext, version):
            status, body = self.request(f"/export.{ext}?episode={ep}&version={version}")
            self.assertEqual(status, 200)
            return body
        self.assertEqual(export("txt", first), "Trên bến.\n\nMưa rơi.\n".encode())
        self.assertEqual(json.loads(export("json", edited))["sections"][0], {"beat_id":"B1","text":"Sương sớm."})
        self.assertEqual(self.request("/api/history", {"episode":ep})[0], 200)
        self.assertEqual(self.request("/api/restore", dict(episode=ep,parent=edited,version=first))[0], 200)

    def test_cover_upload_validation_and_download_integrity(self):
        self.request("/api/story", {"id":"book","title":"Book"})
        raw = io.BytesIO()
        Image.new("RGB",(3,4)).save(raw,format="PNG")
        content = raw.getvalue()
        self.assertEqual(self.request("/cover?story=missing")[0],404)
        self.assertEqual(self.request("/api/cover", {"id":"book","bytes":base64.b64encode(b"bad").decode()})[0],400)
        self.assertEqual(self.request("/api/cover", {"id":"book","bytes":base64.b64encode(content).decode()})[0],200)
        self.assertEqual(self.request("/cover?story=book"),(200,content))

    def test_paths_origins_and_invalid_requests(self):
        for path, data, headers, status in [
            ("/../workspace.py",None,{},404), ("/export.txt?episode=../x",None,{},404),
            ("/",None,{"Host":"example.org"},403), ("/api/library",{},{"Origin":"https://example.org"},403),
            ("/api/library",{},{"Content-Type":"text/plain"},403), ("/bogus",{}, {},404),
            ("/api/catalog",{}, {},400), ("/api/catalog",{"story_id":"../x"}, {},400),
        ]:
            with self.subTest(path=path,headers=headers):
                self.assertEqual(self.request(path,data,**headers)[0], status)

    def test_missing_runtime_library_returns_readable_errors_without_replacement(self):
        self.request('/api/catalog', dict(story_id='recovery',episodes=[dict(episode=1)]))
        original=self.http.workspace.path
        saved=original.with_suffix('.saved')
        before=original.read_bytes()
        original.rename(saved)
        for path,data in (('/api/library',{}),('/cover?story=recovery',None),
                          ('/export.txt?episode=1&version=1',None)):
            with self.subTest(path=path):
                status,body=self.request(path,data)
                self.assertEqual(status,503)
                self.assertIn('Kiểm tra đường dẫn',json.loads(body)['error'])
                self.assertFalse(original.exists())
                self.assertEqual(saved.read_bytes(),before)
        saved.rename(original)
        status,body=self.request('/api/library',{})
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body)[0]['story'],'recovery')

    def test_startup_reserves_port_before_creating_or_migrating(self):
        import sqlite3
        from contextlib import closing
        from tools.script_workspace import schema
        with tempfile.TemporaryDirectory() as temp, socket.socket() as occupied:
            occupied.bind(('127.0.0.1',0));occupied.listen()
            port=occupied.getsockname()[1]
            missing=Path(temp)/'new'/'new.sqlite3'
            legacy=Path(temp)/'legacy.sqlite3'
            with closing(sqlite3.connect(legacy)) as db, db:
                db.execute(schema.LEGACY_EPISODES);db.execute(schema.VERSIONS)
            before=legacy.read_bytes()
            for candidate,flags,p in ((missing,['--create'],port),(legacy,['--migrate'],port),
                                      (missing,['--create'],-1),(missing,['--create'],65536)):
                with self.subTest(path=candidate,port=p), patch.object(sys,'argv',[
                    'studio','--database',str(candidate),'--port',str(p),*flags]), \
                     redirect_stderr(io.StringIO()) as error,self.assertRaises(SystemExit) as stopped:
                    server.main()
                self.assertEqual(stopped.exception.code,2)
                self.assertNotIn('Traceback',error.getvalue())
                self.assertFalse(missing.parent.exists())
                self.assertEqual(legacy.read_bytes(),before)
                self.assertEqual(list(Path(temp).glob('*.bak')),[])

    def test_ctrl_c_closes_listener_and_allows_clean_restart(self):
        path=self.http.workspace.path
        for _ in range(2):
            with patch.object(sys,'argv',['studio','--database',str(path),'--port','0']), \
                 patch.object(server.ThreadingHTTPServer,'serve_forever',side_effect=KeyboardInterrupt), \
                 redirect_stdout(io.StringIO()) as output:
                server.main()
            self.assertIn('Đã dừng Studio.',output.getvalue())
        self.assertEqual(self.request('/api/library',{})[0],200)

    def test_cli_rechecks_open_migrate_and_create_intent_at_initialization_boundary(self):
        import sqlite3
        from contextlib import closing
        from tools.script_workspace import schema
        real_server=server.server
        for flags in ([],['--migrate'],['--create']):
            with self.subTest(flags=flags),tempfile.TemporaryDirectory() as temp:
                candidate=Path(temp)/'race.sqlite3';saved=Path(temp)/'retained.sqlite3'
                if flags==['--migrate']:
                    with closing(sqlite3.connect(candidate)) as db,db:
                        db.execute(schema.LEGACY_EPISODES);db.execute(schema.VERSIONS)
                else:
                    Workspace(candidate,create=True).execute('story',dict(id='retained',title='Original payload'))
                original=candidate.read_bytes()
                if flags==['--create']:
                    candidate.rename(saved)  # CLI sees a missing creation destination.
                def change_after_cli_validation(workspace,port):
                    http=real_server(workspace,port)
                    if flags==['--create']:
                        candidate.write_bytes(original)  # Another process wins creation.
                    else:
                        candidate.rename(saved)  # Disappears only after the CLI check.
                    return http
                with patch.object(sys,'argv',['studio','--database',str(candidate),'--port','0',*flags]), \
                     patch.object(server,'server',side_effect=change_after_cli_validation), \
                     patch.object(server.ThreadingHTTPServer,'serve_forever') as serve, \
                     redirect_stderr(io.StringIO()) as error,self.assertRaises(SystemExit) as rejected:
                    server.main()
                self.assertEqual(rejected.exception.code,2)
                self.assertIn('Không thể mở thư viện',error.getvalue())
                serve.assert_not_called()
                self.assertEqual(saved.read_bytes(),original)
                if flags==['--create']:
                    self.assertEqual(candidate.read_bytes(),original)
                else:
                    self.assertFalse(candidate.exists())
                self.assertEqual(list(Path(temp).glob('*.bak')),[])

    def test_explicit_startup_and_windows_launcher_preserve_existing_v5_libraries(self):
        with tempfile.TemporaryDirectory() as temp:
            # NUL is a Windows character device, so isatty() can be true.
            output, errors = io.BytesIO(), io.BytesIO()
            with io.TextIOWrapper(output, encoding="cp1252", errors="strict") as stdout, \
                    io.TextIOWrapper(errors, encoding="cp1252", errors="strict") as stderr:
                with patch.object(stdout, "isatty", return_value=True), \
                        patch.object(stderr, "isatty", return_value=True), \
                        patch.object(sys, "stdout", stdout), patch.object(sys, "stderr", stderr), \
                        patch.object(sys, "argv", ["studio", "--database", str(Path(temp) / "synthetic.db"),
                                                   "--create", "--port", "0"]), \
                        patch.object(server.ThreadingHTTPServer, "serve_forever", side_effect=KeyboardInterrupt):
                    server.main()
                stdout.flush()
                self.assertIn("Mở http://127.0.0.1:".encode(), output.getvalue())
                self.assertIn("Đã dừng Studio.".encode(), output.getvalue())
                with patch.object(sys, "stdout", stdout), patch.object(sys, "stderr", stderr), \
                        patch.object(sys, "argv", ["studio", "--port", "-1"]), self.assertRaises(SystemExit):
                    server.main()
                stderr.flush()
                self.assertIn("Cổng phải nằm trong khoảng".encode(), errors.getvalue())
        with tempfile.TemporaryDirectory() as temp:
            existing=Path(temp)/"shared library.sqlite3";Workspace(existing,create=True)
            missing=Path(temp)/"typo"/"missing.sqlite3"
            cli=[sys.executable,"-u","-m","tools.script_workspace.server","--port","0"]
            pipe_env=dict(os.environ,PYTHONIOENCODING="cp1252:strict",PYTHONUTF8="0")
            commands=[cli]
            if sys.platform=="win32":
                commands.append(["powershell","-NoProfile","-ExecutionPolicy","RemoteSigned","-File",str(Path(server.ROOT)/"Start-Studio.ps1"),"-Python",sys.executable])
            before=existing.read_bytes()
            for command in commands:
                launcher=command is not cli
                for path,flags in ((missing,[]),(existing,["-Create" if launcher else "--create"])):
                    with self.subTest(command=command,path=path):
                        result=subprocess.run([*command,"-Database" if launcher else "--database",str(path),*flags],capture_output=True,timeout=20,env=pipe_env)
                        self.assertNotEqual(result.returncode,0)
                        self.assertFalse(missing.parent.exists())
                        if not launcher:
                            message=result.stderr.decode("utf-8")
                            self.assertTrue("Không tìm thấy thư viện" in message or "Thư viện đã tồn tại" in message)
            for path,flags in ((existing,[]),(missing,["--create"])):
                process=subprocess.Popen([*cli,"--database",str(path),*flags],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=pipe_env)
                try:self.assertIn("Mở http://127.0.0.1:".encode(),process.stdout.readline())
                finally:process.terminate();process.communicate(timeout=10)
            self.assertTrue(missing.is_file())
            self.assertEqual(existing.read_bytes(),before)
            # Exercise the entrypoint in the measured process as well as the real CLI.
            # Only the blocking serve loop is replaced; library validation and binding run.
            for candidate,flags in ((Path(temp)/"direct.sqlite3",["--create"]),(existing,[])):
                with self.subTest(entrypoint=candidate),patch.object(sys,"argv",["studio","--port","0","--database",str(candidate),*flags]), \
                     patch.object(server.ThreadingHTTPServer,"serve_forever",return_value=None) as serve,redirect_stdout(io.StringIO()):
                    server.main()
                    serve.assert_called_once()
            for candidate,flags in ((Path(temp)/"absent.sqlite3",[]),(existing,["--create"]),(Path(temp)/"absent.sqlite3",["--migrate"])):
                with self.subTest(entrypoint=candidate,flags=flags),patch.object(sys,"argv",["studio","--database",str(candidate),*flags]), \
                     redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as rejected:
                    server.main()
                self.assertEqual(rejected.exception.code,2)
                self.assertEqual(existing.read_bytes(),before)
                self.assertFalse((Path(temp)/"absent.sqlite3").exists())
            if sys.platform=="win32":
                with socket.socket() as probe:
                    probe.bind(("127.0.0.1",0));port=probe.getsockname()[1]
                process=subprocess.Popen([*commands[1],"-Database",str(existing),"-Port",str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
                try:
                    deadline=time.monotonic()+20
                    while True:
                        try:
                            with socket.create_connection(("127.0.0.1",port),timeout=.2):break
                        except OSError:
                            if process.poll() is not None:
                                _,details=process.communicate(timeout=10)
                                self.fail("Windows launcher exited before serving the synthetic library: "
                                          +details.decode("utf-8",errors="backslashreplace"))
                            if time.monotonic()>deadline:self.fail("Windows launcher did not start the synthetic library")
                            time.sleep(.1)
                    client=http.client.HTTPConnection("127.0.0.1",port)
                    try:
                        client.request("POST","/api/studio_info","{}",{"Content-Type":"application/json"})
                        self.assertEqual(json.loads(client.getresponse().read())["schema"],8)
                    finally:client.close()
                finally:
                    if process.poll() is None:
                        stopped=subprocess.run(["taskkill","/PID",str(process.pid),"/T","/F"],capture_output=True)
                        self.assertEqual(stopped.returncode,0,stopped.stderr.decode(errors="backslashreplace"))
                    process.wait(timeout=10)
                with self.assertRaises(OSError):socket.create_connection(("127.0.0.1",port),timeout=.2)
                self.assertEqual(existing.read_bytes(),before)
