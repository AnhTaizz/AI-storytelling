# Experiment A: context compilation and four-request adapter

Scope: offline implementation and verification only. Prerequisite PRs #61 and #62 were
integrated at `b9f4f09a5e8e6cfe2103ef2cb59d5ea6a768e5bc`. This document now describes
`GEMINI_DEV_EXECUTION/v2` under [DEC-047](../DECISIONS.md#dec-047--simplify-ordinary-gemini-dev-execution). It does
not implement PFS-03, narrative-style changes, Experiment B, long-form generation or M9.

## Root cause and context measurements

The previous blocked manifest is retained unchanged at SHA-256
`990c55946b64d743d5e7e31cfc3b43a0a88b94104a6eb4da4fc5ac1990d255d2`.
Its Writer rehearsal's **16,683** was **7,979 estimated input + 8,192 output allocation
+ 512 safety margin**. It was not input-only usage or a measured provider total. The
application passes the 512 margin through the admission API's `reasoning_budget_tokens`
field; this does not configure an additional model thinking allowance. There is no other
Gemini JSON-prompt overhead in that admission calculation.

`UNKNOWN_CONTEXT_TOKENS=16384` is the application's conservative *total-context guard*
when maintained model metadata is unknown. It is not a verified capacity of
`gemini-3.5-flash-lite`. The experiment's 12,000 estimated-input budget and 8,192 output
allocation are independent constraints. All must pass; satisfying 12,000 input alone
does not imply admission. The underlying provider can still refuse a request. Actual
usage, reasoning inclusion and account entitlement remain provider-specific and unverified.

Controlled serialization measurements use the same frozen Chapter 1 Brief, profile,
evidence pack and archived Plan **only as an offline fixture**, not a new model prediction:

| Arm/stage | Before input estimate | After input estimate | After total admission | Evidence passages |
|---|---:|---:|---:|---:|
| A0 Planner | 5,952 | 5,952 | 14,144 | 0 additional |
| A0 Writer | 6,586 | 6,586 | 14,778 | 0 additional |
| A1 Planner, entire frozen pack | 8,512 | 6,831 | 15,535 | 31 / 31 |
| A1 Writer, entire frozen pack | 9,160 | 7,532 | 16,236 | 31 / 31 |

The earlier 16,683 failure used **14 essential passages**, because admission stopped before
optional selection. Comparing that failure directly to full-pack delivery confounds
serialization with evidence count. The fair before/after full-pack Writer comparison is
17,864 to 16,236 total admission. The frozen source text payload stays **4,470 UTF-8 bytes**.
No source passage, quote, cause, qualifier or Brief fact is removed or rewritten.

### Component-level Writer breakdown

Each cell is `characters / estimated tokens / input share`. Components are disjoint.
Token estimates are UTF-8 bytes divided by three; only the total is rounded up once.
Percentages use the component's fraction of total UTF-8 bytes, not character counts.
The local `CONTEXT_COMPONENTS.json` / `CONTEXT_BREAKDOWN.md` deliverables also include both
Planner requests, UTF-8 byte counts, rounding and admission metadata.

| Component | A0 before and after | A1 before (31 passages) | A1 after (31 passages) |
|---|---|---|---|
| System instructions | 3431 / 1164.33 / 17.68% | 3630 / 1230.67 / 13.44% | 3630 / 1230.67 / 16.34% |
| Output schema | 970 / 324.00 / 4.92% | 970 / 324.00 / 3.54% | 747 / 249.67 / 3.31% |
| Storytelling profile | 980 / 374.00 / 5.68% | 980 / 374.00 / 4.08% | 517 / 189.33 / 2.51% |
| Story Brief | 9247 / 3778.33 / 57.37% | 9247 / 3778.33 / 41.25% | 7369 / 3152.33 / 41.85% |
| Narrative Plan | 2101 / 855.00 / 12.98% | 2101 / 855.00 / 9.33% | 1899 / 787.67 / 10.46% |
| Recap/memory empty marker | 57 / 19.00 / 0.29% | 57 / 19.00 / 0.21% | 57 / 19.00 / 0.25% |
| Additional grounding instructions | absent | 1122 / 374.00 / 4.08% | 392 / 130.67 / 1.73% |
| Evidence passage text | absent | 1490 / 1490.00 / 16.27% | 1490 / 1490.00 / 19.78% |
| Evidence metadata/provenance | absent | 1911 / 637.00 / 6.95% | 615 / 205.00 / 2.72% |
| User instructions/other prompt serialization | 212 / 70.67 / 1.07% | 233 / 77.67 / 0.85% | 233 / 77.67 / 1.03% |

### What changed, and what did not

Only the new experiment adapter uses `EXPERIMENT_A_COMPACT_CONTEXT/v1`:

- JSON whitespace is compacted for schema, Brief and Plan; parsed values remain identical.
- The full name policy already present verbatim in Writer system instructions is referenced
  rather than repeated in the profile. Readings for unrelated source languages are omitted
  from the rendered profile, while the frozen profile remains intact.
- Shared story/document/source-version provenance is serialized once; original passage IDs
  and verbatim text appear for **every frozen pack passage**. Per-item refs/priorities and
  complete fingerprints remain in the immutable evidence pack and manifest.
- The evidence-aware base prompts already impose source support, historical/background
  separation, chronology, uncertainty, attribution and spoiler limits. Additional instructions
  keep the source-vs-Brief authority, advisory-verification, no invented refs and no promotion
  to Story Memory requirements once, instead of restating the entire boundary.

Brief quotations and original source passages can overlap textually but serve different
purposes (claim anchoring vs source context); those are deliberately retained. This is
not blanket string deduplication. No output schema keys/constraints are removed.

A0 prompt bytes are compared with the existing `run_plan` / `run_script` functions. Existing
production paths, defaults, prompts and locked M9 behavior are unchanged. The adapter
delivers the **whole frozen pack**, rather than pruning optional evidence to fit. That
explicit experiment configuration and the compaction policy require owner acceptance in
the successor manifest; they must not be described as an unchanged production default
or a clean test of the old PFS-02B serialization alone.

The 148-token headroom in the archived Writer rehearsal is narrow. A larger generated Plan
may fail. Actual dependent requests are admitted again before dispatch; no promise is made
that every future Plan can finish four calls. If overflow remains, retain the failed arm
and stop. No automatic larger context, smaller output allocation, evidence truncation or
new model is permitted.

## Exact adapter scope and durability

`tools/story_pipeline/experiment_a.py` compiles the existing Plan/Script prompts and reuses
existing JSON-schema, semantic, plan and output validators. Calls are strictly
`A0_PLAN -> A0_SCRIPT -> A1_PLAN -> A1_SCRIPT`, once each, with the Writer using its own
unaltered validated Plan. No Brief/advisory generation, Critic, Source Check, revision or
patch stage is invoked. A remaining soft validation error stops this experiment even
where the general pipeline would retain a draft.

Before a provider call, the adapter atomically records the actual application request
payload hash, canonical parent Plan hash, parent response-file hash and admission result.
This is the application payload, not a claim of byte-identical SDK HTTP-wire encoding.
Raw content, sanitized usage/model metadata and response hashes remain durable. Missing
usage remains unknown. The state binds manifest/code/inputs/evidence/authorization identities.

An exclusive permanent `execution.claim` plus atomic state reservations prevents concurrent
or resumed invocations replenishing the four-attempt budget. A crash leaves RUNNING with
RESERVED attempts (or a claim without state), never a misleading completion. This small
one-shot experiment intentionally does **not** resume after interruption; unused calls
are not permission for a replacement run. The manifest binds the absolute output directory
so copying a manifest elsewhere cannot silently reset that budget.

Live transport makes a direct single-model SDK call with one candidate, 8,192 output tokens,
HTTP retry attempts=1 and redirects disabled. It never uses the rotating Gemini router.
One eligible credential is captured in memory; only its slot identity is persisted. The
monotonic execution deadline bounds successive calls and HTTP timeouts. Known shared quota
or circuit blocks are inspected read-only and stop the run; no quota migration, probe,
fallback, credential switch or paid path is introduced.

## Preparation and separately authorized execution

Preparation is offline and creates a new directory, refusing to overwrite an existing one:

```powershell
python -m tools.story_pipeline.experiment_a prepare --parent <old-blocked-manifest> --out <new-package> --credential-slot gemini_slot_1
```

The old parent must have the exact hash above. Both arms, inputs, templates/code hashes,
model, budgets, scope and context policy are bound to the successor. Use the committed,
clean reviewed checkout; its exact revision must match at execution. Neither a changed
manifest nor a dirty/other revision can execute by reusing old approval.

The separately gated execution command is:

```powershell
python -m tools.story_pipeline.experiment_a run --manifest <new-package>/EXPERIMENT_A_MANIFEST.json --manifest-sha256 <exact-sha256> --authorization <owner-authorization.json> --dotenv <workspace-dotenv> --attestation <local-owner-attestation.json>
```

This task does not authorize running it live. CLI validation has been exercised offline;
only injected/mocked transports were used. `run` refuses missing/expired hash-bound owner
approval, unapproved revision/Brief, unaccepted incomplete advisory, missing billing-disabled
declaration, unverified operator declarations, credential/pool changes and context/budget failures.

Preparation writes `EXPERIMENT_A_LOCK/v2` with `execution_policy=GEMINI_DEV_EXECUTION/v2`;
`context_policy=EXPERIMENT_A_COMPACT_CONTEXT/v1` is unchanged. The adapter refuses v1 locks.
Preserve the integrated v1 manifest SHA-256
`49e0b28fc369ca247d1e1b18f15d546e0bef59fbe8310692fe411b62df889954` and its artifacts.
Its authorization cannot authorize a v2 successor. Prepare again at the final merged
revision and obtain approval for that new hash; a feature-branch package is review-only.

Owner authorization JSON must bind `manifest_sha256`, `code_revision`, `budget` (exact BUDGET
object), `context_policy`, `execution_policy=GEMINI_DEV_EXECUTION/v2`, `owner_approved=true`, `brief_approved=true`,
`accept_incomplete_check=true`, `revision_approved=true` and an `expires_at` Unix timestamp.
This is distinct from the reusable Gemini DEV attestation.

Owner authorization must cover the full 3,600-second window. Initial validation rejects
a shorter window. Execution records its immutable expiry timestamp against its actual
Unix deadline, alongside its monotonic deadline;
a delayed start must still have the entire window available. Validity is checked before
each dispatch, after durable reservation writes, and again after SDK initialization
immediately before the model request. Wall-clock rollback cannot replenish validity.
An insufficient or expired record stops execution; no expiry is renewed automatically.

Every context/input admission rejection writes an atomic
`<ARM>_<STAGE>.admission-rejected.json` artifact before any physical reservation. It
records the admission reason, estimates, output reservation, safety margin, application
guard, experiment input budget, overflow by constraint, and component character/token
breakdown. The exact parent Plan/response hashes and frozen evidence-pack identity are
included. Consumed physical calls are reported separately from the rejected request's
zero dispatches. State records FAILED and the diagnostic file hash; previous outputs
and reservations remain intact. The one-shot claim still forbids automatic restart.

No external provider evidence review, dashboard screenshot, project-specific file/hash or
model-availability proof is required under v2. Reuse the scoped local DEV attestation:
`credential_access`, `free_tier`, `operator_eligibility` must be `active`, and
`billing_disabled[<selected-slot>]` must be `active` for the current pool revision.
Missing billing-disabled confirmation stays unknown; ask the owner only for that fact.
Known paid/incompatible configuration still blocks. These are owner declarations, not
independent verification of provider facts. Availability is observed only through the
authorized request; a rejection stops the run with no retry, fallback or model change.

`prepare` grants no approval and never contacts the provider. The original Brief bytes,
`incomplete_check`, evidence coverage limitations and production quality standards remain
unchanged. The owner must accept the Brief and limitations for DEV in the separate
authorization. Applicable provider terms and environment restrictions remain separate.
An offline pass never clears an actual provider rejection or execution restriction.

## Offline verification and review

`tests/story_pipeline/test_experiment_a.py` extends the existing suite with real compilation,
mocked physical boundary, pre-dispatch hash/Plan binding, fifth-call refusal, budget/context
refusal, invalid/soft-invalid output, provider failure/route mismatch, deadlines, interrupted
reservation, credential pinning, truthful declaration reuse without provider artifacts,
unknown/revoked billing-disabled declarations, paid configuration rejection, versioned policy,
parent/code/input/output-location
locks, legacy prompt equality, whole-pack provenance and SDK retry/redirect configuration.
Existing evidence-pack/locked-M9 fixtures remain applicable and unchanged. All provider
clients are injected/mocked; no model downloads or inference are part of these checks.

Run the repository's required normal and coverage gates before committing and repeat the
coverage gate on committed HEAD. A first full gate found the taxonomy scanner expects
literal stage labels; the new adapter now calls the existing validator with literal
`plan` / `script`, without weakening that test. Report gated checks separately. Full local
results, final changed-line coverage, successor hash and GitHub CI are recorded in the PR
and final local handoff rather than anticipated here.
