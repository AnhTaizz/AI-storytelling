# Studio Quality Center · rules and storage v1

Product acceptance specification, 2026-12-08. Implements the owner task in
[Phase 9](STUDIO_PHASE9_QUALITY_CENTER_V1.md), within [DEC-048](../DECISIONS.md).
These checks are editorial aids, **not** `SCRIPT_QUALITY_CONTRACT/v0` certification,
M1/M9 acceptance, factual verification or a model quality score.

## Inputs, reuse and identities

Inspect one exact saved editorial version or one independent Workbench candidate.
An editorial input uses its canonical Script JSON hash; a candidate uses its original
response byte hash and immutable artifact ID, including invalid/quarantined responses.
Candidate inspection does not promote it into editorial history. Retain unknown
historical input provenance; a newly selected inspection context is never relabelled
as the original generation input.
Reports and critic bindings explicitly distinguish `saved_selection_for_inspection`,
`pinned_workbench_context` and `unavailable` context origins; none verifies provider use.

Reuse `workspace.validate`, pipeline `checks.count_words`, `find_artifacts`,
`foreign_script_characters`, `characters.scan` and the deterministic glossary checks,
source revision locators/links and Workbench's exact reviewed-plan output contract.
The historical H6B semantic failure categories inform manual review, not automated
truth assertions. No pipeline/default generation, provider or frozen contract changes.

`STUDIO_QUALITY_RULES/v1` is accompanied by a normalized-LF SHA-256 fingerprint of
the rule module, report service and reused checks/characters/sources/Workbench code.
The immutable `STUDIO_QUALITY_REPORT/v1` snapshot pins configuration, exact target,
chapter scope, eligible glossary, available source evidence, rule revision/fingerprint
and observed editorial head/source-selection/character revisions.

Editorial reports also pin `observed.source_links_fingerprint`: a canonical SHA-256
of the exact inspected version's ordered source-link rows, including notes, locator,
resolved/unresolved state, scope and resolved passage content/hash. Additions or note/
locator/resolution changes make that report stale without changing the head or saved
source-selection revision. Links for another editorial version do not affect it.
Candidate reports do not observe editorial links. An older editorial report lacking
this fingerprint is explicitly unverified/stale for source links and must be inspected
again before preparing a new critic run. Existing payloads/hashes/evidence are never
backfilled or rewritten. Reading/exporting historical reports remains available.

Each finding records rule, revision, severity, confidence, zero-based section,
Unicode code-point offsets, exact excerpt, full-section SHA-256 and detection evidence.
Its stable identity includes target, rules and location. Cross-report matching requires
the same scope, rules fingerprint and unique matching rule/evidence/full-section hash
and offsets in both reports. A repeated identical section is ambiguous. Manual states
never transfer, even on a unique match; previous status is reference-only.

## Rules

| Rule | Condition and limits | Interpretation |
| --- | --- | --- |
| `schema` | Existing Script validator fails | Deterministic structural error |
| `empty_section` | Empty/whitespace narration | Deterministic error |
| `target_length` | Count outside explicitly supplied inclusive min/max | Deterministic target violation; unknown target stays unknown |
| `section_length` | Default fewer than 8 or more than 700 units; adjustable | Heuristic warning |
| `technical_artifact` | Existing instruction/format marker check | Heuristic: quotations can be intentional |
| `unexpected_script` | Existing language-system check, excluding eligible known names | Heuristic: Japanese names/quotes are not automatically errors |
| `terminology` | Case-insensitive whole-word occurrence of an owner-declared term | Deterministic declared naming policy; not a canonical fact |
| `repeated_sentence` | At least five Unicode word tokens; NFC/case/spacing/punctuation normalized match | Heuristic: intentional refrain is possible |
| `near_duplicate` | At least ten tokens; word-trigram set Jaccard ≥0.85 | Heuristic; last 16 entries per trigram, at most 50 candidates per sentence |
| `repeated_transition` | Four sentence-initial uses per section of thế nhưng / lúc này / thế là / và rồi / không chỉ vậy | Heuristic |
| `repetitive_vocabulary` | Token length ≥6, ≥12 occurrences, ≥6% of narration units; Vietnamese stop list; top eight | Heuristic frequency warning |
| `character_*` | Existing scoped glossary/alias/pronoun checks | Owner-confirmed name policy is deterministic; inferred/unconfirmed names and pronouns remain heuristic |
| `reviewed_plan_contract` | Existing exact pinned plan's beat IDs/order or requested format fails | Deterministic contract violation; TXT beat alignment remains unverifiable |
| `source_reference` | Locator unresolved, future or unverified scope | Deterministic mechanical reference error, not semantic fidelity |
| `reference_unavailable` | No exact-version section links | Unavailable evidence; no accuracy inference |
| `reference_coverage` | Some sections lack a resolvable historical/current link | Heuristic mechanical coverage count; never factual accuracy |

Narration counts reuse the shared whitespace-based implementation unchanged. Duration
is an estimate at a configurable rate (provisional 220 units/minute). Count all sections;
inspect at most the first 500 sections in detail and 4,000 qualifying sentences for
repetition. Return at most 500 findings and explicitly label limited inspection. Reports,
contexts and critic packages retain the existing 8 MiB bound. Catalogue lists the latest
200 versions/candidates/reports; saved history is not deleted. At most 50 terminology
rules; thresholds ≤100,000; manual review ≤2 MiB with each text field ≤4,000 characters.
These bounded deterministic rules do not establish completeness or narrative quality.

## Manual semantics and offline critic

Manual issue states: unresolved, confirmed, dismissed, fixed. Fixed records an owner's
judgment and does not mutate or certify the inspected text. Every new inspection starts
unresolved. Nine semantic dimensions require human source reading: fidelity, retention,
chronology/causality, motivation/emotion, spoilers, Vietnamese, pacing, engagement and
unnecessary repetition/commentary. Each stores state, evidence, observation, proposed edit.
Optimistic review revisions prevent overwriting concurrent notes; dirty browser forms
retain their original revision during refresh.

Source/glossary snapshots obey whole-record character cutoffs and existing source-scope
rules. Future/unverified/unresolved link text and notes are omitted, while its mechanical
failure is visible. A candidate without original context remains unknown; explicit saved
context can be pinned as **inspection** evidence only. A critic task requires readable
Script and a matching context, plus a current report. It pins the exact report hash,
target/hash, glossary, findings, saved manual notes, source revisions, chapter scope and
versioned Workbench review template. Prompt data is separated from instructions.

Imported JSON must be exactly:

```json
{
  "format": "STUDIO_QUALITY_CRITIQUE/v1",
  "report_id": "exact saved report ID",
  "target_sha256": "exact inspected input hash",
  "observations": [{
    "section": 0,
    "excerpt": "literal substring of this exact section",
    "category": "fidelity",
    "observation": "advisory observation",
    "evidence": "user-supplied evidence, unverified",
    "proposed_edit": "manual suggestion"
  }]
}
```

Categories are the nine semantic keys above. No additional keys; at most 100
observations; each text ≤4,000 characters. Invalid critiques remain quarantined with
original bytes in Workbench. All critiques stay advisory, including valid JSON and
plausible source assertions. No imported comment resolves an issue or edits a script.
The report view/export includes up to 25 associated critiques (latest 200 assessments
searched); exceeding the bound explicitly refuses export, never silently truncates.

Critic preview **and** confirmation use Workbench's shared export-inventory builder
before inserting a run. The exact 8 MiB limit counts the UTF-8 bytes of the complete
serialized `input.json` snapshot (including its embedded prompt and full template),
the separately exported `prompt.txt`, and the actual `manifest.json` with member
checksums/provenance. It is an uncompressed member-inventory limit, not a compressed
ZIP-size estimate. A prospective UUID has the same fixed 32-character width as the
saved run, so manifest-size validation matches the actual export. No content is
truncated. Oversize requests instruct the owner in Vietnamese to reduce context,
notes or instruction length and preview again; no unusable run is persisted.
Schema remains v7. Existing Workbench package format and member bytes are unchanged.

## Migration and failure recovery

Schema **v7** adds only `quality_reports` and `quality_reviews`, an index and immutable
report update/delete triggers. Reports belong outside mutable story metadata and have
their own compatibility boundary: Phase 8 must refuse v7 instead of silently ignoring
quality history. Opening v6 or earlier without explicit `--migrate` refuses unchanged.
Stop every older server before approving migration; older processes must not reopen
upgraded libraries. Existing lock, consistent SQLite backup and transactional migration
are retained. The v6 path adds the two tables only; v0/v2–v5 reuse earlier migrations.
Failure before commit rolls back; the uniquely named backup stays recoverable. No owner
or Phase 6 acceptance database was opened or migrated during implementation.

Synthetic tests compare every old row/BLOB before/after migration, including original
response bytes, source provenance, characters, pronunciation, script lineage, review,
handoff ZIPs and production pins. Abrupt process exit during DDL and before commit
preserves the original data. The accepted Phase 8 loader at `56941e7` refuses v7 without
byte changes. Unrelated/future schemas and missing consent remain rejected.

## Synthetic acceptance evidence

See [the measured fixture output](../guides/script-workspace/phase9/synthetic-evidence.json)
and `tests/script_workspace/test_quality*.py`. Nine defect fixtures each assert its
expected rule; two clean negative controls assert zero findings. A deliberate refrain
and Japanese quotation produce two known false positives, both heuristic. This is a
small fixed software acceptance set, not research, precision/recall, or an accuracy claim.
Unicode offsets, Japanese known names, alias/pronoun checks, 13,200 narration units
(60 minutes at 220), caps, unknown scope, exact candidate/plan provenance and old/new
reports are covered. Browser acceptance verifies actual downloads, source navigation,
failed/cancelled transitions, concurrent review edits and drafts/files/preview retention.

PR #72 review follow-up (2026-12-08): the expanded focused backend set passed all
10 tests; the complete retained Phase 1–9 browser flow and six migration modes passed.
Both repository gates passed (1,532 entries, including the existing nine declared
optional-ML/private-fixture gates; 87 workspace tests passed). F1 tests retain exact
stored report bytes and exercise added links, note updates, locator/resolution changes,
unrelated-version isolation and legacy reports. F2 tests download real critic ZIPs,
independently verify every member hash/length, accept an inventory above 98% of 8 MiB
and reject an oversize inventory previously admitted by the old estimate with zero
run writes. The first coverage attempt exceeded Windows MAX_PATH in the test-cache
prefix; the complete gate passed after rerunning with a shorter cache path and
unchanged assertions. The PR records committed-HEAD coverage and CI for the fix.
