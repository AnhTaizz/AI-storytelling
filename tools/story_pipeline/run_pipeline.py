"""Run the story pipeline end to end: Brief -> Plan -> Script -> Critic -> Revision.

Usage (from the repository root, with Gemini keys in .env):

    python -m tools.story_pipeline.run_pipeline --chapters 1 --model <gemini-model>

Outputs go to .local/story_pipeline_runs/<run id>/ (git-ignored). Use --resume <run dir>
to reuse stage outputs already written there (saves API calls after a failure).
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import os
import re
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.llm_infra.routing_policy import DEFAULT_POLICY, PROVIDERS, RoutingPolicy, load_policy  # noqa: E402
from tools.llm_infra.telemetry import usage_counts  # noqa: E402
from tools.story_memory import glossary_v0  # noqa: E402
from tools.story_memory.memory_v0 import StoryMemory, build_roster, recap_context, recap_event_refs  # noqa: E402
from tools.story_pipeline import brief_check as brief_checker  # noqa: E402
from tools.story_pipeline import evidence_pack as evidence_packs  # noqa: E402
from tools.story_pipeline import plan_review  # noqa: E402
from tools.story_pipeline import (PIPELINE_VERSION, checks, episode_brief, lexicon, review_page,  # noqa: E402
                                  review_summary, stages)
from tools.story_pipeline.facts import StoryFacts  # noqa: E402
from tools.story_pipeline.llm import QUOTA_PATTERN, CallLog, LLMClient, StageFailed, schema_errors  # noqa: E402
from tools.story_pipeline.profile import DEFAULT_PROFILE_PATH, NarrativeProfile, load_profile  # noqa: E402
from tools.story_pipeline.source import Chapter, StoryScope, layout_warnings, load_scope, parse_range  # noqa: E402
from tools.story_retrieval.brief_retrieval_v1 import build_brief_corpus, callback_candidates  # noqa: E402

DEFAULT_MANIFEST = REPO / "data/sample/otonari_no_tenshi/wn_jp/LIGHT_NOVEL_SOURCE_MANIFEST_SAMPLE_V0.yaml"
DEFAULT_OUT_ROOT = REPO / ".local" / "story_pipeline_runs"
DEFAULT_MEMORY_ROOT = REPO / ".local" / "story_memory"
STAGES = ("brief", "plan", "script", "critic", "revise")

GATES = {
    "GATE_FACTUAL_GROUNDING": {"FACTUAL_ERROR", "UNSUPPORTED_INVENTION", "CAUSALITY_ERROR",
                               "SOURCE_GROUNDING_FAILURE", "OTHER"},
    "GATE_EPISTEMIC_INTEGRITY": {"EPISTEMIC_ERROR"},
    "GATE_TEMPORAL_STATE_INTEGRITY": {"TEMPORAL_ERROR", "CHARACTER_STATE_ERROR", "RELATIONSHIP_ERROR"},
    "GATE_SPOILER_DISCIPLINE": {"PREMATURE_SPOILER"},
}
SEVERITY_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]


# --------------------------------------------------------------------------- io helpers


class CheckpointError(StageFailed):
    """A saved checkpoint is missing, unreadable, schema-invalid, semantically invalid,
    or cannot be invalidated safely (for example in a locked evaluation run)."""


def atomic_write_text(path: Path, text: str, *, fsync: bool = True) -> None:
    """Write UTF-8 text atomically via a same-directory temporary file and os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            if fsync:
                os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def write_json(path: Path, obj: Any) -> None:
    atomic_write_text(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def _canonical_sha256(obj: Any) -> str:
    payload = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _file_sha256(path: Path) -> Optional[str]:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    except OSError:
        return None


def read_checkpoint(
    path: Path,
    stage: str,
    *,
    schema_name: Optional[str] = None,
    schema: Optional[Dict[str, Any]] = None,
    semantic_check: Optional[Callable[[Any], List[str]]] = None,
) -> Any:
    """Read and validate a saved JSON checkpoint; fail closed on any corruption or contract violation."""
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise CheckpointError(stage, [f"Cannot read checkpoint {path.name}: {exc}"], 0) from exc
    resolved_schema = schema if schema is not None else (stages.load_schema(schema_name) if schema_name else None)
    errors: List[str] = []
    if resolved_schema is not None:
        errors = schema_errors(resolved_schema, obj)
    if not errors and semantic_check is not None:
        errors = semantic_check(obj)
    if errors:
        raise CheckpointError(stage, [f"Invalid checkpoint {path.name}: {errors[0]}"], 0)
    return obj


def cached(
    path: Path,
    resume: bool,
    produce: Callable[[], Any],
    *,
    stage: Optional[str] = None,
    schema_name: Optional[str] = None,
    schema: Optional[Dict[str, Any]] = None,
    semantic_check: Optional[Callable[[Any], List[str]]] = None,
    allow_reuse: bool = True,
) -> Any:
    if resume and allow_reuse and path.is_file():
        return read_checkpoint(path, stage or path.stem, schema_name=schema_name, schema=schema,
                               semantic_check=semantic_check)
    obj = produce()
    write_json(path, obj)
    return obj


def read_call_log(calls_path: Path) -> List[Dict[str, Any]]:
    """Read saved logical call entries from calls.jsonl; fail closed on corrupted lines."""
    if not calls_path.is_file():
        return []
    entries: List[Dict[str, Any]] = []
    try:
        lines = calls_path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"Cannot read saved call log {calls_path}: {exc}") from exc
    for lineno, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except ValueError as exc:
            raise ValueError(f"Cannot parse saved call log {calls_path} line {lineno}: {exc}") from exc
        if not isinstance(entry, dict):
            raise ValueError(f"Saved call log {calls_path} line {lineno} must be a JSON object")
        entries.append(entry)
    return entries


def _read_review_record(path: Path) -> Dict[str, Any]:
    """Read an owner review record (brief_review.json, plan_review.json, owner_review.json)."""
    if not path.is_file():
        return {"rounds": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise CheckpointError("review", [f"Cannot read review record {path.name}: {exc}"], 0) from exc
    if not isinstance(data, dict) or not isinstance(data.get("rounds"), list) or not all(
            isinstance(r, dict) for r in data["rounds"]):
        raise CheckpointError("review", [f"Invalid review record {path.name}: expected object with rounds list"], 0)
    return data


def _supersede_review_record(path: Path, reason: str) -> bool:
    """Preserve review history when an upstream edit invalidates downstream artifacts."""
    if not path.is_file():
        return False
    data = _read_review_record(path)
    active = data.get("rounds") or []
    if not active:
        return False
    superseded = list(data.get("superseded_rounds") or [])
    superseded.append({
        "superseded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "reason": reason,
        "rounds": active,
    })
    write_json(path, {**data, "rounds": [], "superseded_rounds": superseded})
    return True


def _remove_stale_artifacts(paths: Sequence[Path]) -> List[str]:
    removed: List[str] = []
    for path in paths:
        if path.is_file():
            path.unlink()
            removed.append(path.name)
    return sorted(removed)


def _versioned_artifacts(out_dir: Path, from_version: int = 1, *, include_script_from: Optional[int] = None) -> List[Path]:
    """Generated versioned checkpoints from `from_version` upward (never review forms or history)."""
    script_from = from_version if include_script_from is None else include_script_from
    found: List[Path] = []
    patterns = (
        (r"script_v(\d+)\.(?:json|md)", script_from),
        (r"critic_v(\d+)\.json", from_version),
        (r"source_check_v(\d+)(?:_c\d+)?(?:_s\d+)?\.json", from_version),
        (r"strength_audit_v(\d+)\.json", from_version),
    )
    if not out_dir.is_dir():
        return found
    for item in out_dir.iterdir():
        if not item.is_file():
            continue
        for pattern, minimum in patterns:
            match = re.fullmatch(pattern, item.name)
            if match and int(match.group(1)) >= minimum:
                found.append(item)
                break
    return sorted(found)


def _check_locked_resume_integrity(
    out_dir: Path,
    scope: StoryScope,
    background: Sequence[Chapter],
    profile: NarrativeProfile,
    saved_deps: Dict[str, Any],
    *,
    memory: Optional[StoryMemory] = None,
    callbacks: bool = True,
) -> None:
    """Read-only preflight for locked evaluation runs: validate every existing checkpoint,
    review record, recap, glossary and dependency binding BEFORE writing any file on disk."""
    all_chapters = sorted([*background, *scope.chapters], key=lambda c: c.order)
    brief_paths = {c.order: out_dir / "briefs" / f"chapter_{c.order:03d}.json" for c in all_chapters}
    missing_briefs = [order for order, path in brief_paths.items() if not path.is_file()]
    plan_path = out_dir / "plan.json"
    has_plan = plan_path.is_file()
    script_versions = sorted(int(m.group(1)) for p in out_dir.glob("script_v*.json")
                             if (m := re.fullmatch(r"script_v(\d+)\.json", p.name))) if out_dir.is_dir() else []
    critic_versions = sorted(int(m.group(1)) for p in out_dir.glob("critic_v*.json")
                             if (m := re.fullmatch(r"critic_v(\d+)\.json", p.name))) if out_dir.is_dir() else []
    sc_paths = sorted(p for p in out_dir.glob("source_check_v*.json")
                      if re.fullmatch(r"source_check_v(\d+)(?:_c\d+)?(?:_s\d+)?\.json", p.name)) if out_dir.is_dir() else []
    sc_versions = sorted({int(re.fullmatch(r"source_check_v(\d+).*", p.name).group(1)) for p in sc_paths})  # type: ignore[union-attr]
    has_final = (out_dir / "script_final.md").is_file() or (out_dir / "report.json").is_file()

    if (has_plan or script_versions or critic_versions or sc_versions or has_final) and missing_briefs:
        raise CheckpointError("brief", [f"Locked run missing upstream chapter brief checkpoint(s): {missing_briefs}"], 0)
    if (script_versions or critic_versions or sc_versions or has_final) and not has_plan:
        raise CheckpointError("plan", ["Locked run missing upstream checkpoint plan.json"], 0)
    if (critic_versions or sc_versions or has_final) and not script_versions:
        raise CheckpointError("script", ["Locked run missing upstream checkpoint script_v1.json"], 0)
    for ver in critic_versions:
        if ver not in script_versions:
            raise CheckpointError("script", [f"Locked run missing upstream checkpoint script_v{ver}.json"], 0)
    for ver in sc_versions:
        if ver not in script_versions or ver not in critic_versions:
            raise CheckpointError("source_check", [f"Locked run missing upstream checkpoint(s) for source_check v{ver}"], 0)
    if script_versions and script_versions != list(range(1, max(script_versions) + 1)):
        raise CheckpointError("script", [f"Locked run has gap in script versions: {script_versions}"], 0)

    # Validate all review records read-only before any mutation.
    brief_review_data = _read_review_record(out_dir / BRIEF_REVIEW_FILE)
    plan_review_data = _read_review_record(out_dir / PLAN_REVIEW_FILE)
    _read_review_record(out_dir / OWNER_REVIEW_FILE)

    # Validate glossary read-only if present.
    if memory is not None:
        glossary_file = memory.directory.parent / "glossary.yaml"
        if glossary_file.is_file():
            try:
                glossary_v0.load(glossary_file)
            except Exception as exc:  # noqa: BLE001 - YAML/OS/schema errors must fail closed as CheckpointError
                raise CheckpointError("glossary", [f"Locked run has invalid glossary.yaml: {exc}"], 0) from exc

    # Validate every existing brief checkpoint.
    brief_schema = stages.load_schema("story_brief_v0")
    loaded_briefs: List[Dict[str, Any]] = []
    for chapter in all_chapters:
        bpath = brief_paths[chapter.order]
        if bpath.is_file():
            loaded_briefs.append(read_checkpoint(
                bpath, "brief", schema=brief_schema,
                semantic_check=lambda b, c=chapter: stages.brief_semantic_errors(
                    b, c, scope.source_language, profile.brief_language),
            ))

    # Validate every existing brief_check checkpoint.
    bc_dir = out_dir / "brief_check"
    if bc_dir.is_dir():
        for chapter in scope.chapters:
            bc_path = bc_dir / f"chapter_{chapter.order:03d}.json"
            if bc_path.is_file():
                read_checkpoint(bc_path, "brief_check", schema_name="brief_check_v0")

    if missing_briefs:
        return

    episode_briefs = [b for b in loaded_briefs if b["chapter_order"] >= scope.first]
    recap = recap_context(loaded_briefs, scope.first) if background else None
    if recap is not None and callbacks:
        try:
            found = callback_events(loaded_briefs, episode_briefs, background, scope, profile, recap)
        except ValueError:
            found = []
        if found:
            recap["callbacks"] = found

    recap_path = out_dir / "memory_recap.json"
    if recap_path.is_file():
        saved_recap = read_checkpoint(recap_path, "brief")
        if recap is not None and saved_recap != recap:
            raise CheckpointError("brief", ["Locked run memory_recap.json differs from chapter brief checkpoints"], 0)

    # Refuse unapplied brief review edits when plan.json already exists.
    brief_form = out_dir / BRIEF_FORM
    if has_plan and brief_form.is_file():
        try:
            if episode_brief.parse_brief_review(brief_form.read_text(encoding="utf-8")):
                raise CheckpointError("brief", ["Locked run cannot apply brief review edits after plan.json exists"], 0)
        except OSError as exc:
            raise CheckpointError("brief", [f"Cannot read {BRIEF_FORM}: {exc}"], 0) from exc

    reviewed_briefs = episode_briefs
    for review in brief_review_data["rounds"]:
        reviewed_briefs, _ = episode_brief.apply_brief_review(reviewed_briefs, review["edits"])
    briefs_digest = _canonical_sha256({"briefs": reviewed_briefs, "recap": recap})
    profile_digest = _canonical_sha256(profile.to_dict())

    if not has_plan:
        return

    saved_plan_dep = saved_deps.get("plan") or {}
    if ((saved_plan_dep.get("briefs_sha256") and saved_plan_dep["briefs_sha256"] != briefs_digest)
            or (saved_plan_dep.get("profile_sha256") and saved_plan_dep["profile_sha256"] != profile_digest)):
        raise CheckpointError("plan", ["Locked run cannot invalidate plan.json after brief or profile changed"], 0)

    plan_schema = stages.load_schema("narrative_plan_v0")
    plan = read_checkpoint(
        plan_path, "plan", schema=plan_schema,
        semantic_check=lambda p: stages.plan_semantic_errors(p, reviewed_briefs, profile, recap),
    )
    events = plan_review.event_texts(reviewed_briefs, recap)
    reviewed_plan = plan
    for review in plan_review_data["rounds"]:
        reviewed_plan, _ = plan_review.apply_plan_review(reviewed_plan, review["edits"], events)

    plan_form = out_dir / PLAN_FORM
    if script_versions and plan_form.is_file():
        try:
            if plan_review.plan_review_edits(reviewed_plan, plan_review.parse_plan_review(
                    plan_form.read_text(encoding="utf-8"))):
                raise CheckpointError("plan", ["Locked run cannot apply plan review edits after script_v1.json exists"], 0)
        except OSError as exc:
            raise CheckpointError("plan", [f"Cannot read {PLAN_FORM}: {exc}"], 0) from exc

    plan_digest = _canonical_sha256(reviewed_plan)
    script_schema = stages.load_schema("script_v0")
    critic_schema = stages.load_schema("critic_v0")
    sc_schema = stages.load_schema("source_check_v0")
    scripts_by_ver: Dict[int, Dict[str, Any]] = {}
    for ver in script_versions:
        if ver == 1:
            saved_s1 = saved_deps.get("script_v1") or {}
            if ((saved_s1.get("plan_sha256") and saved_s1["plan_sha256"] != plan_digest)
                    or (saved_s1.get("briefs_sha256") and saved_s1["briefs_sha256"] != briefs_digest)
                    or (saved_s1.get("profile_sha256") and saved_s1["profile_sha256"] != profile_digest)):
                raise CheckpointError("script", ["Locked run cannot invalidate script_v1.json after plan changed"], 0)
        scripts_by_ver[ver] = read_checkpoint(
            out_dir / f"script_v{ver}.json", "script", schema=script_schema,
            semantic_check=lambda s: stages.script_structure_errors(s, reviewed_plan),
        )
    for ver in critic_versions:
        units = checks.split_units(checks.script_text(scripts_by_ver[ver]))
        s_digest = _canonical_sha256(scripts_by_ver[ver])
        saved_c = saved_deps.get(f"critic_v{ver}") or {}
        if ((saved_c.get("script_sha256") and saved_c["script_sha256"] != s_digest)
                or (saved_c.get("briefs_sha256") and saved_c["briefs_sha256"] != briefs_digest)):
            raise CheckpointError("critic", [f"Locked run cannot invalidate critic_v{ver}.json after script changed"], 0)
        read_checkpoint(
            out_dir / f"critic_v{ver}.json", "critic", schema=critic_schema,
            semantic_check=lambda c, u=units: stages.critic_semantic_errors(c, u),
        )
    for sc_path in sc_paths:
        read_checkpoint(sc_path, "source_check", schema=sc_schema)


def read_run_manifest(out_dir: Path) -> Optional[Dict[str, Any]]:
    path = out_dir / "run_manifest.json"
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise ValueError(f"Cannot read saved run manifest {path}") from exc
    if not isinstance(manifest, dict):
        raise ValueError(f"Saved run manifest must be a JSON object: {path}")
    return manifest


def read_source_check_checkpoint(path: Path, scope: StoryScope, units: List[Dict[str, str]],
                                 flags: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Reuse a saved answer only if it passes the same checks as a new answer."""
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise StageFailed("source_check", [f"Cannot read checkpoint {path.name}: {exc}"], 0) from exc
    if result is None and len(stages.source_check_text(scope.chapters)) > stages.SOURCE_CHECK_MAX_CHARS:
        return None  # Older runs cached a null when the source was too long.
    passage_ids = {p.passage_id for chapter in scope.chapters for p in chapter.passages}
    errors = (schema_errors(stages.load_schema("source_check_v0"), result)
              or stages.source_check_errors(result, units, passage_ids, flags))
    if errors:
        raise StageFailed("source_check", [f"Invalid checkpoint {path.name}: {errors[0]}"], 0)
    return result


def _source_identity(scope: StoryScope, background: Sequence[Chapter]) -> Dict[str, Any]:
    return {"language": scope.source_language,
            "documents": [{"chapter": chapter.order, "document_id": chapter.document_id, "version": chapter.version}
                          for chapter in (*background, *scope.chapters)]}


def check_resume_source(saved: Dict[str, Any], scope: StoryScope, background: Sequence[Chapter]) -> None:
    # Older run manifests recorded the scope but did not record source versions.
    saved_scope = saved.get("scope") or {}
    current_scope = {"story_id": scope.story_id, "chapters": [chapter.order for chapter in scope.chapters],
                     "document_ids": [chapter.document_id for chapter in scope.chapters]}
    current_metadata = {"background_chapters": [chapter.order for chapter in background],
                        "source_identity": _source_identity(scope, background)}
    changed = (
        any(key in saved_scope and saved_scope[key] != value for key, value in current_scope.items())
        or any(key in saved and saved[key] != value for key, value in current_metadata.items())
    )
    if changed:
        raise ValueError("Cannot resume: source changed. Use a new output directory for the changed source.")


def script_markdown(script: Dict[str, Any], label: str) -> str:
    return f"<!-- {label} | title idea: {script['title_idea']} -->\n\n{checks.script_text(script)}\n"


# --------------------------------------------------------------------------- report


SUPPORTED_TYPES = {"SUPPORTED_FACT", "SUPPORTED_INFERENCE", "ATTRIBUTED_REPORT"}


def coverage_gate(critic: Optional[Dict[str, Any]], briefs: Optional[Sequence[Dict[str, Any]]]) -> Dict[str, Any]:
    """CORE brief events that no supported script claim cites (critic brief_refs)."""
    if critic is None or not briefs:
        return {"status": "PLAN_ONLY",
                "note": "Every CORE brief event is assigned to a plan beat (checked). Script-level "
                        "coverage needs a critic run."}
    core = [ref for ref, event in stages.event_index(briefs).items() if event["importance"] == "CORE"]
    cited = {ref for unit in critic["units"] for claim in unit["claims"]
             if claim["claim_type"] in SUPPORTED_TYPES for ref in claim["brief_refs"]}
    missing = [ref for ref in core if ref not in cited]
    return {"status": "FLAG" if missing else "PASS", "core_events": len(core), "not_cited": missing,
            "note": "Based on the brief items the critic cites for supported claims; a missing "
                    "event may still be narrated without being cited."}


def gate_report(critic: Optional[Dict[str, Any]], check: Dict[str, Any],
                briefs: Optional[Sequence[Dict[str, Any]]] = None,
                audit: Sequence[Dict[str, Any]] = ()) -> Dict[str, Any]:
    findings: List[Dict[str, Any]] = []
    undetermined: List[Dict[str, Any]] = []
    claim_counts: Dict[str, int] = {}
    if critic is not None:
        for unit in critic["units"]:
            for claim in unit["claims"]:
                claim_counts[claim["claim_type"]] = claim_counts.get(claim["claim_type"], 0) + 1
                if claim["claim_type"] == "UNDETERMINED":
                    undetermined.append({"unit_id": unit["unit_id"], **claim})
                elif claim["claim_type"] in stages.PROBLEM_TYPES:
                    findings.append({"unit_id": unit["unit_id"], **claim})
    findings += list(audit)  # deterministic strength audit (stages.strength_audit)

    gates: Dict[str, Dict[str, Any]] = {}
    for gate, categories in GATES.items():
        hits = [f for f in findings if (f["failure_category"] or "OTHER") in categories]
        if critic is None:
            status = "NOT_CHECKED"
        elif any(f["severity"] in ("CRITICAL", "HIGH") for f in hits):
            status = "FAIL"
        elif hits:
            status = "FLAG"
        else:
            status = "PASS"
        gates[gate] = {"status": status,
                       "findings": {s: sum(1 for f in hits if f["severity"] == s) for s in SEVERITY_ORDER}}
    gates["GATE_OUTPUT_INTEGRITY"] = {
        "status": "PASS" if check["language_ok"] and check["clean_ok"] else "FAIL",
        "foreign_script_count": check["foreign_script_count"], "artifacts": check["artifacts"]}
    gates["GATE_REQUEST_COMPLIANCE"] = {
        "status": "PASS" if check["length_ok"] else "FLAG",
        "word_count": check["word_count"], "length_target": check["length_target"]}
    gates["GATE_NECESSARY_COVERAGE"] = coverage_gate(critic, briefs)
    return {"gates": gates, "claim_counts": claim_counts,
            "findings": sorted(findings, key=lambda f: SEVERITY_ORDER.index(f["severity"])),
            "undetermined": undetermined}


STATUS_VI = {"PASS": "ĐẠT", "FLAG": "CẦN XEM", "FAIL": "KHÔNG ĐẠT", "NEEDS_REVIEW": "Cần duyệt",
             "NOT_CHECKED": "CHƯA KIỂM TRA", "PLAN_ONLY": "CHỈ KIỂM Ở PLAN"}


def _language_line(coverage: Optional[Dict[str, Any]]) -> str:
    if not coverage or not coverage["missing_lexicons"]:
        return "- Kiểm tra theo ngôn ngữ: đầy đủ (mức độ, rào đón trong brief)"
    return (f"- Kiểm tra theo ngôn ngữ: **THIẾU** từ điển cho {coverage['missing_lexicons']} — "
            f"kiểm tra mức độ: {'có' if coverage['strength_audit'] else 'KHÔNG chạy'}, "
            f"rào đón trong brief: {'có' if coverage['brief_hedge_check'] else 'KHÔNG chạy'} "
            f"(thêm tools/story_pipeline/lexicons/<mã>.yaml)")


def report_markdown(manifest: Dict[str, Any], report: Dict[str, Any]) -> str:
    status = manifest["status"]
    lines = [
        f"# Báo cáo chạy pipeline — {manifest['run_id']}",
        "",
        f"- Phạm vi: {manifest['scope']['label']} (story `{manifest['scope']['story_id']}`)",
        f"- Mô hình: `{manifest['client']}`",
        f"- Profile: `{manifest['profile']['profile_id']}`, "
        f"{manifest['profile']['min_words']}–{manifest['profile']['max_words']} từ",
        f"- Số lần gọi mô hình: {manifest['model_calls']} — thời gian: {manifest['seconds']} giây",
        _usage_line(manifest.get("usage")),
        f"- Trạng thái: **{STATUS_VI.get(status, status)}**",
        *[f"- Lý do: {reason}" for reason in report.get("review_reasons", [])],
        _language_line(manifest.get("language_checks")),
        *[f"- **Cảnh báo nguồn:** {warning}" for warning in manifest.get("source_warnings", [])],
        "",
        "> Đây là kiểm tra tự động sơ bộ, không phải verdict chính thức theo "
        "`SCRIPT_QUALITY_CONTRACT/v0`. Critic là một mô hình và có thể bỏ sót lỗi.",
        "",
        "## Các gate",
        "",
        "| Gate | Trạng thái | Chi tiết |",
        "|---|---|---|",
    ]
    for gate, info in report["gates"].items():
        detail = {k: v for k, v in info.items() if k != "status"}
        lines.append(f"| {gate} | {STATUS_VI.get(info['status'], info['status'])} | "
                     f"`{json.dumps(detail, ensure_ascii=False)}` |")
    lines += ["", "## Phân loại claim (bản cuối)", ""]
    for claim_type, count in sorted(report["claim_counts"].items()):
        lines.append(f"- {claim_type}: {count}")
    lines += ["", "## Lỗi còn lại trong bản cuối", ""]
    if not report["findings"]:
        lines.append("Không có.")
    for f in report["findings"]:
        lines.append(f"- **{f['severity']}** {f['claim_type']} / {f['failure_category']} ({f['unit_id']}): "
                     f"{f['claim']}\n  - Lý do: {f['explanation']}\n  - Gợi ý: {f['suggested_fix']}")
    if report.get("source_hedge_review"):
        lines += ["", "## Cần người xem: brief có thể đã bỏ mất rào đón của nguồn", "",
                  "Đoạn nguồn được trích có từ rào đón (lời đồn, vẻ bề ngoài, phỏng đoán, ẩn dụ) "
                  "nhưng mục brief viết như sự thật. Khoảng một nửa là đúng; phần còn lại là rào đón "
                  "nói về chuyện khác trong cùng đoạn. Không tự động sửa.", ""]
        for item in report["source_hedge_review"]:
            marks = ", ".join(f"{phrase} ({pid})" for _, phrase, pid in item["source_hedges"])
            lines.append(f"- {item['ref']}: {item['text'][:160]} — nguồn: {marks}")
    if report.get("source_strength_review"):
        lines += ["", "## Cần người xem: brief có thể mạnh hơn nguồn", "",
                  "Mục brief có từ tăng mức độ (luôn luôn, chắc chắn, mọi người, nổi tiếng...) mà các passage "
                  "được trích không có. Khoảng 4/10 là đúng; phần còn lại là cách nói nguồn có nhưng bộ từ vựng "
                  "chưa biết. Lỗi ở brief thì critic không thấy, vì critic so kịch bản với brief. Không tự động sửa.", ""]
        for item in report["source_strength_review"]:
            lines.append(f"- {item['ref']}: {item['text'][:160]} — từ: {', '.join(item['phrases'])} "
                         f"(nguồn: {', '.join(item['evidence'])})")
    if report.get("owner_review"):
        status_vi = {"applied": "đã sửa", "applied_but_flagged": "đã sửa, nhưng đoạn này vẫn bị báo lỗi (xem dưới)",
                     "still_present": "CÂU VẪN CÒN", "not_found": "KHÔNG TÌM THẤY câu này"}
        lines += ["", "## Góp ý của người duyệt", "",
                  "Các lỗi trong phiếu chấm được sửa bằng một vòng patch, rồi các đoạn đã đổi được kiểm lại.", ""]
        for item in report["owner_review"]:
            lines.append(f"- [{status_vi[item['status']]}] ({item['unit_id'] or '?'}) \"{item['quote']}\" → "
                         f"{item['why'] or ''}")
    if report.get("brief_gaps"):
        lines += ["", "## Brief bỏ sót (critic báo nhầm, nguồn xác nhận)", "",
                  "Critic so kịch bản với brief nên báo các chi tiết này là bịa; bước đối chiếu nguồn tìm thấy "
                  "chúng trong nguyên văn (mọi lần đối chiếu đều đồng ý), nên chúng không bị sửa và không tính "
                  "vào gate. Nên xem lại passage được dẫn.", ""]
        for gap in report["brief_gaps"]:
            lines.append(f"- ({gap['unit_id']}) {gap['claim']} — nguồn: {', '.join(gap['passage_ids'])}: "
                         f"{gap['source_explanation']}")
    if report["undetermined"]:
        lines += ["", "## Cần người xem (UNDETERMINED)", ""]
        for f in report["undetermined"]:
            lines.append(f"- ({f['unit_id']}) {f['claim']} — {f['explanation']}")
    lines += ["", "## Lịch sử phiên bản", ""]
    for entry in manifest["versions"]:
        lines.append(f"- v{entry['version']}: {entry['word_count']} từ, "
                     f"{entry['problem_claims']} claim có vấn đề (CRITICAL/HIGH: {entry['high_or_worse']})")
    lines += ["", "Kịch bản cuối: `script_final.md`.", ""]
    return "\n".join(lines)


REVIEW_QUESTIONS = [
    ("factual", "Đúng sự thật: kịch bản có nói điều gì sai hoặc không có trong truyện không? (ghi rõ câu)"),
    ("coverage", "Đủ ý: có thiếu sự kiện quan trọng nào khiến người xem hiểu sai không?"),
    ("spoiler", "Spoiler: có lộ thông tin của chương sau phạm vi không?"),
    ("hook", "Mở đầu có khiến bạn muốn nghe tiếp không?"),
    ("flow", "Mạch kể và nhịp độ có hợp lý không?"),
    ("voice", "Đọc thành tiếng có tự nhiên, đúng giọng kênh không?"),
    ("usable", "Có dùng được làm kịch bản không? Cần sửa bao nhiêu phút?"),
]


USAGE_FIELDS = {"prompt": "prompt_token_count", "output": "candidates_token_count",
                "thoughts": "thoughts_token_count", "cached": "cached_content_token_count",
                "total": "total_token_count"}
USAGE_COUNTER_KEYS = ("calls", "prompt", "output", "thoughts", "cached", "total", "retries", "provider_attempts")


def _glossary_findings(units: Sequence[Dict[str, str]], glossary: Optional[Dict[str, Any]],
                       roster: Dict[str, Any], target_language: str) -> List[Dict[str, Any]]:
    """Name spellings and pronouns that differ from the story's glossary."""
    if not glossary:
        return []
    lex = lexicon.load(target_language)
    pronouns = lex.third_person_pronouns if lex else ()
    exceptions = lex.pronoun_exceptions if lex else ()
    return glossary_v0.check(units, glossary, roster) + glossary_v0.pronoun_check(units, glossary, pronouns, exceptions)


def _nonneg_int(value: Any) -> int:
    return value if type(value) is int and value >= 0 else 0


def _provider_attempts(entry: Dict[str, Any]) -> int:
    """Physical provider attempts represented by one logged logical response."""
    if "physical_attempts" in entry and type(entry["physical_attempts"]) is int and entry["physical_attempts"] >= 0:
        return entry["physical_attempts"]
    transport = _nonneg_int(entry.get("transport_attempts"))
    attempt_failures = entry.get("attempt_failures")
    fallback_from = entry.get("fallback_from")
    fallback_attempts = (
        sum((_nonneg_int(item.get("attempts")) or 1) for item in fallback_from if isinstance(item, dict))
        if isinstance(fallback_from, list) and fallback_from else 0
    )
    if transport >= 1:
        return transport + fallback_attempts
    if isinstance(attempt_failures, list) and attempt_failures:
        return 1 + len(attempt_failures)
    return 1 + fallback_attempts


def _cached_tokens(usage: Dict[str, Any], provider: Optional[str]) -> int:
    if provider in {"groq", "openrouter", "cloudflare"}:
        details = usage.get("prompt_tokens_details")
        if isinstance(details, dict) and "cached_tokens" in details:
            return _nonneg_int(details.get("cached_tokens"))
        return _nonneg_int(usage.get("cached_tokens"))
    return _nonneg_int(usage.get("cached_content_token_count"))


def _empty_usage_row() -> Dict[str, int]:
    return {key: 0 for key in USAGE_COUNTER_KEYS}


def usage_summary(entries: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Calls, retries, provider attempts and tokens per stage from logged responses."""
    stages_: Dict[str, Dict[str, int]] = {}
    for entry in entries:
        row = stages_.setdefault(entry.get("stage", "?"), _empty_usage_row())
        row["calls"] += 1
        attempt = entry.get("attempt")
        if type(attempt) is int and attempt > 1:
            row["retries"] += 1
        row["provider_attempts"] += _provider_attempts(entry)
        usage = entry.get("usage") or {}
        if not isinstance(usage, dict):
            usage = {}
        provider = entry.get("provider")
        if provider in {"groq", "openrouter", "cloudflare"}:
            counts = usage_counts({"usage_metadata": usage})
            prompt_tokens = counts["input_tokens"] or 0
            output_tokens = counts["output_tokens"] or 0
            thought_tokens = counts["reasoning_tokens"] or 0
            cached_tokens = _cached_tokens(usage, provider)
            row["prompt"] += prompt_tokens
            row["output"] += output_tokens
            row["thoughts"] += thought_tokens
            row["cached"] += cached_tokens
            if type(tokens := usage.get("total_tokens")) is int and tokens >= 0:
                row["total"] += tokens
            elif prompt_tokens or output_tokens:
                row["total"] += prompt_tokens + output_tokens
        else:
            for key, field in USAGE_FIELDS.items():
                row[key] += _nonneg_int(usage.get(field))
    total = {key: sum(r[key] for r in stages_.values()) for key in USAGE_COUNTER_KEYS}
    return {"by_stage": stages_, "total": total}


def _merge_usage(previous: Optional[Dict[str, Any]], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Fallback cumulative merge when resuming a legacy run that has a manifest but no calls.jsonl."""
    if not isinstance(previous, dict):
        return delta
    merged_stages: Dict[str, Dict[str, int]] = {}
    for source in (previous.get("by_stage") or {}, delta.get("by_stage") or {}):
        if not isinstance(source, dict):
            continue
        for stage_name, row in source.items():
            if not isinstance(row, dict):
                continue
            target = merged_stages.setdefault(stage_name, _empty_usage_row())
            for key in USAGE_COUNTER_KEYS:
                if key == "provider_attempts" and key not in row:
                    target[key] += _nonneg_int(row.get("calls"))
                else:
                    target[key] += _nonneg_int(row.get(key))
    if not merged_stages and isinstance(previous.get("total"), dict):
        prev_total = previous["total"]
        delta_total = delta.get("total") or {}
        total = {key: _nonneg_int(prev_total.get(key if key in prev_total else ("calls" if key == "provider_attempts" else key)))
                 + _nonneg_int(delta_total.get(key)) for key in USAGE_COUNTER_KEYS}
        return {"by_stage": {}, "total": total}
    total = {key: sum(r[key] for r in merged_stages.values()) for key in USAGE_COUNTER_KEYS}
    return {"by_stage": merged_stages, "total": total}


def _normalize_usage(usage: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    return _merge_usage(usage, usage_summary(()))


def _usage_has_nonzero(usage: Optional[Dict[str, Any]]) -> bool:
    return any(v > 0 for v in _normalize_usage(usage)["total"].values())


def _accounting_snapshot(
    all_entries: Sequence[Dict[str, Any]],
    legacy_baseline: Optional[Dict[str, Any]],
    *,
    incomplete_reason: Optional[str] = None,
    unlogged_checkpoints: Sequence[str] = (),
) -> Tuple[int, Dict[str, Any], Dict[str, Any]]:
    """Combine verified call log entries with any preserved legacy aggregate baseline without
    fabricating call records or losing historical totals across repeated resumes."""
    verified_calls = len(all_entries)
    verified_usage = usage_summary(all_entries)
    if legacy_baseline is not None:
        base_calls = _nonneg_int(legacy_baseline.get("model_calls"))
        cumulative_calls = base_calls + verified_calls
        cumulative_usage = _merge_usage(legacy_baseline.get("usage"), verified_usage)
        accounting: Dict[str, Any] = {
            "mode": "legacy_baseline_plus_call_log",
            "complete": incomplete_reason is None,
            "verified_calls": verified_calls,
            "legacy_baseline_calls": base_calls,
            "verified_usage": verified_usage,
        }
    else:
        cumulative_calls = verified_calls
        cumulative_usage = verified_usage
        accounting = {
            "mode": "call_log",
            "complete": incomplete_reason is None,
            "verified_calls": verified_calls,
            "legacy_baseline_calls": 0,
        }
    if incomplete_reason is not None:
        accounting["incomplete_reason"] = incomplete_reason
        accounting["unlogged_checkpoints"] = list(unlogged_checkpoints)
    return cumulative_calls, cumulative_usage, accounting


def _detect_unlogged_checkpoints(
    out_dir: Path,
    scope: StoryScope,
    background: Sequence[Chapter],
    saved: Dict[str, Any],
    prior_entries: Sequence[Dict[str, Any]],
) -> List[str]:
    """After an unclean exit (saved status == RUNNING), verify whether existing generated
    checkpoints have corresponding logged calls in calls.jsonl."""
    if not out_dir.is_dir():
        return []
    counts: Dict[str, int] = {}
    for entry in prior_entries:
        if entry.get("valid") is not False:
            stage = str(entry.get("stage") or "")
            counts[stage] = counts.get(stage, 0) + 1
    brief_sources = saved.get("brief_sources") if isinstance(saved.get("brief_sources"), dict) else {}
    unlogged: List[str] = []
    all_chapters = sorted([*background, *scope.chapters], key=lambda c: c.order)
    model_briefs = [
        f"briefs/chapter_{c.order:03d}.json"
        for c in all_chapters
        if (out_dir / "briefs" / f"chapter_{c.order:03d}.json").is_file()
        and brief_sources.get(str(c.order)) != "memory"
    ]
    if len(model_briefs) > counts.get("brief", 0):
        unlogged.extend(model_briefs[counts.get("brief", 0):])
    if (out_dir / "plan.json").is_file() and counts.get("plan", 0) < 1:
        unlogged.append("plan.json")
    if (out_dir / "script_v1.json").is_file() and counts.get("script", 0) < 1:
        unlogged.append("script_v1.json")
    critic_files = sorted(p.name for p in out_dir.glob("critic_v*.json")
                          if re.fullmatch(r"critic_v(\d+)\.json", p.name))
    if len(critic_files) > counts.get("critic", 0):
        unlogged.extend(critic_files[counts.get("critic", 0):])
    revised_files = sorted(p.name for p in out_dir.glob("script_v*.json")
                           if (m := re.fullmatch(r"script_v(\d+)\.json", p.name)) and int(m.group(1)) >= 2)
    revise_calls = counts.get("revise", 0) + counts.get("patch", 0)
    if len(revised_files) > revise_calls:
        unlogged.extend(revised_files[revise_calls:])
    return unlogged


def _usage_line(usage: Optional[Dict[str, Any]]) -> str:
    if not usage or not usage["total"]["calls"]:
        return "- Token: không có số liệu"
    total = usage["total"]
    extras = []
    if total.get("cached"):
        extras.append(f"{total['cached']:,} cache")
    if total.get("retries"):
        extras.append(f"{total['retries']} retry")
    if total.get("provider_attempts", total["calls"]) != total["calls"]:
        extras.append(f"{total['provider_attempts']} lượt gọi provider")
    extra_text = f", {', '.join(extras)}" if extras else ""
    if usage.get("by_stage"):
        biggest = max(usage["by_stage"].items(), key=lambda item: item[1]["total"])
        top = f" — tốn nhất: {biggest[0]} ({biggest[1]['total']:,})"
    else:
        top = ""
    return (f"- Token: {total['total']:,} tổng ({total['prompt']:,} vào, {total['output']:,} ra, "
            f"{total['thoughts']:,} suy nghĩ{extra_text}){top}")


def review_form(manifest: Dict[str, Any]) -> str:
    """A short human review sheet for the project owner, saved next to the script."""
    lines = [f"# Phiếu chấm kịch bản — {manifest['run_id']}", "",
             f"Phạm vi: {manifest['scope']['label']} — mô hình: `{manifest['client']}`", "",
             "Chấm mỗi mục 1–5 (5 = tốt nhất) và ghi chú ngắn. Đọc `script_final.md` trước, "
             "đối chiếu `report.md` nếu cần.", "",
             "| Mục | Câu hỏi | Điểm (1–5) | Ghi chú |", "|---|---|---|---|"]
    lines += [f"| {key} | {question} |  |  |" for key, question in REVIEW_QUESTIONS]
    lines += ["", "Lỗi cụ thể (trích câu trong kịch bản → vì sao sai):", "", "- ", "",
              "Kết luận: ☐ Dùng được ngay ☐ Sửa nhẹ ☐ Sửa nhiều ☐ Không dùng được", ""]
    return "\n".join(lines)


# --------------------------------------------------------------------------- owner review

OWNER_REVIEW_FILE = "owner_review.json"


def _form_path(out_dir: Path, form: Path | str) -> Path:
    form = Path(form)
    return form if form.is_absolute() or form.is_file() else out_dir / form


def pending_owner_errors(out_dir: Path, form: Path | str = "review_form.md") -> List[Dict[str, Optional[str]]]:
    """Quoted errors in the run's filled review form that no correction round has applied."""
    path = _form_path(out_dir, form)
    if not path.is_file():
        return []
    errors = [e for e in review_summary.parse_errors(path.read_text(encoding="utf-8")) if e["quote"]]
    done = _owner_rounds(out_dir)
    return [] if any(r["errors"] == errors for r in done) else errors


def _owner_rounds(out_dir: Path) -> List[Dict[str, Any]]:
    return _read_review_record(out_dir / OWNER_REVIEW_FILE)["rounds"]


def _last_version(out_dir: Path) -> int:
    versions = [int(m.group(1)) for p in out_dir.glob("script_v*.json")
                if (m := re.fullmatch(r"script_v(\d+)\.json", p.name))]
    return max(versions, default=0)


def plan_owner_rounds(out_dir: Path, form: Optional[Path | str]) -> List[Dict[str, Any]]:
    """Correction rounds from the owner's review, recorded in owner_review.json so a later
    resume replays them from the saved scripts. A new round starts after the last saved
    version when the form holds quoted errors that no earlier round applied."""
    record_path = out_dir / OWNER_REVIEW_FILE
    data = _read_review_record(record_path)
    rounds = list(data["rounds"])
    if form is not None:
        errors = pending_owner_errors(out_dir, form)
        last = _last_version(out_dir)
        if errors and last:
            rounds.append({"after_version": last, "form": str(_form_path(out_dir, form)), "errors": errors})
            write_json(record_path, {**data, "rounds": rounds})
    return rounds


def write_review_form(out_dir: Path, text: str) -> None:
    """Write a fresh review form, keeping a filled one as review_form_reviewed_N.md: a resumed
    or corrected run must never erase the owner's scores."""
    path = out_dir / "review_form.md"
    if path.is_file():
        old = path.read_text(encoding="utf-8")
        parsed = review_summary.parse_form(old)
        if old != text and (parsed["reviewer"] or any(e["quote"] for e in review_summary.parse_errors(old))):
            index = 1
            while (out_dir / f"review_form_reviewed_{index}.md").exists():
                index += 1
            os.replace(path, out_dir / f"review_form_reviewed_{index}.md")
    atomic_write_text(path, text, fsync=False)


# --------------------------------------------------------------------------- callbacks (M6 Phase 2)

def callback_events(all_briefs: Sequence[Dict[str, Any]], briefs: Sequence[Dict[str, Any]],
                    background: Sequence[Chapter], scope: StoryScope, profile: NarrativeProfile,
                    recap: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Earlier events the episode's events recall: one brief-retrieval query per episode event,
    over the background chapters only (cutoff = the chapter before the episode), leaving out
    events the recap already carries. Raises ValueError when the corpus cannot be built."""
    corpus = build_brief_corpus(scope.story_id, [b for b in all_briefs if b["chapter_order"] < scope.first],
                                [p for c in background for p in c.passages], scope.first - 1,
                                profile.brief_language)
    queries = [event["summary"] for brief in briefs for event in brief["events"]]
    return callback_candidates(corpus, queries, per_query=2, limit=8, exclude=recap_event_refs(recap))


# --------------------------------------------------------------------------- story brief (M7)

BRIEF_REVIEW_FILE = "brief_review.json"
BRIEF_FORM = "brief_review_form.md"


def brief_check_step(client: LLMClient, out_dir: Path, scope: StoryScope, briefs: List[Dict[str, Any]],
                     profile: NarrativeProfile, log: CallLog, max_repairs: int, manifest: Dict[str, Any],
                     resume: bool, *, deps: Optional[Dict[str, Any]] = None,
                     saved_deps: Optional[Dict[str, Any]] = None,
                     locked: bool = False,
                     coverage_dev: bool = False,
                     coverage_out: Optional[Dict[int, Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    """M7 brief verification (tools/story_pipeline/brief_check.py): check each episode brief
    against its chapter's source and apply the corrections that keep the brief valid, to this
    run's copy only (memory keeps the brief the model wrote). Writes brief_check.md for the
    reviewer; a check that cannot answer is recorded and the episode goes on."""
    chapters = {c.order: c for c in scope.chapters}
    checked: List[Dict[str, Any]] = []
    summary: Dict[str, Any] = {}
    brief_check_schema = stages.load_schema("brief_check_v0")
    read_schema = (
        {
            **brief_check_schema,
            "properties": {
                **brief_check_schema["properties"],
                "coverage_gaps": {},
                "coverage_errors": {},
            },
        }
        if coverage_dev else brief_check_schema
    )
    for brief in briefs:
        chapter = chapters[brief["chapter_order"]]
        checkpoint = out_dir / "brief_check" / f"chapter_{chapter.order:03d}.json"
        dep_key = f"brief_check_ch{chapter.order}"
        brief_digest = _canonical_sha256(brief)
        recorded = (saved_deps or {}).get(dep_key) or {}
        coverage_mismatch = bool(resume and checkpoint.is_file() and bool(recorded.get("coverage_dev", False)) != coverage_dev)
        stale = bool(
            (resume and checkpoint.is_file() and recorded.get("brief_sha256") and recorded["brief_sha256"] != brief_digest)
            or (not locked and coverage_mismatch)
        )
        if stale and locked:
            raise CheckpointError("brief_check", [f"Locked run cannot invalidate {checkpoint.name} after brief change"], 0)
        if stale:
            manifest.setdefault("invalidated_artifacts", []).append(
                {"stage": "brief_check", "reason": "coverage_mode_changed" if coverage_mismatch else "chapter_brief_changed",
                 "artifacts": [checkpoint.name]})
        try:
            result = cached(
                checkpoint, resume,
                lambda c=chapter, b=brief: brief_checker.run_brief_check(
                    client, c, b, profile, scope.source_language, log, max_repairs,
                    coverage_dev=coverage_dev),
                stage="brief_check",
                schema=read_schema,
                semantic_check=lambda r, b=brief: brief_checker.brief_check_errors(r, b),
                allow_reuse=not stale,
            )
        except CheckpointError:
            raise
        except StageFailed as exc:
            summary[str(chapter.order)] = {"failed": str(exc)[:300]}
            if coverage_out is not None:
                coverage_out[chapter.order] = {"failed": str(exc)[:300]}
            checked.append(brief)
            continue
        if coverage_dev:
            # Saved advisories are untrusted too. Validate them separately so corrupt
            # optional coverage metadata cannot discard valid fidelity corrections.
            advisory_errors: List[str] = []
            if "coverage_errors" in result:
                advisory_errors = schema_errors(
                    {"type": "array", "items": {"type": "string"}}, result["coverage_errors"])
            if "coverage_gaps" in result:
                advisory_errors += schema_errors(brief_checker.COVERAGE_GAPS_DEV, result["coverage_gaps"])
                if not advisory_errors:
                    advisory_errors = brief_checker.coverage_gap_errors(result, brief, chapter)
            if advisory_errors:
                result = {"findings": result["findings"], "coverage_errors": advisory_errors}
                write_json(checkpoint, result)
        if deps is not None:
            dep_entry: Dict[str, Any] = {"brief_sha256": brief_digest}
            if coverage_dev:
                dep_entry["coverage_dev"] = True
            deps[dep_key] = dep_entry
        fixed, applied, rejected = brief_checker.apply_corrections(brief, result["findings"], chapter,
                                                                   scope.source_language, profile.brief_language)
        if coverage_out is not None:
            coverage_out[chapter.order] = dict(result)
            if coverage_dev:
                evidence_packs.advance_advisory_refs(
                    coverage_out[chapter.order], brief, fixed,
                    {item["ref"] for item in applied if item.get("removed")},
                    "original_ref_removed_by_fidelity", initialize=True, applied_edits=applied)
        entry_summary: Dict[str, Any] = {"findings": len(result["findings"]), "applied": applied, "rejected": rejected}
        if coverage_dev:
            if "coverage_gaps" in result:
                entry_summary["coverage_gaps"] = len(result["coverage_gaps"])
            if "coverage_errors" in result:
                entry_summary["coverage_errors"] = len(result["coverage_errors"])
        summary[str(chapter.order)] = entry_summary
        checked.append(fixed)
    manifest["brief_check"] = summary
    atomic_write_text(out_dir / "brief_check.md", brief_checker.report_markdown(summary), fsync=False)
    return checked


def story_brief_step(out_dir: Path, scope: StoryScope, briefs: List[Dict[str, Any]],
                     recap: Optional[Dict[str, Any]], memory: Optional[StoryMemory],
                     manifest: Dict[str, Any], resume: bool, *, locked: bool = False,
                     coverage_out: Optional[Dict[int, Dict[str, Any]]] = None) -> Tuple[List[Dict[str, Any]], bool]:
    """Apply the owner's recorded brief edits, then write story_brief.json/.md/.html and a
    review form. A filled form found on resume becomes a new round in brief_review.json (so
    later resumes replay it) and is kept as brief_review_form_reviewed_N.md."""
    record = out_dir / BRIEF_REVIEW_FILE
    data = _read_review_record(record)
    rounds = list(data["rounds"])
    form = out_dir / BRIEF_FORM
    added_round = False
    if resume and form.is_file():
        edits = episode_brief.parse_brief_review(form.read_text(encoding="utf-8"))
        if edits:
            if locked and (out_dir / "plan.json").is_file():
                raise CheckpointError("brief", ["Locked run cannot apply brief review edits after plan.json exists"], 0)
            rounds.append({"edits": edits, "after_plan": (out_dir / "plan.json").is_file()})
            write_json(record, {**data, "rounds": rounds})
            index = 1
            while (out_dir / f"brief_review_form_reviewed_{index}.md").exists():
                index += 1
            os.replace(form, out_dir / f"brief_review_form_reviewed_{index}.md")
            added_round = True
    changes: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []
    for review in rounds:  # each round's refs name items of the brief the owner saw then
        before = briefs
        briefs, report = episode_brief.apply_brief_review(briefs, review["edits"])
        if coverage_out is not None:
            removed_refs = {item["ref"] for item in report["changes"] if item["action"] == "drop"}
            for old, new in zip(before, briefs):
                result = coverage_out.get(old["chapter_order"])
                if result is not None:
                    evidence_packs.advance_advisory_refs(
                        result, old, new, removed_refs, "original_ref_removed_by_owner_review")
        changes += report["changes"]
        rejected += report["rejected"]
    if rounds:
        manifest["brief_review"] = {"rounds": len(rounds), "changes": changes, "rejected": rejected,
                                    "after_plan": any(r.get("after_plan") for r in rounds)}
    glossary = None
    if memory is not None:
        try:
            glossary = glossary_v0.load(memory.directory.parent / "glossary.yaml")
        except ValueError:
            glossary = None
    episode = episode_brief.build_episode_brief(scope, briefs, recap, glossary)
    passages = {p.passage_id: p.text for c in scope.chapters for p in c.passages}
    write_json(out_dir / "story_brief.json", episode)
    atomic_write_text(out_dir / "story_brief.md", episode_brief.render_markdown(episode), fsync=False)
    atomic_write_text(out_dir / "story_brief.html", episode_brief.render_html(episode, passages), fsync=False)
    if not form.is_file() or not episode_brief.parse_brief_review(form.read_text(encoding="utf-8")):
        atomic_write_text(form, episode_brief.brief_review_form(episode), fsync=False)
    return briefs, added_round


PLAN_REVIEW_FILE = "plan_review.json"
PLAN_FORM = "plan_review_form.md"


def has_pending_stage_reviews(out_dir: Path) -> bool:
    """True when an episode directory has unapplied owner edits in brief_review_form.md or plan_review_form.md."""
    brief_form = out_dir / BRIEF_FORM
    if brief_form.is_file():
        try:
            if episode_brief.parse_brief_review(brief_form.read_text(encoding="utf-8")):
                return True
        except OSError:
            pass
    plan_form = out_dir / PLAN_FORM
    plan_path = out_dir / "plan.json"
    if plan_form.is_file() and plan_path.is_file():
        try:
            plan = json.loads(plan_path.read_text(encoding="utf-8"))
            if isinstance(plan, dict) and isinstance(plan.get("beats"), list):
                record = _read_review_record(out_dir / PLAN_REVIEW_FILE)
                reviewed = plan
                for review in record["rounds"]:
                    reviewed, _ = plan_review.apply_plan_review(reviewed, review["edits"], {})
                if plan_review.plan_review_edits(reviewed, plan_review.parse_plan_review(
                        plan_form.read_text(encoding="utf-8"))):
                    return True
        except (OSError, ValueError, CheckpointError):
            pass
    return False


def plan_review_step(out_dir: Path, plan: Dict[str, Any], briefs: Sequence[Dict[str, Any]],
                     recap: Optional[Dict[str, Any]], glossary: Optional[Dict[str, Any]],
                     manifest: Dict[str, Any], resume: bool, *, locked: bool = False) -> Tuple[Dict[str, Any], bool]:
    """M8: record the plan checks, apply the owner's recorded beat edits, then write plan.md,
    plan_review.html and a review form. A filled form found on resume becomes a new round in
    plan_review.json (later resumes replay it) and is kept as plan_review_form_reviewed_N.md.
    plan.json stays the model's plan; the reviewed plan is what the script stage receives."""
    events = plan_review.event_texts(briefs, recap)
    record = out_dir / PLAN_REVIEW_FILE
    data = _read_review_record(record)
    rounds = list(data["rounds"])
    form = out_dir / PLAN_FORM
    reviewed = plan
    for review in rounds:
        reviewed, _ = plan_review.apply_plan_review(reviewed, review["edits"], events)
    added_round = False
    if resume and form.is_file():
        edits = plan_review.plan_review_edits(reviewed, plan_review.parse_plan_review(form.read_text(encoding="utf-8")))
        if edits:
            if locked and (out_dir / "script_v1.json").is_file():
                raise CheckpointError("plan", ["Locked run cannot apply plan review edits after script_v1.json exists"], 0)
            rounds.append({"edits": edits, "after_script": (out_dir / "script_v1.json").is_file()})
            write_json(record, {**data, "rounds": rounds})
            index = 1
            while (out_dir / f"plan_review_form_reviewed_{index}.md").exists():
                index += 1
            os.replace(form, out_dir / f"plan_review_form_reviewed_{index}.md")
            added_round = True
    reviewed, changes, rejected = plan, [], []
    for review in rounds:
        reviewed, report = plan_review.apply_plan_review(reviewed, review["edits"], events)
        changes += report["changes"]
        rejected += report["rejected"]
    if rounds:
        manifest["plan_review"] = {"rounds": len(rounds), "changes": changes, "rejected": rejected,
                                   "after_script": any(r.get("after_script") for r in rounds)}
    checks = plan_review.plan_checks(reviewed, briefs, recap, glossary)
    manifest["plan_checks"] = {"coverage": checks["coverage"],
                               "findings": [{k: f[k] for k in ("kind", "where", "message")} for f in checks["findings"]]}
    atomic_write_text(out_dir / "plan.md", plan_review.render_markdown(reviewed, checks, events), fsync=False)
    atomic_write_text(out_dir / "plan_review.html", plan_review.render_html(reviewed, checks, events), fsync=False)
    if not form.is_file() or not plan_review.plan_review_edits(reviewed, plan_review.parse_plan_review(
            form.read_text(encoding="utf-8"))):
        atomic_write_text(form, plan_review.plan_review_form(reviewed), fsync=False)
    return reviewed, added_round


# --------------------------------------------------------------------------- orchestration


def brief_normalization_mode(enabled: bool) -> Optional[str]:
    return stages.BRIEF_NORMALIZATION_VERSION if enabled else None


def saved_brief_normalization(manifest: Dict[str, Any]) -> Optional[str]:
    return (manifest.get("settings") or {}).get("brief_normalization")


def check_brief_normalization(enabled: bool, locked: bool, *,
                              previous: Optional[Dict[str, Any]] = None,
                              fingerprint: Optional[str] = None) -> None:
    if locked and enabled:
        raise ValueError("brief normalization is unavailable for locked runs")
    if previous is None:
        return
    if saved_brief_normalization(previous) != brief_normalization_mode(enabled):
        raise ValueError("brief normalization differs from the saved run; use a new output directory")
    if enabled and fingerprint is not None and previous.get("brief_fingerprint") != fingerprint:
        raise ValueError("Brief fingerprint differs from the saved run; use a new output directory")


def check_evidence_mode(mode: str, locked: bool) -> str:
    return evidence_packs.validate_evidence_mode(mode, locked=locked)


def saved_evidence_mode(manifest: Mapping[str, Any]) -> str:
    return str((manifest.get("settings") or {}).get("evidence_mode") or "legacy")


def _deps_sha256(
    briefs_digest: Optional[str],
    plan_digest: Optional[str],
    evidence_digest: Optional[str] = None,
) -> Optional[str]:
    if not isinstance(briefs_digest, str) or not isinstance(plan_digest, str):
        return None
    payload: Dict[str, Any] = {"briefs_sha256": briefs_digest, "plan_sha256": plan_digest}
    if isinstance(evidence_digest, str):
        payload["evidence_sha256"] = evidence_digest
    return _canonical_sha256(payload)


def _check_approval_invalidation(
    out_dir: Path,
    saved: Optional[Dict[str, Any]],
    saved_deps: Dict[str, Any],
    final_script_sha256: Optional[str],
    current_deps_sha256: Optional[str],
    invalidated: Sequence[Dict[str, Any]],
    *,
    stale_downstream: bool = False,
) -> Optional[Dict[str, Any]]:
    """Durably invalidate earlier gate approvals when inputs or final script change.
    Never silently restore approval on later resumes unless a brand-new valid review
    proves the current script and dependency version."""
    prior_approval = (saved or {}).get("approval_state") if isinstance((saved or {}).get("approval_state"), dict) else None
    prior_invalidated = prior_approval is not None and prior_approval.get("status") == "INVALIDATED"
    result_path = out_dir / "gate_review_result.json"
    if not result_path.is_file():
        return dict(prior_approval) if prior_invalidated else None
    result_sha256 = _file_sha256(result_path)
    try:
        saved_result = json.loads(result_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return {
            "status": "INVALIDATED",
            "reason": "unreadable_gate_review_result",
            "current_script_sha256": final_script_sha256,
            "current_deps_sha256": current_deps_sha256,
            "invalidated_result_sha256": result_sha256,
        }
    if not isinstance(saved_result, dict):
        return dict(prior_approval) if prior_invalidated else None
    if saved_result.get("status") == "STALE":
        return {
            "status": "INVALIDATED",
            "reason": saved_result.get("stale_reason") or "stale_gate_review_result",
            "previous_status": saved_result.get("status"),
            "previous_verdict": saved_result.get("official_verdict"),
            "previous_script_sha256": saved_result.get("script_sha256"),
            "current_script_sha256": final_script_sha256,
            "previous_deps_sha256": saved_result.get("deps_sha256"),
            "current_deps_sha256": current_deps_sha256,
            "invalidated_result_sha256": result_sha256,
            "invalidated_form_sha256": saved_result.get("form_sha256"),
        }
    prior_hash = saved_result.get("script_sha256") or (saved_deps.get("final") or {}).get("script_sha256")
    prior_deps_sha = saved_result.get("deps_sha256") or _deps_sha256(
        (saved_deps.get("final") or {}).get("briefs_sha256"),
        (saved_deps.get("final") or {}).get("plan_sha256"),
        (saved_deps.get("final") or {}).get("evidence_sha256"),
    )
    script_changed = prior_hash is not None and final_script_sha256 != prior_hash
    deps_changed = (prior_deps_sha is not None and current_deps_sha256 is not None
                    and prior_deps_sha != current_deps_sha256)
    changed = bool(invalidated) or stale_downstream or script_changed or deps_changed
    if prior_invalidated:
        # Strict reapproval binding (F2.1): clearing an INVALIDATED approval requires a newly
        # completed valid human review with verifiable script, dependency, and form identities.
        saved_script_sha = saved_result.get("script_sha256")
        saved_deps_sha = saved_result.get("deps_sha256")
        saved_form_sha = saved_result.get("form_sha256")
        is_new_result = (
            result_sha256 is not None
            and result_sha256 != prior_approval.get("invalidated_result_sha256")
        )
        is_new_form = (
            isinstance(saved_form_sha, str)
            and bool(saved_form_sha)
            and saved_form_sha != prior_approval.get("invalidated_form_sha256")
        )
        reapproved = (
            not changed
            and is_new_result
            and is_new_form
            and saved_result.get("status") == "SCORED"
            and saved_result.get("reviewer_kind") == "human"
            and saved_result.get("official_verdict") in ("PASS", "PASS_WITH_MINOR_EDITS")
            and isinstance(saved_script_sha, str)
            and bool(saved_script_sha)
            and final_script_sha256 is not None
            and saved_script_sha == final_script_sha256
            and isinstance(saved_deps_sha, str)
            and bool(saved_deps_sha)
            and current_deps_sha256 is not None
            and saved_deps_sha == current_deps_sha256
        )
        if reapproved:
            return None
        return {
            **prior_approval,
            "status": "INVALIDATED",
            "current_script_sha256": final_script_sha256,
            "current_deps_sha256": current_deps_sha256,
        }
    if not changed:
        return None
    return {
        "status": "INVALIDATED",
        "reason": "script_or_inputs_changed",
        "previous_status": saved_result.get("status"),
        "previous_verdict": saved_result.get("official_verdict"),
        "previous_script_sha256": prior_hash,
        "current_script_sha256": final_script_sha256,
        "previous_deps_sha256": prior_deps_sha,
        "current_deps_sha256": current_deps_sha256,
        "invalidated_result_sha256": result_sha256,
        "invalidated_form_sha256": saved_result.get("form_sha256"),
    }


def run(client: LLMClient, scope: StoryScope, profile: NarrativeProfile, out_dir: Path, *,
        facts: Optional[StoryFacts] = None, max_repairs: int = 2, revision_rounds: int = 1,
        revise_severities: Sequence[str] = ("CRITICAL", "HIGH", "MEDIUM"),
        stop_after: str = "revise", resume: bool = False,
        background: Sequence[Chapter] = (), memory: Optional[StoryMemory] = None,
        source_check: bool = True, source_check_samples: int = 1, full_revision_rounds: int = 1,
        full_recheck: bool = False, source_check_chunk: int = 4, owner_review: Optional[Path | str] = None,
        callbacks: bool = True, check_briefs: bool = True, brief_normalization: bool = False,
        invocation: Optional[Dict[str, Any]] = None, locked: bool = False,
        reset_resilience_budget: bool = False,
        evidence_mode: str = "legacy",
        evidence_cache_dir: Optional[Path | str] = None,
        dense_retriever: Any = None,
        progress: Callable[[str], None] = lambda message: None) -> Dict[str, Any]:
    """`scope` is the episode. `background` are earlier chapters, summarised from memory as a
    recap (never later chapters). With `memory`, chapter briefs are reused across runs."""
    from contextlib import nullcontext
    from uuid import uuid4
    from tools.llm_infra.quota_state import QuotaStateStore
    from tools.llm_infra.resilience import dispatch_context_scope

    check_brief_normalization(brief_normalization, locked)
    check_evidence_mode(evidence_mode, locked)
    if reset_resilience_budget and locked:
        raise ValueError("Cannot reset resilience budget on a locked run")
    fingerprint = stages.brief_fingerprint(profile, scope.source_language,
                                           brief_normalization=brief_normalization)
    manifest_path = out_dir / "run_manifest.json"
    calls_path = out_dir / "calls.jsonl"
    saved = read_run_manifest(out_dir) if resume else None
    if saved is not None and not locked:
        check_resume_source(saved, scope, background)
    if resume:
        check_brief_normalization(brief_normalization, locked, previous=saved or {}, fingerprint=fingerprint)
    prior_entries = read_call_log(calls_path) if resume else []
    has_prior_call_log = resume and calls_path.is_file()
    prior_seconds = float(saved.get("seconds") or 0.0) if (resume and saved is not None) else 0.0
    saved_deps: Dict[str, Any] = dict((saved or {}).get("artifact_dependencies") or {})
    deps: Dict[str, Any] = dict(saved_deps)

    # F1: preserve legacy aggregate baseline across all future resumes without fabricating call records.
    legacy_baseline: Optional[Dict[str, Any]] = None
    if resume and saved is not None:
        if isinstance(saved.get("usage_baseline"), dict):
            legacy_baseline = dict(saved["usage_baseline"])
        elif not has_prior_call_log and (
            _nonneg_int(saved.get("model_calls")) > 0 or _usage_has_nonzero(saved.get("usage"))
        ):
            legacy_baseline = {
                "source": "legacy_manifest_without_call_log",
                "model_calls": _nonneg_int(saved.get("model_calls")),
                "usage": _normalize_usage(saved.get("usage")),
            }

    # F3: detect unclean prior exit (RUNNING left on disk) and any unlogged checkpoints.
    unclean_prior_exit = bool(resume and saved is not None and saved.get("status") == "RUNNING")
    saved_accounting = (saved or {}).get("usage_accounting") if isinstance((saved or {}).get("usage_accounting"), dict) else {}
    incomplete_reason: Optional[str] = None
    unlogged_checkpoints: List[str] = []
    if resume and saved_accounting.get("complete") is False:
        incomplete_reason = str(saved_accounting.get("incomplete_reason") or "prior_incomplete_accounting")
        unlogged_checkpoints = list(saved_accounting.get("unlogged_checkpoints") or [])
    if unclean_prior_exit and legacy_baseline is None:
        detected_unlogged = _detect_unlogged_checkpoints(out_dir, scope, background, saved or {}, prior_entries)
        if detected_unlogged:
            incomplete_reason = "unclean_crash_unlogged_checkpoints"
            unlogged_checkpoints = sorted(set(unlogged_checkpoints + detected_unlogged))

    out_dir.mkdir(parents=True, exist_ok=True)
    saved_execution_id = (saved or {}).get("execution_id") if resume else None
    execution_id: Optional[str] = None
    if not locked:
        execution_id = (
            saved_execution_id.strip()
            if isinstance(saved_execution_id, str) and saved_execution_id.strip()
            else f"exec-{uuid4().hex}"
        )
    if hasattr(client, "for_run"):
        client = client.for_run(execution_id if execution_id is not None else out_dir.name)
    started = time.time()
    invocation_started = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def _persist_call_log(_entry: Dict[str, Any]) -> None:
        all_entries = prior_entries + log.entries
        calls_text = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in all_entries)
        atomic_write_text(calls_path, calls_text)

    log = CallLog(include_provider=not locked, on_add=_persist_call_log)
    init_calls, init_usage, init_accounting = _accounting_snapshot(
        prior_entries, legacy_baseline,
        incomplete_reason=incomplete_reason, unlogged_checkpoints=unlogged_checkpoints,
    )
    manifest: Dict[str, Any] = {
        "pipeline_version": PIPELINE_VERSION,
        "run_id": out_dir.name,
        "started_utc": (saved.get("started_utc") if (resume and saved and saved.get("started_utc")) else invocation_started),
        "updated_utc": invocation_started,
        "client": getattr(client, "name", "unknown"),
        "scope": {"story_id": scope.story_id, "label": scope.label(),
                  "chapters": [c.order for c in scope.chapters],
                  "document_ids": [c.document_id for c in scope.chapters]},
        "profile": profile.to_dict(),
        "facts_supplied": facts is not None,
        "background_chapters": [c.order for c in background],
        "memory": str(memory.directory) if memory else None,
        "brief_sources": dict((saved or {}).get("brief_sources") or {}) if resume else {},
        "settings": {"max_repairs": max_repairs, "revision_rounds": revision_rounds,
                     "revise_severities": list(revise_severities), "stop_after": stop_after,
                     "source_check": source_check, "source_check_samples": source_check_samples,
                     "full_recheck": full_recheck, "source_check_chunk": source_check_chunk, "callbacks": callbacks, "check_briefs": check_briefs,
                     "full_revision_rounds": full_revision_rounds},
        "invocation": invocation,
        "prompt_fingerprints": stages.prompt_fingerprints(),
        "language_checks": stages.audit_coverage(profile.target_language, profile.brief_language,
                                                 scope.source_language),
        "source_warnings": layout_warnings([*background, *scope.chapters]),
        "versions": [],
        "status": "RUNNING",
        "model_calls": init_calls,
        "usage": init_usage,
        "usage_accounting": init_accounting,
        "seconds": round(prior_seconds, 1),
        "active_invocation": {
            "started_utc": invocation_started,
            "resumed": resume,
            "calls_at_start": len(prior_entries),
        },
    }
    if legacy_baseline is not None:
        manifest["usage_baseline"] = legacy_baseline
    if resume and saved is not None and isinstance(saved.get("approval_state"), dict):
        manifest["approval_state"] = dict(saved["approval_state"])
    if resume and saved is not None and isinstance(saved.get("pending_invalidation"), dict):
        manifest["pending_invalidation"] = dict(saved["pending_invalidation"])
    if resume and saved is not None and isinstance(saved.get("latest_invocation"), dict):
        manifest["latest_invocation"] = dict(saved["latest_invocation"])
    if unclean_prior_exit:
        manifest["recovery"] = {
            "recovered_from_unclean_exit": True,
            "previous_status": "RUNNING",
            "unlogged_checkpoints": list(unlogged_checkpoints),
        }
    # Unversioned checkpoints cannot establish the provenance of their reused artifacts.
    if not locked and (saved is None or "source_identity" in saved):
        manifest["source_identity"] = _source_identity(scope, background)
    if not locked:
        manifest["execution_id"] = execution_id
        if evidence_mode != "legacy":
            manifest["settings"]["evidence_mode"] = evidence_mode
        manifest["settings"]["brief_normalization"] = brief_normalization_mode(brief_normalization)
        manifest["brief_fingerprint"] = fingerprint
        if reset_resilience_budget:
            res_store = getattr(client, "resilience_store", None)
            cleared = (
                res_store.reset_run_budgets(execution_id)
                if isinstance(res_store, QuotaStateStore) and execution_id is not None
                else 0
            )
            manifest["resilience_budget_reset"] = {
                "reset_utc": invocation_started,
                "execution_id": execution_id,
                "budgets_cleared": cleared,
            }
    if deps:
        manifest["artifact_dependencies"] = deps

    def _checkpoint_manifest() -> None:
        if locked and resume and not log.entries:
            return
        manifest["updated_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        c_calls, c_usage, c_accounting = _accounting_snapshot(
            prior_entries + log.entries, legacy_baseline,
            incomplete_reason=incomplete_reason, unlogged_checkpoints=unlogged_checkpoints,
        )
        manifest["model_calls"] = c_calls
        manifest["usage"] = c_usage
        manifest["usage_accounting"] = c_accounting
        if legacy_baseline is not None:
            manifest["usage_baseline"] = legacy_baseline
        if deps:
            manifest["artifact_dependencies"] = deps
        else:
            manifest.pop("artifact_dependencies", None)
        write_json(manifest_path, manifest)

    def _execute_invalidation(
        stage: str,
        reason: str,
        stale_paths: Sequence[Path],
        dep_keys: Sequence[str],
        *,
        supersede_reviews: Sequence[str] = (),
        pre_approval: Optional[Dict[str, Any]] = None,
    ) -> List[str]:
        """Crash-safe, idempotent invalidation boundary (F3.1): persist durable invalidation
        intent while retaining existing dependency metadata until all stale files are removed."""
        artifact_names = sorted({p.name for p in stale_paths})
        manifest["pending_invalidation"] = {
            "stage": stage,
            "reason": reason,
            "artifacts": artifact_names,
            "dep_keys": sorted(set(dep_keys)),
            "supersede_reviews": list(supersede_reviews),
        }
        if pre_approval is not None:
            manifest["approval_state"] = pre_approval
        _checkpoint_manifest()
        for review_file in supersede_reviews:
            _supersede_review_record(out_dir / review_file, reason)
        removed = _remove_stale_artifacts([out_dir / name for name in artifact_names])
        for key in dep_keys:
            deps.pop(key, None)
            saved_deps.pop(key, None)
        manifest.pop("pending_invalidation", None)
        _checkpoint_manifest()
        if removed:
            manifest.setdefault("invalidated_artifacts", []).append(
                {"stage": stage, "reason": reason, "artifacts": removed})
        return removed

    def finish(status: str, error: Optional[str] = None, *, preserve_locked_files: bool = False) -> Dict[str, Any]:
        manifest["status"] = status
        manifest["updated_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        manifest.pop("active_invocation", None)
        if error:
            manifest["error"] = error
        invocation_seconds = round(time.time() - started, 1)
        delta_usage = usage_summary(log.entries)
        all_entries = prior_entries + log.entries
        cumulative_calls, cumulative_usage, accounting = _accounting_snapshot(
            all_entries, legacy_baseline,
            incomplete_reason=incomplete_reason, unlogged_checkpoints=unlogged_checkpoints,
        )
        manifest["model_calls"] = cumulative_calls
        manifest["usage"] = cumulative_usage
        manifest["usage_accounting"] = accounting
        if legacy_baseline is not None:
            manifest["usage_baseline"] = legacy_baseline
        manifest["seconds"] = round(prior_seconds + invocation_seconds, 1)
        manifest["latest_invocation"] = {
            "started_utc": invocation_started,
            "resumed": resume,
            "status": status,
            "model_calls": len(log.entries),
            "seconds": invocation_seconds,
            "usage": delta_usage,
        }
        if deps:
            manifest["artifact_dependencies"] = deps
        prior_failed = list((saved or {}).get("failed_dispatches") or []) if resume else []
        all_failed = prior_failed + log.failed_entries
        if all_failed:
            manifest["failed_dispatches"] = all_failed
        if not locked and execution_id is not None:
            res_store = getattr(client, "resilience_store", None)
            if isinstance(res_store, QuotaStateStore):
                attempts = res_store.list_dispatch_attempts(run_id=execution_id)
                if attempts:
                    manifest["dispatch_journal"] = {
                        "total": len(attempts),
                        "succeeded": sum(1 for a in attempts if a["status"] == "SUCCESS"),
                        "failed": sum(1 for a in attempts if a["status"] == "FAILED"),
                        "uncertain": sum(1 for a in attempts if a["status"] == "RESERVED"),
                    }
        if preserve_locked_files:
            return manifest
        if log.entries or (not calls_path.exists() and legacy_baseline is None):
            calls_text = "".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in all_entries)
            atomic_write_text(calls_path, calls_text)
        write_json(manifest_path, manifest)
        return manifest

    run_scope = nullcontext() if (locked or execution_id is None) else dispatch_context_scope(run_id=execution_id)
    run_scope.__enter__()
    try:
        if locked and resume:
            if isinstance((saved or {}).get("pending_invalidation"), dict):
                raise CheckpointError("invalidation", ["Locked run has interrupted pending_invalidation"], 0)
            _check_locked_resume_integrity(
                out_dir, scope, background, profile, saved_deps,
                memory=memory, callbacks=callbacks,
            )
        if not (locked and resume and saved is not None):
            write_json(manifest_path, manifest)
        if resume and not locked and isinstance(manifest.get("pending_invalidation"), dict):
            pending = manifest["pending_invalidation"]
            _execute_invalidation(
                str(pending.get("stage") or "recovery"),
                str(pending.get("reason") or "interrupted_invalidation"),
                [out_dir / name for name in (pending.get("artifacts") or ()) if isinstance(name, str)],
                [key for key in (pending.get("dep_keys") or ()) if isinstance(key, str)],
                supersede_reviews=[name for name in (pending.get("supersede_reviews") or ()) if isinstance(name, str)],
            )

        brief_schema = stages.load_schema("story_brief_v0")
        plan_schema = stages.load_schema("narrative_plan_v0")
        script_schema = stages.load_schema("script_v0")
        critic_schema = stages.load_schema("critic_v0")

        all_briefs: List[Dict[str, Any]] = []
        for chapter in sorted([*background, *scope.chapters], key=lambda c: c.order):
            progress(f"brief: chapter {chapter.order}")

            def produce(chapter: Chapter = chapter) -> Dict[str, Any]:
                stale: List[str] = []
                if memory is not None:
                    stored = memory.get_brief(chapter.order, chapter.version, fingerprint)
                    # A stored brief must still pass today's checks: validators added after it
                    # was written (live run 6 reused a brief the new hedge check would reject).
                    if stored is not None:
                        stale = schema_errors(brief_schema, stored) or stages.brief_semantic_errors(
                            stored, chapter, scope.source_language, profile.brief_language)
                        if not stale:
                            manifest["brief_sources"][str(chapter.order)] = "memory"
                            return stored
                    if stale:
                        manifest.setdefault("stale_memory", {})[str(chapter.order)] = stale[:5]
                brief = stages.run_brief(client, scope, chapter, profile, all_briefs, facts, log, max_repairs,
                                         brief_normalization=brief_normalization)
                manifest["brief_sources"][str(chapter.order)] = "model (memory stale)" if stale else "model"
                if memory is not None:
                    memory.put_brief(chapter.order, chapter.version, fingerprint, brief,
                                     getattr(client, "name", "unknown"))
                return brief

            all_briefs.append(cached(
                out_dir / "briefs" / f"chapter_{chapter.order:03d}.json",
                resume,
                produce,
                stage="brief",
                schema=brief_schema,
                semantic_check=lambda b, c=chapter: stages.brief_semantic_errors(
                    b, c, scope.source_language, profile.brief_language),
            ))
        episode_orders = {c.order for c in scope.chapters}
        briefs = [b for b in all_briefs if b["chapter_order"] in episode_orders]
        recap = recap_context(all_briefs, scope.first) if background else None
        if recap is not None and callbacks:
            # Earlier events (any importance) that this episode's events recall, found by
            # brief retrieval (M6 Phase 2, DEC-021), so a plan may call back to them.
            try:
                found = callback_events(all_briefs, briefs, background, scope, profile, recap)
            except ValueError as exc:
                manifest["callbacks_skipped"] = str(exc)
            else:
                manifest["callbacks"] = [c["ref"] for c in found]
                if found:
                    recap["callbacks"] = found
        if recap is not None:
            write_json(out_dir / "memory_recap.json", recap)
        coverage_results: Dict[int, Dict[str, Any]] = {}
        if check_briefs:
            briefs = brief_check_step(
                client, out_dir, scope, briefs, profile, log, max_repairs, manifest, resume,
                deps=deps, saved_deps=saved_deps, locked=locked,
                coverage_dev=(evidence_mode != "legacy"), coverage_out=coverage_results,
            )
        # M7: the episode's Story Brief, the reviewable factual boundary. The owner's edits
        # (brief_review_form.md) apply to this run's briefs before planning, never to memory.
        briefs, brief_review_added = story_brief_step(out_dir, scope, briefs, recap, memory, manifest, resume,
                                                      locked=locked,
                                                      coverage_out=coverage_results if evidence_mode != "legacy" else None)
        briefs_digest = _canonical_sha256({"briefs": briefs, "recap": recap})
        profile_digest = _canonical_sha256(profile.to_dict())

        evidence_pack: Optional[Dict[str, Any]] = None
        evidence_digest: Optional[str] = None
        evidence_rebuilt = False
        evidence_path = out_dir / evidence_packs.EVIDENCE_PACK_FILE
        if evidence_mode != "legacy":
            manifest["settings"]["evidence_mode"] = evidence_mode
            ev_inputs = evidence_packs.evidence_input_fingerprints(
                scope, briefs, background, all_briefs, profile, coverage_results, evidence_mode)
            ev_inputs_sha = _canonical_sha256(ev_inputs)
            saved_ev_dep = saved_deps.get("episode_evidence") or {}
            can_reuse_ev = False
            if resume and evidence_path.is_file() and saved_ev_dep.get("inputs_sha256") == ev_inputs_sha:
                try:
                    candidate_ev = json.loads(evidence_path.read_text(encoding="utf-8"))
                except (OSError, UnicodeDecodeError, ValueError):
                    candidate_ev = None
                if (
                    candidate_ev is not None
                    and not evidence_packs.validate_evidence_pack(candidate_ev)
                    and candidate_ev["fingerprints"]["pack_sha256"] == saved_ev_dep.get("pack_sha256")
                ):
                    evidence_pack = candidate_ev
                    can_reuse_ev = True
            if not can_reuse_ev:
                progress(f"evidence pack ({evidence_mode})")
                evidence_pack = evidence_packs.build_episode_evidence_pack(
                    scope=scope,
                    briefs=briefs,
                    background=background,
                    all_briefs=all_briefs,
                    profile=profile,
                    coverage_results=coverage_results,
                    requested_mode=evidence_mode,
                    cache_dir=evidence_cache_dir,
                    dense_retriever=dense_retriever,
                    input_fingerprints=ev_inputs,
                )
                write_json(evidence_path, evidence_pack)
                evidence_rebuilt = True
            evidence_digest = evidence_pack["fingerprints"]["pack_sha256"]
            deps["episode_evidence"] = {
                "inputs_sha256": ev_inputs_sha,
                "pack_sha256": evidence_digest,
                "mode": evidence_mode,
                "actual_mode": evidence_pack["retrieval"]["actual_mode"],
            }
            manifest["evidence_pack"] = {
                "version": evidence_pack["version"],
                "file": evidence_packs.EVIDENCE_PACK_FILE,
                "requested_mode": evidence_pack["retrieval"]["requested_mode"],
                "actual_mode": evidence_pack["retrieval"]["actual_mode"],
                "fallback_reason": evidence_pack["retrieval"]["fallback_reason"],
                "coverage_status": evidence_pack["current_episode"]["coverage_status"],
                "current_passages": len(evidence_pack["current_episode"]["passages"]),
                "historical_passages": len(evidence_pack["historical_context"]["passages"]),
                "pack_sha256": evidence_digest,
                "reused": can_reuse_ev,
            }
            if evidence_rebuilt:
                _checkpoint_manifest()

        plan_path = out_dir / "plan.json"
        saved_plan_dep = saved_deps.get("plan") or {}
        evidence_plan_mismatch = (
            (evidence_digest is not None or "evidence_sha256" in saved_plan_dep)
            and saved_plan_dep.get("evidence_sha256") != evidence_digest
        )
        plan_stale = bool(
            resume and plan_path.is_file() and (
                brief_review_added
                or evidence_rebuilt
                or evidence_plan_mismatch
                or (saved_plan_dep.get("briefs_sha256") and saved_plan_dep["briefs_sha256"] != briefs_digest)
                or (saved_plan_dep.get("profile_sha256") and saved_plan_dep["profile_sha256"] != profile_digest)
            )
        )
        if stop_after == "brief":
            if plan_stale:
                manifest["stale_artifacts"] = sorted([plan_path.name, *(p.name for p in _versioned_artifacts(out_dir, 1))])
            early_approval = _check_approval_invalidation(
                out_dir, saved, saved_deps, _file_sha256(out_dir / "script_final.md"), None,
                manifest.get("invalidated_artifacts") or (), stale_downstream=plan_stale,
            )
            if early_approval is not None:
                manifest["approval_state"] = early_approval
            return finish("STOPPED_AFTER_BRIEF")

        # One spelling per character (tools/story_memory/glossary_v0.py), kept with the memory.
        roster = build_roster(all_briefs)
        glossary = None
        writer_profile = profile
        if memory is not None:
            glossary_file = memory.directory.parent / "glossary.yaml"
            glossary = glossary_v0.sync(glossary_file, roster)
            manifest["glossary"] = {"path": str(glossary_file), "characters": len(glossary["characters"]),
                                    "confirmed": glossary_v0.confirmed(glossary)}
            name_rules = glossary_v0.rules(glossary)
            if name_rules:
                writer_profile = dataclasses.replace(profile, name_policy=f"{profile.name_policy}\n{name_rules}")

        if plan_stale:
            if locked:
                raise CheckpointError("plan", ["Locked run cannot invalidate plan.json after brief changed"], 0)
            dep_keys = [key for key in deps if key == "plan" or key == "final"
                        or key.startswith(("script_v", "critic_v", "source_check_v"))]
            invalidation_reason = (
                "evidence_changed" if (evidence_rebuilt or evidence_plan_mismatch) and not brief_review_added
                else "brief_changed"
            )
            pre_approval = _check_approval_invalidation(
                out_dir, saved, saved_deps, _file_sha256(out_dir / "script_final.md"), None,
                [{"stage": "plan", "reason": invalidation_reason}], stale_downstream=True,
            )
            _execute_invalidation(
                "plan", invalidation_reason,
                [plan_path, *_versioned_artifacts(out_dir, 1)],
                dep_keys,
                supersede_reviews=(PLAN_REVIEW_FILE, OWNER_REVIEW_FILE),
                pre_approval=pre_approval,
            )

        plan_existed = resume and not plan_stale and plan_path.is_file()
        progress("plan")
        plan = cached(
            plan_path,
            resume,
            lambda: stages.run_plan(client, scope, briefs, profile, log, max_repairs, recap,
                                    evidence_pack=evidence_pack),
            stage="plan",
            schema=plan_schema,
            semantic_check=lambda p: stages.plan_semantic_errors(p, briefs, profile, recap),
            allow_reuse=not plan_stale,
        )
        deps["plan"] = {
            "briefs_sha256": briefs_digest,
            "profile_sha256": profile_digest,
            **({"evidence_sha256": evidence_digest} if evidence_digest is not None else {}),
        }
        if evidence_pack is not None:
            write_json(evidence_path, evidence_pack)
        if not plan_existed:
            _checkpoint_manifest()
        # M8: plan checks, the review page and the owner's beat edits (before the script).
        plan, plan_review_added = plan_review_step(out_dir, plan, briefs, recap, glossary, manifest, resume,
                                                   locked=locked)
        plan_digest = _canonical_sha256(plan)
        script_v1_path = out_dir / "script_v1.json"
        saved_script_dep = saved_deps.get("script_v1") or {}
        evidence_script_mismatch = (
            (evidence_digest is not None or "evidence_sha256" in saved_script_dep)
            and saved_script_dep.get("evidence_sha256") != evidence_digest
        )
        script_v1_stale = bool(
            plan_stale
            or evidence_rebuilt
            or evidence_script_mismatch
            or (not plan_existed and script_v1_path.is_file())
            or (resume and script_v1_path.is_file() and (
                plan_review_added
                or (saved_script_dep.get("plan_sha256") and saved_script_dep["plan_sha256"] != plan_digest)
                or (saved_script_dep.get("briefs_sha256") and saved_script_dep["briefs_sha256"] != briefs_digest)
                or (saved_script_dep.get("profile_sha256") and saved_script_dep["profile_sha256"] != profile_digest)
            ))
        )
        if stop_after == "plan":
            if script_v1_stale:
                manifest["stale_artifacts"] = sorted(p.name for p in _versioned_artifacts(out_dir, 1))
            early_approval = _check_approval_invalidation(
                out_dir, saved, saved_deps, _file_sha256(out_dir / "script_final.md"),
                _deps_sha256(briefs_digest, plan_digest, evidence_digest),
                manifest.get("invalidated_artifacts") or (), stale_downstream=script_v1_stale,
            )
            if early_approval is not None:
                manifest["approval_state"] = early_approval
            return finish("STOPPED_AFTER_PLAN")

        if script_v1_stale:
            if locked:
                raise CheckpointError("script", ["Locked run cannot invalidate script_v1.json after plan changed"], 0)
            dep_keys = [key for key in deps if key == "final" or key.startswith(("script_v", "critic_v", "source_check_v"))]
            reason = (
                "evidence_changed" if (evidence_rebuilt or evidence_script_mismatch) and not plan_stale
                else ("brief_changed" if plan_stale else "plan_changed")
            )
            pre_approval = _check_approval_invalidation(
                out_dir, saved, saved_deps, _file_sha256(out_dir / "script_final.md"),
                _deps_sha256(briefs_digest, plan_digest, evidence_digest),
                [{"stage": "script_v1", "reason": reason}], stale_downstream=True,
            )
            _execute_invalidation(
                "script_v1", reason,
                _versioned_artifacts(out_dir, 1),
                dep_keys,
                supersede_reviews=(OWNER_REVIEW_FILE,),
                pre_approval=pre_approval,
            )

        script_v1_existed = resume and not script_v1_stale and script_v1_path.is_file()
        progress("script v1")
        script = cached(
            script_v1_path,
            resume,
            lambda: stages.run_script(client, scope, briefs, plan, writer_profile, log, max_repairs, recap,
                                      evidence_pack=evidence_pack),
            stage="script",
            schema=script_schema,
            semantic_check=lambda s: stages.script_structure_errors(s, plan),
            allow_reuse=not script_v1_stale,
        )
        deps["script_v1"] = {
            "briefs_sha256": briefs_digest,
            "plan_sha256": plan_digest,
            "profile_sha256": profile_digest,
            **({"evidence_sha256": evidence_digest} if evidence_digest is not None else {}),
        }
        if evidence_pack is not None:
            write_json(evidence_path, evidence_pack)
        if not script_v1_existed:
            _checkpoint_manifest()
        atomic_write_text(out_dir / "script_v1.md", script_markdown(script, "v1"))
        declared_pronouns = script.get("pronouns")  # a full revision may drop them
        critic: Optional[Dict[str, Any]] = None
        verified: List[Dict[str, Any]] = []
        passages = {p.passage_id: p.text for c in [*background, *scope.chapters] for p in c.passages}
        version = 1
        owner_rounds = plan_owner_rounds(out_dir, owner_review) if resume else []
        owner_findings: List[Dict[str, Any]] = []
        owner_unplaced: List[Dict[str, Optional[str]]] = []
        brief_gaps: List[Dict[str, Any]] = []
        checked_units: List[Dict[str, str]] = []  # the previous version's paragraphs
        quota_exhausted = False
        downstream_invalidated = script_v1_stale or not script_v1_existed
        if stop_after != "script":
            while True:
                units = checks.split_units(checks.script_text(script))
                script_digest = _canonical_sha256(script)
                # Paragraphs a patch round left untouched keep their earlier verdicts; only
                # changed ones go to the critic and the source check again.
                carried = {} if full_recheck or critic is None else stages.unchanged_units(units, checked_units)
                fresh_units = [u for u in units if u["unit_id"] not in carried]
                critic_path = out_dir / f"critic_v{version}.json"
                saved_critic_dep = saved_deps.get(f"critic_v{version}") or {}
                critic_stale = bool(
                    downstream_invalidated
                    or (resume and critic_path.is_file() and (
                        (saved_critic_dep.get("script_sha256") and saved_critic_dep["script_sha256"] != script_digest)
                        or (saved_critic_dep.get("briefs_sha256") and saved_critic_dep["briefs_sha256"] != briefs_digest)
                    ))
                )
                if critic_stale and resume and critic_path.is_file():
                    if locked:
                        raise CheckpointError(
                            "critic", [f"Locked run cannot invalidate {critic_path.name} after script changed"], 0)
                    dep_keys = [
                        key for key in deps
                        if key == "final" or (
                            (m := re.fullmatch(r"(script|critic|source_check)_v(\d+)", key))
                            and (int(m.group(2)) > version or (int(m.group(2)) == version and m.group(1) != "script"))
                        )
                    ]
                    pre_approval = _check_approval_invalidation(
                        out_dir, saved, saved_deps, _file_sha256(out_dir / "script_final.md"),
                        _deps_sha256(briefs_digest, plan_digest, evidence_digest),
                        [{"stage": f"critic_v{version}", "reason": "script_changed"}], stale_downstream=True,
                    )
                    _execute_invalidation(
                        f"critic_v{version}", "script_changed",
                        _versioned_artifacts(out_dir, version, include_script_from=version + 1),
                        dep_keys,
                        pre_approval=pre_approval,
                    )
                    downstream_invalidated = True

                critic_reused = resume and not critic_stale and critic_path.is_file()
                progress(f"critic v{version} ({len(fresh_units)}/{len(units)} paragraphs)")
                previous_critic = critic
                critic = cached(
                    critic_path,
                    resume,
                    lambda: stages.merge_critic(
                        units, stages.run_critic(client, scope, briefs, fresh_units, profile, log,
                                                 max_repairs, version, recap) if fresh_units else None,
                        previous_critic, carried),
                    stage="critic",
                    schema=critic_schema,
                    semantic_check=lambda c, u=units: stages.critic_semantic_errors(c, u),
                    allow_reuse=not critic_stale,
                )
                deps[f"critic_v{version}"] = {"script_sha256": script_digest, "briefs_sha256": briefs_digest}
                if not critic_reused:
                    _checkpoint_manifest()
                audit = stages.strength_audit(critic, briefs, recap, units, profile.target_language,
                                              profile.brief_language)
                audit += stages.hedge_audit(critic, briefs, recap, units, profile.target_language,
                                            profile.brief_language)
                audit += stages.attribution_audit(critic, briefs, units, passages, profile.target_language,
                                                  profile.brief_language)
                audit += _glossary_findings(units, glossary, roster, profile.target_language)
                carried_verified = stages.carry_findings(verified, carried)
                carried_gaps = stages.carry_findings(brief_gaps, carried)
                verified, brief_gaps = [], []
                if source_check and fresh_units:
                    progress(f"source check v{version}")
                    flags = [f for f in stages.critic_flags(critic) if f["unit_id"] not in carried]
                    flags_digest = _canonical_sha256(flags)
                    saved_sc_dep = saved_deps.get(f"source_check_v{version}") or {}
                    sc_stale = bool(
                        critic_stale
                        or not critic_reused
                        or (resume and saved_sc_dep.get("script_sha256") and saved_sc_dep["script_sha256"] != script_digest)
                        or (resume and saved_sc_dep.get("flags_sha256") and saved_sc_dep["flags_sha256"] != flags_digest)
                    )
                    samples, results = [], []
                    # A few paragraphs per call: whole-script calls missed most defects that
                    # calls on four paragraphs found (run 17 v1: 2 against 7).
                    size = source_check_chunk if source_check_chunk > 0 else len(fresh_units)
                    chunks = [fresh_units[i:i + size] for i in range(0, len(fresh_units), size)]
                    skipped = False
                    for index, chunk in enumerate(chunks, start=1):
                        ids = {u["unit_id"] for u in chunk}
                        chunk_flags = [f for f in flags if f["unit_id"] in ids]
                        part = index if len(chunks) > 1 else 0
                        for sample in range(1, max(1, source_check_samples) + 1):
                            name = (f"source_check_v{version}" + (f"_c{part}" if part else "")
                                    + (f"_s{sample}" if sample > 1 else "") + ".json")
                            checkpoint = out_dir / name
                            if sc_stale and locked and checkpoint.is_file():
                                raise CheckpointError(
                                    "source_check", [f"Locked run cannot invalidate {checkpoint.name}"], 0)
                            try:
                                if resume and not sc_stale and checkpoint.is_file():
                                    result = read_source_check_checkpoint(checkpoint, scope, chunk, chunk_flags)
                                else:
                                    result = stages.run_source_check(client, scope, chunk, profile, log, max_repairs,
                                                                     version, sample, chunk_flags, part)
                                    write_json(checkpoint, result)
                            except RuntimeError as exc:
                                # Validation and provider failures leave the draft available for review.
                                error = str(exc) or type(exc).__name__
                                manifest.setdefault("source_check_failed", []).append(
                                    {"version": version, "chunk": part, "sample": sample, "error": error[:300]})
                                if not isinstance(exc, StageFailed) and QUOTA_PATTERN.search(error):
                                    quota_exhausted = True
                                    break
                                continue
                            if result is None:
                                manifest["source_check_skipped"] = (f"episode source is longer than "
                                                                    f"{stages.SOURCE_CHECK_MAX_CHARS} characters")
                                skipped = True
                                break
                            samples.append(stages.source_check_findings(result, passages))
                            results.append(result)
                        if skipped or quota_exhausted:
                            break
                    if not skipped and not quota_exhausted:
                        deps[f"source_check_v{version}"] = {
                            "script_sha256": script_digest,
                            "flags_sha256": flags_digest,
                        }
                    verified = stages.merge_source_findings(samples)
                    # Critic findings the source does support are gaps in the brief, not
                    # errors in the script: they leave revision and the gates.
                    brief_gaps = stages.overturned_flags(results, flags)
                verified += carried_verified
                brief_gaps += carried_gaps
                if brief_gaps:
                    critic = stages.without_claims(critic, brief_gaps)
                checked_units = units
                audit += verified
                write_json(out_dir / f"strength_audit_v{version}.json", audit)
                problems = stages.findings_for_revision(critic, SEVERITY_ORDER) + audit
                check = checks.check_script(script, profile.min_words, profile.max_words,
                                            profile.target_language)
                manifest["versions"].append({
                    "version": version, "word_count": check["word_count"],
                    "problem_claims": len(problems), "strength_audit": len(audit),
                    "critic_overturned": len(brief_gaps), "rechecked_units": len(fresh_units),
                    "high_or_worse": sum(1 for p in problems if p["severity"] in ("CRITICAL", "HIGH"))})
                to_fix = stages.findings_for_revision(critic, revise_severities) + \
                    [f for f in audit if f["severity"] in revise_severities]
                # The owner's quoted errors are fixed in a patch round after the version they reviewed.
                owner_round = next((r for r in owner_rounds if r["after_version"] == version), None)
                located: List[Dict[str, Any]] = []
                if owner_round:
                    located, unplaced = stages.locate_owner_errors(owner_round["errors"], units)
                    owner_findings += located
                    owner_unplaced += unplaced
                    to_fix = located + to_fix
                if (stop_after == "critic" or quota_exhausted or not to_fix
                        or (version > revision_rounds and not located)):
                    break
                parent_digest = script_digest
                to_fix_digest = _canonical_sha256(to_fix)
                version += 1
                previous, previous_units = script, units
                next_script_path = out_dir / f"script_v{version}.json"
                saved_next_dep = saved_deps.get(f"script_v{version}") or {}
                next_stale = bool(
                    downstream_invalidated
                    or (resume and next_script_path.is_file() and (
                        (saved_next_dep.get("parent_script_sha256") and saved_next_dep["parent_script_sha256"] != parent_digest)
                        or (saved_next_dep.get("findings_sha256") and saved_next_dep["findings_sha256"] != to_fix_digest)
                        or (saved_next_dep.get("briefs_sha256") and saved_next_dep["briefs_sha256"] != briefs_digest)
                        or (saved_next_dep.get("plan_sha256") and saved_next_dep["plan_sha256"] != plan_digest)
                    ))
                )
                if next_stale and resume and next_script_path.is_file():
                    if locked:
                        raise CheckpointError(
                            "revise", [f"Locked run cannot invalidate {next_script_path.name}"], 0)
                    dep_keys = [
                        key for key in deps
                        if key == "final" or (
                            (m := re.fullmatch(r"(script|critic|source_check)_v(\d+)", key))
                            and int(m.group(2)) >= version
                        )
                    ]
                    pre_approval = _check_approval_invalidation(
                        out_dir, saved, saved_deps, _file_sha256(out_dir / "script_final.md"),
                        _deps_sha256(briefs_digest, plan_digest, evidence_digest),
                        [{"stage": f"script_v{version}", "reason": "parent_script_or_findings_changed"}],
                        stale_downstream=True,
                    )
                    _execute_invalidation(
                        f"script_v{version}", "parent_script_or_findings_changed",
                        _versioned_artifacts(out_dir, version),
                        dep_keys,
                        pre_approval=pre_approval,
                    )
                    downstream_invalidated = True
                next_existed = resume and not next_stale and next_script_path.is_file()
                # Later rounds edit only the sentences at fault: a full rewrite to fix the last
                # few findings put new errors into correct text (live run 13, v2).
                patching = bool(located) or version - 1 > full_revision_rounds
                progress(f"{'patch' if patching else 'revise'} -> v{version} ({len(to_fix)} findings)")
                script = cached(
                    next_script_path,
                    resume,
                    lambda: stages.run_patch(client, scope, briefs, previous, to_fix, previous_units,
                                             writer_profile, log, max_repairs, version) if patching
                    else stages.run_revision(client, scope, briefs, plan, previous,
                                             to_fix, previous_units, writer_profile, log,
                                             max_repairs, version, recap, evidence_pack=evidence_pack),
                    stage="patch" if patching else "revise",
                    schema=script_schema,
                    semantic_check=lambda s: stages.script_structure_errors(s, plan),
                    allow_reuse=not next_stale,
                )
                deps[f"script_v{version}"] = {
                    "parent_script_sha256": parent_digest,
                    "findings_sha256": to_fix_digest,
                    "briefs_sha256": briefs_digest,
                    "plan_sha256": plan_digest,
                    **({"evidence_sha256": evidence_digest} if evidence_digest is not None else {}),
                }
                if evidence_pack is not None:
                    write_json(evidence_path, evidence_pack)
                if not next_existed:
                    downstream_invalidated = True
                atomic_write_text(out_dir / f"script_v{version}.md", script_markdown(script, f"v{version}"))
        final_check = checks.check_script(script, profile.min_words, profile.max_words,
                                          profile.target_language)
        atomic_write_text(out_dir / "script_final.md", script_markdown(script, f"final v{version}"))
        # The narration alone (no comment line, no Markdown), ready for a voice-over tool.
        atomic_write_text(out_dir / "script_final.txt", checks.script_text(script).strip() + "\n")
        final_script_sha256 = _file_sha256(out_dir / "script_final.md")
        current_deps_sha256 = _deps_sha256(briefs_digest, plan_digest, evidence_digest)
        deps["final"] = {
            "version": version,
            "script_sha256": final_script_sha256,
            "briefs_sha256": briefs_digest,
            "plan_sha256": plan_digest,
            **({"evidence_sha256": evidence_digest} if evidence_digest is not None else {}),
        }
        approval_state = _check_approval_invalidation(
            out_dir, saved, saved_deps, final_script_sha256, current_deps_sha256,
            manifest.get("invalidated_artifacts") or (),
        )
        if approval_state is not None:
            manifest["approval_state"] = approval_state
        else:
            manifest.pop("approval_state", None)
        final_units = checks.split_units(checks.script_text(script))
        final_audit = (stages.strength_audit(critic, briefs, recap, final_units, profile.target_language,
                                             profile.brief_language)
                       + stages.hedge_audit(critic, briefs, recap, final_units, profile.target_language,
                                            profile.brief_language)
                       + stages.attribution_audit(critic, briefs, final_units, passages, profile.target_language,
                                                  profile.brief_language)
                       + _glossary_findings(final_units, glossary, roster, profile.target_language)
                       + verified if critic is not None else [])
        if glossary is not None:
            lex = lexicon.load(profile.target_language)
            adopted = glossary_v0.adopt_pronouns(memory.directory.parent / "glossary.yaml", script.get("pronouns") or declared_pronouns,
                                                 lex.third_person_pronouns if lex else (), out_dir.name)
            if adopted:
                manifest["glossary"]["pronouns_adopted"] = adopted
        report = gate_report(critic, final_check, briefs, final_audit)
        report["source_hedge_review"] = [
            item for chapter, brief in zip(sorted([*background, *scope.chapters], key=lambda c: c.order), all_briefs)
            if chapter.order >= scope.first
            for item in stages.source_hedge_review(brief, chapter, scope.source_language, profile.brief_language)]
        report["source_strength_review"] = [
            item for chapter, brief in zip(sorted([*background, *scope.chapters], key=lambda c: c.order), all_briefs)
            if chapter.order >= scope.first
            for item in stages.source_strength_review(brief, chapter, scope.source_language, profile.brief_language)]
        report["brief_gaps"] = [{k: g[k] for k in ("unit_id", "claim", "claim_type", "explanation",
                                                    "source_explanation", "passage_ids")} for g in brief_gaps]
        final_text = stages._squash(checks.script_text(script))
        # "applied" only means the quoted sentence is gone; a rewrite can still be wrong
        # (live trial: one of five), so a paragraph with findings left is called out.
        flagged = {f["unit_id"] for f in report["findings"]}

        def owner_status(finding: Dict[str, Any]) -> str:
            if stages._squash(finding["claim"]) in final_text:
                return "still_present"
            return "applied_but_flagged" if finding["unit_id"] in flagged else "applied"

        report["owner_review"] = [
            {"quote": f["claim"], "why": f["explanation"], "unit_id": f["unit_id"], "status": owner_status(f)}
            for f in owner_findings] + [{"quote": e["quote"], "why": e["why"], "unit_id": None,
                                         "status": "not_found"} for e in owner_unplaced]
        if owner_rounds:
            manifest["owner_review"] = {"rounds": len(owner_rounds), **{
                status: sum(1 for o in report["owner_review"] if o["status"] == status)
                for status in ("applied", "applied_but_flagged", "still_present", "not_found")}}
        if approval_state is not None:
            report["approval_state"] = approval_state
        report["final_version"] = version
        report["final_check"] = final_check
        if quota_exhausted:
            manifest["source_check_quota_exhausted"] = True
        review_reasons = []
        if report["undetermined"]:
            unit_ids = sorted({claim["unit_id"] for claim in report["undetermined"]})
            review_reasons.append(f"Critic còn {len(report['undetermined'])} claim chưa xác định "
                                  f"ở {', '.join(unit_ids)}.")
        if critic is not None:
            review_reasons.extend(f"Critic tách thiếu claim ở {error}" for error in
                                  stages.critic_density_errors(critic, final_units, brief_gaps))
        if critic is not None and not source_check:
            review_reasons.append("Bỏ qua đối chiếu nguyên tác vì bước này đã tắt (--no-source-check).")
        if manifest.get("source_check_skipped"):
            review_reasons.append(f"Bỏ qua đối chiếu nguyên tác vì nguồn dài hơn "
                                  f"{stages.SOURCE_CHECK_MAX_CHARS} ký tự.")
        for failure in manifest.get("source_check_failed", []):
            review_reasons.append(f"Đối chiếu nguyên tác gặp lỗi ở bản {failure['version']}, "
                                  f"nhóm {failure['chunk'] or 1}, lần {failure['sample']}: {failure['error']}")
        if approval_state is not None:
            review_reasons.append("Kịch bản hoặc đầu vào đã thay đổi sau lần duyệt gate trước; cần duyệt lại.")
        status = "COMPLETED" if critic is not None else "STOPPED_AFTER_SCRIPT"
        if review_reasons:
            status = "NEEDS_REVIEW"
            manifest["review_reasons"] = review_reasons
            grounding = report["gates"]["GATE_FACTUAL_GROUNDING"]
            if grounding["status"] == "PASS":
                grounding["status"] = status
        report["status"] = status
        report["review_reasons"] = review_reasons
        write_json(out_dir / "report.json", report)
        finish(status)
        atomic_write_text(out_dir / "report.md", report_markdown(manifest, report), fsync=False)
        write_review_form(out_dir, review_form(manifest))
        atomic_write_text(
            out_dir / "review.html",
            review_page.render_review_page(manifest, report, final_units, critic, all_briefs, passages,
                                           REVIEW_QUESTIONS),
            fsync=False,
        )
        return manifest
    except CheckpointError as exc:
        return finish("FAILED", str(exc), preserve_locked_files=bool(locked and resume and saved is not None and not log.entries))
    except StageFailed as exc:
        return finish("FAILED", str(exc))
    except evidence_packs.EvidenceBudgetOverflow as exc:
        manifest["evidence_overflow"] = {"code": exc.code, **exc.details}
        if evidence_pack is not None:
            write_json(evidence_path, evidence_pack)
        return finish("FAILED", str(exc))
    except RuntimeError as exc:  # e.g. GeminiTransportError after transport retries
        return finish("FAILED", f"{type(exc).__name__}: {exc}")
    finally:
        run_scope.__exit__(None, None, None)


# --------------------------------------------------------------------------- CLI


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST),
                        help="LIGHT_NOVEL_INGESTION/v0 manifest (default: tracked sample, chapters 1-5)")
    parser.add_argument("--source-root", default=None, help="directory holding the manifest paths")
    parser.add_argument("--chapters", default="1", help="chapter range, e.g. 1 or 1-5 (also the spoiler boundary)")
    parser.add_argument("--recap", action="store_true",
                        help="episode mode: chapters before --chapters become recap/callback background")
    parser.add_argument("--memory", default=str(DEFAULT_MEMORY_ROOT),
                        help="story memory directory; chapter briefs are reused across runs")
    parser.add_argument("--no-memory", action="store_true", help="do not read or write story memory")
    parser.add_argument("--full-revision-rounds", type=int, default=1,
                        help="revision rounds that may rewrite the script; later rounds only patch sentences")
    parser.add_argument("--source-check-samples", type=int, default=1,
                        help="independent source-check calls per group of paragraphs; their findings are pooled")
    parser.add_argument("--source-check-chunk", type=int, default=4,
                        help="paragraphs per source-check call (0: the whole script in one call)")
    parser.add_argument("--apply-review", nargs="?", const="review_form.md", default=None, metavar="FORM",
                        help="with --resume: fix the quoted errors of a filled review form (default: the run's "
                             "review_form.md) in one patch round, then recheck the changed paragraphs")
    parser.add_argument("--no-brief-check", action="store_true",
                        help="skip the M7 check of each brief against its chapter's source")
    parser.add_argument("--brief-normalization", action=argparse.BooleanOptionalAction, default=False,
                        help="unwrap exact text wrappers in Brief unknowns and forbidden inferences")
    parser.add_argument("--evidence-mode", choices=evidence_packs.EVIDENCE_MODES, default="legacy",
                        help="opt-in episode evidence integration mode: legacy (default), adaptive, or lexical")
    parser.add_argument("--evidence-cache-dir", default=None, metavar="PATH",
                        help="optional local embedding cache directory for --evidence-mode adaptive")
    parser.add_argument("--no-callbacks", action="store_true",
                        help="do not add earlier events found by brief retrieval to an episode's recap")
    parser.add_argument("--full-recheck", action="store_true",
                        help="send every paragraph to the critic and the source check in every version "
                             "(default: only paragraphs that changed since the previous version)")
    parser.add_argument("--no-source-check", action="store_true",
                        help="skip the second verifier that reads the script against the source text")
    parser.add_argument("--profile", default=str(DEFAULT_PROFILE_PATH), help="Narrative Profile YAML")
    parser.add_argument("--min-words", type=int, default=None, help="override profile minimum length")
    parser.add_argument("--max-words", type=int, default=None, help="override profile maximum length")
    parser.add_argument("--model", default=None,
                        help="Gemini model id, or a comma-separated fallback chain tried in order when a "
                             "model is overloaded or out of quota (defaults to GEMINI_MODEL or the built-in free-tier chain)")
    parser.add_argument("--provider", choices=(*PROVIDERS, "auto"), default=None,
                        help="free LLM provider (default: LLM_PROVIDER or gemini)")
    parser.add_argument("--routing-policy", dest="routing_policy_path", default=None, metavar="PATH",
                        help=f"routing policy for auto (default: {DEFAULT_POLICY.name})")
    parser.add_argument("--capability-overrides", dest="capability_overrides_path", default=None, metavar="PATH",
                        help="optional YAML/JSON model capability overrides for Unified Router (auto/groq/openrouter/cloudflare)")
    parser.add_argument("--temperature", type=float, default=0.4)
    parser.add_argument("--dotenv", default=str(REPO / ".env"))
    parser.add_argument("--facts", default=None, help="optional story_facts/v0 JSON from upstream extraction")
    parser.add_argument("--max-repairs", type=int, default=2, help="validation-feedback repairs per call")
    parser.add_argument("--revision-rounds", type=int, default=1, help="critic-guided revision rounds")
    parser.add_argument("--revise-severities", default="CRITICAL,HIGH,MEDIUM",
                        help="comma list of severities sent to revision")
    parser.add_argument("--stop-after", choices=STAGES, default="revise")
    parser.add_argument("--out", default=None, help="run directory (default: .local/story_pipeline_runs/<id>)")
    parser.add_argument("--resume", default=None, help="existing run directory; reuse its stage outputs")
    parser.add_argument("--reset-resilience-budget", action="store_true",
                        help="owner-authorized recovery: clear persisted resilience budgets for this run before resuming (rejected on locked runs)")
    return parser


def episode_scope(manifest_path: Path | str, start: int, end: int, source_root: Optional[str] = None,
                  recap: bool = False) -> Tuple[StoryScope, List[Chapter]]:
    """The episode's chapters, and in recap mode the earlier chapters as background."""
    if recap and start > 1:
        full = load_scope(manifest_path, (1, end), source_root)
        background = [c for c in full.chapters if c.order < start]
        scope = StoryScope(full.story_id, full.source_language, tuple(c for c in full.chapters if c.order >= start))
        return scope, background
    return load_scope(manifest_path, (start, end), source_root), []


ROUTING_OPTIONS = (
    "provider", "routing_policy_path", "routing_policy_sha256",
    "capability_overrides_path", "capability_overrides_sha256",
)


def routing_locked(directory: Optional[Path]) -> bool:
    return os.environ.get("LLM_ROUTING_LOCKED") == "1" or (
        directory is not None and any((path / "gate_lock.json").is_file() for path in (directory, directory.parent)))


def check_routing_identity(args: argparse.Namespace, saved: Dict[str, Any]) -> None:
    if args.provider != (saved.get("provider") or "gemini"):
        raise ValueError("Cannot resume with a different LLM provider")
    if args.routing_policy_sha256 != saved.get("routing_policy_sha256"):
        raise ValueError("Cannot resume with a different routing policy SHA-256")
    if getattr(args, "capability_overrides_sha256", None) != saved.get("capability_overrides_sha256"):
        raise ValueError("Cannot resume with a different capability overrides SHA-256")


def prepare_routing(args: argparse.Namespace, directory: Optional[Path] = None,
                    recorded: Optional[Dict[str, Any]] = None) -> None:
    """Resolve CLI/environment defaults and check the saved routing identity before any calls."""
    from tools.llm_infra.model_capabilities_v1 import (
        effective_capabilities, load_capability_overrides_with_sha256,
    )

    saved = (recorded.get("invocation") or {}) if recorded is not None else {}
    provider = getattr(args, "provider", None) or os.environ.get("LLM_PROVIDER")
    args.provider = provider or saved.get("provider") or "gemini"
    args.locked = routing_locked(directory)
    if args.provider not in (*PROVIDERS, "auto"):
        raise ValueError("Invalid LLM provider. Choose gemini, groq, openrouter, cloudflare or auto.")
    if args.locked and args.provider != "gemini":
        raise ValueError("Locked story runs require --provider gemini")
    if recorded is not None and args.provider != (saved.get("provider") or "gemini"):
        raise ValueError("Cannot resume with a different LLM provider")
    args.routing_policy = None
    args.routing_policy_sha256 = None
    if args.provider == "auto":
        if args.model:
            raise ValueError("With --provider auto, select models in the routing policy")
        path = getattr(args, "routing_policy_path", None) or saved.get("routing_policy_path") or DEFAULT_POLICY
        args.routing_policy_path = str(Path(path).resolve())
        args.routing_policy = load_policy(args.routing_policy_path)
        args.routing_policy_sha256 = args.routing_policy.sha256
    else:
        args.routing_policy_path = None
    cap_path = getattr(args, "capability_overrides_path", None) or saved.get("capability_overrides_path")
    args.capabilities = None
    args.capability_overrides_sha256 = None
    if cap_path:
        if args.locked:
            raise ValueError("Locked story runs do not support --capability-overrides")
        if args.provider == "gemini":
            raise ValueError(
                "--capability-overrides is supported only by the Unified Router "
                "(--provider auto, groq, openrouter, or cloudflare); "
                "use --provider auto with configs/llm_routing/policy_v1.yaml to route Gemini through Unified Router"
            )
        args.capability_overrides_path = str(Path(cap_path).resolve())
        overrides, cap_sha = load_capability_overrides_with_sha256(args.capability_overrides_path)
        args.capabilities = effective_capabilities(overrides)
        args.capability_overrides_sha256 = cap_sha
    else:
        args.capability_overrides_path = None
    if recorded is not None:
        check_routing_identity(args, saved)


def make_client(args: argparse.Namespace) -> Optional[LLMClient]:
    """Build the legacy Gemini path or a provider client governed by the free-only routers."""
    from tools.llm_infra.gemini_config import merged_settings, state_path
    from tools.llm_infra.model_capabilities_v1 import effective_capabilities
    from tools.llm_infra.pipeline_clients import build_adapter, configured_secrets
    from tools.llm_infra.quota_state import QuotaStateStore
    from tools.llm_infra.telemetry import DEFAULT_TELEMETRY, Telemetry
    from tools.llm_infra.unified_router import ObservedGeminiClient, UnifiedLLMClient
    from tools.story_extraction.gemini_key_pool_v1 import GeminiConfigError
    from tools.story_pipeline.llm import GeminiLLMClient

    secrets = ()
    try:
        if not hasattr(args, "routing_policy"):
            prepare_routing(args)
        settings = merged_settings(args.dotenv)
        secrets = configured_secrets(settings)
        path = state_path(settings)
        telemetry = Telemetry(settings.get("LLM_TELEMETRY_PATH") or DEFAULT_TELEMETRY, secrets=secrets)
        if args.provider == "gemini":
            client = GeminiLLMClient(args.model, dotenv_path=args.dotenv, temperature=args.temperature,
                                     quota_state_path=path, environ=settings, enable_resilience=not args.locked)
            return client if args.locked else ObservedGeminiClient(client, telemetry)
        if any(secret in str(path) for secret in secrets):
            raise GeminiConfigError("Quota state path contains credential material")
        store = QuotaStateStore(path)
        auto = args.provider == "auto"
        policy = args.routing_policy if auto else RoutingPolicy.single_provider(args.provider)
        capabilities = args.capabilities if getattr(args, "capabilities", None) is not None else effective_capabilities()
        adapters = {}
        for provider in PROVIDERS if auto else (args.provider,):
            try:
                adapters[provider] = build_adapter(provider, settings, store, model=args.model,
                                                   temperature=args.temperature, strict=not auto,
                                                   secrets=secrets, capabilities=capabilities)
            except GeminiConfigError:
                if not auto:
                    raise
        return UnifiedLLMClient(policy, adapters, capabilities=capabilities, telemetry=telemetry, provider=args.provider)
    except (GeminiConfigError, ValueError) as exc:
        message = str(exc)
        for secret in secrets:
            message = message.replace(secret, "[REDACTED]")
        print(f"config error: {message}. Run python -m tools.llm_infra.check_config "
              f"and see docs/guides/FREE_LLM_PROVIDER_SETUP.md.", file=sys.stderr)
        return None


def run_options(args: argparse.Namespace) -> Dict[str, Any]:
    """Keyword arguments for `run` taken from the shared command-line options."""
    return {"max_repairs": args.max_repairs, "revision_rounds": args.revision_rounds,
            "revise_severities": [s.strip() for s in args.revise_severities.split(",") if s.strip()],
            "stop_after": args.stop_after, "source_check": not args.no_source_check,
            "source_check_samples": args.source_check_samples, "source_check_chunk": args.source_check_chunk,
            "full_revision_rounds": args.full_revision_rounds, "full_recheck": args.full_recheck,
            "owner_review": args.apply_review, "callbacks": not args.no_callbacks,
            "check_briefs": not args.no_brief_check, "brief_normalization": args.brief_normalization,
            "evidence_mode": getattr(args, "evidence_mode", "legacy"),
            "evidence_cache_dir": getattr(args, "evidence_cache_dir", None),
            "reset_resilience_budget": getattr(args, "reset_resilience_budget", False)}


# Options a resumed run takes from its own manifest unless given again on the command line.
RESUMABLE_OPTIONS = ("no_brief_check", "manifest", "source_root", "chapters", "recap", "memory", "no_memory", "full_revision_rounds",
                     "source_check_samples", "source_check_chunk", "full_recheck", "no_source_check", "profile",
                     "min_words", "max_words", "model", "temperature", "facts", "max_repairs", "revision_rounds",
                     "revise_severities", "stop_after", "no_callbacks", "brief_normalization",
                     "evidence_mode", "evidence_cache_dir", *ROUTING_OPTIONS)


def invocation_of(args: argparse.Namespace) -> Dict[str, Any]:
    return {key: getattr(args, key) for key in RESUMABLE_OPTIONS if hasattr(args, key)
            and not (getattr(args, "locked", False)
                     and key in (*ROUTING_OPTIONS, "brief_normalization", "evidence_mode", "evidence_cache_dir"))}


def given_options(parser: argparse.ArgumentParser, argv: Optional[List[str]]) -> Set[str]:
    """The options actually typed on the command line (not filled from defaults)."""
    for action in parser._actions:
        action.default = argparse.SUPPRESS
    return set(vars(parser.parse_args(argv)))


def _legacy_invocation(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """What a run made before invocations were recorded can still tell about its options."""
    chapters = manifest["scope"]["chapters"]
    settings = manifest.get("settings", {})
    client = manifest.get("client", "")
    out: Dict[str, Any] = {"chapters": f"{chapters[0]}-{chapters[-1]}",
                           "recap": bool(manifest.get("background_chapters")),
                           "min_words": manifest["profile"].get("min_words"),
                           "max_words": manifest["profile"].get("max_words")}
    if client.startswith("gemini:"):
        out["model"] = client.split(":", 1)[1]
    if settings:
        out.update(max_repairs=settings["max_repairs"], revision_rounds=settings["revision_rounds"],
                   revise_severities=",".join(settings["revise_severities"]), stop_after=settings["stop_after"],
                   no_source_check=not settings.get("source_check", True),
                   source_check_samples=settings.get("source_check_samples", 2),
                   # Runs before grouping checked the whole script in one call.
                   source_check_chunk=settings.get("source_check_chunk", 0),
                   full_revision_rounds=settings.get("full_revision_rounds", 1),
                   full_recheck=settings.get("full_recheck", False))
    return out


def restore_invocation(args: argparse.Namespace, given: Set[str], run_dir: Path) -> List[str]:
    """Fill the options a resumed run was started with, except those given again; returns
    the names restored. A resume with other check settings would redo stages it has saved."""
    manifest = read_run_manifest(run_dir)
    recorded = (manifest.get("invocation") or _legacy_invocation(manifest)) if manifest is not None else {}
    if manifest is not None:
        recorded = recorded | {
            "brief_normalization": saved_brief_normalization(manifest) is not None,
            "evidence_mode": saved_evidence_mode(manifest),
        }
    restored = []
    for key, value in recorded.items():
        if key in RESUMABLE_OPTIONS and key not in ROUTING_OPTIONS and key not in given and getattr(args, key, value) != value:
            setattr(args, key, value)
            restored.append(key)
    prepare_routing(args, run_dir, manifest)
    check_brief_normalization(args.brief_normalization, args.locked, previous=manifest or {})
    check_evidence_mode(getattr(args, "evidence_mode", "legacy"), args.locked)
    return restored


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.resume:
            restored = restore_invocation(args, given_options(build_parser(), argv), Path(args.resume))
            if restored:
                print(f"resume: using the run's own {', '.join(restored)}", flush=True)
        else:
            prepare_routing(args, Path(args.out) if args.out else None)
            check_brief_normalization(args.brief_normalization, args.locked)
            check_evidence_mode(getattr(args, "evidence_mode", "legacy"), args.locked)
    except ValueError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2
    start, end = parse_range(args.chapters)
    scope, background = episode_scope(args.manifest, start, end, args.source_root, args.recap)
    memory = None if args.no_memory else StoryMemory(args.memory, scope.story_id)
    profile = load_profile(args.profile).with_length(args.min_words, args.max_words)
    facts = StoryFacts.load(args.facts) if args.facts else None
    client = make_client(args)
    if client is None:
        return 2

    if args.resume:
        out_dir, resume = Path(args.resume), True
    else:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out_dir = Path(args.out) if args.out else DEFAULT_OUT_ROOT / f"{stamp}_ch{scope.first}-{scope.last}"
        resume = False
    print(f"run dir: {out_dir}", flush=True)
    for warning in layout_warnings([*background, *scope.chapters]):
        print(f"warning: {warning}", flush=True)
    try:
        manifest = run(client, scope, profile, out_dir, facts=facts, resume=resume, background=background,
                       memory=memory, progress=lambda message: print(f"  ... {message}", flush=True),
                       invocation=invocation_of(args), locked=args.locked, **run_options(args))
    except ValueError as exc:
        print(f"run error: {exc}", file=sys.stderr)
        return 2
    status = manifest["status"]
    print(f"status: {STATUS_VI.get(status, status)}  calls: {manifest['model_calls']}  seconds: {manifest['seconds']}")
    for reason in manifest.get("review_reasons", []):
        print(f"  - {reason}")
    if manifest.get("error"):
        print(f"error: {manifest['error']}")
    if (out_dir / "report.md").exists():
        print(f"report: {out_dir / 'report.md'}")
    return 0 if manifest["status"] != "FAILED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
