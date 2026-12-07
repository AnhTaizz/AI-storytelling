# Phase 8 Closeout and Revised Phase 9 — Script Quality Center

## 0. Owner architecture decision

The owner explicitly decided to keep AI-storytelling, AI-Voice-Studio and future video-production applications independent.

AI-storytelling is responsible only for transforming original story material into high-quality narration scripts.

Defer native Voice Studio integration and video-production planning.

A future AI Content Studio orchestration layer may unify these systems through stable interfaces, but it is outside the current scope.

Record this architecture decision and revised product roadmap in repository documentation.

Retain existing STORYTELLING_HANDOFF/v1 exports for future interoperability. Do not remove or modify the existing contract unnecessarily.

## 1. Close Phase 8

Merge PR #71 using a normal merge commit only if the reviewed HEAD remains:

`56941e72ed17bf3b498583fc3c6bfa62862e1c12`

Required successful CI: 47826019530.

Verify merge parents, reviewed-tree equality, post-merge CI and exact feature branch preservation.

Do not repeat the merge if it has already been correctly completed.

Create a separate Phase 9 worktree from verified integrated main.

Manual owner acceptance remains pending.

## 2. Objective

Implement a dedicated Script Quality Center inside AI Storytelling Studio.

Its purpose is to help the owner identify, investigate, record and resolve quality problems in generated narration without automatically rewriting the story.

Inspect existing deterministic audits, pipeline validators, character checks, evidence contracts, historical quality findings and Workbench functionality before implementation.

Reuse existing capabilities rather than building parallel validation logic.

## 3. Quality inspection

Support exact saved editorial versions and independent Workbench candidates.

Provide deterministic checks for:

- Schema and structural validity.
- Narration-unit count and estimated duration.
- Target-length compliance.
- Empty, excessively short or excessively long sections.
- Repeated sentences and near-duplicate passages.
- Potentially repetitive vocabulary and transitions.
- Character name and alias consistency.
- Potential pronoun and addressing inconsistencies.
- Unexpected terminology.
- Residual technical instructions or formatting artifacts.
- Mechanical source-reference coverage.
- Invalid, unresolved or out-of-scope references.
- Reviewed-plan structure compliance where applicable.

Distinguish proven deterministic violations from heuristic warnings.

Never represent a heuristic as a confirmed storytelling error.

Do not invent an accuracy percentage or overall AI quality score.

## 4. Issue inspection and resolution

Each finding should contain:

- Stable identity and rule revision.
- Exact inspected candidate or script version.
- Section and location.
- Relevant narration excerpt.
- Evidence or detection explanation.
- Severity and confidence category.
- Suggested investigation or correction.
- Manual resolution status.

Support confirmed, dismissed, unresolved and fixed findings.

Provide navigation to the relevant script section and available source evidence.

Do not automatically modify narration.

## 5. Manual semantic review

Provide structured review forms for:

- Fidelity to the original source.
- Important detail retention.
- Chronological and causal accuracy.
- Character motivations and emotions.
- Spoiler control.
- Natural Vietnamese.
- Narrative pacing.
- Engagement and curiosity.
- Unnecessary repetition and commentary.

Allow the owner to record evidence, observations and proposed edits.

Semantic review must remain explicitly manual unless a separately authorized evaluator is actually used.

## 6. Offline LLM Critic preparation

Integrate with the existing Workbench.

Allow preparing an offline critique task bound to:

- Exact inspected script or candidate.
- Relevant source context.
- Chapter scope.
- Existing quality findings.
- Character glossary.
- Versioned review instructions.

Allow importing externally generated critique results after validation.

Treat imported LLM critiques as advisory observations, not established facts.

Do not call external providers.

Do not automatically apply suggested revisions.

## 7. Quality history

Persist quality reports against exact immutable input identities and rule versions.

After a new editorial revision:

- Retain the previous report.
- Mark old findings as belonging to the previous version.
- Allow explicit reinspection.
- Do not silently transfer resolved status to changed text.
- Compare findings across versions using defensible identity/location matching.
- Mark ambiguous matches as unresolved.

Export readable and machine-readable quality reports.

Do not modify production pins or handoff packages.

## 8. Acceptance

Use synthetic fixtures with known inserted defects.

Measure both detected defects and false positives.

Include clean negative-control scripts.

Test Vietnamese Unicode, Japanese names, aliases, quotations, repeated intentional phrases and long narration equivalent to 30–60 minutes.

Test stale reports, changed editorial heads, candidate isolation, rule-version changes, navigation and preservation of unsaved drafts.

All existing Phase 1–8 regressions, migration modes and both repository quality gates must pass.

Verify committed-HEAD GitHub CI.

## 9. Constraints

No changes to AI-Voice-Studio.

No native cross-application importer, shared database, TTS, audio/video processing or production orchestration.

No live LLM calls, paid APIs, GPU dispatch or new formal research experiments.

Preserve DEC-009, PFS-03 restrictions, locked M9 and frozen research contracts.

Do not equate Quality Center reports with formal M1/M9 acceptance.

Prefer the existing schema when safe; justify any necessary migration with explicit backup and compatibility tests.

Never access or migrate owner databases.

Preserve existing worktrees, local changes, research artifacts and the Phase 6 acceptance environment.

## 10. Deliverables

One new AI-storytelling PR containing:

- Revised roadmap and architecture decision.
- Working Script Quality Center.
- Versioned quality-rule specification.
- Vietnamese user guide.
- Actual application screenshots.
- Synthetic defect-detection and false-positive evidence.
- Backend and browser regression results.
- Successful GitHub CI.
- Explicit limitations.

Proceed directly with implementation.

Do not merge Phase 9 automatically.

## Implementation record · 2026-12-08

### Phase 8 integration

PR #71 was merged normally only after verifying reviewed HEAD
`56941e72ed17bf3b498583fc3c6bfa62862e1c12` and successful required CI
`47826019530`. Integrated main is `299083f2d93d80037dd97be4a90987fcf0b563f6`.
Its parents are `2f4ef073678912287c6deeb35ba364519f3ebd4e` and the exact reviewed
HEAD; both the merge and reviewed HEAD have tree
`9905a7deba516bb841e4bf60bbbf680d60dad824`. Post-merge CI `47868459483` passed.
GitHub removed the Phase 8 branch automatically; its exact reviewed reference was
restored as `feat/offline-llm-workbench-phase8`.

Phase 9 uses a new `feat/script-quality-center-phase9` branch/worktree from that
verified main. Other worktrees, the unique M6 research commit, uncommitted research
notes and the pinned Phase 6 acceptance checkout were preserved. No owner database
was accessed. Manual owner acceptance remains pending.

### Delivered slice

The ninth Studio workspace inspects an exact immutable saved Script or independent
Workbench candidate, retains reports, supports location/source inspection and nine
manual semantic dimensions, prepares pinned offline critic runs and validates advisory
imports. No script/pin/handoff mutations originate from quality operations.

See [the complete rules/storage/critic specification](STUDIO_QUALITY_RULES_V1.md)
and [Vietnamese guide with actual synthetic screenshots](../guides/script-workspace/QUALITY_CENTER.md).
Schema v7 is justified by two new persistent quality tables and an explicit older-loader
compatibility boundary. Opt-in consistent backup/transaction/rollback behavior is
retained and tested; no owner migration is implied or authorized.

The synthetic acceptance evidence records nine inserted-defect cases with the expected
rule detected, two clean controls with zero findings, and two intentional heuristic
false positives. These are software fixtures, not a new research experiment or an
accuracy claim. Detailed thresholds, caps and conservative evidence limitations are
documented with rules v1. Independent Phase 9 review and owner UX acceptance are pending.

### Verification evidence

Windows / Python 3.14, synthetic libraries only:

- `python -m unittest discover -s tests/script_workspace -p 'test_quality*.py'`:
  **8 passed**, including inserted defects/controls, long narration, exact Unicode
  locations, scoped names/pronouns/references, report immutability/rollback, manual
  review conflicts, candidate isolation, rule changes and critic contract validation.
- `node tests/script_workspace/browser_smoke.mjs`: **Phase 1–9 passed**, retaining
  prior batch/Workbench review regressions and adding exact report/candidate inspection,
  failed/cancelled report and episode navigation, unsaved drafts/files/preview tokens,
  concurrent review forms, stale heads/tokens, advisory critique quarantine and real
  TXT/JSON downloads. Focused Quality Center acceptance also passed after the final
  critic-template preview invalidation change. Desktop/mobile screenshots use synthetic
  data and were visually inspected.
- `WORKSPACE_MIGRATION=1`, `2`, `3`, `4`, `5`, `6` with the same browser harness:
  **all six modes passed**. V6 retains its original candidate and version when opening
  Quality Center. Python migration tests compare every legacy row and payload,
  backups, abrupt process interruption before commit, and old-loader refusal.
- `python -m tools.ci.check`: **PASS**, 1,530 test entries including the existing
  nine declared environment gates (optional ML packages/private research fixtures
  unavailable); 85 workspace tests passed with no workspace skips or gates.
- `python -m tools.ci.check --coverage --base origin/main`: **PASS**, same 1,530
  entries and nine declared gates. The standard pre-commit guard only inspects
  committed history, so the exact staged Python diff was additionally checked using
  the unchanged guard parser, actual completed coverage data and 80% threshold:
  **98.0% of 346 changed executable lines**. The PR records the subsequent committed
  diff guard and exact-HEAD GitHub coverage-gate result.

The Windows browser harness now allows up to a minute for fourteen-batch preview
verification and closes only its own live test process trees after the CDP close
handshake. Assertions and domain validation were retained. No research fixture,
gate, baseline or success criterion was relaxed.
