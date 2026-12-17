# Target Architecture

**Status:** Section 0 establishes the active product and experimental MVP baseline ([DEC-050](DECISIONS.md#dec-050--close-cleanup-campaign-and-establish-experimental-mvp-architecture-and-product-roadmap)). Sections 1–7 remain the long-term `M0–M14` candidate target architecture — NOT AN IMPLEMENTATION COMMITMENT.

<a id="0-current-product--experimental-mvp-architecture-dec-050"></a>

## 0. Current Product & Experimental MVP Architecture (DEC-050)

### 0.1 Running Studio & Experimental MVP Baseline

`AI-storytelling` is a local-first web application (`tools/script_workspace/`, SQLite schema v8) focused strictly on transforming original story material into verifiable, editable, exportable narration scripts ([DEC-048](DECISIONS.md#dec-048--keep-storytelling-voice-and-video-applications-independent), [DEC-050](DECISIONS.md#dec-050--close-cleanup-campaign-and-establish-experimental-mvp-architecture-and-product-roadmap)).

The proposed experimental MVP baseline does **not** require completing the full `M0–M14` research program before real episode trials:

- **Foundation:** Current source selection (`source_revisions`, chapter cutoff) and appropriate provenance.
- **Optional Context & Memory:** Compact Evidence (`STUDIO_COMPACT_EVIDENCE/v1`) and Memory are attached only when needed rather than required by default (full audit provenance remains separate in `memory_evidence_binding`).
- **Generation & Offline Workbench:** Single-pass Direct Writer for 20–30 minute episodes is the proposed experimental MVP baseline, not a hard architectural limit. Offline LLM Workbench retains manual prompt export and manual script artifact import (`Script/v0`).
- **Distinct Quality Responsibilities:** Deterministic Quality Center checks (`tools/script_workspace/quality_rules_v1.py`), human semantic review, and manual editing are separate responsibilities. Passing schema validation or deterministic checks never constitutes factual quality `PASS`.
- **Manual Export:** `GET /export.txt`, `GET /export.json`, and immutable ZIP handoff packages (`STORYTELLING_HANDOFF/v1`).

```mermaid
flowchart TD
    SRC["1. Source Selection & Cutoff (SQLite v8 · Immutable Revisions)"]
    CTX["2. Optional Context / Memory (Compact Evidence by default when attached)"]
    WB["3. Offline LLM Workbench · Direct Writer 20-30 min Baseline (Single-Pass, Not Hard Limit)"]
    QC["4. Deterministic Quality Center (Spoken-Text / TTS-Risk Checks · Raw Draft Preserved)"]
    HR["5. Human Semantic Review & Manual Editing (Studio Manuscript Workspace)"]
    EXP["6. Manual Export (export.txt / export.json / STORYTELLING_HANDOFF v1 ZIP)"]
    EXT["Independent Downstream Apps (DEC-048): AI-Voice-Studio · Media Studio (Manual Exchange Only)"]

    SRC --> WB
    SRC -. "Optional attachment when needed" .-> CTX -.-> WB
    WB --> QC --> HR --> EXP --> EXT
```

### 0.2 Implemented Optional vs. Research-Explored Capabilities

| Category | Capabilities / Modules | Current Role |
|---|---|---|
| **Core Product (Studio)** | `tools/script_workspace/*`, frozen `canonical_story` / `story_ingestion` contracts, shared `story_pipeline` checks/lexicon/source helpers | Required local-first manuscript, provenance, deterministic inspection, and export backbone. |
| **Implemented Optional Capabilities** | CLI `story_pipeline` (Planner / Critic / Revision), Studio Intelligence lexical retrieval & compact/full context attachment, P1 optional Vietnamese YouTube preset | Available in the repository; optional and not mandatory default steps. |
| **Research-Explored / Deferred** | Targeted Narrative Editor, automated Patch Verifier, segmented long-form workflows, `M4` extraction research, `M10–M14` gated capabilities (`DEC-009`) | Retained as research evidence and future options; not promoted to default runtime. |

### 0.3 Application Responsibility Boundaries (DEC-048 / DEC-050)

| Application | Owned Responsibilities & Persistence | Boundary & Interoperability |
|---|---|---|
| **`AI-storytelling`** | Original material → grounded, verifiable, editable narration scripts; own SQLite schema v8 library. | Manual export only (`export.txt`, `export.json`, `STORYTELLING_HANDOFF/v1`). No TTS, video rendering, or orchestration. |
| **`AI-Voice-Studio`** | Voice assignment, speech segmentation, TTS audio synthesis; independent project state and storage. | No shared database and no native importer; receives exported script/pronunciation files manually. |
| **`Media Studio`** | Visual assembly and final video rendering; independent assets and workspace. | Consumes audio from Voice Studio and manual script exports if needed; independent from `AI-storytelling`. |

---

## 1. Overall Architecture (Long-Term `M0–M14` Target Map)

This section and Sections 2–7 preserve the long-term `M0–M14` candidate target capability map and dependency gates as historical reference. It does not freeze specific technologies, require every shown component for the current MVP, or override `DEC-050`, accepted roadmap, or architectural principles.

The story intelligence pipeline targets the following capability flow (Note: this is a target capability flow, not a currently implemented pipeline):

```mermaid
flowchart TD
    Source[Sources] --> Adapters[Source Adapters / Ingestion]
    Adapters --> Rep[Canonical Story Representation]
    Rep --> Extract[Story Understanding / Extraction]
    Extract --> Mem[(Persistent Story Memory)]
    Mem --> Ret[Retrieval]
    Ret --> ECP[Evidence Context Package]
    ECP --> Brief[Story Brief]
    Brief --> Plan[Narrative Plan]
    Plan --> Writer[Script Writer]
    Writer --> Valid[Validation / Critic]
    Valid --> HR[Human Review / Output]
```

### 1.1 Document Authority
When this target document conflicts with:
- `PRODUCT_VISION.md`
- `MVP_SCOPE.md`
- `ARCHITECTURAL_PRINCIPLES.md`
- `ROADMAP.md`
- accepted `DECISIONS.md`

the accepted foundation takes precedence until an explicit decision changes it.

## 2. Sequence Diagram (Script Generation)

```mermaid
sequenceDiagram
    participant User
    participant Orchestrator
    participant Retrieval Interface
    participant Story Memory
    participant LLM Provider
    participant Validation Layer
    
    User->>Orchestrator: Request new script generation
    Orchestrator->>Retrieval Interface: Query relevant story context
    Retrieval Interface->>Story Memory: Fetch entities/events
    Story Memory-->>Retrieval Interface: Return context
    Retrieval Interface-->>Orchestrator: Evidence Context Package
    
    Orchestrator->>LLM Provider: Generate Story Brief
    LLM Provider-->>Orchestrator: Story Brief
    Orchestrator->>User: Present Story Brief for optional review
    User-->>Orchestrator: Approve / edit / continue
    
    Orchestrator->>LLM Provider: Generate Narrative Plan
    LLM Provider-->>Orchestrator: Narrative Plan
    Orchestrator->>User: Present Narrative Plan for optional review
    User-->>Orchestrator: Approve / edit / continue
    
    Orchestrator->>LLM Provider: Write Script
    LLM Provider-->>Orchestrator: Script
    
    Orchestrator->>Validation Layer: Validate Script against Story Brief / Evidence Context
    Validation Layer-->>Orchestrator: Validation Report
    
    Orchestrator-->>User: Present Script & Report for Human Review
```

## 3. Provider Boundary and Independence

The architecture abstracts external providers to ensure that RAG and execution are independent of any specific vendor.

**Key Interfaces:**
- `LLM Provider`: Handles text generation and reasoning.
- `Embedding Provider`: Handles vectorization of story context.
- `Storage Adapter`: Manages persistence of raw and processed data.
- `Retrieval Interface`: Abstracts the retrieval mechanism.

Models (e.g., Gemini, OpenAI, Anthropic), databases (e.g., Neo4j, PostgreSQL), and providers are represented as replaceable choices rather than frozen dependencies.

### 3.1 Domain Model vs. Storage
The domain model must not be defined by storage technology. The correct direction of dependence is:
`Canonical Story Model → Storage Adapter → Vector / relational / graph implementations`

## 4. Evidence Context Package (Example)

The architecture distinguishes between raw ingestion and semantic intelligence:
`Source Evidence ≠ Extracted Story Intelligence ≠ Request-Scoped Evidence Context Package`

The Evidence Context Package is a disposable, request-scoped retrieval result assembled for downstream generation. It is distinct from the Persistent Story Memory, which is the long-lived historical story intelligence.

Architectural Principle 4 requires traceability. The context package must demonstrate provenance and epistemic status to prevent flattening differing levels of truth into generic facts.

```yaml
context_package:
  scope:
    story: "Source-Neutral Example"
    chapter_range: "1-3"
    spoiler_boundary: "Chapter 3 ending"

  focus_entities:
    - entity_id: "CHAR_01"
      name: "Protagonist"
      claims:
        - statement: "Is top of their class academically."
          epistemic_status: "EXPLICIT"
          evidence_refs: ["CH1_P4"]
        - statement: "Appears to be hiding a secret regarding the incident."
          epistemic_status: "SUPPORTED_INFERENCE"
          evidence_refs: ["CH2_P12"]

  relevant_events:
    - event_id: "EVT_05"
      statement: "An encounter in the rain."
      epistemic_status: "REPORTED"
      evidence_refs: ["CH3_P1-5"]

  unknowns:
    - "The exact motivation behind the antagonist's intervention in EVT_05 is currently unknown in this scope."

  constraints:
    - "Do not imply romantic feelings at this stage, as they are not supported by the current chapter scope."
```

## 5. Contracts Between Architectural Layers

1. **Source Adapter / Ingestion ↔ Canonical Story Representation**: The ingestion layer preserves source evidence/provenance and converts source-specific material into the shared source-independent representation required by downstream Story Intelligence.
2. **Canonical Story Representation ↔ Story Understanding / Extraction**: Extraction derives grounded entities, events, relationships, information, state changes, and other narrative facts while preserving references to source evidence.
3. **Story Understanding / Extraction ↔ Persistent Story Memory**: Only grounded story understanding that conforms to the Canonical Story Model and required provenance/validation contracts should be persisted as Story Memory.
4. **Persistent Story Memory ↔ Retrieval Interface**: Memory exposes retrievable story evidence and structured context through storage-independent interfaces.
5. **Retrieval Interface ↔ Story Brief**: Must supply a valid Evidence Context Package.
6. **Story Brief ↔ Narrative Plan**: The Story Brief serves as a declared, reviewable factual boundary for downstream narrative stages. It should preserve evidence, uncertainty, and spoiler scope, but remains subject to extraction error and validation. It defines what is currently supported, unknown, uncertain, and in scope. The Narrative Plan decides how supported material should be presented (ordering, pacing, emphasis, hook, callbacks). The Plan may NOT independently create canonical story truth.
7. **Narrative Plan ↔ Script Writer**: The Writer realizes the Narrative Plan while remaining bounded by the Story Brief and Evidence Context. It may use stylistic freedom where that freedom does not introduce unsupported story truth.
8. **Script Writer ↔ Validation / Critic**: Generated Script is evaluated against the declared Story Brief/evidence boundary and applicable Narrative Plan/output contracts. Validation attempts to detect violations but does not guarantee correctness.

### 5.1 Validation Input Contract
Validation inputs are task-dependent, but factual validation must have access to the declared factual boundary and/or corresponding evidence. The Validation / Critic layer cannot validate a Script in isolation. It receives at minimum:
- Generated Script
- declared factual boundary (Story Brief)

And, where needed:
- Evidence Context Package / provenance references
- Narrative Plan / output contract

## 6. Implementation Stages & MVP

### 6.1 Current Research / M1
Evidence gathering around script quality and narrative contracts. M1 research spikes may prototype later-stage capabilities (such as Story Brief or Critic) before their formal milestones. These experiments provide evidence for future architecture but do not count as implementation or milestone completion.

### 6.2 MVP Capability Path
Capabilities needed to reach verified script quality through M9.
- Controlled ingestion
- Canonical representation
- Grounded story understanding / extraction
- Persistent Story Memory
- Retrieval
- Story Brief
- Narrative Plan
- Script
- Validation

**Human Review**: Human inspection is a cross-cutting product principle, not a replacement for a specific milestone. The architecture supports optional review points for key intermediate artifacts.
**Validation / Critic**: Validation attempts to detect factual, temporal, contract, and presentation violations. It is a validation layer, not an infallible guarantee of correctness; unresolved uncertainty or failures may still require human review.

### 6.3 Script Quality Gate
M9 must establish verified script quality and factual reliability before advanced retrieval expansion, additional source formats, or downstream production automation are treated as progression-ready.

### 6.4 Post-Quality-Gate Expansion (M10–M14)
Advanced capabilities like GraphRAG, temporal retrieval, or production automation are future roadmap trajectories, not mandatory MVP infrastructure.

## 7. Roadmap Mapping

The following table maps the target capabilities directly to the accepted roadmap. Concepts such as the Evidence Context Package or LLM Providers are architectural concepts supporting these milestones, not replacements for them.

| Milestone | Accepted Capability                 | Architecture Relationship                           |
| --------- | ----------------------------------- | --------------------------------------------------- |
| M1        | Script Quality & Narrative Contract | Empirically define output/validation contracts      |
| M2        | Canonical Story Model               | Define source-independent story representation      |
| M3        | Light Novel Ingestion               | Initial source adapter                              |
| M4        | Story Extraction                    | Build grounded story understanding                  |
| M5        | Persistent Story Memory             | Persist story intelligence across progression       |
| M6        | Retrieval Baseline                  | Retrieve relevant evidence/context                  |
| M7        | Story Brief                         | Build reviewable factual boundary                   |
| M8        | Narrative Planning                  | Decide presentation strategy                        |
| M9        | Script Generation & Validation      | Produce and validate major output                   |
| M10       | Advanced Narrative Retrieval        | Improve complex contextual retrieval                |
| M11       | Temporal / Graph Story Memory       | Add structural/temporal reasoning based on evidence |
| M12       | Manga Ingestion                     | Add source adapter for manga                        |
| M13       | Visual Production                   | Convert scripts to visual production planning       |
| M14       | Voice & Video Automation            | Automate downstream production                      |

*(Status Legend: **M1** is experimentally explored. **M2-M9** are candidate capabilities not yet implemented. **M10-M14** are future/evidence-gated.)*
