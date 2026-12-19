"""Offline P1-01 end-to-end storytelling pilot workflow (stdlib-only, zero network calls).

Explicitly separates real working workflow logic, deterministic ``MOCK`` test fixtures,
verified ``REPLAY`` artifacts, manual editorial steps, and ``NOT_EVALUATED`` diagnostics.
Never invokes live LLM providers or opens the real production Studio database.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from tools.story_pipeline.checks import count_words

RUBRIC_WEIGHTS: Tuple[float, ...] = (0.25, 0.20, 0.15, 0.15, 0.10, 0.10, 0.05)
DURATION_TARGETS_AT_200 = {30: 6000, 45: 9000, 60: 12000}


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
        if self.target_duration_min <= 0 or self.wpm <= 0:
            raise ValueError("target_duration_min and wpm must be positive.")


def build_scene_plan(
    scope: EpisodeScope,
    *,
    full_vi_reference_units: Optional[int] = None,
) -> Dict[str, Any]:
    """Step 2: Sequential scene plan with 180-220 wpm duration range & honest compression."""
    target_units = DURATION_TARGETS_AT_200.get(scope.target_duration_min, scope.target_duration_min * scope.wpm)
    min_min = round(target_units / 220.0, 1)
    max_min = round(target_units / 180.0, 1)
    compression_pct: Any = "UNKNOWN"
    conflict_warning: Optional[str] = None
    if full_vi_reference_units is not None and full_vi_reference_units > 0:
        compression_pct = round(100.0 * target_units / full_vi_reference_units, 1)
        if compression_pct > 75.0:
            conflict_warning = (
                f"Target {target_units} units exceeds 75% of reference ({full_vi_reference_units}); "
                "expand chapter scope rather than padding."
            )
        elif compression_pct < 30.0:
            conflict_warning = (
                f"Target {target_units} units is below 30% of reference ({full_vi_reference_units}); "
                "narrow chapter scope to preserve causality."
            )
    return {
        "story_id": scope.story_id,
        "chapters": list(range(scope.chapter_start, scope.chapter_end + 1)),
        "target_duration_min": scope.target_duration_min,
        "wpm_default": scope.wpm,
        "target_units": target_units,
        "est_duration_range_180_220_min": [min_min, max_min],
        "target_compression_pct": 50.0,
        "measured_compression_vs_vi_ref_pct": compression_pct,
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
    """In-memory + disk-backed offline pilot session enforcing MOCK/REPLAY provenance & stale review."""

    scope: EpisodeScope
    mode: str  # "MOCK" or "REPLAY"
    sections: List[Dict[str, Any]]
    source_binding_verified: bool
    revision: int = 1
    unresolved_critical_high: List[Dict[str, Any]] = field(default_factory=list)
    owner_review: Dict[str, Any] = field(default_factory=lambda: {"status": "NOT_REVIEWED", "weighted_total": None, "decision": "UNDECIDED"})
    review_stale: bool = False
    provider_dispatch_count: int = 0

    def __post_init__(self) -> None:
        if self.mode not in {"MOCK", "REPLAY"}:
            raise ValueError("Offline pilot mode must be strictly 'MOCK' or 'REPLAY'.")
        if not self.sections:
            raise ValueError("Script sections must be non-empty.")

    def full_text(self) -> str:
        return "\n\n".join(str(s.get("text", "")).strip() for s in self.sections)

    def content_sha256(self) -> str:
        return hashlib.sha256(self.full_text().encode("utf-8")).hexdigest()

    def inspect_diagnostics(self) -> Dict[str, Any]:
        """Step 5: Deterministic length/duration diagnostics separating verified vs NOT_EVALUATED."""
        txt = self.full_text()
        units = count_words(txt)
        est_min = round(units / float(self.scope.wpm), 1)
        warnings: List[str] = []
        target = DURATION_TARGETS_AT_200.get(self.scope.target_duration_min, self.scope.target_duration_min * self.scope.wpm)
        if units < target * 0.70:
            warnings.append(f"SHORT_DURATION_WARNING: {units} units (~{est_min}m) is far below {self.scope.target_duration_min}m target ({target} units).")
        return {
            "mode": self.mode,
            "revision": self.revision,
            "units": units,
            "est_minutes_at_wpm": est_min,
            "warnings": warnings,
            "unresolved_critical_high_count": len(self.unresolved_critical_high),
            "judge_status": "NOT_EVALUATED_OFFLINE_PENDING_REVIEWER",
            "provider_dispatch_count": self.provider_dispatch_count,
        }

    def edit_beat(self, beat_index: int, new_text: str, *, resolved_finding_ids: Sequence[str] = ()) -> Dict[str, Any]:
        """Step 6: Targeted beat edit with diff preview and automatic stale-review invalidation."""
        if beat_index < 0 or beat_index >= len(self.sections):
            raise IndexError(f"beat_index {beat_index} out of range.")
        old_text = str(self.sections[beat_index].get("text", ""))
        diff_str = compute_unified_diff(old_text, new_text, label=str(self.sections[beat_index].get("beat_id", f"B{beat_index+1}")))
        self.sections[beat_index]["text"] = new_text
        self.revision += 1
        if resolved_finding_ids:
            rset = set(resolved_finding_ids)
            self.unresolved_critical_high = [f for f in self.unresolved_critical_high if f.get("id") not in rset]
        if self.owner_review.get("status") == "REVIEWED":
            self.review_stale = True
            self.owner_review["status"] = "STALE_AFTER_EDIT"
        return {"revision": self.revision, "diff": diff_str, "review_stale": self.review_stale}

    def submit_owner_review(self, scores: Sequence[Optional[float]], decision: str = "UNDECIDED") -> Dict[str, Any]:
        if decision not in {"UNDECIDED", "APPROVE", "REVISE", "REJECT"}:
            raise ValueError(f"Invalid decision: {decision!r}")
        res = score_owner_rubric(scores)
        res["decision"] = decision
        self.owner_review = res
        self.review_stale = False
        return res

    def export_package(self, out_dir: Path, *, approved_export: bool = False) -> Dict[str, Any]:
        """Step 8: Export UTF-8 TXT, Script/v0 JSON, QA report, and Voice handoff sidecar."""
        if approved_export:
            if not self.source_binding_verified:
                raise ValueError("Blocked approved export: source binding not verified.")
            if self.unresolved_critical_high:
                raise ValueError("Blocked approved export: unresolved Critical/High findings remain.")
            if self.review_stale or self.owner_review.get("status") != "REVIEWED" or self.owner_review.get("decision") != "APPROVE":
                raise ValueError("Blocked approved export: requires fresh REVIEWED + APPROVE owner sign-off.")

        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        review_tag = "APPROVED" if approved_export else "DRAFT"
        full_txt = self.full_text()
        sha = self.content_sha256()

        txt_path = out_dir / f"script_r{self.revision}_{review_tag.lower()}.txt"
        txt_path.write_text(full_txt + "\n", encoding="utf-8")

        script_v0 = {"schema_version": "script/v0", "mode": self.mode, "revision": self.revision, "sections": self.sections}
        json_path = out_dir / f"script_r{self.revision}_{review_tag.lower()}.json"
        json_path.write_text(json.dumps(script_v0, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        segments = []
        for idx, sec in enumerate(self.sections, 1):
            stxt = str(sec.get("text", "")).strip()
            segments.append({
                "order": idx,
                "beat_id": sec.get("beat_id", f"B{idx}"),
                "text": stxt,
                "speaker": sec.get("speaker", "NARRATOR"),
                "pause_ms_proposed": 350,
                "pronunciation_hints_proposed": [],
                "source_refs": sec.get("source_refs", []),
                "est_duration_sec": round(count_words(stxt) * 60.0 / float(self.scope.wpm), 1),
            })

        # Verify segment concatenation reproduces exact narration text
        reconstructed = "\n\n".join(seg["text"] for seg in segments)
        if reconstructed != full_txt:
            raise RuntimeError("Segment concatenation mismatch against exported narration text.")

        sidecar = {
            "schema": "p1_voice_handoff_sidecar/v0_proposal",
            "guidance_status": "PROPOSED_LOCAL_ONLY",
            "mode": self.mode,
            "review_status": review_tag,
            "story_id": self.scope.story_id,
            "episode_id": f"s{self.scope.season}_e{self.scope.episode}",
            "revision": self.revision,
            "content_sha256": sha,
            "language": self.scope.language,
            "narrator": "yuna_single_narrator",
            "segments": segments,
            "est_total_minutes": round(count_words(full_txt) / float(self.scope.wpm), 1),
            "audio_generated": False,
        }
        sidecar_path = out_dir / f"voice_handoff_r{self.revision}_{review_tag.lower()}.json"
        sidecar_path.write_text(json.dumps(sidecar, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        return {
            "review_tag": review_tag,
            "content_sha256": sha,
            "txt_path": str(txt_path),
            "json_path": str(json_path),
            "sidecar_path": str(sidecar_path),
            "segment_count": len(segments),
            "provider_dispatch_count": self.provider_dispatch_count,
        }
