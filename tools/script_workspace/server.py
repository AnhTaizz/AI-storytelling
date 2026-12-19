"""Run with python -m tools.script_workspace.server."""
import argparse
import json
import sqlite3
import sys
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from tools.story_pipeline.checks import script_text
from .pilot_store import PilotStore
from .workspace import LIMIT, ROOT, Workspace, encode

STATIC = Path(__file__).with_name("static")
ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/app.css": ("app.css", "text/css"), "/manage.js": ("manage.js", "text/javascript"),
          "/characters.js": ("characters.js", "text/javascript"), "/sources.js": ("sources.js", "text/javascript"),
          "/handoff.js": ("handoff.js", "text/javascript")}
ASSETS["/studio.js"] = ("studio.js", "text/javascript")
ASSETS["/studio.css"] = ("studio.css", "text/css")
ASSETS["/batch.js"] = ("batch.js", "text/javascript")
ASSETS["/workbench.js"] = ("workbench.js", "text/javascript")
ASSETS["/quality.js"] = ("quality.js", "text/javascript")
ASSETS["/intelligence.js"] = ("intelligence.js", "text/javascript")
ASSETS["/presentation.js"] = ("presentation.js", "text/javascript")
ASSETS["/experience.js"] = ("experience.js", "text/javascript")
ASSETS["/experience.css"] = ("experience.css", "text/css")


def _dispatch_pilot_api(store, action, data):
    if action == "pilot_list":
        return store.list_sessions()
    if action == "pilot_create":
        return store.create_session(data)
    if action == "pilot_get":
        return store.get_session(str(data["session_id"]))
    if action == "pilot_diff":
        return store.preview_diff(str(data["session_id"]), int(data["beat_index"]), str(data["new_text"]))
    if action == "pilot_edit":
        return store.edit_beat(
            str(data["session_id"]),
            int(data["beat_index"]),
            str(data["new_text"]),
            expected_revision=data.get("expected_revision"),
            resolved_finding_ids=data.get("resolved_finding_ids", ()),
            resolution_note=str(data.get("resolution_note", "")),
        )
    if action == "pilot_review":
        return store.submit_review(
            str(data["session_id"]),
            data["scores"],
            decision=str(data.get("decision", "UNDECIDED")),
        )
    if action == "pilot_export":
        return store.export_package(
            str(data["session_id"]),
            approved_export=bool(data.get("approved_export", False)),
        )
    raise ValueError(f"Unknown pilot action: {action}")


def server(workspace, port, *, pilot_enabled=False):
    class Handler(BaseHTTPRequestHandler):
        def respond(self, body, mime, status=200, filename=None):
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
            if filename:
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.end_headers()
            self.wfile.write(body)

        def allowed(self):
            host = f"127.0.0.1:{self.server.server_port}"
            return self.headers.get("Host") == host and self.headers.get("Origin", "http://" + host) == "http://" + host

        def do_GET(self):
            if not self.allowed():
                return self.send_error(403)
            url = urlsplit(self.path)
            if url.path == "/api/studio_info":
                info = {
                    "pilot_enabled": bool(self.server.pilot_enabled),
                    "mode": "PILOT_OFFLINE" if self.server.pilot_enabled else "STUDIO_STANDARD",
                    "external_api_enabled": False,
                }
                return self.respond(encode(info), "application/json")
            if url.path == "/pilot.js":
                if not self.server.pilot_enabled:
                    return self.respond(b"/* pilot offline disabled */\n", "text/javascript")
                return self.respond((STATIC / "pilot.js").read_bytes(), "text/javascript")
            if url.path == "/pilot_download":
                if not self.server.pilot_enabled or self.server.pilot_store is None:
                    return self.send_error(404)
                try:
                    params = parse_qs(url.query)
                    fpath = self.server.pilot_store.get_export_file(params["export_id"][0], params["kind"][0])
                except (KeyError, ValueError):
                    return self.send_error(404)
                mime = "text/plain" if fpath.suffix == ".txt" else "application/json"
                return self.respond(fpath.read_bytes(), mime, filename=fpath.name)
            if url.path in ASSETS:
                name, mime = ASSETS[url.path]
                return self.respond((STATIC / name).read_bytes(), mime)
            if url.path == "/cover":
                try:
                    with closing(sqlite3.connect(self.server.workspace.path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
                        row = db.execute("SELECT cover,cover_type FROM stories WHERE id=?", (parse_qs(url.query).get("story", [""])[0],)).fetchone()
                except sqlite3.OperationalError:
                    return self.unavailable()
                if not row or not row[0]:
                    return self.send_error(404)
                return self.respond(row[0], row[1])
            if url.path not in {"/export.txt", "/export.json"}:
                return self.send_error(404)
            try:
                params = parse_qs(url.query)
                episode, version = (int(params[key][0]) for key in ("episode", "version"))
                script = self.server.workspace.execute("read", dict(episode=episode, version=version))["script"]
            except (KeyError, ValueError):
                return self.send_error(404)
            except sqlite3.OperationalError:
                return self.unavailable()
            txt = url.path.endswith(".txt")
            body = (script_text(script) + "\n").encode() if txt else encode(script)
            self.respond(body, "text/plain" if txt else "application/json",
                         filename=f"tap-{episode}-v{version}.{url.path.split('.')[-1]}")

        def do_POST(self):
            if not self.allowed() or self.headers.get_content_type() != "application/json":
                return self.send_error(403)
            if not self.path.startswith("/api/"):
                return self.send_error(404)
            try:
                length = int(self.headers.get("Content-Length", 0))
                maximum = 8 * LIMIT if self.path.startswith(("/api/source_","/api/batch_")) else 4 * LIMIT
                if not 0 < length <= maximum:
                    raise ValueError("Dữ liệu quá lớn hoặc trống.")
                data = json.loads(self.rfile.read(length).decode())
                action = self.path[5:]
                if action.startswith("pilot_"):
                    if not self.server.pilot_enabled or self.server.pilot_store is None:
                        return self.send_error(404)
                    result = _dispatch_pilot_api(self.server.pilot_store, action, data)
                else:
                    result = self.server.workspace.execute(action, data)
            except (UnicodeError, json.JSONDecodeError, RecursionError):
                return self.respond(encode({"error": "Kiểm tra mã hóa UTF-8 và cú pháp JSON."}), "application/json", 400)
            except (KeyError, TypeError, OverflowError, sqlite3.InterfaceError, sqlite3.ProgrammingError):
                return self.respond(encode({"error": "Dữ liệu thiếu hoặc sai kiểu."}), "application/json", 400)
            except (ValueError, sqlite3.IntegrityError) as exc:
                return self.respond(encode({"error": str(exc)}), "application/json", 400)
            except sqlite3.OperationalError:
                return self.unavailable()
            self.respond(encode(result), "application/json")

        def unavailable(self):
            return self.respond(encode({"error": "Không thể truy cập thư viện. Kiểm tra đường dẫn và bản sao lưu rồi thử lại."}), "application/json", 503)

    http = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    http.workspace = workspace
    http.pilot_enabled = bool(pilot_enabled)
    http.pilot_store = PilotStore(workspace.path) if (pilot_enabled and workspace is not None) else None
    return http


def main():
    # Windows pipes and NUL can use a code page without Vietnamese (even if isatty).
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="AI Storytelling Studio · thư viện biên tập cục bộ")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--database", type=Path, default=ROOT / ".local/script_workspace/library.sqlite3",
                        help="Đường dẫn tới thư viện SQLite cục bộ")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--migrate", action="store_true", help="Đồng ý sao lưu và nâng thư viện cũ lên schema v8")
    mode.add_argument("--create", action="store_true", help="Tạo thư viện mới ở đường dẫn chưa tồn tại")
    parser.add_argument("--pilot", action="store_true", help="Bật tab Pilot Offline (cô lập, không gọi API ngoài)")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("Cổng phải nằm trong khoảng 0–65535 (0 để chọn cổng trống).")
    args.database = args.database.expanduser()
    if args.create and args.database.exists():
        parser.error("Thư viện đã tồn tại; bỏ --create để mở. Không ghi đè dữ liệu.")
    if not args.create and not args.database.is_file():
        parser.error("Không tìm thấy thư viện. Kiểm tra --database; chỉ dùng --create khi chủ động tạo thư viện mới.")
    # Reserve the port before creating a library or performing an approved migration.
    try:
        http = server(None, args.port)
    except OSError as exc:
        parser.error(f"Không thể mở cổng {args.port}. Hãy dừng Studio cũ hoặc chọn --port khác: {exc}")
    with http:
        try:
            http.workspace = Workspace(args.database, migrate=args.migrate, create=args.create)
            if args.pilot:
                http.pilot_enabled = True
                http.pilot_store = PilotStore(http.workspace.path)
        except (OSError, sqlite3.Error, ValueError) as exc:
            parser.error(f"Không thể mở thư viện {args.database}: {exc}")
        print(f"Mở http://127.0.0.1:{http.server_port}/", flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            print("\nĐã dừng Studio.", flush=True)


if __name__ == "__main__":
    main()
