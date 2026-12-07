# Studio Phase 7 — Batch Operations & Story Bootstrap

Owner scope, 2026-12-07. Base: `f88f4af9d2b91993c1092a7d7f1db226264b42f0`.
Phase 6 technical review and merge are complete. The owner postponed manual MVP
acceptance due to exams and explicitly authorized this development phase.
Acceptance remains pending; no agent may record it for the owner. The pinned
Phase 6 acceptance checkout, library, inputs and running environment stay untouched.

## Required behavior

- Guided initialization previews a new canonical story ID, editable display
  metadata, first season and source collection before creating them atomically.
- Large TXT imports preview explicit chapter numbers, immutable revision status,
  hashes and duplicates. Requests contain at most 25 chapters and 6 MiB decoded
  source; the client groups smaller batches. Completed batches survive interruption.
  After reopening, reselect the same files and preview again: existing identical
  revisions are skipped. Browser file permissions do not persist source bytes.
  Equal original bytes at different chapter identities produce advisory mapping
  warnings, including matches to saved revisions; they never merge chapter IDs.
- Episode planning proposes contiguous chapter groups, then lets the owner edit
  numbers, titles and ranges before preview/confirmation. An explicit season is
  mandatory. Existing incompatible ranges are never replaced; equivalent ranges
  reuse the episode. No narrative Planner calls are involved.
- JSON/TXT imports require explicit per-file episode mapping and generated/external
  provenance. Preview validates every file and shows the exact parent version.
  Each bounded batch is transactional. Repeated original bytes/name/provenance
  in the same episode reuse the saved import; different episodes remain isolated.
- Batch ZIP export previews explicitly selected saved versions and optional saved
  context selection revisions. It exports exact TXT/Script JSON and context ZIPs
  with a manifest of SHA-256 checksums. A moved source selection, production pin
  when exporting production, or changed export request requires a new preview.
  New drafts do not change explicit immutable version choices. Context delegates
  to the existing chapter-scoped exporter; no future character information leaks.
- Vietnamese controls live inside the existing Studio library. Batch actions use
  independent explicit targets and never reload the current editor to refresh
  metrics. Other drafts, selected files and preview tokens survive. Changing a
  batch target/input invalidates its previews; no pending target is a write target.

## Implementation boundaries

Reuse Python/SQLite v5, the frozen ingestion adapter through existing source
operations, canonical chapter-range validation, immutable script imports, and
saved source-selection export checks. No new schema, dependency, frontend framework
or service. Preview tokens bind requests and relevant saved state; confirmation is
required for mutation. ZIP member paths use numeric IDs, never uploaded names.
Bound export count and uncompressed archive size before returning data.

No owner database is opened/migrated, no research artifact or locked M9 changes.
No LLM/paid API/TTS/GPU calls, production automation, native Voice Studio ZIP
importer, PFS-03 or narrative-generation changes. DEC-009 remains in force.

## Acceptance and verification

Use synthetic fixtures only: 327 Unicode chapters, interrupted/retried batches,
duplicate chapter/path conflicts, repeated imports, multi-story/season isolation,
editable normalized episode scopes, stale previews, transactional failure rollback,
exact parents/original payloads/pins, unsafe paths and independent ZIP checksums.
Browser acceptance covers initialization through chapter and script batches and
exact export, errors/retry and preservation of cross-workspace drafts. Retain every
Phase 1–6 regression and migration mode. Run both repository quality gates and
coverage again on the committed PR branch. Publish Vietnamese instructions and
synthetic screenshots in one new PR; independent review pending, no automatic merge.

Observed synthetic browser verification: 327 UTF-8 chapters imported in 14 batches,
failed-request retry, re-preview with all existing revisions identical, edited
episode scopes, explicit generated/external JSON/TXT mapping, repeated script
imports, stale context rejection, newer-draft stability and real ZIP download with
independent hash checks. Cross-workspace narration, metadata and preview tokens
remain unchanged. Pointer clicks exercise visible wizard/batch controls; no document
overflow at 1366 and 390 pixels. All four synthetic legacy migration-browser modes
passed. Full repository gates and committed-HEAD CI evidence are recorded in the PR.

## PR #70 independent review follow-up (F1–F4)

Reviewed initial HEAD: `1bc4a503b02f0764ea8241b91e20112325554319`.

Script preview/confirmation binds the normalized saved episode scope and labels
unknown scopes. Changing an empty episode's range invalidates its import even
without a parent change. The mapping label displays the actual previewed range.
New imports into nonempty histories require explicit sequential-editorial intent;
independent experimental candidates use separate episode/group identities.

The source batch coordinator retains at most eight bounded, process-local preview
plans, bound to a database, collection identity/language/stream and all collection
provenance metadata. It validates the complete global path/order/extent/hash map
and verifies every bounded byte batch before permitting the first write. The v0
manifest contract is validated with the existing adapter. Exact selected relative
paths and the full manifest's document IDs/orders/stream remain authoritative.
Missing, extra, conflicting or mismatched files cannot partially import a plan.

Verified receipts contain no uploaded source bytes. SQLite revisions remain the
only durable source truth; process restart/plan eviction requires re-preview.
Immutable new-row provenance carries an opaque plan marker, distinguishing own
commits/lost replies from external writes, including equivalent external writes
after a rollback. Reviewed cross-batch duplicate warnings remain stable. Collection
metadata changes are rejected before generating the domain's fresh apply token.
No new schema, infrastructure or migration is introduced.

The exact full original manifest is stored once in a newly committed revision;
subsequent revisions reference that immutable anchor/hash and retain their subset
manifest. Existing provenance is never replaced. Fully identical pre-existing
revisions without the same stored original manifest require a separate collection.
Bounds: 2,000 files/64 MiB, 2 MiB per file/manifest, 25 chapters/3 MiB per planned
batch, inherited maximum chapter extent 10,000. Source plans commit per bounded
batch; already committed prefixes survive later failures. All-or-nothing applies
to full validation before first commit and to batch ZIP export, not to rolling
back previously confirmed source batches.

Episode preview includes internal missing chapters and overlapping scopes across
the target season. Intentional overlap requires explicit reviewed confirmation;
existing scripted scopes/histories/pins remain unchanged. Batch ZIP export never
returns a partial archive when any selected item fails validation.

Verification uses synthetic 327-chapter manifests (including last-batch byte
tampering), original-manifest byte retention, cross-batch duplicates, metadata
staleness, lost responses, interruption/rollback, scope-change zero-write rejection,
independent groups, sequential imports and overlap confirmation. Retain all prior
regressions; report final gates, committed coverage and CI in the existing PR.
