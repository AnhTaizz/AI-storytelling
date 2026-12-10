# Phase 11B-UX reference review and existing UI audit

Inspected 2026-12-10. Sources are official documentation and their published actual
interface screenshots, not a signed-in trial of these products. The browser host
was unavailable; Windows helper timed out after its documented retry/reset. The
local Studio walkthrough uses the repository's isolated Edge CDP test approach.
No reference-product account, generation, subscription or payment was used.

## Reference patterns and application

| Official interface | Observed pattern | Apply to Studio |
| --- | --- | --- |
| [Novelcrafter Write](https://www.novelcrafter.com/help/docs/write/the-write-interface), including its linked manuscript screenshot and Focus Mode | Manuscript dominates; view selection, statistics and scene actions are nearby; focus hides secondary actions | Manuscript first; compact episode controls; source/context panel; retained section editing |
| [Novelcrafter Plan](https://www.novelcrafter.com/help/docs/plan/the-plan-interface) | Separate organization views with search and import | Keep episode planning in the library, not in the manuscript toolbar |
| [Novelcrafter Codex](https://www.novelcrafter.com/help/docs/codex/the-codex) | Story information in a collapsible sidebar | Group existing characters and imported facts/events/relationships in the story world |
| [Novelcrafter Review / app layout](https://www.novelcrafter.com/help/docs/app/app-layout) and [Review features](https://www.novelcrafter.com/features#review) | Review has its own mode; statistics/appearance views are separate from prose | Keep exact-input metrics and human semantic review distinct; statistics do not establish factual fidelity |
| [Sudowrite interface](https://docs.sudowrite.com/getting-started/dQph1snuwbfMWG9wRjsNug/interface/ubBg2ZEoAwasV98E3ZBwjn), linked editor/card screenshots | Three areas: organization, text, results/history; result cards expand/collapse | Three-step external-AI workflow; readable candidate cards and optional provenance |
| [NovelAI Context Viewer](https://docs.novelai.net/en/text/editor/advancedsettings/) and its linked context bar/text/stages screenshots | Composition, content, inclusion and exclusion can be inspected separately | Show actual components, selected/omitted evidence, query/engine, measured sizes and original-source reading |

These are interaction references, not templates to clone. Studio retains offline
manual provider use, immutable editorial history, source grounding and cutoff-first
retrieval. It does not add freeform novel generation, automatic lore activation,
continuation tools, provider calls or a confidence/quality percentage.

## Complete existing frontend audit

| Module | Observed friction | Presentation change / integrity boundary |
| --- | --- | --- |
| Studio/editor | Starts at metrics; long identifiers and section keys; boxed text | Default manuscript, compact navigation, content typography and focus; same section values/save target |
| Story management | Metadata/setup compete with reading | Library actions and existing bootstrap remain together; fixed identity stays in advanced detail |
| Source workspace | Must reselect a saved source just to read it; hash labels | Read the saved exact revision on first safe entry; labeled source copies; original bytes unchanged |
| Characters | Large detail form and tool list | Story-world grouping; retained filters, confirmation/provenance and scope controls |
| Batch operations | Large preview report printed as JSON | Structured readable summary plus exact advanced report; global validation/bounded batches unchanged |
| Workbench | All steps/forms appear at once; raw snapshots; UUID-only distinctions | Prepare/response/compare steps; readable labels, duplicate receipt labels, on-demand original structure; all old guards retained |
| Quality | Configuration and raw evidence precede useful reading | Advanced thresholds; structured previews and exact-report inspector; manual/M1/M9 distinction remains |
| Story Intelligence | Raw search configuration and technical status dominate | World subnavigation; query/actual engine and evidence readable; rank/score/configuration advanced; baseline unchanged |
| Production/export | Manual stages and export semantics mixed with internal state | User-goal destination “Xuất bản thảo”; exact draft vs pinned production exports and handoff history retained |
| Settings | Paths/schema occupy normal app copy | Explicit advanced inspection; launcher/database compatibility unchanged |

## Measurement and typography protocol

Baseline is main plus the unchanged pending PR #75 (`9c552bf`); UX work does not merge
or delete that PR/branch. Two new libraries start as byte-identical copies of the
previous task's isolated chapter 1–4 library. They are not owner databases. Each
UI path records clicks/field choices, repeated source selections, navigation,
automation milliseconds and screenshots. The timer includes browser/one capture
overhead; it measures the scripted path, not human discovery, reading or editorial
decision time. Importing an old script uses historical-unknown input provenance;
it is never attached as the response to a newly prepared task.

Baseline Workbench after import/compare exposes 82 controls and five visible raw
JSON blocks, counting only controls outside closed disclosures. The redesigned
comparison step exposes 41 controls and no visible raw JSON blocks. The matched tasks are locating source, preparing an offline task,
importing/comparing an existing response, and inspecting evidence/exporting the pin.
Final measurements, before/after images and failures/recovery are recorded in the
PR, [acceptance receipt](UX_ACCEPTANCE_20261210.md) and private evidence directory;
do not infer unmeasured productivity improvements.

The reported displaced-accent issue was investigated using actual computed fonts
and NFC/NFD glyph metrics/screenshots. The initial Georgia sample has equal composed
and decomposed widths/ascent/descent on this machine, so that fixture does not
reproduce universal displacement. The redesign unifies local fonts, removes custom
tracking, increases mark headroom and tests raw NFD preservation. Original payloads
are not normalized. Exact owner font/IME and personal visual acceptance remain pending.

## Bounded limitations

Existing backend catalog limits remain; Story Intelligence paginates and additional
readable evidence uses explicit pages. There is no new global database/search model.
Historical input provenance can remain unknown. No original Web A/B/Compression
responses were recovered in the preceding discovery, and this task does not invent
them. The next MCP work is specification only, in a separate reviewed PR.
