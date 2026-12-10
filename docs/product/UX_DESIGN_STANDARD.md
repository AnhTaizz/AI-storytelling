# Storytelling Studio UX design standard

Status: mandatory for product UI changes under the owner's Phase 11B-UX direction,
2026-12-10. Applies to the local Vietnamese source-grounded storytelling product.
Schema v8, DEC-009/048, frozen contracts and research locks remain in force.

## Content and navigation

1. The default workspace is **Bản thảo**. The manuscript gets the largest writing
   surface. Common actions are save, inspect source/context, compare, and export.
2. Main destinations express user goals: library, original source, story world,
   writing with AI, manuscript, quality review, and export. Facts/events/relationship
   observations belong with characters in the story world. Settings and overview
   are utilities. Reuse each existing form once; never clone editable controls.
3. Keep story/season/episode visible and compact. Navigation between workspaces
   retains drafts/files/previews. A change of episode or destructive editorial
   transition uses the existing guard and committed-target checks.
4. Focus mode and collapsible context panels must preserve their contents and
   drafts. Escape exits focus mode; a subsequent Escape closes the context panel.
   Moving a panel is not permission to save, discard, select a new revision or pin.

## Names, disclosure and decisions

5. Filenames, episode titles, chapter scope and human statuses are primary labels.
   Internal IDs, hashes, schema/revision identifiers, ranks, scores, locators and
   raw JSON are collapsed by default. Exact IDs remain control values and are
   available in advanced inspection. A filename/alias is never an identity key.
   Duplicate filenames need distinguishable receipt labels and exact identity in
   their details; receipt numbers are local display labels, not version lineage.
6. Show structured summaries before configuration or raw objects. Unknown values
   say “Chưa biết”/“Chưa xác minh”. Never turn a missing source, binding failure,
   unsupported format or stale report into a successful empty result.
7. Use no more than five required inputs in the initial writing configuration.
   Advanced parameters start collapsed; their defaults and domain validation stay
   unchanged. Show dependent inputs only when relevant. Preview/confirmation
   remains required for imports, immutable packages and editorial promotion.
8. Lists have bounded pages or explicit “Xem thêm”, with remaining counts. Do not
   silently truncate evidence, narration, warnings, source or prepared prompts.
   Existing backend list limits remain documented; this UI is not an unbounded
   library search or a new storage model.

## Source and context inspection

9. The inspector is a product tool, accessible beside writing. It must identify
   the exact chapter cutoff and whether content is **selected**, **retrieved**,
   **previewed** or **saved/prepared**. Provider/model self-report is not proof of
   provider-used context. Current selections must not be substituted into old runs.
10. Show full current source, historical source or recap with their actual labels,
    eligible characters, retrieved facts/events/passages, query/actual engine,
    selected/omitted evidence and advisory insufficiency. A resolved locator is
    not a semantic truth judgment. Equal positional labels across revisions or
    original/prepared representations do not establish equal passages.
11. Measure actual UTF-8 bytes and Unicode code points of displayed component
    values and exact prepared prompts. Label component measurements separately
    from serialization, ZIP size and provider tokens. No fabricated percentages,
    relevance/confidence scores or measured-provider-use claims.
12. Build complete read views before replacing the committed view. Failed reads
    retain the previous identity/content and show failure/staleness. New saved
    tasks/packages must update or explicitly stale incompatible inspector views.
    Inspector actions never change production pins or editorial write targets.

## Typography, accessibility and states

13. Use shared CSS tokens for surface/ink/action/border, 4/8/12/16/24/32px spacing
    and local system fonts. UI and manuscript default to Arial with Segoe UI and
    sans-serif fallbacks. Avoid forced uppercase/negative tracking for Vietnamese.
    Use at least 1.6 UI and 1.85 manuscript line height, with room for stacked marks.
14. NFC and NFD must both render, edit, navigate and export without normalization
    of stored text, original payloads, source spans or checksums. Canonical-equivalent
    typography checks do not establish that every owner's font/IME issue is fixed.
15. Keyboard users need visible focus, labeled controls, a skip link, native
    disclosure controls, and meaningful focus return. Do not trap focus in a hidden
    panel. Responsive layouts at 390, 768, 1440 and 1920px must retain all actions
    without page-wide horizontal overflow. Reduced motion must be respected.
16. Normal text contrast is at least 4.5:1 and visible control boundaries/focus
    at least 3:1. Disabled controls keep native semantics. Read-only snapshots use
    read-only fields. Loading has a live status/aria-busy; empty states name the
    next action; success follows a successful response; failures give Vietnamese
    recovery guidance. Network failure can follow a committed write: inspect saved
    history before retrying, never automatically replay a write.
17. Remember only safe presentation preferences (theme, navigation width, panels,
    writing step); never restore an incompatible write target or pretend a draft
    is saved. Storage failure leaves controls usable and reports session-only state.

## Enforcement and acceptance

Each product PR must cite the affected rules and retain backend/browser integrity
regressions. Run both repository gates and committed-HEAD coverage. Browser checks
must cover actual controls, hidden-by-default technical data, exact values/targets,
failed reads, other-workspace drafts, keyboard focus, narrow layouts and Unicode
export integrity. Reference screenshots and automated interaction/timing receipts
are evidence, not personal owner acceptance or human performance measurements.
Keep private novel materials/screenshots outside Git; public examples use synthetic
fixtures. Any deliberate exception must be explained in the PR for owner review.
