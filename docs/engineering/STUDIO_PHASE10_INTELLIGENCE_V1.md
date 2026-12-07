# Phase 9 Closeout and Phase 10 — Story Intelligence Center

## 0. Phase 9 integration

Independent technical re-review of PR #72 is complete. F1 and F2 are accepted.

Accepted HEAD:
`6655104808c0f04b134e55cffd0c069949bd48af`

Required successful CI: 47898423370.

After explicit owner merge authorization, merge using a normal merge commit only if the reviewed HEAD, base and required CI remain valid.

Verify merge parents, reviewed-tree equality, post-merge CI and exact feature branch preservation.

Create a separate Phase 10 feature worktree from verified integrated main.

Manual owner acceptance remains pending.

## 1. Objective and architectural boundaries

Implement an offline Story Intelligence Center that makes existing story memory, evidence and retrieval capabilities accessible from Studio.

AI-storytelling remains responsible only for original material → high-quality narration scripts, per DEC-048.

Do not build a new competing RAG engine, canonical story model, extraction pipeline or graph database.

Inspect and reuse compatible capabilities from:

- `tools/story_memory/memory_v0.py`
- `tools/story_memory/glossary_v0.py`
- `tools/story_retrieval/brief_retrieval_v1.py`
- `tools/story_retrieval/adaptive_evidence_v1.py`
- Existing source adapters and canonical evidence contracts
- Character Workspace, LLM Workbench and Script Quality Center

Respect the actual research status:

- M4 extractor/model is not selected.
- M5 memory remains a prototype.
- M6 has an accepted brief-retrieval baseline, not a production-qualified complete understanding system.
- M9 remains paused and formally unevaluated.

Product integration must not be presented as completion of these research milestones.

## 2. Story Memory Library

Provide a chapter-scoped memory library inside Studio.

Allow importing existing compatible Story Brief and story_memory/v0 artifacts through explicit preview and confirmation.

Preserve:

- Original artifact bytes and SHA-256.
- Story and chapter identity.
- Exact source revision binding where verified.
- Brief fingerprint and producer metadata.
- Existing evidence references and epistemic labels.
- Independent imported revisions.

Validate source identity and source-version semantics against the actual existing contracts. Do not assume different hash types are interchangeable.

Resolve evidence against exact immutable source revisions.

If the original source or identity cannot be established, preserve the artifact with an explicit unverified status and exclude it from normal evidence delivery.

Never silently remap positional references after regenerating a brief.

Do not read private research artifacts or owner libraries during implementation.

## 3. Event Timeline

Expose events already present in eligible imported briefs.

Display:

- Stable artifact-bound event identity.
- Chapter and original ordering.
- Event description.
- Relevant characters.
- Epistemic status.
- Exact evidence references.
- Manual review state.

Allow filtering by chapter, character and review status.

Provide navigation to original source passages.

Distinguish chapter narration order from actual chronological order, especially for flashbacks. Do not infer dates or causal relations merely from chapter order.

## 4. Character and relationship history

Reuse existing Story Memory derived views and Character Workspace identities.

Display eligible character facts and relationship states through the selected chapter cutoff.

Preserve historical states instead of replacing them with the latest known relationship.

Do not automatically merge characters using ambiguous aliases.

Never silently overwrite owner-confirmed names, pronouns or character facts.

Show unresolved identities and conflicting observations separately.

## 5. Fact and callback inspection

Expose imported character facts, events and relationship observations using existing artifact contracts.

Distinguish:

- Source locator resolved.
- Model-proposed interpretation.
- Owner-reviewed observation.
- Contradictory or unresolved information.

A resolved source locator does not establish semantic truth.

Support explicit owner annotations for important callbacks, unresolved plot threads and possible foreshadowing.

Do not automatically invent foreshadowing or promote speculation into established facts.

## 6. Retrieval Inspector

Reuse the existing lexical retrieval baseline over eligible Story Brief items, with original evidence expansion.

Use only explicitly selected and validated source revisions and memory snapshots.

Allow configuring:

- Query.
- Chapter cutoff.
- Retrieval strategy.
- Top-k.
- Evidence/context budget.
- Eligible memory artifacts.

Display:

- Retrieved item IDs and source passages.
- Available rank/score metadata.
- Retrieval strategy and configuration.
- Actual selected evidence.
- Omitted or unresolved evidence.
- Advisory completeness or insufficiency signals where supported.

Do not fabricate ranking explanations or confidence values.

Explicitly label lexical cross-language limitations.

No embedding-model downloads, GPU execution, external services or live LLM calls.

Do not alter the accepted retrieval baseline or enable experimental routes as defaults.

## 7. Strict temporal isolation

Apply the chapter cutoff before rendering, indexing, ranking or expanding memory and evidence.

Exclude later chapters from:

- Search corpus and term statistics.
- Character/relationship views.
- Event timelines.
- Callback suggestions.
- Context previews.
- Export packages.
- Dependent Workbench tasks.

Respect the selected edition, stream, story and exact source revisions.

Unknown or conflicting scope must fail closed for evidence delivery.

Test with adversarial future-only terms, aliases, relations and events.

## 8. Context Debugger and Workbench interoperability

Allow inspecting and exporting the exact eligible memory/evidence selected for an editorial task.

Reuse Workbench's immutable run snapshots and complete package-size validation.

Clearly separate:

- Current episode source.
- Historical recap.
- Retrieved historical evidence.
- Owner notes.
- Advisory retrieval observations.

Allow explicitly attaching a reviewed evidence package to a new optional offline editorial task if this can be implemented without changing existing default prompts or frozen research paths.

Do not modify previously prepared runs.

Do not silently replace the current source with a lossy brief.

If a compatible attachment requires changes to protected contracts or prohibited research implementation, stop at an independently usable context preview/export and document the limitation.

## 9. Persistence and UX

Integrate a Vietnamese "Trí nhớ truyện" workspace into the existing Studio.

Prioritize practical timeline, character history, evidence navigation, retrieval inspection and context preview.

Use bounded pagination and filtering for hundreds of chapters.

Reuse SQLite and the current framework-free architecture.

If a new schema is necessary, justify it and implement explicit opt-in migration, consistent backups and transactional recovery.

Preserve all existing editor, Workbench, Quality Center, production-pin and handoff safeguards.

## 10. Acceptance

Use synthetic fixtures exclusively.

Demonstrate:

1. Import compatible chapter memory artifacts with exact source binding.
2. Reject wrong-story, wrong-revision and invalid evidence mappings.
3. Preserve independent brief revisions and original bytes.
4. Handle missing source artifacts without inventing verification.
5. View character and relationship histories at multiple cutoffs.
6. Search a synthetic 327-chapter collection with strict temporal isolation.
7. Expand retrieved items into exact original passages.
8. Detect unresolved references and ambiguous identities.
9. Preserve explicit epistemic and manual-review distinctions.
10. Export a reproducible checksummed evidence package.
11. Preserve historical snapshots after source or memory revisions change.
12. Reject stale confirmations and oversized exports before writes.
13. Preserve unsaved drafts and unrelated application state.
14. Pass all Phase 1–9 regressions, applicable migrations, browser acceptance and both repository quality gates.

Verify GitHub CI on the exact committed PR HEAD.

## 11. Constraints

No live LLM calls, paid APIs, TTS, GPU dispatch or model downloads.

No M4 extractor selection, formal holdout execution, new research experiments, PFS-03 implementation or changes to locked M9.

Preserve DEC-009, DEC-048, frozen research contracts and existing benchmark artifacts.

No Voice Studio, video production or orchestration development.

Never open or migrate owner databases. Preserve the Phase 6 acceptance environment, existing worktrees and local changes.

## 12. Deliverables

One new PR containing:

- Working Story Intelligence Center.
- Exact documentation of reused versus newly implemented capabilities.
- Versioned data and cutoff contracts.
- Vietnamese user guide.
- Synthetic application screenshots.
- Temporal-isolation and evidence-binding regression results.
- Successful GitHub CI.
- Updated product roadmap.
- Explicit limitations and remaining research dependencies.

Do not merge Phase 10 automatically.

---

## Implementation and verification record · 2026-12-08

Phase 9 was merged normally at `ca1a29c6473ea406dd65f92234690db2a66dca40`.
Its parents are the authorized base `299083f2d93d80037dd97be4a90987fcf0b563f6`
and accepted head `6655104808c0f04b134e55cffd0c069949bd48af`; reviewed and merged
trees both equal `75a3ba05056d4fd1a3b9f7f7a8cdc2c2fd2a67ce`. Required run
`47898423370` and post-merge run `47914129205` succeeded. The exact
`feat/script-quality-center-phase9` reference was restored after GitHub removed it.
Phase 10 uses a separate `feat/story-intelligence-phase10` worktree from that merge.

The working product is documented in the [integration contract](STUDIO_INTELLIGENCE_CONTRACT_V1.md)
and [Vietnamese guide with five synthetic screenshots](../guides/script-workspace/INTELLIGENCE_CENTER.md).
Schema v8 adds only three append-only product tables. No owner library was opened
or migrated. The M6 research commit/local note and both Phase 6 checkout references
were checked unchanged; no frozen/research implementation or benchmark was edited.

Observed locally with Python 3.14.2, Node 24 and installed headless Edge:

- `python -m unittest discover -s tests/script_workspace -p 'test_intelligence*.py'`:
  **9 passed**, including 327 synthetic chapters, byte/binding validation,
  pre-index cutoff isolation, original payload replay, immutable ZIP hashes,
  optimistic annotations and v7 interrupted migration/backup/older-loader refusal.
- `node tests/script_workspace/browser_smoke.mjs`: **passed** all retained Phase
  1–10 flows. The focused Intelligence workflow additionally verifies invalid-file
  replacement cannot retain an earlier apply preview. Chapter filters, alias
  non-merging/manual mapping, stale annotation rejection, source reading, actual
  ZIP download/member hashes, optional offline task and unsaved drafts are covered.
- `WORKSPACE_MIGRATION=1..7`, one browser invocation per mode: **all seven passed**.
- `python -m tools.ci.check`: **PASS**, all 14 suites, including 96 workspace tests.
- `python -m tools.ci.check --coverage --base origin/main`: **PASS**. Pre-commit
  guard sees no committed Python changes; the same collected data checked against
  the staged Python diff covers **99.2% of 379 changed executable lines**. The
  committed-HEAD gate and GitHub run are recorded in the PR verification section.

Both gates retain **nine declared environment gates**: six unavailable local ML
stacks, two private experiment/validation fixtures and one private chapter-corpus
case. No model was installed, private corpus supplied or gate weakened. The initial
sandboxed Windows launcher regression could not clean up its child process;
running the required gates with normal user permissions passed that regression,
and only the verified synthetic leftover process tree was stopped.

Independent review and manual owner UX acceptance remain pending. This record
does not claim M4/M5/M6/M9 research completion or authorize an owner migration.
