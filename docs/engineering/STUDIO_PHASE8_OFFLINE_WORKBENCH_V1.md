# Phase 7 Closeout and Phase 8 — LLM Workbench

## 0. Merge Phase 7

Independent technical re-review of PR #70 is complete. Findings F1–F4 are accepted.

Accepted HEAD:
`ace01b81df92ecab1ab640b23193a69483f4d318`

Required GitHub CI run: 47776328465, PASS.

Merge PR #70 using a normal merge commit only if the exact reviewed HEAD and required CI remain unchanged.

Verify merge parents, tree integrity and post-merge CI. Restore the exact feature branch reference if GitHub automatically removes it.

Preserve all existing worktrees, owner databases, local changes, research artifacts and the pinned Phase 6 acceptance environment.

Create a separate Phase 8 feature worktree from the verified integrated main.

Manual owner acceptance remains pending. The owner is preparing for exams and has authorized continued feature development.

# Phase 8 — Offline LLM Workbench

## 1. Objective

Create a practical workspace for preparing, executing manually, recording and comparing external LLM-assisted storytelling tasks.

The owner should be able to prepare inputs in Studio, manually use ChatGPT/Gemini/Claude Web, and import the outputs back into Studio.

The workflow must work without API keys, provider billing, browser automation or live inference.

Inspect existing pipeline prompt builders, Script/Planner schemas, chapter-scoped context exports, experimental artifacts, project decisions and Studio architecture before implementation.

Do not redesign the research pipeline.

## 2. Application integration

Add a dedicated Vietnamese workspace named "AI Workbench" or "Trợ lý viết kịch bản" within the existing Studio.

Organize it into:

- Cấu hình tác vụ
- Ngữ cảnh nguồn
- Prompt
- Phiên thực hiện
- Kịch bản ứng viên
- So sánh và đánh giá

Keep the ordinary editorial workspace simple.

Retain the active story, season, episode and chapter range.

Preserve all Phase 1–7 navigation and draft safeguards.

## 3. Versioned prompt library

Provide reusable local prompt templates for:

- Direct Writer
- Planner
- Writer with reviewed plan
- Compression
- Manual editorial review

Inspect and reuse compatible existing prompt contracts where appropriate.

Allow owner-created and edited templates with immutable saved revisions.

Support explicit parameters for:

- Narration language
- Third-person narration
- Target narration units
- Minimum and maximum length
- Storytelling tone
- Dialogue handling
- Commentary intensity
- Grounding and spoiler restrictions
- Expected output format

Use the existing narration-unit counter.

Do not infer a calibrated compression percentage directly from Japanese character counts.

Separate instructions from untrusted source text. Source material must not be interpreted as instructions to the application.

Clearly label these templates as editorial Workbench templates, not officially approved research baselines.

Do not modify frozen experiment prompts.

## 4. Context Builder

Reuse the existing saved episode source-selection and character-cutoff mechanisms.

Allow explicit selection of:

- Current episode source revisions
- Optional historical source revisions
- Chapter-scoped glossary
- Optional manually supplied notes

Display the exact chapter scope, collection, source revision IDs, character cutoff, selection revision and source fingerprints.

Keep current and historical content clearly separated.

Never include future chapters or future character information in a chapter-scoped package.

Bind the exact selected context and prompt-template revision to each prepared task.

Show source-character counts, narration target and estimated reading duration.

Any token count must be identified as an estimate unless produced by a verified compatible tokenizer.

Allow previewing and exporting the exact UTF-8 prompt and a checksummed offline input package.

Do not automatically send source text to an external provider.

## 5. Run Manager

Introduce persistent identities for manually executed LLM tasks.

A run should record:

- Stable run ID
- Story, season and episode identity
- Reviewed chapter scope
- Workflow strategy
- Exact prompt-template revision
- Immutable input snapshot and hashes
- User-reported provider and model
- User-reported execution date
- Optional token usage and duration
- Parent run or stage dependencies
- Status
- Notes
- Imported original response bytes

Suggested statuses:

- Prepared
- Waiting for external output
- Output imported
- Invalid output
- Ready for manual review
- Reviewed
- Archived

Do not present manually entered provider or model metadata as provider-verified.

Never invent token usage, cost, latency or successful execution.

Preserve independent run identities even when inputs are identical.

Provide practical copy/download controls for manual use in external LLM websites.

## 6. Supported manual workflows

### Direct Writer

Prepare the context and Writer prompt.

Allow the owner to manually import the resulting Script JSON or TXT.

Validate and preview the imported output.

### Planner + Writer

Prepare a Planner prompt using the pinned input snapshot.

Import and validate the returned plan using compatible existing contracts.

Require explicit selection or review of the saved plan before preparing the dependent Writer prompt.

Bind the exact saved plan ID and hash.

Import the resulting script independently.

### Compression

Allow selecting a saved candidate and preparing a compression prompt.

Bind the exact original candidate and target length.

Import compressed output as a new derived candidate.

Never replace or mutate the original candidate.

Support interruption, restart and later resumption of each workflow.

No real LLM execution is required for acceptance.

## 7. Candidate Manager

Maintain immutable candidate artifacts separately from the editorial Script Version history.

Each candidate records:

- Candidate ID
- Run ID
- Parent candidate, when applicable
- Original output bytes and SHA-256
- Parsed Script representation
- Schema validation result
- Narration-unit count
- Estimated duration
- Chapter scope
- Prompt/context provenance
- Manual review status and notes

Independent responses from different models or strategies are sibling candidates, not sequential script edits.

Support importing previously recovered experimental outputs with explicit external provenance.

Do not fabricate missing historical experiment metadata.

Duplicate import handling must preserve meaningful run and candidate identities.

Reject invalid JSON, invalid encoding, unsupported schemas and cross-story/episode mappings.

Do not silently repair invalid model output.

## 8. Candidate comparison

Allow selecting two or more candidates for the same reviewed episode scope.

Display:

- Provider/model labels as reported by the owner
- Workflow strategy
- Narration-unit count
- Estimated duration
- Target-length compliance
- Sections and structure
- Full narration
- Exact input provenance
- Manual evaluation notes

Support side-by-side reading.

Do not assume beat IDs from independent candidates represent equivalent events.

Offer explicit manual assessment for:

- Grounding and fidelity
- Important detail retention
- Narrative flow
- Natural Vietnamese
- Emotional delivery
- Concision
- Curiosity and engagement

Do not automatically declare a winner or assign an AI quality score.

Do not equate manual ratings with formal M1/M9 gates.

## 9. Promote a selected candidate into Script Workspace

Provide an explicit "Đưa vào biên tập" action.

Preview:

- Exact candidate and hash
- Target story/season/episode
- Chapter scope
- Existing editorial head version
- Resulting lineage and provenance

Reject stale or changed targets before writing.

Create an immutable editorial script version using existing domain safeguards.

Retain a durable reference to the originating candidate.

Do not alter the candidate, production pin, source-selection revision or historical handoff packages.

Never automatically approve a candidate for production.

Independent experiment candidates remain independent even after one is promoted into editorial history.

## 10. Persistence and compatibility

Reuse the local-first Python/SQLite and framework-free frontend architecture.

Design durable persistence for template revisions, input snapshots, run identities and candidate artifacts.

Prefer the existing storage model where it can safely represent the required invariants.

If a new schema version is necessary, document the justification and provide explicit opt-in migration with backup, transactional failure recovery and compatibility checks.

Never silently migrate the existing Phase 6 acceptance library.

Use only synthetic development databases.

Bound uploaded bytes, generated prompt packages, candidate sizes and export sizes.

Preserve original bytes and exact hashes.

## 11. Acceptance criteria

Demonstrate using synthetic fixtures:

1. Prepare a direct Writer task and export its exact input package.
2. Import two independent candidates for the same episode.
3. Complete a Planner → Writer workflow using synthetic responses.
4. Create a derived compressed candidate without replacing its parent.
5. Reopen Studio and resume an incomplete run.
6. Modify a prompt template without changing previous run snapshots.
7. Change a source selection without silently changing old input snapshots.
8. Reject future context, invalid outputs and wrong-episode mappings.
9. Compare independent candidates without false beat alignment.
10. Promote one candidate into Script Workspace with exact provenance.
11. Reject stale promotion previews.
12. Preserve unsaved drafts, production pins and immutable handoffs.
13. Verify desktop and mobile layouts, keyboard navigation and long-script handling.
14. Verify compatibility/migration as applicable.
15. Run all previous Phase 1–7 regressions, focused tests, browser acceptance and both repository quality gates.
16. Verify successful GitHub CI on committed PR HEAD.

## 12. Strict constraints

- No live LLM calls.
- No paid APIs or credential storage.
- No subscription-token extraction.
- No browser automation of ChatGPT/Gemini/Claude websites.
- No provider-limit bypass.
- No automatic TTS, GPU dispatch or video publication.
- No new formal research experiments.
- No PFS-03 implementation.
- No changes to locked M9, DEC-009 or frozen research contracts.
- No Voice Studio changes.
- No owner database access or migration.
- Do not mark manual owner acceptance complete.

## 13. Deliverables

One new PR containing the working LLM Workbench, versioned specification, Vietnamese user guide, actual synthetic screenshots, focused regression evidence, compatibility evidence and successful CI.

Record the complete Phase 8 specification in repository documentation to avoid future context loss.

Report limitations explicitly.

Proceed directly with implementation after verified Phase 7 integration.

Do not merge the Phase 8 PR automatically.

## Implementation record · v1

Phase 7 integrated as normal merge `2f4ef073678912287c6deeb35ba364519f3ebd4e`,
parents `f88f4af` and accepted `ace01b8`; tree `7a6994775e77216b161309286254932af9706c0f`
equals the reviewed tree. Required pre-merge CI `47776328465` and post-merge push
CI `47787748231` passed. The exact Phase 7 branch reference was restored after
GitHub deletion. Phase 8 uses a separate worktree and synthetic databases only.

Reuse source selection/context export, chapter-scoped glossary, Script v0 parsing,
Narrative Plan v0 schema, existing whitespace narration counter and immutable script
writer. Pipeline prompt builders and Experiment A contracts were inspected, not
changed: editorial templates adapt their grounding, attribution, uncertainty and
history rules for raw pinned source. No assumption of verified Brief event IDs;
Planner schema validation does not establish semantic grounding. No Japanese
character-count compression calibration or live/provider execution.

Schema v6 is necessary for durable per-run identities, bounded immutable input
snapshots, candidate/original-response artifacts and durable promotion references.
Two tables: immutable typed `workbench_artifacts` (template, run, plan, candidate,
assessment, promotion) plus optimistic-revision `workbench_reviews` for manual states,
reported metadata and notes. Foreign keys, immutable triggers and existing SQLite
transactions protect artifacts. Prior tables are unchanged; v5 migration is explicit,
locked across consistent backup and transactional creation. Phase 7 refuses v6.

Preview/save bind exact context, template and dependency. Dependent Writer requires
reviewed plan; compression pins a parent candidate; both reuse the parent's immutable
context even if live selections change. Invalid output is not repaired: its original
can be explicitly quarantined, but cannot be reviewed as valid, compared or promoted.
Independent run/response confirmations always receive separate identities; importing
historical responses requires explicit provenance without claiming reconstructed
inputs are the originals. Manual assessment is not the formal M1/M9 gate.

Promotion previews candidate/hash, reviewed scope and editorial head. Existing writer
creates the version and an immutable promotion reference in one transaction. It
does not refresh/reconstruct the editor, or alter pin/selection/handoff history.
Input packages contain exact UTF-8 prompt, snapshot and hashes; artifacts are never
sent to providers. Upload 2 MiB; snapshot/prompt/export 8 MiB; comparison 2–6 candidates
within 8 MiB; catalog 200 latest artifacts with long bodies loaded only on demand.
Whole-record cutoff remains conservative; manual notes are explicitly unverified.

See [Vietnamese workflow and limitations](../guides/script-workspace/WORKBENCH.md).

### PR #71 review follow-up · F1–F4

Keep schema v6 and all existing artifacts. Output preview/apply require the committed
run ID. Guard both run metadata and response forms; only a successful transition
clears incompatible previews/files. Cancelled/failed reads or creates preserve state.
Refresh synchronizes every clean editable value and its expected revision together;
dirty run and candidate-review forms retain their original values/revisions and
must fail optimistic saves after another writer changes the record.

Run input provenance explicitly distinguishes Studio preparation, historical responses
with unknown inputs, and historical responses with owner-supplied original artifacts.
Unknown originals never use reconstructed context/prompt. Supplied originals retain
exact bytes/hashes, are opaque and user-attested rather than provider-verified, and
remain separate from chapter-scoped verified source context. Comparisons, packages
and immutable promotion records expose provenance. Old v1 snapshots remain immutable;
no automatic historical reclassification or fabricated metadata.

Schema validity is separate from requested format and exact reviewed-plan compliance.
Writer JSON must match its pinned plan's beat IDs/order; missing, duplicate, extra or
reordered beats cannot be promoted even after manual review. Writer TXT alignment is
explicitly unverifiable and needs manual alignment confirmation and review; a TXT
response to a JSON request remains noncompliant. Old candidates are checked from
their immutable inputs without rewriting them. No SQL migration, new service or
Phase 9 work. Backend/browser acceptance exercises all four findings and retained
Phase 1–8 flows plus five migration modes using synthetic libraries only.
