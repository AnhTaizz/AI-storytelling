"""Offline P1-01/P1-02 end-to-end storytelling pilot workflow (stdlib-only, zero network calls).

Explicitly separates real working workflow logic, deterministic ``MOCK`` test fixtures,
verified ``REPLAY`` artifacts, manual editorial steps, and ``NOT_EVALUATED`` diagnostics.
Never invokes live LLM providers or opens the real production Studio database.
"""

from __future__ import annotations

import copy
import difflib
import hashlib
import json
import math
import os
import re
import shutil
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from tools.story_pipeline.checks import count_words

RUBRIC_WEIGHTS: Tuple[float, ...] = (0.25, 0.20, 0.15, 0.15, 0.10, 0.10, 0.05)
CONTENT_HASH_VERSION = "v1"
_WINDOWS_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


class RevisionConflictError(ValueError):
    """Raised when an edit specifies an outdated expected_revision."""


def _validate_positive_number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite positive number, got {value!r}.")
    fval = float(value)
    if not math.isfinite(fval) or fval <= 0.0:
        raise ValueError(f"{name} must be a finite positive number, got {value!r}.")
    return fval


def compute_target_units(duration_minutes: float, wpm: float = 200) -> int:
    """Unified duration-to-units calculation: duration_minutes * wpm."""
    dur = _validate_positive_number(duration_minutes, "duration_minutes")
    rate = _validate_positive_number(wpm, "wpm")
    return int(round(dur * rate))


def normalize_narration_text(text: str) -> str:
    """Canonical newline/whitespace normalization for versioned content hashing."""
    normalized = str(text).replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip() for line in normalized.split("\n")).strip()


def compute_normalized_content_hash(sections: Sequence[Dict[str, Any]]) -> str:
    """Return versioned content hash ``v1:<sha256>`` over normalized section texts."""
    joined = "\n\n".join(normalize_narration_text(s.get("text", "")) for s in sections)
    digest = hashlib.sha256(joined.encode("utf-8")).hexdigest()
    return f"{CONTENT_HASH_VERSION}:{digest}"


def compute_source_refs_hash(sections: Sequence[Dict[str, Any]]) -> str:
    """Return deterministic SHA-256 over beat source_refs bindings."""
    payload = [
        {"beat_id": str(s.get("beat_id", f"B{idx}")), "source_refs": list(s.get("source_refs", []))}
        for idx, s in enumerate(sections, 1)
    ]
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _safe_slug(name: str, fallback: str = "story") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", str(name).strip()).strip("._-")
    if not cleaned or cleaned.upper() in _WINDOWS_RESERVED_NAMES:
        cleaned = fallback
    return cleaned[:64]


def _check_no_reparse_ancestors(path: Path) -> None:
    cur = path.resolve() if path.exists() else path.parent
    for candidate in [path, *path.parents]:
        if candidate.exists() and candidate.is_symlink():
            raise ValueError(f"Symlink/reparse path is not allowed: {candidate}")
    _ = cur


@dataclass(frozen=True)
class EpisodeScope:
    story_id: str
    season: int
    episode: int
    source_id: str
    chapter_start: int
    chapter_end: int
    available_chapters: Tuple[int, ...]
    cutoff_chapter: int
    language: str = "vi"
    profile: str = "romcom"
    target_duration_min: int = 30
    wpm: int = 200

    def __post_init__(self) -> None:
        if not self.story_id.strip() or not self.source_id.strip():
            raise ValueError("story_id and source_id must be non-empty.")
        if self.chapter_start <= 0 or self.chapter_end < self.chapter_start:
            raise ValueError("Invalid or reversed chapter range.")
        if self.chapter_end > self.cutoff_chapter:
            raise ValueError("Chapter range exceeds strict spoiler cutoff.")
        avail = set(self.available_chapters)
        missing = [c for c in range(self.chapter_start, self.chapter_end + 1) if c not in avail]
        if missing:
            raise ValueError(f"Missing chapters in pinned source: {missing}")
        _validate_positive_number(self.target_duration_min, "target_duration_min")
        _validate_positive_number(self.wpm, "wpm")


def build_scene_plan(
    scope: EpisodeScope,
    *,
    full_vi_reference_units: Optional[int] = None,
    actual_units: Optional[int] = None,
) -> Dict[str, Any]:
    """Step 2: Sequential scene plan with unified target_units & honest compression metrics."""
    target_units = compute_target_units(scope.target_duration_min, scope.wpm)
    min_min = round(target_units / 220.0, 1)
    max_min = round(target_units / 180.0, 1)
    planned_compression_pct: Any = "UNKNOWN"
    actual_compression_pct: Any = "UNKNOWN"
    conflict_warning: Optional[str] = None
    if full_vi_reference_units is not None:
        ref_val = _validate_positive_number(full_vi_reference_units, "full_vi_reference_units")
        planned_compression_pct = round(100.0 * target_units / ref_val, 2)
        if actual_units is not None:
            act_val = _validate_positive_number(actual_units, "actual_units")
            actual_compression_pct = round(100.0 * act_val / ref_val, 2)
        if planned_compression_pct > 75.0:
            conflict_warning = (
                f"Target {target_units} units exceeds 75% of reference ({int(ref_val)}); "
                "expand chapter scope rather than padding."
            )
        elif planned_compression_pct < 30.0:
            conflict_warning = (
                f"Target {target_units} units is below 30% of reference ({int(ref_val)}); "
                "narrow chapter scope to preserve causality."
            )
    return {
        "story_id": scope.story_id,
        "chapters": list(range(scope.chapter_start, scope.chapter_end + 1)),
        "target_duration_min": scope.target_duration_min,
        "wpm": scope.wpm,
        "wpm_default": scope.wpm,
        "target_units": target_units,
        "est_duration_range_180_220_min": [min_min, max_min],
        "planned_compression_pct": planned_compression_pct,
        "actual_compression_pct": actual_compression_pct,
        "measured_compression_vs_vi_ref_pct": planned_compression_pct,
        "conflict_warning": conflict_warning,
    }


def score_owner_rubric(scores: Sequence[Optional[float]]) -> Dict[str, Any]:
    """Step 7: Exact 7-criterion rubric. Blank != 0; weighted total ONLY when all 7 entered."""
    if len(scores) != 7:
        raise ValueError("Exactly 7 rubric slots are required.")
    parsed: List[Optional[float]] = []
    for val in scores:
        if val is None or val == "":
            parsed.append(None)
        else:
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                raise ValueError(f"Invalid score type: {val!r}")
            f = float(val)
            if not math.isfinite(f) or f < 0.0 or f > 10.0:
                raise ValueError(f"Score out of range [0, 10]: {val!r}")
            parsed.append(f)

    filled = [v for v in parsed if v is not None]
    if not filled:
        return {"status": "NOT_REVIEWED", "weighted_total": None, "scores": parsed}
    if len(filled) < 7:
        return {"status": "IN_PROGRESS", "weighted_total": None, "scores": parsed}
    total = round(sum(v * w for v, w in zip(filled, RUBRIC_WEIGHTS)), 2)
    return {"status": "REVIEWED", "weighted_total": total, "scores": parsed}


def compute_unified_diff(old_text: str, new_text: str, label: str = "beat") -> str:
    return "".join(
        difflib.unified_diff(
            old_text.splitlines(keepends=True),
            new_text.splitlines(keepends=True),
            fromfile=f"{label}_before",
            tofile=f"{label}_after",
        )
    )


@dataclass
class PilotSession:
    """Offline pilot session enforcing defensive snapshots, review binding & atomic export."""

    scope: EpisodeScope
    mode: str  # "MOCK" or "REPLAY"
    sections: List[Dict[str, Any]]
    source_binding_verified: bool
    revision: int = 1
    unresolved_critical_high: List[Dict[str, Any]] = field(default_factory=list)
    owner_review: Dict[str, Any] = field(
        default_factory=lambda: {"status": "NOT_REVIEWED", "weighted_total": None, "decision": "UNDECIDED", "binding": None}
    )
    review_stale: bool = False
    provider_dispatch_count: int = 0
    revision_history: List[Dict[str, Any]] = field(default_factory=list)
    review_history: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.mode not in {"MOCK", "REPLAY"}:
            raise ValueError("Offline pilot mode must be strictly 'MOCK' or 'REPLAY'.")
        if not self.sections:
            raise ValueError("Script sections must be non-empty.")
        # Defensive deep copy so external caller mutations cannot corrupt session state
        self.sections = copy.deepcopy(self.sections)
        self.unresolved_critical_high = copy.deepcopy(self.unresolved_critical_high)
        self.owner_review = copy.deepcopy(self.owner_review)
        if not self.revision_history:
            self.revision_history.append(self._make_snapshot("initial"))

    def _make_snapshot(self, note: str) -> Dict[str, Any]:
        return {
            "revision": self.revision,
            "content_hash": self.content_hash(),
            "source_refs_hash": self.source_refs_hash(),
            "sections": copy.deepcopy(self.sections),
            "note": note,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def current_binding(self) -> Dict[str, Any]:
        return {
            "story_id": self.scope.story_id,
            "season": self.scope.season,
            "episode": self.scope.episode,
            "revision": self.revision,
            "content_hash": self.content_hash(),
            "source_refs_hash": self.source_refs_hash(),
        }

    def full_text(self) -> str:
        return "\n\n".join(normalize_narration_text(s.get("text", "")) for s in self.sections)

    def content_hash(self) -> str:
        return compute_normalized_content_hash(self.sections)

    def content_sha256(self) -> str:
        return self.content_hash().split(":", 1)[1]

    def source_refs_hash(self) -> str:
        return compute_source_refs_hash(self.sections)

    def inspect_diagnostics(self, *, full_vi_reference_units: Optional[int] = None) -> Dict[str, Any]:
        """Step 5: Deterministic length/duration diagnostics separating verified vs NOT_EVALUATED."""
        txt = self.full_text()
        units = count_words(txt)
        est_min = round(units / float(self.scope.wpm), 1)
        warnings: List[str] = []
        target = compute_target_units(self.scope.target_duration_min, self.scope.wpm)
        if units < target * 0.70:
            warnings.append(
                f"SHORT_DURATION_WARNING: {units} units (~{est_min}m) is far below "
                f"{self.scope.target_duration_min}m target ({target} units at {self.scope.wpm} wpm)."
            )
        actual_comp: Any = "UNKNOWN"
        if full_vi_reference_units is not None:
            ref_val = _validate_positive_number(full_vi_reference_units, "full_vi_reference_units")
            actual_comp = round(100.0 * units / ref_val, 2)
        return {
            "mode": self.mode,
            "revision": self.revision,
            "content_hash": self.content_hash(),
            "units": units,
            "target_units": target,
            "est_minutes_at_wpm": est_min,
            "actual_compression_pct": actual_comp,
            "warnings": warnings,
            "unresolved_critical_high_count": len(self.unresolved_critical_high),
            "judge_status": "NOT_EVALUATED_OFFLINE_PENDING_REVIEWER",
            "provider_dispatch_count": self.provider_dispatch_count,
        }

    def edit_beat(
        self,
        beat_index: int,
        new_text: str,
        *,
        expected_revision: Optional[int] = None,
        resolved_finding_ids: Sequence[str] = (),
        resolution_note: str = "",
    ) -> Dict[str, Any]:
        """Step 6: Targeted beat edit with optimistic revision check & stale-review invalidation."""
        if expected_revision is not None and expected_revision != self.revision:
            raise RevisionConflictError(
                f"Revision conflict: expected revision {expected_revision}, current is {self.revision}."
            )
        if beat_index < 0 or beat_index >= len(self.sections):
            raise IndexError(f"beat_index {beat_index} out of range.")
        if resolved_finding_ids and not str(resolution_note).strip():
            raise ValueError("An explicit non-empty resolution_note is required to resolve findings.")
        old_text = str(self.sections[beat_index].get("text", ""))
        diff_str = compute_unified_diff(
            old_text, new_text, label=str(self.sections[beat_index].get("beat_id", f"B{beat_index+1}"))
        )
        self.sections[beat_index]["text"] = str(new_text)
        self.revision += 1
        if resolved_finding_ids:
            rset = set(resolved_finding_ids)
            self.unresolved_critical_high = [f for f in self.unresolved_critical_high if f.get("id") not in rset]
        if self.owner_review.get("status") == "REVIEWED":
            self.review_stale = True
            self.owner_review["status"] = "STALE_AFTER_EDIT"
        self.revision_history.append(self._make_snapshot(resolution_note.strip() or f"edit_beat_{beat_index}"))
        return {
            "revision": self.revision,
            "content_hash": self.content_hash(),
            "diff": diff_str,
            "review_stale": self.review_stale,
        }

    def submit_owner_review(self, scores: Sequence[Optional[float]], decision: str = "UNDECIDED") -> Dict[str, Any]:
        if decision not in {"UNDECIDED", "APPROVE", "REVISE", "REJECT"}:
            raise ValueError(f"Invalid decision: {decision!r}")
        res = score_owner_rubric(scores)
        res["decision"] = decision
        res["binding"] = self.current_binding()
        res["timestamp"] = datetime.now(timezone.utc).isoformat()
        self.owner_review = copy.deepcopy(res)
        self.review_stale = False
        self.review_history.append(copy.deepcopy(res))
        return copy.deepcopy(res)

    def _verify_approved_binding(self) -> None:
        if not self.source_binding_verified:
            raise ValueError("Blocked approved export: source binding not verified.")
        if self.unresolved_critical_high:
            raise ValueError("Blocked approved export: unresolved Critical/High findings remain.")
        if self.review_stale or self.owner_review.get("status") != "REVIEWED" or self.owner_review.get("decision") != "APPROVE":
            raise ValueError("Blocked approved export: requires fresh REVIEWED + APPROVE owner sign-off.")
        if self.owner_review.get("binding") != self.current_binding():
            raise ValueError("Blocked approved export: owner review binding does not match current content/revision.")

    def export_package(self, out_dir: Path, *, approved_export: bool = False) -> Dict[str, Any]:
        """Step 8: Collision-safe atomic staged export with raw byte & normalized hashes."""
        if approved_export:
            self._verify_approved_binding()

        out_root = Path(out_dir)
        _check_no_reparse_ancestors(out_root)
        out_root.mkdir(parents=True, exist_ok=True)

        review_tag = "APPROVED" if approved_export else "DRAFT"
        export_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:8]}"
        safe_story = _safe_slug(self.scope.story_id)
        pkg_name = f"{safe_story}_s{self.scope.season}_e{self.scope.episode}_r{self.revision}_{review_tag.lower()}_{export_id}"
        staging_dir = out_root / f".staging_{export_id}"
        final_dir = out_root / pkg_name
        if final_dir.exists():
            raise FileExistsError(f"Export destination already exists: {final_dir}")

        full_txt = self.full_text()
        norm_hash = self.content_hash()
        txt_bytes = (full_txt + "\n").encode("utf-8")
        txt_bytes_sha = hashlib.sha256(txt_bytes).hexdigest()

        segments = []
        for idx, sec in enumerate(self.sections, 1):
            stxt = normalize_narration_text(sec.get("text", ""))
            segments.append({
                "order": idx,
                "beat_id": sec.get("beat_id", f"B{idx}"),
                "text": stxt,
                "speaker": sec.get("speaker", "NARRATOR"),
                "pause_ms_proposed": 350,
                "pronunciation_hints_proposed": [],
                "source_refs": list(sec.get("source_refs", [])),
                "est_duration_sec": round(count_words(stxt) * 60.0 / float(self.scope.wpm), 1),
            })

        reconstructed = "\n\n".join(seg["text"] for seg in segments)
        if reconstructed != full_txt:
            raise RuntimeError("Segment concatenation mismatch against exported narration text.")

        staging_dir.mkdir(parents=True, exist_ok=False)
        try:
            txt_name = f"script_r{self.revision}_{review_tag.lower()}.txt"
            json_name = f"script_r{self.revision}_{review_tag.lower()}.json"
            sidecar_name = f"voice_handoff_r{self.revision}_{review_tag.lower()}.json"
            manifest_name = "export_manifest.json"

            (staging_dir / txt_name).write_bytes(txt_bytes)

            script_v0 = {
                "schema_version": "script/v0",
                "mode": self.mode,
                "revision": self.revision,
                "normalized_content_sha256": norm_hash,
                "sections": copy.deepcopy(self.sections),
            }
            json_bytes = (json.dumps(script_v0, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
            (staging_dir / json_name).write_bytes(json_bytes)

            sidecar = {
                "schema": "p1_voice_handoff_sidecar/v0_proposal",
                "guidance_status": "PROPOSED_LOCAL_ONLY",
                "export_id": export_id,
                "mode": self.mode,
                "review_status": review_tag,
                "story_id": self.scope.story_id,
                "episode_id": f"s{self.scope.season}_e{self.scope.episode}",
                "revision": self.revision,
                "txt_bytes_sha256": txt_bytes_sha,
                "normalized_content_sha256": norm_hash,
                "content_sha256": txt_bytes_sha,
                "language": self.scope.language,
                "narrator": "yuna_single_narrator",
                "segments": segments,
                "est_total_minutes": round(count_words(full_txt) / float(self.scope.wpm), 1),
                "audio_generated": False,
            }
            sidecar_bytes = (json.dumps(sidecar, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
            (staging_dir / sidecar_name).write_bytes(sidecar_bytes)

            manifest = {
                "schema": "p1_export_manifest/v1",
                "export_id": export_id,
                "package_dir": pkg_name,
                "review_tag": review_tag,
                "mode": self.mode,
                "revision": self.revision,
                "txt_bytes_sha256": txt_bytes_sha,
                "normalized_content_sha256": norm_hash,
                "files": {
                    txt_name: {"sha256": txt_bytes_sha, "bytes": len(txt_bytes)},
                    json_name: {"sha256": hashlib.sha256(json_bytes).hexdigest(), "bytes": len(json_bytes)},
                    sidecar_name: {"sha256": hashlib.sha256(sidecar_bytes).hexdigest(), "bytes": len(sidecar_bytes)},
                },
            }
            (staging_dir / manifest_name).write_text(
                json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            os.replace(staging_dir, final_dir)
        except BaseException:
            if staging_dir.exists():
                shutil.rmtree(staging_dir, ignore_errors=True)
            raise

        return {
            "export_id": export_id,
            "package_dir": str(final_dir),
            "review_tag": review_tag,
            "txt_bytes_sha256": txt_bytes_sha,
            "normalized_content_sha256": norm_hash,
            "content_sha256": txt_bytes_sha,
            "txt_path": str(final_dir / txt_name),
            "json_path": str(final_dir / json_name),
            "sidecar_path": str(final_dir / sidecar_name),
            "manifest_path": str(final_dir / manifest_name),
            "segment_count": len(segments),
            "provider_dispatch_count": self.provider_dispatch_count,
        }
