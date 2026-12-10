# Storytelling MCP Bridge · proposed v1

Status: specification for a **separate reviewed PR**, 2026-12-10. Not implemented,
connected, deployed or authorized to expose a library. This UX PR preserves schema
v8 and the loopback-only Studio server. No model execution is part of this spec.

## Inspected starting state

Tracked `tools/` and text documentation contain no Studio MCP bridge/server.
The available service is `tools.script_workspace.server`: loopback HTTP, Host/Origin
validation, local files/SQLite, manual offline Workbench. Existing capabilities to
reuse are `workbench.scope/public/context/import_output/output_contract`, source
revision/locator operations, `intelligence_context.inspect/reconcile_sources`, scoped
character/glossary checks and Quality Center rules. The new `studio_context` is a
read-only presentation adapter, not an MCP endpoint or pending-task queue.

## Current official connection requirements

Checked on 2026-12-10:

- [OpenAI custom MCP server guide](https://developers.openai.com/api/docs/guides/custom-mcp-server)
  describes ChatGPT Web custom plugins, tool annotations, authentication and
  confirmation. Account/workspace policy applies; do not assume this owner account
  can add a server. There is no completed connection test here.
- [Connect and test](https://developers.openai.com/plugins/deploy/connect-chatgpt)
  documents public HTTPS or **Secure MCP Tunnel** for a private server. Prefer the
  latter for a local library; keep manual export/import if unavailable. A regular
  HTTPS tunnel needs separate explicit exposure approval and an authenticated bridge.
- [OpenAI authentication](https://developers.openai.com/plugins/build/auth) describes
  OAuth 2.1 resource-server verification, discovery, PKCE and client registration
  options. Use a real server-issued access token; never ChatGPT browser cookies,
  account session tokens, copied provider credentials or a made-up API-key workaround.
- [MCP authorization, 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)
  is the stable specification reached through `latest` on this date. Negotiate/test
  the actual ChatGPT-supported transport/version in the implementation PR; do not
  claim that a specification version alone proves client interoperability.

The optional bridge is a narrow adapter, not a proxy to unsupported provider/Web
automation. It must not forward the entire Studio HTTP service through a tunnel.
Do not install tunnel software, create credentials, publish an endpoint or transmit
novel content without the separately authorized connection test.

## Read-only first

The first implementation exposes only read tools, `readOnlyHint: true`, no sampling,
generation, filesystem browsing, arbitrary SQL/URLs, promotion, production or export
mutation. All tools require a grant identifying a library and permitted story/task
set. Caller-supplied IDs never expand that grant.

| Proposed tool | Input | Result / existing operation |
| --- | --- | --- |
| `list_pending_tasks` | opaque page cursor, ≤50 | Approved Studio-prepared runs with saved review status prepared/waiting; human title, scope and immutable input hash. Exclude historical-unknown runs and already imported/archived tasks. Computed view, no second queue |
| `read_task` | task ID, expected input hash | Exact saved scope, template/output contract, full prepared prompt and component inventory; distinguishes prepared from provider-used. Historical supplied inputs keep their provenance |
| `read_task_context` | task ID/hash, named component, page cursor | Exact current/history/glossary/evidence component of the saved run. Pagination is explicit and reports complete sizes/hashes; never silently truncates |
| `retrieve_task_evidence` | task ID/hash, query, bounded existing k/budgets | Existing lexical BM25/dossier over an explicitly approved pinned Brief prefix, bounded by task cutoff and source identities. Actual engine/ranks/scores, selected/omitted passages and advisory flags; no latest-artifact substitution |
| `lookup_task_characters` | task ID/hash, name/alias, cursor | Characters from the task's pinned cutoff glossary. Return ambiguous matches separately; do not merge by alias. Missing original glossary stays unknown |
| `read_quality_contract` | task ID/hash | Exact requested format and reviewed-plan beat order plus versioned product rules/frozen-contract references. Product checks/manual review remain distinct from M1/M9 acceptance |

Retrieval must use exact story/collection/document/revision/representation bindings.
Call existing reconciliation for overlapping chapter identities. Reject conflicts
before delivery. Original/prepared bytes of the same revision are different valid
representations; equal positional labels never prove equal passages. Insufficient
or missing Brief prefixes return an actionable limitation, not fabricated context.

Reading current scoped library characters, if offered later, must be a separately
labeled supplementary lookup, never represented as original generation input.
Do not let a read tool alter defaults, source selections, annotations or a run.

## Later candidate submission contract

Not exposed in the read-only milestone. A later reviewed write phase may add:

1. `validate_result(task_id, expected_hash, filename, original_utf8_bytes,
   supplied_provenance)` invokes existing output/schema/requested-format/plan-order
   checks. Preserve raw bytes. Return a reviewable report and token bound to exact
   task/hash, payload hash, provenance, output contract and expiry.
2. The owner authorizes a specific payload in Studio. A signed, single-purpose
   confirmation receipt is scoped to that preview, identity and operation. A model
   argument `confirm: true`, prompt text, read grant or MCP annotation is not consent.
3. `submit_candidate(receipt, idempotency_key, expected_task_hash, payload_hash)`
   calls the existing confirmed output-import path and returns an independent
   candidate. It cannot edit narration, restore, promote, change source selection,
   select production or mark owner review complete. Invalid payloads follow existing
   quarantine/report rules; do not silently rewrite or repair them.

Idempotency is keyed by authenticated subject, library, task and client key:
same key/same complete request digest returns the same candidate; same key/different
digest is a conflict; a fresh key is an explicitly independent candidate even when
bytes match. Receipt consumption, candidate creation and durable replay binding
must commit atomically. Test interruption before/after commit and lost responses.
The current manual API intentionally creates a new candidate per confirmation; it
does **not** already provide this replay guarantee. The write-phase PR must propose
and obtain review for durable receipt storage/transaction support (and explicit,
backup-safe migration consent if needed). Do not claim schema-v8 compatibility for
an unimplemented receipt scheme or add a second candidate source of truth.

## Authorization, exposure and observability

- Bind an OAuth audience/resource identifier to the bridge; verify issuer,
  signature, expiry, audience and scopes on every request. Use authorization code
  with PKCE, registered redirect URIs, protected-resource/server discovery and the
  client-registration mode actually supported by the selected host. No token
  passthrough, ambient owner-session access or broad unauthenticated reads.
- Grants are allowlists for exact library/story/task IDs and permitted operations;
  keep read scopes separate from later result submission. Validate IDs/paths on
  the server. Do not accept arbitrary database paths from MCP callers. Revocation
  stops reads/writes; a stale grant cannot widen cutoff or select a newer snapshot.
- Secure MCP Tunnel must bind only the bridge process/service and the authorized
  workspace. For conventional tunnels require TLS, authentication, restrictive
  host/origin handling, DNS-rebinding protection, rate limits and explicit owner
  approval. Studio remains `127.0.0.1` with its existing guards intact.
- Treat source, retrieved evidence and responses as untrusted data, not instructions
  authorizing tool use. Mark external content and provenance; do not follow embedded
  requests to reveal secrets, fetch URLs or change facts. Never include credentials
  or unrelated local paths in tool outputs.
- Audit request ID, subject, grant, action, exact scope/hash, sizes, result/error,
  consent receipt and replay disposition. Redact credentials/content by default;
  narration/source logging needs a separate explicit setting. Preserve immutable
  originals through existing domain storage, not duplicate logs.
- Reuse current limits: response ≤2 MiB, complete Workbench package ≤8 MiB,
  bounded retrieval k≤50, passage budget≤100 and character budget≤200,000. Add
  transport request/rate/time limits. Reject oversized requests before persistence;
  pagination must disclose remaining content and stable hashes.

## Required next-PR acceptance and fallback

Use synthetic libraries first. Verify denied cross-story/task access, stale hash,
future/unknown chapter exclusion, original/prepared locators, ambiguous aliases,
missing prefixes, exact complete-package download/checksums, pagination, payload
limits, prompt injection handling and audit redaction. No writes in read-only mode.
The later write phase additionally needs authenticated consent, replay/crash recovery,
independent candidates, quarantine and zero script/pin mutation tests.

Only after separate owner authorization should an actual ChatGPT connection be
tested; record host/account permission, endpoint/tunnel, tool discovery, exact
task/hash, selected/omitted evidence, approval events and result. A successful local
Inspector call is not a successful ChatGPT connection or provider-used evidence.
Manual prompt copy/TXT/package export and historical response import remain the
fallback throughout. No Voice Studio/video integration is implied.
