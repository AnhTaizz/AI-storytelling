# Windows repository reliability

Owner-authorized scope, 2026-12-14. Base 862950502b6abe644dd4ab430ce1e122ac566a11.
DEC-049 permits only the evidenced EOL and encoding changes. DEC-009, DEC-048,
locked M9, frozen contracts and owner libraries remain unchanged.

## Root causes and changes

- tools/ci/config.py used locale-dependent subprocess text decoding. Under CP1252,
  UTF-8 Git diffs were corrupted or caused a decoder thread failure and None stdout.
  Capture bytes, decode UTF-8 strictly in the caller, retain decoded Git failures,
  and chain a clear RuntimeError for invalid UTF-8. No replacement/ignored bytes.
- Studio printed Vietnamese startup/status text to CP1252 pipes. NUL can even
  report isatty=true on Windows while retaining CP1252. Configure reconfigurable
  stdout/stderr as strict UTF-8 at the CLI boundary, independent of isatty.
  Keep embedded StringIO behavior, messages, schema and database
  initialization/port-reservation ordering.
- Implicit CRLF checkout conversion changed raw hashes while Git blobs stayed intact.
  .gitattributes names exactly 110 audited paths, 108 LF and two existing CRLF.
  There is no repository-wide text rule. Unrelated text retains its normal Git EOL.

## EOL audit and integrity

The allowlist is the union of 64 FV2/FV3 public dependencies and exact P4R6/P4R7
composition inputs, 40 bindings traversed from the M1/M2/M3 freeze records and M4
snapshot V1/V2, the five tracked sample chapters, and ten synthetic DEV JSONL files.
Overlapping paths are deduplicated. No private/sealed package was opened.

Each selected representation was verified against its existing public expected digest
or unchanged reference checkout. The two CRLF paths remain
schemas/story_extraction/story_extraction_draft_v1.schema.json and
tools/story_extraction/draft_compiler_v1.py. No source/fixture/manifest/lock blob
is edited or renormalized. The append-only decision authorizes changes only to the
gate configuration and EOL declarations, not frozen research content.

## Regression coverage

Existing test methods are extended, so the valid tests/TEST_CATALOG.md is unchanged.

- Git diff containing Vietnamese/Japanese under simulated CP1252, invalid UTF-8 in
  either pipe, readable nonzero-exit stderr, and the existing check=False behavior.
- Temporary Git index checkout with core.autocrlf=false and true, verifying LF
  hash-sensitive representatives, historical CRLF exceptions and unrelated text.
- CP1252 TextIOWrapper startup/shutdown and parser errors (including isatty=true), plus real CLI pipes
  with PYTHONUTF8=0 and PYTHONIOENCODING=cp1252:strict, using synthetic libraries.
  Existing tests retain open/create/migration, original bytes and port safeguards.

Before implementation the three focused regressions failed with mojibake, CRLF
byte drift and UnicodeEncodeError. Original diagnostic logs remain untouched.

## Test-count reconciliation

Historical passing logs ran 1,553 tests. The failing clean-main checkout ran 1,405.
All nine environment gates match. No tests were deleted or discovery narrowed.

| Suite | Passing | Failing | Suppressed execution |
| --- | ---: | ---: | --- |
| model_bench | 30 | 16 | PlanningTests 3 and RunnerTests 11 fail in setUpClass |
| story_pipeline | 157 | 40 | 123 tests replaced by six import-error placeholders, net 117 |
| story_retrieval | 39 | 22 | RetrievalV0Tests setup suppresses 17 tests |

14 + 117 + 17 = 148, exactly 1553 - 1405. All affected setup/import errors
report byte-hash mismatch after CRLF conversion. The pipeline module counts are
brief_check 6, episode_brief 4, evidence_pack 13, experiment_a 11, run_story 17,
story_pipeline_v0 72. The catalog also lists a top-level test_profile helper that
unittest does not discover; it must not be counted as a runtime test.

The older research worktree's separate CATALOG_STALE came from four Git-ignored
local manga test files adding 18 AST-discovered functions. They are absent from clean
main; regenerating its valid catalog would not fix the checkout or encoding defects.

## Verification

Final gate results, changed-line coverage, clean checkout byte audit and independent
review are recorded in the PR and its exact-head CI. No inference or owner database
migration is part of this change. Local diagnostics and historical failed narration
remain private and unmodified.
