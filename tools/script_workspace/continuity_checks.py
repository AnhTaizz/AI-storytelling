"""Deterministic long-form segment boundary and thirds continuity diagnostics.

Provides honest heuristic screening (NOT semantic certainty) for:
1. Beat-based AND length-weighted thirds dialogue/length profiles with explicit
   percentage-point (pp) and relative percentage (%) change plus quotation
   formatting sensitivity.
2. Prior-context-aware segment boundary screening comparing preceding narrative
   context against new segment openings using normalized text, aliases,
   attributes, token overlap, and configurable patterns.
3. Optional structured chronological/transition/knowledge diagnostics that
   explicitly return ``NOT_EVALUATED`` when structured evidence is absent.

Pure standard library; no model calls.
"""

from __future__ import annotations

import re
import statistics
import unicodedata
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from tools.story_pipeline.checks import count_words

_QUOTE_STANDARD_RE = re.compile(r'[“"]([^”"\n]+)[”"]')
_QUOTE_GUILLEMET_RE = re.compile(r"«([^»\n]+)»")
_QUOTE_DASH_RE = re.compile(r"(?:^|\n)\s*[—–-]\s+([^\n]+)")

DEFAULT_BIO_PATTERNS: Tuple[str, ...] = (
    r"\bhọc sinh năm nhất\b",
    r"\btiểu thư\b",
    r"\bcông chúa lạnh lùng\b",
    r"\bkế toán hội học sinh\b",
    r"\bthư ký hội học sinh\b",
    r"\bnữ sinh năm nhất\b",
    r"\bcon gái nhà\b",
)

DEFAULT_TITLE_PATTERNS: Tuple[str, ...] = (
    r"\bhội trưởng\b",
    r"\bphó hội trưởng\b",
    r"\bthư ký\b",
    r"\bkế toán\b",
    r"\blớp trưởng\b",
)

DEFAULT_REMINDER_CUES: Tuple[str, ...] = (
    r"\bnhư đã biết\b",
    r"\bnhư trước đó\b",
    r"\blại một lần nữa\b",
    r"\bvốn dĩ\b",
    r"\bvẫn như mọi khi\b",
)

_OPENING_FORMULA_RE = re.compile(r"^([^.!?,\n]{4,40})")
_WORD_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)


def _normalize_text(text: str) -> str:
    nfc = unicodedata.normalize("NFC", text or "")
    return re.sub(r"\s+", " ", nfc).strip().casefold()


def _content_tokens(text: str) -> Set[str]:
    norm = _normalize_text(text)
    return {t for t in _WORD_TOKEN_RE.findall(norm) if len(t) >= 2}


def _quote_spans(text: str) -> List[Tuple[int, int, str]]:
    spans: List[Tuple[int, int, str]] = []
    for m in _QUOTE_STANDARD_RE.finditer(text):
        spans.append((m.start(), m.end(), m.group(1)))
    for m in _QUOTE_GUILLEMET_RE.finditer(text):
        spans.append((m.start(), m.end(), m.group(1)))
    return spans


def _dialogue_pct(text: str, *, include_guillemets: bool = True, include_dash: bool = False) -> float:
    total = count_words(text)
    if total == 0:
        return 0.0
    quoted = sum(count_words(m.group(1)) for m in _QUOTE_STANDARD_RE.finditer(text))
    if include_guillemets:
        quoted += sum(count_words(m.group(1)) for m in _QUOTE_GUILLEMET_RE.finditer(text))
    if include_dash:
        quoted += sum(count_words(m.group(1)) for m in _QUOTE_DASH_RE.finditer(text))
    return round(min(100.0, 100.0 * quoted / total), 2)


def _summarize_third_buckets(buckets: Dict[str, Sequence[Dict[str, Any]]]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for label, group in buckets.items():
        combined = "\n\n".join(str(sec.get("text", "")).strip() for sec in group)
        out[label] = {
            "beat_count": len(group),
            "units": count_words(combined),
            "dialogue_pct": _dialogue_pct(combined),
        }
    first_pct = out["first_third"]["dialogue_pct"]
    final_pct = out["final_third"]["dialogue_pct"]
    drop_pp = round(first_pct - final_pct, 2)
    rel_change_pct: Optional[float] = None
    if first_pct > 0.0:
        rel_change_pct = round(100.0 * (final_pct - first_pct) / first_pct, 2)
    out["final_third_dialogue_drop_pp"] = drop_pp
    out["final_third_dialogue_drop_pct"] = drop_pp  # backward-compatible alias (percentage points)
    out["final_third_dialogue_relative_change_pct"] = rel_change_pct
    out["dialogue_degradation_flag"] = drop_pp >= 10.0
    return out


def _split_length_weighted_thirds(sections: Sequence[Dict[str, Any]]) -> Dict[str, Sequence[Dict[str, Any]]]:
    n = len(sections)
    weights = [count_words(str(sec.get("text", ""))) for sec in sections]
    total = sum(weights)
    if total == 0:
        c1 = max(1, n // 3)
        c2 = max(c1 + 1, (2 * n) // 3)
        return {"first_third": sections[:c1], "middle_third": sections[c1:c2], "final_third": sections[c2:]}

    t1 = total / 3.0
    t2 = (2.0 * total) / 3.0
    cum = 0
    c1 = 1
    c2 = max(2, n - 1)
    found_c1 = False
    for idx, w in enumerate(weights):
        cum += w
        if not found_c1 and cum >= t1 and idx + 1 <= n - 2:
            c1 = idx + 1
            found_c1 = True
        if cum >= t2 and idx + 1 <= n - 1 and idx + 1 > c1:
            c2 = idx + 1
            break
    if c2 <= c1:
        c2 = min(n - 1, c1 + 1)
    return {
        "first_third": sections[:c1],
        "middle_third": sections[c1:c2],
        "final_third": sections[c2:],
    }


def thirds_continuity_profile(sections: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Compare first, middle, and final thirds using both beat-based and length-weighted splits."""
    n = len(sections)
    if n < 3:
        raise ValueError("At least 3 sections are required for thirds continuity analysis.")

    c1 = max(1, n // 3)
    c2 = max(c1 + 1, (2 * n) // 3)
    beat_buckets = {
        "first_third": sections[:c1],
        "middle_third": sections[c1:c2],
        "final_third": sections[c2:],
    }
    beat_profile = _summarize_third_buckets(beat_buckets)
    length_profile = _summarize_third_buckets(_split_length_weighted_thirds(sections))

    per_section: List[Dict[str, Any]] = []
    pcts: List[float] = []
    for i, sec in enumerate(sections):
        txt = str(sec.get("text", "")).strip()
        u = count_words(txt)
        dp = _dialogue_pct(txt)
        pcts.append(dp)
        per_section.append({"index": i, "beat_id": sec.get("beat_id", f"S{i+1}"), "units": u, "dialogue_pct": dp})

    all_text = "\n\n".join(str(sec.get("text", "")).strip() for sec in sections)
    mean_dp = round(statistics.mean(pcts), 2) if pcts else 0.0
    median_dp = round(statistics.median(pcts), 2) if pcts else 0.0
    stdev_dp = round(statistics.stdev(pcts), 2) if len(pcts) >= 2 else 0.0
    outliers = [
        row["beat_id"]
        for row in per_section
        if stdev_dp > 0 and abs(row["dialogue_pct"] - mean_dp) >= 1.5 * stdev_dp
    ]

    result: Dict[str, Any] = dict(beat_profile)
    result["beat_based"] = beat_profile
    result["length_weighted"] = length_profile
    result["per_section_dialogue"] = per_section
    result["dialogue_distribution"] = {
        "mean_pct": mean_dp,
        "median_pct": median_dp,
        "min_pct": min(pcts) if pcts else 0.0,
        "max_pct": max(pcts) if pcts else 0.0,
        "stdev_pct": stdev_dp,
        "outlier_beat_ids": outliers,
    }
    result["quotation_sensitivity"] = {
        "standard_quotes_only_pct": _dialogue_pct(all_text, include_guillemets=False, include_dash=False),
        "standard_and_guillemets_pct": _dialogue_pct(all_text, include_guillemets=True, include_dash=False),
        "with_dash_dialogue_pct": _dialogue_pct(all_text, include_guillemets=True, include_dash=True),
    }
    return result


def _is_inside_quotes(text: str, pos: int) -> bool:
    for start, end, _ in _quote_spans(text):
        if start <= pos < end:
            return True
    return False


def _evaluate_structured_transitions(
    sections: Sequence[Dict[str, Any]],
    boundary_idx: int,
) -> Dict[str, Any]:
    prev_sec = sections[boundary_idx - 1]
    next_sec = sections[boundary_idx]
    prior = sections[:boundary_idx]

    has_meta = any(
        k in sec
        for sec in (prev_sec, next_sec)
        for k in ("location", "time_order", "event_id", "knowledge_disclosed", "knowledge_used")
    )
    if not has_meta:
        return {
            "status": "NOT_EVALUATED",
            "reason": "No structured location/time_order/event_id/knowledge metadata present.",
            "issues": [],
        }

    issues: List[Dict[str, Any]] = []
    if "time_order" in prev_sec and "time_order" in next_sec:
        if next_sec["time_order"] < prev_sec["time_order"]:
            issues.append(
                {
                    "type": "inconsistent_time_sequence",
                    "detail": f"time_order regressed from {prev_sec['time_order']} to {next_sec['time_order']}",
                }
            )

    prior_events = {sec.get("event_id") for sec in prior if sec.get("event_id")}
    if next_sec.get("event_id") and next_sec.get("event_id") in prior_events:
        issues.append({"type": "repeated_event", "detail": f"event_id={next_sec['event_id']} already occurred"})

    if prev_sec.get("location") and next_sec.get("location"):
        if _normalize_text(str(prev_sec["location"])) != _normalize_text(str(next_sec["location"])):
            next_txt = _normalize_text(str(next_sec.get("text", "")))
            loc_norm = _normalize_text(str(next_sec["location"]))
            if loc_norm not in next_txt:
                issues.append(
                    {
                        "type": "missing_location_transition",
                        "detail": f"Location changed {prev_sec['location']} -> {next_sec['location']} without textual cue.",
                    }
                )

    disclosed_so_far: Set[str] = set()
    for sec in prior:
        for k in sec.get("knowledge_disclosed", []) or []:
            disclosed_so_far.add(str(k))
    for k in next_sec.get("knowledge_used", []) or []:
        if str(k) not in disclosed_so_far and str(k) not in (next_sec.get("knowledge_disclosed", []) or []):
            issues.append({"type": "knowledge_before_disclosure", "detail": f"Fact {k!r} used before disclosure."})

    return {"status": "EVALUATED", "reason": "Structured metadata checked.", "issues": issues}


def inspect_segment_boundaries(
    sections: Sequence[Dict[str, Any]],
    boundary_indices: Iterable[int],
    *,
    character_profiles: Optional[Sequence[Dict[str, Any]]] = None,
    bio_patterns: Sequence[str] = DEFAULT_BIO_PATTERNS,
    title_patterns: Sequence[str] = DEFAULT_TITLE_PATTERNS,
    opening_char_window: int = 800,
) -> List[Dict[str, Any]]:
    """Inspect explicit segment seam indices (0-based index of first beat of new segment).

    Compares full prior narrative context against the new segment opening and
    classifies candidate hits honestly as heuristic screening only.
    """
    findings: List[Dict[str, Any]] = []
    n = len(sections)
    compiled_bio = [re.compile(p, re.I) for p in bio_patterns]
    compiled_title = [re.compile(p, re.I) for p in title_patterns]
    compiled_reminder = [re.compile(p, re.I) for p in DEFAULT_REMINDER_CUES]

    for idx in boundary_indices:
        if idx <= 0 or idx >= n:
            raise ValueError(f"Boundary index {idx} out of valid range 1..{n - 1}.")
        prev_sec = sections[idx - 1]
        next_sec = sections[idx]
        prior_text = "\n\n".join(str(sec.get("text", "")).strip() for sec in sections[:idx])
        prior_norm = _normalize_text(prior_text)
        prior_tokens = _content_tokens(prior_text)

        prev_text = str(prev_sec.get("text", "")).strip()
        next_text = str(next_sec.get("text", "")).strip()
        next_opening = next_text[:opening_char_window]
        next_opening_norm = _normalize_text(next_opening)
        next_tokens = _content_tokens(next_opening)

        classified_hits: List[Dict[str, Any]] = []
        repeated_hits: List[str] = []

        # 1. Bio pattern screening with prior-context comparison
        for pat in compiled_bio:
            for m in pat.finditer(next_opening):
                phrase = m.group(0)
                phrase_norm = _normalize_text(phrase)
                in_quotes = _is_inside_quotes(next_opening, m.start())
                has_reminder = any(r.search(next_opening) for r in compiled_reminder)
                if in_quotes:
                    cls = "DIALOGUE_REFERENCE"
                elif has_reminder and phrase_norm in prior_norm:
                    cls = "CONTEXTUAL_REMINDER"
                elif phrase_norm in prior_norm:
                    cls = "REPEATED_INTRODUCTION"
                    repeated_hits.append(phrase)
                else:
                    cls = "FIRST_INTRODUCTION"
                classified_hits.append({"phrase": phrase, "classification": cls, "source": "bio_pattern"})

        # 2. Recurring title screening
        for pat in compiled_title:
            for m in pat.finditer(next_opening):
                phrase = m.group(0)
                if _is_inside_quotes(next_opening, m.start()):
                    cls = "DIALOGUE_REFERENCE"
                else:
                    cls = "RECURRING_TITLE"
                classified_hits.append({"phrase": phrase, "classification": cls, "source": "title_pattern"})

        # 3. Character profile alias + attribute overlap (catches paraphrased repeated intros)
        for prof in character_profiles or []:
            aliases = [_normalize_text(a) for a in [prof.get("name", ""), *(prof.get("aliases") or [])] if a]
            attrs = [_normalize_text(a) for a in (prof.get("attributes") or []) if a]
            seen_in_prior = any(a in prior_norm for a in aliases)
            seen_in_next = any(a in next_opening_norm for a in aliases)
            if not seen_in_next:
                continue
            matched_attrs_next = [a for a in attrs if a in next_opening_norm or len(_content_tokens(a) & next_tokens) >= max(2, len(_content_tokens(a)) - 1)]
            matched_attrs_prior = [a for a in attrs if a in prior_norm or len(_content_tokens(a) & prior_tokens) >= max(2, len(_content_tokens(a)) - 1)]
            overlap_attrs = [a for a in matched_attrs_next if a in matched_attrs_prior]
            if seen_in_prior and overlap_attrs:
                has_reminder = any(r.search(next_opening) for r in compiled_reminder)
                cls = "CONTEXTUAL_REMINDER" if has_reminder else "REPEATED_INTRODUCTION"
                if cls == "REPEATED_INTRODUCTION":
                    repeated_hits.extend(overlap_attrs)
                classified_hits.append(
                    {
                        "character": prof.get("name", ""),
                        "matched_attributes": overlap_attrs,
                        "classification": cls,
                        "source": "character_profile_overlap",
                    }
                )
            elif not seen_in_prior and matched_attrs_next:
                classified_hits.append(
                    {
                        "character": prof.get("name", ""),
                        "matched_attributes": matched_attrs_next,
                        "classification": "FIRST_INTRODUCTION",
                        "source": "character_profile_overlap",
                    }
                )

        # 4. Opening formula repetition check
        prior_openings = {
            _normalize_text(m.group(1))
            for sec in sections[:idx]
            for m in [_OPENING_FORMULA_RE.match(str(sec.get("text", "")).strip())]
            if m
        }
        next_open_m = _OPENING_FORMULA_RE.match(next_text)
        repeated_opening_formula = bool(next_open_m and _normalize_text(next_open_m.group(1)) in prior_openings)

        transition_diag = _evaluate_structured_transitions(sections, idx)

        prev_tail = prev_text[-160:] if len(prev_text) > 160 else prev_text
        next_head = next_text[:160] if len(next_text) > 160 else next_text
        findings.append(
            {
                "boundary_index": idx,
                "prev_beat_id": prev_sec.get("beat_id", ""),
                "next_beat_id": next_sec.get("beat_id", ""),
                "screening_level": "HEURISTIC_ONLY",
                "repeated_bio_intro_hits": repeated_hits,
                "has_repeated_bio_intro": bool(repeated_hits),
                "classified_hits": classified_hits,
                "repeated_opening_formula": repeated_opening_formula,
                "structured_transition_diagnostics": transition_diag,
                "prev_tail_excerpt": prev_tail,
                "next_head_excerpt": next_head,
            }
        )
    return findings
