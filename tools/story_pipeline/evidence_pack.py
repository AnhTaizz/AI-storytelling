"""Opt-in Episode Evidence Pack v1: source coverage, causal historical retrieval, and context budgeting."""

from __future__ import annotations

from copy import copy
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from tools.llm_infra.model_capabilities_v1 import (
    CAPABILITIES,
    ModelCapability,
    check_context_admission,
    effective_capabilities,
    model_capability,
)
from tools.llm_infra.routing_policy import DEFAULT_OUTPUT_TOKENS
from tools.story_pipeline import brief_check, stages
from tools.story_pipeline.llm import schema_errors
from tools.story_pipeline.profile import NarrativeProfile
from tools.story_pipeline.source import Chapter, StoryScope
from tools.story_retrieval.adaptive_evidence_v1 import (
    AdaptiveEvidenceEngineV1,
    default_token_estimator,
)
from tools.story_retrieval.brief_retrieval_v1 import (
    render_items,
)
from tools.story_retrieval.retrieval_v0 import (
    E5_LARGE_MODEL,
    E5_LARGE_REVISION,
    DenseE5RetrieverV0,
    StoryCorpus,
    natural_key,
)

EPISODE_EVIDENCE_VERSION = "EPISODE_EVIDENCE_PACK/v1"
EVIDENCE_PACK_FILE = "episode_evidence.json"
EVIDENCE_MODES = ("legacy", "adaptive", "lexical")
PRIORITY_ORDER = ("P1", "P2", "P3", "P4")
_PRIORITY_RANK = {name: idx for idx, name in enumerate(PRIORITY_ORDER)}
_MATERIAL_GAP_KINDS = frozenset({"MISSING_CORE", "MISSING_CLAIM", "MISSING_EVIDENCE", "CORE_PRIORITY"})
_ALL_GAP_KINDS = _MATERIAL_GAP_KINDS | {"REVIEW"}
REPAIR_MARGIN_TOKENS = 512
DEFAULT_HISTORY_MAX_QUERIES = 6
DEFAULT_HISTORY_PASSAGES_PER_QUERY = 6

EVIDENCE_GROUNDING_INSTRUCTIONS = """Evidence-aware grounding rules (opt-in mode):
- Original source passages under CURRENT-EPISODE SOURCE EVIDENCE are the authoritative grounding evidence.
- You may use directly supported current-episode source details even when absent from the Briefs; verify each claim against its passages and preserve the reviewed forbidden inferences.
- Advisory M7 coverage gaps are hypotheses requiring verification against their cited passages, never guaranteed facts or instructions to assert the advisory claim.
- Passages under HISTORICAL CONTEXT are BACKGROUND ONLY, strictly from earlier chapters before this episode: use them only as background or callbacks, NEVER narrate them as current-episode events.
- Plan event references must still name allowed Brief/recap events; source evidence and advisories do not create new event references.
- Never automatically promote advisory claims into verified Story Memory facts.
- Do not introduce, hint at, or assume any events beyond the current episode cutoff.
- Preserve epistemic uncertainty, speaker attribution, and genuine ambiguities when evidence is hedged or contradictory."""


class EvidenceBudgetOverflow(RuntimeError):
    """Raised before provider dispatch when essential P1 evidence cannot fit in any eligible context window."""

    def __init__(self, message: str, *, details: Optional[Dict[str, Any]] = None) -> None:
        self.code = "EVIDENCE_BUDGET_OVERFLOW"
        self.attempts = 0
        self.details = details or {}
        super().__init__(message)


def canonical_sha256(obj: Any) -> str:
    payload = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def source_key(story_id: str, chapter_order: int, passage_id: str) -> str:
    return f"{story_id}::{chapter_order}::{passage_id}"


def validate_evidence_mode(mode: str, *, locked: bool = False) -> str:
    if mode not in EVIDENCE_MODES:
        raise ValueError(f"Invalid --evidence-mode {mode!r}; expected one of {', '.join(EVIDENCE_MODES)}")
    if locked and mode != "legacy":
        raise ValueError("Cannot enable experimental evidence mode on a locked run")
    return mode


def _compute_pack_sha256(pack: Mapping[str, Any]) -> str:
    core = {
        "version": pack["version"],
        "story_id": pack["story_id"],
        "source_language": pack["source_language"],
        "brief_language": pack["brief_language"],
        "chapters": pack["chapters"],
        "retrieval": pack["retrieval"],
        "current_episode": pack["current_episode"],
        "historical_context": pack["historical_context"],
        "inputs": (pack.get("fingerprints") or {}).get("inputs") or {},
    }
    return canonical_sha256(core)


def validate_evidence_pack(pack: Any) -> List[str]:
    """Validate structural integrity and internal content hash before reusing a saved episode_evidence.json."""
    errors = schema_errors(stages.load_schema("episode_evidence_pack_v1"), pack)
    if errors:
        return errors
    hist = pack["historical_context"]
    cutoff = hist["cutoff_chapter"]
    if (cutoff != min(pack["chapters"]) - 1 or pack["current_episode"]["chapters"] != pack["chapters"]
            or pack["fingerprints"]["inputs"]["story_id"] != pack["story_id"]
            or pack["fingerprints"]["inputs"]["chapters"] != pack["chapters"]):
        return ["evidence episode/cutoff identity mismatch"]
    keys: Set[str] = set()
    for section in ("current_episode", "historical_context"):
        for p in pack[section]["passages"]:
            if p["story_id"] != pack["story_id"] or p["source_key"] != source_key(
                pack["story_id"], p["chapter_order"], p["passage_id"]
            ):
                return ["evidence passage story identity mismatch"]
            if p["source_key"] in keys:
                return ["duplicate evidence source_key"]
            keys.add(p["source_key"])
            if (section == "historical_context" and p["chapter_order"] > cutoff
                    or section == "current_episode" and p["chapter_order"] not in pack["chapters"]):
                return ["evidence passage exceeds section scope"]
    fps = pack["fingerprints"]
    if _compute_pack_sha256(pack) != fps["pack_sha256"]:
        return ["episode_evidence pack_sha256 mismatch"]
    return []


def evidence_input_fingerprints(
    scope: StoryScope, briefs: Sequence[Mapping[str, Any]], background: Sequence[Chapter],
    all_briefs: Sequence[Mapping[str, Any]], profile: NarrativeProfile,
    coverage_results: Mapping[int, Mapping[str, Any]], requested_mode: str,
) -> Dict[str, Any]:
    """Bind reusable evidence to exact supplied sources, reviewed Briefs and retrieval configuration."""
    return {
        "version": EPISODE_EVIDENCE_VERSION,
        "story_id": scope.story_id,
        "chapters": [c.order for c in scope.chapters],
        "source_language": scope.source_language,
        "brief_language": profile.brief_language,
        "sources": [{"chapter_order": c.order, "document_id": c.document_id,
                     "source_version": c.version,
                     "passages_sha256": canonical_sha256([(p.passage_id, p.text) for p in c.passages])}
                    for c in sorted([*(c for c in background if c.order < scope.first), *scope.chapters],
                                    key=lambda c: c.order)],
        "episode_briefs_sha256": canonical_sha256(briefs),
        "historical_briefs_sha256": canonical_sha256(
            [b for b in all_briefs if int(b["chapter_order"]) < scope.first]),
        "brief_check_sha256": canonical_sha256(coverage_results),
        "grounding_prompts_sha256": canonical_sha256({
            "rules": EVIDENCE_GROUNDING_INSTRUCTIONS,
            **{name: stages.load_prompt(name) for name in ("plan_evidence_system", "script_evidence_system")},
        }),
        "evidence_mode": requested_mode,
        "dense_model": E5_LARGE_MODEL if requested_mode == "adaptive" else None,
        "dense_revision": E5_LARGE_REVISION if requested_mode == "adaptive" else None,
    }


# --------------------------------------------------------------------------- offline dense loader


def _load_offline_dense_retriever(cache_dir: Optional[Path | str] = None) -> Tuple[Any, str, Optional[str]]:
    """Load pinned E5 offline without downloading weights; return (retriever_or_None, actual_mode, fallback_reason)."""
    try:
        import torch  # noqa: F401
        from sentence_transformers import SentenceTransformer
    except (ImportError, OSError):
        return None, "lexical", "dense_dependencies_missing"

    try:
        torch.manual_seed(42)
        torch.use_deterministic_algorithms(True, warn_only=True)
        model = SentenceTransformer(E5_LARGE_MODEL, revision=E5_LARGE_REVISION, device="cpu", local_files_only=True)
        model.max_seq_length = 512
        model.eval()
    except Exception:
        return None, "lexical", "local_dense_weights_unavailable"

    def _encode(texts: Sequence[str]) -> Any:
        return model.encode(list(texts), normalize_embeddings=True, batch_size=4, show_progress_bar=False)

    retriever = DenseE5RetrieverV0(
        encoder=_encode,
        model_name=E5_LARGE_MODEL,
        revision=E5_LARGE_REVISION,
        batch_size=4,
        cache_dir=cache_dir,
    )
    return retriever, "adaptive", None


# --------------------------------------------------------------------------- assembly helpers


def _merge_passage_entry(
    registry: Dict[str, Dict[str, Any]],
    *,
    story_id: str,
    chapter_order: int,
    document_id: Optional[str],
    passage_id: str,
    text: str,
    priority: str,
    brief_refs: Iterable[str] = (),
    provenance: Iterable[str] = (),
    required_groups: Iterable[str] = (),
    epistemic: Optional[str] = None,
) -> None:
    skey = source_key(story_id, chapter_order, passage_id)
    entry = registry.get(skey)
    if entry is None:
        registry[skey] = {
            "source_key": skey,
            "story_id": story_id,
            "chapter_order": chapter_order,
            "document_id": document_id,
            "passage_id": passage_id,
            "text": text,
            "priority": priority,
            "brief_refs": sorted(set(brief_refs)),
            "provenance": sorted(set(provenance)),
            "required_groups": sorted(set(required_groups)),
            "epistemic": sorted({epistemic} if epistemic else set()),
        }
        return
    if _PRIORITY_RANK[priority] < _PRIORITY_RANK[entry["priority"]]:
        entry["priority"] = priority
    entry["brief_refs"] = sorted(set(entry["brief_refs"]) | set(brief_refs))
    entry["provenance"] = sorted(set(entry["provenance"]) | set(provenance))
    entry["required_groups"] = sorted(set(entry["required_groups"]) | set(required_groups))
    if epistemic:
        entry["epistemic"] = sorted(set(entry["epistemic"]) | {epistemic})


def _sorted_passages(registry: Mapping[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(
        registry.values(),
        key=lambda row: (_PRIORITY_RANK[row["priority"]], row["chapter_order"], natural_key(row["passage_id"]), row["source_key"]),
    )


def advance_advisory_refs(
    result: Dict[str, Any], before: Mapping[str, Any], after: Mapping[str, Any],
    removed_refs: Set[str], removal_reason: str, *, initialize: bool = False,
    applied_edits: Sequence[Mapping[str, Any]] = (),
) -> None:
    """Carry snapshot-bound refs through known edits, without inventing durable item IDs.

    Corrections and owner review only edit text/labels or delete items; they do not
    reorder or insert them. Pair surviving items within their original container,
    using the applied deletion record rather than reference-string existence.
    This sidecar is rebuilt from original Briefs on resume, never read from history.
    """
    old_items, new_items = render_items(before), render_items(after)

    def container(item: Any) -> Tuple[str, str]:
        return item.kind, item.ref.split(".")[1] if item.kind in ("fact", "event") else ""

    edited_text: Dict[str, str] = {}
    edited_labels: Dict[str, str] = {}
    for edit in applied_edits:
        if edit.get("corrected_text"):
            edited_text[edit["ref"]] = edit["corrected_text"]
        if edit.get("corrected_label"):
            edited_labels[edit["ref"]] = edit["corrected_label"]

    def pre_removal_signature(item: Any) -> Tuple[Any, ...]:
        summary = edited_text.get(item.ref, item.summary)
        context = item.text[:-len(item.summary)] if item.kind != "event" else item.ref
        return context, summary, item.evidence, item.quote, edited_labels.get(item.ref, item.epistemic)

    transitions: Dict[str, Optional[str]] = {item.ref: None for item in old_items}
    ambiguous_refs: Set[str] = set()
    for key in {container(item) for item in old_items}:
        originals = [item for item in old_items if container(item) == key]
        survivors = [item for item in originals if item.ref not in removed_refs]
        targets = [item for item in new_items if container(item) == key]
        # Fidelity removal uses value equality. Identical entries cannot establish
        # which original occurrence survived, even if a positional ref was reported.
        # Account for accepted text/label edits that made distinct originals equal.
        signatures = {pre_removal_signature(item) for item in originals}
        if (len(survivors) != len(targets)
                or (any(item.ref in removed_refs for item in originals) and len(signatures) != len(originals))
                or len({item.ref for item in survivors}) != len(survivors)
                or len({item.ref for item in targets}) != len(targets)):
            ambiguous_refs.update(item.ref for item in originals)
            continue
        transitions.update({old.ref: new.ref for old, new in zip(survivors, targets)})
    lineage = ({item.ref: {"ref": item.ref, "reason": None} for item in old_items}
               if initialize else result.get("ref_lineage", {}))
    for entry in lineage.values():
        ref = entry["ref"]
        if ref is None:
            continue
        entry["ref"] = transitions.get(ref)
        if entry["ref"] is None:
            entry["reason"] = (removal_reason if ref in removed_refs and ref not in ambiguous_refs
                               else "original_ref_identity_ambiguous_or_untracked")
    result["ref_lineage"] = lineage


def _assemble_current_episode(
    scope: StoryScope,
    briefs: Sequence[Mapping[str, Any]],
    coverage_results: Mapping[int, Mapping[str, Any]],
) -> Dict[str, Any]:
    story_id = scope.story_id
    by_ch_pid: Dict[Tuple[int, str], Tuple[str, str]] = {
        (ch.order, p.passage_id): (ch.document_id, p.text)
        for ch in scope.chapters
        for p in ch.passages
    }
    registry: Dict[str, Dict[str, Any]] = {}
    brief_by_ch = {int(b["chapter_order"]): b for b in briefs}

    # 1. Collect source passages cited by post-correction, post-review Briefs with atomic priority groups.
    for ch_order in sorted(brief_by_ch):
        brief = brief_by_ch[ch_order]
        core_participants: Set[str] = set()
        for event in brief.get("events", []):
            if event.get("importance") == "CORE":
                core_participants.update(event.get("participants", ()))

        for item in render_items(brief):
            if item.kind == "event":
                if item.importance == "CORE":
                    prio, prov, group = "P1", "brief_core_event", f"p1:event:{item.ref}"
                elif item.importance == "SUPPORTING":
                    prio, prov, group = "P2", "brief_supporting_event", f"p2:event:{item.ref}"
                else:
                    prio, prov, group = "P4", "brief_minor_event", f"p4:item:{item.ref}"
            elif item.kind == "fact":
                char_id = item.ref.split(".")[1]
                is_core_char = char_id in core_participants
                prio = "P2" if is_core_char else "P4"
                prov = "brief_core_character_fact" if is_core_char else "brief_character_fact"
                group = f"{prio.lower()}:item:{item.ref}"
            else:
                # Relationship
                idx = int(item.ref.split(".R", 1)[1]) - 1
                between = set(brief["relationships"][idx]["between"]) if 0 <= idx < len(brief.get("relationships", [])) else set()
                is_core_rel = bool(between & core_participants)
                prio = "P2" if is_core_rel else "P4"
                prov = "brief_core_relationship" if is_core_rel else "brief_relationship"
                group = f"{prio.lower()}:item:{item.ref}"

            for pid in item.evidence:
                found = by_ch_pid.get((ch_order, pid))
                if found is None:
                    continue
                doc_id, text = found
                _merge_passage_entry(
                    registry,
                    story_id=story_id,
                    chapter_order=ch_order,
                    document_id=doc_id,
                    passage_id=pid,
                    text=text,
                    priority=prio,
                    brief_refs=(item.ref,),
                    provenance=(prov,),
                    required_groups=(group,),
                    epistemic=item.epistemic,
                )

    # 2. Re-validate M7 coverage advisories against post-correction Briefs and raw chapter passages.
    validated_gaps: List[Dict[str, Any]] = []
    coverage_errors_by_ch: Dict[str, List[str]] = {}
    missing_or_failed_chapters: List[int] = []

    for ch in sorted(scope.chapters, key=lambda c: c.order):
        res = coverage_results.get(ch.order)
        if not res or res.get("failed"):
            missing_or_failed_chapters.append(ch.order)
            continue
        if res.get("coverage_errors"):
            errors = res["coverage_errors"]
            coverage_errors_by_ch[str(ch.order)] = (
                [str(e) for e in errors] if isinstance(errors, list) else ["malformed advisory errors"])
            continue
        if "coverage_gaps" not in res:
            missing_or_failed_chapters.append(ch.order)
            continue
        advisory_errors = schema_errors(brief_check.COVERAGE_GAPS_DEV, res["coverage_gaps"])
        if advisory_errors:
            coverage_errors_by_ch[str(ch.order)] = advisory_errors
            continue

        brief = brief_by_ch.get(ch.order)
        valid_refs = {it.ref: it for it in render_items(brief)} if brief is not None else {}
        for g_idx, gap in enumerate(res.get("coverage_gaps") or ()):
            kind = str(gap.get("kind") or "")
            if kind not in _ALL_GAP_KINDS:
                continue
            raw_ref = gap.get("ref")
            identity = (res.get("ref_lineage") or {}).get(raw_ref) if isinstance(raw_ref, str) else None
            resolved_ref = identity.get("ref") if identity else None
            notes: List[str] = []
            if isinstance(raw_ref, str):
                if resolved_ref is not None and resolved_ref not in valid_refs:
                    resolved_ref = None
                if resolved_ref is None:
                    notes.append((identity or {}).get("reason") or "original_ref_identity_unavailable")

            valid_ev: List[Dict[str, Any]] = []
            # A malformed member invalidates the entire sufficient set, never just one side.
            if any((ch.order, ev["passage_id"]) not in by_ch_pid or not ev["quote"].strip()
                   or not stages.quote_in_passages(ev["quote"], [by_ch_pid[(ch.order, ev["passage_id"])][1]])
                   for ev in gap["evidence"]):
                coverage_errors_by_ch.setdefault(str(ch.order), []).append(f"gap {g_idx}: invalid source citation set")
                continue
            for ev in gap.get("evidence") or ():
                pid = str(ev.get("passage_id") or "")
                quote = str(ev.get("quote") or "")
                found = by_ch_pid.get((ch.order, pid))
                if found is None or not quote.strip() or not stages.quote_in_passages(quote, [found[1]]):
                    continue
                doc_id, text = found
                valid_ev.append({
                    "source_key": source_key(story_id, ch.order, pid),
                    "story_id": story_id,
                    "chapter_order": ch.order,
                    "document_id": doc_id,
                    "passage_id": pid,
                    "quote": quote,
                })
                prio = "P1" if kind in _MATERIAL_GAP_KINDS else "P2"
                group = f"{prio.lower()}:gap:{ch.order}:{g_idx}"
                _merge_passage_entry(
                    registry,
                    story_id=story_id,
                    chapter_order=ch.order,
                    document_id=doc_id,
                    passage_id=pid,
                    text=text,
                    priority=prio,
                    brief_refs=(resolved_ref,) if resolved_ref else (),
                    provenance=(f"m7_{kind.lower()}",),
                    required_groups=(group,),
                    epistemic=str(gap.get("epistemic") or "EXPLICIT"),
                )

            if not valid_ev:
                continue
            validated_gaps.append({
                "chapter_order": ch.order,
                "kind": kind,
                "ref": resolved_ref,
                "original_ref": raw_ref if resolved_ref != raw_ref else None,
                "claim": str(gap.get("claim") or ""),
                "epistemic": str(gap.get("epistemic") or "EXPLICIT"),
                "evidence": valid_ev,
                "notes": notes,
                "advisory_only": True,
            })

    if coverage_errors_by_ch:
        coverage_status = "invalid_advisory"
    elif missing_or_failed_chapters:
        coverage_status = "incomplete_check"
    else:
        coverage_status = "checked"

    return {
        "chapters": [ch.order for ch in sorted(scope.chapters, key=lambda c: c.order)],
        "coverage_status": coverage_status,
        "incomplete_chapters": missing_or_failed_chapters,
        "coverage_errors": coverage_errors_by_ch,
        "coverage_gaps": validated_gaps,
        "passages": _sorted_passages(registry),
    }


def _build_historical_queries(briefs: Sequence[Mapping[str, Any]], max_queries: int = DEFAULT_HISTORY_MAX_QUERIES) -> List[str]:
    queries: List[str] = []
    seen: Set[str] = set()
    for importance in ("CORE", "SUPPORTING", None):
        for brief in sorted(briefs, key=lambda b: int(b["chapter_order"])):
            for event in brief.get("events", []):
                if importance is not None and event.get("importance") != importance:
                    continue
                q = str(event.get("summary") or "").strip()
                if q and q not in seen:
                    seen.add(q)
                    queries.append(q)
                    if len(queries) >= max_queries:
                        return queries
    for brief in sorted(briefs, key=lambda b: int(b["chapter_order"])):
        q = str(brief.get("chapter_summary") or "").strip()
        if q and q not in seen:
            seen.add(q)
            queries.append(q)
            if len(queries) >= max_queries:
                break
    return queries


def _assemble_historical_context(
    *,
    scope: StoryScope,
    briefs: Sequence[Mapping[str, Any]],
    background: Sequence[Chapter],
    all_briefs: Sequence[Mapping[str, Any]],
    profile: NarrativeProfile,
    requested_mode: str,
    cache_dir: Optional[Path | str] = None,
    dense_retriever: Any = None,
) -> Tuple[Dict[str, Any], str, Optional[str]]:
    cutoff = scope.first - 1
    if cutoff < 1 or not background:
        reason = "first_chapter_no_history" if scope.first <= 1 else "no_background_chapters"
        return {
            "cutoff_chapter": max(0, cutoff),
            "empty_reason": reason,
            "queries": [],
            "passages": [],
            "advisory_completeness": [],
        }, "none", "no_historical_corpus"

    hist_chapters = sorted((c for c in background if c.order <= cutoff), key=lambda c: c.order)
    hist_briefs = sorted((b for b in all_briefs if int(b["chapter_order"]) <= cutoff), key=lambda b: int(b["chapter_order"]))
    by_ch_pid = {
        (ch.order, p.passage_id): (ch.document_id, p.text)
        for ch in hist_chapters
        for p in ch.passages
    }
    hist_passages = [p for ch in hist_chapters for p in ch.passages]
    if not hist_passages:
        return {
            "cutoff_chapter": cutoff,
            "empty_reason": "empty_historical_passages",
            "queries": [],
            "passages": [],
            "advisory_completeness": [],
        }, "none", "no_historical_corpus"

    if requested_mode == "adaptive":
        if dense_retriever is not None:
            dense_obj, actual_mode, fallback_reason = dense_retriever, "adaptive", None
        else:
            dense_obj, actual_mode, fallback_reason = _load_offline_dense_retriever(cache_dir)
    else:
        dense_obj, actual_mode, fallback_reason = None, "lexical", None

    hist_corpus = StoryCorpus(hist_passages, story_id=scope.story_id, source_language=scope.source_language)
    engine = AdaptiveEvidenceEngineV1(
        hist_corpus,
        hist_briefs,
        brief_language=profile.brief_language,
        dense_retriever=dense_obj,
    )
    # Build ref -> passage_ids lookup from hist_briefs for provenance attachment.
    ref_to_pids: Dict[str, Set[str]] = {}
    ref_to_epistemic: Dict[str, str] = {}
    for b in hist_briefs:
        for it in render_items(b):
            ref_to_pids[it.ref] = set(it.evidence)
            ref_to_epistemic[it.ref] = it.epistemic

    queries = _build_historical_queries(briefs)
    registry: Dict[str, Dict[str, Any]] = {}
    completeness_rows: List[Dict[str, Any]] = []
    provenance_tag = "historical_adaptive_c3" if actual_mode == "adaptive" else "historical_lexical"
    # Retrieval ranks a bounded candidate pool; production admission below owns the token limit.
    # Admit the entire historical corpus here so the research delivery cap cannot discard long evidence.
    hist_texts = {p.passage_id: p.text for p in hist_passages}
    retrieval_token_cap = default_token_estimator(
        [(p.passage_id, "SOURCE", None) for p in hist_passages], hist_texts) + 100 * len(hist_passages)

    for q_idx, query in enumerate(queries):
        res = engine.search(
            query,
            cutoff_chapter=cutoff,
            max_passages=DEFAULT_HISTORY_PASSAGES_PER_QUERY,
            token_cap=retrieval_token_cap,
        )
        comp = res.completeness
        completeness_rows.append({
            "query": query,
            "status": comp.status,
            "sufficient": comp.sufficient,
            "flags": list(comp.flags),
            "facet_coverage": comp.facet_coverage,
            "content_overlap": comp.content_overlap,
            "retrieval_tokens": res.tokens_used,
            "token_budget_mode": res.token_budget_mode,
            "query_encodes": res.query_encodes,
            "advisory_only": True,
        })
        pids = list(res.passage_ids)
        # Retain every source in a matched co-citation set; this is provenance expansion,
        # not an additional ranking algorithm. Keep the query's complementary set atomic.
        selected = set(pids)
        matched_refs = [ref for ref in res.brief_item_refs if selected & ref_to_pids.get(ref, set())]
        for ref in matched_refs:
            selected.update(ref_to_pids[ref])
        pids = sorted(selected, key=natural_key)
        required_groups = (f"p3:query:q{q_idx}",)

        for pid in pids:
            ch_order = int(pid.split(".", 1)[0])
            found = by_ch_pid.get((ch_order, pid))
            if found is None or ch_order > cutoff:
                continue
            doc_id, text = found
            matching_refs = [r for r in res.brief_item_refs if pid in ref_to_pids.get(r, ())]
            ep_label = ref_to_epistemic[matching_refs[0]] if matching_refs else None
            _merge_passage_entry(
                registry,
                story_id=scope.story_id,
                chapter_order=ch_order,
                document_id=doc_id,
                passage_id=pid,
                text=text,
                priority="P3",
                brief_refs=matching_refs,
                provenance=(provenance_tag,),
                required_groups=required_groups,
                epistemic=ep_label,
            )

    return {
        "cutoff_chapter": cutoff,
        "empty_reason": None if registry else "no_matching_historical_evidence",
        "queries": queries,
        "passages": _sorted_passages(registry),
        "advisory_completeness": completeness_rows,
    }, actual_mode, fallback_reason


def build_episode_evidence_pack(
    *,
    scope: StoryScope,
    briefs: Sequence[Mapping[str, Any]],
    background: Sequence[Chapter],
    all_briefs: Sequence[Mapping[str, Any]],
    profile: NarrativeProfile,
    coverage_results: Mapping[int, Mapping[str, Any]],
    requested_mode: str,
    cache_dir: Optional[Path | str] = None,
    dense_retriever: Any = None,
    input_fingerprints: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Assemble and fingerprint a deterministic EPISODE_EVIDENCE_PACK/v1 artifact."""
    validate_evidence_mode(requested_mode, locked=False)
    current = _assemble_current_episode(scope, briefs, coverage_results)
    historical, actual_mode, fallback_reason = _assemble_historical_context(
        scope=scope,
        briefs=briefs,
        background=background,
        all_briefs=all_briefs,
        profile=profile,
        requested_mode=requested_mode,
        cache_dir=cache_dir,
        dense_retriever=dense_retriever,
    )
    pack: Dict[str, Any] = {
        "version": EPISODE_EVIDENCE_VERSION,
        "story_id": scope.story_id,
        "source_language": scope.source_language,
        "brief_language": profile.brief_language,
        "chapters": [ch.order for ch in sorted(scope.chapters, key=lambda c: c.order)],
        "retrieval": {
            "requested_mode": requested_mode,
            "actual_mode": actual_mode,
            "fallback_reason": fallback_reason,
            "cache_dir": str(cache_dir) if cache_dir is not None else None,
        },
        "current_episode": current,
        "historical_context": historical,
        "budget": {
            "repair_margin_tokens": REPAIR_MARGIN_TOKENS,
            "stages": {},
        },
        "fingerprints": {
            "inputs": dict(input_fingerprints or evidence_input_fingerprints(
                scope, briefs, background, all_briefs, profile, coverage_results, requested_mode)),
        },
    }
    pack["fingerprints"]["pack_sha256"] = _compute_pack_sha256(pack)
    return pack


# --------------------------------------------------------------------------- prompt rendering & budgeting


def render_evidence_prompt_section(
    current_passages: Sequence[Mapping[str, Any]],
    historical_passages: Sequence[Mapping[str, Any]],
    *,
    current_episode: Mapping[str, Any],
    historical_context: Mapping[str, Any],
) -> str:
    lines: List[str] = ["=== CURRENT-EPISODE SOURCE EVIDENCE (GROUNDING) ==="]
    if current_passages:
        for p in current_passages:
            refs = ", ".join(p.get("brief_refs") or ()) or "unmapped_coverage_gap"
            lines.append(f"[{p['source_key']} | {p['priority']} | refs: {refs}] {p['text']}")
    else:
        lines.append("(none)")

    cov_status = current_episode.get("coverage_status")
    cov_errors = current_episode.get("coverage_errors") or {}
    included_keys = {p["source_key"] for p in current_passages}
    cov_gaps = [gap for gap in (current_episode.get("coverage_gaps") or ())
                if all(e["source_key"] in included_keys for e in gap["evidence"])]
    lines.append("")
    lines.append(f"=== ADVISORY M7 COVERAGE GAPS (status={cov_status}, advisory_only=true) ===")
    if cov_errors:
        lines.append(f"Coverage validation errors (fidelity kept; completeness unverified): {cov_errors}")
    if cov_gaps:
        for gap in cov_gaps:
            ev_ids = ", ".join(e["passage_id"] for e in gap["evidence"])
            lines.append(
                f"- [{gap['kind']} | {gap['epistemic']} | ref={gap['ref'] or 'none'} | src={ev_ids}] {gap['claim']}"
            )
    elif current_episode.get("coverage_gaps"):
        lines.append("(advisory rows omitted with their optional source sets; see evidence budget)")
    elif cov_status == "checked":
        lines.append("(none reported)")
    else:
        lines.append("(coverage check incomplete or invalid; do not assume full coverage)")

    cutoff = int(historical_context.get("cutoff_chapter") or 0)
    lines.append("")
    lines.append(f"=== HISTORICAL CONTEXT (EARLIER CHAPTERS <= {cutoff} ONLY; BACKGROUND ONLY) ===")
    if historical_passages:
        for p in historical_passages:
            refs = ", ".join(p.get("brief_refs") or ()) or "source_only"
            lines.append(f"[{p['source_key']} | ch.{p['chapter_order']} | refs: {refs}] {p['text']}")
    else:
        reason = historical_context.get("empty_reason") or "none"
        lines.append(f"(none: {reason})")

    comp_rows = [row for row in (historical_context.get("advisory_completeness") or ()) if not row.get("sufficient", True)]
    if comp_rows:
        lines.append("")
        lines.append("=== ADVISORY HISTORICAL COMPLETENESS NOTES (advisory_only=true) ===")
        for row in comp_rows:
            flags = ", ".join(row.get("flags") or ())
            lines.append(f"- [{row['status']}] {row['query']}: {flags}")

    return "\n".join(lines)


def _client_candidates_for_stage(client: Any, stage: str) -> List[Tuple[str, str, ModelCapability, int]]:
    # Unwrap ObservedGeminiClient if needed.
    inner = getattr(client, "client", client)
    # 1. UnifiedLLMClient
    if hasattr(client, "policy") and hasattr(client, "adapters") and hasattr(client, "candidates"):
        tier = client.policy.tier_for(stage)
        caps = getattr(client, "capabilities", CAPABILITIES)
        resolved: List[Tuple[str, str, ModelCapability, int]] = []
        for provider, model, adapter in client.candidates(tier):
            if adapter is None:
                continue
            cap = model_capability(provider, model, caps)
            if cap is None or not adapter.allows(model) or cap.json_mode not in ("native", "prompt"):
                continue
            resolved.append((provider, model, cap, int(tier.max_output_tokens)))
        return resolved
    # 2. GeminiLLMClient (or ObservedGeminiClient wrapping it)
    if hasattr(inner, "models"):
        models = list(getattr(inner, "models") or ())
        resolved = []
        for model in models:
            cap = model_capability("gemini", model, effective_capabilities()) or ModelCapability(
                context_tokens=None,
                max_request_tokens=None,
                json_mode="native",
                reasoning=None,
                source="unknown",
                verified_on="unknown",
            )
            resolved.append(("gemini", model, cap, getattr(inner, "max_output_tokens", None) or DEFAULT_OUTPUT_TOKENS))
        if resolved:
            return resolved
    # 3. Scripted / offline test clients
    custom_ctx = getattr(client, "evidence_context_tokens", None)
    custom_out = getattr(client, "evidence_max_output_tokens", DEFAULT_OUTPUT_TOKENS)
    cap = ModelCapability(
        context_tokens=custom_ctx if type(custom_ctx) is int and custom_ctx >= 1 else None,
        max_request_tokens=None,
        json_mode="native",
        reasoning=None,
        source="scripted_client",
        verified_on="2026-01-01",
        verification_status="owner_configured" if custom_ctx is not None else "unknown",
    )
    return [(getattr(client, "provider", "scripted") or "scripted", getattr(client, "name", "scripted"), cap, int(custom_out))]


def _admitted_by_any(
    candidates: Sequence[Tuple[str, str, ModelCapability, int]],
    *,
    system: str,
    user: str,
) -> Tuple[bool, List[Dict[str, Any]]]:
    from tools.llm_infra.pipeline_clients import JSON_PROMPT

    decisions: List[Dict[str, Any]] = []
    admitted = False
    for provider, model, cap, max_out in candidates:
        extra = JSON_PROMPT if cap.json_mode == "prompt" else ""
        decision = check_context_admission(
            provider,
            model,
            cap,
            system=system,
            user=user,
            extra=extra,
            reserved_output_tokens=max_out,
            reasoning_budget_tokens=REPAIR_MARGIN_TOKENS,
        )
        # Also honor explicit max_input_tokens with repair headroom if configured on the model.
        input_ok = cap.max_input_tokens is None or (decision.estimated_input_tokens + REPAIR_MARGIN_TOKENS <= cap.max_input_tokens)
        row = decision.to_metadata()
        row["admitted"] = bool(decision.admitted and input_ok)
        if not input_ok and decision.admitted:
            row["reason"] = "REQUEST_TOO_LARGE"
            row["constraint"] = "max_input_tokens_with_repair_margin"
            row["applicable_limit"] = cap.max_input_tokens
        decisions.append(row)
        if row["admitted"]:
            admitted = True
    return admitted, decisions


def _build_atomic_units(passages: Sequence[Dict[str, Any]], *, section: str) -> List[Dict[str, Any]]:
    """Group passages by shared required_groups (union-find) so multi-passage evidence sets never split."""
    n = len(passages)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    by_group: Dict[str, int] = {}
    for idx, p in enumerate(passages):
        for g in p.get("required_groups") or ():
            if g in by_group:
                union(idx, by_group[g])
            else:
                by_group[g] = idx

    clusters: Dict[int, List[Tuple[int, Dict[str, Any]]]] = {}
    for idx, p in enumerate(passages):
        clusters.setdefault(find(idx), []).append((idx, p))

    units: List[Dict[str, Any]] = []
    for root_idx in sorted(clusters):
        members = [row for _, row in clusters[root_idx]]
        prio_rank = min(_PRIORITY_RANK[m["priority"]] for m in members)
        units.append({
            "section": section,
            "priority_rank": prio_rank,
            "priority": PRIORITY_ORDER[prio_rank],
            "members": members,
        })
    units.sort(
        key=lambda u: (
            u["priority_rank"],
            min(m["chapter_order"] for m in u["members"]),
            min(natural_key(m["passage_id"]) for m in u["members"]),
            u["members"][0]["source_key"],
        )
    )
    return units


def select_and_budget_evidence(
    pack: Dict[str, Any],
    *,
    client: Any,
    stage: str,
    base_system: str,
    base_user: str,
) -> Tuple[str, Dict[str, Any]]:
    """Budget evidence against eligible target LLM context windows without truncating P1 evidence."""
    current = pack["current_episode"]
    historical = pack["historical_context"]
    candidates = _client_candidates_for_stage(client, stage)
    system_with_rules = base_system + "\n\n" + EVIDENCE_GROUNDING_INSTRUCTIONS

    cur_units = _build_atomic_units(current.get("passages") or (), section="current")
    hist_units = _build_atomic_units(historical.get("passages") or (), section="historical")

    p1_units = [u for u in cur_units if u["priority"] == "P1"]
    optional_units = sorted(
        [*[u for u in cur_units if u["priority"] != "P1"], *hist_units],
        key=lambda u: (
            u["priority_rank"],
            0 if u["section"] == "current" else 1,
            min(m["chapter_order"] for m in u["members"]),
            u["members"][0]["source_key"],
        ),
    )

    selected_cur: List[Dict[str, Any]] = [m for u in p1_units for m in u["members"]]
    selected_hist: List[Dict[str, Any]] = []

    p1_section = render_evidence_prompt_section(
        selected_cur, selected_hist, current_episode=current, historical_context=historical
    )
    p1_ok, p1_decisions = _admitted_by_any(
        candidates, system=system_with_rules, user=base_user + "\n\n" + p1_section
    )
    if not p1_ok:
        pack["budget"]["stages"][stage] = {"overflow": True, "decisions": p1_decisions}
        raise EvidenceBudgetOverflow(
            f"EVIDENCE_BUDGET_OVERFLOW ({stage}): essential P1 evidence exceeds all eligible model context windows; "
            "reduce the episode scope or configure an authorized model with a larger context",
            details={
                "stage": stage,
                "p1_passage_count": len(selected_cur),
                "repair_margin_tokens": REPAIR_MARGIN_TOKENS,
                "decisions": p1_decisions,
            },
        )

    omitted_optional: List[Dict[str, Any]] = []
    for unit in optional_units:
        trial_cur = selected_cur + (unit["members"] if unit["section"] == "current" else [])
        trial_hist = selected_hist + (unit["members"] if unit["section"] == "historical" else [])
        trial_sec = render_evidence_prompt_section(
            trial_cur, trial_hist, current_episode=current, historical_context=historical
        )
        ok, _ = _admitted_by_any(
            candidates, system=system_with_rules, user=base_user + "\n\n" + trial_sec
        )
        if ok:
            selected_cur, selected_hist = trial_cur, trial_hist
        else:
            for member in unit["members"]:
                omitted_optional.append({
                    "source_key": member["source_key"],
                    "chapter_order": member["chapter_order"],
                    "passage_id": member["passage_id"],
                    "priority": member["priority"],
                    "section": unit["section"],
                    "reason": "context_budget",
                })

    selected_cur.sort(key=lambda r: (r["chapter_order"], natural_key(r["passage_id"]), r["source_key"]))
    selected_hist.sort(key=lambda r: (r["chapter_order"], natural_key(r["passage_id"]), r["source_key"]))
    final_section = render_evidence_prompt_section(
        selected_cur, selected_hist, current_episode=current, historical_context=historical
    )
    final_ok, final_decisions = _admitted_by_any(
        candidates, system=system_with_rules, user=base_user + "\n\n" + final_section
    )
    if not final_ok:
        raise EvidenceBudgetOverflow(
            f"EVIDENCE_BUDGET_OVERFLOW ({stage}): final rendered evidence request failed admission check",
            details={"stage": stage, "decisions": final_decisions},
        )

    admitted_models = [f"{d['provider']}:{d['model']}" for d in final_decisions if d["admitted"]]
    report = {
        "stage": stage,
        "repair_margin_tokens": REPAIR_MARGIN_TOKENS,
        "admitted_models": admitted_models,
        "included_current_keys": [m["source_key"] for m in selected_cur],
        "included_historical_keys": [m["source_key"] for m in selected_hist],
        "omitted_optional": omitted_optional,
        "decisions": final_decisions,
    }
    if isinstance(pack.get("budget"), dict):
        pack["budget"].setdefault("stages", {})[stage] = report
    return final_section, report


class EvidenceAdmittedClient:
    """Recheck every rendered request, including repair responses, before any physical dispatch.

    Per-request copies restrict existing clients to their admitted candidates. The original
    provider order, fallback policy, quota stores and dispatch accounting remain in use.
    """

    def __init__(self, client: Any, pack: Dict[str, Any], stage: str):
        self.client, self.pack, self.stage = client, pack, stage

    def __getattr__(self, name: str) -> Any:
        return getattr(self.client, name)

    def complete(self, *, system: str, user: str, request_id: str) -> Dict[str, Any]:
        from tools.llm_infra.unified_router import ObservedGeminiClient, UnifiedLLMClient
        from tools.story_pipeline.llm import GeminiLLMClient

        candidates = _client_candidates_for_stage(self.client, self.stage)
        admitted, decisions = _admitted_by_any(candidates, system=system, user=user)
        self.pack["budget"]["stages"][self.stage].setdefault("requests", []).append(
            {"request_id": request_id, "decisions": decisions})
        if not admitted:
            raise EvidenceBudgetOverflow(
                f"EVIDENCE_BUDGET_OVERFLOW ({self.stage}): rendered request including repair exceeds "
                "all eligible contexts; reduce episode scope or use an authorized larger-context model",
                details={"stage": self.stage, "request_id": request_id, "decisions": decisions},
            )
        allowed = {(d["provider"], d["model"]) for d in decisions if d["admitted"]}
        bound = self.client
        if isinstance(bound, UnifiedLLMClient):
            bound = copy(bound)
            original_candidates = self.client.candidates
            bound.candidates = lambda tier: (
                row for row in original_candidates(tier) if (row[0], row[1]) in allowed)
        else:
            inner = getattr(bound, "client", bound)
            if isinstance(inner, GeminiLLMClient):
                bounded_inner = copy(inner)
                bounded_inner.models = [m for m in inner.models if ("gemini", m) in allowed]
                # Make the reserved output limit match the actual Gemini request.
                bounded_inner.max_output_tokens = inner.max_output_tokens or DEFAULT_OUTPUT_TOKENS
                if isinstance(bound, ObservedGeminiClient):
                    bound = copy(bound)
                    bound.client = bounded_inner
                else:
                    bound = bounded_inner
        return bound.complete(system=system, user=user, request_id=request_id)
