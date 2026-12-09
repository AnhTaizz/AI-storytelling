# Phase 10 Closeout and Phase 11A — Release Candidate Readiness

## 0. Explicit owner merge authorization

I explicitly authorize merging AI-storytelling PR #73 using a normal merge commit, subject to the following verified conditions.

Accepted HEAD:
`879285f0e249a5a37eb54ba0bf9d2a4d9d2a5a04`

Expected base:
`ca1a29c6473ea406dd65f92234690db2a66dca40`

Required passing CI:
48029522350

Independent technical re-review is complete. F1 and F2 are accepted.

Verify exact HEAD, base and required CI before merging. Verify merge parents, reviewed-tree equality and post-merge CI. Restore the exact feature branch reference if automatically deleted.

Preserve all existing worktrees, owner databases, local changes, research artifacts and the Phase 6 acceptance environment.

## 1. Phase 11 scope

Phase 10 is the final major product-feature phase in this development cycle.

Divide Phase 11 into:

- 11A: Technical release candidate readiness.
- 11B: Manual owner UX acceptance.
- 11C: Actual storytelling quality and research evaluation.

Implement only Phase 11A.

The owner has deferred manual acceptance. Do not mark 11B or 11C complete.

AI-storytelling remains an independent storytelling application under DEC-048. No Voice Studio, video processing or end-to-end orchestration.

## 2. Independent product audit

Review the integrated Phase 1–10 application as a new maintainer.

Inspect actual source code, architecture, dependency manifests, startup scripts, database migrations, user guides, existing tests and protected research boundaries.

Identify actionable defects in:

- Data integrity.
- Startup and shutdown.
- Migration, backup and recovery.
- Cross-workspace navigation.
- Unsaved changes.
- Error handling.
- Large-story usability.
- Accessibility.
- Documentation accuracy.
- Local-server security.

Prioritize reproducible defects by severity.

Fix confirmed release blockers and high-impact usability defects only.

Do not redesign the application, introduce new frameworks or expand the architecture.

## 3. Installation and startup

Verify the existing launcher and installation workflow on Windows.

Provide a simple Vietnamese quick-start guide covering:

- First installation.
- Starting and stopping Studio.
- Creating a new library.
- Opening an existing compatible library.
- Explicit schema-v8 migration.
- Database location.
- Backup and recovery.
- Updating the application.
- Troubleshooting common failures.

Never silently create an empty replacement library when a database path is incorrect.

Never silently migrate an owner database.

Keep dependency and model requirements explicit.

No automatic model downloads.

## 4. Database and recovery acceptance

Use isolated synthetic libraries to test:

- All supported migration paths to schema v8.
- Consistent backup creation.
- Interrupted migration recovery.
- Backup restoration.
- Incompatible loader rejection.
- Existing script versions, pins, candidates, quality reports and memory packages preservation.
- Restart and resume of incomplete editorial tasks.

Verify database integrity and original BLOB/checksum preservation.

Do not modify any owner database or the prepared Phase 6 acceptance library.

Do not add schema v9 unless a confirmed release-blocking defect makes it unavoidable.

## 5. Complete offline vertical workflow

Demonstrate one realistic synthetic story workflow through the actual Studio UI:

1. Create a story, season and episode catalog.
2. Import a large chapter collection.
3. Select exact current/historical source revisions.
4. Configure characters and glossary.
5. Import compatible chapter memory artifacts.
6. Inspect timeline and historical relationships.
7. Retrieve and preview cutoff-safe evidence.
8. Prepare an offline Direct Writer task.
9. Complete a synthetic Planner → Writer workflow.
10. Import independent candidate responses.
11. Prepare and import a compression result.
12. Compare candidates and record manual assessment.
13. Promote a selected candidate to editorial history.
14. Inspect deterministic quality findings.
15. Prepare an offline Critic task.
16. Manually edit and save a new script revision.
17. Explicitly pin a selected production script.
18. Export exact TXT, JSON and existing handoff ZIP.
19. Restart and verify durable histories and provenance.

Use synthetic responses only. Do not call an external LLM.

## 6. Long-form and usability validation

Exercise representative synthetic narration workloads of approximately 30 and 60 minutes.

Use the existing narration-unit counter and clearly label estimated duration.

Measure, rather than invent, practical performance for:

- Startup.
- Library browsing.
- Opening long scripts.
- Saving revisions.
- Candidate comparison.
- Quality inspection.
- Retrieval.
- Evidence-package generation.
- Script export.

Check desktop, laptop and mobile layouts, keyboard navigation and readable Vietnamese errors.

Avoid speculative performance engineering. Optimize only measured bottlenecks affecting the intended workflow.

## 7. Context and prompt efficiency audit

Inspect the actual bytes serialized into Workbench prompts and evidence packages.

Distinguish:

- Current full episode source.
- Historical recap.
- Retrieved evidence.
- Glossary.
- Editorial instructions.
- Audit-only provenance and metadata.
- Duplicated content.

Report byte and character counts by component. Any token estimates must be labelled.

Identify opportunities to reduce redundant context, especially the complete memory snapshots currently embedded in supplemental evidence prompts.

Do not change default generation behavior or remove evidence based solely on size.

Prepare a documented optimization proposal for later controlled experiments. No new formal research execution in Phase 11A.

## 8. Release candidate preparation

Prepare a separate, reproducible local release candidate from the reviewed repository state.

Provide:

- Exact commit identity.
- Dependency/setup instructions.
- Explicit schema compatibility.
- Quick-start launcher.
- Synthetic demonstration library or reproducible fixture builder.
- User acceptance checklist.
- Known limitations.
- Release notes.

The owner must be able to evaluate the application later without reconstructing the development environment.

Do not overwrite the existing Phase 6 environment.

Do not publish a final production release, deploy externally or tag a formally approved release without separate authorization.

## 9. Research and quality boundaries

Keep the following statuses unchanged unless separately authorized evidence proves otherwise:

- M4 extractor/model not selected.
- M5 memory prototype.
- M6 accepted retrieval baseline.
- M9 paused and formally unevaluated.
- Manual owner acceptance pending.
- Nine existing environment gates unavailable unless genuinely executed.

Prepare a concise deferred-testing roadmap for:

- Experiment A/B continuation.
- Direct Writer versus Planner.
- Historical memory/retrieval ablation.
- Context efficiency.
- Long-form factual fidelity and narrative quality.
- Formal M9 quality-gate resumption.

Do not execute these experiments.

Synthetic application tests do not establish actual storytelling quality.

## 10. Verification and deliverables

Run all retained Phase 1–10 regressions, seven supported migration modes, browser workflows, both repository quality gates and committed-HEAD coverage.

Verify successful GitHub CI on the exact final PR HEAD.

Provide one focused Phase 11A PR containing confirmed fixes, release documentation, reproducible synthetic acceptance evidence, measured performance results, screenshots and remaining limitations.

No live LLM, paid APIs, TTS, GPU dispatch, model downloads, PFS-03 or locked M9 modifications.

Preserve DEC-009, DEC-048, frozen contracts, protected artifacts and existing owner data.

Do not automatically merge the Phase 11A PR.

After completion, stop major feature development and await independent review.