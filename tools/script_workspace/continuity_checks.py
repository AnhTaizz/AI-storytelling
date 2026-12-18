"""Deterministic long-form segment boundary and thirds continuity diagnostics.

Inspects Script/v0 drafts for repeated bio introductions at segment boundaries,
sharp dialogue drops across thirds, and abrupt beat-level length imbalances.
Pure standard library; no model calls.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Sequence

from tools.story_pipeline.checks import count_words

_QUOTE_RE = re.compile(r'[“"]([^”"\n]+)[”"]')
_BIO_INTRO_RE = re.compile(
    r"\b(học sinh năm nhất|tiểu thư|công chúa lạnh lùng|kế toán hội học sinh|thư ký hội học sinh)\b",
    re.I,
)


def _dialogue_pct(text: str) -> float:
    total = count_words(text)
    if total == 0:
        return 0.0
    quoted = sum(count_words(m.group(1)) for m in _QUOTE_RE.finditer(text))
    return round(100.0 * quoted / total, 2)


def thirds_continuity_profile(sections: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Compare first, middle, and final thirds for length and dialogue degradation."""
    n = len(sections)
    if n < 3:
        raise ValueError("At least 3 sections are required for thirds continuity analysis.")
    c1 = max(1, n // 3)
    c2 = max(c1 + 1, (2 * n) // 3)
    buckets = {
        "first_third": sections[:c1],
        "middle_third": sections[c1:c2],
        "final_third": sections[c2:],
    }
    profile: Dict[str, Any] = {}
    for label, group in buckets.items():
        combined = "\n\n".join(str(sec.get("text", "")).strip() for sec in group)
        profile[label] = {
            "beat_count": len(group),
            "units": count_words(combined),
            "dialogue_pct": _dialogue_pct(combined),
        }
    drop = round(profile["first_third"]["dialogue_pct"] - profile["final_third"]["dialogue_pct"], 2)
    profile["final_third_dialogue_drop_pct"] = drop
    profile["dialogue_degradation_flag"] = drop >= 10.0
    return profile


def inspect_segment_boundaries(
    sections: Sequence[Dict[str, Any]],
    boundary_indices: Iterable[int],
) -> List[Dict[str, Any]]:
    """Inspect explicit segment seam indices (0-based index of first beat of new segment)."""
    findings: List[Dict[str, Any]] = []
    n = len(sections)
    for idx in boundary_indices:
        if idx <= 0 or idx >= n:
            raise ValueError(f"Boundary index {idx} out of valid range 1..{n - 1}.")
        prev_sec = sections[idx - 1]
        next_sec = sections[idx]
        prev_text = str(prev_sec.get("text", "")).strip()
        next_text = str(next_sec.get("text", "")).strip()
        intro_hits = _BIO_INTRO_RE.findall(next_text[:350])
        prev_tail = prev_text[-120:] if len(prev_text) > 120 else prev_text
        next_head = next_text[:120] if len(next_text) > 120 else next_text
        findings.append(
            {
                "boundary_index": idx,
                "prev_beat_id": prev_sec.get("beat_id", ""),
                "next_beat_id": next_sec.get("beat_id", ""),
                "repeated_bio_intro_hits": intro_hits,
                "has_repeated_bio_intro": bool(intro_hits),
                "prev_tail_excerpt": prev_tail,
                "next_head_excerpt": next_head,
            }
        )
    return findings
