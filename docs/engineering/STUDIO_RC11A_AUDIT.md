# Studio 11A · release-readiness audit

2026-12-08. Technical RC only. [Owner specification](STUDIO_PHASE11A_RELEASE_READINESS_V1.md).
Independent review pending; 11B owner UX acceptance and 11C storytelling evaluation pending.
Baseline: verified Phase 10 merge `12b95d3`; accepted tree/CI are in the
[release notes](../guides/script-workspace/RELEASE_CANDIDATE.md).

## Reproduced findings and bounded fixes

| Severity / area | Reproduction before patch | Fix and regression |
| --- | --- | --- |
| High · missing library | Move synthetic database after startup; `library` request silently creates empty replacement, then `no such table: episodes`. Cover GET also uses create semantics. | Runtime `mode=rw`, cover `mode=ro`. API/cover/exact export return readable503, zero replacement; original path restoration resumes access. `ServerTests.test_missing_runtime_library_returns_readable_errors_without_replacement`. |
| High · startup side effects | Occupy port, run `--create`: library created before bind fails. Same ordering could migrate before port conflict. | Bind loopback before opening/creating/migrating. Busy/invalid port returns actionable parser error, no file/backup, unchanged legacy bytes. `test_startup_reserves_port_before_creating_or_migrating`. |
| High · inconsistent database | Insert version pointing at absent episode with FK enforcement off; schema/quick_check accept it on reopen. | Read-only foreign_key_check before opening/migration; no repair/modification. v0/v7/v8 tests assert original bytes/no backup. `SchemaTests.test_broken_foreign_keys_refused_before_open_or_migration_without_modification`. |
| Shutdown usability | Ctrl+C reaches unhandled serve loop. | Vietnamese stop and listener context cleanup; two clean restarts tested. No signal framework/service. |

No schema change, owner migration, new product feature or dependency.

## Maintainer review coverage and limits

- Storage: traced transactions, immutable version/source/handoff/Workbench/quality/
  memory records, expected revisions and production pins. Retained restore,
  concurrent-write, interrupted-write and stale-preview tests remain intact.
- Migrations: 0/2/3/4/5/6/7 → v8, explicit opt-in, locked consistent backup,
  transactional interruption recovery and older-loader refusal. Added v8 restoration
  inventory across every table/BLOB/lineage/pin/candidate/report/memory package and
  incomplete task; no automatic repair or schema9.
- Navigation/dirty forms: inspected guarded module transitions; retained browser
  failure/cancellation/concurrency cases pass. RC journey uses actual forms/buttons
  for writes and a real server restart for durable state.
- Startup: independent venv installed only the two existing lightweight manifests;
  seven resolved packages locked in `requirements-rc11a.txt`. BOM Windows launcher
  verified, no encoding rewrite needed. UTF-8 console environment documented for
  redirected output. No model/ML stack downloaded.
- Local security: loopback, exact Host/Origin, JSON-only POST, request limits, asset
  allowlist, parameterized SQL, image type/size checks, no-store/nosniff/CSP and
  textContent rendering reviewed. Retained hostile path/origin/ZIP/hash tests.
  No external penetration-test/auth claim; local OS users/processes can access files.
- Large-story/UI: 327 complete manifest-backed chapters, global verification,
  14 bounded commits, identical re-preview; cutoff3 and 30/60-minute narration.
  Actual Tab focus advance, desktop1280×900, laptop1366×768, mobile390×844 without
  document overflow; readable Vietnamese errors and inspected screenshots. Manual
  screen-reader, touch ergonomics and owner UX remain unverified.
- Docs: first install/start/stop/create/open/migrate/backup/restore/update/errors;
  later owner checklist. No auto-update, hidden model download or library replacement.

## Evidence and reproduction

One story `rc-rain`, one season, two episodes. All inputs synthetic; no novel corpus
or provider output. `release_fixture.py` refuses existing destinations;
`release_workflow.mjs` drives the page through19 milestones in a minimal venv.
API reads assert exact persisted data/exports. Test review/approval fields are
**not owner acceptance** or narrative-quality evidence.

Committed [journey](../guides/script-workspace/release-readiness/journey.json),
[context audit](../guides/script-workspace/release-readiness/context-audit.json),
[recovery inventory](../guides/script-workspace/release-readiness/recovery.json) and
screenshots. SQLite/materials/ZIPs stay outside the development worktree. A separate
v8 recovery unit test populates memory/quality reviews and checks all rows after
restoration. Seven browser migration modes retain prior source/character/quality/
Workbench/production state. See [RC guide](../guides/script-workspace/RELEASE_CANDIDATE.md).

## Measured performance

Windows11 build26300, Python3.14.2 AMD64, Node24.13.0, Edge158.0.4370.61, local SQLite.
One warm observation per operation, not p95/SLA/hardware comparison. UI timings include
CDP/request/render/readiness polling (~100ms granularity); restart is process launch
to listening. Repository checks ran concurrently: this is not an isolated benchmark.

Unchanged whitespace counter: **6,602 / 13,202 units**, provisional220 units/minute:
**30m01s / 60m01s estimated**, not actual audio. Narration repeats deliberately to
stress size/repetition checks. Source chapters are short Vietnamese synthetic scenes
supporting Minh/Lan memory fragments, with test cutoff markers, not full novel chapters.
These tests do not establish long-form fidelity or narrative quality.

| Operation | Observed ms |
| --- | ---: |
| 327-chapter complete manifest preview | 6,219.82 |
| 327-chapter bounded apply | 8,787.47 |
| cutoff retrieval | 120.56 |
| evidence-package preview | 241.61 |
| evidence-package create | 125.55 |
| compare 30/60-minute candidates | 130.79 |
| library browse and open 60-minute script | 189.81 |
| quality inspection 60-minute narration | 614.95 |
| save 60-minute script revision | 966.99 |
| exact-version TXT/JSON export | 65.34 |
| handoff ZIP create | 114.08 |
| server restart to listening (327 chapters) | 654.29 |

No measured bottleneck justified algorithm changes. Owner should assess scrolling
with real material during11B; no speculative optimization was applied.

## Context/prompt efficiency

Actual saved run/package, existing canonical serializer: sorted keys, indent2,
UTF-8/LF/final newline. Components below serialize independently; rows **overlap
and are not additive**. No token/cost estimates are asserted.

| Component | UTF-8 bytes | Unicode characters |
| --- | ---: | ---: |
| current full source text | 395 | 329 |
| historical full source text | 197 | 164 |
| current source with manifest | 11,265 | 11,154 |
| historical recap | 285 | 265 |
| retrieved evidence and results | 16,159 | 16,018 |
| glossary | 465 | 463 |
| editorial instructions | 827 | 624 |
| audit observed including complete memory records | 12,914 | 12,684 |
| locator metadata | 7,725 | 7,725 |
| owner notes | 0 | 0 |
| complete memory records | 9,930 | 9,708 |
| prompt | 43,664 | 42,862 |
| input snapshot | 104,060 | 102,461 |
| evidence payload | 51,702 | 51,198 |

Actual prompt split **is additive**: base 3,821 + separator
113 + supplemental JSON/newline
39,730 = **43,664 bytes**.
Supplemental context dominates this short-source example; its ratio is not a real-novel
estimate. Chapter1 summary appears twice: historical recap and full observed record.
Complete imported memory snapshots are embedded even where only selected evidence
helps generation. Source text and locators recur in manifests, provenance and retrieval.

Actual run export inventory: input.json 104,060 +
prompt.txt 43,664 +
manifest.json 732 =
**148,456 uncompressed bytes**. input.json embeds prompt, then
prompt.txt exports it again intentionally for interchange. Transport duplication differs
from one generation prompt. Original Briefs remain independent audit members in memory
ZIP. Downloaded Workbench/evidence/handoff member hashes were independently verified.

Later controlled experiment proposal, **not implemented**: derive a versioned generation
projection retaining exact IDs, representation/hash-qualified evidence, selected recap
and owner notes while keeping full imported records in audit-only members. Compare
full/compact observed records with identical source/cutoff/evidence/instructions and
measure factual/narrative regressions before a default change. Also test source text/
locator deduplication without equating positional labels across representations.
No evidence removed and no prompt/default changed for size in11A.

## Deferred11C roadmap · no execution here

| Later question | Needed evidence |
| --- | --- |
| Experiment A/B continuation | Separate owner-authorized provider/model/budget plan; exact original inputs, independent candidates, blind semantic review. |
| Direct Writer versus Planner | Same source/cutoff/target, reviewed plan, independent outputs; actual fidelity and narrative assessment. |
| Historical memory/retrieval ablation | Exact revisions, cutoff-first isolation/equal budgets; missing context, contradictions and flow. |
| Context efficiency | Full/compact projection, bytes/chars (tokens only with named estimator), evidence sufficiency/quality tradeoffs. |
| Long-form fidelity/narrative quality | Real30/60-minute scripts with source-aligned human review; synthetic throughput cannot establish this. |
| Formal M9 resumption | Explicit authorization and existing locked protocol/gates; product manual approval is not formal evaluation. |

M4 extractor/model **not selected**, M5 **prototype**, M6 **accepted retrieval baseline**,
M9 **paused/formally unevaluated**. DEC-009/048, locks and frozen contracts unchanged.
Nine unavailable environment gates remain gated. No inference, paid API, TTS,
GPU/model download, Voice/video work or new research run.

## Regression record

### Review follow-up F1 · explicit initialization intent

The reviewed `8482f25` CLI guard could race with removal/creation before Workspace
initialization. Open is now the default at both Workspace and schema boundaries;
`create=True` is explicit and mutually exclusive with migration. Creation reserves
the destination with exclusive file creation through commit, refuses existing files
and never removes interrupted files. Existing initialization and migration writer/
backup-reader connections use SQLite `mode=ro/rw`; backup targets are also exclusive.
Port reservation still precedes database writes. Schema v8 and migration transactions,
consistent snapshots and foreign-key validation remain unchanged.

Deterministic cases in the existing server/schema tests cover removed open/migrate
paths after CLI validation, a newly appeared creation destination with unchanged
bytes, concurrent creation with one winner, disappearance before migration's writer,
failure before its backup reader with zero misleading backups, and ordinary creation/
open/approved migration. Fresh test fixtures explicitly create; reopen calls retain
open intent. No internal implicit-create compatibility path is introduced.

The original RC and its measured evidence below remain historical. The F1 candidate
uses a separate checkout, venv, demo library and launcher; current verification is
recorded in PR #74 and its local manifest. Owner acceptance and production approval
remain pending.

Focused regressions: **server8/schema12 pass**. The unmodified retained browser
acceptance, all seven migration modes and connected19-step journey pass serially.
Initial concurrent Edge runs failed to finish loading page scripts; no assertions or
timeouts were weakened. New [journey](../guides/script-workspace/release-readiness/f1/journey.json),
[context](../guides/script-workspace/release-readiness/f1/context-audit.json) and
[recovery](../guides/script-workspace/release-readiness/f1/recovery.json) evidence is
separate from the original reviewed evidence. Repository/committed-HEAD gate and exact
GitHub CI results are recorded in the updated PR and new pinned RC manifest.

Final normal and coverage repository gates pass with **107 Studio tests**. The
combined staged Phase11A diff against `origin/main` has **100% coverage of45 changed
executable lines**. Ten Source/Studio setup errors in initial full runs were resolved
by explicit fixture creation; their source8/studio2 targeted tests and final full
reruns pass. No production fallback, assertion weakening or new environment gate was added.

### Original reviewed revision evidence

Both required pre-commit commands passed across14 suites (1,549 reported cases,
including9 declared unavailable environment gates):

```text
python -m tools.ci.check
python -m tools.ci.check --coverage --base origin/main
```

Since the standard diff query reads committed HEAD, the staged production diff was
also checked against the collected coverage: **93.8%,30/32 changed executable lines**.
Committed-HEAD gate and exact GitHub run are recorded in the PR/local RC manifest.
Initial run caught a stale catalog while the last test was being added; regenerated
catalog and final reruns pass. No threshold, test assertion or environment gate changed.

Focused backend: server7/schema10/migration-recovery2 tests pass. Full retained
`node tests/script_workspace/browser_smoke.mjs` and separate `WORKSPACE_MIGRATION=1..7`
runs pass. New connected run uses `WORKSPACE_RELEASE_ROOT` as documented in the RC
guide; all19 milestones, exact exports, original327 chapter hashes and consistent
backup/restore pass. Independent archive member hash checks:20 (including repeated
downloads of the same package). Fresh minimal environment `pip check` passes.
