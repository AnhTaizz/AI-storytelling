"""Deterministic narration metrics and comparison helpers for Script/v0 drafts.

Complements ``quality_rules_v1`` with dialogue share, zero-dialogue beat
detection, sentence-length distribution, transition/name frequency, and
estimated TTS reading durations. Pure standard library; no model calls.
"""

from __future__ import annotations

import re
import statistics
from collections import Counter
from typing import Any, Dict, Iterable, List, Optional, Sequence

from tools.story_pipeline.checks import count_words, script_text

_QUOTE_RE = re.compile(r'[“"]([^”"\n]+)[”"]')
_SENTENCE_RE = re.compile(r"[^.!?\n]+(?:[.!?]+[\"”’]*)?")
_WORD_RE = re.compile(r"[A-Za-zÀ-ỹ0-9]+")

DEFAULT_TRANSITIONS: Sequence[str] = (
    "thế nhưng",
    "tuy nhiên",
    "lúc này",
    "thế là",
    "và rồi",
    "sau đó",
    "ngay lập tức",
    "lập tức",
    "bất ngờ",
    "không chỉ vậy",
)


def dialogue_units(text: str) -> int:
    """Count whitespace narration units inside direct double-quoted dialogue."""
    return sum(count_words(match.group(1)) for match in _QUOTE_RE.finditer(text))


def sentence_length_stats(text: str, long_threshold: int = 35) -> Dict[str, Any]:
    """Compute sentence length distribution and top repeated 2-word openings."""
    lengths: List[int] = []
    openings: Counter[str] = Counter()
    for match in _SENTENCE_RE.finditer(text):
        words = _WORD_RE.findall(match.group(0).lower())
        if not words:
            continue
        lengths.append(len(words))
        if len(words) >= 2:
            openings[" ".join(words[:2])] += 1
    if not lengths:
        return {
            "count": 0,
            "mean": 0.0,
            "median": 0.0,
            "p90": 0,
            "max": 0,
            "over_threshold": 0,
            "long_threshold": long_threshold,
            "top_openings": [],
        }
    ordered = sorted(lengths)
    p90_index = min(len(ordered) - 1, int(0.9 * len(ordered)))
    return {
        "count": len(lengths),
        "mean": round(statistics.mean(lengths), 2),
        "median": round(statistics.median(lengths), 2),
        "p90": ordered[p90_index],
        "max": ordered[-1],
        "over_threshold": sum(1 for item in lengths if item > long_threshold),
        "long_threshold": long_threshold,
        "top_openings": openings.most_common(10),
    }


def analyze_script_metrics(
    script: Dict[str, Any],
    *,
    min_units: Optional[int] = None,
    max_units: Optional[int] = None,
    character_names: Iterable[str] = (),
    transitions: Sequence[str] = DEFAULT_TRANSITIONS,
    long_sentence_words: int = 35,
) -> Dict[str, Any]:
    """Compute deterministic storytelling and TTS-readiness metrics for a Script/v0 dict."""
    sections = script.get("sections")
    if not isinstance(sections, list) or not sections:
        raise ValueError("Script must contain a non-empty 'sections' list.")

    full_text = script_text(script)
    total_units = count_words(full_text)
    total_dialogue = dialogue_units(full_text)

    per_beat: List[Dict[str, Any]] = []
    zero_dialogue_beats: List[str] = []
    for section in sections:
        beat_id = str(section.get("beat_id", ""))
        text = str(section.get("text", ""))
        units = count_words(text)
        d_units = dialogue_units(text)
        per_beat.append(
            {
                "beat_id": beat_id,
                "units": units,
                "dialogue_units": d_units,
                "dialogue_pct": round(100.0 * d_units / max(1, units), 2),
            }
        )
        if d_units == 0:
            zero_dialogue_beats.append(beat_id)

    lowered = full_text.lower()
    transition_counts = {
        phrase: len(re.findall(rf"(?<!\w){re.escape(phrase)}(?!\w)", lowered))
        for phrase in transitions
    }
    name_counts = {
        name: len(re.findall(rf"(?<!\w){re.escape(name)}(?!\w)", full_text))
        for name in character_names
        if name
    }

    length_compliant: Optional[bool] = None
    if min_units is not None and max_units is not None:
        length_compliant = min_units <= total_units <= max_units

    return {
        "beat_count": len(sections),
        "total_narration_units": total_units,
        "length_compliant": length_compliant,
        "direct_dialogue_units": total_dialogue,
        "direct_dialogue_pct": round(100.0 * total_dialogue / max(1, total_units), 2),
        "zero_dialogue_beats": zero_dialogue_beats,
        "per_beat": per_beat,
        "sentence_stats": sentence_length_stats(full_text, long_threshold=long_sentence_words),
        "transition_counts": transition_counts,
        "character_name_counts": name_counts,
        "tts_duration_minutes_estimated": {
            "approximate": True,
            "at_180_wpm": round(total_units / 180.0, 2),
            "at_200_wpm": round(total_units / 200.0, 2),
            "at_220_wpm": round(total_units / 220.0, 2),
        },
    }


def compare_candidates(
    candidates: Dict[str, Dict[str, Any]],
    *,
    min_units: Optional[int] = None,
    max_units: Optional[int] = None,
    character_names: Iterable[str] = (),
) -> List[Dict[str, Any]]:
    """Produce a compact comparison summary table across named Script/v0 candidates."""
    rows: List[Dict[str, Any]] = []
    for candidate_id, script in candidates.items():
        metrics = analyze_script_metrics(
            script,
            min_units=min_units,
            max_units=max_units,
            character_names=character_names,
        )
        rows.append(
            {
                "candidate_id": candidate_id,
                "beat_count": metrics["beat_count"],
                "total_narration_units": metrics["total_narration_units"],
                "length_compliant": metrics["length_compliant"],
                "direct_dialogue_pct": metrics["direct_dialogue_pct"],
                "zero_dialogue_beats": len(metrics["zero_dialogue_beats"]),
                "sentences_over_35w": metrics["sentence_stats"]["over_threshold"],
                "tts_min_220wpm": metrics["tts_duration_minutes_estimated"]["at_220_wpm"],
            }
        )
    return rows
