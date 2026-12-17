# Roadmap

Status: ACTIVE — milestone structure accepted in TASK 000E; execution semantics amended in TASK 001A.

<a id="current-product-roadmap--owner-revision-2026-12-07"></a>
<a id="current-product-roadmap--owner-revision-2026-12-17"></a>

## Current product roadmap · owner revision 2026-12-17

[DEC-050](DECISIONS.md#dec-050--close-cleanup-campaign-and-establish-experimental-mvp-architecture-and-product-roadmap)
and [DEC-048](DECISIONS.md#dec-048--keep-storytelling-voice-and-video-applications-independent)
keep `AI-storytelling` focused on original story material → verifiable, editable,
exportable narration scripts, independent from `AI-Voice-Studio` and `Media Studio`
(manual file exchange and `STORYTELLING_HANDOFF/v1` only; no shared database, native
integration, TTS, video rendering, or cross-application orchestration).

Product validation follows an iterative, episode-by-episode progression without
requiring completion of all research modules (`M4`, `M5`, `M10–M14`) before MVP trials:

- **R0 — Studio & P0 Owner Acceptance (current):** Complete personal owner review of P0
  materials and Studio UX/P1 workflows on isolated libraries. *(Pending; not PASS.)*
- **R1 / R2 / R3 — 20–30 Minute Production, Reading/Listening Verification & Iterative
  Improvement:** Run the experimental MVP baseline (local-first Studio, single-pass
  Direct Writer 20–30 minute baseline, deterministic Quality Center, manual editing,
  manual export) on real episodes one at a time, evaluate reading and actual listening
  quality through independent Voice Studio manual exchange, and refine prompts,
  deterministic checks, or UX based on observed issues before repeating.
- **R4 — Controlled 60-Minute Workload Trials:** After 20–30 minute workflows stabilize,
  test 60-minute workloads with controlled length, continuity, and style verification.
- **R5 — Evidence-Gated Feature Expansion:** Promote optional or research capabilities
  (Planner–Writer, Targeted Editor, Memory/Retrieval enhancements, `MCP_BRIDGE_SPEC_V1`,
  or formal research gate runs) only when concrete product need and empirical evidence
  justify them under separate owner approval.

This roadmap does **not** authorize live inference, paid API calls, TTS, production
automation, or bypassing any research gate. `DEC-009`, `DEC-048`, `DEC-049`, frozen
`M1–M3` contracts, and locked `M9` (`NOT_EVALUATED`) remain unchanged.

### Integrated Studio foundation (2026-12-08 to 2026-12-16)

- Phases 1–8: local Script/Story/Character/Source libraries, explicit handoff exports,
  unified Studio, batch operations and offline LLM Workbench. Technical integration
  is complete; manual owner MVP acceptance remains pending.
- Phase 9 (integrated): Script Quality Center for exact saved versions/candidates,
  deterministic checks, explicit manual review, offline advisory critique and
  immutable report history. No automatic rewriting or quality-score invention.
- Phase 10 (integrated): [Story Intelligence Center](engineering/STUDIO_PHASE10_INTELLIGENCE_V1.md),
  offline import of pinned Brief/memory artifacts, chapter-scoped timeline and
  relationship observations, explicit identity mapping, existing lexical retrieval,
  immutable evidence packages and optional new offline task attachment. No new RAG
  engine, canonical model or default narrative behavior. M4/M5/M6/M9 research status
  and DEC-009 remain unchanged; owner UX acceptance remains pending.
- Phase 11A (technically integrated): [technical release candidate readiness](engineering/STUDIO_PHASE11A_RELEASE_READINESS_V1.md),
  bounded confirmed fixes, synthetic recovery/long-form UI verification, measured
  context/performance audit and pinned local RC. No new major feature phase.
- Phase 11B-UX (owner addendum 2026-12-10, integrated in #76): coherent manuscript-first UI,
  [mandatory UX standard](product/UX_DESIGN_STANDARD.md), progressive disclosure,
  exact source/context inspection and measured before/after browser workflows.
  Retains domain safeguards and schema v8. See [current status](PROJECT_STATE.md#current-milestone) for subsequent merges.
  [MCP preparation](product/MCP_BRIDGE_SPEC_V1.md) is specification only; bridge
  implementation/connection requires a separate reviewed PR and authorization.
- Phase 11B-A (owner addendum 2026-12-09): [delegated discovery](engineering/STUDIO_PHASE11BA_DISCOVERY_V1.md)
  using existing chapters 1–4 and recoverable artifacts, real Studio UI workflows,
  advisory source-aligned editorial assessment and measured context inventory. Budget $0;
  only demonstrated defects/high-impact UX receive bounded fixes. This is not a formal
  experiment, architecture selection or personal owner acceptance.
- Phase 11B/11C (pending): personal owner UX acceptance, then separately authorized
  actual storytelling quality/research evaluation. Synthetic product tests establish
  neither. [Deferred test questions](engineering/STUDIO_RC11A_AUDIT.md#deferred11c-roadmap--no-execution-here).
- Deferred: native Voice Studio integration, audio/video processing and video
  production planning. Existing `STORYTELLING_HANDOFF/v1` exports remain available.
- Outside scope: a future AI Content Studio orchestration layer. No implementation
  or integration is authorized by the present task.

The research milestone structure below is retained as history and dependency gates,
not a commitment to implement voice/video inside this application. DEC-009 and the
formal M1/M9 acceptance criteria remain unchanged; product reports do not pass them.

Each milestone is intentionally high-level. Detailed execution tasks are created just in time when reaching the relevant milestone, avoiding speculative task explosion.

## Execution Semantics

Milestones define capability gates and project progression, not strict implementation isolation.

The project may run small vertical prototypes or research spikes that touch capabilities from later milestones in order to obtain early empirical feedback.

Such experimental work does not count as milestone completion.

Execution should prefer short evidence-driven loops:

Prototype → Output → Evaluate → Identify Failure Mode → Refine.

Detailed tasks continue to be created just in time.

## M0 — Product Foundation

- Purpose: Establish product vision, MVP boundary, architectural principles, and initial decisions.
- Expected capability: A shared conceptual and documented foundation for Story Intelligence work.
- Dependency: None.

## M1 — Script Quality & Narrative Contract

- Purpose: Define what a high-quality, grounded script must satisfy.
- Expected capability: An explicit narrative and quality contract establishing standards for the first major output.
- Dependency: M0.

## M2 — Canonical Story Model

- Purpose: Establish a source-independent domain model for story understanding.
- Expected capability: A common conceptual basis for downstream Story Intelligence, independent of source formats and storage technologies.
- Dependency: M1.

## M3 — Light Novel Ingestion

- Purpose: Support the initial source format.
- Expected capability: Controlled Light Novel text is ingested with preserved source passages and evidence references.
- Dependency: M2.

## M4 — Story Extraction

- Purpose: Transform ingested text into grounded story understanding.
- Expected capability: Key events, entities, relationships, information, and state changes are extracted and validated against source evidence.
- Dependency: M3.

## M5 — Persistent Story Memory

- Purpose: Retain story understanding across chapters and volumes using a baseline persistence architecture.
- Expected capability: Historical story context persists reliably across narrative progression without requiring an initial full-scale graph implementation.
- Dependency: M4.

## M6 — Retrieval Baseline

- Purpose: Provide relevant story context to downstream planning and generation stages.
- Expected capability: Context and evidence can be retrieved accurately for a requested story scope or inquiry.
- Dependency: M5.

## M7 — Story Brief

- Purpose: Produce a structured intermediate summary of the story and requested coverage.
- Expected capability: A factual, evidence-grounded Story Brief is generated and available for review before storytelling planning.
- Dependency: M6.

## M8 — Narrative Planning

- Purpose: Translate story understanding into deliberate storytelling and presentation choices.
- Expected capability: A Narrative Plan guides structure, tone, pacing, emphasis, commentary, hooks, and callbacks separate from factual extraction.
- Dependency: M7.

## M9 — Script Generation & Validation

- Purpose: Generate and verify the first major product output.
- Expected capability: A grounded YouTube script is generated following the Narrative Plan and validated for factual truth, temporal consistency, and evidence adherence.
- Dependency: M8.

---

## Script Quality Gate

M9 must establish verified script quality and factual reliability before production automation or format expansion begins. Downstream milestones build upon this verified storytelling foundation.

---

## M10 — Advanced Narrative Retrieval

- Purpose: Enhance retrieval precision for complex narrative dependencies.
- Expected capability: Targeted, context-aware retrieval supporting subtle narrative planning, reveals, and callbacks.
- Dependency: Script Quality Gate (M9).

## M11 — Temporal / Graph Story Memory

- Purpose: Extend persistent story memory with rich temporal and structural graph reasoning.
- Expected capability: Deeper structural traversal over evolving entity states, complex causality, foreshadowing, and information asymmetry, introduced based on observed retrieval needs.
- Dependency: M10.

## M12 — Manga Ingestion

- Purpose: Expand source ingestion beyond the initial Light Novel format.
- Expected capability: Manga visual and textual content is converted via dedicated adapters into the shared Canonical Story Representation.
- Dependency: M11.

## M13 — Visual Production

- Purpose: Bridge validated storytelling scripts to visual production workflows.
- Expected capability: Scene breakdowns, visual pacing cues, and asset planning aligned with script structure.
- Dependency: M12.

## M14 — Voice & Video Automation

- Purpose: Automate downstream voice and video generation workflows.
- Expected capability: Validated storytelling outputs drive automated voice synthesis and video editing pipelines.
- Dependency: M13.
