# Studio Story Intelligence contract v1

Product integration of accepted offline adapters, not research qualification. Owner scope:
[Phase 10](STUDIO_PHASE10_INTELLIGENCE_V1.md). DEC-009 and DEC-048 remain unchanged.
M4 extractor/model remains unselected, M5 a prototype, M6 the accepted Brief lexical
baseline, and M9 paused/formally unevaluated. No new extraction, graph, embedding,
model, provider, default generation behavior or production automation is introduced.

## Artifact identity and provenance

An import is a Chapter Story Brief v0 or the existing `story_memory/v0` wrapper.
The frozen schema validates Brief structure; deterministic checks additionally
validate local character/event IDs, participant references and evidence locators.
The owner selects a story, source collection/edition/stream, exact immutable source
revision, and **original or prepared bytes**. These are separate representations.
The M3 adapter is called with precisely those bytes and existing canonical document
ID, language, stream and chapter identity. No byte replacement or locator remapping.

`source_version` means SHA-256 of the exact source bytes supplied to M3, as used
by `StoryMemory`. It is neither the Brief content hash, producer setup
`brief_fingerprint`, corpus fingerprint nor preparation fingerprint. All remain
separate fields. Optional declared story/stream/document/language must agree.
Quotes must resolve within their cited passages using the existing whitespace
normalization check. A resolved locator proves neither semantic correctness nor
that a provider actually used that input. `generation_input_usage_verified=false`
records this limit explicitly. Producer and setup declarations remain imported claims.

Absent source revision or source_version means **unverified** quarantine. Such
artifacts retain their exact bytes and metadata but cannot enter timeline, corpus,
recap, evidence package or new task. Incorrect supplied hashes/bindings are rejected,
not downgraded. Unknown wrapper extensions are rejected rather than accidentally
delivering information with unspecified scope. Bare Brief provenance is optional
and must come from original metadata, not a reconstructed guess.

Import preview binds bytes, chapter, collection metadata, representation, source
revision, provenance and duplicate disposition. Apply recalculates under the same
transaction and rejects stale confirmation. Exact filename+byte+normalized-binding reimports
reuse the artifact ID; distinct snapshots are independent. CH/E identifiers have
meaning only inside one artifact. One revision per chapter must be selected
explicitly for a view/retrieval; no latest-wins or alias-based identity merging.

## Cutoff and interpretation

Story and chapter/status metadata are checked **before** artifact text is loaded,
rendered, indexed, counted, ranked, expanded or delivered. Source collection must
match. Future artifacts are omitted without reporting their IDs or contents.
Unknown source bindings are excluded. Scoped Character Workspace records use its
whole-record first/known-through policy. Manual reviews are append-only snapshots
with `known_through`; earlier views select the last review within cutoff. A later
review cannot be edited at an earlier cutoff, and optimistic revisions reject stale
writes. Future-only review revisions and future characters do not change earlier
context fingerprints. No per-field temporal history is inferred.

These are declared chapter boundaries, not a semantic spoiler classifier: a
producer can hallucinate or incorrectly include future information inside a Brief
claimed to describe an earlier chapter. The owner must inspect it. Original raw
artifacts with unknown provenance remain excluded instead of claiming verification.

Timeline items retain artifact-qualified references, chapter, narration order,
EXPLICIT/REPORTED/APPEARANCE/UNKNOWN labels and original passage evidence.
Chapter/narration order is **not** reconstructed story-time chronology. Character
facts and relationship observations retain successive states. Character identity
mapping is manual to eligible Character Workspace IDs; matching aliases never merge
identities. No canonical facts/names/pronouns or live pipeline memory are written.
Callback/open-thread/possible-foreshadowing tags and disputed/needs-check/reviewed
states are owner annotations, not automatic causal or semantic findings.

## Reuse and bounded retrieval

`memory_v0.as_of` and `relationship_timeline` supply cutoff and relationship
projection. `build_roster` and `recap_context` are intentionally not called because
their alias merging/latest-state behavior cannot preserve explicit product identity
and historical observations. Recap is a labelled selection of imported chapter
summaries, ending states and unknowns. Existing Character Workspace glossary and
Workbench source context remain the active product naming/source authorities.

`brief_retrieval_v1` builds the corpus at the **exact** cutoff before computing
statistics and BM25. It requires one verified Brief for every chapter 1..cutoff;
gaps are refused, never fabricated or filled with a broader corpus. Existing entity
dossier is an alternate deterministic selection without numeric rank/score. Lexical
cross-language limits remain visible. Evidence is expanded only from pinned M3
passages. Passage and character budgets omit whole passages with explicit reasons;
an item missing any cited passage is labelled incomplete.
`adaptive_evidence_v1.assess_evidence_completeness` supplies advisory status/flags
with lexical inputs only. No adaptive/dense ranker, embeddings, synthetic confidence
or semantic-truth score is enabled.

Bounds: 25 JSON / 6 MiB per import, 2 MiB per file; 1,000 explicitly selected
artifacts, 6 MiB normalized memory and 32 MiB selected source text; 1,000 rendered
items per Brief; catalogue/timeline/history pages of 50; top-k 50, 100 passages,
200,000 evidence characters. Responses/packages above 8 MiB fail actionably.
Catalogue returns the most recent 50 saved packages and 100 saved Direct templates.
Reduce scope or query budgets when a limit is reached; no silent text truncation.
Synthetic acceptance covers 327 chapters with adversarial future-only terms,
aliases, relationships, queries and exact ranking/statistics comparisons.

## Immutable context and optional offline task

`STUDIO_EVIDENCE_PACKAGE/v1` ZIP contains `context.json`, exact imported
`memory/<artifact-id>.json` members and `manifest.json` with byte lengths/SHA-256.
Both full uncompressed inventory including manifest and ZIP must fit 8 MiB before
confirmation and persistence. Archive is saved, not reconstructed from current
state. Current full episode source, historical recap, retrieved source evidence,
configuration, budgets, epistemic labels, collection/source/memory hashes, visible
reviews and owner notes stay distinct. Saved package downloads are byte-identical
after later source/memory/review changes. Stale previews are rejected.

Including current episode source requires the exact saved source-selection revision,
full current chapters, matching collection and cutoff equal to episode end. This
reuses Workbench context/glossary rules. Independent memory-only packages cannot be
attached to an episode. An optional **new Direct Writer run** requires an explicitly
owner-reviewed selection and exact current episode scope. A supplemental binding
includes saved package ID/hash; current sources remain full and separate. Existing
default templates/prompts and previously prepared runs remain unchanged. Complete
Workbench input/prompt/manifest size validation runs before saving. No provider is
called and no script is automatically rewritten, promoted or pinned for production.

### Review follow-up: overlapping revisions and package transitions

Before episode-bound package preview/confirmation or new task preparation/confirmation,
every selected memory binding overlapping a current **or historical** source-manifest
document must agree on story, collection, chapter, canonical document ID and source
revision ID. Its source-version hash is checked against that revision's **declared
representation**: original SHA for original bindings, prepared SHA for prepared.
Same revision with different original/prepared hashes is legitimate. Different
revisions are conflicting even if their bytes happen to match. Failure identifies
the chapter, both revisions/documents and source role, before any package/run insert.
No Brief is rebound or regenerated. Standalone inspection and historical downloads
remain available. Older inconsistent packages can be read/downloaded but cannot
authorize a new episode task. Existing runs and archives are never changed.

Public retrieval evidence/omissions use a qualified `source:<sha256>` locator ID;
the numeric chapter/paragraph value is retained as a **label**, not an identity.
Each locator binds story, collection, chapter, document, revision, representation,
exact source-byte SHA and canonical passage reference. Result references use these
qualified IDs. Current/historical source text remains the existing prepared form,
with a separate `current_source_locators` inventory. Original and prepared passage
labels can coincide while referring to different text/layouts; equality of labels
never establishes passage equivalence. The baseline still receives its original
positional IDs internally; ranking/statistics are unchanged. Older compatible v1
packages are qualified only in the newly prepared task snapshot, leaving their saved
payload/archive untouched. The format remains v1 with qualified IDs on new snapshots
and readable legacy positional fields on historical snapshots; schema remains v8.

The UI commits package ID/hash, full displayed payload and selector together after
one successful read/create response. Create returns the saved payload, avoiding a
fallible follow-up read between saving and display. Switching packages invalidates
the task preview/prompt and clears the displayed run reference; existing runs stay
in Workbench history. Cancellation or failed reads/creates retain the previous
committed selector, payload, task preview and write target. A committed package
remains an option even outside the latest catalogue page.

Task preview/confirmation requires `committed_package: {id, sha256}`. The server
checks it against the exact saved package before preparing/saving a run; the UI also
checks the preview binding, displayed payload and selected control against the
committed package. Re-enabling an old button or reusing A's token while displaying
B cannot insert a run. Meaningful query/budget/artifact/note/review edits and observed
saved-source-selection changes reset the owner-reviewed checkbox. A fresh preview
whose evidence snapshot differs from the previous one also resets its flag/token
to unreviewed, including changes made in another window. Successful package
transitions reset it for the next prospective package. The flag stored in an existing
package remains immutable and separate from this prospective-input control. Other
workspace forms, selected files and drafts are not reconstructed.

## Schema v8 compatibility boundary

Three append-only tables (`memory_artifacts`, `memory_reviews`, `memory_contexts`)
keep new product data separate from frozen artifacts and existing story metadata.
Older tables are unchanged. Schema v7 and supported earlier libraries refuse normal
opening until explicit `--migrate`. Stop **all** older workspace processes before
migration and never reopen an upgraded library with older code.

The existing migration obtains a write lock, validates the database, makes a
consistent SQLite backup, then creates the new tables and advances `user_version`
inside one transaction. Abrupt interruption before table completion or COMMIT
retains v7 and all previous rows; the consistent backup is independently readable.
Future/unrelated schemas are rejected. The reviewed Phase 9 loader refuses v8
without modifying bytes. Synthetic tests preserve all previous tables, BLOB inputs,
versions/lineage/restores, production pins, characters, Workbench runs/reviews,
handoffs and immutable Quality reports. Migration of an actual owner library needs
separate explicit approval; none was opened or migrated for implementation.
