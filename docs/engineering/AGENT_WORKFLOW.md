# Shared coding-agent workflow

Follow [repository policy](../../CLAUDE.md) and [authority](#authority) throughout. Use the [task map](#task-map) for additional reading. For a read-only request, respect its write limits and report checks that would change local state.

## Implementation

These steps are required. Keep the evidence in the task or PR.

1. **Scope.** Record the [task specification](TASK_SPEC_TEMPLATE.md) (short form for small fixes). Confirm the user-visible outcome, milestone, scope and acceptance criteria. Clarify material ambiguity with the owner.
2. **Base.** Read the [current milestone](../PROJECT_STATE.md#current-milestone) and latest relevant entry. Fetch the default branch. Check status, recent commits and overlapping PRs. Preserve unrelated work. Branch from current main and record its SHA.
3. **Contracts.** Check relevant [decisions](../DECISIONS.md), [principles](../ARCHITECTURAL_PRINCIPLES.md), [roadmap](../ROADMAP.md), schemas and [protected paths](../../tools/ci/policy/protected_paths.txt). Record decision IDs, versions, locks and boundaries. [Target architecture](../TARGET_ARCHITECTURE.md) is provisional.
4. **Design.** Trace modules, entry point, callers and outputs. Choose the smallest compatible change. Explain new dependencies or abstractions against requirements. Identify regressions.
5. **Tests.** Search the [catalog](../../tests/TEST_CATALOG.md) first. Reuse suites and fixtures. Specify cases, inputs and expected outputs. Reproduce regressions when feasible.
6. **Change.** Preserve interfaces, evidence and test strength. Limit edits to scope, update relevant docs and [regenerate the catalog](QUALITY_GATES.md#how-duplicated-tests-are-prevented) after test changes.
7. **Verify.** Run targeted suites during development and [both gates](QUALITY_GATES.md) before commit. Recheck coverage on committed tools changes. Run strict when inputs exist. Resolve doc links and verify commands against entry points. Record commands, base, results, skips, gates and acceptance evidence.
8. **Review.** Give the task, diff and evidence to the owner or another reviewer. Use the [checklist](PR_REVIEW_CHECKLIST.md). Record reviewer, revision, findings and outcome. Mark independent review pending until reviewed.
9. **Submit.** Inspect staged paths and diff for private data. Push only the feature branch. Open a PR against main, marking review pending if needed. Link overlapping work. Include scope, tests, CI status, risks and open decisions.
10. **Close.** Resolve in-scope findings, rerun affected checks and resubmit for review. Record final revision, limitations and owner disposition. The owner decides acceptance and merge.

### Authority

Agents may choose implementation details, extend relevant tests, update in-scope docs and fix verification failures within the agreed task. A dated research entry or earlier task-specific delegation grants no standing authority for future work.

Get an explicit owner decision before changing accepted architecture, milestones, success criteria, locked protocols or existing protected files. For an authorized protected edit, the owner decision must be recorded in the [register](../DECISIONS.md) and cover the proposed change. A passing guard cannot establish consent. Append new versioned artifacts only within approved scope. Preserve earlier results, sealed data boundaries and baseline history. Keep local corpus, generated private results and credentials out of commits and PR evidence.

Repository settings, exceptions to established policy and merge are owner actions unless explicitly delegated for the specific task. Recommend an alternative or record an open question when a decision is pending. Continue independent work inside scope.

### Gemini DEV preflight

This workflow applies to owner-approved, one-shot Gemini DEV request sets. The run approval identifies the plan, the request lock, the model, and the dispatch and output budgets. Reuse standing declarations as input to preflight. Keep the approval for each run separate. For official benchmarks, M9 and sealed holdouts, use their own protocols.

Record project declarations in the git-ignored `.local/gemini-dev-owner-attestation.json` alongside the workspace's `.env` directory. Use only the following fields. The example uses fictional declarations.

```json
{
  "scope": "ai-storytelling:gemini-dev",
  "source": "owner_project_chat",
  "confirmed_on": "2025-06-01",
  "pool_revision": "1",
  "credential_access": "active",
  "free_tier": "active",
  "operator_eligibility": "unverified",
  "billing_disabled": {"gemini_slot_1": "unverified"}
}
```

Use `owner_project_chat` or `owner_project_review` for the source category and the actual owner confirmation date. Set a claim to `active` when it is applicable and undisputed, `unverified` when its applicability is unresolved, or `revoked` when withdrawn. `operator_eligibility` records only the status of an internal declaration for the current operator. Keep API keys, personal documents, dates of birth and chat transcripts out of the record. Keep it out of commits and PRs.

Ordinary DEV uses `GEMINI_DEV_EXECUTION/v2` ([DEC-047](../DECISIONS.md#dec-047--simplify-ordinary-gemini-dev-execution)). Reuse truthful current owner declarations without external provider evidence files, screenshots, project IDs or evidence hashes. The optional `billing_disabled` map records the owner's declaration for each covered credential slot. An older record remains readable; an absent slot is unknown and cannot clear execution. Ask only whether billing is disabled for the selected slot's project when that fact is unknown. Free Tier alone does not establish billing-disabled status. Record `active` only after truthful confirmation; reject known paid credentials and conflicting configuration. Do not demand a review of the rest of the pool.

Provider entitlement, billing and model availability are not independently verified by these declarations. No availability probe or documentary proof is required for ordinary DEV. The authorized request supplies the actual availability outcome; stop on provider rejection, without retry, credential switch or fallback. Applicable provider terms and execution-environment restrictions still apply separately. Run approval remains bound to the specific versioned manifest and budget. Historical locks, official benchmarks and M9 retain their original contracts; never apply v2 silently to an old lock.

Reuse an active record across sessions, agent handoffs and worktrees using the same project config. Review the affected declaration when usage rights, billing, credentials, the operator or relevant conditions change, or when evidence conflicts. The pool revision defaults to `1`. When editing the credential inventory or billing in `.env`, increment `GEMINI_DEV_POOL_REVISION` there and update the local record once the changed pool is covered. This revision is maintained with the configuration. The preflight also detects process overrides that would change the credential or billing inputs. It never saves a key or a credential fingerprint.

```powershell
python -m tools.llm_infra.dev_gemini_preflight <requests.lock.json> --requests-sha256 <approved-sha256> --model <approved-model> --dispatch-budget <approved-budget> --output-cap <approved-cap> --dotenv <workspace-dotenv>
```

Use the values from the owner-approved plan. The command verifies the lock and each payload, applies the existing zero-spend and free-model checks, and selects the lowest-numbered eligible credential from the deduplicated pool. It reports only the slot name. It checks known local quota blocks for that choice and stops if blocked. Provider headroom remains unknown unless independently established. Request dashboard, project ID or manual slot details only when required by the approved plan or to resolve a material discrepancy. Preflight sends zero requests.

| Finding | Meaning |
| --- | --- |
| `BLOCKED_OWNER_ATTESTATION` | The internal record is missing, invalid, inactive or stale for the current pool. Reuse the claims that still apply. |
| `BLOCKED_CREDENTIAL_OR_CONFIG` | A local credential, billing, endpoint, model or cost configuration prevented selection. Fix the relevant configuration. |
| `BLOCKED_PLAN` | The approved hash, request package or one-shot budget failed validation. Use the approved artifacts. |
| `BLOCKED_LOCAL_QUOTA` | The selected credential's scope has a known cooldown. Close or defer the run per its plan. |
| Provider rejection | A dispatched request received an actual provider refusal. Record the sanitized category and stop the run on access, billing, quota or terms rejection. |
| Execution environment restriction | The agent environment or provider's applicable usage terms prevent dispatch. Record this separately from local declarations and configuration. |

`PASSED_OFFLINE` describes only project checks. The report always marks provider contact and environment verification separately. An authorized live runner must independently satisfy provider terms and execution policy, including any stricter plan requirement. Pin the selected credential for the entire run. Reserve each scene once before its physical dispatch, count all attempts, and stop on transport failure or provider refusal. Record remaining scenes as not dispatched according to the plan. Sending a smoke request, retrying, invoking LLM repair, switching credentials and falling back are outside the one-shot budget. Lock predictions before giving a scorer access to gold.

When an approved internal preflight changes for a locked run, add a revision record with the parent lock hash and the changed rule. Keep the original lock, request payloads, scorer, criteria and denominators. Carry forward all unchanged conditions. An offline preflight result cannot supersede an approved plan or clear a provider or environment restriction.

## Task map

These rows supplement the required steps. Search long references by decision ID, module or test name.

| Task | Start here |
|---|---|
| Read-only audit | Scope, [protected paths](../../tools/ci/policy/protected_paths.txt), relevant decision and callers. Distinguish checkout HEAD from the requested revision. |
| Docs or agent guidance | [Gate commands](QUALITY_GATES.md), linked sources and actual entry points. Check [authority](#authority) before protected edits. |
| Studio UI or library | [UX standard](../product/UX_DESIGN_STANDARD.md), [server](../../tools/script_workspace/server.py), [actions](../../tools/script_workspace/workspace.py), [browser smoke](../../tests/script_workspace/browser_smoke.mjs). Use synthetic data. |
| Story stages | [Semantic invariants](STORY_SEMANTIC_INVARIANTS.md) for affected stages and [pipeline](../../tools/story_pipeline/run_pipeline.py). Follow [recap review](RECAP_REGRESSION_REVIEW.md) for recap regressions, listening trials and model comparisons. |
| Providers or approved Gemini DEV | [Routing](../../tools/llm_infra/routing_policy.py) and applicable provider decision. For approved one-shot DEV, follow [preflight](#gemini-dev-preflight). |
| Research or frozen work | Decision, versioned contract, specific protocol and lock. For M9 use the [gate protocol](../research/m9/M9_SCRIPT_QUALITY_GATE_PROTOCOL_V0.md), DEC-033 and DEC-043. |
| CI failure or PR review | [Gate diagnostics](QUALITY_GATES.md), [review checklist](PR_REVIEW_CHECKLIST.md), relevant suite and base-to-head diff. |
