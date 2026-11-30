# PFS-02B: episode evidence integration

Status: implementation submitted for independent review; owner acceptance and merge pending.
Scope: unlocked production entrypoints, opt-in only. PFS-03 is not started.

Final-review continuation: F1 advisory identity and F2 prompt grounding fixes are
submitted on the same PR #61. Owner acceptance and merge remain pending.

## Takeover baseline and preservation

The existing `feat/pfs-02b-episode-evidence-integration` worktree started at
`a4964ca3382dc67bf18e5124dc0d8a3e179c1d92`, the merge of PR #60.
Remote verification confirmed PR #59 merged at reviewed HEAD
`d1084da84bc39ac00e7902d69faeffa235290bda`, PR #60 merged at reviewed HEAD
`481ff784aef80de8d0724550deb962c2cc396437`, and both reviewed commits are ancestors
of `origin/main`. Superseded PRs #54–#56 are closed. No operation was repeated.

The predecessor left four modified tracked files (`run_pipeline.py`, `run_story.py`,
`stages.py`, `TEST_CATALOG.md`) and two untracked implementation/test files
(`evidence_pack.py`, `test_evidence_pack.py`), with nothing staged. All six were
retained, inspected and copied to an ignored takeover snapshot before edits. No
previous test or E5 smoke process was running. The shell's default Python was 3.9
without PyYAML; verification uses the existing Python 3.13 environments instead.

The predecessor's four acceptance tests passed before the additional repairs.
This continuation adds structural artifact validation, stronger source/input
fingerprints, full rendered-request admission including repairs and JSON prompt
overhead, admitted-candidate filtering, an explicit Gemini output cap for evidence
requests, atomic historical grouping, and evidence-aware completed-season rechecks.
No protected path, historical benchmark, locked M9 artifact or sealed input changed.

## Data flow and factual boundaries

1. Existing source ingestion and Brief generation/memory reuse run normally.
2. Opt-in M7 source-first checking returns fidelity findings and separate coverage
   advisories. Existing correction validation applies to the run's Brief copy.
   Malformed live or cached advisories retain valid fidelity findings.
3. After Brief corrections and owner edits, `build_episode_evidence_pack` collects
   original source passages. CORE citations and material advisory citation sets are
   essential P1; supporting events and core-character context are P2; historical
   context is P3; other current context is P4. Shared citations join atomic sets.
4. `AdaptiveEvidenceEngineV1` searches only supplied chapters before `scope.first`.
   Its existing ranking and advisory completeness logic are reused. Query count
   and ranked passage depth remain bounded (six each). Matched co-citations are
   expanded, and each query's complementary set remains atomic during pruning.
   The research 400-token cap and the predecessor's 1,600-token cap do not limit
   production evidence; model-specific request admission owns that limit.
5. The pack goes into both Planner and Writer prompts, and full revisions. The
   original source, current/historical boundary and advisory labels are explicit.
   Advisory text never becomes a verified fact or writes to persistent memory.

`adaptive` loads pinned `intfloat/multilingual-e5-large` on CPU with
`local_files_only=True`. Missing ML dependencies or cached weights record `lexical`
and a sanitized fallback reason. `lexical` explicitly selects the engine's existing
lexical channels. Chapter 1 records actual mode `none` with no historical corpus.
No new provider or retrieval algorithm is introduced.

## Artifact contract and persistence

The durable artifact is `episode_evidence.json`, version `EPISODE_EVIDENCE_PACK/v1`.
Its [schema](../../schemas/story_pipeline/episode_evidence_pack_v1.schema.json) and
[complete synthetic example](examples/episode_evidence_pack_v1.json) are committed.
The example represents chapter 2 with chapter 1 background and no provider dispatch.

The pack records story, episode and language identity; source document versions and
passage-content hashes; reviewed Brief/check fingerprints; original passages and
document/chapter/passage provenance; requested/actual retrieval mode; unresolved
advisories; and per-stage admission/inclusion/omission metadata. Retrieval token
estimates and query-encoding counts come directly from the existing engine. It
does not invent offsets, retrieval scores or certainty labels for uncited history.

`pack_sha256` covers immutable evidence, identity, retrieval provenance and input
fingerprints. Mutable request-budget observations are excluded, so recording the
Writer request does not invalidate the Planner. Schema, identity, cutoff and content
hash validation reject malformed saved packs. All writes use the existing
same-directory temporary-file, flush/fsync and atomic replace helper.

## Context admission and dispatch

PFS-01B1 admission checks the rendered system/user request, including evidence
headers, advisories, provider JSON instructions, configured output allowance and
512 additional reserved tokens. Counts are estimates using the existing estimator,
not exact model tokenizer counts. Unknown capacities retain the existing
conservative guard. Unified Router capabilities include configured owner overrides.

Every P1 source set must fit an eligible configured model. Optional atomic sets are
considered in priority/chapter/source order; an oversized set is omitted in full.
The artifact records included keys and each optional omission. Historical evidence
remains background even when admitted. Advisory rows whose optional sources were
omitted are also excluded from the rendered prompt.

Admission runs again on each actual dispatch request, including the previous
response and validation errors added by a repair. A per-request client copy uses
only admitted candidates from the existing authorized policy. Output reserves
match the actual Unified Router limit; evidence requests through legacy Gemini
also set that output limit explicitly. Default legacy Gemini requests are unchanged.
Evidence requests through the default Gemini route reserve/bound 4,096 output tokens;
larger configured output allowances are available through `--provider auto` and the
existing routing policy's `max_output_tokens` setting.
Resilience budgets, quota stores, telemetry and physical-attempt journals remain
the existing implementations.

If essential evidence or a rendered repair cannot fit, the run returns `FAILED`
with `EVIDENCE_BUDGET_OVERFLOW`, structured `evidence_overflow` decisions and an
action to reduce episode scope or configure an authorized larger-context model.
There is no dispatch of the rejected request and no silent essential truncation.
Brief generation/checking precede assembly; a fresh run may already have used those
prerequisite calls. The acceptance case caches prerequisites and proves **zero
total provider dispatches in the overflowing invocation**.

## CLI and resume

Use the existing Python environment and dependencies. These are production commands;
running beyond cached stages can contact the configured provider. They were verified
through both CLI `main` functions using injected offline clients, not executed live.

```powershell
python -m tools.story_pipeline.run_pipeline --chapters 2 --recap --evidence-mode adaptive --evidence-cache-dir .local/evidence_embeddings --out .local/pfs02b_episode2
python -m tools.story_pipeline.run_pipeline --resume .local/pfs02b_episode2
python -m tools.story_pipeline.run_story --chapters 1-5 --episode-size 1 --evidence-mode lexical --season-dir .local/pfs02b_season
python -m tools.story_pipeline.run_story --chapters 1-5 --episode-size 1 --season-dir .local/pfs02b_season
```

Both parsers default to `legacy`. Resume restores the saved evidence mode and cache
location unless explicitly overridden. Locked M9 rejects a non-legacy mode before
execution. Unchanged evidence reuses the validated pack and cached Plan/Script with
zero calls. Changes in reviewed Briefs, coverage checks or evidence mode rebuild the
pack and invalidate dependent Plan/Script artifacts and review approval. Source
identity changes retain the PFS-01A fail-closed resume preflight and require a new
output directory; this integration does not relax that protection.
An interrupted removal resumes the durable existing `pending_invalidation` intent.
Legacy artifacts without evidence dependencies remain readable. Completed
evidence-aware season episodes enter this dependency check instead of being skipped.

## Offline verification evidence

The ten acceptance tests in `tests/story_pipeline/test_evidence_pack.py` exercise
real orchestration with deterministic offline clients: current CORE and validated
omission source delivery to both prompts; malformed advisory/fidelity preservation;
memory isolation; chapter 1; causal cutoff; cross-story/cache isolation; lexical
fallback; overflow; optional/co-citation pruning; resume; approval invalidation;
interruption recovery; candidate admission; actual CLI paths; locked/legacy behavior;
and compatibility with persisted dispatch accounting.

The local cached-E5 smoke uses tracked sample chapters 1–2 in the existing ML
environment, with `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1` and fake LLM responses.
It records actual `adaptive`, historical cutoff 1, 14 historical passages, valid pack
hash/schema and zero calls on unchanged resume. Full Planner/Writer prompt captures,
the actual evidence pack and metadata-only results are under ignored
`.local/pfs-02b-takeover/`. For example, both captured prompts contain:

```text
=== CURRENT-EPISODE SOURCE EVIDENCE (GROUNDING) ===
[story-sample-0001::2::2.2 | P1 | refs: ...] <original passage>
=== HISTORICAL CONTEXT (EARLIER CHAPTERS <= 1 ONLY; BACKGROUND ONLY) ===
```

The synthetic responder omits `coverage_gaps`, so this smoke correctly reports
`invalid_advisory`; it does not establish semantic completeness or writing quality.
Separate deterministic acceptance fixtures exercise valid omission advisories.
No external LLM calls, paid API calls or downloads occur in these checks.

The final cached-E5 smoke took 90.339 seconds including local model loading. Captured
admission estimates were 5,161 input tokens for Planner and 5,175 for Writer, each
reserving 4,096 output tokens plus 512 tokens. Both included the current CORE passage
and all 14 historical passages; neither figure is provider-reported usage.

For Windows gate execution, enable UTF-8 in the existing Python 3.13 environment:

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
python -m tools.ci.check
python -m tools.ci.check --coverage --base origin/main
```

An initial run without this setting failed the existing CI helper
`GuardTests.test_git_diff_helpers_and_cli` when decoding the Unicode Git diff.
That case passes with UTF-8 enabled. No CI code, baseline, threshold, gate declaration
or frozen file was edited to address the environment issue. The nine declared
environment gates remain six optional ML suites, two private research fixtures and
one private-corpus ingestion case; the dedicated E5 smoke uses the separate existing
ML environment and tracked sample chapters only.

Both full local commands passed with UTF-8 enabled: 13 suites, 1,431 reported cases
(including nine declared environment gates), zero failures and no undeclared skips.
The pipeline suite reports 143 cases, retrieval 39 and infrastructure 157; the ten
evidence acceptance tests are included in the pipeline suite. Catalog synchronization,
schema validation, example integrity and handoff links also passed.

The existing diff-coverage guard compares committed `HEAD`, so the pre-commit command
reported no changed tools lines. An additional exact staged-diff check against the
collected coverage, using the existing 80% policy comparison, measured **92.4% of 576
changed executable lines** with no findings. Submission repeats the standard coverage
gate on the committed branch; the PR records the final revision and required CI result.

## Final review fixes: F1 and F2 (2026-11-30)

The continuation reused the clean existing worktree at reviewed HEAD
`d035e949a403d8996223826365083634671be1e9`. PR #61 was open on the expected
branch; refreshed `origin/main` remained `a4964ca3382dc67bf18e5124dc0d8a3e179c1d92`.
The implementation and earlier verification evidence above are preserved.

**F1 reproduction and fix.** Production-path regressions reproduced a deleted
`c1.CH1.F1` still resolving after the surviving F2 moved into F1, both after M7
correction and owner deletion. Relationships had the same positional collision.
An in-memory sidecar now binds advisory refs to the original Brief snapshot and
composes the actual applied deletions through corrections and each owner-review
round. Pairing is restricted to each original event/character/relationship
container; text and epistemic edits do not change that identity. A surviving item
can receive its new positional ref. A removed, ambiguous or untracked item has a
null resolved ref, the original ref and an explicit reason. Its validated source
passages and advisory-only status are retained. Identical occurrences affected by
value-based fidelity removal, including entries made identical by accepted text
or label corrections before deletion, are conservatively unresolved. No permanent IDs are
invented, no historical artifact is edited, and no advisory writes to memory.

The sidecar is recomputed from original Briefs, cached fidelity results and saved
owner rounds on every resume. Its hash participates in evidence dependencies,
so an old pack using positional existence cannot be silently reused.

**F2 reproduction and fix.** Captured opt-in requests reproduced Brief-only
Planner closing-hook/foreshadow restrictions and the Writer's "only truth boundary"
restriction alongside instructions declaring original passages authoritative.
Separate opt-in system templates now consistently allow directly supported
current-episode source details absent from Briefs. The shared rules require
verification of M7 hypotheses against their citations, preserve uncertainty and
forbidden inferences, and restrict history to background. Event refs still must
pass the existing Brief/recap validator; neither passages nor advisories create
event IDs. Full revisions use the same Writer grounding rules. No advisory is
automatically promoted into a verified Story Memory fact.
The opt-in system templates and shared rules are fingerprinted, so pre-fix packs
and their dependent Plan/Script caches are rebuilt even with Brief checking off.

Captured-request regressions cover Planner, Writer and full revision. Legacy
system/user request pairs are pinned by canonical hashes (including rendered
schemas); their bytes remain unchanged. The existing locked-M9 rejection of
non-legacy mode and legacy-default/resume tests remain in place. No legacy prompt,
locked artifact, declared gate, default, retrieval algorithm or threshold changed.

**Downstream boundary and remaining limitation.** The Critic still receives only
reviewed Briefs and earlier memory. It may flag source-supported claims absent
from Briefs. Existing Source Check receives the episode's original source and
critic flags; returned `IN_SOURCE` verdicts can move those flags to `brief_gaps`
rather than script errors. This is a separate LLM verification stage, not proof
that an advisory claim is true. If Source Check is disabled, fails, is skipped by
the existing source-size limit, or cannot resolve the claim, this reconciliation
is unavailable and owner review remains necessary. Brief-based deterministic
strength/hedge/attribution audits are also unchanged and may still flag such
claims independently. The default sentence-patch stage remains Brief-based;
only full revisions receive the evidence pack. No downstream verification
redesign is included here.

The focused evidence suite passes 13 tests, including the five requested identity
cases, combined fidelity/owner deletions, owner text edits, ambiguous/missing
identity, saved-review replay and captured prompts. Both issues were observed to
fail their new regressions before the fixes. Full local/committed coverage and
final-HEAD GitHub gate results are recorded in the PR closeout. No live LLM call,
paid API call, E5 rerun, sealed access or PFS-03 work was needed.

## Proposed bounded paired quality evaluation — not executed

Use four development episodes from tracked chapters only: 1, 2, 3–4 and 5. Exclude
M9 gate episodes, sealed holdouts and research-locked evaluation fixtures. Lock the
source versions, independently audited source claim checklist, identical cached
Briefs, profile, model, output allowance and cache state before either arm runs.
The arms are `legacy` and `adaptive`; pin the local E5 revision and record actual
mode. Do not substitute a lexical result into the adaptive arm without labeling it.

Reuse already validated M7 advisory checkpoints; obtaining any missing ones needs
its own approved budget. For each arm run Planner+Writer only (`--stop-after script`),
with at most one repair per stage, no retry/fallback beyond the approved request set,
and a durable cap of 32 physical dispatches total (4 pairs × 2 arms × at most 4).
With a 4,096 output cap this reserves at most 131,072 output tokens, plus separately
preflighted rendered inputs. A live plan must separately authorize the provider,
exact payloads, token/runtime limits and stop conditions. This sprint does not do so.

Blind and randomize script labels for owner review. Score against the source
checklist prepared independently of either Brief or script:

| Measure | Paired observation |
| --- | --- |
| Fidelity | Unsupported or stronger claims / all material script claims, with source citations |
| Omission | Missing required source claims / all required source claims, CORE separately |
| Speaker attribution | Wrong or ambiguous speaker assignments / attributable statements |
| Chronology | Unsupported order/cause/state changes, distinguishing flashback narration |
| Continuity | Missing or inconsistent established setup, callbacks and character state |
| Spoilers | Claims requiring evidence after the episode cutoff |
| Storytelling | Blinded 1–5 ratings for spoken flow, pacing, causal clarity and preference |
| Tokens | Reported input/output/reasoning/total across all attempts; unknowns stay unknown |
| Dispatches | Physical journal count, repairs/failures/fallbacks, not just logical calls |
| Runtime | Wall time split into retrieval, generation and total, with equal cache conditions |

Report all four paired differences and raw denominators, failures and pruning. This
small single-story study supports a bounded owner review; it cannot establish a
general quality improvement. No automatic default change or success threshold is
introduced. Remaining limits include heuristic admission, bounded historical query
depth, possible source/Brief omissions and advisory uncertainty. Owner review and
the existing Script Quality Gate remain separate requirements.
