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
