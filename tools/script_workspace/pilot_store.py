"""SQLite side-store for opt-in P1-02 offline Studio Pilot (never alters Studio schema v8)."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from .pilot_workflow import (
    EpisodeScope,
    PilotSession,
    RevisionConflictError,
    build_scene_plan,
)

DEFAULT_MOCK_SECTIONS: List[Dict[str, Any]] = [
    {
        "beat_id": "B1",
        "speaker": "NARRATOR",
        "source_refs": ["[1.1]", "[1.2]"],
        "text": (
            "Buổi sáng đầu tuần ở hành lang lớp học vẫn ồn ào như mọi khi. "
            "Nhân vật chính ngồi cạnh cửa sổ, vừa nghe tiếng mưa rơi vừa ghi chép lại lịch trực nhật."
        ),
    },
    {
        "beat_id": "B2",
        "speaker": "NARRATOR",
        "source_refs": ["[1.3]", "[1.4]"],
        "text": (
            "Người bạn cùng bàn bất ngờ đặt lên bàn một hộp sữa ấm và nhắc khéo về bài kiểm tra sắp tới. "
            "Không khí căng thẳng ban đầu lập tức dịu xuống bằng một câu đùa nhẹ nhàng."
        ),
    },
]

DEFAULT_MOCK_SOURCES: Dict[str, str] = {
    "[1.1]": "The Monday morning hallway buzzed with the usual chatter before homeroom.",
    "[1.2]": "Sitting by the window, the protagonist listened to the rain while noting down duty schedules.",
    "[1.3]": "The seatmate placed a warm carton of milk on the desk and gave a gentle reminder about the quiz.",
    "[1.4]": "A light joke immediately eased the early-morning tension between them.",
}

DEFAULT_SEEDED_FINDINGS: List[Dict[str, Any]] = [
    {
        "id": "F_SEEDED_01",
        "severity": "HIGH",
        "beat_id": "B1",
        "summary": "SEEDED_TEST_FINDING: Kiểm tra lại chi tiết lịch trực nhật ở B1 để thử quy trình sửa và giải quyết lỗi.",
    }
]


class PilotStore:
    """Dedicated SQLite side-store ``<studio_db>.pilot.sqlite3`` with BEGIN IMMEDIATE."""

    def __init__(self, studio_db_path: Path) -> None:
        self.studio_db_path = Path(studio_db_path).resolve()
        self.db_path = self.studio_db_path.with_name(self.studio_db_path.name + ".pilot.sqlite3")
        self.export_root = self.studio_db_path.parent / "pilot_exports"
        self.export_root.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        return conn

    def _init_schema(self) -> None:
        with closing(self._connect()) as conn:
            conn.executescript(
                """
                    CREATE TABLE IF NOT EXISTS pilot_sessions (
                        session_id TEXT PRIMARY KEY,
                        story_id TEXT NOT NULL,
                        story_title TEXT NOT NULL,
                        season INTEGER NOT NULL,
                        episode INTEGER NOT NULL,
                        source_id TEXT NOT NULL,
                        chapter_start INTEGER NOT NULL,
                        chapter_end INTEGER NOT NULL,
                        cutoff_chapter INTEGER NOT NULL,
                        target_duration_min INTEGER NOT NULL,
                        wpm INTEGER NOT NULL,
                        profile TEXT NOT NULL,
                        mode TEXT NOT NULL,
                        source_binding_verified INTEGER NOT NULL,
                        full_vi_reference_units INTEGER,
                        revision INTEGER NOT NULL,
                        sections_json TEXT NOT NULL,
                        source_excerpts_json TEXT NOT NULL,
                        unresolved_findings_json TEXT NOT NULL,
                        owner_review_json TEXT NOT NULL,
                        review_stale INTEGER NOT NULL,
                        provider_dispatch_count INTEGER NOT NULL DEFAULT 0,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS pilot_revisions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL REFERENCES pilot_sessions(session_id) ON DELETE CASCADE,
                        revision INTEGER NOT NULL,
                        content_hash TEXT NOT NULL,
                        source_refs_hash TEXT NOT NULL,
                        sections_json TEXT NOT NULL,
                        note TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS pilot_reviews (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL REFERENCES pilot_sessions(session_id) ON DELETE CASCADE,
                        revision INTEGER NOT NULL,
                        content_hash TEXT NOT NULL,
                        scores_json TEXT NOT NULL,
                        weighted_total REAL,
                        status TEXT NOT NULL,
                        decision TEXT NOT NULL,
                        binding_json TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS pilot_exports (
                        export_id TEXT PRIMARY KEY,
                        session_id TEXT NOT NULL REFERENCES pilot_sessions(session_id) ON DELETE CASCADE,
                        revision INTEGER NOT NULL,
                        review_tag TEXT NOT NULL,
                        package_dir TEXT NOT NULL,
                        txt_path TEXT NOT NULL,
                        json_path TEXT NOT NULL,
                        sidecar_path TEXT NOT NULL,
                        manifest_path TEXT NOT NULL,
                        txt_bytes_sha256 TEXT NOT NULL,
                        normalized_content_sha256 TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    """
            )

    def _row_to_session(self, row: sqlite3.Row) -> PilotSession:
        avail = tuple(range(1, max(int(row["cutoff_chapter"]), int(row["chapter_end"])) + 1))
        scope = EpisodeScope(
            story_id=row["story_id"],
            season=int(row["season"]),
            episode=int(row["episode"]),
            source_id=row["source_id"],
            chapter_start=int(row["chapter_start"]),
            chapter_end=int(row["chapter_end"]),
            available_chapters=avail,
            cutoff_chapter=int(row["cutoff_chapter"]),
            profile=row["profile"],
            target_duration_min=int(row["target_duration_min"]),
            wpm=int(row["wpm"]),
        )
        return PilotSession(
            scope=scope,
            mode=row["mode"],
            sections=json.loads(row["sections_json"]),
            source_binding_verified=bool(row["source_binding_verified"]),
            revision=int(row["revision"]),
            unresolved_critical_high=json.loads(row["unresolved_findings_json"]),
            owner_review=json.loads(row["owner_review_json"]),
            review_stale=bool(row["review_stale"]),
            provider_dispatch_count=int(row["provider_dispatch_count"]),
        )

    def _serialize_session(self, conn: sqlite3.Connection, row: sqlite3.Row) -> Dict[str, Any]:
        sess = self._row_to_session(row)
        full_vi_ref = row["full_vi_reference_units"]
        diag = sess.inspect_diagnostics(full_vi_reference_units=full_vi_ref)
        plan = build_scene_plan(
            sess.scope,
            full_vi_reference_units=full_vi_ref,
            actual_units=diag["units"],
        )
        revs = [
            {
                "revision": r["revision"],
                "content_hash": r["content_hash"],
                "note": r["note"],
                "created_at": r["created_at"],
            }
            for r in conn.execute(
                "SELECT revision, content_hash, note, created_at FROM pilot_revisions WHERE session_id=? ORDER BY revision DESC",
                (row["session_id"],),
            ).fetchall()
        ]
        exports = [
            {
                "export_id": e["export_id"],
                "revision": e["revision"],
                "review_tag": e["review_tag"],
                "package_dir": e["package_dir"],
                "txt_path": e["txt_path"],
                "json_path": e["json_path"],
                "sidecar_path": e["sidecar_path"],
                "manifest_path": e["manifest_path"],
                "txt_bytes_sha256": e["txt_bytes_sha256"],
                "normalized_content_sha256": e["normalized_content_sha256"],
                "created_at": e["created_at"],
            }
            for e in conn.execute(
                "SELECT * FROM pilot_exports WHERE session_id=? ORDER BY created_at DESC",
                (row["session_id"],),
            ).fetchall()
        ]
        return {
            "session_id": row["session_id"],
            "story_id": row["story_id"],
            "story_title": row["story_title"],
            "season": int(row["season"]),
            "episode": int(row["episode"]),
            "source_id": row["source_id"],
            "chapter_start": int(row["chapter_start"]),
            "chapter_end": int(row["chapter_end"]),
            "cutoff_chapter": int(row["cutoff_chapter"]),
            "target_duration_min": int(row["target_duration_min"]),
            "wpm": int(row["wpm"]),
            "profile": row["profile"],
            "mode": row["mode"],
            "source_binding_verified": bool(row["source_binding_verified"]),
            "full_vi_reference_units": full_vi_ref,
            "revision": sess.revision,
            "content_hash": sess.content_hash(),
            "sections": sess.sections,
            "source_excerpts": json.loads(row["source_excerpts_json"]),
            "unresolved_findings": sess.unresolved_critical_high,
            "owner_review": sess.owner_review,
            "review_stale": sess.review_stale,
            "provider_dispatch_count": sess.provider_dispatch_count,
            "scene_plan": plan,
            "diagnostics": diag,
            "revisions": revs,
            "exports": exports,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def list_sessions(self) -> Dict[str, Any]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT session_id, story_id, story_title, season, episode, mode, revision, target_duration_min, wpm, updated_at "
                "FROM pilot_sessions ORDER BY updated_at DESC"
            ).fetchall()
            return {"sessions": [dict(r) for r in rows]}

    def get_session(self, session_id: str) -> Dict[str, Any]:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM pilot_sessions WHERE session_id=?", (session_id,)).fetchone()
            if not row:
                raise ValueError(f"Không tìm thấy phiên pilot: {session_id}")
            return self._serialize_session(conn, row)

    def create_session(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        mode = str(payload.get("mode", "MOCK")).upper()
        if mode not in {"MOCK", "REPLAY"}:
            raise ValueError("Chế độ pilot chỉ chấp nhận MOCK hoặc REPLAY.")
        story_id = str(payload.get("story_id", "demo_story")).strip()
        story_title = str(payload.get("story_title") or story_id).strip()
        season = int(payload.get("season", 1))
        episode = int(payload.get("episode", 1))
        source_id = str(payload.get("source_id", "synthetic_en_v1")).strip()
        chapter_start = int(payload.get("chapter_start", 1))
        chapter_end = int(payload.get("chapter_end", 3))
        cutoff_chapter = int(payload.get("cutoff_chapter", max(chapter_end, 3)))
        target_duration_min = int(payload.get("target_duration_min", 30))
        wpm = int(payload.get("wpm", 200))
        profile = str(payload.get("profile", "romcom")).strip() or "romcom"
        full_vi_ref = payload.get("full_vi_reference_units")
        if full_vi_ref is not None and full_vi_ref != "":
            full_vi_ref = int(full_vi_ref)
        else:
            full_vi_ref = None

        avail = tuple(range(1, max(cutoff_chapter, chapter_end) + 1))
        scope = EpisodeScope(
            story_id=story_id,
            season=season,
            episode=episode,
            source_id=source_id,
            chapter_start=chapter_start,
            chapter_end=chapter_end,
            available_chapters=avail,
            cutoff_chapter=cutoff_chapter,
            profile=profile,
            target_duration_min=target_duration_min,
            wpm=wpm,
        )

        if mode == "MOCK":
            sections = payload.get("sections") or DEFAULT_MOCK_SECTIONS
            source_excerpts = payload.get("source_excerpts") or DEFAULT_MOCK_SOURCES
            include_seeded = bool(payload.get("include_seeded_finding", True))
            findings = payload.get("unresolved_findings")
            if findings is None:
                findings = DEFAULT_SEEDED_FINDINGS if include_seeded else []
            source_binding_verified = bool(payload.get("source_binding_verified", True))
        else:
            replay_text = str(payload.get("replay_text", "")).strip()
            sections = payload.get("sections")
            if not sections:
                if not replay_text:
                    raise ValueError("Chế độ REPLAY cần cung cấp sections hoặc replay_text.")
                paras = [p.strip() for p in replay_text.split("\n\n") if p.strip()]
                sections = [
                    {"beat_id": f"B{i}", "speaker": "NARRATOR", "source_refs": [f"[1.{i}]"], "text": p}
                    for i, p in enumerate(paras, 1)
                ]
            source_excerpts = payload.get("source_excerpts") or {
                "[1.1]": "Verified REPLAY source binding excerpt (offline local artifact)."
            }
            findings = payload.get("unresolved_findings") or []
            source_binding_verified = bool(payload.get("source_binding_verified", True))

        sess = PilotSession(
            scope=scope,
            mode=mode,
            sections=sections,
            source_binding_verified=source_binding_verified,
            unresolved_critical_high=findings,
        )
        session_id = f"pilot_{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc).isoformat()
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                conn.execute(
                    """
                    INSERT INTO pilot_sessions (
                        session_id, story_id, story_title, season, episode, source_id,
                        chapter_start, chapter_end, cutoff_chapter, target_duration_min,
                        wpm, profile, mode, source_binding_verified, full_vi_reference_units,
                        revision, sections_json, source_excerpts_json, unresolved_findings_json,
                        owner_review_json, review_stale, provider_dispatch_count, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        session_id, scope.story_id, story_title, scope.season, scope.episode, scope.source_id,
                        scope.chapter_start, scope.chapter_end, scope.cutoff_chapter, scope.target_duration_min,
                        scope.wpm, scope.profile, sess.mode, int(sess.source_binding_verified), full_vi_ref,
                        sess.revision, json.dumps(sess.sections, ensure_ascii=False),
                        json.dumps(source_excerpts, ensure_ascii=False),
                        json.dumps(sess.unresolved_critical_high, ensure_ascii=False),
                        json.dumps(sess.owner_review, ensure_ascii=False),
                        int(sess.review_stale), 0, now, now,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO pilot_revisions (session_id, revision, content_hash, source_refs_hash, sections_json, note, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        session_id, sess.revision, sess.content_hash(), sess.source_refs_hash(),
                        json.dumps(sess.sections, ensure_ascii=False), "initial", now,
                    ),
                )
                conn.execute("COMMIT")
            except BaseException:
                conn.execute("ROLLBACK")
                raise
            row = conn.execute("SELECT * FROM pilot_sessions WHERE session_id=?", (session_id,)).fetchone()
            return self._serialize_session(conn, row)

    def preview_diff(self, session_id: str, beat_index: int, new_text: str) -> Dict[str, Any]:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM pilot_sessions WHERE session_id=?", (session_id,)).fetchone()
            if not row:
                raise ValueError(f"Không tìm thấy phiên pilot: {session_id}")
            sess = self._row_to_session(row)
            if beat_index < 0 or beat_index >= len(sess.sections):
                raise ValueError(f"beat_index {beat_index} nằm ngoài phạm vi.")
            old_text = str(sess.sections[beat_index].get("text", ""))
            from .pilot_workflow import compute_unified_diff
            label = str(sess.sections[beat_index].get("beat_id", f"B{beat_index + 1}"))
            return {"beat_id": label, "diff": compute_unified_diff(old_text, str(new_text), label=label)}

    def edit_beat(
        self,
        session_id: str,
        beat_index: int,
        new_text: str,
        *,
        expected_revision: Optional[int] = None,
        resolved_finding_ids: Sequence[str] = (),
        resolution_note: str = "",
    ) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = conn.execute("SELECT * FROM pilot_sessions WHERE session_id=?", (session_id,)).fetchone()
                if not row:
                    raise ValueError(f"Không tìm thấy phiên pilot: {session_id}")
                sess = self._row_to_session(row)
                edit_res = sess.edit_beat(
                    beat_index,
                    new_text,
                    expected_revision=expected_revision,
                    resolved_finding_ids=resolved_finding_ids,
                    resolution_note=resolution_note,
                )
                conn.execute(
                    """
                    UPDATE pilot_sessions
                    SET revision=?, sections_json=?, unresolved_findings_json=?,
                        owner_review_json=?, review_stale=?, updated_at=?
                    WHERE session_id=?
                    """,
                    (
                        sess.revision,
                        json.dumps(sess.sections, ensure_ascii=False),
                        json.dumps(sess.unresolved_critical_high, ensure_ascii=False),
                        json.dumps(sess.owner_review, ensure_ascii=False),
                        int(sess.review_stale),
                        now,
                        session_id,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO pilot_revisions (session_id, revision, content_hash, source_refs_hash, sections_json, note, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        session_id, sess.revision, sess.content_hash(), sess.source_refs_hash(),
                        json.dumps(sess.sections, ensure_ascii=False),
                        resolution_note.strip() or f"edit_beat_{beat_index}", now,
                    ),
                )
                conn.execute("COMMIT")
            except BaseException:
                conn.execute("ROLLBACK")
                raise
            row2 = conn.execute("SELECT * FROM pilot_sessions WHERE session_id=?", (session_id,)).fetchone()
            out = self._serialize_session(conn, row2)
            out["last_diff"] = edit_res["diff"]
            return out

    def submit_review(self, session_id: str, scores: Sequence[Optional[float]], decision: str = "UNDECIDED") -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = conn.execute("SELECT * FROM pilot_sessions WHERE session_id=?", (session_id,)).fetchone()
                if not row:
                    raise ValueError(f"Không tìm thấy phiên pilot: {session_id}")
                sess = self._row_to_session(row)
                rev = sess.submit_owner_review(scores, decision=decision)
                conn.execute(
                    "UPDATE pilot_sessions SET owner_review_json=?, review_stale=?, updated_at=? WHERE session_id=?",
                    (json.dumps(sess.owner_review, ensure_ascii=False), int(sess.review_stale), now, session_id),
                )
                conn.execute(
                    """
                    INSERT INTO pilot_reviews (session_id, revision, content_hash, scores_json, weighted_total, status, decision, binding_json, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        session_id, sess.revision, sess.content_hash(),
                        json.dumps(rev["scores"]), rev["weighted_total"], rev["status"], rev["decision"],
                        json.dumps(rev["binding"], ensure_ascii=False), now,
                    ),
                )
                conn.execute("COMMIT")
            except BaseException:
                conn.execute("ROLLBACK")
                raise
            row2 = conn.execute("SELECT * FROM pilot_sessions WHERE session_id=?", (session_id,)).fetchone()
            return self._serialize_session(conn, row2)

    def export_package(self, session_id: str, *, approved_export: bool = False) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = conn.execute("SELECT * FROM pilot_sessions WHERE session_id=?", (session_id,)).fetchone()
                if not row:
                    raise ValueError(f"Không tìm thấy phiên pilot: {session_id}")
                sess = self._row_to_session(row)
                exp = sess.export_package(self.export_root, approved_export=approved_export)
                conn.execute(
                    """
                    INSERT INTO pilot_exports (
                        export_id, session_id, revision, review_tag, package_dir,
                        txt_path, json_path, sidecar_path, manifest_path,
                        txt_bytes_sha256, normalized_content_sha256, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        exp["export_id"], session_id, sess.revision, exp["review_tag"], exp["package_dir"],
                        exp["txt_path"], exp["json_path"], exp["sidecar_path"], exp["manifest_path"],
                        exp["txt_bytes_sha256"], exp["normalized_content_sha256"], now,
                    ),
                )
                conn.execute("COMMIT")
            except BaseException:
                conn.execute("ROLLBACK")
                raise
            return exp

    def get_export_file(self, export_id: str, kind: str) -> Path:
        col_map = {
            "txt": "txt_path",
            "json": "json_path",
            "sidecar": "sidecar_path",
            "manifest": "manifest_path",
        }
        if kind not in col_map:
            raise ValueError(f"Unsupported export file kind: {kind}")
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM pilot_exports WHERE export_id=?", (export_id,)).fetchone()
            if not row:
                raise ValueError(f"Unknown export_id: {export_id}")
            target = Path(row[col_map[kind]]).resolve()
            root = self.export_root.resolve()
            if not str(target).startswith(str(root)) or not target.is_file():
                raise ValueError("Export file path outside allowed export root or missing.")
            return target


__all__ = ["PilotStore", "RevisionConflictError"]
