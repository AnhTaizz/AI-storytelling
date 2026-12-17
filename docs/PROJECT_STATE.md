# Project State

## Current Milestone

**2026-12-17 · DEC-050 finalized; ready for R0 Studio and P0 owner acceptance.** The local [Studio](guides/script-workspace/VIET_VOI_STUDIO.md) (SQLite schema v8) is the product entry point, independent from Voice Studio and Media Studio per [DEC-048](DECISIONS.md#dec-048--keep-storytelling-voice-and-video-applications-independent) and [DEC-050](DECISIONS.md#dec-050--close-cleanup-campaign-and-establish-experimental-mvp-architecture-and-product-roadmap). Keep the [UX standard](product/UX_DESIGN_STANDARD.md), schema v8, pinned RCs and owner data intact.

- **Integrated on main.** Studio UX (#76), Windows reliability (#77), experimental P1 context, optional Vietnamese YouTube preset and spoken-text checks (#78), bytecode cleanup (#79), shared browser encoding/downloads (#80), and agent guidance streamlining (#81, `b59508e`). Cleanup campaign C0–C2G is closed per DEC-050; C2D dependency isolation and remaining low-priority debt stay in the backlog.
- **Active product progression (`R0 → R1/R2/R3 → R4 → R5`).** Experimental MVP baseline uses local-first Studio, current source + provenance, optional compact evidence/memory, single-pass Direct Writer (20–30 min baseline, not a hard limit), offline Workbench, deterministic Quality Center, manual review/editing, and manual export (`STORYTELLING_HANDOFF/v1`). See [Current Product & Experimental MVP Architecture](TARGET_ARCHITECTURE.md#0-current-product--experimental-mvp-architecture-dec-050) and [Roadmap](ROADMAP.md#current-product-roadmap--owner-revision-2026-12-17).
- **Pending.** R0 personal owner UX and P0 acceptance (not PASS). M1–M3 remain frozen, M4 extraction is research, and the locked M9 gate remains `NOT_EVALUATED`. DEC-009, DEC-048 and DEC-049 remain unchanged.

## Historical snapshots

Search by module, milestone or decision for the latest relevant entry. Status labels and pending PRs below describe their original dates. PRs #75 and #76 have since merged. Historical approvals do not authorize new runs.

Product priority: **Phase 11B-UX — storytelling product experience redesign**,
authorized 2026-12-10 after owner feedback on technical/configuration overload.
The manuscript is primary; existing source, character, Workbench, quality and export
workflows are composed through the [mandatory UX standard](product/UX_DESIGN_STANDARD.md).
See [reference/audit and measurement protocol](product/UX_REFERENCE_REVIEW_20261210.md)
and the [Vietnamese workflow guide](guides/script-workspace/VIET_VOI_STUDIO.md).
The prior Phase 11B-A patch remains preserved as PR #75 and is reused unchanged
in this branch; it has not been merged by this task. Independent review is pending.
Final UX review accepted `8a56a44` in principle and requested the focused F1 cleanup
of residual technical identities. Normal labels now use human names/local ordinals;
exact identities remain in collapsed details. The [follow-up and dependency plan](product/UX_ACCEPTANCE_20261210.md#pr-76-final-consistency-follow-up--f1)
preserve both PR branches: merge/closing either PR still requires owner disposition.
The [MCP Bridge specification](product/MCP_BRIDGE_SPEC_V1.md) is for a separate future
reviewed PR; no bridge, public endpoint or ChatGPT connection is implemented here.
Schema v8, default generation and retrieval behavior remain unchanged. Personal
owner acceptance and M9 remain pending; pinned RCs/Phase 6 and owner data are preserved.

Previous bounded product task: **Phase 11B-A — delegated usability and storytelling discovery**,
authorized 2026-12-09 with a $0 budget and existing chapters 1–4/artifacts only.
Phase 11A is technically integrated at `c7bbb98c1ca379f579a621c44b9868e2f6d10326`;
accepted HEAD `3712189` and successful post-merge CI `48231627313` were verified.
See the [bounded discovery scope](engineering/STUDIO_PHASE11BA_DISCOVERY_V1.md).
Advisory agent assessment does not replace personal owner acceptance or formal M9.
Both pinned RCs and the Phase 6 environment remain preserved. No provider/research run.

Previous technical milestone: **Phase 11A — Release Candidate Readiness**, following the owner's
[specification](engineering/STUDIO_PHASE11A_RELEASE_READINESS_V1.md) and [DEC-048](DECISIONS.md).
Phases 1–10 are integrated. PR #73 was merged normally at
`12b95d36eddcfb17cfcd6b7056edd3a3f0906996`: both authorized parents, reviewed-tree
equality and successful post-merge CI `48045002841` verified; feature reference restored.
Phase 10 is the last major feature phase of this cycle. 11A contains bounded
startup/storage safeguards, synthetic recovery/UI evidence and a reproducible local RC.
See [audit and measured limits](engineering/STUDIO_RC11A_AUDIT.md),
[Vietnamese quick-start](guides/script-workspace/QUICK_START.md) and
[RC/checklist](guides/script-workspace/RELEASE_CANDIDATE.md). Independent review pending.
**11B manual owner UX acceptance and 11C actual storytelling/research evaluation remain
pending.** M4 model not selected, M5 prototype, M6 accepted baseline and M9 paused/
formally unevaluated; nine unavailable environment gates remain gated. No new major
development, research run or production automation. Research history/gates below remain unchanged.

Phase 7C experiments are CLOSED by owner decision. Full Repair C0 and current Source Check
remain the defaults. C4 wrapper normalization is proposed as an opt-in with the blinded owner
semantic review pending. Phase 7D's measured operations review and consolidated dashboard
are prepared for owner review. Product work returns to one Vietnamese script for video.
[Phase 7 closeout and M9 decision path](engineering/PHASE_7_CLOSEOUT_20261126.md).

*Header refreshed 2026-11-26. The dated sections below are history.*

M4 — Story Extraction: IN PROGRESS. M4-01 and M4-02: ACCEPTED. M4-03: FRESH HOLDOUT V1 SEALED; holdout closed, predictions NOT RUN. Extractor/model: NOT SELECTED. Nothing in M4 is frozen. Annotation conventions V5: ACCEPTED (DEC-031). See M4-04B3Z (FV3 blind run: recall 0.793, precision 0.782, L1 9/15, full 0/16). FV3 error diagnosis: M4-04B4A. Conventions V5: M4-04B4B (DEC-031).

M0 — Product Foundation: CLOSED (see M0 Closure).

M1 — Script Quality & Narrative Contract: COMPLETE / FROZEN (`SCRIPT_QUALITY_CONTRACT/v0`, DEC-017); M1/M9 Script Quality Gate: NOT YET EVALUATED.

M2 — Canonical Story Model capability: COMPLETE / FROZEN (`canonical_story/v0` + `predicate_registry/v0.1`, DEC-016).

M3 — Light Novel Ingestion: COMPLETE / FROZEN (`LIGHT_NOVEL_INGESTION/v0`, DEC-018).

M5 — Persistent Story Memory: PROTOTYPE EXISTS; not frozen or M5 completion (see Implementation Status; DEC-021).

M6 — Retrieval: ACCEPTED BASELINE over brief memory (DEC-021, 2026-11-15).

M7 — Story Brief: ACCEPTED BASELINE (DEC-022, 2026-11-15).

M8 — Narrative Planning: ACCEPTED BASELINE (DEC-023, 2026-11-15).

M9 — Script Generation / Validation: PROTOTYPE EXISTS. M9 r2 is PAUSED and the gate is NOT EVALUATED. Episode 1 has a draft, episode 2 stopped at the Brief, and episodes 3–4 have no script. See the Phase 7 closeout for resume eligibility.

M10 — Advanced Retrieval: GATED behind the Script Quality Gate (DEC-009).

M11 — Temporal / Graph Story Memory: GATED behind the Script Quality Gate (DEC-009).

M12 — Manga: GATED behind the Script Quality Gate (DEC-009).

M13 — Visual Production: GATED behind the Script Quality Gate (DEC-009).

M14 — Voice / Video Automation: GATED behind the Script Quality Gate (DEC-009).

## Milestone Lifecycle

- M0 — Product Foundation: CLOSED.
- M1 — Script Quality & Narrative Contract: COMPLETE / FROZEN.
  - Empirical research: CLOSED.
  - Formal Script Quality Contract: FROZEN / ACCEPTED — `SCRIPT_QUALITY_CONTRACT/v0`, DEC-017, freeze record `benchmarks/m1_script_quality/SCRIPT_QUALITY_CONTRACT_V0_FREEZE_RECORD.yaml`.
  - The contract defines the standard. It does not show that any current Writer or critic meets it. The M9 Script Quality Gate is not evaluated.
- M2 — Canonical Story Model: capability COMPLETE / FROZEN (DEC-016). The expected capability has been established as `canonical_story/v0` + `predicate_registry/v0.1`. M2 ran under the roadmap's evidence-driven overlap semantics (see ROADMAP Execution Semantics, DEC-015).
- M3 — Light Novel Ingestion: COMPLETE / FROZEN — `LIGHT_NOVEL_INGESTION/v0`, DEC-018, freeze record `benchmarks/m3_ingestion/LIGHT_NOVEL_INGESTION_V0_FROZEN.yaml`. The roadmap is unchanged.
- M4 — Story Extraction: IN PROGRESS (M4-01/M4-02 accepted; M4-03 holdout sealed and closed, predictions not run; no extractor/model selected; nothing frozen). Annotation conventions V5: ACCEPTED (DEC-031). See M4-04B3Z (FV3 blind run: recall 0.793, precision 0.782, L1 9/15, full 0/16). FV3 error diagnosis: M4-04B4A. Conventions V5: M4-04B4B (DEC-031).
- M5 — Persistent Story Memory: PROTOTYPE EXISTS; not frozen or M5 completion (see Implementation Status; DEC-021).
- M6 — Retrieval: ACCEPTED BASELINE over brief memory (DEC-021, 2026-11-15).
- M7 — Story Brief: ACCEPTED BASELINE (DEC-022, 2026-11-15).
- M8 — Narrative Planning: ACCEPTED BASELINE (DEC-023, 2026-11-15).
- M9 — Script Generation / Validation: PROTOTYPE EXISTS; M1/M9 Script Quality Gate: NOT YET EVALUATED (DEC-017, DEC-023; see Implementation Status and Current Quality Gate).
- M10–M14: gated behind the Script Quality Gate (DEC-009 in DECISIONS.md).

*Correction (M2-02): an earlier version of this section labelled M1 "COMPLETED / CLOSED FOR CURRENT RESEARCH SCOPE". That overstated completion while the formal Script Quality Contract remains open. The M1 research program is closed; the contract is not.*

*Update (M1 freeze, 2026-10-01): the formal Script Quality Contract was later drafted, dry-run, repaired and frozen (DEC-017). The notes below are kept as written at the time.*

## M1 Closure Note

The M1 research program closed its current scope on 2026-09-30 (Task Q commit `8c6ff438e5bfafaebf9cbc4c249485ba0f2d1116`). The formal Script Quality Contract remains open.

- **Completed work:**
  - 30-chapter corpus research.
  - Script-side hypotheses H1, H2, H6 and H6b (partially supported or supported, as recorded below).
  - Development retrieval experiments E–O.
  - Creation, Product Owner sign-off, and freeze of the independent validation fixture V1.
  - Task Q, executed once.
- **Task Q primary endpoint:** Full Evidence Success@10 was M 11 / 16 and O 11 / 16. O showed exploratory Recall@10 and MRR improvements but no primary-endpoint improvement. The outcome is not covered by the pre-registered descriptive classes.
- **Claims not made:** M1 does not show that O generalizes better than M, nor that M and O are equivalent (N = 16, limited power).
- **Protocol closed:** the K/M/O protocol is closed for frozen fixture V1, and no post-hoc tuning on that fixture is permitted.
- **Not produced:** M1 did not freeze a formal Script Quality Contract. That item remains an open decision below; M1 contributed evidence for it.
- **Next:** lessons carried into M2 are recorded in `docs/research/m2/M2_CANONICAL_STORY_MODEL_REQUIREMENTS.md`.

## M1 History (status notes recorded during M1)

M0 Product Foundation complete.
M1 ready for planning.
M1 execution uses evidence-driven vertical iteration.
M1 empirical benchmark fixture established.
Application implementation has not started.

Golden Story v0 selected: Otonari no Tenshi-sama Japanese Web Novel Chapter 1.
Tracked sample corpus available for Chapters 1–5.
RUN_0001_BASELINE_A executed using Chapter 1 only.
First real Vietnamese storytelling script produced.
Project Owner human review pending.
RUN_0001 Baseline A received preliminary Orchestrator failure analysis.
Baseline showed generally adequate event comprehension but weak creator-oriented narrative transformation.
Human / Project Owner qualitative review remains pending.
No advanced retrieval/memory architecture is justified by this single-chapter run.

H1 stronger narrative instructions formally evaluated.
Prompt V2 improved narrative transformation, pacing, and spoken style, while factual/interpretive drift and output-language corruption remained.
H1 verdict: PARTIALLY_SUPPORTED.
Project Owner A/B preference remains pending.

H2 Separate Story Brief experiment executed as RUN_0003.
RUN_0003 introduces a minimal factual Story Brief between source understanding and narrative generation.
H2 verdict: PARTIALLY_SUPPORTED. Story Brief showed factual utility, but Writer adherence remains a problem.
Project Owner preference pending.

H6 Factual Script Critic formally evaluated.
H6 verdict: PARTIALLY_SUPPORTED.
Critic detected genuine Writer deviations but coverage remained incomplete.
Critic-guided revision achieved the recorded output length of 1074 words from 1648 and corrected
some flagged drift, while some unsupported or stronger-than-Brief claims remained.
Project Owner preference remains pending.

## M0 — Verified Completed

- Repository foundation created and published.
- Product Vision reviewed and accepted.
- MVP Scope reviewed and accepted.
- Architectural Principles reviewed and accepted.
- High-Level Roadmap reviewed and accepted.
- Initial Decisions reviewed and accepted.
- M0 cross-document consistency audit passed.

## M0 Closure

Status: CLOSED

Foundation closure commit: dabc3f94e4e5dd028ef2f54d2ffe3a7d3f568f4d

## Implementation Status

*Current state (updated at the M3 freeze, 2026-10-01). This supersedes the earlier wording "Application implementation has not started", which is kept in the history sections as written at the time.*

Implemented and frozen:
- Canonical Story Model v0: schema, predicate registry, conformance validator and reference as-of projection (DEC-016).
- Light Novel ingestion: the M3 reference ingestion adapter is implemented and frozen as the validated reference implementation for `LIGHT_NOVEL_INGESTION/v0` (DEC-018).

Prototype (not frozen, not a milestone completion): `STORY_PIPELINE_PROTOTYPE/v0` (2026-11-13) runs Story Brief → Narrative Plan → Script → claim-level Critic → Revision end to end from M3-ingested chapters, with validation-feedback repair and an automated gate pre-check against `SCRIPT_QUALITY_CONTRACT/v0`. It accepts future M4 output through the `story_facts/v0` seam. Not yet run against a live model. See `docs/research/pipeline/STORY_PIPELINE_PROTOTYPE_V0.md`.

Quality gate (DEC-019, 2026-11-13): `python -m tools.ci.check` runs compile, test policy (no shadowed or duplicated tests, no untested new modules, generated `tests/TEST_CATALOG.md`), every suite with declared environment gates, and repository guards (append-only protected paths, secret/private-data scan, changed-line coverage in CI). CI: `.github/workflows/ci.yml`. Agent rules: `CLAUDE.md`. See `docs/engineering/QUALITY_GATES.md`.

Prototype (not frozen, not M5 completion): story memory v0 (`tools/story_memory/`, 2026-11-13) persists chapter briefs across runs with source/prompt fingerprint invalidation, merges a cross-chapter character roster, tracks relationship states per chapter, and feeds a spoiler-safe recap of earlier chapters into episode runs (`--recap`). Not yet run against a live model.

*Update 2026-11-15 (pipeline and memory prototypes; still not milestone completions):*
- **Live use:** both prototypes now run against live Gemini models (runs 1–16, three seasons).
- **Seasons:** `tools/story_pipeline/run_story.py` runs a story episode by episode with shared memory, resume and quota pause, and writes a season index.
- **Script checks:**
  - deterministic: strength, hedge, attribution and glossary (name spellings and pronouns);
  - an LLM source check that reads the script against the source text, and overrules critic findings that the source supports (reported as brief gaps);
  - findings go to revision, whose later rounds only patch sentences.
- **Owner review:** each run writes `review.html`; `review_summary.py` collects filled forms; `--apply-review` fixes the errors the owner quotes in a form.
- **Other pieces:**
  - a per-story name glossary with pronouns (`.local/story_memory/<story>/glossary.yaml`);
  - source preparation for single-line-break (Korean and Chinese) files;
  - lexicons for vi, ja, en, ko and zh.
- **Limits:** the M1/M9 Script Quality Gate is still not evaluated, because it needs the owner's review. The pipeline still writes its own briefs, because no M4 extractor exists.
- **Details:** `docs/research/pipeline/STORY_PIPELINE_PROTOTYPE_V0.md` and the owner's guide `docs/guides/HUONG_DAN_PIPELINE.md`.

Story Extraction now has research-only validation/runtime tooling and the additive `STORY_EXTRACTION_DRAFT_V1` deterministic compiler prototype (M4-04B3A). No extraction model or end-to-end extractor is selected, locked, or production-qualified. Later application pipeline stages remain unimplemented.

Accepted baselines:
- Retrieval — DEC-021; see M6 Retrieval Baseline below.
- Story Brief generation — DEC-022; see M7 Story Brief below.
- Narrative Planning — DEC-023; see M8 Narrative Planning below.

Not yet implemented:
- Selected/validated end-to-end Story Extraction
- Persistent Story Memory implementation
- Script Generation
- Validation pipeline
- Temporal / Graph Story Memory
- Manga ingestion
- Production automation

## Open Decisions

- Script Quality Contract — DECIDED: frozen as `SCRIPT_QUALITY_CONTRACT/v0` (DEC-017)
- Canonical Story Model — DECIDED: frozen as `canonical_story/v0` + `predicate_registry/v0.1` (DEC-016)
- Narrative Profile / behavior specification
- Persistence architecture
- Graph representation and persistence technology
- Embedding strategy
- Retrieval implementation
- LLM selection per pipeline stage
- Model Router / orchestration strategy
- Evaluation benchmark details
- Human-vs-automation workflow policy

## Current Quality Gate

M0 Foundation Gate: PASSED

Script Quality Gate: NOT YET EVALUATED (protocol: `docs/research/m9/M9_SCRIPT_QUALITY_GATE_PROTOCOL_V0.md`, DEC-033)

RUN_0007 executed the first real deterministic full-coverage H6b semantic Critic attempt using Gemini 3.1 Pro High in a fresh Antigravity conversation.
32 deterministic review units expected.
mechanical coverage PASS.
raw YAML parse PASS.
schema conformance FAIL (violations preserved).

## Hypothesis Status

- H6b (Claim-Level Factual Critic vs Baseline Critic): SUPPORTED — on the frozen RUN3 controlled instance,
deterministic claim-level auditing substantially improved useful detection
coverage over Critic V1, but remained incomplete (11/33 robust issues detected).

## Current Task

30-chapter corpus identity: FROZEN
Corpus fingerprint: 7f9bb8106d6d50acd2b3760738c0b8040f36ab547c2d2f7eade1ca0b9a827ff8

Local passage contract: OTONARI_LOCAL_PASSAGE_V1 / PARAGRAPH_PACK_V1
Execution: PASS

LONG_RANGE_PROBE_V1: FROZEN
- 15 probes
- 5 categories (3 each)
- Benchmark SHA-256: 24ca1f9c92531a19f59d409c7d3e68ef90b91ab24aab6d7854f0c52667c136e2
- Validator: PASS
- Freeze integrity: PASS

M1-30CH-E — BM25_LEXICAL_V1: EXECUTED
- Baseline Identity: JP_SIMPLE_LEXICAL_V1 Tokenizer, pure deterministic BM25
- CUTOFF_FILTERED overall metrics: Hit@10 = 20%, MRR = 0.133
- GLOBAL_DIAGNOSTIC overall metrics: Identical to Cutoff Filtered
- Zero positive-score candidates for 8/15 probes.
- Lexical retrieval heavily limited on raw Japanese prose without semantic understanding or morphological analyzers.

M1-30CH-F — DENSE_E5_SMALL_V1: EXECUTED
- Baseline Identity: `intfloat/multilingual-e5-small` via local sentence-transformers CPU inference
- CUTOFF_FILTERED overall metrics: Hit@10 = 93.3% (+73.3%), Recall@10 = 56.6% (+47.7%), Full_Evidence_Success@10 = 20.0% (+20.0%), MRR = 0.344 (+0.211)
- GLOBAL_DIAGNOSTIC overall metrics: Hit@10 = 80.0%, Spoiler_Violation@10 = 40.0%
- Dense retrieval improves evidence retrieval significantly over lexical BM25 on LONG_RANGE_PROBE_V1.
- Dense_diagnostics note: 77/97 chunk passages exceeded the 512 token limit and required truncation, but semantic matching still largely succeeded.

M1-30CH-G — DENSE_E5_WINDOW_MAX_V1: EXECUTED (Fixed by M1-30CH-G-FIX)
- Baseline Identity: `intfloat/multilingual-e5-small` via local sentence-transformers CPU inference
- Semantic Window Contract: 448 tokens window, 64 token overlap. Exact HuggingFace snapshot frozen (`614241f...`).
- Zero truncation achieved. Passage truncation completely eliminated. Token coverage verified strictly with 0 gaps. (Diagnostics mechanically verified: 97 parents mapped to 176 windows).
- CUTOFF_FILTERED overall metrics: Hit@10 = 80.0% (-13.3%), Recall@10 = 52.2% (-4.4%), Full_Evidence_Success@10 = 20.0% (+0.0%), MRR = 0.260 (-0.084)
- GLOBAL_DIAGNOSTIC overall metrics: Hit@10 = 66.6%, Spoiler_Violation@10 = 26.6%
- Interpretation: Eliminating parent-chunk truncation through this fixed window/max-pooling representation did not improve long-range evidence recovery on the frozen benchmark. In particular, Full Evidence Success@10 remained 20%. This reduces the likelihood that original 512-token passage truncation was the primary bottleneck. The next experiment may test multi-evidence retrieval because it is now better motivated.

M1-30CH-H — DENSE_E5_MMR_V1: EXECUTED
- Baseline Identity: `intfloat/multilingual-e5-small` via local sentence-transformers CPU inference, using identical parent-chunk representation to F.
- MMR Contract: lambda = 0.70. Selected dynamically over full eligible dense candidate set.
- CUTOFF_FILTERED overall metrics: Hit@10 = 80.0% (-13.3%), Recall@10 = 53.3% (-3.3%), Full_Evidence_Success@10 = 20.0% (+0.0%), MRR = 0.289 (-0.055)
- GLOBAL_DIAGNOSTIC overall metrics: Hit@10 = 80.0%, Spoiler_Violation@10 = 33.3%
- Diversity diagnostics deltas (Control vs MMR): mean_unique_chapters_top10 = +0.066, mean_pairwise_similarity_top10 = -0.011, mean_query_relevance_top10 = -0.001
- Interpretation: Control vs MMR diagnostics mechanically demonstrate that MMR successfully increased diversity (more unique chapters, lower pairwise similarity) in the candidate pool. However, correctness metrics did not improve. Redundancy/diversity alone is unlikely to be the main remaining bottleneck. This motivates testing whether a single query under-specifies multiple evidence needs.

M1-30CH-I — DENSE_E5_MULTIQUERY_V1: EXECUTED — Verdict: NOT_SUPPORTED
- Method Identity: Frozen F encoder and parent-chunk representation (`intfloat/multilingual-e5-small` @ `614241f...`, CPU, `query: ` / `passage: `). Question-only deterministic decomposition `QUESTION_FACET_DECOMP_V1` (sentence split → directive strip → `,`/`;` enumeration split → `from…to` / `between…and` range split with stem, ≥2 content tokens, dedup, max 8 queries). Each query embedded independently and fused with Reciprocal Rank Fusion (`K_RRF = 60`, 1-based ranks, tie-break `chunk_id ASC`). No MMR, no windowing, no LLM.
- Relevance Control Gate: Q0-only cosine ranking reproduced the F cutoff-filtered ranking exactly (ordered chunk-id equality, 15/15 probes) and the F aggregate metrics. PASS.
- Decomposition: 14/15 probes produced more than one query; mean 2.8 queries per probe (min 1, max 5).
- CUTOFF_FILTERED overall metrics (Δ vs F): Hit@10 = 73.3% (-20.0%), Recall@10 = 47.8% (-8.9%), Full_Evidence_Success@10 = 20.0% (+0.0%), MRR = 0.242 (-0.103)
- GLOBAL_DIAGNOSTIC overall metrics: Hit@10 = 60.0%, Spoiler_Violation@10 = 26.7%
- Change diagnostics vs Q0-only control: Top-10 changed for 13/15 probes (mean Jaccard 0.728, mean 1.73 new chunks). Recall@10 improved for 1 probe, decreased for 4 and stayed unchanged for 10. Full Evidence Success@10 moved 0→1 for 1 probe and 1→0 for 1 probe.
- Determinism: PASS (two consecutive runs gave identical aggregates and identical decomposition, control, per-query and fused ranking hashes). Privacy: PASS.
- Interpretation: Question-only facet decomposition with RRF changed candidate discovery substantially but did not recover more required evidence. Recall, Hit and MRR all fell, and Full Evidence Success did not change. On this benchmark the evidence does not support single-query under-specification (as operationalized by surface question decomposition) as the remaining bottleneck. Together with G (truncation) and H (redundancy), three query- and selection-side interventions around the same e5-small relevance signal have now failed to raise Full Evidence Success@10 above 20%.

M1-30CH-J — MISSING_EVIDENCE_RANK_DIAGNOSTIC_V1: EXECUTED — Classification: DEEP_RELEVANCE_BOTTLENECK (fusion_bottleneck_signal = true)
- Diagnostic only; no new retrieval method. Reads the frozen F and I CUTOFF_FILTERED rankings.
- Source artifact integrity: PASS. Probe and chunk hashes match the freeze file; the F ranking and the I fused and per-query ranking hashes match their committed results; the K=10 oracle reproduces F Recall@10 and Full Evidence Success@10.
- Population: 15 probes, 35 required evidence units; F misses 15 of them in Top-10.
- F rank of the 15 missed units: 11–20: 6 (40%); 21–50: 6 (40%); >50: 3 (20%); missing: 0. Median F rank of a missed unit is 28, in a median eligible pool of 97 chunks.
- Candidate reachability (gold present in the pool, not reranker-solvable): 6/15 missed units are within Top-20 and 12/15 within Top-50. Probes with all required evidence within Top-20: 8/15; within Top-50: 12/15.
- Full Evidence Success diagnostic curve on the frozen F ranking (not a baseline): K=10: 0.20, K=20: 0.53, K=30: 0.67, K=50: 0.80. Recall at the same K: 0.57, 0.73, 0.82, 0.91.
- Multi-query best-rank finding: the best I subquery ranked 9/15 missed units higher than F, 6 the same and 0 lower. 3 missed units reached an individual subquery's Top-10, and all 3 were pushed back out of Top-10 by RRF (the fusion-bottleneck condition). No subquery lifted a unit from beyond rank 20 into Top-20.
- Interpretation: 60% of F-missed required evidence ranks beyond 20, so a small Top-20 reranker would lack access to most of it. Top-50 covers more, but on a corpus of at most 97 chunks that is about half of it. Decomposition improved individual ranks only near the boundary, and fusion discarded those gains.

M1-30CH-K — DENSE_E5_LARGE_V1: EXECUTED — Verdict: PARTIALLY_SUPPORTED
- Model identity: `intfloat/multilingual-e5-large` @ `3d7cfbdacd47fdda877c5cd8a79fbcc4f2a574f3`; `model.safetensors` SHA-256 `020afdeb…1def6` and `tokenizer.json` SHA-256 `62c24cdc…75626`, both verified locally before load. Dimension 1024, CPU, fp32; sentence-transformers 6.0.1, transformers 5.17.0, torch 2.14.0+cpu. Everything else is identical to F: parent chunks, `query: ` / `passage: ` prefixes, max 512 tokens, normalized cosine, `chunk_id` tie-break. The method was frozen before scoring.
- Input gates: benchmark freeze, chunks, F detailed ranking, J population reconstruction (35 units, 15 F misses, 6/6/3/0) and model identity all PASS.
- CUTOFF_FILTERED overall metrics (Δ vs F): Hit@10 = 80.0% (-13.3%), Recall@10 = 57.8% (+1.1%), Full_Evidence_Success@10 = 26.7% (+6.7%), MRR = 0.421 (+0.076)
- GLOBAL_DIAGNOSTIC overall metrics: Hit@10 = 66.7%, Spoiler_Violation@10 = 33.3%
- J failure population (15 F misses): rank improved for 13, stayed the same for 0 and worsened for 2. F>10→K≤10: 8; F>20→K≤20: 7 of 9; F>50→K≤50: 2 of 3. Median rank went from 28 (F) to 10 (K). K ranks for these units: 1–10: 8, 11–20: 4, 21–50: 1, >50: 2, missing: 0.
- Completeness curve, Recall / Full Evidence Success (F → K): @10 0.567→0.578 / 0.20→0.27; @20 0.733→0.822 / 0.53→0.60; @30 0.822→0.911 / 0.67→0.80; @50 0.911→0.933 / 0.80→0.87.
- Truncation: queries 0 (F 0), passages 77/97 (F 77/97). The tokenizer family is the same, and the counts are identical.
- Determinism: PASS (two fresh-load runs gave identical aggregates and ranking and rank-shift hashes). Privacy: PASS.
- Interpretation: E5-large ranks J's deep evidence much higher (7 of 9 units beyond rank 20 moved into Top-20). It also raises MRR and Full Evidence Success@10. However, the Top-10 budget was reshuffled rather than enlarged. A post-hoc count from the local tables shows 8 required units entered Top-10 and 8 left, so there were 20 units in Top-10 under both models. Evidence concentrated within fewer probes, and probes with no required evidence in Top-10 rose from 1 to 3; hence Hit@10 fell below the frozen −0.10 guard. Extra encoder capacity improves the relevance signal substantially at depth 20–30, but only marginally at Top-10.

M1-30CH-L — K_RANK_TRANSITION_DIAGNOSTIC_V1: EXECUTED — Descriptive classification: ORDERING_CONSISTENT (borderline)
- Diagnostic only: reads the frozen F and K CUTOFF_FILTERED rankings, with no model and no retrieval. All integrity gates PASS (freeze, chunks, F and K ranking SHAs, 15 probes / 35 units). The analysis reproduces the committed F and K Hit/Recall/Full Evidence Success@10.
- Transitions across 35 units: stayed in Top-10 12; F Top-10 lost by K 8; K Top-10 gained 8; stayed outside Top-10 7. Required units in Top-10: F 20, K 20. Micro recall is 0.571 for both; macro Recall@10 is 0.567 → 0.578 because probes require 2 or 3 units.
- K destinations of the 8 lost units: 11–15: 4, 16–20: 1, 21–30: 3, >30: 0 (median K rank 16; 62.5% within Top-20, 100% within Top-30). F origins of the 8 gained units: 11–20: 5, 21–30: 1, 31–50: 1, >50: 1.
- Remaining deep under K: K rank > 20: 6 units (3 of them were in F Top-10); K > 30: 3; K > 50: 2.
- Probe transitions @10: hit probes 14 → 12 (gained 1, lost 3); full-success probes 3 → 4 (gained 3, lost 2).
- Candidate access under K (probes with all required evidence available / Full Evidence Success): Top-20 9/15 (0.60), Top-30 12/15 (0.80), Top-50 13/15 (0.87). This measures candidate access, not the performance of any reranker.
- Interpretation: K's Top-10 losses moved just below the output boundary, not deep: all 8 are within K Top-30. Complete evidence is available within K Top-30 for 12 of 15 probes. Only 3 of 35 units lie beyond K rank 30. The pattern is consistent with a mainly Top-10 ordering problem plus a small residual deep-relevance population. Both classification thresholds are borderline: the ordering condition holds at 62.5% against >50%, and the deep condition misses at 3/35 = 8.6% against 10%. The thresholds were set after K's result was visible, so the label is descriptive only.

M1-30CH-M — BGE_RERANKER_V2_M3_TOP30_V1: EXECUTED — Verdict: PARTIALLY_SUPPORTED
- Reranker identity: `BAAI/bge-reranker-v2-m3` @ `953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e`; `model.safetensors` SHA-256 `d9e3e081…5286` and `tokenizer.json` SHA-256 `69564b69…9c15`, both verified before load. `XLMRobertaForSequenceClassification` with 1 logit, CPU, fp32; transformers 5.17.0, torch 2.14.0+cpu; FlagEmbedding not used.
- Candidate contract: exactly the first 30 CUTOFF_FILTERED candidates of the verified K ranking. The candidate-set equality gate PASSED for 15/15 probes (all pools ≥ 30; 450 pairs). Pairs are `<s> question </s></s> passage </s>`, with the query capped at 256 tokens and the passage at 512, one pair per forward pass. Order is the raw logit descending, then K rank, then chunk_id. The method was frozen before scoring.
- Primary metrics (reranked vs K Top-10): Hit@10 0.800 → 0.933 (+0.133), Recall@10 0.578 → 0.644 (+0.067), Full_Evidence_Success@10 0.267 → 0.267 (+0.000), MRR 0.421 → 0.514 (+0.093). At shallower depths Full Evidence Success fell (@3: 0.133 → 0.000; @5: 0.200 → 0.067).
- Candidate ceiling: 12/15 probes have complete evidence within K Top-30, and the reranker achieved full success for 4 of them (utilization 0.33).
- Top-10 transitions across 35 units: stayed 16, lost 4, gained 6, stayed outside 9. It restored 3 of the 8 units K had pushed out of F's Top-10. Probes with a hit: 12 → 14 (gained 2, lost 0). Probes with full evidence: 4 → 4 (gained 2, lost 2).
- Truncation: queries 0/450; passages 367/450 pairs exceed 512 tokens and are truncated, recorded rather than fixed.
- Determinism: PASS (two fresh-load runs gave identical aggregates and identical ranking, transition and pair-score hashes). Privacy: PASS.
- Interpretation: Cross-encoder reranking improved Top-10 ordering at the unit and hit level. It recovered K's Hit@10 loss (back to F's 0.933), raised Recall@10 and MRR, and restored 3 of the 8 displaced units. It did not raise Full Evidence Success@10: of the 12 probes with complete evidence available, it assembled every required unit in Top-10 for only 4, and full success at @3/@5 dropped. Candidate availability (12/15) is therefore far from realized. The reranker ranks individual relevant passages higher, but it does not reliably bring all of a probe's evidence together. Most passages are truncated to 512 tokens in the pair input, which may limit what the reranker sees.

M1-30CH-N — M_FAILURE_MODE_DIAGNOSTIC_V1: EXECUTED
- Diagnostic only: existing M and K artifacts, no model inference. Gates PASS: all M detailed hashes match, and the M metrics, transition counts, candidate-complete and full-success counts and the 367/450 truncation count are reproduced.
- Population: 12 candidate-complete probes, of which 8 fail Full Evidence Success@10 after reranking. Each failure probe misses exactly one required unit, so there are 8 missing units against 12 promoted units in the same probes.
- M ranks of the missing units: 11–15: 5, 16–20: 2, 21–30: 1, >30: 0 (median M rank 13.5; median K rank 9).
- K → M movement of the missing units: 3 moved up, 0 unchanged, 5 moved down. Within these probes, 4 required units in K's Top-10 were pushed out by M, 3 were pulled in, 9 stayed in Top-10 and 4 were outside under both. 2 of the 8 failure probes were full-success under K.
- Gap to M's rank-10 score (raw logits): median 0.226, range 0.06–1.38. For the 11–15 group the median is 0.097 and the maximum 0.26.
- Truncation exposure (passage > 512 tokens): 8/8 missing units against 11/12 promoted units (base rate 367/450 pairs), so there is no clear enrichment.
- Probe labels (descriptive): NEAR_BOUNDARY_ORDERING 5, MID_POOL_ORDERING 3. All 8 are TRUNCATION_EXPOSED, as are almost all required chunks.
- Interpretation: The flat Full Evidence Success is driven by one missing unit per probe, mostly just below the Top-10 cutoff by a small score margin. The reranker often pushed down a unit K already had in its Top-10. By the frozen two-thirds rule the pattern is not near-boundary dominant (62.5%), but near-boundary ordering is the larger population. Truncation exposure is almost universal among required chunks and is not enriched in failures. The benchmark labels the evidence-bearing chunk, not the exact evidence token span, so this diagnostic can say whether a failed chunk was truncated by the M pair contract, but not whether the gold evidence itself lay in the truncated tail.

M1-30CH-O — KM_CONSENSUS_RANK_SUM_V1: EXECUTED — Verdict: PARTIALLY_SUPPORTED
- Selection rule: Deterministic equal-weight rank sum consensus over frozen Top-30 candidate pool (`rank_sum(c) = k_rank(c) + m_rank(c) ASC`). Symmetric tie-break: `max(k_rank, m_rank) ASC`, `min(k_rank, m_rank) ASC`, `chunk_id ASC`. Evaluated ranking appends unchanged K tail beyond 30. Pure selector with zero gold inputs.
- Source artifact integrity: PASS (benchmark freeze, probes, chunks, K ranking, and M reranked ranking SHA-256 verified; K and M control metrics reproduced exactly; candidate sets identical for 15/15 probes).
- Primary metrics (Consensus vs M Top-10):
  - Full Evidence Success@10: 0.2667 → 0.4667 (+0.2000, 4 → 7 probes)
  - Recall@10: 0.6444 → 0.6889 (+0.0444)
  - Hit@10: 0.9333 → 0.8667 (-0.0667, 14 → 13 probes)
  - MRR: 0.5143 → 0.4963 (-0.0180)
- Candidate ceiling: Candidate-complete probes = 12/15 (0.80). Consensus achieved full success for 7 probes (ceiling utilization = 0.5833, up from 0.3333 under M).
- Required evidence transitions (35 units): STAY_TOP10 = 19, M_TOP10_LOST_BY_CONSENSUS = 3, CONSENSUS_TOP10_GAIN_FROM_M = 5, STAY_OUTSIDE_TOP10 = 8.
- Probe transitions: Full success gained = 3, lost = 0 (net +3 full-success probes). Hit gained = 1, lost = 2 (net -1 hit probe).
- N failure population (8 candidate-complete failure probes under M):
  - 3 probes converted to full success under consensus; 5 remain failures; 1 probe worsened.
  - Of the 8 missing units: 4 entered Top-10, 4 stayed outside Top-10, 5 moved upward, 3 moved downward.
- Determinism: PASS (two consecutive runs produced identical rankings, local table hashes, and metrics). Privacy: PASS (public result contains aggregate-only data, zero sensitive string/ID pattern leaks).
- Interpretation: Combining complementary bi-encoder (K) and cross-encoder (M) ranking signals via simple rank sum consensus significantly boosted complete multi-evidence retrieval (Full Evidence Success@10 from 26.7% to 46.7%, recovering 3 of N's 8 failure probes with 0 full-success regressions). However, because Hit@10 slipped from 93.3% to 86.7% (1 net hit lost), the result formally registers as PARTIALLY_SUPPORTED under the frozen gate rule. Consensus mitigates destructive swaps for multi-evidence probes, but equal-weight sum pushed single-evidence candidates in 2 probes just outside Top-10.

M1-30CH-P — INDEPENDENT_VALIDATION_FIXTURE_V1: PREPARED_PENDING_HUMAN_REVIEW
- Status: PREPARED_PENDING_HUMAN_REVIEW.
- Purpose: Prepare an independent 25-probe held-out validation fixture to evaluate whether frozen K+M consensus (O) generalizes to unseen questions on the 30-chapter Otonari corpus without unacceptable Hit@10 regression. Retrieval evaluation was not executed in this task.
- Scope and limitations: Explicitly classified as query-held-out validation on the shared 30-chapter corpus (OTONARI_LOCAL_PASSAGE_V1 / PARAGRAPH_PACK_V1). It does not test cross-story generalization.
- Fixture composition: 25 probes across 5 canonical categories (5 probes each: CHRONOLOGY, RELATIONSHIP_PROGRESSION, CALLBACK, TEMPORAL_STATE, SPOILER_BOUNDARY). 25/25 require multi-chunk evidence; 22/25 span multiple chapters.
- Human review gate: All 25 probes hold PENDING_REVIEW status pending comprehensive source audit and human review.

M1-30CH-P-AUDIT — SOURCE-GROUNDED GOLD REVIEW: EXECUTED — Fixture Status: PREPARED_PENDING_HUMAN_REVIEW
- Methodology and provenance disclosure: Post-mortem examination of Task P authoring revealed that chunk selection relied on 120–200 character terminal slice previews rather than full-chunk reading, factual support was checked via superficial heuristics (`'keyword' in text or len(text) > 0`), and semantic overlap screening checked only token Jaccard and set equality. The authoring agent also had prior exposure to the 15 development probes in `LONG_RANGE_PROBE_V1/probes.yaml`. Neither independent verification nor fully blinded authoring was achieved in Task P.
- Source audit of all 25 probes: Every probe was audited against the full Japanese source text from `PARAGRAPH_PACK_V1/chunks.jsonl`. Each required chunk and target proposition was verified with exact 0-indexed character offsets `[start, end)`.
- Audit breakdown (25 probes total):
  - Provisional KEEP: 7 probes.
  - Proposed REVISION: 16 probes.
  - NEEDS_HUMAN_REVIEW: 2 probes.
  - Total flagged: 18 / 25 probes (72%).
- Critical issues identified:
  - Gold chunk misassignments (4 probes): Evidence absent from assigned chunk (e.g. event located in a different chunk or recalled off-screen in a subsequent chapter).
  - Expected answer hallucinations (4 probes): Assertions not supported by source (e.g. private dinner hallucination beyond corpus boundary, tea conversation topic misattribution, clothing ownership error).
  - Minimality padding (4 probes): Redundant chunks artificially added to satisfy multi-chunk quota where a single chunk was sufficient.
  - Intra-fixture duplicate blocker (1 probe pair): Two validation probes share identical required chunk sets and query the identical event; one must be replaced.
  - Overlap with development fixture: 1 high semantic overlap probe pair and 6 moderate overlaps identified and cataloged.
- Five private deliverables generated in `.local/story_integration/otonari_30ch/M1_30CH_P_AUDIT/`:
  - `source_gold_audit.jsonl`: 25 structured JSON lines, 60 verifiable propositions with exact 0-indexed character offsets and cutoff checks.
  - `human_review_packet.md`: Human review packet with bilingual questions, target propositions, exact Japanese source excerpts, minimality tables, and sign-off checkboxes.
  - `proposed_revisions.yaml`: Concrete revision proposals for all 18 flagged probes leaving original `draft_probes.yaml` untouched.
  - `overlap_audit_review.json`: Deep semantic overlap analysis across dev probes and intra-fixture probes.
  - `audit_summary.md`: Executive summary of audit findings, provenance, and pre-freeze blockers.
- Protocol updates and pre-registration in `SPEC.md`:
  - Primary comparison pre-registered as O vs M on Top-10 metrics.
  - Previous proposal of acceptable Hit drop threshold marked as unapproved research proposal; replaced with conservative descriptive rules.
  - Uncertainty reporting: 95% paired bootstrap confidence intervals (B=10,000) and McNemar's / exact permutation test.
  - Strict anti-tuning rule: Prohibits parameter tuning of K, M, or O after inspecting validation performance.
  - Single-gold evaluator limitation formally recorded as a blocker.
- No model inference or evaluation executed; Task Q not started; no probe marked APPROVED or FROZEN.

M1-30CH-P-REPAIR — REVISED VALIDATION DRAFT: EXECUTED — Fixture Status: PREPARED_PENDING_HUMAN_REVIEW
- Objective: Create a rigorous revised validation draft grounded in full source evidence for direct human review without forced quota padding or artificial balance.
- Fixture Accounting across all 25 draft probes:
  - Primary multi-evidence validation fixture: 18 probes (100% genuine multi-chunk; 16 multi-chapter; every required chunk strictly NECESSARY under counterfactual removal tests).
  - Category distribution in primary fixture: CHRONOLOGY (5), RELATIONSHIP_PROGRESSION (4), CALLBACK (4), TEMPORAL_STATE (2), SPOILER_BOUNDARY (3).
  - Auxiliary single-chunk candidate pool: 5 probes (inquiries 100% self-contained in a single chunk; segregated to prevent multi-chunk dilution).
  - Deferred pool: 2 probes (1 intra-fixture duplicate and 1 development-set overlap probe held in reserve).
- All distinct audit issues resolved:
  - 4 chunk misassignments corrected to exact source chunks with verified character offsets.
  - 4 answer hallucinations eliminated and reconciled with source text.
  - 5 minimality padding instances segregated into auxiliary single-chunk pool.
  - 1 intra-fixture duplicate blocker resolved by retaining spoiler boundary probe and deferring duplicate callback.
- Protocol corrections in `SPEC.md`:
  - Hit drop tolerance rule of -0.04 formally recorded as an unapproved research proposal and discarded.
  - Conservative descriptive classifications established: DESCRIPTIVE_SUPPORT, MIXED_TRADE_OFF, NO_OBSERVED_GAIN, NOT_EVALUABLE. No trade-off termed 'acceptable' without product criteria.
  - Uncertainty protocol: 95% paired bootstrap CIs (B=10,000, seed 42, identical sample indices for M and O) for macro metrics; exact McNemar's test for primary binary success endpoint. Secondary analyses marked exploratory.
- Six private deliverables created in `.local/story_integration/otonari_30ch/M1_30CH_P_REPAIR/`:
  - `revised_draft_probes.yaml`: 18 primary multi-evidence probes.
  - `deferred_or_auxiliary_probes.yaml`: 5 auxiliary single-chunk probes + 2 deferred probes.
  - `revision_log.jsonl`: 25 structured revision log entries tracking every probe's changes and rationale.
  - `revised_source_gold_audit.jsonl`: 18 audited probe records with 100% verified 0-indexed character offsets into full chunk text.
  - `revised_human_review_packet.md`: Comprehensive human review packet with bilingual questions/answers, verifiable proposition tables, minimality counterfactual tables, and review checklists.
  - `repair_summary.md`: Executive summary of repair accounting, methodology, and protocol corrections.
- Validator enhancements: Validator in `tools/story_benchmark/` updated to separate target counts from validity conditions and add intra-fixture duplicate detection. All 11 unit tests passed.

M1-30CH-P-CORRECTION — FIX SOURCE-CONFIRMED GOLD ERRORS: EXECUTED — Fixture Status: PREPARED_PENDING_HUMAN_REVIEW
- Objective: Fix reviewer-identified gold errors confirmed directly against raw chunks.jsonl, synchronize draft probes, audit records, and human review packet, and implement automated regression prevention.
- Fixture Accounting across all 25 probes:
  - Primary multi-evidence validation fixture: 16 probes (100% genuine multi-chunk; 100% multi-chapter; every required chunk strictly necessary under counterfactual analysis).
  - Category distribution in primary fixture: CHRONOLOGY (5), RELATIONSHIP_PROGRESSION (4), CALLBACK (2), TEMPORAL_STATE (2), SPOILER_BOUNDARY (3).
  - Auxiliary single-chunk candidate pool: 6 probes (including retrospective recall probes where prior events are fully detailed within later single chunks).
  - Deferred pool: 3 probes (1 intra-fixture duplicate, 1 dev-set overlap, 1 alternative-evidence probe held due to single-gold evaluator limitation).
- Key Source-Confirmed Error Corrections:
  - Key handoff & naming boundaries: Separated temporary emergency handoff in Ch 22 from ongoing key retention in Ch 25; accurately represented private first-name permission in Ch 24 and polite/neighbor boundaries in Ch 4.
  - Parental discovery grounding: Grounded maternal discovery in Ch 22 strictly on source text (Mahiru resting against the edge of the bed hugging a cushion on her lap; dining tableware discovery); eliminated ungrounded shoe claims and false Ch 23 dependency.
  - Relationship progression cleanups: Grounded physical contact progression across ankle first aid (Ch 13), piggybacking home (Ch 13), and feeding cake (Ch 26); removed over-interpreted balcony distancing and pre-packaged rhetorical conclusions.
  - Retrospective recall segregation: Segregated retrospective recall into auxiliary pool (Ch 2 umbrella lending and cold).
  - Multi-gold evaluator reservation: Deferred probes with alternative valid evidence paths (crepe compensation advice in Ch 20) until evaluator supports multi-gold sets.
- Verification & Test Suite:
  - 100% of character offset spans [char_offset_start:char_offset_end] match raw chunk slices in chunks.jsonl with zero mismatch.
  - Extended validator in `tools/story_benchmark/` with `validate_source_gold_audit_and_partitions()`.
  - Added 6 synthetic negative unit tests in `tests/story_benchmark/test_validate_independent_validation_fixture_v1.py` covering invalid bounds, excerpt mismatches, unmapped chunks/propositions, draft-audit divergence, and partition leaks.
  - Full test suite execution across all 13 test files in `tests/story_benchmark`: 217 / 217 tests passed cleanly in 28.9s (exit code 0; raw log preserved).
- Five private deliverables and test log packaged into `.local/story_integration/otonari_30ch/M1_30CH_P_CORRECTION_PACKAGE.zip`:
  - `corrected_draft_probes.yaml`
  - `auxiliary_and_deferred.yaml`
  - `corrected_source_gold_audit.jsonl`
  - `corrected_revision_log.jsonl`
  - `corrected_human_review_packet.md`
  - `raw_test_log.txt`
- No retrieval, embedding, BGE reranking, or scoring executed; Task Q not started; all probes remain strictly PENDING_REVIEW.

M1_30CH_P_SEMANTIC_FIX — SOURCE SEMANTICS & REQUIRED-EVIDENCE REPAIR: EXECUTED — Fixture Status: PREPARED_PENDING_HUMAN_REVIEW
- Re-read the Japanese source for 9 reviewer-flagged primary probes and revised questions, answers, facts, propositions, source spans, and counterfactual necessity explanations from one generator-backed definition.
- Corrected the inability-to-walk contradiction; removed unsupported tree, laundering, bedroom, contacts/bangs, and "unpolished gem" details; represented the early relationship boundary as Amane's statement rather than a mutual agreement.
- Reframed callback, spoiler-boundary, relationship-progression, chronology, and temporal questions so each required chunk supplies a concrete answer part requested by the question.
- Partition accounting remains 16 primary / 6 auxiliary / 3 deferred because all 9 repaired probes retain source-grounded necessity, not because of a quota. Actual primary structure is 16 multi-chunk and 13 multi-chapter.
- Added complete private artifacts under `.local/story_integration/otonari_30ch/M1_30CH_P_SEMANTIC_FIX/`: `draft_probes.yaml`, `source_gold_audit.jsonl`, `human_review_packet.md`, `revision_log.jsonl`, `auxiliary_and_deferred.yaml`, `validation_report.json`, `raw_test_log.txt`, and `manifest.json`.
- Extended the public validator with complete review-bundle checks: exact source slices, cutoffs, proposition mapping, partition coverage, all-`PENDING_REVIEW` status, review-packet synchronization, derived counts, and manifest hashes.
- Relevant verification passed: fixture validator 18 tests, frozen long-range validator 21 tests, ingestion/corpus 20 tests (59 total, all exit 0). Corpus, segmentation artifacts, and LONG_RANGE_PROBE_V1 hashes remained unchanged.
- Packaged private artifacts as `.local/story_integration/otonari_30ch/M1_30CH_P_SEMANTIC_FIX.zip` (SHA-256 `44fe92f9fffd6eb9f72382b51faad5c0239d024fbdc1072e73d9bb7f3a8e5f87`). No retrieval experiment, K/M/O evaluation, approval, or freeze was performed.

M1-30CH-P-REVIEW-GATE — SOURCE-GROUNDED VALIDATION REVIEW & PRE-FREEZE BLOCKER RESOLUTION: EXECUTED — Fixture Status: PREPARED_PENDING_HUMAN_REVIEW
- Independent source audit across all 25 probes against the full 30-chapter Japanese source (`PARAGRAPH_PACK_V1`, 97 chunks, 96,972 characters).
- Verified 16 primary probes: 100% source-grounded with exact character offset slices [start, end), zero chapter cutoff violations, and confirmed counterfactual necessity (each chunk supplies an essential, non-redundant answer component).
- Critical source finding in auxiliary pool: 3 of 6 auxiliary probes contain severe factual hallucinations carried over from early unverified drafts (V_TEMP_01 claims rolled cabbage in Ch 5; V_SPOIL_03 claims pudding in Ch 16; V_SPOIL_05 claims light bulb replacement in Ch 27; all three terms are completely absent from the 30-chapter Web Novel corpus). Flagged as NEEDS_REVISION / REJECTED in review decision register.
- Formally analyzed the Multi-Gold Evaluator Blocker in `multi_gold_feasibility.md`: formulated schema representation, mathematical metrics (Hit, Recall, Full Evidence Success, MRR), and proved 100% backwards compatibility on single-gold benchmarks. Kept V_CALL_03 in deferred pool until evaluator implementation.
- Prepared comprehensive human review packet in Vietnamese (`review_packet_vi.md`) and decision register (`review_decisions.csv`) covering all 25 probes with default status PENDING_REVIEW (no automated approval granted).
- Extended validator with `validate_review_gate_deliverables()` and added regression unit tests in `tests/story_benchmark/test_validate_independent_validation_fixture_v1.py`.
- Full relevant verification passed: 61 tests (fixture validator 20, frozen long-range validator 21, ingestion/corpus 20; all exit code 0).
- Eight private deliverables packaged in `.local/story_integration/otonari_30ch/M1_30CH_P_REVIEW_GATE/` and `.local/story_integration/otonari_30ch/M1_30CH_P_REVIEW_GATE.zip` (SHA-256 `4d1c1cdcd4889415697603e8e056011aff97d749433b72b68ba83292e53e5ce0`). Zero private data leaked.
M1-30CH-P-PREFREEZE-CORRECTION — PRE-FREEZE EVIDENCE RECONCILIATION & FINAL REVIEW PACKAGE: EXECUTED — Fixture Status: PREPARED_PENDING_HUMAN_REVIEW
- Investigated and resolved historical probe ID inconsistencies: all files on disk consistently use canonical `V_CHRONO_01` to `V_CHRONO_05`; earlier conversational references to `V_CHRO_01`/`03` and deferred `V_CHRO_02` classified as `REPORT_ONLY_TYPO`. Confirmed all 5 previous spot-checks were genuine primary probes (`V_CHRONO_01`, `V_CHRONO_02`, `V_REL_01`, `V_TEMP_02`, `V_SPOIL_01`).
- Completed exhaustive source audit across all 16 genuine primary probes against the 30-chapter Japanese corpus (`PARAGRAPH_PACK_V1`, 97 chunks):
  - 40/40 atomic propositions verified `EXPLICITLY_STATED` in source chunks with 100% exact character offset slice matches [start:end) (zero mismatches).
  - Zero chapter cutoff violations; temporal ordering verified; relationship and boundary semantics accurately represented (Amane's unilateral statements vs mutual agreements).
  - Counterfactual minimality verified for every required chunk (zero redundant padding chunks).
  - Alternative evidence paths documented: adjacent scene chunk `ch013_c0003` for `V_CHRONO_01`; 15 remaining probes verified `NO_ALTERNATIVE_FOUND` within corpus boundaries.
- Finalized auxiliary and deferred disposition:
  - 3 hallucinated auxiliary probes (`V_TEMP_01` rolled cabbage, `V_SPOIL_03` pudding, `V_SPOIL_05` light bulb) designated `REJECT_AS_CURRENTLY_WRITTEN`; prohibited from entering primary benchmark.
  - 3 valid auxiliary probes (`V_TEMP_04`, `V_TEMP_05`, `V_CALL_01`) retained in single-chunk auxiliary pool.
  - Confirmed corrected identity of `V_CALL_03` (Chitose / plush teddy bear / station crepe advice; eliminated erroneous first-name description); held in deferred pool due to multi-gold evaluator constraints.
  - All 25 human decision fields strictly preserved as `PENDING_REVIEW` (no automated approval).
- Evaluator compatibility verified: existing `calculate_metrics` scored 16/16 primary probes consistently. Observed category distribution reported without forced quotas: CHRONOLOGY (5), RELATIONSHIP_PROGRESSION (4), CALLBACK (2), TEMPORAL_STATE (2), SPOILER_BOUNDARY (3).
- Nine private deliverables created under `.local/story_integration/otonari_30ch/M1_30CH_P_PREFREEZE_CORRECTION/`: `canonical_probe_inventory.csv`, `primary_gold_audit.jsonl`, `corrected_human_review_packet_vi.md`, `auxiliary_deferred_disposition.md`, `evaluation_readiness.md`, `correction_log.md`, `validation_report.json`, `raw_test_log.txt`, `manifest.json`.
- Private deliverables packaged as `.local/story_integration/otonari_30ch/M1_30CH_P_PREFREEZE_CORRECTION.zip` (SHA-256 `89c09b85fd01fe1a3ac88d056d149508ddbc2a0350910d8cb5e3067a206990a8`).
- Public validator updated with `validate_prefreeze_correction_deliverables()` and unit tests added. Full relevant test suite passed: 63 tests (fixture validator 22, frozen long-range validator 21, ingestion/corpus 20; exit code 0; raw test log preserved).
- Evaluation readiness discipline maintained: `DATA_PREPARED = true`, `TECHNICAL_VALIDATION_PASSED = true`, `HUMAN_REVIEW_PENDING = true`, `FROZEN = false`, `EVALUATION_ALLOWED = false`. Task Q evaluation remains strictly blocked.

M1-30CH-P-HUMAN-REVIEW-HANDOFF — MULTI-GOLD PROTOCOL RECONCILIATION, V_CHRONO_01 SOURCE AUDIT & HUMAN REVIEW HANDOFF: EXECUTED — Fixture Status: READY_FOR_HUMAN_REVIEW
- Reconciled evaluation-protocol ambiguity:
  - Addressed discrepancy between `INDEPENDENT_VALIDATION_FIXTURE_V1_SPEC.md` / `MANIFEST.yaml` (requiring multi-gold representation before final freeze) and recent proposals to freeze 16 single-gold primary probes.
  - Documented protocol reconciliation in `protocol_reconciliation.md` as `PROPOSED` (awaiting Product Owner formal sign-off; no unilateral modification of pre-registered specifications).
- In-depth source audit of suspected alternative evidence for `V_CHRONO_01`:
  - Investigated adjacent chunk `ch013_c0003` (Mahiru spraining ankle at park, Amane lending hoodie, piggybacking her on the way home) against `ch013_c0004` (dropping her off at the apartment door).
  - Evaluated against 4 strict criteria: (1) not merely contextual, (2) shares ongoing multi-passage action, (3) fully substitutes required evidence for the question, (4) forms a complete minimal alternative gold set: Gold Set 1 (`ch001_c0003`, `ch008_c0003`, `ch013_c0004`) and Gold Set 2 (`ch001_c0003`, `ch008_c0003`, `ch013_c0003`).
  - Under single-gold scoring, returning Gold Set 2 yields Recall@10 = 0.6667 and Full Evidence Success@10 = 0 (artificial false negative).
  - Officially designated `V_CHRONO_01` as `PRIMARY_FREEZE_BLOCKER`. Recommended either deferring `V_CHRONO_01` to freeze 15 strictly single-gold probes, or implementing multi-gold evaluation before freeze.
- Semantic verification provenance and epistemic limits audit:
  - Inspected code provenance for "40/40 atomic propositions = EXPLICITLY_STATED": confirmed 100% exact Unicode character offset slice match in `chunks.jsonl`, but clarified that the `EXPLICITLY_STATED` label was assigned by heuristic script convention rather than an automated semantic prover.
  - Articulated epistemic boundaries across 4 levels: exact character slice match, manual semantic entailment, counterfactual minimality, and corpus-wide alternative search.
- Produced 7 comprehensive human-review handoff deliverables in `.local/story_integration/otonari_30ch/M1_30CH_P_HUMAN_REVIEW_HANDOFF/`:
  1. `protocol_reconciliation.md`
  2. `v_chrono_01_alternative_audit.md`
  3. `semantic_verification_provenance.md`
  4. `human_review_guide_vi.md`
  5. `human_decision_template.csv`
  6. `readiness_and_blockers.md`
  7. `manifest.json`
- Human review package packaged into `.local/story_integration/otonari_30ch/M1_30CH_P_HUMAN_REVIEW_HANDOFF.zip` (SHA-256 `63ea3432525b9a956a27b3abeaad55548e97b6793a65bb006dcb586220950bb0`).
- Validator extended with `validate_human_review_handoff_deliverables()` with flexible decision status validation; regression unit tests added; all 24 validator unit tests passed cleanly.
- Evaluation readiness strictly maintained: `DATA_PREPARED = true`, `TECHNICAL_VALIDATION_PASSED = true`, `HUMAN_REVIEW_PENDING = true`, `FROZEN = false`, `EVALUATION_ALLOWED = false`. Task Q remains strictly blocked until Product Owner sign-off and blocker resolution.

Private chunk text, probes, and review sheets remain LOCAL_ONLY. No LLM / embedding / retrieval external API performed.

M1-30CH-P-FINAL-VALIDATION-FREEZE-CANDIDATE — EXECUTED — Fixture Status: FIX_REQUIRED
- Independently rehashed the 30 raw chapters, paragraph pack, and required prior packages; all critical declared hashes matched.
- Reconstructed 25 candidate probes from source data: 16 primary, 6 auxiliary, and 3 deferred. Human decisions remain pending.
- Re-read all 40 primary propositions against source and neighboring context. Aggregate result: 34 directly explicit, 3 strongly entailed, 1 interpretive inference, 0 ambiguous, and 2 unsupported.
- Probe-level result: 12 pass, 2 need revision, and 2 are blocked. All declared primary sets remain multi-evidence within their current wording, but one has a questionable context split.
- Systematic non-retrieval alternative-evidence audit result: 4 with no complete alternative found, 10 with partial alternatives, 2 with complete alternative gold paths, and 0 uncertain. The two complete paths are primary freeze blockers for the current single-gold evaluator.
- Corrected the historical claim that one deferred callback was multi-gold: its retrospective evidence is self-contained; continued deferral is justified by overlap, not a second complete gold path.
- Recorded `PROPOSED_PROTOCOL_REVISION_MULTI_GOLD_SCOPE` as `PROPOSED_PENDING_PRODUCT_OWNER_APPROVAL`. The current population fails both the original global prerequisite and the proposed per-probe rule.
- Added an unsigned, hash-bound human sign-off workflow and machine-checkable final-package validator. Package mutation makes a separate sign-off stale.
- No retrieval, model scoring, Task Q, human approval, or fixture freeze was performed. `EVALUATION_ALLOWED = false`.

## Next Candidate

M1-30CH-P-BLOCKER-REPAIR-MULTIGOLD — EXECUTED — Fixture Status: READY_FOR_HUMAN_SIGNOFF

- Repaired the four confirmed blockers without running retrieval: two semantic formulations were narrowed to local-source entailment, including removal of an unsupported exact-date assertion, and two chronology probes now contain every verified complete minimal gold path.
- Preserved 16 primary probes with observed category distribution: CHRONOLOGY 5, RELATIONSHIP_PROGRESSION 4, CALLBACK 2, TEMPORAL_STATE 2, SPOILER_BOUNDARY 3. The repaired fixture has 14 single-gold and 2 multi-gold primary probes.
- Final proposition audit: 37 `DIRECTLY_EXPLICIT`, 3 `STRONGLY_ENTAILED`, 0 `INTERPRETIVE_INFERENCE`, 0 `AMBIGUOUS`, and 0 `UNSUPPORTED`.
- Implemented one canonical multi-gold normalizer and shared metric calculator. Hit and MRR use the union of valid evidence; Recall uses the best-compatible valid path; Full Evidence Success accepts completion of any valid path.
- Proved exact single-gold compatibility across all 16 historical primary structures: 160 / 160 values equal for Hit@1/5/10, Recall@1/5/10, Full Evidence Success@1/5/10, and MRR.
- Marked the unapproved narrower protocol proposal `SUPERSEDED_UNAPPROVED_BY_MULTIGOLD_IMPLEMENTATION`; the original stricter prerequisite remains intact.
- Focused validation passed (7 multi-gold metric tests, 38 fixture-validator tests, 21 frozen long-range validator tests, and 20 ingestion/corpus tests). The broader story-benchmark discovery was attempted and is recorded `INCOMPLETE_DUE_TO_TIMEOUT` after 180 seconds, not PASS.
- Generated a new LOCAL_ONLY unsigned package at `.local/story_integration/otonari_30ch/M1_30CH_P_BLOCKER_REPAIR_MULTIGOLD.zip`, SHA-256 `15fbecac77b949d9743e38b80e831e79b283f45a3b76fe521d172d575eb4e301`. The old v1 package/sign-off hash is stale for this lifecycle.
- No retrieval, embeddings, reranker scoring, K/M/O execution, Task Q, human approval, or fixture freeze occurred. `HUMAN_REVIEW_PENDING = true`, `FROZEN = false`, and `EVALUATION_ALLOWED = false`.

## Next Candidate

M1-30CH-P-SIGNOFF-PACKAGE-CONSISTENCY-REPAIR — EXECUTED — Fixture Status: READY_FOR_HUMAN_SIGNOFF

- Correction to the previous entry: the v2 package was not sign-off ready. Its evaluated fixture and its review artifacts came from different lineages. For 9 of 16 primary probes, the question and expected answer that Task Q would evaluate differed from the text shown to the reviewer (36 field mismatches across semantic audit and review guide).
- A new structural audit of v2 also found 21 defects: one probe whose gold set omitted a chunk essential to its reviewed answer (a partial retrieval would have scored Full Evidence Success), two multi-gold probes whose alternative path did not support a proposition as worded, stale or missing minimality records, and 13 evidence excerpts truncated below the span their offsets declared.
- Established one canonical source of truth per primary probe (question, answer, propositions, proposition support, gold sets). Semantic audit, review guide, inventory, and sign-off template are now generated projections; evaluation facts are derived from propositions.
- Added a proposition-support model: each proposition lists the chunks that independently support it, and gold sets must equal the minimal hitting sets of that support. This single rule enforces coverage, minimality, and complete alternative-path representation for single- and multi-gold probes.
- Added validator checks for exact fixture/audit/guide/inventory equality, excerpt-equals-source-slice, stale minimality, and derived facts, with synthetic regression tests (19).
- Source-verified repairs narrowed several propositions and answers to what the source states, and reclassified two hedged claims from explicit to strongly entailed. Final proposition audit: 35 `DIRECTLY_EXPLICIT`, 5 `STRONGLY_ENTAILED`, 0 `INTERPRETIVE_INFERENCE`, 0 `AMBIGUOUS`, 0 `UNSUPPORTED`. Population unchanged: 16 primary (14 single-gold, 2 multi-gold).
- Tests: 19 consistency, 38 fixture-validator, 7 multi-gold, 21 frozen long-range, 20 ingestion; the full story-benchmark discovery completed (264 / 264).
- New LOCAL_ONLY unsigned package `.local/story_integration/otonari_30ch/M1_30CH_P_SIGNOFF_CONSISTENCY_REPAIR.zip`, SHA-256 `fcd147eb57c7b8ab9500c85ad633436524b96a014aa4ef8b68dfdfbf9d4515a6`. The v2 hash `15fbecac77b949d9743e38b80e831e79b283f45a3b76fe521d172d575eb4e301` and the v1 hash are stale and invalid for sign-off.
- No retrieval, K/M/O execution, Task Q, human approval, or fixture freeze occurred. `HUMAN_REVIEW_PENDING = true`, `FROZEN = false`, `EVALUATION_ALLOWED = false`.

## Next Candidate

M1-30CH-P-HUMAN-SIGNOFF-FREEZE-GATE — EXECUTED — Fixture Status: FROZEN

- The Product Owner explicitly authorized decisions for the v3 package. The agent transcribed them verbatim into a separate sign-off artifact bound to the v3 ZIP SHA-256: 16 primary `APPROVED`, 3 auxiliary `REJECTED`, 6 auxiliary/deferred `DEFERRED`, 0 pending. Sign-off SHA-256 `03de5485c07ec84d5e8e32624db23e1e3f22d91ffc11828c4a458005513a9037`.
- The sign-off validated against the exact v3 hash, and the stale v2 hash was rejected in both directions (sign-off against v2 package; v2-hash sign-off against v3 package).
- Freeze gate passed: technical gate, complete sign-off, all primary probes approved, package hash match, privacy, and no Task Q execution. The frozen package was derived from the reviewed ZIP bytes, not an editable directory.
- Frozen fixture version 1: SHA-256 `f07b2d4048f424d8e885221ff4b14f3d572a22bf2e5a405382782ad1672f1dc1`; 16 primary probes (14 single-gold, 2 multi-gold); frozen from Git `37625d5`. `EVALUATION_ALLOWED = true`, `TASK_Q_EXECUTED = false`.
- Added `fixture_freeze.py` (eligibility gate, frozen-package validator, Task Q plan binding to the pre-registered protocol) with 15 synthetic tests.
- Recorded accepted decision `INDEPENDENT_VALIDATION_FIXTURE_V1_FREEZE` in `DECISIONS.md`.
- Task Q is prepared (local run plan bound to the frozen hash) but NOT executed. No K/M/O run, validation score inspection, or post-freeze tuning occurred.

## Next Candidate

M1-30CH-Q-INDEPENDENT-VALIDATION-EXECUTION — EXECUTED — Status: TASK_Q_COMPLETE

- Executed once against frozen fixture `f07b2d40…1dc1` under the unchanged pre-registered protocol, using the frozen K/M/O cores through a new dedicated executor (`run_independent_validation_task_q_v1.py`). All rankings were persisted before any gold label was read.
- Results on 16 held-out primary probes (Top-10):
  - K: Full Evidence Success 10 / 16, Recall 0.8125, Hit 16 / 16, MRR 0.6656.
  - M: Full Evidence Success 11 / 16, Recall 0.8333, Hit 16 / 16, MRR 0.7365.
  - O: Full Evidence Success 11 / 16, Recall 0.8542, Hit 16 / 16, MRR 0.8021.
- O − M: Success 0.0000, Recall +0.0208, Hit 0.0000, MRR +0.0656. Paired bootstrap 95% CI for Success delta [−0.1875, +0.1875]. Discordant pairs 1 / 1; exact McNemar p = 1.0; exact paired permutation p = 1.0. N = 16, so power is limited, and non-significance is not equivalence.
- Descriptive classification: `PREREGISTERED_RULES_DO_NOT_COVER`. The outcome (Success unchanged, Recall up, Hit unchanged, nothing down) matches none of the four pre-registered classes. The executor declared this handling before execution; interpretation is left to the Master Orchestrator.
- Disclosure: a first attempt was terminated by a host session ending before rankings were persisted, gold was read, or any metric existed. It is preserved privately; the second attempt re-ran the identical command.
- The frozen fixture was not modified. No tuning, retry of alternative weights, or new method occurred.

Master Orchestrator interpretation followed: M1 closed for its current research scope (see M1 Closure Note at the top).

M2-01-CANONICAL-STORY-MODEL-DOMAIN-REQUIREMENTS — EXECUTED — Status: M2_01_COMPLETE_READY_FOR_M2_02

- Created `docs/research/m2/M2_CANONICAL_STORY_MODEL_REQUIREMENTS.md`.
- It derives capability groups from the foundation documents and M1 findings: identity, events, time, relationships, entity state, information and knowledge, claims, provenance, spoiler scope, and uncertainty.
- It proposes 18 domain invariants (INV-01 to INV-18), a candidate concept inventory with first-class / uncertain / deferred status, temporal, epistemic, provenance and source-independence requirements, 13 open questions, and acceptance criteria for M2-02.
- Research only: no schema, storage, extraction, or technology choice was made, and nothing was added to `DECISIONS.md`.

M2-02-CANONICAL-STORY-MODEL-CORE-CONCEPTS — COMPLETED — Status: PENDING ORCHESTRATOR REVIEW

- Corrected the M1 lifecycle wording at the top of this file: the research program is closed, and the formal Script Quality Contract is still open.
- Corrected the M2-01 boundary: M2-02 covers logical concepts and boundaries; M2-03 covers Canonical Schema v0.
- Created `docs/research/m2/M2_CORE_CONCEPTS_AND_BOUNDARIES.md`.
- Core thesis: a truth-neutral Proposition is distinct from the canonical Assertion that commits to it, with polarity, epistemic status, validity, evidence sets, derivation, and review.
- Knowledge states are attitude Assertions that embed a Proposition without asserting it. KNOWS and MISTAKEN are derived per view.
- Relationship, Secret, StoryClaim, Alias, and reader knowledge are derived views. Character reveals are events; reader reveal is derived from evidence availability.
- A leak-free as-of view is defined through each Assertion's availability position.
- Proposes an amendment to INV-06: the same distinctions, carried on orthogonal dimensions.
- All 13 M2-01 open questions are resolved or explicitly deferred. Stress tests A–J are represented.
- Research proposal only: no schema, no technology choice, and no `DECISIONS.md` entry.

M2-03-CANONICAL-STORY-SCHEMA-V0 — COMPLETED — Status: PENDING ORCHESTRATOR REVIEW

- Formalized layers L1–L4 as Canonical Story Schema v0, using JSON Schema Draft 2020-12 as notation only; no storage or framework was chosen.
  - `schemas/canonical_story/canonical_story_v0.schema.json`
  - `schemas/canonical_story/predicate_registry_v0.yaml`
  - `docs/research/m2/M2_CANONICAL_SCHEMA_V0.md`
- Added a semantic conformance validator (`tools/canonical_story/conformance_v0.py`) with the normative support-path availability rule. Only SUFFICIENT evidence sets and derivations count, as alternatives.
- Corrected the PARATEXT rule to an authority-policy matter (not accepted as sufficient grounding under `DEFAULT_V0`).
- Synthetic fixtures: stress tests A–J all pass the structural and semantic layers; 17 negative fixtures are each rejected for the expected reason. A machine-readable conformance report is committed.
- Tests: 24 canonical-schema tests pass, with no model, API or network. The standard `jsonschema` package (Draft 2020-12) is now a test dependency.
- Derived concepts (Relationship, Secret, StoryClaim, Alias, KNOWS, MISTAKEN, reader reveal, chronology) are not record types.
- Research proposal only; `DECISIONS.md` is unchanged.

M2-04-AS-OF-PROJECTION-AND-DERIVED-VIEWS — COMPLETED — Status: PENDING ORCHESTRATOR REVIEW

- Declared the Canonical Story tooling dependencies in `requirements-canonical-story.txt` (jsonschema ≥ 4.18 < 5, PyYAML ≥ 6 < 7). Tests now fail loudly, never skip, if they are missing.
- Added the reference projection `tools/canonical_story/view_v0.py`: `project_as_of(document, position)` returns a derived, disposable view. It reuses the shared availability calculator and never mutates its input.
- The view covers:
  - leak-free visibility, including referents and support paths;
  - delayed bound projection;
  - identity, mention and content resolution;
  - canonical commitment status (UNCOMMITTED, OPEN, AFFIRMED, NEGATED, CONTESTED, TIME_SCOPED);
  - KNOWS, MISTAKEN and UNRESOLVED_BELIEF verdicts;
  - reported claims and conflicts, relationship stages, and secrets;
  - reader reveal (valid only under DEFAULT_V0 reliable narration);
  - event occurrence, explicit temporal relations, and conservative functional-conflict diagnostics.
- Tests: 36 projection tests covering stress cases A–J, machine-readable M2-02 §21 snapshots (as of 5, 20 and 22), 10+ spoiler-leak cases, holder-relative safety, contradictions, negated belief content, immutability and determinism. With the 24 schema tests, 60/60 pass; the story_benchmark and story_ingestion regressions also pass.
- Schema v0 and the predicate registry are unchanged. Documentation: `docs/research/m2/M2_AS_OF_PROJECTION_V0.md`. `DECISIONS.md` is unchanged.

M2-05-SIGNED-INFORMATION-SEMANTICS-HARDENING — COMPLETED — Status: PENDING ORCHESTRATOR REVIEW

- **Reproduced first (RED).** Concealed P AFFIRMED with target believing P NEGATED, and the inverse, were reported as secret ENDED instead of ACTIVE. Cause: `Conceals` carried no polarity, so secret matching ignored sign.
- **Correction to the pre-freeze Schema v0** (schema version unchanged; the JSON Schema file needed no change):
  - `SignedInformation = Proposition + polarity`, composed from existing parts rather than a new record.
  - Registry: new `signed_polarity` vocabulary (AFFIRMED / NEGATED). `Conceals` gains `content_polarity`. `Conveys.content_polarity` is restricted to signed polarity. `REVEAL_RESULT` must preserve the Conveys content and polarity, enforced by a new small validator check.
  - `Says` and `Attitude` keep the full polarity vocabulary; OPEN there means an undetermined stance.
- **Projection:** secrets match signed content for holding, learning and UNAWARE. UNAWARE is interpreted as polarity-specific in V0. Reader fields are now signed (`reader_knows_signed_content`, `reader_knows_content_resolution`, `reader_signed_content_status`), replacing M2-04's polarity-unaware `reader_has_canonical_content`.
- **Tests:** 19 new signed-information tests and 2 new negative fixtures (OPEN concealed polarity; reveal flipping polarity). Canonical story suite 79/79; A–J behaviour intact. `DECISIONS.md` unchanged.

M2-06-REAL-SOURCE-CANONICAL-MAPPING-SPIKE — COMPLETED — Status: PENDING ORCHESTRATOR REVIEW

- **Method.** Mapped 10 real cases from the private 30-chapter corpus (identity verified; 3 simple, 4 medium, 3 difficult) by hand into Canonical Story Model v0.
  - Frozen Task Q gold was not used.
  - Schema, registry, validator and projection were unchanged.
  - An in-memory additive "extension probe" tested whether vocabulary gaps are additive.
- **Conformance.** Both private documents (v0 registry; v0 plus additive probe entries) pass the unchanged contract. As-of checks pass 36/36 and 41/41.
- **Fit.**
  - v0 registry as-is: NATURAL 1, ACCEPTABLE 4, AWKWARD 4, NOT_REPRESENTABLE 1.
  - With additive vocabulary: NATURAL 3, ACCEPTABLE 6, AWKWARD 1.
- **Findings.** No blocking model defect. Non-blocking findings:
  - setting-dependent address forms (AddressesAs `functional_on` wrong for real data);
  - duplicate-content propositions accepted (identity by content not enforced);
  - missing condition, emotion, ownership, intention and habitual vocabulary;
  - existential content, resolution propagation into embedding propositions, omission causation, focalization, non-assertive speech acts, and conditional bounds.
- **Recommendation.** READY_FOR_M2_FREEZE_REVIEW, conditional on an additive registry extension, the AddressesAs correction, and a duplicate-proposition conformance rule.
- **Artifacts.**
  - Private package `M2_06_REAL_MAPPING_V1.zip`, SHA-256 `1d3f4cc93965c916071b11a451c54b8adcc7886a4ec4f1086b2e302ea7312e93`; not committed.
  - Public sanitized result `benchmarks/m2_canonical_model/REAL_SOURCE_MAPPING_SPIKE_V1_RESULT.yaml` and `docs/research/m2/M2_REAL_SOURCE_MAPPING_SPIKE.md`.
- M2 is not closed. `DECISIONS.md` is unchanged.

M2-07-CANONICAL-STORY-PRE-FREEZE-HARDENING — COMPLETED — Status: M2_07_FREEZE_CANDIDATE_READY (PENDING ORCHESTRATOR REVIEW)

- **Context.** M2-06 was accepted with no blocking defect; freeze was not authorized until three conditions were met.
- **Registry `predicate_registry/v0.1`** (schema stays `canonical_story/v0`):
  - added `PhysicalCondition`, `EmotionToward`, `Intends` (holder-relative), `Owns`, `Habitually`;
  - `BEHAVIOUR_SUGGESTS_STATE` may conclude `EmotionToward`;
  - `AddressesAs` no longer declares `functional_on`. No `setting` argument was added; address context is a recorded limitation.
- **Validator.** Duplicate concrete proposition content is rejected (placeholders exempt). Negative fixture 20.
- **Real-source re-validation against the committed registry.** Same 10 cases, annotations unchanged apart from mechanical predicate migration. Conformance PASS; as-of checks 54/54.
  - Fit: NATURAL 3, ACCEPTABLE 6, AWKWARD 1, NOT_REPRESENTABLE 0. All three difficult cases ACCEPTABLE.
  - One rating (CASE_REAL_05) is a disclosed borderline judgement for the Orchestrator to confirm.
- **Tests.** Canonical story 99/99; story_benchmark 298/298; story_ingestion 20/20.
- **Not changed.** Schema, projection, and the known limitations listed in `docs/research/m2/M2_PRE_FREEZE_REVIEW.md` §8. Polarity-specific UNAWARE remains PROVISIONAL / NOT REAL-SOURCE VALIDATED.
- **Artifacts.**
  - `benchmarks/m2_canonical_model/CANONICAL_STORY_V0_FREEZE_CANDIDATE.yaml` (`freeze_status: CANDIDATE_PENDING_ORCHESTRATOR_REVIEW`; binds schema, registry, validator, projection and M2 documents by SHA-256).
  - `docs/research/m2/M2_PRE_FREEZE_REVIEW.md` (includes registry governance).
  - Private package `M2_07_PRE_FREEZE_V1.zip`, SHA-256 `2b1d65a9ea43f646be519577ec60cc43d3ae64108de97e3b9963670baadf5eaf`; not committed.
- Validation covers one 30-chapter story in one genre with one primary annotator. M2 is not frozen. `DECISIONS.md` is unchanged.

M2-08-FREEZE-CANONICAL-STORY-MODEL-V0 — COMPLETED — Status: M2_08_CANONICAL_STORY_V0_FROZEN

- **Authorization.** The Master Orchestrator accepted M2-07, confirmed CASE_REAL_05 as ACCEPTABLE, accepted the registry governance policy, and approved the freeze. The agent transcribed that authorization and did not originate it.
- **Canonical Story Model v0: FROZEN / ACCEPTED** (`DECISIONS.md` DEC-016).
  - Schema `canonical_story/v0`; registry `predicate_registry/v0.1`; authority policy `DEFAULT_V0`.
  - Freeze record: `benchmarks/m2_canonical_model/CANONICAL_STORY_V0_FROZEN.yaml`, SHA-256 `bde15f84b6e72a202a833622ff1fe0822d6d3b5a3e926c1195b437a348b9034e`.
  - Candidate commit `61ac00a8ff601af4b8f51a4815b3a6e1a095e6b9`. The candidate manifest is kept unchanged as history.
- **Freeze gate (re-run before the record was written).**
  - All 11 bound artifacts match the candidate hashes; none was edited.
  - Private package `M2_07_PRE_FREEZE_V1.zip` matches its SHA-256 and its internal manifest (18 entries).
  - Tests: canonical story 99/99, story_benchmark 298/298, story_ingestion 20/20.
  - Private real-source document against the committed contract: structural PASS, semantic PASS, as-of 54/54.
- **No model change.** Schema, registry, validator, projection and tests are untouched in this task.
- **Known limitations** are recorded in the freeze record and DEC-016 as accepted for V0, not solved.
- **Immutability.** Frozen artifacts are never silently modified in place. Additive registry changes create `predicate_registry/v0.2`; breaking changes need a new version, architecture review, migration implications and renewed conformance evidence.
- **Scope.** Validation covers one 30-chapter story in one genre with one primary annotator. The freeze is a V0 engineering contract, not universal ontology completeness.
- This is the final M2 research record. The M1 Formal Script Quality Contract remains OPEN. M3 has not started and the roadmap is unchanged.

M1-FORMAL-SCRIPT-QUALITY-CONTRACT-V0-CANDIDATE — COMPLETED — Status: M1_SCRIPT_QUALITY_V0_CANDIDATE_READY (PENDING ORCHESTRATOR REVIEW)

- **Purpose.** Formalize what a high-quality, grounded storytelling script must satisfy. The task defines the standard. It ran no model, proved nothing about the current Writer or critics, and did not freeze the contract.
- **Artifacts.**
  - `docs/contracts/SCRIPT_QUALITY_CONTRACT_V0.md` (candidate, 22 sections).
  - `benchmarks/m1_script_quality/SCRIPT_QUALITY_CONTRACT_V0_CANDIDATE.yaml` (`status: CANDIDATE_PENDING_ORCHESTRATOR_REVIEW`).
  - `benchmarks/m1_script_quality/evaluations/HUMAN_REVIEW_TEMPLATE.md` upgraded from provisional to candidate.
  - `tests/script_quality/` (25 deterministic consistency tests).
- **Contract shape.**
  - 17 hard invariants in 7 hard gates: factual grounding, epistemic integrity, temporal/state integrity, spoiler discipline, necessary coverage, output integrity, request compliance.
  - One failure taxonomy (parent/subtype) that keeps every provisional category and places all 8 H6b residual families as subtypes.
  - Four severity levels defined by narrative impact; "material" means HIGH or CRITICAL.
  - 8 soft narrative dimensions judged for appropriateness under a Narrative Profile, never averaged with gates.
  - Verdicts FAIL / REVIEW_REQUIRED / PASS / PASS_WITH_MINOR_EDITS, decided by gates first, then usability and edit cost.
  - Length, style, tone and spoiler mode are Narrative Profile or request constraints, not universal standards.
- **Validator evidence (history, not part of the standard).** H1, H2, H6: PARTIALLY_SUPPORTED. H6b: SUPPORTED as a narrow comparative claim, with 22 of 33 reference issues still missed. H7: Stage A development evidence only (RUN_0010 strict mechanical contract PASS); Stage B not executed; confirmatory verdict NOT_EVALUATED.
- **Consequence recorded in the contract.** In v0 the semantic gates need a human audit; absence of automated findings is not a pass.
- **Disclosed limitations.** One story and early controlled runs; Project Owner reviews still pending; the rubric has not yet been exercised by a human reviewer on a real script; no calibrated automatic thresholds; coverage is defined conceptually only.
- **Recommendation.** READY_FOR_M1_CONTRACT_FREEZE_REVIEW. The contract is not frozen. `DECISIONS.md`, `ROADMAP.md` and all frozen M2 artifacts are unchanged. M3 has not started.

M1-SCRIPT-QUALITY-V0-OPERATIONAL-DRY-RUN — COMPLETED — Status: M1_SCRIPT_QUALITY_V0_FIX_REQUIRED

- **Purpose.** Test whether a reviewer can apply the candidate contract from request, truth boundary and script through to findings, gates, ratings, edit cost and verdict. No Writer or critic was tested and no model was run.
- **Method.** An AI reviewer applied the unchanged contract to RUN_0003 (Script A) and RUN_0004 (Script B) against the same Story Brief. The first-pass reviews were committed (`8835b4b`) before the historical reviews were opened. This is not the independent human review the contract requires. The reviewer had seen parts of the historical record earlier in the same session, so agreement with it is not independent confirmation.
- **Results (dry-run trace).**
  - Script A: 29 findings (1 HIGH, 9 MEDIUM, 19 LOW); two gates fail; PACING 2; edit cost MAJOR; verdict FAIL.
  - Script B: 19 findings (4 MEDIUM, 15 LOW); no gate fails; edit cost MODERATE; verdict PASS_WITH_MINOR_EDITS.
  - Strict contract verdict for both: REVIEW_REQUIRED, because no human audited the semantic gates.
- **What worked.** All seven gates, the taxonomy, impact-based severity for story-truth findings, the story-claim test (21 passages correctly left unflagged), soft dimensions, edit cost and the verdict order. A verdict sanity matrix (V1–V8) passes and the verdict logic is exhaustive.
- **Semantic gap found (blocking).** The contract says `GATE_REQUEST_COMPLIANCE` fails when the requested length is not met, but its severity rules make a length finding MEDIUM at most, so the gate can never fail on length. RUN_0003 (1648 words against 900–1100) gets `GATE_CONDITIONAL` and reaches REVIEW_REQUIRED only through edit cost. Repairing this changes hard-gate or severity semantics, so the candidate was not modified.
- **Other issues recorded (non-blocking).** Missing subtype for invented speech; no fidelity rule for reconstructed quotes; no tie-break between spoiler and certainty inflation; undefined finding granularity; template gaps (request record, provisional versus contract verdict).
- **Human-audit requirement.** Retained. Current critics are advisory. H7 Stage B is not executed; H7 confirmatory verdict remains NOT_EVALUATED.
- **Artifacts.** `benchmarks/m1_script_quality/evaluations/CONTRACT_V0_DRY_RUN/` (two reviews, summary, cross-check and findings); `tests/script_quality/test_verdict_sanity_v0.py`.
- **Recommendation.** SCRIPT_QUALITY_V0_NEEDS_REPAIR. The contract is not frozen. `DECISIONS.md`, `ROADMAP.md`, the candidate contract files and all frozen M2 artifacts are unchanged. M3 has not started.

M1-SCRIPT-QUALITY-V0-CANDIDATE-REPAIR — COMPLETED — Status: M1_SCRIPT_QUALITY_V0_REPAIRED_READY_FOR_FREEZE_REVIEW

- **Orchestrator decision applied.** `GATE_REQUEST_COMPLIANCE` stays a real hard gate. Severity semantics were repaired so that request and output violations can be material by impact and repair scope. No percentage bands were introduced.
- **Severity.** Severity now measures impact on the audience's understanding or on the correctness and usability of the requested deliverable. The four levels are unchanged. Request-compliance and output-integrity severity tables were added.
- **Calibration examples.** RUN_0003 (900–1100 requested, 1648 recorded, about one third to remove across the script, edit cost MAJOR) is HIGH and fails the gate. A small local overrun is MEDIUM and makes the gate conditional. Severity is a review judgement from repair scope, not a calculation.
- **Clarifications.** Dialogue is judged by meaning; one finding may carry several violation tags and counts once; free indirect thought is one finding per assertion; a hedged guess with an unclear speaker is UNDETERMINED; cumulative escalation has its own record and members keep their severities; finding granularity is defined.
- **Taxonomy.** Added `INVENTED_SPEECH` and `UNSUPPORTED_DESCRIPTIVE_ATTRIBUTE` under `UNSUPPORTED_INVENTION`. Earlier IDs remain valid.
- **Template.** Request record first; escalation table; `REVIEW_TRACE_VERDICT` separated from `OFFICIAL_CONTRACT_VERDICT`. An AI-only review cannot yield an official PASS.
- **Unchanged.** Verdict labels and order; human audit of the semantic gates; H7 Stage B not executed, confirmatory verdict NOT_EVALUATED.
- **Dry-run history.** The locked first-pass files are untouched (hashes verified by test). `POST_REPAIR_NOTE.md` and `POST_REPAIR_REEVALUATION.yaml` re-derive only the affected logic: RUN_0003 length HIGH, request gate FAIL, trace verdict FAIL; RUN_0004 unchanged.
- **Identity.** Version stays `SCRIPT_QUALITY_CONTRACT/v0` (never frozen). Candidate status: `CANDIDATE_REPAIRED_PENDING_ORCHESTRATOR_FREEZE_REVIEW`.
- **Tests.** script_quality 55/55; canonical_story 99/99; story_benchmark 298/298; story_ingestion 20/20.
- The contract is not frozen. `DECISIONS.md`, `ROADMAP.md` and all frozen M2 artifacts are unchanged. M3 has not started.

M1-FREEZE-SCRIPT-QUALITY-CONTRACT-V0 — COMPLETED — Status: M1_SCRIPT_QUALITY_V0_FROZEN_M1_CLOSED

- **Authorization.** The Master Orchestrator accepted the candidate design, the operational dry-run and the pre-freeze repair, and authorized the freeze. The agent transcribed that authorization and did not originate it.
- **Script Quality Contract v0: FROZEN / ACCEPTED** (`DECISIONS.md` DEC-017).
  - Normative artifacts: `docs/contracts/SCRIPT_QUALITY_CONTRACT_V0.md`, `benchmarks/m1_script_quality/SCRIPT_QUALITY_CONTRACT_V0.yaml`, `benchmarks/m1_script_quality/evaluations/HUMAN_REVIEW_TEMPLATE.md`.
  - Freeze record: `benchmarks/m1_script_quality/SCRIPT_QUALITY_CONTRACT_V0_FREEZE_RECORD.yaml`, SHA-256 `a7b8c07e6a4d63f62b521a0ba5401fb40db3e02e4a646a52d9fd77aee2c06031`.
  - Authorized candidate commit `7fb410570107954e920893458ca30444b29d2adb`. The candidate YAML and the dry-run files are kept unchanged as history.
- **Freeze gate (before any edit).** Candidate facts verified (version, repaired status, RUN_0003 length HIGH and request gate FAIL, RUN_0004 request gate PASS, human audit required, H7 NOT_EVALUATED). Tests: script_quality 55/55, canonical_story 99/99, story_benchmark 298/298, story_ingestion 20/20. All 11 frozen M2 artifact hashes match.
- **No semantic change.** The frozen YAML equals the repaired candidate apart from status and release metadata (checked by test). The Markdown contract and the template changed in status lines only.
- **Human-audit rule frozen.** Semantic hard gates need a human audit before an official PASS or PASS_WITH_MINOR_EDITS. An AI or model-assisted review yields only a trace verdict.
- **H7 not upgraded.** Stage A is development evidence only; Stage B is not executed; confirmatory verdict NOT_EVALUATED.
- **Not claimed.** No current Writer, critic or pipeline is shown to satisfy the contract. The M9 Script Quality Gate is not evaluated.
- **Accepted limitations.** Narrow evidence base; independent human use of the rubric pending; no inter-reviewer agreement measurement; no calibrated automatic thresholds; incomplete critic detection; coverage procedure not operationalized; long-range script behaviour untested; materiality needs reviewer judgement.
- M1 is COMPLETE / FROZEN. M2 remains COMPLETE / FROZEN (DEC-016), untouched. M3 is READY TO START and has not been started. `ROADMAP.md` is unchanged.

M3-01-LIGHT-NOVEL-INGESTION-CONTRACT-AND-ADAPTER-BASELINE — COMPLETED — Status: M3_01_LIGHT_NOVEL_ADAPTER_BASELINE_READY_FOR_ORCHESTRATOR_REVIEW

- **Purpose.** Establish a source-generic Light Novel ingestion contract and a deterministic baseline adapter. M3 records where evidence came from; it interprets nothing.
- **Contract `LIGHT_NOVEL_INGESTION/v0`** (research baseline, not frozen): `docs/research/m3/M3_LIGHT_NOVEL_INGESTION_CONTRACT_V0.md`.
  - Manifest schema with caller-supplied opaque ids, unique order, SHA-256 per document; path is metadata only.
  - `SourceDocument.version` is the SHA-256 of the exact bytes. Document identity and version are distinct.
  - Corpus fingerprint binds contract version, story, stream and the ordered document ids and versions; location does not affect it.
  - No text normalization: bytes are hashed, strictly decoded and sliced.
  - `PARAGRAPH_SEGMENT_V0`: each run of non-blank lines is one segment; a long paragraph is never split. A SourceSegment is a provenance unit, not a retrieval chunk.
  - `DiscoursePosition` key is [document order, segment ordinal]. It is presentation order, not story time.
  - `TEXT_RANGE_V0` locator with exact character (code point) and byte ranges and a text hash.
  - Opaque deterministic segment ids derived from the document version; a changed document gets new segment ids.
  - `SourcePassageRef` for exact sub-spans. The adapter creates no EvidenceRef; a helper materializes one only when the caller supplies the role.
- **Adapter.** `tools/story_ingestion/light_novel_adapter_v0.py` emits a canonical source-layer skeleton (story, source documents, source segments; all later collections empty) that passes the frozen `canonical_story/v0` validator, plus a deterministic report. It fails closed.
- **No M4 work.** No entities, events, mentions, propositions, assertions or evidence roles. No model, network or database.
- **Tests.** story_ingestion 70/70 (50 new, 20 existing paragraph-pack tests unchanged); canonical_story 99/99; script_quality 64/64; story_benchmark 298/298.
- **Tracked-sample smoke.** Five already-tracked sample documents: 353 segments, all round-trips pass, skeleton conforms. Only mechanical data is recorded. The private corpus was not used.
- **Historical `PARAGRAPH_PACK_V1`.** Unchanged (hash checked by test). It is retrieval-benchmark infrastructure, not the M3 contract; no code is shared.
- **Frozen contracts.** M1 and M2 frozen artifacts are hash-identical. `DECISIONS.md` and `ROADMAP.md` are unchanged.
- **Result.** `benchmarks/m3_ingestion/M3_01_LIGHT_NOVEL_ADAPTER_BASELINE_RESULT.yaml`.
- M3 is IN PROGRESS, not complete. M3-02 and M4 have not started.

M3-02-PRIVATE-CORPUS-INGESTION-AND-LEGACY-PROVENANCE-VALIDATION — COMPLETED — Status: M3_02_PRIVATE_VALIDATION_READY_FOR_FREEZE_REVIEW

- **Context.** M3-01 was accepted. This task validated the unchanged baseline on the private 30-document controlled corpus. The adapter, schema and contract were not modified.
- **Identity.** 30 documents and the 97 historical chunks match their recorded hashes and the historical fingerprint.
- **Full ingestion.** 30 documents, 1519 segments; every character and byte round-trip verified; no normalization; no non-blank text outside segments; canonical structural and semantic conformance PASS. M3 corpus fingerprint `ce0f493329ecc68bbb7b7c1e7d4c81de4d654d3c73505dd91e0a9d061c3ce370`.
- **Determinism.** Two independent process runs are byte-identical.
- **Segmentation profile.** Segment length p50 52, p99 191, max 299 characters; no segment over 1200. 938 single-line and 581 multi-line segments. 5 LF documents and 25 CRLF documents, no byte-order mark.
- **Audit (AI reviewer, private).** Two source formatting styles. 16 segments in 16 documents join a heading or author note with adjacent story text because the source has no blank line there. No segmentation defect and no adapter bug.
- **Segmentation verdict.** PARAGRAPH_SEGMENT_V0_ACCEPTABLE_WITH_LIMITATION. The 16 mixed segments were judged non-blocking (no text lost; every line addressable by an exact sub-span; roles attach to spans). This judgement is put to the Orchestrator; a strict reading would call for repair.
- **Legacy traceability.** All 97 historical chunks trace to M3 segments: 2 single-segment, 95 multi-segment, 0 untraceable. All 1519 segments are claimed exactly once. No real hard-split chunk exists; the sub-segment case was shown on synthetic text.
- **Passage references.** 1519 whole-segment references built and verified. No evidence role was assigned to real text.
- **Tests.** story_ingestion 70/70; canonical_story 99/99; script_quality 64/64; story_benchmark 298/298. M1 and M2 frozen hashes unchanged.
- **Artifacts.** `benchmarks/m3_ingestion/M3_02_PRIVATE_CORPUS_VALIDATION_RESULT.yaml`; `docs/research/m3/M3_PRIVATE_CORPUS_INGESTION_VALIDATION.md`. Private package SHA-256 `1f3b45f1019bbc91cef9e77b129530e25a7e5905b98b22013b3eb095cbdd9bd9`; not committed.
- **Recommendation.** READY_FOR_M3_INGESTION_CONTRACT_FREEZE_REVIEW, with two contract clarifications proposed for the freeze. M3 is not frozen. `DECISIONS.md` is unchanged. M4 has not started.

M3-03-FREEZE-LIGHT-NOVEL-INGESTION-V0 — COMPLETED — Status: M3_INGESTION_V0_FROZEN_M3_CLOSED

- **Authorization.** The Master Orchestrator accepted M3-01 and M3-02, classified issue I-01 as KNOWN_LIMITATION / NON_BLOCKING, and authorized the freeze. The agent transcribed that authorization and did not originate it.
- **Light Novel Ingestion Contract v0: FROZEN / ACCEPTED** (`DECISIONS.md` DEC-018).
  - Contract `LIGHT_NOVEL_INGESTION/v0`; segmentation `PARAGRAPH_SEGMENT_V0`; locator `TEXT_RANGE_V0`; passage reference `SOURCE_PASSAGE_REF_V0`; canonical dependency `canonical_story/v0` + `predicate_registry/v0.1`.
  - Freeze record: `benchmarks/m3_ingestion/LIGHT_NOVEL_INGESTION_V0_FROZEN.yaml`, SHA-256 `3839a5a94170c4619f65257ae4d0f1f468e979fd5c991afce315e81bd2fd032d`.
  - Authorized validation commit `11e66b40fe1e1d5c88898e13826801b87ed3269e`.
- **Normative versus reference.** The contract document and the manifest schema are normative. `light_novel_adapter_v0/0.1.0` is the validated reference implementation, not the only possible conforming one.
- **Clarifications frozen with the contract.** A SourceSegment is a mechanical provenance unit and is not guaranteed to be semantically homogeneous. Evidence roles are assigned to exact evidence spans, never inferred for a whole segment. Segment granularity follows source formatting.
- **I-01 accepted for V0.** 16 mixed-content segments. Accepted behaviour, not claimed to be ideal.
- **No semantic change.** The adapter, the manifest schema and all validation evidence are byte-identical to the validation commit. Only the contract document changed (status and clarifications).
- **Freeze gate (before any edit).** Private package SHA-256 and internal manifest verified (19 files); core M3-02 results re-read from public and private evidence; tests story_ingestion 70/70, canonical_story 99/99, script_quality 64/64, story_benchmark 298/298; M1 and M2 frozen hashes exact.
- M1 COMPLETE / FROZEN (DEC-017). M2 COMPLETE / FROZEN (DEC-016). M3 COMPLETE / FROZEN (DEC-018). M4 is READY TO START and has not been started. `ROADMAP.md` is unchanged.

M4-01-STORY-EXTRACTION-CONTRACT-AND-EVALUATION-PROTOCOL — COMPLETED — Status: M4_01_EXTRACTION_CONTRACT_READY_FOR_ORCHESTRATOR_REVIEW

- **Purpose.** Define what an extractor may emit into the frozen Canonical Story Model, what grounding is required, and how extraction is evaluated. The task defines the measuring stick. It selected no model and ran no extraction.
- **Contract `STORY_EXTRACTION/v0`** (research baseline, not frozen): `docs/research/m4/M4_STORY_EXTRACTION_CONTRACT_V0.md`.
  - `ExtractionScope` and the `STORY_EXTRACTION_BATCH/v0` envelope are process records, not story records. Candidate records use only frozen canonical shapes; parallel semantic records are rejected.
  - Validation: base canonical document plus candidate records, merged deterministically, then checked by the frozen validator.
  - Evidence: every evidence reference has an exact span and an explicitly chosen role; no default role; one segment is not one role; context-only passages and prior canonical context are never evidence; nothing after the as-of boundary.
  - Review: automated output is AUTOMATED_EXTRACTION and UNREVIEWED; confidence is not truth; human confirmation needs a recorded human review.
  - Semantics kept from M2: mention is not entity; an event record is not an occurrence; holder-relative content is not canonical truth; states keep open ends unless evidence bounds them; no stored relationship, knowledge or secret verdicts; only registered derivation rules.
- **Evaluation protocol** (`docs/research/m4/M4_EXTRACTION_EVALUATION_PROTOCOL_V0.md`): layers L0–L5; alignment by evidence and content, never by id; assertion precision and recall, grounding precision and recall, epistemic, role and resolution accuracy; an explicit unsupported-assertion rate; and the strict endpoint FULL_CANONICAL_CASE_SUCCESS.
- **Tooling.** `tools/story_extraction/extraction_contract_v0.py` (validate and merge) and `evaluate_extraction_v0.py` (evaluator skeleton). Neither extracts anything or calls a model.
- **Synthetic fixtures.** 26 cases built on the frozen M3 adapter; all gold batches conform; perfect predictions with different ids succeed on all 26; 15 negative variants are caught with the expected failure codes and 2 are rejected by the frozen validator. Gold is agent-authored and UNREVIEWED.
- **Dev / holdout.** The private M2 real-source mappings are development evidence only. No holdout case or answer was selected.
- **Open questions.** Nine evaluation questions (span tolerance, mention-less entities, identity classes, event granularity, free-text literals, materiality, gold completeness and others) are left open for M4-02 instead of being settled by a heuristic.
- **Tests.** story_extraction 39/39; story_ingestion 79/79; canonical_story 99/99; script_quality 64/64; story_benchmark 298/298. M1, M2 and M3 frozen hashes unchanged.
- **Result.** `benchmarks/m4_extraction/M4_01_EXTRACTION_CONTRACT_BASELINE_RESULT.yaml`. `DECISIONS.md` and `ROADMAP.md` are unchanged. M4-02 and M5 have not started.

M4-02-REAL-SOURCE-DEV-GOLD-AND-EVALUATION-CALIBRATION — COMPLETED — Status: M4_02_REAL_SOURCE_CALIBRATION_READY_FOR_HOLDOUT_REVIEW

- **Context.** M4-01 was accepted. This task calibrated the evaluator on real-source DEVELOPMENT material only. No holdout passage was selected, no holdout gold was written, no model was run.
- **Development population.** 14 cases from material already exposed: 10 converted from the earlier real-source canonical mapping onto M3 provenance, 1 reference-resolution case, 3 mixed heading/author-note/prose segments. 102 gold assertions (98 required, 4 acceptable optional), 121 evidence references. Private; nothing with source prose is committed.
- **Gold status.** AGENT_DRAFT_GOLD / NOT_HUMAN_CONFIRMED: method HUMAN_ANNOTATION, review UNREVIEWED. All 14 gold batches pass the frozen validator with source spans verified.
- **Profile.** `STORY_UNDERSTANDING_CORE_V0`, a development extraction profile, not a canonical record and not universal.
- **Questions.** Q1, Q2, Q6, Q7, Q8, Q9 RESOLVED. Q3, Q4, Q5 PARTIALLY_RESOLVED, each operational with an explicit route to human adjudication. None deferred; no hidden blocker.
  - Span rule: containment inside one segment; exact span in mixed-role segments. No percentage.
  - Unmatched predictions on real text are GOLD_UNMATCHED_PENDING_ADJUDICATION, not hallucinations, until a reviewer decides.
  - Materiality of an unsupported assertion comes from its severity (HIGH or CRITICAL), not from its code.
  - Gold completeness is relative to the profile and case objective: 4 cases COMPLETE_FOR_PROFILE, 10 UNCERTAIN.
- **Evaluator** `evaluate_extraction_v0/0.2.0`. Two alignment defects were found by stressing real cases and repaired (state histories; events named only by a validity bound).
- **Dry evaluation.** 67 controlled variants derived from gold, all with the expected outcome, no alignment ambiguity. Adjudications were made by the AI agent on those variants, not by a human and not on model output.
- **Tests.** story_extraction 71/71; story_ingestion 79/79; canonical_story 99/99; script_quality 64/64; story_benchmark 298/298. M1, M2 and M3 frozen hashes unchanged.
- **Artifacts.** `benchmarks/m4_extraction/M4_02_REAL_SOURCE_DEV_CALIBRATION_RESULT.yaml`; protocol document updated to REAL-SOURCE DEVELOPMENT CALIBRATED / NOT FROZEN. Private package SHA-256 `a991921d0ca0afb5643948346acc407a84e17206bd6d0692c362d86de47da809`; not committed.
- **Recommendation.** READY_FOR_M4_FRESH_HOLDOUT_SELECTION. `DECISIONS.md` and `ROADMAP.md` are unchanged. M4-03 and M5 have not started.

## M4-03-FRESH-HOLDOUT-SELECTION-ANNOTATION-AND-SEALING — EXECUTED — Status: M4_03_FRESH_HOLDOUT_V1_SEALED

- **Scope.** Select, annotate and seal a fresh extraction holdout. No extractor, model, prompt, prediction or scoring. `STORY_EXTRACTION/v0` is not frozen.
- **Claim boundary.** The holdout supports fresh source-span validation within the same story and corpus. It does not support new-story, new-genre or new-language generalization, or independent human annotation.
- **Selection.** Protocol `M4_FRESH_HOLDOUT_SELECTION_V1`: 1519 segments, 1251 semantically exposed, 88 in the exposure halo, 180 free; 146 eligible anchors; 12 cases from 12 documents, 73 segments, all in the first pass. No candidate met a preregistered rejection criterion; no replacement.
- **Two locks.** Selection lock hashes were committed (`2174a31`) before any gold was written. Gold and input packages were then built and hashed.
- **Gold.** Agent draft, `AGENT_DRAFT_SEALED_GOLD` / `NOT_HUMAN_CONFIRMED`, every assertion `UNREVIEWED`. Profile `STORY_UNDERSTANDING_CORE_V0`. 12/12 `COMPLETE_FOR_PROFILE`; 83 required and 27 optional assertions; 85 evidence refs. All 12 cases pass 12 integrity checks, including frozen M2 conformance. Six protocol issues recorded where the registry could not express stated content.
- **Packages.** Input and gold are separate private archives with separate hashes; the input package is checked to contain no gold field. A private blindness manifest forbids gold access before predictions are locked and hashed.
- **Scorer.** `M4_EVALUATION_PROTOCOL_SNAPSHOT_V1` binds the evaluation protocol, evaluator, batch contract, tests and profile definition by hash; a test fails if any changes.
- **Contamination rule.** Gold may not be used for prompt, few-shot, model, threshold, alignment or evaluation-rule tuning. Gold opened before prediction lock makes the holdout `CONTAMINATED`.
- **Records.** `docs/research/m4/M4_FRESH_HOLDOUT_PROTOCOL_V1.md`, `benchmarks/m4_extraction/M4_03_FRESH_HOLDOUT_SEAL_RESULT.yaml`, `benchmarks/m4_extraction/M4_EVALUATION_PROTOCOL_SNAPSHOT_V1.yaml`. `DECISIONS.md` and `ROADMAP.md` are unchanged.

## M4-04A-GEMINI-API-TRANSPORT-AND-KEY-POOL-PREP — COMPLETED — Status: M4_04A_GEMINI_RUNTIME_READY_FOR_USER_KEYS

- **Protocol change.** The local Qwen/Ollama exploration was stopped for runtime and thermal cost and classified `ABORTED_EXPLORATORY_PRESELECTION`. It occurred before extractor lock, holdout input access, predictions, or gold access and is ineligible for baseline selection.
- **Runtime prepared.** `GEMINI_TRANSPORT_V1` isolates the official `google-genai` SDK. `GEMINI_KEY_POOL_V1` provides deterministic project-aware scheduling, whole-project 429 cooldown, per-slot auth disable, bounded 5xx/network retry, and fail-closed behavior. No local or alternate-model fallback exists.
- **Security.** `.env` variants are ignored and `.env.example` contains blank credential placeholders only. Secrets remain private in memory and are excluded from public metadata, results, exceptions, and representations. A safe config check reports counts only.
- **Prompt and validation.** A contract-driven base prompt was prepared without holdout content. Provider JSON mode does not replace local `STORY_EXTRACTION_BATCH/v0` and `canonical_story/v0` validation. Transport retry does not perform structural repair.
- **No execution.** Live Gemini calls: 0. Model discovery: not run. Exact model: NOT SELECTED. Extractor: NOT LOCKED. Holdout input: NOT OPENED. Holdout gold: SEALED / NOT OPENED. Holdout predictions: NOT RUN.
- **Integrity.** The frozen M4 evaluation snapshot and all frozen M1/M2/M3 artifacts are unchanged. M5 is NOT STARTED.

M4 — Story Extraction: IN PROGRESS. M4-01 and M4-02 are ACCEPTED. M4-03 is `FRESH HOLDOUT V1 SEALED`. M4-04A is `GEMINI API RUNTIME PREPARED / WAITING FOR USER CREDENTIALS`.

## M4-04B1-GEMINI-TRANSPORT-RESILIENCE-AND-LOAD-SAFETY-GATE — EXECUTED — Status: GEMINI_TRANSPORT_RESILIENCE_V1_LIVE_GATE_FAIL

- **Offline resilience.** 35 deterministic fault-injection tests and a 500-request concurrent scheduler simulation passed. Concurrency, bounded queueing, project RPM/TPM accounting, separated retry/failover counters, hard cap of 3 provider attempts, project circuit breaker, secret sanitation, and fail-closed behavior are implemented.
- **Credential safety.** Seven unlabeled slots were detected. Live execution used one unknown slot conservatively and did not claim independent quota or fan out across keys.
- **Preregistered live smoke.** Twelve tiny synthetic requests, concurrency 2, output cap 128, configured `gemini-3.7-flash` used only as the transport smoke model. All requests terminated; 18 provider attempts; 7 successes and 5 clean failures. The required threshold was 11/12. One circuit-open event blocked further provider calls as designed.
- **Not selected.** Extraction model: NOT SELECTED. Extractor: NOT LOCKED. Extraction quality benchmark: NOT STARTED. M4-04B2: NOT STARTED.
- **Blindness.** Holdout input: NOT OPENED. Gold: SEALED / NOT OPENED. Holdout predictions: NOT RUN. Contamination state: CLEAN. M5: NOT STARTED.
- **Integrity.** The M4 evaluation snapshot and frozen M1/M2/M3 artifacts remain unchanged. `DECISIONS.md` and `ROADMAP.md` remain unchanged.

## M4-04B1R-GEMINI-TRANSPORT-FAILURE-DIAGNOSIS-REMEDIATION-AND-REGATE — EXECUTED — Status: M4_04B1R_RUNTIME_CORRECT_PROVIDER_GATE_UNHEALTHY

- **History preserved.** The M4-04B1 V1 live failure remains immutable. Its incomplete per-attempt evidence supports only `429_CAUSE_NOT_EXPOSED` and an unknown 5xx-code breakdown; no missing provider detail was inferred.
- **Configuration repaired.** `.env.example` again includes blank project-label pairs, has no hard-coded model, documents arbitrary numbered slots, and exposes optional blank local-limit settings. Same-project keys must share a local label; different known projects require different labels. Labels are aliases, not real project identifiers.
- **V1.1 remediation.** `GEMINI_TRANSPORT_RESILIENCE_V1_1` uses `(project_group, model)` limiter/circuit identity, a fresh RPM/TPM reservation for every real attempt, bounded adaptive 429 cooldown/recovery, 5xx `Retry-After` plus bounded injectable jitter, independent-project preference, preserved 5xx history across 429, and sanitized fingerprints/timelines.
- **Credential safety.** Seven configured slots remained unlabeled, so live work used exactly one unknown slot. `MULTI_PROJECT_FAILOVER_NOT_TESTABLE`; no independent quota was claimed.
- **Offline verification.** All 35 V1 and 20 V1.1 resilience tests passed. The new 500-request simulation completed with 500 provider attempts/reservations, no deadlock or counter corruption, and fair 250/250 scheduling across two explicitly independent fake projects. Full suites: story extraction 207/207, ingestion 79/79, canonical story 99/99, script quality 64/64, story benchmark 298/298.
- **Transport model.** Provider discovery selected accessible non-preview stable `gemini-3.8-flash` under the preregistered latest-stable-Flash rule. This is a transport-smoke model only; extraction model remains NOT SELECTED.
- **Precheck.** Four sequential semantic requests all succeeded in eight provider attempts. Four `503 UNAVAILABLE` events recovered through bounded retry, so the stop rule was not triggered.
- **Locked regate.** Protocol SHA-256 `2ea4d8d5c5df0692d261de3b21798a6e836ab99c4a51857c900935a1ab45bc33` was fixed before the first regate request. The one 12-request regate reached 12 bounded states but achieved 4 successes and 8 failures against the required 11/12. Fourteen provider attempts observed eight `503 UNAVAILABLE` and two `429 RESOURCE_EXHAUSTED` events; new structured metadata supported `MODEL_SPECIFIC_QUOTA` for those 429 events.
- **Runtime/provider split.** Runtime invariants passed: maximum three attempts/request, 14 RPM and 14 TPM reservations for 14 provider attempts, concurrency at most two, zero uncaught exceptions, and no model/provider/local fallback. Provider reliability failed; the gate is honestly `RUNTIME_CORRECT_PROVIDER_GATE_UNHEALTHY`.
- **Research state.** M4-04B2: NOT STARTED. Extraction model: NOT SELECTED. Extractor: NOT LOCKED. Holdout input: NOT OPENED. Gold: SEALED / NOT OPENED. Holdout predictions: NOT RUN. Contamination: CLEAN. M5: NOT STARTED.
- **Integrity.** The M4 evaluation snapshot and frozen M1/M2/M3 artifacts remain unchanged. `DECISIONS.md` and `ROADMAP.md` remain unchanged.

## M4-04B1Q-GEMINI-PROVIDER-CAPACITY-QUALIFICATION — EXECUTED — Status: M4_04B1Q_NO_STABLE_GEMINI_MODEL_PROFILE

- **Single-credential boundary.** Seven slots remained unlabeled. Project topology and independent quota count are UNKNOWN. Exactly one credential, `gemini_slot_1`, was locked and used; the remaining six were unused, credential rotation was disabled, and no multi-project quota claim was made.
- **Candidate set.** Provider discovery locked three stable text-generation candidates before outcomes: `gemini-3.8-flash`, `gemini-3.7-flash`, and `gemini-3.5-flash-lite`. This was transport selection only, not extraction-quality selection.
- **Stage A.** The 3.8 and 3.7 Flash candidates each achieved 0/3 after three `SERVER_FAILURE:503` attempts and two circuit-blocked requests. Flash-Lite achieved 3/3 cleanly and alone advanced.
- **Profile S.** Flash-Lite at concurrency one, RPM 6 and TPM 3000 achieved 9/12 against the required 11/12. Fourteen provider attempts observed five `SERVER_FAILURE:503` events, four transport retries, one circuit open, two circuit-blocked requests and seven safe local RPM waits. Runtime invariants passed.
- **Short circuit.** C2 was not executed because Profile S failed. No model/profile was rerun, no additional model was tried, and no other credential was used.
- **Decision.** No model is `TRANSPORT_QUALIFIED_FOR_M4_RESEARCH`; `M4_RESEARCH_EXECUTION_PROFILE_V1` was not created. `M4_04B2_ELIGIBLE = false`; M4-04B2 is BLOCKED / NOT STARTED.
- **Preserved history.** M4-04B1 remains OFFLINE PASS / LIVE FAIL. M4-04B1R remains RUNTIME CORRECT / PROVIDER GATE UNHEALTHY. Neither result was rewritten.
- **Research state.** Extraction model: NOT SELECTED. Extractor: NOT LOCKED. Holdout input: NOT OPENED. Gold: SEALED / NOT OPENED. Holdout predictions: NOT RUN. Contamination: CLEAN. M5: NOT STARTED.
- **Integrity.** The accepted V1.1 runtime was not redesigned. The M4 evaluation snapshot and frozen M1/M2/M3 artifacts remain unchanged. `DECISIONS.md` and `ROADMAP.md` remain unchanged.

## M4-04B1K-GEMINI-CREDENTIAL-HEALTH-AND-PROVIDER-REQUALIFICATION — EXECUTED — Status: M4_04B1K_NO_STABLE_MODEL_ON_SELECTED_CREDENTIAL

- **Topology boundary.** Seven configured slots were screened without project labels. Topology and independent-project count remain UNKNOWN; credential screening is not quota pooling. A task-level limiter enforced no more than six provider operations per rolling 60 seconds across every slot and model block.
- **Credential health.** Slots 1, 2, 3, 4, 6 and 7 passed 3/3 on `gemini-3.5-flash-lite`. Slot 5 failed 0/3 after one sanitized `AUTH_FAILURE:403`; the remaining two requests ended safely without another provider call. Cross-slot failover was zero.
- **Credential selection.** The preregistered deterministic rule selected `gemini_slot_3`: all passing slots had zero provider failures/retries, and slot 3 had the lowest provider-latency p95. This is a task-scoped credential choice, not evidence of quota independence.
- **Model Stage A.** On the selected credential, all candidates were available but each achieved only 2/3: 3.8 Flash observed five 503 events; 3.7 Flash observed two 503 events plus one provider failure without a provider code; 3.5 Flash-Lite observed one provider failure without a provider code. All runtime invariants passed.
- **Short circuit.** Zero models passed the required 3/3 Stage A rule. Profile S and C2 were not executed, no research execution profile was created, and no block was rerun.
- **Verification.** Required suites passed: story extraction 220/220, ingestion 79/79, canonical story 99/99, script quality 64/64 and story benchmark 298/298.
- **Decision.** `M4_04B2_ELIGIBLE = false`; M4-04B2 is BLOCKED / NOT STARTED. Extraction model is NOT SELECTED FOR QUALITY and extractor is NOT LOCKED.
- **Blindness.** Holdout input: NOT OPENED. Gold: SEALED / NOT OPENED. Holdout predictions: NOT RUN. Contamination: CLEAN. M5: NOT STARTED.
- **History/integrity.** M4-04B1, M4-04B1R and M4-04B1Q retain their accepted negative conclusions. The accepted V1.1 runtime, frozen M4 evaluation snapshot and frozen M1/M2/M3 artifacts are unchanged. `DECISIONS.md` and `ROADMAP.md` are unchanged.

## M4-04B1D-DURABLE-DEFERRED-EXECUTION-AND-CHECKPOINT-GATE — EXECUTED — Status: M4_04B1D_FIX_REQUIRED

- **Historical chain preserved.** M4-04B1, B1R, B1Q and B1K retain their accepted negative conclusions. B1D tests whether bounded, checkpointed deferral can survive intermittent provider availability; it does not rewrite those earlier point-in-time gates.
- **Durable executor.** `DURABLE_RESEARCH_EXECUTOR_V1` sits above unchanged `GEMINI_TRANSPORT_RESILIENCE_V1_1`. It persists integrity-checked per-job state and global pacing with atomic replacement, binds immutable request fingerprints, permits at most three windows and nine provider attempts per job, and fails closed on checkpoint/fingerprint identity mismatch.
- **First-success rule.** The first successful provider response is atomically stored and locked. Invalid/schema-invalid/low-quality output cannot trigger transport deferral. Live audit: 16 success locks, zero calls after success lock, zero output-aware retries and zero best-of-N comparisons.
- **Fixed credential and pacing.** All live work used only `gemini_slot_3`; topology remains UNKNOWN and no quota independence is claimed. Persistent global pacing enforced at most six provider operations per rolling 60 seconds across every model, job and window, including process restart state.
- **Provider evidence.** 3.8 Flash reached 5/6 eventual successes using 11 windows and 26 attempts, but one job exhausted three windows; it observed eleven 503 and ten 429 events. 3.7 Flash reached 5/6 using 10 windows and 22 attempts, with fourteen 503 and three 429 events; one job exhausted three windows.
- **Provisional live observation.** `gemini-3.5-flash-lite` reached 6/6 `SUCCEEDED_LOCKED` in six first windows and six provider attempts, with no failure or deferral. This is transport evidence only; extraction quality model remains NOT SELECTED and extractor remains NOT LOCKED.
- **Integrity blocker.** Final verification found invalid YAML indentation in the already-locked private protocol. The protocol remains byte-for-byte unchanged at SHA-256 `5eab4a7f2cf5934da3ec3c6c733368e38ce9376689dff11a8e29798d171c0e4a`; no live rerun occurred. The provisional profile is not accepted and B1D requires a newly authorized preregistered task.
- **Verification.** Required suites passed: story extraction 242/242, ingestion 79/79, canonical story 99/99, script quality 64/64 and story benchmark 298/298. The frozen M4 evaluation snapshot and M1/M2/M3 artifacts remain unchanged.
- **Research state.** `M4_04B2_ELIGIBLE = false`; M4-04B2 is BLOCKED / NOT STARTED. Holdout input: NOT OPENED. Gold: SEALED / NOT OPENED. Predictions: NOT RUN. Contamination: CLEAN. M5: NOT STARTED.

## M4-04B1D2-DURABLE-EXECUTION-PROTOCOL-REPAIR-AND-CONFIRMATION — EXECUTED — Status: M4_04B1D2_DURABLE_PROFILE_QUALIFIED_PENDING_ORCHESTRATOR_REVIEW

- **Historical integrity.** M4-04B1D remains `M4_04B1D_FIX_REQUIRED`; its invalid private YAML protocol remains byte-identical at SHA-256 `5eab4a7f2cf5934da3ec3c6c733368e38ce9376689dff11a8e29798d171c0e4a`, and its 6/6 Flash-Lite observation remains provisional only.
- **Root-cause repair.** The B1D2 live runner requires valid UTF-8 JSON, exact schema and semantic values, fixed runtime/model/credential/limits, generated-job fingerprint equality, a matching public protocol hash, a matching private validation result, and byte identity throughout execution before provider work is eligible. Regression tests prove malformed, schema-invalid, mismatched, or mutated protocols stop before credential/client creation.
- **External chronology.** Canonical protocol SHA-256 `94361b24374bf5d64a9beb240237b1516486d4276fd97918b294a01d7bb9abc0` was locked and pushed in commit `b8dff09aaf8f659d83ec373833eaedabf637a0bb` before the first live confirmation request.
- **Fixed confirmation.** Exactly 12 synthetic jobs used only `gemini_slot_3`, topology UNKNOWN, `gemini-3.5-flash-lite`, concurrency one, maximum three windows/job and three provider attempts/window. All 12 reached `SUCCEEDED_LOCKED` in window one using 12 provider attempts; 503, 429, timeout, network failure, provider failure, deferral and resume counts were all zero.
- **Invariants.** First-success locks: 12. Calls after success lock, duplicate successes, response comparison, best-of-N selection, output-aware retry, credential/model switch, request-fingerprint mutation, attempt-cap violation and uncaught exception counts: zero. Persistent global 6/60 pacing recorded 12 reservations, three waits totaling 48.926018 seconds, a maximum rolling count of six, and PASS.
- **Decision.** `M4_DURABLE_RESEARCH_EXECUTION_PROFILE_V1` is QUALIFIED PENDING ORCHESTRATOR REVIEW. `M4_04B2_ELIGIBLE = true`, but M4-04B2 is ELIGIBLE / NOT STARTED. Extraction quality model remains NOT SELECTED and extractor remains NOT LOCKED.
- **Blindness.** Development extraction data was not opened. Holdout input: NOT OPENED. Gold: SEALED / NOT OPENED. Predictions: NOT RUN. Contamination: CLEAN. M5: NOT STARTED.

## M4-04B2R-VALIDATOR-ROBUSTNESS-CORRECTION-AND-BENCHMARK-RESUME — COMPLETED — Status: M4_04B2_DEVELOPMENT_LEADER_NOT_LOCKABLE

- **History preserved.** Original M4-04B2 Commit A and the accepted `M4_04B2_RUNTIME_DEFECT_FOUND` interruption remain historical evidence. The two locked `P0/M4DEV_01` responses were revalidated offline and never regenerated.
- **Versioned correction.** Snapshot V1 is byte-identical. Snapshot V2 adds `M4_EXTRACTION_VALIDATION_GUARD_V1`, which converts the known unsafe passage-ref shape into a deterministic failure and otherwise delegates unchanged to V1. Synthetic/public impact analysis is PASS and used no DEV gold or holdout.
- **Three-lock chronology.** Commit A2 `1b3f8d31b9343798b26cbb5e38d1cb747e9a9eca` preceded all resumed calls. Commit B `3e231cae20c0bd342ef75082c1dc36c667b88d42` locked 28 terminal predictions before DEV gold opening. Provider operations after gold opening: zero.
- **Development results.** P0: 0/14 runtime-structural, 0/14 source-exact L0. P1: 6/14 runtime-structural, 2/14 source-exact L0. Full canonical case successes: 0 for both. Four materially relevant unmatched P1 assertions were adjudicated as equivalent representations; CRITICAL and HIGH unsupported counts are zero for both candidates.
- **Selection and gate.** The original ordered rule selects P1. The extractor safety gate fails because all selected final predictions do not satisfy L0. No baseline or extractor lock was created.
- **Research state.** M4-04B2 is COMPLETE / NO LOCKABLE EXTRACTOR. M4-04C: NOT STARTED. Holdout input: NOT OPENED. Holdout gold: SEALED / NOT OPENED. Holdout predictions: NOT RUN. Contamination: CLEAN. M5: NOT STARTED.
- **Artifacts.** `M4_EVALUATION_PROTOCOL_SNAPSHOT_V2`, the V1-to-V2 impact record, continuation lock, prediction lock, final benchmark result and the versioned research note preserve the complete interruption/correction/resume chronology.

## M4-04B3A — FAILURE FORENSICS AND EXTRACTION INTERFACE REDESIGN — COMPLETED — Status: M4_04B3A_DRAFT_COMPILER_READY_FOR_FRESH_DEV_VALIDATION

- **Base and history.** Verified base `15b8af0357415f9edc9bf7661f0317b50bdcc04e`, 28 locked P0/P1 terminal outcomes, 54 raw responses, six final JSON artifacts, and 40 frozen M1/M2/M3/Snapshot V1/V2 bindings. B2 remains `M4_04B2_DEVELOPMENT_LEADER_NOT_LOCKABLE`; no historical result, frozen evaluator, schema, or predicate registry was changed.
- **Forensics.** Envelope copy failures affect 25/28 outcomes; passage/span/source-exact failures affect 26/28. Additional independent diagnostics separate machine-owned canonical shape, ID/reference, provenance/review and typed-argument wiring from model-owned evidence choice, semantic predicate/argument choice, coverage and unsupported claims. Counts overlap; 26 outcomes are semantically censored by L0 failure, so zero observed unsupported claims is not a safety pass.
- **Interface.** The LLM supplies only local semantic handles and exact quote locators. Deterministic code owns the batch envelope, passage/source hashes and offsets, canonical IDs/reference expansion, process provenance and UNREVIEWED status. The compiler is fail-closed and does not infer truth, predicates, entity identity, event occurrence or relations. Existing evaluator semantics are unchanged.
- **Offline representational coverage.** DEV1 gold → draft-like → compiler → canonical passes 14/14 cases with exact evidence spans and alpha-equivalent semantic/support graphs. This is oracle-assisted representation testing, not model quality or fresh validation. DEV1 is permanently TUNING DATA for this redesign.
- **Next development proposal.** Ten independently authored DEV2 cases in a new source namespace/family are proposed, with independent non-overlap attestation against sealed holdout inventory and a preregistered lock-before-gold protocol. No DEV2 input/gold or predictions were created or run in this task.
- **Verification.** Full offline suites: story extraction 328, ingestion 79, canonical story 99, script quality 64, story benchmark 298. Secret/private-data publication scan is recorded in the result artifact. No Gemini/API calls, P0/P1 reruns, holdout opening, M4-04C or M5 work occurred.
- **Records.** `benchmarks/m4_extraction/M4_04B3A_EXTRACTION_FAILURE_FORENSICS_RESULT.yaml`; `docs/research/m4/M4_EXTRACTION_INTERFACE_REDESIGN_V1.md`; additive draft schema, compiler, offline coverage projection, forensics analyzer and synthetic tests.

## M4-04B3B1 — FRESH DEV2 CONSTRUCTION AND SEAL — COMPLETED — Status: M4_04B3B1_FRESH_DEV2_V1_SEALED_PENDING_ORCHESTRATOR_REVIEW

- **Fresh family.** Ten newly authored Japanese miniature story units were ingested independently under M3 as `ORIGINAL_JA_MINI_NARRATIVES_DEV2_V1`. No 30-chapter corpus text, DEV1 text, or sealed holdout text was used. The ten cases cover alias/mention, similar unresolved identities, later explicit `SameAs`, repeated quote occurrence, speech/belief negation, suggested versus explicit state, temporal/state bounds, sufficient/partial/corroborating evidence, causality versus adjacency, and prior/context-only/as-of boundaries.
- **Gold discipline.** Canonical semantics were annotated before any draft projection. Status is `AGENT_DRAFT_GOLD` / `NOT_HUMAN_CONFIRMED`; method `HUMAN_ANNOTATION`; every assertion `UNREVIEWED`; human review false. All 10 cases are `COMPLETE_FOR_PROFILE`, with 119 required and zero optional assertions.
- **Offline gate.** Gold → Draft V1-like oracle projection → unchanged deterministic compiler → canonical passes 10/10 frozen validation, 10/10 source-exact validation, and 10/10 semantic/support graph alpha-equivalence. No representational gap was found; Draft V1, compiler, schemas, registry, snapshots, and evaluator were not patched.
- **Private seal.** `M4_04B3_DEV2_INPUT_V1.zip` SHA-256 `e63937252e69820ff6f4b097537f860524ea9937e1e0bbd7187f2ae52cd812d5`; `M4_04B3_DEV2_GOLD_V1.zip` SHA-256 `77b9655b92b09c5b2c0d0ce749432ae12da342bbf07d62a01b16b37b1fce9939`; blindness manifest SHA-256 `b040e960fbb1c9f663fa1565bba9058148c965905fc50df90058869af220998e`. Input contains zero gold and shares no member name with gold. Private text and gold remain untracked.
- **Verification.** Deterministic private rebuild preserved all three hashes. Package separation, source-exact, protected-artifact, secret, and private-text publication scans pass. Full offline suites pass 868/868: canonical story 99, ingestion 79, extraction 328, script quality 64, and story benchmark 298.
- **Boundaries.** No API/provider request, P0/P1 rerun, model prediction, holdout access, M4-04C, or M5 work occurred. No extractor/model is selected or locked. Holdout remains sealed and unopened.
- **Records.** `benchmarks/m4_extraction/M4_04B3B1_FRESH_DEV2_SEAL_RESULT.yaml`; `docs/research/m4/M4_FRESH_DEV2_PROTOCOL_V1.md`.

## M4-04B3B2 — LOCK DRAFT EXTRACTOR AND DEV2 BENCHMARK PROTOCOL — COMPLETED — Status: M4_04B3B2_DEV2_EXTRACTOR_PROTOCOL_LOCKED_PENDING_ORCHESTRATOR_REVIEW

- **Exact extractor.** P2 emits only `STORY_EXTRACTION_DRAFT_V1` using `gemini-3.5-flash-lite`, `gemini_slot_3`, temperature zero, provider JSON mode, concurrency one, and the accepted durable runtime/profile with global pacing of six provider operations per rolling 60 seconds. Prompt material binds the exact Draft V1 schema and predicate registry and delegates canonicalization only to the unchanged deterministic compiler.
- **Semantic instructions.** The locked prompt defines ordered passage handles, existing/new semantic handles, exact quote and one-based occurrence rules, evidence-eligible citation boundaries, registered predicates, polarity/epistemic/holder-relative truth discipline, and the prohibition on model-generated hashes, offsets, envelopes, provenance, or canonical ids.
- **Repair.** At most one separately fingerprinted structural repair is allowed per case after a successful primary response fails JSON, Draft schema, or deterministic compiler validation. Missing-fact, coverage, quality-aware, gold-aware, and semantic-reinterpretation retries are forbidden; a failed repair is terminal.
- **Blind protocol.** The private canonical protocol binds the supplied DEV2 input and gold hashes, ordered case ids `DEV2_01` through `DEV2_10`, prompts, model/settings/runtime, Draft schema/compiler, Snapshot V2, repair policy, and prediction-lock-before-gold rule. DEV1 remains tuning data; holdout access is forbidden.
- **Boundaries.** This lock was produced entirely offline. DEV2 input and gold were not opened, no provider/API request or P0/P1 rerun occurred, and Snapshot V1/V2, Draft V1, compiler, holdout, M4-04C, and M5 were untouched. No DEV2 prediction has started.
- **Verification.** The private protocol rebuilt byte-identically. Focused lock tests pass 10/10; full offline suites pass 878/878: canonical story 99, ingestion 79, extraction 338, script quality 64, and story benchmark 298. The B1 package-separation and source-exact attestations were verified through their public hash-bound seal without opening either DEV2 package. Protected-file, git-ignore, secret, and private-text scans pass.
- **Record.** `benchmarks/m4_extraction/M4_04B3B2_DEV2_BENCHMARK_PROTOCOL_LOCK.yaml`.

## M4-04B3C — BLIND DEV2 PREDICTION AND LOCK — COMPLETED — Status: M4_04B3C_DEV2_PREDICTIONS_LOCKED_PENDING_ORCHESTRATOR_REVIEW

- **Blind execution.** The exact B3B2 protocol SHA-256 `9dea83083e082e80eb350b71cad9a552f620b67f2235056d89788c9b0a23a3a4` ran on the sole authorized DEV2 input archive SHA-256 `e63937252e69820ff6f4b097537f860524ea9937e1e0bbd7187f2ae52cd812d5`. DEV2 gold and holdout input/gold remained unopened; no evaluator or scoring path was available to the runner.
- **Fixed execution.** Cases ran in order `DEV2_01` through `DEV2_10` using only `gemini-3.5-flash-lite`, `gemini_slot_3`, temperature zero, provider JSON mode, concurrency one, the accepted durable profile, and global 6/60 pacing. There were 20 provider operations: ten immutable primary first successes and one preregistered structural repair for each case; no model/key switch, transport failure, output-aware retry, quality retry, or coverage retry occurred.
- **Terminal lock.** All ten cases reached terminal states before the lock: DEV2_02 and DEV2_06 are structurally valid; the other eight are terminal structural failures after their sole repair. This is structural conformance only and is not an extraction-quality result. No further retry was made.
- **Prediction identity.** Prediction-set SHA-256 is `e7dbbcb86906de203d0336cc911ae665d7fd1682a89d50ce635001b3a99b54bc`. Private storage preserves 20 raw responses, 20 parsed drafts, two compiled batches, eight compiler-failure records, ten per-case results, transport telemetry, and 20 durable job checkpoints; all referenced hashes validate.
- **Verification.** Full offline suites pass 886/886: canonical story 99, ingestion 79, extraction 346, script quality 64, and story benchmark 298. Protected prompt/schema/compiler/runtime/snapshot diff, private artifact hash and git-ignore checks, public/private lock consistency, credential-value scan, and secret/private publication scan all pass.
- **Record.** `benchmarks/m4_extraction/M4_04B3C_DEV2_PREDICTION_LOCK.yaml`.

## M4-04B3C-R — DEV2 STRUCTURAL FAILURE FORENSICS — COMPLETED — Status: M4_04B3CR_STRUCTURAL_FORENSICS_COMPLETE

- **Offline scope.** Static analysis used only the locked B3C raw-response hashes, parsed drafts, compiler-failure records, and per-case results. No API call, prediction rerun, DEV2 input/gold access, holdout access, scoring, or prompt/schema/compiler/runtime change occurred.
- **Primary cause.** Nine of ten primaries used `mention.evidence_handle` as a broad supporting-evidence link although the deterministic compiler requires an exact locator/role alias; this produced 17 stage-level `MENTION_EVIDENCE_MISMATCH` failures and all eight terminal failures. No machine/compiler defect evidence was found.
- **Repair outcome.** Two repairs fully corrected structure, four corrected the first fail-fast trigger but exposed a later invalid link, three changed the draft without clearing the same trigger, and one made no semantic change. One separate repeated-quote occurrence omission was corrected by repair.
- **Record.** `benchmarks/m4_extraction/M4_04B3CR_STRUCTURAL_FAILURE_FORENSICS.yaml` contains the public-safe case matrix, aggregate counts, attribution, and top-three root causes without source text, raw output, gold, or private quotes.

## M4-04B3D — DRAFT INTERFACE V1.1 STRUCTURAL REMEDIATION — COMPLETED — Status: M4_04B3D_DRAFT_V1_1_READY_FOR_FRESH_VALIDATION

- **Versioned interface.** `STORY_EXTRACTION_DRAFT_V1_1` removes model-facing `mention.evidence_handle`. A mention now supplies only its local handle, passage handle, exact quote, optional occurrence, evidence role, and optional surface form. Draft V1 and its compiler remain byte-identical.
- **Deterministic ownership.** The V1.1 compiler creates or reuses a mention EvidenceRef only for identical resolved span and role. Broad assertion evidence is never an implicit mention locator, assertion support is unchanged, and no semantic inference was added. Structural diagnostics now collect all independently feasible blockers rather than only the first same-class error.
- **Offline tuning diagnostic.** Mechanical migration of all 20 locked B3C drafts removed 78 mention evidence links with zero other field changes. Terminal structure improved from 2/10 to 6/10 and `MENTION_EVIDENCE_MISMATCH` fell to zero. Four cases retain independent quote or canonical-conformance failures; none was patched.
- **Data status.** DEV2 is now `TUNING_DATA_AFTER_INTERFACE_REDESIGN` and is not eligible as fresh V1.1 validation. DEV2 gold and holdout remain sealed and unopened; no model/API call, prediction rerun, evaluator, or quality scoring occurred.
- **Verification.** Full offline suites pass 902/902: canonical story 99, ingestion 79, extraction 362, script quality 64, and story benchmark 298 in strict offline mode. Protected V1 history, source-text, secret, and private-artifact scans pass.
- **Records.** `benchmarks/m4_extraction/M4_04B3D_DRAFT_V1_1_REMEDIATION_RESULT.yaml` and `docs/research/m4/M4_DRAFT_INTERFACE_V1_1.md`.

## M4-04B3E — FRESH VALIDATION V1 FOR DRAFT V1.1: CONSTRUCTION AND SEAL — COMPLETED — Status: M4_04B3E_FRESH_VALIDATION_V1_SEALED_PENDING_ORCHESTRATOR_REVIEW

- **Authorization.** The project owner authorized the Next Candidate recorded after M4-04B3D on 2026-11-14.
- **Fresh family.** Ten newly authored Japanese miniature story units were ingested independently under M3 as `ORIGINAL_JA_MINI_NARRATIVES_FV1`. No corpus, DEV1, DEV2 or holdout text was used; none of those private artifacts existed in the authoring environment. The ten cases repeat the capabilities preregistered for DEV2 on new text.
- **Gold discipline.** Canonical semantics were annotated before any draft projection. Status is `AGENT_DRAFT_GOLD` / `NOT_HUMAN_CONFIRMED`; every assertion `UNREVIEWED`. All 10 cases are `COMPLETE_FOR_PROFILE`, with 168 required and zero optional assertions.
- **Offline gate.** Gold → Draft V1.1 oracle projection → unchanged V1.1 compiler → canonical passes 10/10 frozen validation, 10/10 source-exact validation and 10/10 graph alpha-equivalence. No schema, compiler, snapshot or registry was changed.
- **Private seal.** `M4_04B3E_FRESH_VALIDATION_V1_INPUT.zip` SHA-256 `724041283cde55ccbce27844c9297cf66eed857c96cf18989dc97997fef55729`; `M4_04B3E_FRESH_VALIDATION_V1_GOLD.zip` SHA-256 `732a3555717c6d3426e6e379e43061cd1fd6d11df8798ec859f37248202ddc73`; blindness manifest SHA-256 `cdb8c0dcc62d12e776b0061201f3ec984289007f6e11450266474cfe52a75ea8`. Input contains zero gold and shares no member name with gold. The packages were built in a cloud session and handed to the project owner; they are untracked.
- **Verification.** Two builds gave identical hashes. Re-verification from the sealed files alone passes. The seal tool has synthetic tests only.
- **Boundaries.** No provider request, prediction, DEV2 or holdout access, extractor or model selection, M4-04C or M5 work occurred.
- **Records.** `benchmarks/m4_extraction/M4_04B3E_FRESH_VALIDATION_V1_SEAL_RESULT.yaml`; `docs/research/m4/M4_FRESH_VALIDATION_V1_PROTOCOL.md`; `tools/story_extraction/fresh_validation_seal_v1.py`.

## Next Candidate

A concrete proposal for the next two M4 tasks is in `docs/research/m4/M4_04B3F_PROTOCOL_PROPOSAL_V0.md` (not authorized; nothing run).

Orchestrator review of the M4-04B3E seal. After that, and under separate authorization: lock a Draft V1.1 prompt and runtime protocol against the fresh validation input hash, then run blind predictions. Do not open the fresh validation gold before those predictions are locked and hashed. Do not reuse DEV2 as fresh validation, open DEV2 gold, access the holdout, begin M4-04C, or begin M5 without a separately authorized task.

## M4-04B3F — DRAFT V1.1 EXTRACTOR AND FV1 BLIND-RUN PROTOCOL LOCK — COMPLETED — Status: M4_04B3F_FV1_DRAFT_V1_1_PROTOCOL_LOCKED

- **Authorization.** The project owner delegated all pending approvals to the agent on 2026-11-15 ("Những gì tôi cần tôi duyệt thì bạn làm hộ tôi luôn nhé"). On that delegation the agent took the proposal's decisions: authorize B3F; one arm on `gemini-3.5-flash-lite` (comparable with DEV2; a `gemini-3.6-flash` arm is not locked); credential `gemini_slot_33`, because the B3B2 slot is not configured here.
- **Prompts.** New `story_extraction_draft_p3_*_v1_1.txt` files are a mechanical V1.1 adaptation of the DEV1/DEV2-tuned P2 prompts; P2 is byte-identical. The changes: the V1.1 mention fields, the host-bound mention evidence (no `evidence_handle`), the V1.1 schema plus the V1 schema it references, and a repair that lists every structural blocker by phase, code and path without source text. No FV1 text was used.
- **Protocol.** Temperature 0, provider JSON mode, concurrency 1, the M4-04B1D2 durable profile (6 operations per 60 s), at most one structural repair per case (JSON, schema or compiler failures only; a failed repair is terminal), and a prediction lock before the gold opens. It binds the FV1 input, gold and blindness-manifest hashes, the prompts, the V1.1 and V1 schemas and compilers, the predicate registry, the runtime and executor, and Snapshot V2. Private canonical protocol SHA-256 `b33d2c4d2ca9e1d6a482789b330ba151cd46c836c527b8245499586caa3c243a`.
- **FV1 packages.** The input package and blindness manifest are in the git-ignored `.local/story_extraction/M4_04B3E_FRESH_VALIDATION_V1/`; both were hashed, not opened, and match the seal. The gold was not read.
- **Boundaries.** No provider call, credential load, prediction, FV1 input opening, gold, DEV2-gold or holdout access, M4-04C or M5 work. The M4-04B3E seal had no separate content review, because that would need the gold.
- **Records.** `benchmarks/m4_extraction/M4_04B3F_FV1_PROTOCOL_LOCK.yaml`; `tools/story_extraction/m4_04b3f_fv1_protocol_v1.py` with `tests/story_extraction/test_m4_04b3f_fv1_protocol_v1.py`.

## Next Candidate

M4-04B3G, the blind run under the M4-04B3F lock (authorized under the same owner delegation, but not started).

- Before any FV1 call, verify the input package and blindness-manifest hashes and the locked protocol hash. Qualify `gemini_slot_33` with one M4-04B1K smoke call; stop if it does not qualify.
- Run the 10 cases in order (10 primary jobs, at most 10 structural repairs: ≤ 20 semantic jobs), reading only the `prepared_draft_input.json` members.
- Hash, commit and push the raw primary and repair outputs and the compiled batches or terminal structural failures before anyone opens the FV1 gold. Scoring is M4-04B3H.
- Do not open the FV1 gold or the DEV2 gold, access the holdout, change the lock, add a model arm, begin M4-04C, or begin M5.

## M4-04B3G — BLIND FV1 PREDICTION RUN — COMPLETED — Status: M4_04B3G_FV1_PREDICTIONS_LOCKED

- **Authorization.** The 2026-11-15 owner delegation, confirmed the same day ("Oke bạn chạy tiếp đi, làm đi nhé").
- **Before any call.**
  - The private protocol was rebuilt in `.local/story_extraction/M4_04B3F_FV1_PROTOCOL_V1/`. It hashed to the lock (`b33d2c4d…`, validation `2ee86335…`).
  - The FV1 input package and the blindness manifest matched the seal.
  - The runner `tools/story_extraction/run_m4_04b3g_fv1_predictions_v1.py` (with offline tests) was committed first, as `f0d20cc`.
- **Credential.** `gemini_slot_33` qualified with one M4-04B1K smoke call, which returned exactly `{"status":"ok"}`.
- **Run.** `gemini-3.5-flash-lite`, FV1_01..FV1_10 in order: 12 of the 20 allowed semantic jobs and 13 provider operations, with no transport failure.
  - 9 cases are STRUCTURAL_VALID.
  - FV1_04 was repaired: its primary draft had two `QUOTE:AMBIGUOUS_QUOTE` blockers, and the repair compiled.
  - FV1_03 is a STRUCTURAL_FAILURE: `CANONICAL_COMPILER:CANONICAL_CONFORMANCE_FAILURE` on both the primary draft and the repair.
  - Tokens, including the smoke call: 170,421 in total (124,853 prompt, 45,568 output).
- **Prediction lock.** Prediction set SHA-256 `8e055962e5df600c87b7ea352a85636ece7efd3120059ce2cf64faa8816aff32`.
  - The private manifest is `00e989d4…`. Raw responses, drafts, compiled batches and the terminal failure stay in the git-ignored `.local/story_extraction/M4_04B3G_FV1_PREDICTIONS_V1/`, because the drafts quote the private FV1 text.
  - `benchmarks/m4_extraction/M4_04B3G_FV1_PREDICTION_LOCK.yaml` binds each of them by SHA-256.
- **Boundaries.** FV1 gold not opened or hashed, DEV2 gold not opened, holdout not accessed, no scoring, no protocol change, no second model arm, no M4-04C or M5 work.

## Next Candidate

M4-04B3H: score the locked FV1 predictions.

- Only after the M4-04B3G record is committed **and pushed**, open the FV1 gold for the first time.
- First verify that every private artifact hashes to `M4_04B3G_FV1_PREDICTION_LOCK.yaml`.
- Score the 9 compiled batches, and FV1_03 as a structural failure, with the frozen Snapshot V2 evaluator against the sealed gold.
- No model call, repair or re-run after the gold opens. The holdout stays closed.

## M4-04B3H — FV1 SCORING — COMPLETED — Status: M4_04B3H_FV1_SCORED

- **Authorization.** The 2026-11-15 owner delegation.
- **Before the gold opened.** Every private M4-04B3G artifact hashed to the prediction lock (raw responses, drafts, compiled batches, the terminal failure, manifest and result). The prediction set hash recomputed to `8e055962…`, and the lock was on `main` (`b3bf1fe`). The FV1 input, blindness manifest and gold hashed to the M4-04B3E seal (gold `732a3555…`), and the Snapshot V2 files were unchanged. The gold was opened at 2026-11-15T17:52:24Z; zero provider operations followed.
- **Rules.** The frozen Snapshot V2 evaluator (`evaluate_extraction_guarded_v1`) in `REAL_SOURCE` mode with the sealed `COMPLETE_FOR_PROFILE` completeness; metrics from protocol section 12 and case outcome from section 13; FV1_03 as a failed case. Under complete gold the evaluator records unmatched predictions as UNSUPPORTED with severity UNRATED; nobody adjudicated them. No acceptance threshold was preregistered, so none is applied.
- **Result** (`gemini-3.5-flash-lite`, Draft V1.1, 10 cases):

  | Measure | Value |
  |---|---|
  | L0 structurally valid | 9/10 |
  | Full canonical case success | **0/10** |
  | Layers L1 grounding / L2 semantics / L3 referent structure / L4 coverage | 2 / 8 / 1 / 0 of 9 |
  | Required assertions recovered (L0-valid cases) | 94/148 = 0.635 (94/168 = 0.560 counting FV1_03 as zero) |
  | Micro assertion precision | 0.764 |
  | Unsupported assertions | 29 (rate 0.236), all UNRATED, none adjudicated |
  | Mean epistemic accuracy / evidence role accuracy / referent resolution | 1.000 / 0.884 / 0.750 |

  Per-case recall ranges from 0.44 (FV1_07) to 0.93 (FV1_09). The dominant failure is `MISSED_REQUIRED_ASSERTION` (41), then `UNSUPPORTED_ASSERTION` (29), `MISSING_ENTITY_RESOLUTION` (13) and evidence span/role errors.
- **Verdict.** Draft V1.1 is writable (9/10 compile, against 2/10 on DEV2 with V1), but the extraction is far from full case success: every compiled case misses required assertions. No extractor is lockable from this result, and the gold is agent-drafted, not human-confirmed.
- **Boundaries.** No model call, repair or re-run; no protocol change; DEV2 gold and the holdout were not opened; no M4-04C or M5 work. FV1 is now an opened set and can no longer serve as fresh validation.
- **Records.** `benchmarks/m4_extraction/M4_04B3H_FV1_SCORING_RESULT.yaml` (aggregate and per-case metrics, codes and hashes; no source text). The full evaluation and the gold-access record stay in the git-ignored `.local/story_extraction/M4_04B3H_FV1_SCORING_V1/`. Scorer: `tools/story_extraction/score_m4_04b3h_fv1_v1.py` with `tests/story_extraction/test_score_m4_04b3h_fv1_v1.py`.

## Next Candidate

Owner decision on the M4 direction after FV1 (nothing authorized yet):

- **Coverage diagnosis on FV1 (now development data).** Classify the 41 missed required assertions and the 29 unsupported ones by predicate and failure layer, and adjudicate the unsupported ones for severity. No model call is needed.
- **Prompt or model change.** Any change must be tested on a new sealed fresh set, because FV1's gold is now open. A `gemini-3.6-flash` arm, or a coverage-oriented prompt, would each be a new locked protocol.
- **Gold confirmation.** The FV1 gold is agent-drafted; a human review of a sample would tell how much of the gap is gold error.
- The holdout stays closed, and M4-04C and M5 still need separate authorization.

## M4-04B3I — FV1 COVERAGE DIAGNOSIS — COMPLETED — Status: M4_04B3I_FV1_DIAGNOSED

- **Authorization.** Option 1 of the Next Candidate above, chosen by the agent under the owner's 2026-11-15 delegation. FV1 is development data. No model call; the holdout, the DEV2 gold and the protocol were not touched; no M4-04C or M5 work.
- **Method.** `tools/story_extraction/diagnose_m4_04b3i_fv1_v1.py` rebuilds the frozen Snapshot V2 alignment and refuses any case whose rebuilt matching does not reproduce the M4-04B3H counts; all 9 compiled cases reproduce. Classes and miss causes are fixed rules. The 29 unmatched predictions were adjudicated by the agent, post hoc, on the preregistered scale (`M4_EXTRACTION_EVALUATION_PROTOCOL_V0` section 11). This is not a human review and does not change the M4-04B3H scores.
- **Missed required assertions (41).** By cause:

  | Cause | Count | Kind |
  |---|---|---|
  | `NAMING_NOT_EMITTED` (NamedAs never asserted; the predictions hold 1 NamedAs, the gold 13) | 12 | omission |
  | `OTHER_OMISSION` (Possesses, Owns, IdentityKnown, EmotionToward, Occurred) | 7 | omission |
  | `EVENT_NOT_ALIGNED` (two events typed ENCOUNTER against gold GENERIC; every assertion about them misses) | 7 | convention |
  | `ROLE_LABEL` (THEME/PATIENT, SOURCE/RECIPIENT vs AGENT) | 5 | convention |
  | `TEMPORAL_STRUCTURE` (AnchorDate, TemporalRelation) | 5 | omission |
  | `MISSING_PARTICIPANT` | 3 | omission |
  | `LITERAL_WORDING` (English literal for a source-language one) | 2 | convention |

  So 27 of 41 are true omissions and 14 are representation or convention differences. Separately, all 13 missed entity resolutions are `MENTION_SPAN_DIFFERS`: the prediction resolved a shorter or longer phrase of the same text (for example the head noun of a "the room's door" compound).
- **Unmatched predictions (29).** 23 are the other half of a miss above (15 same predicate and evidence, 8 RefersTo on a missed resolution). After adjudication: 14 `EQUIVALENT_REPRESENTATION`, 7 `OUT_OF_SCOPE_ASSERTION` (true, but outside the profile: body parts, rain as an entity, a place split out of a compound), 1 `VALID_ADDITIONAL_ASSERTION`, and 7 `UNSUPPORTED_ASSERTION`, all `LOW` (role labels and one over-specific location). **None is material.**
- **Contract gap.** `predicate_registry_v0` lists participant roles and event kinds without definitions, so THEME/PATIENT and GENERIC/ENCOUNTER disagreements have no rule to settle them.
- **Conclusion.** The extractor's precision problem is small: no material invention. Its recall problem is mostly omission, led by names. The P3 prompt never mentions NamedAs, literal language, role choice, event-kind choice or mention extent. About a third of the misses, and all missed resolutions, would vanish under a stated convention, without the extractor learning anything new.
- **Records.** `benchmarks/m4_extraction/M4_04B3I_FV1_COVERAGE_DIAGNOSIS.yaml` (counts and hashes only); `tools/story_extraction/diagnose_m4_04b3i_fv1_v1.py` with `tests/story_extraction/test_diagnose_m4_04b3i_fv1_v1.py`. Per-item classes and adjudications stay private in `.local/story_extraction/M4_04B3I_FV1_DIAGNOSIS_V1/`.

## Next Candidate

Owner decision; the agent recommends, in this order (nothing authorized yet):

1. **Conventions first (no model call).** Write definitions for participant roles and event kinds, and conventions for literal language and mention extent. A new versioned registry note or decision is needed, because `schemas/canonical_story/*` is frozen. Then check the FV1 gold against them. This settles 14 misses and 13 resolutions as gold or prediction errors, before any prompt is tuned against them.
2. **P4 prompt** stating those conventions and asking for NamedAs on every named entity, plus participants, possession and temporal anchors. Develop it on FV1 and DEV2 (both open now). Then seal a **new fresh set (FV2)** and lock the protocol before any measurement that counts.
3. **Human review of a sample of the FV1 gold**, because the gold is agent-drafted.
- The holdout stays closed, and M4-04C and M5 still need separate authorization.

## M4-04B3J — ANNOTATION CONVENTIONS V1 — ACCEPTED, DEV2 GOLD AUDITED — Status: M4_04B3J_DEV2_GOLD_AUDITED

- **Authorization.** Option 1 of the Next Candidate above, asked for by the project owner on 2026-11-17 ("viết conventions trước"). This step covers the writing only. No gold was opened, no source text was read and no model was called. The holdout, the DEV2 gold and every protocol were not touched.
- **Deliverable.** `docs/research/m4/M4_ANNOTATION_CONVENTIONS_V1.md`, status `PROPOSED`. It contains:
  - definitions of the seven participant roles;
  - an ordered rule for choosing among the nine event kinds, and the roles each kind allows;
  - mention extent for Japanese text: names keep their honorific suffix; descriptions keep demonstratives, の-chains and compounds;
  - entity scope (body parts, weather and nested places are not entities);
  - literals: source language, verbatim substring of the evidence, ISO dates;
  - `NamedAs` coverage and `name_kind` choice;
  - a single direction for `TemporalRelation`;
  - the difference between `Possesses` and `Owns`.
- **Rule types.** Each rule is marked MECHANICAL or JUDGED. The registry, the schema, Draft V1.1 and the evaluator are unchanged, because every rule chooses among forms the registry already allows.
- **Not yet done: the gold check.**
  - The FV1 private packages and the B3H/B3I outputs are not on the owner's machine; they were produced in a cloud session.
  - The DEV2 gold is on the machine but unopened.
  - The holdout's own annotation guideline was not compared with V1. Any difference is a known risk for a later holdout score.
- **Not settled by V1:** which expressions receive a mention, event granularity, and source languages other than Japanese.
- **Acceptance.** The owner accepted V1 on 2026-11-17 (DEC-025), and its status is now `ACCEPTED`.
- **DEV2 gold audit** (the owner authorized opening the DEV2 gold on 2026-11-17):
  - *Before opening:* both package hashes matched the M4-04B3B1 seal. The gold was opened at 2026-11-17T10:10:19Z and is now tuning data.
  - *Mechanical check:* the new checker `tools/story_extraction/check_annotation_conventions_v1.py` covers the ten MECHANICAL rules; it has synthetic tests only. Across all 10 cases (117 affirmed assertions, 47 mentions, 16 literals) it found 1 issue: a `TemporalRelation` with `AFTER`.
  - *Reading:* the agent read every case against the JUDGED rules. This is not a human review. It found 22 items:

    | Verdict | Items | What |
    |---|---|---|
    | gold wrong under V1 | 10 | 2 objects that are only handled, typed `PATIENT` (V1 says `THEME`); a theft typed `GENERIC` (V1 says `TRANSFER`; 3 items); a missing beneficiary; a missing `NamedAs`; two `AnchorDate` values with a year the source never states; the `AFTER` relation |
    | rule unclear | 9 | lone names typed `GIVEN` from general Japanese naming knowledge (7); the role of an inanimate, unchanged subject (1); `OccursAt` for an arrival (1) |
    | rule questionable | 3 | descriptive mentions keep a distinguishing adjective that V1 leaves out |
  - *Limit of the checker:* it checks the date format only, so it cannot see an invented year.
  - *Seals:* the gold was not rewritten; the seals stand.
  - *Records:* `benchmarks/m4_extraction/M4_04B3J_DEV2_CONVENTIONS_AUDIT.yaml` (counts and hashes only). The per-item audit and the checker reports stay in the git-ignored `.local/m4_04b3j_conventions/`.
- **Reading.** The gold author's habit of typing an object that is only handled as `PATIENT` appears in DEV2 as well, so FV1 probably shares it. That would explain part of the FV1 `ROLE_LABEL` misses.

## Next Candidate

Owner decision (nothing authorized yet):

1. **Conventions V2.** It addresses the three unclear rules and the questionable one:
   - general naming knowledge is allowed for `name_kind`;
   - an inanimate, unchanged subject is `THEME`;
   - `OccursAt` is used for the place of an arrival or appearance;
   - descriptive mentions keep adjectives.

   V2 is a new file, and it settles 12 of the 22 DEV2 items.
2. **FV1 gold check.** Restore the FV1 packages and the B3I private outputs under a git-ignored directory, verify their hashes, then run the checker and the reading audit. The packages are not on the owner's machine.
3. **P4 prompt** written from the conventions and developed on DEV1, DEV2 and FV1 (all open). Then seal FV2 under the conventions and lock the protocol.

## M4-04B3K — ANNOTATION CONVENTIONS V2 — WRITTEN — Status: M4_04B3K_CONVENTIONS_V2_PROPOSED

- **Authorization.** Option 1 of the Next Candidate above; the project owner asked for it on 2026-11-17 ("làm tiếp V2"). No model call, no new gold access, and no change to gold, seals or protocols.
- **Deliverable.** `docs/research/m4/M4_ANNOTATION_CONVENTIONS_V2.md`, status `PROPOSED`. It is a complete document, and V1 stays unchanged. The changes are:
  - **R-NAME-03:** general naming knowledge may decide `GIVEN` or `FAMILY`; story knowledge still may not.
  - **R-ROLE-03, new test 0:** an inanimate participant that changes nothing in another participant is `PATIENT` if the event changes it, otherwise `THEME`.
  - **New R-PLACE-01:** the place of an arrival or appearance is `OccursAt`; the destination of going somewhere is not.
  - **R-MEN-03:** descriptive mentions keep plain adjectives and numerals, and leave out only modifiers that contain a verb or a past or negative adjective.
  - **R-LIT-05:** no part of a date is ever filled in.
- **Effect on DEV2.** The 12 items that V1 left unclear or questionable conform under V2. The 10 gold errors stay errors.
- **Checker.** The MECHANICAL rules are unchanged, so `check_annotation_conventions_v1.py` applies to V2 as it is.
- **Caution.** V2 was informed by reading the DEV2 gold. Only a fresh set can show whether it holds.

## Next Candidate

Owner decision (nothing authorized yet):

1. **Accept, or correct, V2.**
2. **P4 prompt** written from V2, developed on DEV1, DEV2 and FV1.
3. **FV1 gold check**, once its packages are restored.
4. **Seal FV2** under V2.

## M4-04B3L — P4 PROMPT DEVELOPED ON DEV2 — Status: M4_04B3L_P4_DEVELOPED_ON_DEV2

- **Authorization.** The project owner accepted V2 on 2026-11-17 (DEC-026) and asked for P4 ("làm tiếp P4 đi").
- **Prompt.** `tools/story_extraction/prompts/story_extraction_draft_p4_system_v1_1.txt` is the P3 preamble plus three additions:
  - the V2 conventions, condensed for the model;
  - the structural rules that the DEV2 runs showed failing;
  - a coverage checklist.

  The schemas, the registry, the user template and the repair template are the same as P3's.
- **Harness.** `tools/story_extraction/run_m4_p4_dev_v1.py` is a development runner, not a lock. It runs a prompt variant on DEV2 through the durable Gemini path, compiles the drafts, scores them with the Snapshot V2 evaluator and runs the conventions checker. It was written by Codex and reviewed by the agent.
- **Results.** `gemini-3.5-flash-lite`, 10 DEV2 cases with 119 required assertions:

  | Variant | Structurally valid | Required recovered (all 10 cases) | Precision on valid cases | Unsupported (unrated) |
  |---|---|---|---|---|
  | P3 | 6 | 48 | 0.814 | 11 |
  | P4, first draft | 8 | 66 | 0.857 | 11 |
  | P4, revised | 9 | 88 | 0.786 | 23 |

  No variant reached full case success on any case.
- **Causes behind the revision.** The first draft emitted `NamedAs` without validity (10 `WRONG_VALIDITY_BOUND`) and made no entities for inanimate participants. The structural failures were:
  - an event anchor that is not the event's own `EVENT_TIME` anchor;
  - two identical `Says` propositions for a repeated line;
  - `AnchorDate` written for a time of day;
  - a repeated short quote without `occurrence`.
- **Caveats.**
  - Part of the rise in unsupported predictions is output that follows V2 where the DEV2 gold is wrong (an invented year, a missing `NamedAs`, a missing beneficiary, `AFTER`).
  - Another part is `TemporalRelation` over-generation (7 in 4 cases), which is left for the next revision.
  - DEV2 is tuning data and P4 was revised on it. These numbers are not validation.
- **Records.** `benchmarks/m4_extraction/M4_04B3L_P4_DEV2_DEVELOPMENT_RESULT.yaml` (aggregates only). Raw responses, drafts and scores are in `.local/m4_p4_dev/` and `.local/m4_p4_dev_r2/`.

## Next Candidate

Owner decision (nothing authorized yet):

1. **One more P4 revision.** Restrict `TemporalRelation` to an order stated by a connective. Check the remaining structural failure and the holder-relative leak. Rerun on DEV2.
2. **Try P4 on DEV1** (development data) to see whether the gain holds beyond DEV2; on FV1 once its packages are restored.
3. **Seal FV2 under V2** (new source text, gold written to V2) and lock a P4 protocol before any measurement that counts.

## M4-04B3M — FRESH VALIDATION V2 SEALED — Status: M4_04B3M_FRESH_VALIDATION_V2_SEALED_PENDING_ORCHESTRATOR_REVIEW

- **Authorization.** Option 3 of the Next Candidate above, under the owner's 2026-11-17 instruction to carry out the proposed steps with Codex.
- **What.** Codex authored and sealed 12 FV2 cases with 194 required assertions, written to the V2 conventions. The prompt developer (the agent) has not seen the FV2 source or gold; only member names, counts and hashes were read.
- **Lock tooling, not run.** Codex also prepared:
  - the protocol module `tools/story_extraction/m4_04b3n_fv2_protocol_v1.py`;
  - the prediction runner `run_m4_04b3o_fv2_predictions_v1.py`, which never opens gold;
  - the scorer `score_m4_04b3p_fv2_v1.py`, which checks the prediction lock before it opens gold.

  The protocol currently binds P4R4 with no host-side repair. No FV2 prediction has been run.
- **Records.** `benchmarks/m4_extraction/M4_04B3M_FRESH_VALIDATION_V2_SEAL_RESULT.yaml`, `docs/research/m4/M4_FRESH_VALIDATION_V2_PROTOCOL.md`.

## M4-04B3L2 — P4 REVISIONS, DEV1 CHECK AND HOST-SIDE MENTION REPAIRS — Status: M4_04B3L2_P4R6_QR_AM_DEVELOPMENT_LEADER

- **Authorization.**
  - Owner requests of 2026-11-17: P4 revisions, DEV1 analysis, P4R4.
  - The owner's overnight delegation of 2026-11-17 to plan and carry out the next steps with Codex.
  - Development data only. The holdout and FV2 were not opened; `.env` was not changed.
- **Prompts.** Each was revised after seeing scores, so none of these numbers is validation.
  - P4R3: TemporalRelation only with an ordering word; repeated lines handled as one Says.
  - P4R4: one entity per referent; never guess an existing entity from its kind.
  - P4R5: the contract's evidence-role table verbatim.
  - P4R6: P4R4 plus a narrow evidence-role rule.
- **Host-side repairs.** Both are deterministic, refuse whenever there is doubt, and are written by Codex on synthetic tests.
  - `draft_quote_resolution_v1.py` (QR).
  - `draft_mention_anchoring_v1.py` (AM). AM moves a RefersTo mention that cannot be located to the single occurrence inside the evidence its assertion cites. If no cited evidence contains it, AM removes the spurious RefersTo.
- **Results.** `gemini-3.5-flash-lite`; DEV2 has 119 required assertions. "L0" counts structurally valid cases.

  | Variant | DEV2 L0 / recovered | DEV2 role accuracy | DEV1 L0 / recovered (14 cases) | DEV1 L0 / recovered with QR+AM (offline) |
  |---|---|---|---|---|
  | P3 | 6 / 48 | — | 7 / 10 | 7 / 10 |
  | P4R3 | 9 / 89 | 0.891 | 8 / 7 | 10 / 12 |
  | P4R4 | 9 / 86 | 0.961 | 6 / 7 | 9 / 8 |
  | P4R5 | 8 / 82 (92 with QR+AM) | 0.683 | 6 / 6 | 7 / 7 |
  | P4R6 | 9 / 89 | 0.963 | 5 / 1 | 10 / 8 |
- **Findings.**
  - QR alone fixed no case.
  - On real prose the remaining structural failures are mostly RefersTo mentions. The model counts `occurrence` across the whole input, or names a character in a passage that does not contain the name. AM addresses this.
  - On the 4 COMPLETE DEV1 cases, P4 variants recover fewer required assertions than P3 (1 vs 4). The V1.1 prepared input lists existing entities by kind only, so P4 creates new entities where P3 guessed the right handle.
  - The development-only `--existing-names` option lowered DEV1 unsupported predictions to 4 and raised role accuracy to 0.853.
  - Slots 33 and 20 hit their daily quota during these runs.
- **Records.** `benchmarks/m4_extraction/M4_04B3L2_P4_REVISIONS_DEV1_AND_HOST_REPAIRS.yaml` (aggregates only). Runs are in `.local/m4_p4_dev_r3` … `_r6` and the diagnoses in `.local/m4_p4_diag*`.

## Next Candidate

Owner decision (nothing authorized yet):

1. **Bind P4R6 + QR + AM in the FV2 lock** (agent recommendation), then run FV2 once, blind, on a credential slot with quota left. The FV2 protocol module needs a small change to bind the host-side repairs; that is preparation only.
2. **Draft V1.2 prepared input exposing existing entity names** (the EN option). This is an interface change and needs a DEC. Without it, P4 under-uses existing entities on real prose.
3. **Model check.** Run the same protocol with a stronger model as a comparison on DEV1/DEV2 before FV2.
4. **Housekeeping for the owner.** The FV1 packages are still missing on this machine, and `.env` repeats six keys under several slot numbers.

## M4-04B3N — FV2 LOCK BINDS P4R6 + QR + AM — Status: M4_04B3O_FV2_BLIND_RUN_SCORED

- **Authorization.** Option 1 of the Next Candidate above; the project owner asked for it on 2026-11-18 ("khóa P4R6 + QR + AM rồi chạy FV2 đi"). Recorded as DEC-027.
- **Change.** `m4_04b3n_fv2_protocol_v1.py` binds `PROMPT_VARIANT = "P4R6"` and `HOST_REPAIRS = ("QR", "AM")`. The credential slot moves from `gemini_slot_33`, which was out of daily quota, to `gemini_slot_40`. Model, temperature, the one structural repair per case and the scoring are unchanged. A protocol without the `host_repairs` key is still read as having none.
- **Run.** One blind FV2 run on slot 40. A protocol lock written for slot 33 was never used for any provider call. The first slot-40 attempt was refused before any provider call, because the runner's credential smoke still carried the FV1 slot; the runner now uses the FV2 lock's slot, with a regression test. The predictions are locked and hashed before the gold is opened.
- **Results.** First blind fresh-set result for P4: 12/12 structurally valid, 0 structural or transport failures, 4 repairs and 16 semantic jobs. Snapshot V2 guarded evaluator, REAL_SOURCE: all 12 COMPLETE_FOR_PROFILE, 194 required assertions, 0 pending adjudications. Pooled recall/precision 0.8557/0.9022 (means 0.8605/0.8976); unsupported rate 0.0924 (17, all UNRATED). Mean role/epistemic/referent accuracy 0.9697/1.0/0.9088; mean grounding precision/recall 0.8187/0.7116. Layers L0–L5: 12/4/9/7/1/1; full canonical case success 1/12 (0.0833). AM anchored 6 mentions, 65 were already located, 0 left unlocated and 0 pruned. Convention checker: 12 checked, one R-MEN-02 finding, every other rule 0. DEV2 comparison is tuning data, not validation: P4R6 (same with QR+AM offline) 9/10 valid, 89/119 recovered (0.748), role accuracy 0.963. Record: `benchmarks/m4_extraction/M4_04B3O_FV2_BLIND_RUN_RESULT.yaml` (aggregates only).
- **Limits.** Twelve short agent-authored Japanese units, not real chapters; gold is `AGENT_DRAFT_GOLD`/UNREVIEWED; one model; no holdout run. Weak layers are evidence grounding (L1 4/12; grounding recall 0.71) and coverage/full-case success (each 1/12); unsupported predictions are 9.2% and unrated. FV2 is now spent: any change after seeing these scores makes FV2 development data.

## Next Candidate

Owner decision (nothing authorized yet):

1. **Owner review of FV2 errors by category**, aggregate only, without changing anything that FV2 measured.
2. **Draft V1.2 prepared input exposing existing entity names.** This needs a DEC and addresses the real-prose gap from DEV1.
3. **Real-prose check.** Run the locked configuration on DEV1 and decide whether the holdout run is next.
4. **Housekeeping for the owner.** FV1 packages are missing on this machine, and `.env` has duplicate keys.

## M4-04B3Q — FV2 ERROR DIAGNOSIS — Status: M4_04B3Q_FV2_ERROR_DIAGNOSIS_RECORDED

The project owner authorized the aggregate review on 2026-11-18 (“Xem lỗi FV2 theo nhóm ... ok làm đi”). The diagnosis tool is `tools/story_extraction/diagnose_m4_04b3q_fv2_v1.py`.

- Evidence grounding (L1) was the first failure in 8 of 12 cases and the main blocker. Coverage (L4) was first in 3 cases, and 1 case fully passed.
- Of 166 matched assertions, 138 were grounded and 28 had wrong evidence spans. Predictions cited wider spans in 68 matches, including 52 `RefersTo` and 14 `NamedAs` matches.
- There were 4 wrong evidence roles and 6 wrong validity bounds (5 `Possesses`, 1 `Owns`).
- Of 21 missed required assertions, 9 had referent mismatches. Six of the 7 missed `RefersTo` resolutions had a different mention span.
- Of 17 unsupported assertions, 12 paired with a missed assertion or resolution, and the other 5 were on gold evidence.

The aggregate record is `benchmarks/m4_extraction/M4_04B3Q_FV2_ERROR_DIAGNOSIS.yaml`. FV2 is spent and cannot validate a change.

## Next Candidate

The owner has yet to choose or authorize any of these candidates.

1. **P4R7 + mention-evidence repair.** Develop exact mention evidence for `RefersTo` and `NamedAs` and the explicit-time-limit rule for `Possesses` and `Owns` on DEV1/DEV2, then evaluate on a new fresh set or the holdout.
2. **Draft V1.2 with existing entity names.** Requires a DEC.
3. **Real-prose check.** Run the locked configuration on DEV1.
4. **Housekeeping.** FV1 packages are missing, and `.env` has duplicate keys.

## M4-04B3R — MENTION-EVIDENCE REPAIR (ME) — Status: M4_04B3R_ME_DEVELOPMENT_CANDIDATE

The project owner authorized ME on DEV1/DEV2 on 2026-11-18 (“ok làm hướng (a) trên DEV1/DEV2 đi”), then authorized offline FV2 rescoring (“ok làm cách 1 đi”).

**FV2 is now development data because its saved responses were rescored with a repair chosen after diagnosis. M4-04B3O remains the only validation result.**

The offline replay kept the same primary/repair selection and used the Snapshot V2 guarded evaluator in `REAL_SOURCE` with no model call or adjudication. On FV2, the P4R6 + QR + AM baseline exactly reproduced the official scored run. FV2 had 12 valid cases and 194 required assertions.

| FV2 configuration | Grounded/matched | Wrong span | L1 pass | Full success | Required recovered | Unsupported |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| QR+AM | 138/166 | 28 | 4 | 1 | 166 | 17 |
| +ME_R (`RefersTo`) | 148/166 | 18 | 4 | 1 | 166 | 17 |
| +ME_N (`NamedAs`) | 143/166 | 23 | 4 | 1 | 166 | 17 |
| +ME | 153/166 | 13 | 5 | 1 | 166 | 17 |

- DEV2 rose from 82/89 to 83/89 grounded (wrong spans 7 to 6) with 5 L1 passes in both runs. DEV1 stayed at 3/8 grounded, 5 wrong spans and 5 L1 passes, while wrong roles fell from 8 to 6.
- ME removed most mention-level errors where exact spans are required, especially in FV2's mixed-role passages. DEV1 and DEV2 mostly use wider spans where the evaluator already accepts them. Recall, unsupported counts and structural validity were unchanged across the three sets. No regression was observed.
- FV2 gained one L1 pass. Remaining L1 failures involve evidence roles and non-mention spans for `Occurred`, `Participates`, `Possesses`, `Owns` and `TemporalRelation`. ME is a candidate for the next locked configuration, with validation on FV3 or the holdout.

The aggregate record is `benchmarks/m4_extraction/M4_04B3R_MENTION_EVIDENCE_REPAIR.yaml`.

## Next Candidate

The owner has yet to choose or authorize any of these candidates.

1. **Remaining L1 errors and the P4R7 validity rule.** Develop evidence-role and non-mention span fixes and the `Possesses`/`Owns` explicit-time-limit rule on DEV2 and FV2 development data.
2. **Validation for the next locked run.** Use a fresh FV3 set authored under Conventions V2 with more mixed-role passages, or use the holdout.
3. **Draft V1.2 with existing entity names.** Requires a DEC.
4. **Housekeeping.** FV1 packages are missing, and `.env` has duplicate keys.

## M4-04B3S — P4R7 HOST REPAIRS SE AND TB — Status: M4_04B3S_SE_TB_DEVELOPMENT_CANDIDATE

The project owner authorized option 1 of the M4-04B3R Next Candidate list on 2026-11-18 (“ok làm P4R7 đi, dùng codex nhé”). FV2 has been development data since M4-04B3R. M4-04B3O remains the only validation result.

The diagnosis after QR + AM + ME found three patterns.

- Predictions were narrower than gold in 9 of 11 non-mention wrong spans. Whole sentences account for 93/96 gold references on FV2, 259/290 on DEV1 and 5/60 on DEV2. A whole dialogue line includes the 「…」 brackets. DEV2 gold favors clauses.
- All six FV2 validity errors had OPEN start and end bounds on Possesses or Owns where gold used a TRANSFER anchor. The draft already contained the transfer in five of the six cases.
- V2 leaves dialogue-mention evidence roles unspecified. FV2 uses IN_WORLD_REPORT for 6/7, while DEV1 and DEV2 use DEPICTION for 4/4 and 5/5. The conventions gap needs an owner decision on a V3 rule. No repair was built for it.

Both host repairs are opt-in development options in `run_m4_p4_dev_v1.py`. They run in the order QR → AM → ME → SE → TB when enabled.

- **Sentence evidence (+SE).** `draft_sentence_evidence_v1.py` (`--sentence-evidence`) widens SUFFICIENT evidence for predicates other than RefersTo and NamedAs to the enclosing sentence or whole dialogue region. It refuses multi-sentence spans and preserves shared evidence items.
- **Transfer bounds (+TB).** `draft_transfer_bounds_v1.py` (`--transfer-bounds`) uses a unique TRANSFER anchor for an OPEN start bound on affirmed Possesses or Owns when the item is THEME and the holder is RECIPIENT. It also uses the anchor for an OPEN end bound on affirmed Possesses when the holder is SOURCE. It refuses ambiguity and incorrect text order.
- **P4R7 prompt.** `prompts/story_extraction_draft_p4r7_system_v1_1.txt` adds one possession-bounds paragraph to P4R6. P4R6 bytes were preserved. A P4R7 model run is pending.

As in M4-04B3R, the evaluation replayed saved P4R6 responses offline, with P4R6 + QR + AM + ME as the base. FV2 had 12 valid cases. Subset counts `INSUFFICIENT_SUPPORT_MARKED_SUFFICIENT`.

| FV2 configuration | Grounded/matched | Wrong span | Subset | Wrong role | Validity errors | L1 pass | Full success |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base | 153/166 | 13 | 0 | 4 | 6 | 5 | 1 |
| +SE | 157/166 | 8 | 1 | 4 | 6 | 5 | 1 |
| +TB | 153/166 | 13 | 0 | 4 | 1 | 5 | 1 |
| +SE+TB | 157/166 | 8 | 1 | 4 | 1 | 5 | 1 |

- **DEV results.** With SE, DEV1 rose from 3/8 to 5/8 grounded and DEV2 from 83/89 to 86/89. Both gained one L1 pass, from five to six. TB left both DEV scores unchanged. DEV2's remaining validity error is a NAMED_TIME bound.

- SE and TB reduced the errors they targeted, with recall, matched counts, unsupported counts and structural validity unchanged on all three sets. DEV1 gained one role mismatch where a widened span covers gold evidence with a different role.
- FV2 kept five L1 passes. Almost every failing case still has a dialogue-mention role error or a remaining span error, and the next case-level gain needs the owner's evidence-role rule. The one remaining FV2 validity error involves a pick-up GENERIC event that the P4R7 prompt addresses.

The aggregate record is `benchmarks/m4_extraction/M4_04B3S_P4R7_SENTENCE_EVIDENCE_TRANSFER_BOUNDS.yaml`.

## Next Candidate

The owner has yet to choose or authorize any of these candidates.

1. **Evidence-role rule for mentions inside dialogue.** Record Conventions V3 and a DEC, then align the gold or the prompt.
2. **P4R7 development model run.** Check the possession-bounds prompt rule on DEV2 and FV2 development data. This uses Gemini quota.
3. **Next locked validation.** Use FV3 or the holdout with P4R6 + QR + AM + ME + SE + TB, with P4R7 as an option after a development model run.
4. **Draft V1.2 with existing entity names.** Requires a DEC.
5. **Housekeeping.** Address missing FV1 packages and duplicate `.env` keys.

## M4-04B3T — CONVENTIONS V3: MENTIONS IN DIALOGUE ARE DEPICTION — Status: M4_04B3T_V3_ACCEPTED

On 2026-11-18, the project owner authorized option 1 of the M4-04B3S Next Candidate list (“ok làm cách 1 đi, dùng codex nhé”), then chose “Luôn DEPICTION.” DEC-028 records the acceptance of Conventions V3. P4R6 and P4R7 already follow the rule, so neither prompt needed an edit.

- **Conventions V3.** `docs/research/m4/M4_ANNOTATION_CONVENTIONS_V3.md` defines R-EVR-01. SUFFICIENT evidence for RefersTo or NamedAs uses DEPICTION when the mention span lies inside dialogue, including statements that report a fact or event. Evidence for the reported fact or event itself keeps IN_WORLD_REPORT.
- **Checker V2.** `tools/story_extraction/check_annotation_conventions_v2.py` implements the V1 rules plus R-EVR-01 and provides `align_mention_roles` for development rescoring only.
- **Gold checker counts.** The private run reported six R-EVR-01 violations on FV2, all IN_WORLD_REPORT. The aligner corrected all six, with zero refusals for shared evidence. DEV2 and DEV1 each had zero findings.

**DEVELOPMENT-ONLY.** The offline replay used saved P4R6 responses and aligned gold in memory. Sealed packages were preserved. M4-04B3O remains the only validation result. Subset counts `INSUFFICIENT_SUPPORT_MARKED_SUFFICIENT`.

| FV2 configuration | Gold | Grounded/matched | Wrong span | Subset | Wrong role | Validity errors | L1 pass | Full success |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| QR+AM+ME | Sealed | 153/166 | 13 | 0 | 4 | 6 | 5 | 1 |
| QR+AM+ME | V3-aligned | 153/166 | 13 | 0 | 0 | 6 | 6 | 1 |
| QR+AM+ME+SE+TB | Sealed | 157/166 | 8 | 1 | 4 | 1 | 5 | 1 |
| QR+AM+ME+SE+TB | V3-aligned | 157/166 | 8 | 1 | 0 | 1 | 6 | 1 |

- **DEV results.** With QR+AM+ME+SE+TB, V3-aligned and sealed scores agree. DEV2 had 86/89 grounded/matched, 3 wrong spans, 1 wrong role and 1 validity error. DEV1 had 5/8 grounded/matched, 3 wrong spans, 7 wrong roles and 0 validity errors. Both had 0 subset errors, 6 L1 passes and 0 full successes. All seven DEV1 role mismatches fall outside R-EVR-01 because they concern evidence other than mentions in dialogue.

- R-EVR-01 removes all four FV2 role mismatches in both configurations. DEV1 and DEV2 already follow the rule, so their scores stay the same.
- FV2 gained one L1 pass, from 5 to 6 of 12. Full success stayed at 1 of 12. With SE and TB, eight wrong spans and one subset error remain at L1, and other layers also limit full-case success.

The development candidate is P4R6 + QR + AM + ME + SE + TB scored under V3. Validation requires FV3 authored under V3 or the holdout.

The aggregate record is `benchmarks/m4_extraction/M4_04B3T_CONVENTIONS_V3_MENTION_ROLE.yaml`.

## Next Candidate

The owner has yet to choose or authorize any of these candidates.

1. **Next locked validation.** Author FV3 under V3 as a fresh sealed set with mixed-role passages, or open the holdout. Run locked P4R6 + QR + AM + ME + SE + TB, using P4R7 if its development run shows a gain.
2. **P4R7 development model run.** Run on DEV2 and FV2-dev. This uses Gemini quota.
3. **Full-case diagnosis.** Diagnose the layers beyond L1 that block full-case success on FV2-dev.
4. **Draft V1.2 with existing entity names.** Requires a DEC.
5. **Housekeeping.** Address missing FV1 packages and duplicate `.env` keys.

## M4-04B3U — FV2-DEV FULL-CASE BLOCKER DIAGNOSIS — Status: M4_04B3U_DIAGNOSIS_RECORDED

On 2026-11-18, the project owner authorized option 3 of the M4-04B3T Next Candidate list (“ok làm cách 3 đi, dùng codex nhé”) to diagnose the layers beyond L1 that block full-case success on FV2-dev.

**DEVELOPMENT-ONLY.** `tools/story_extraction/diagnose_m4_04b3u_fv2_dev_v1.py` verifies package hashes before opening gold, replays saved P4R6 responses with host repairs, supports optional V3 gold alignment in memory and reports only aggregate counts publicly. The run used QR+AM+ME+SE+TB and aligned six refs to V3. M4-04B3O remains the only validation result.

**Reproduction.** Identical to M4-04B3T with 12 valid cases, 166 matched, 157 grounded, 166 of 194 required recovered, 184 predicted, 17 unsupported, 6 L1 passes and 1 full success.

The counterfactuals remove every material failure in the named group and keep all other failures as scored. U denotes unsupported predictions. L3 and L4 share `MISSING_ENTITY_RESOLUTION`.

| Material failures removed | Full successes out of 12 |
| --- | ---: |
| L1 | 1 |
| L4 | 3 |
| U | 1 |
| L4+U | 6 |
| L1+L4+U | 11 |
| ALL_BUT_U | 5 |

- **Missed required (L4).** The 28 misses comprise 21 assertions and 7 entity resolutions. Assertion misses came from event identity mismatches (5), temporal structure (3), naming omissions (2), a missing participant (1) and other omissions (10). Three resolution misses had different mention spans and four were unextracted.
- **Unsupported pairing (U).** Twelve of 17 unsupported predictions represent the same content as a miss (Participates 4, Occurred 2, AnchorDate 2, Conveys 1 and RefersTo 3 paired with missed resolutions). The other five use gold evidence with no gold counterpart (NamedAs 3, Says 2).

- Full-case success requires no required misses, no unsupported predictions and clean evidence. L4 and U together block 11 of 12 cases. Removing both gives 6 full successes, adding L1 gives 11, and removing L1 alone leaves 1.
- Representation alignment is the largest single lever because it can resolve both halves of the 12 paired errors. Two misaligned events account for five misses. A coverage checklist addresses the 10 plain omissions and four missing resolutions. The five unsupported predictions on gold evidence warrant a gold-completeness or convention check.
- Full-case success is strict on 12 cases. Per-assertion recall (0.856) and precision are better development signals. Full-case success remains the validation gate.

The aggregate record is `benchmarks/m4_extraction/M4_04B3U_FV2_DEV_FULL_CASE_DIAGNOSIS.yaml`.

## Next Candidate

All candidates await the owner’s decision and authorization.

1. **Event identity and temporal-anchor alignment.** On FV2-dev and DEV2, use a convention rule or host repair for the two misaligned events and three temporal mismatches, clearing the associated unsupported predictions.
2. **Recall.** Use a coverage checklist for LocatedAt, Possesses, Manner, Attitude and mention resolution, with a P4R7 development model run using Gemini quota.
3. **Gold completeness.** Check the five unsupported predictions on gold evidence (NamedAs 3, Says 2) against Conventions V3.
4. **Next locked validation.** Run P4R6+QR+AM+ME+SE+TB on FV3 authored under V3 or on the holdout.
5. **Draft V1.2.** Requires a DEC.
6. **Housekeeping.** Address missing FV1 packages and duplicate `.env` keys.

## M4-04B3V — CONVENTIONS V4: EVENT DATES ON THE EVENT'S ANCHOR, HOST REPAIR DA, PROMPT P4R8 — Status: M4_04B3V_V4_ACCEPTED_DA_DEVELOPMENT_CANDIDATE

On 2026-11-22 the project owner authorized option 1 of the M4-04B3U Next Candidate list ("Oke thực hiện đi nào"), chose "Gắn vào mốc sự kiện" for the date rule (DEC-029) and, when Codex hit its usage limit, chose "Claude tự làm".

- **Diagnosis (FV2-dev, counts only).** The two misaligned events were event-kind choices: a pick-up of an unheld object predicted as TRANSFER and a hand wave predicted as MOVEMENT (gold GENERIC; both already excluded by V2's definitions). Two temporal misses were event dates put on separate NAMED_TIME anchors; one SIMULTANEOUS stated by "at that moment" was not predicted. The gold disagreed on dates: FV2 puts an event's date on its EVENT_TIME anchor (2), DEV2 on a separate NAMED_TIME anchor (2).
- **Conventions V4.** `docs/research/m4/M4_ANNOTATION_CONVENTIONS_V4.md` adds R-TIME-03 (a date stated for exactly one event in its sentence goes on that event's anchor) and clarifies R-EVT-01 (pick-up and gestures in place are GENERIC; an unnamed giver is still TRANSFER). Checker `check_annotation_conventions_v3.py` flags R-TIME-03 (FV2 0, DEV2 2, DEV1 0) and offers `align_date_anchors` for development rescoring.
- **Host repair DA.** `draft_date_anchor_v1.py` (`--date-anchor`, suffix +DA, off by default) moves the date to the event's anchor and redirects bounds and relations.
- **Prompt P4R8.** P4R7 plus the date rule, the event-kind clarifications and そのとき/その時/同時に as SIMULTANEOUS. Not run against a model.

**DEVELOPMENT-ONLY.** Offline replay of saved P4R6 responses with QR+AM+ME+SE+TB; gold aligned in memory (FV2 V3, DEV2 V4); sealed packages untouched. M4-04B3O remains the only validation result.

| Set (gold) | Repairs | Matched | Grounded | Unsupported | Validity errors | L1 pass | Full success |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| FV2 (aligned) | base | 166 | 157 | 17 | 1 | 6 | 1 |
| FV2 (aligned) | base+DA | 168 | 159 | 15 | 1 | 6 | 1 |
| DEV2 (V4-aligned) | base | 89 | 86 | 21 | 0 | 6 | 0 |
| DEV2 (V4-aligned) | base+DA | 89 | 86 | 19 | 0 | 6 | 0 |

- DEV1 is unchanged by DA. On sealed DEV2 gold, DA also lowers unsupported from 21 to 19 with no other change.
- DA turns both FV2 temporal misses and their paired unsupported predictions into matches with no regression. The event-kind misses and the missing SIMULTANEOUS need P4R8 and a development model run.

The aggregate record is `benchmarks/m4_extraction/M4_04B3V_CONVENTIONS_V4_DATE_ANCHOR.yaml`.

## Next Candidate

The owner has yet to choose or authorize any of these candidates.

1. **P4R8 development model run.** Run P4R8 + QR+AM+ME+SE+TB+DA on DEV2 and FV2-dev to check the event-kind, date and SIMULTANEOUS rules and recall (Gemini quota, about 50 requests).
2. **Next locked validation.** Author FV3 under V4, or open the holdout, for a locked blind run of the best development configuration.
3. **Recall.** Coverage checklist for LocatedAt, Possesses, Manner, Attitude and mention resolution.
4. **Draft V1.2 with existing entity names.** Requires a DEC.
5. **Housekeeping.** FV1 packages, `.env` duplicate keys.

## M4-04B3W — P4R8 DEVELOPMENT MODEL RUN (DEV2, FV2-DEV) — Status: M4_04B3W_P4R8_DEVELOPMENT_CANDIDATE

On 2026-11-22 the project owner authorized option 1 of the M4-04B3V Next Candidate list ("ok làm cách 1 đi, dùng codex nhé").

- **Development runner.** `run_m4_p4_dev_v1.py` gained `--dataset FV2` and `--fv2-dir`. It writes under `<root>/FV2/` with distinct `..._FV2_...` job IDs. The locked FV2 runner still refuses reruns. For scoring only, `--align-gold` applies V3 `align_mention_roles` then V4 `align_date_anchors` in memory. It preserves `score.json` and writes `score_aligned.json` with `gold_alignment: V4_DEVELOPMENT_ONLY`.

**DEVELOPMENT-ONLY.** P4R8 ran on `gemini-3.5-flash-lite` with QR+AM+ME+SE+TB+DA and one sample per case. Each case received one primary request and at most one structural repair. Credential slot 21 served about 21 requests for DEV2 and 25 for FV2-dev. The comparison replays saved P4R6 responses from M4-04B3L2 (DEV2) and M4-04B3O (FV2 blind run) offline with the same repairs and gold alignment. M4-04B3O remains the only validation result.

**DEV2** had 10 cases and 119 required items. Both prompts failed structural validation on the same case. The table covers the nine common valid cases with aligned gold.

| Prompt | Recovered | Grounded | Predicted | Unsupported | L1 pass | Full success |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| P4R6 (replay) | 89 | 86 | 108 | 19 | 6 | 0 |
| P4R8 (live) | 89 | 82 | 113 | 24 | 4 | 0 |

V4 gold alignment reduced validity errors from 1 to 0 for each prompt. All other DEV2 scores were the same before and after alignment.

**FV2-dev** had 12 cases and 194 required items. P4R6 produced 12 structurally valid cases and P4R8 produced 11. The official aligned P4R8 development score was 0.905 recall, 0.926 precision, 6 L1 passes and 1 full success. Scoring against unaligned gold gave 4 L1 passes and 0 full successes. The table compares the 11 common valid cases with aligned gold.

| Prompt | Recovered | Grounded | Unsupported | L1 pass | Full success | Missing entity resolutions | Validity errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| P4R6 (replay) | 154 | 145 | 14 | 5 | 1 | 7 | 1 |
| P4R8 (live) | 162 | 155 | 13 | 6 | 1 | 4 | 2 |

P4R6 recovered 14 required items with 1 unsupported prediction on the case excluded from the paired comparison. Among the paired cases, one gained full success and another lost it with 3 unsupported predictions.

- On FV2-dev, P4R8 recovered 8 more required items and grounded 10 more. Missing entity resolutions fell from 7 to 4 and unsupported predictions from 14 to 13. The largest gains came from the two event-kind misses diagnosed in M4-04B3V. The hand-wave case gained 2 recoveries (unsupported 3 → 1) and the pick-up case gained 4 (unsupported 5 → 2).
- DEV2 recall was equal. The increases in unsupported mention, name and speech predictions fall outside the new rules and are consistent with run-to-run variance. One sample per prompt cannot separate a prompt effect from variance.
- The lost FV2-dev case failed on an out-of-vocabulary `NamedAs.name_kind` token, unrelated to the P4R8 rule changes. Every subset of the six host repairs reproduced the vocabulary failure on replay. The structural repair then failed on quote occurrences. A vocabulary guard before compilation could recover such cases.
- P4R8 + QR+AM+ME+SE+TB+DA is the candidate for the next locked validation.

The aggregate record is `benchmarks/m4_extraction/M4_04B3W_P4R8_DEV_MODEL_RUN.yaml`.

## Next Candidate

The owner has yet to choose or authorize any of these candidates.

1. **Next locked validation.** The owner chooses between FV3 authored under V4 and the holdout. A DEC binds P4R8 + QR+AM+ME+SE+TB+DA before the run.
2. **Second development sample.** Run both P4R6 and P4R8 on DEV2 and FV2-dev to measure run-to-run variance. This uses Gemini quota.
3. **Vocabulary guard.** Check for out-of-vocabulary tokens such as `name_kind` before compiling.
4. **Recall.** Develop a coverage checklist for LocatedAt, Possesses, Manner, Attitude and mention resolution.
5. **Draft V1.2 with existing entity names.** Requires a DEC.
6. **Housekeeping.** Address FV1 packages and duplicate keys in `.env`.

## M4-04B3X — HOST REPAIR VG (VOCABULARY GUARD) — Status: M4_04B3X_VG_DEVELOPMENT_CANDIDATE

On 2026-11-22 the owner authorized option 3 of the M4-04B3W Next Candidate list with “ok làm cách 3 đi, dùng codex nhé”.

- `tools/story_extraction/draft_vocabulary_guard_v1.py` checks TOKEN arguments using the same canonical predicate registry loader as the conformance check. VG normalizes a value if its uppercase, underscore form is in the vocabulary. Otherwise it drops the proposition and its assertions, then removes evidence left unreferenced by the drop. VG refuses the drop if another reference to the proposition exists. The dev option `--vocabulary-guard` is off by default and appends `+VG` as the final repair in QR+AM+ME+SE+TB+DA+VG.

**DEVELOPMENT-ONLY.** Offline replay compared VG off and on using the same saved responses and the six base repairs. Replay made no model calls. Scoring aligned gold in memory for FV2-dev (V3 then V4) and DEV2 (V4). DEV1 used sealed gold. M4-04B3O remains the only validation result.

| Run | VG | Valid | Recovered | Grounded | Predicted | Unsupported | L1 pass | Full success |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FV2-dev P4R8 | off | 11 | 162 | 155 | 175 | 13 | 6 | 1 |
| FV2-dev P4R8 | on | 12 | 176 | 169 | 189 | 13 | 7 | 1 |
| DEV2 P4R8 | off | 9 | 89 | 82 | 113 | 24 | 4 | 0 |
| DEV2 P4R8 | on | 9 | 89 | 82 | 111 | 22 | 4 | 0 |

P4R6 runs and DEV1 identical with VG.

Across all 12 FV2-dev cases with the same seven repairs, P4R8 recovered 176/194 required assertions (recall 0.907) versus 168/194 (0.866) for P4R6. Unsupported predictions were 13 versus 15, L1 passes 7 versus 6, and full successes 1 versus 1.

- VG recovered the FV2-dev case lost to an out-of-vocabulary token. On DEV2, VG made one P4R8 primary attempt valid, replacing the repaired attempt and removing two unsupported predictions. Results were identical wherever no such token occurred, with no regression on any of the five saved runs.
- P4R8 + QR+AM+ME+SE+TB+DA+VG is the development candidate for the next locked validation. Each prompt still has one model sample.

The aggregate record is `benchmarks/m4_extraction/M4_04B3X_VOCABULARY_GUARD.yaml`.

## Next Candidate

The owner has yet to choose or authorize any of these candidates.

1. **Next locked validation.** Validate P4R8 + QR+AM+ME+SE+TB+DA+VG on FV3 authored under V4 (recommended to keep the holdout for last), or on the holdout. A DEC binds the configuration before the run.
2. **Second development sample.** Run P4R6 and P4R8 again on DEV2 and FV2-dev to measure run-to-run variance. This uses Gemini quota.
3. **Recall.** Develop a coverage checklist for LocatedAt, Possesses, Manner, Attitude and mention resolution.
4. **Draft V1.2 with existing entity names.** Requires a DEC.
5. **Housekeeping.** Address FV1 packages and duplicate keys in `.env`.

## M4-04B3Y/Z — FV3 SEALED AND LOCKED BLIND RUN — Status: M4_04B3Z_FV3_BLIND_RUN_SCORED

On 2026-11-22 the owner authorized FV3 under DEC-030 (“ok làm cách 1 đi, tạo FV3”) and chose the author (“Codex, đổi sang tk …23”).

### FV3 seal (M4-04B3Y)

- Codex authored and sealed 16 original units on a separate account under Conventions V4. The developer never opened the FV3 text or gold.
- The seal covered 165 required assertions and 31 eligible passages, including 7 mixed-role passages. Checker V3 returned zero findings on every rule, and all 16 units passed the representational gate.

### Lock and run (M4-04B3Z)

- Preflight passed for `m4_04b3z_fv3_protocol_v1.py`. The lock bound P4R8 and host repairs QR, AM, ME, SE, TB, DA and VG to `gemini-3.5-flash-lite` on `gemini_slot_40`, with one primary attempt and at most one structural repair per case.
- The single run on 2026-11-22 produced 15 structurally valid cases, one structural failure and zero transport failures. The scorer verified all locks and package hashes before opening gold. Provider operations after gold opened were zero. The Snapshot V2 guarded evaluator scored in `REAL_SOURCE` mode without adjudication or gold alignment.

| Measure | FV3 blind (P4R8) | FV2 blind (P4R6 + QR + AM) |
| --- | ---: | ---: |
| Structurally valid | 15/16 | 12/12 |
| Pooled recall on valid cases | 0.7931 (115/145) | 0.856 |
| Pooled precision | 0.7823 | 0.902 |
| Unsupported assertion rate | 20.27% | 9.2% |
| L1 pass among valid cases | 9/15 | 4/12 |
| Full-case success across all cases | 0/16 | 1/12 |

Counting the invalid FV3 case as zero gives recall of 115/165 (0.697). FV2 and FV3 contain different units, so the blind comparison is unpaired.

- Failure codes recorded 25 missed required assertions, 28 unsupported assertions, 10 wrong evidence roles, 5 missing and 2 wrong entity resolutions, 2 duplicate assertions, 1 wrong evidence span, 1 insufficient support marked sufficient and 1 canonical conformance failure.

**FV3 is now development data under DEC-030. The holdout stays closed.**

### Interpretation

- The span repairs carried over to FV3. Nine of 15 valid cases passed evidence grounding, compared with four of 12 on FV2 blind. FV3 had one wrong evidence span.
- The FV2-dev gains in recall and precision did not transfer. Recall fell from the M4-04B3X development estimate of 0.907 to 0.793. Precision was 0.782, with unsupported predictions at about twice the FV2 blind rate. The development records acknowledged the overfitting risk of selecting rules on FV2-dev. FV3 stressed mixed-role passages, where 10 evidence-role mismatches occurred.
- Full-case success remained out of reach at 0/16. Participates and TemporalRelation led the misses (11 and 4). Participates and NamedAs led the unsupported predictions (9 each).

Records: [FV3 seal](../benchmarks/m4_extraction/M4_04B3Y_FRESH_VALIDATION_V3_SEAL_RESULT.yaml) and [FV3 blind run](../benchmarks/m4_extraction/M4_04B3Z_FV3_BLIND_RUN_RESULT.yaml).

## Next Candidate

The owner decides. None of the following work is authorized.

1. Diagnose FV3 as development data by category, focusing on role errors in mixed-role passages, unsupported Participates/NamedAs and missed Participates/TemporalRelation.
2. Take a second sample of the locked configuration on FV2-dev and FV3-dev to separate run-to-run variance from prompt effects. This requires Gemini quota.
3. Address unsupported predictions to improve precision before any further locked run.
4. Keep the holdout closed until the owner chooses a configuration using evidence from more than one fresh set.
5. Consider Draft V1.2, which requires a DEC.
6. Housekeeping.

## M4-04B4A — FV3 ERROR DIAGNOSIS — Status: M4_04B4A_DIAGNOSIS_RECORDED

On 2026-11-22 the project owner authorized option 1 of the M4-04B3Z Next Candidate list ("ok làm cách 1 đi, dùng codex nhé"); Codex was out of quota and the owner chose "Claude tự chẩn đoán ngay". **DEVELOPMENT-ONLY:** FV3 has been development data since M4-04B3Z; the diagnosis reads the locked predictions as scored.

- **Role errors (10).** Every one is DEPICTION where the gold uses NARRATION_SUMMARY (8) or RETROSPECTIVE (2), all in narration, none in dialogue. Six are mention evidence inside those sentences. The DEPICTION default introduced in P4R6 (tuned on DEV2) overcorrected for summary and flashback narration; Conventions V4 leave mention roles in non-depicted narration unsettled.
- **Unsupported NamedAs (9 of 30 unsupported).** Role or occupation nouns and common nouns for objects or places were asserted as names (TITLE, GIVEN, EPITHET); the gold names none of these entities.
- **Participates (9 unsupported, 11 missed).** Five errors are PATIENT/THEME disagreements on the R-ROLE-03 boundary, each counted as one miss and one unsupported prediction; two follow from unaligned events.
- **Other misses.** TemporalRelation 4, entity resolutions 5, a few single omissions.

Together the three patterns account for 10 role errors, 14 unsupported predictions and at least 5 misses. The aggregate record is `benchmarks/m4_extraction/M4_04B4A_FV3_ERROR_DIAGNOSIS.yaml`.

## Next Candidate

The owner has yet to choose or authorize any of these candidates.

1. **Conventions V5.** Owner decisions on the evidence role of mentions in non-depicted narration (follow the sentence role) and on NamedAs for role and common nouns.
2. **Prompt P4R9 and a role-propagation host repair,** developed on FV2-dev and FV3-dev together and measured on both (Gemini quota for a development run).
3. **Run-to-run variance sample** of the locked configuration before any further locked run.
4. **Holdout stays closed** until a configuration has evidence from more than one fresh set.
5. **Draft V1.2 with existing entity names.** Requires a DEC.

## M4-04B4B — CONVENTIONS V5: MENTION ROLES FOLLOW THE SENTENCE; NAMEDAS ONLY FOR PROPER NAMES — Status: M4_04B4B_V5_ACCEPTED

On 2026-11-22 the project owner authorized option 1 of the M4-04B4A Next Candidate list ("oke làm cách 1 đi, codex hết token rồi bạn làm luôn nhé") and chose "Theo vai trò của câu" and "Chỉ tên riêng" (DEC-031).

- **Conventions V5.** `docs/research/m4/M4_ANNOTATION_CONVENTIONS_V5.md` adds R-EVR-02 (outside dialogue, a mention's evidence takes its sentence's role) and R-NAME-05 (`NamedAs` only for proper names; role, occupation and common nouns are never names), and narrows `TITLE`/`EPITHET` in R-NAME-02.
- **Checker V4.** `tools/story_extraction/check_annotation_conventions_v4.py` adds the consistency check of R-EVR-02. On existing gold it finds DEV1 0, DEV2 1, FV2 0, FV3 0.
- **Gold agreement.** The gold of all four sets names only characters with personal names (no `TITLE`, no `EPITHET`). The rules address the 10 role errors and 9 unsupported `NamedAs` of the FV3 blind run.
- **Prompt status.** P4R6 to P4R8 conflict with V5 (DEPICTION default, unrestricted `NamedAs`); a new variant is needed before the next development run.

The aggregate record is `benchmarks/m4_extraction/M4_04B4B_CONVENTIONS_V5.yaml`.

## Next Candidate

The owner has yet to choose or authorize any of these candidates.

1. **Prompt P4R9 under V5,** plus a host repair that gives mention evidence the role of the other evidence in its sentence, developed on FV2-dev and FV3-dev together and measured on both (Gemini quota for a development run).
2. **PATIENT/THEME boundary (R-ROLE-03)** review on FV3-dev, the third pattern of M4-04B4A.
3. **Run-to-run variance sample** before any further locked run.
4. **Holdout stays closed** until a configuration has evidence from more than one fresh set.
5. **Draft V1.2 with existing entity names.** Requires a DEC.

## M8 Narrative Planning — ACCEPTED as a baseline (DEC-023, 2026-11-15)

- **Plan checks (`plan_review.py`):** refs are hard checks; a callback in the wrong order is a soft error. Pacing and new names or numbers in free text are advisory.
- **Owner review:** `plan_review.html` shows the plan, and `plan_review_form.md` edits are applied on `--resume` before writing.
- **Offline scan of 28 plans:** 1 real pacing finding, and 11 false name warnings ("Thiên sứ").
- **Open:** the judgement of hook and pacing quality stays with the owner's M1/M9 review.

## M7 Story Brief — ACCEPTED (DEC-022, 2026-11-15)

- **Deliverable:** the episode Story Brief is written before planning: `story_brief.json/.md/.html`, built from evidence-quoted chapter briefs, the recap and the M6 callbacks.
- **Brief check:** each chapter brief is checked against its source; corrections that pass every brief check are applied to the run's copy, and the rest go to `brief_check.md` for review. The trial found 15 problems in 7 chapters, 14 of them real.
- **Owner review:** `brief_review_form.md` changes are applied before planning on `--resume`.
- **Open:** there is no sealed brief-fidelity benchmark; brief coverage is about 80% of the DEV questions; one stored correction still conflicts with the deterministic hedge check and waits for the reviewer.

## M6 Retrieval Baseline — ACCEPTED as a baseline over the brief memory (DEC-021, 2026-11-15)

- **Phase 1** (PR #5, merged 2026-11-15): cutoff-safe passage retrieval; details below.
- **Phase 2** (brief retrieval v1): brief items with complete evidence expansion, entity evidence (partial) and episode callback candidates. DEV v1, no model: Vietnamese Success@10 80.0% (passage BM25 0%, e5-large 53.3%); brief-then-passage Success@30 90.0% overall (best Phase 1: hybrid-large 86.7%); 0 spoiler violations. Details: `docs/research/retrieval/M6_PHASE2_BRIEF_RETRIEVAL_V1.md`.
- **Open:** exhaustive entity evidence depends on M4/M5 and moves to M10; the probes are DEV, not sealed; the Windows diff-coverage path bug in the protected gate is left to the owner.

### Phase 1 record (spike, as merged)

- Pinned CPU E5 small/large and BM25+dense RRF variants now run offline with inclusive cutoff checks. Spoiler violations remain zero. This spike does not complete M6.
- DEV Hit@10 (overall / ja / vi): BM25 50% / 100% / 0%; small and hybrid-small 80% / 100% / 60%; large and hybrid-large 100% / 100% / 100%. Five probes/language: one probe is 20 points.
- Private CUTOFF_FILTERED exactly reproduces M1: small Hit/Recall/Success@10 = 93.33% / 56.67% / 20%, full MRR 0.3446; large = 80% / 57.78% / 26.67%, full MRR 0.4209. BM25 also reproduces; hybrids change MRR but preserve depth-10/20 hit/recall/success.
- Private metrics now include full MRR, mrr@10 and depth 20. Small DEV/private aggregates are identical across two fresh-process runs. Full evaluation: 1373.2s; small repeat: 207.7s. Raw artifacts stay under ignored `.local/`.
- Quality gate passes in CI (PR #5, Linux) on every commit: all suites green, diff coverage of changed `tools/` lines 97.0% of 366. An independent read-only review found no spoiler leak; its four findings are fixed with regression tests. Real-model tests are not gated into CI; adding a gate in the protected `tests/environment_gates.yaml` needs an owner decision.
- Environment, tables and limits: `docs/research/retrieval/M6_RETRIEVAL_BASELINE_V0.md`. Phase 2 is not started; its interface PROPOSAL (not agreed, eight open decisions for the owner and the pipeline work) is `docs/research/retrieval/M6_PHASE2_BRIEF_RETRIEVAL_PROPOSAL_V0.md`.
- Opt-in passage-embedding cache (`--cache-dir`) reuses dense passage embeddings across processes with results identical to uncached runs; for e5-small it saves only ~4 s of a ~22 s CLI call because model loading dominates. Cutoff safety is unchanged.
- DEV v1 locks 30 independent-language probes (15 ja/15 vi; 12 multi-passage, six boundary); offline results provisionally favor `dense_e5_large` for Vietnamese briefs (vi Recall/Success@10 63.33%/53.33%) at ~4–5× small's query-encoding cost, while multi-passage completion remains weak. Counts, fixture hash, full tables and limits are in the retrieval baseline document.
- Completeness is now the owner criterion: Recall and Full_Evidence_Success at actual writer delivery depth. Story-aware corpora/indexes/caches and source-language tokenizer selection preserve the Japanese baseline.
- Depth curve: DEV v1 large Recall/FES @10 68.33/60.00% -> @50 91.67/90.00%; hybrid-large @50 95.00/93.33%. Private large @30 91.11/80.00%, @50 93.33/86.67%; both dense curves reproduce M1, with no tested private depth reaching 100%.
- Phase 2 remains PROPOSAL (13 open decisions): larger delivery budgets, entity-scoped M4/M5 completeness with partial roster/retrieval safety nets, and event coverage checks. New `M6_CHARACTER_DOSSIER_EVAL_PROPOSAL_V0.md` proposes independent locked gold over chapters 1–5; no gold or implementation authored.

## M9 Script Quality Gate — protocol v0 and review kit (2026-11-23) — Status: M9_GATE_PROTOCOL_READY

The project owner asked for the gate to be prepared and chose the sample and the pass rule (DEC-033). Nothing has been generated or reviewed yet, so the gate is still NOT YET EVALUATED.

- **Protocol:** `docs/research/m9/M9_SCRIPT_QUALITY_GATE_PROTOCOL_V0.md`. Four season episodes, chapters 6–8, 9–11, 12–14 and 15–17, with recap. They use profile `VI_YOUTUBE_CASUAL_V0`, the single model `gemini-3.8-flash` and three revision rounds. The configuration is frozen in `gate_lock.json` before generation, and each episode gets one attempt.
- **Review kit:** `tools/story_pipeline/gate_review.py`.
  - `lock` freezes the commit and the hashes.
  - `form` writes a contract-complete Vietnamese form per episode, with the request record filled in and the critic's findings as candidates to confirm or reject.
  - `score` computes the gate statuses, the trace verdict and the official verdict (contract sections 15–16).
  - `summary` applies the pass rule.
- **Pass rule:** all four reviewed by the owner, no `FAIL`, no `CRITICAL` finding, at least three of four `PASS` or `PASS_WITH_MINOR_EDITS`.

## Free LLM infrastructure, Phase 1 (2026-11-23)

Status: FREE_LLM_PHASE1_ACCEPTED
The Gemini pipeline requires the owner's free-tier confirmation (one `.env` line for all keys).
SQLite retains quota blocks per project and model across CLI runs.
The offline configuration check and setup guide support migration of existing settings.
DEC-034 accepted by the owner on 2026-11-23.

## Gemini simple key pool (2026-11-23)

Status: GEMINI_SIMPLE_KEY_POOL_ACCEPTED

Numbered keys select a reviewed free-tier model chain. Optional labels share cooldowns.
The router pauses after three 429s per model request by default. DEC-036 accepted by the owner on 2026-11-23.

## Next Candidate

1. **Generate the gate sample.** Lock, then run the season on chapters 6–17 (Gemini quota: about 20 calls an episode).
2. **Owner review** of the four forms, then `gate_review summary` and a counts-only record.

## Unified Free LLM Router, Phase 5 (2026-11-24)

Status: UNIFIED_ROUTER_ACCEPTED

The story pipeline adds opt-in Groq, OpenRouter, Cloudflare and policy-based AUTO routing over the existing free-only providers. The default remains Gemini. The proposed decision is DEC-040.

M9 sample `m9_gate_v0` is bound to the single model `gemini-3.8-flash` and commit `840b6a4`. Protocol v0 section 3 freezes the pipeline between episodes. The locked sample must continue under its pinned setup. Phase 5 goes through owner review before any merge decision.

## AI Operations Dashboard, Phase 6B (2026-11-24)

Status: OPS_DASHBOARD_LIVE_ACCEPTED

The dashboard connects Phase 5 telemetry and quota SQLite, the routing policy, offline
provider summaries, and pipeline and season metadata through read-only sources. The
live interface preserves numeric provenance and limits locked M9 seasons to their status.
Phase 6A mock data remains available with `--mock`. See [DEC-041](DECISIONS.md#dec-041--ai-operations-dashboard-foundation-phase-6a).

## Model Benchmark Framework, Phase 7A (2026-11-24) — MODEL_BENCH_7A_PENDING_REVIEW

Phase 7A adds an offline registry, task taxonomy, synthetic DEV dataset and runner.
The default invocation prints a quota and token estimate. The fake runner exercises
checkpointing, deterministic scoring and human-review exports. The draft gold and
rubrics await owner review. Phase 7B measurements require an owner-approved plan.
See [DEC-042](DECISIONS.md#dec-042--model-benchmark-framework-phase-7a) and the
[Vietnamese guide](guides/MODEL_BENCH.md).

## Phase 7B Groq calibration and Brief Repair V2 probe (2026-11-26)

GPT-OSS 120B produced valid JSON on two of the three shared Wave 1 failures with a
1,024-token cap. Structured Outputs strict mode recovered the remaining case.
The full Brief probe passed hard validation and retained two soft warnings.
The two writing scores are pending owner review. The paired C0–C3 pilot awaits
owner approval with 63 of 64 dispatches available. M9 r2 stays paused.
[Calibration and probe results](engineering/PHASE_7_GROQ_120B_CALIBRATION_RESULTS.md).

## Brief Repair V2 · paired DEV pilot (2026-11-26)

The approved GPT-OSS 120B pilot completed all 32 case–arm runs on Groq Free.
The pilot used 33 repair calls and one earlier capacity probe. C0 recovered 6/6
hard-invalid starts. C1 recovered 4/6, and C2 and C3 each recovered 5/6. All
three targeted arms retained one compound fact. Blinded owner review is pending.
The owner retained C0 for production based on recovery and evidence coverage.
GPT-OSS 120B remains the preferred Phase 7C experimental model. C4 and Source Check
S0/S1 are pending separate live approvals. M9 r2 stays paused.
[Pilot results](engineering/BRIEF_REPAIR_V2_PILOT_RESULTS_20261126.md).

## Phase 7C · final DEV comparisons (2026-11-26)

Both owner-approved runs completed on Groq Free GPT-OSS 120B. C0 and C4 recovered
all four hard-invalid starts. C4 avoided one full repair by deterministic
normalization. The Brief Repair ledger closed at 45/64. Source Check used 6/6
on its separate ledger and showed no measured cache benefit on this fixture.
The minimal C4 integration proposal and blinded semantic review await the owner.
Production routing stays unchanged and M9 r2 stays paused.
[Final Phase 7C readout](engineering/PHASE_7C_FINAL_RESULTS_20261126.md).

## Phase 7 research closeout and operational handoff (2026-11-26)

C0 and C4 recovered 4/4 hard-invalid starts on six new held-back DEV cases. C4's
verified deterministic gain was one avoided full repair. Source Check repeats showed no
operational cache benefit. Owner semantic review is pending. Prioritize the data integrity
and M9 protocol reviews ahead of Dashboard integration. M9 r2 remains PAUSED.
[Final research results](engineering/PHASE_7C_FINAL_RESULTS_20261126.md) ·
[Phase 7D operations and product handoff](engineering/PHASE_7_CLOSEOUT_20261126.md).

## M9 r2 · DEC-043 continuity and content retry (2026-11-26)

DEC-043 records the owner-approved re-lock to the single model gemini-3.6-flash
at revision 840b6a4. The initial gemini-3.8-flash attempt remains archived
separately. During r2, a hard content-validation stop in the chapter 10 Brief
was retried with owner permission to continue the stage. Its effect on gate
eligibility remains an owner decision under the one-attempt rule.
M9 r2 is PAUSED and the gate is NOT EVALUATED.
[DEC-043](DECISIONS.md#dec-043--m9-gate-sample-re-locked-on-gemini-36-flash) ·
[Protocol and operational status](research/m9/M9_SCRIPT_QUALITY_GATE_PROTOCOL_V0.md#10-operational-status-of-r2--2026-11-26).

## PFS-02B · opt-in episode evidence integration (2026-11-30)

Implementation pending independent review and owner acceptance. The unlocked
pipeline and season entrypoints can assemble a versioned episode evidence pack,
preserve current CORE/source-first coverage and retrieve strictly earlier context
through the existing AdaptiveEvidenceEngineV1, with an explicitly recorded lexical
fallback. Planner and Writer receive original source evidence under model-aware
admission, deterministic atomic-set pruning and crash-recoverable dependency
invalidation. Default legacy execution and locked M9 remain unchanged.

Offline production-path acceptance and cached-E5 smoke evidence, CLI instructions,
artifact example, limits and an unexecuted bounded paired quality evaluation are
recorded in the [PFS-02B handoff](engineering/PFS_02B_EPISODE_EVIDENCE_INTEGRATION.md).
This is prototype integration, not a milestone completion or script-quality verdict.
No live evaluation ran and PFS-03 has not started.

## Experiment A · ordinary DEV execution policy v2 (2026-12-04)

Owner-authorized [DEC-047](DECISIONS.md#dec-047--simplify-ordinary-gemini-dev-execution)
replaces mandatory provider evidence files and availability proof with reusable truthful
local declarations and existing free-only checks. Implementation awaits PR review and merge.
New v2 manifests require new revision/hash-bound approval; historical locks remain intact.
The Brief, frozen evidence, context guard, four-dispatch/$0 budget and durable admission
diagnostics are unchanged. No live inference ran as part of this change.
[Updated execution instructions](engineering/EXPERIMENT_A_ENABLEMENT.md).

## Script Workspace Phase 1 (2026-12-05)

The owner prioritized a local Vietnamese script editor for daily use. The
[workspace and startup guide](guides/script-workspace/README.md) cover import,
section editing, version comparison, restore and export. Owner review is pending.
Experiment A/B Web trials and B-Compression remain exploratory. Narrative
architecture research and audio evaluation are paused. B-Audio, multi-chapter
expansion, RAG evaluation and architecture selection remain deferred.

## Script Workspace Phase 2 (2026-12-05)

PR #64 merged at `ae4b640` with passing post-merge CI. The local library now
supports editable story metadata, covers, search and archival, stable seasons and
episode identities, and manual production tracking tied to a saved script version.
Schema v2 migration requires explicit CLI consent and creates a backup first.
Migration verification uses synthetic Phase 1 libraries, including process
interruption and preservation of IDs, original bytes and version lineage.
Owner review of Phase 2 is pending. See the
[Vietnamese workspace guide](guides/script-workspace/README.md).

## Character Workspace Phase 3 (2026-12-05)

PR #65 was merged with owner authorization as `b4a74a8`. Its tree matches the
reviewed `8eaa8cc` revision and post-merge CI passed. Phase 3 adds a local
per-story editorial character library, explicit roster/glossary import preview,
advisory saved-script checks and a separate pronunciation dictionary.
Character records use story metadata behind a schema v3 compatibility boundary.
Explicit, backed-up Phase 1/v2 migration preserves all rows and production pins;
the reviewed Phase 2 loader refuses upgraded libraries without modifying them.
The PR #66 review follow-up (2026-12-06) also prevents lowering saved character
information cutoffs and excludes shared identity names from pronunciation rules,
including identities without confirmed hints. Unknown chapter provenance remains
excluded from scoped exports. All migration verification uses synthetic libraries.
Independent review and owner acceptance of Phase 3 are pending.
See the [Vietnamese guide](guides/script-workspace/README.md#nhân-vật-và-cách-đọc).

## Source Workspace Phase 4 (2026-12-06)

The owner accepted Phase 3 F1–F3 and authorized merging PR #66 at exact HEAD
`6f8e890`. Normal merge `b78348c` has an identical tree and passing post-merge
CI run `47549934674`. GitHub's cleanup removed the Phase 3 branch; it was restored
at the exact reviewed reference without changing repository settings.

Phase 4 adds local text-source collections, explicit import previews, immutable
original/prepared revisions, a source reader beside saved scripts, manual exact-version
passage references and revision-pinned offline episode context packages. It reuses
the unchanged frozen M3 adapter and preparation helpers. Schema v4 migration requires
explicit consent and a consistent backup; verification uses synthetic libraries only.
Independent review and owner acceptance are pending. No inference, retrieval change
or production automation is introduced. [Vietnamese source guide](guides/script-workspace/README.md#nguồn-truyện).

PR #67 review follow-up (2026-12-06) resets source collection UI state only after
successful guarded navigation, binds exports to the displayed saved-selection
revision, and enforces manual reference chapter scope. Historical/current references
remain explicit manual records; new future or unverified-scope references are refused.
Existing records are retained and classified without a schema change or migration.

## Production Handoff Phase 5 (2026-12-06)

The owner accepted PR #67 at exact HEAD `492e9cf` and authorized normal merge
`f0b7947`. The merge tree matches the reviewed revision and post-merge CI run
`47616038846` passed before Phase 5 implementation. GitHub cleanup removed the
Phase 4 branch; it was restored at the exact reviewed reference.

The offline handoff screen previews the saved production pin, source selection,
manual review state and pronunciation revision. Explicitly confirmed snapshots
retain exact narration/script text, safe optional naming/reference data and file
checksums in immutable ZIP history. Schema v5 migration adds that history after
explicit consent and consistent backup; all verification uses synthetic libraries.

AI-Voice-Studio remote main is `734db825`, matching the supplied reference. Its
UTF-8 TXT import and source/target dictionary entry contracts were inspected.
Native handoff ZIP import is not implemented there; manual transfer, a proposed
consumer contract and synthetic fixture are documented. Pronunciation Lab's manual
JSON candidates are a separate contract. No Voice Studio code or owner databases
were changed, no TTS/GPU/API inference was invoked, and DEC-009 remains in force.
Independent review is pending. [Vietnamese handoff guide](guides/script-workspace/README.md#bàn-giao-sản-xuất-ngoại-tuyến).

PR #68 final validator follow-up checks normalized pronunciation ownership and
per-identity target consistency independently of the supplied conflicts list.
Scoped glossary packages also require valid per-character chapter cutoffs and
known in-scope reference evidence. Rehashed adversarial ZIP regressions cover both
checks while retaining valid v1 packages and equivalent same-identity spellings.
No schema change, owner-library migration or Voice Studio change is involved.

## AI Storytelling Studio Phase 6 (implementation, 2026-12-06)

PR #68 was accepted at `17d66b2`, merged with normal merge `81b0d19`, and
post-merge CI `47631388006` passed. The merge tree matches the accepted tree;
the Phase 5 branch reference was restored after GitHub cleanup. Phase 6 starts
in the isolated `feat/product-integration-phase6` worktree from that main.

Owner scope: consolidate the existing five workspaces into AI Storytelling Studio
with seven working navigation destinations, real-data overview, searchable library,
wide editor/outline/source comparison, coherent source/character/production areas,
persistent appearance and reading preferences, and explicit Windows library startup.
Keep the existing framework-free frontend, Python/SQLite schema v5 and all domain
logic, immutable histories, scope checks, pins, tokens and migration safeguards.
Workspace switches must retain DOM draft state; identity changes remain guarded.

Acceptance requires the complete synthetic library-to-handoff workflow, all earlier
browser regressions, cancelled/failed navigation with drafts, existing v5 reopening,
keyboard/focus/overflow checks at 1920×1080, 1366×768 and mobile, and representative
30–60-minute narration. Deliver launcher, Vietnamese guide, actual before/after
screenshots, test evidence, both repository gates and passing CI on one new PR.
Owner databases must never be accessed or migrated during development. No inference,
TTS/GPU, production automation, Voice Studio changes, new research, PFS-03, frozen
contract or locked M9 changes; DEC-009 remains in force. Final manual MVP owner
acceptance and independent PR review remain required. Do not merge Phase 6.

Local verification: all 50 workspace Python tests, prior Phase 1–5 browser flows,
Studio acceptance and four synthetic migration-browser modes passed. Both repository
quality gates passed with 1,495 tests counted, zero failures and nine declared
environment gates. Screenshots include actual before/after, desktop, mobile and
dark-theme captures. Committed-HEAD CI and independent review are recorded in the PR;
manual owner MVP acceptance is still pending.

PR #69 focused follow-up refreshes overview after saved handoffs and production
source summaries after saved source selections without reconstructing an episode.
Unavailable summary reads show an explicit stale state and can be retried through
the existing workspace navigation. Comparison views commit both saved reads,
lineage, exact export URLs and restore identity atomically; failures retain the
last committed pair and all cross-workspace drafts/previews. No new schema,
dependencies, design expansion or owner-library access. The next milestone is
manual owner acceptance, not another feature-development phase.

## Studio product Phase 7 — Batch Operations & Story Bootstrap (2026-12-07)

PR #69 merged normally as `f88f4af` from accepted HEAD `705a7b6`; reviewed tree
integrity and post-merge CI `47662345330` passed. The owner postponed manual MVP
acceptance due to exams and authorized Phase 7 development. Acceptance stays pending;
the Phase 6 pinned checkout and acceptance library must remain untouched.

Implement guided story initialization, resumable bounded chapter imports (327
synthetic chapters), editable batch episode scopes, explicitly mapped/provenanced
Script JSON/TXT imports and exact-version/context batch exports with checksums.
Reuse existing domain integrity and SQLite v5. No inference, production automation,
new research or locked M9 changes; DEC-009 is unchanged. One new PR, no auto-merge.
[Recorded specification and acceptance criteria](engineering/STUDIO_PHASE7_BATCH_BOOTSTRAP.md).

Local verification: 56 workspace Python tests passed, including the 327-chapter
resume/duplicate fixture and transactional failures. All retained Phase 1–6 and
new Phase 7 browser flows passed, including actual ZIP checksum checks, selected
unimported editor files, unsaved narration/metadata and preview-token preservation.
Four synthetic migration-browser modes passed. Both repository quality gates
passed with 1,501 tests and nine declared environment gates; no workspace test
was gated. Vietnamese instructions and synthetic application screenshots are
included. Committed-HEAD coverage/CI is recorded in the PR. Independent review
and manual owner acceptance remain pending; no automatic merge is authorized.

PR #70 independent review follow-up (F1–F4): script confirmations bind the saved
normalized episode scope and explicit sequential-editorial intent. Independent
candidates use separate identities. Complete source plans validate every selected
file/manifest and byte batch before first commit, bind collection provenance,
preserve canonical IDs and exact original-manifest bytes, and distinguish own
commits/lost replies from external changes. Reviewed cross-batch duplicate warnings
stay stable. Process-local previews are bounded and expire on restart; SQLite v5
revisions remain the only durable truth, with no schema migration. Episode previews
show missing/overlapping chapters and require explicit intentional-overlap consent.
Guide documents independent mappings, all-or-nothing exports and bounded limits.
Synthetic backend/browser regressions cover the specific findings, including a
327-chapter manifest with a bad final batch and zero source/script writes on
invalid overall plans or changed episode scopes. Owner databases, Phase 6
acceptance environment, research artifacts and DEC-009 remain untouched.

Follow-up verification: 15 focused batch tests and all 65 workspace tests passed.
Both repository gates passed with 1,510 tests and nine declared environment gates
(none in the workspace suite). Retained Phase 1–7 browser workflows, the F1–F4
acceptance flows and all four synthetic migration-browser modes passed. Updated
screenshots show reviewed manifest metadata and pre-confirmation range warnings.
Committed-HEAD coverage and exact-revision GitHub CI are recorded in PR #70;
independent re-review and owner acceptance remain pending.

## Studio product Phase 8 — Offline LLM Workbench (2026-12-07)

The owner accepted Phase 7 F1–F4 at `ace01b8` and explicitly authorized normal merge
and continued development. PR #70 merged as `2f4ef073678912287c6deeb35ba364519f3ebd4e`
with parents `f88f4af` and `ace01b8`; its tree exactly matches the reviewed head.
Pre-merge CI `47776328465` and post-merge CI `47787748231` passed. GitHub removed the
feature branch; the exact accepted reference was restored. Existing worktrees,
research history, owner libraries and pinned Phase 6 acceptance environment remain
untouched. Manual MVP owner acceptance remains pending, postponed for exams.

[Complete versioned Phase 8 specification](engineering/STUDIO_PHASE8_OFFLINE_WORKBENCH_V1.md)
records the authorized scope. A separate feature worktree adds Vietnamese AI Workbench:
immutable editorial template revisions, pinned source/glossary/input packages,
manual run metadata, independent Script candidates, reviewed Planner → Writer,
derived compression, side-by-side manual assessment and explicit stale-safe promotion
through the existing script writer. No provider execution or credentials. Workbench
review is not formal M1/M9 approval; no default research/pipeline behavior changes.

SQLite v6 adds immutable typed artifacts and optimistic-revision manual notes/states.
Migration is explicit and backed up under the existing transaction lock. Synthetic
v5 libraries verify original payload/history/pins/handoffs, interrupted DDL/commit
recovery and refusal by the accepted Phase 7 loader. No owner database was opened
or migrated. DEC-009, frozen contracts, locked M9 and Voice Studio remain unchanged.

[Vietnamese Workbench guide](guides/script-workspace/WORKBENCH.md) explains manual
external use, quarantine of invalid outputs, exact provenance, scope restrictions,
independent candidates and bounded limitations. Regression evidence and committed-
HEAD CI are recorded in the Phase 8 PR. Independent review is pending; no automatic
Phase 8 merge or owner-acceptance attestation is authorized.

Local verification includes all 73 workspace Python tests, seven focused Workbench
cases and synthetic v5 migration interruption/compatibility evidence. All retained
Phase 1–7 and new Phase 8 browser workflows passed, including independent candidates,
reviewed Planner → Writer, derived compression, invalid-output quarantine, exact input
packages, stale promotion, real page reopening, keyboard/mobile/long-script use and
preserved cross-workspace drafts/files/pins. Migration-browser modes 1–5 passed.
The repository gate passed 1,518 tests with nine declared environment gates and no
workspace skip/gate. The PR records the full coverage gate and committed-HEAD CI.

PR #71 review follow-up F1–F4 binds response confirmation to the committed run,
guards metadata/response transitions and clears incompatible previews only after
success. Clean refreshes synchronize complete editable values and revision; dirty
run/candidate forms preserve their original snapshot and reject stale writes.
Input provenance distinguishes Studio preparation, historical responses with unknown
inputs, and user-attested exact input artifacts. Unknown historical inputs never
reuse reconstructed context; original bytes/hashes and unknown metadata stay intact.
Comparison, export and promotion expose these distinctions. Writer JSON promotion
checks requested format and exact pinned-plan beat IDs/order; unverifiable TXT
alignment requires explicit manual review, without bypassing format mismatches.
Existing v1 artifacts are checked without rewriting; SQL schema remains v6.
Focused backend/browser evidence covers all four findings, retained Phase 1–8 flows
and five synthetic migration modes. No owner library, acceptance environment,
frozen contract, provider or production behavior changes. Re-review remains pending;
no Phase 9 work or automatic merge is authorized.

Follow-up verification: ten focused Workbench tests and all 76 workspace tests
passed. Retained Phase 1–8 browser workflows, focused F1–F4 acceptance and all five
migration modes passed. Both repository gates passed 1,521 tests, zero failures,
with nine declared environment gates (none in workspace). The PR records the
new committed revision, changed-line coverage and exact-head GitHub CI.
