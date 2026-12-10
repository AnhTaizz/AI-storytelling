# Phase 11B-UX · browser evidence

Automated product walkthrough on Windows/Edge, 2026-12-10. Personal owner
acceptance and storytelling-quality judgment remain pending. This is not a new
formal research experiment, M9 result or production approval.

## Matched tasks

Baseline: main `c7bbb98` plus the unchanged pending PR #75, `9c552bf`. Two byte-identical
copies of the preceding delegated-discovery library were used; no owner database
was opened. The four tasks use the existing chapter 1 material, saved source pin,
historical C03/C04 responses and exact production pin. Reimported C03 stays an
independent historical-unknown response, never a response attributed to a newly
prepared prompt. The original Web A/B/Compression inputs remain unavailable.

| Task | Interactions before → after | Navigation before → after | Automated ms before → after |
| --- | --- | --- | --- |
| Locate source matching `雨` | 5 → 3 | 1 → 0 | 1132 → 675 |
| Prepare and save an offline Direct task | 5 → 4 | 1 → 1 | 1116 → 852 |
| Import historical C03 and compare with C04 | 9 → 9 | 0 → 0 | 801 → 958 |
| Inspect saved report evidence and export exact pin | 7 → 6 | 3 → 2 | 546 → 741 |

Opening the manuscript changes from one navigation action to the default view.
Locating source no longer requires the two repeated collection/chapter choices.
Workbench comparison has 82 → 41 exposed controls and 5 → 0 exposed raw JSON
blocks; closed disclosures are excluded from both counts. IDs remain exact control
values and are available in advanced details.

Counts include clicks, field choices and file selection, not keystrokes or reading.
Timers include automation and one screenshot per task; they do **not** measure
human discovery, reading or approval. Compare/export timings increased in this
sample; no general latency or productivity improvement is claimed. Failed harness
attempts are retained separately and excluded from successful task timings.

Private before/after screenshots and receipts are in the git-ignored
`.local/ux-acceptance/phase11b-ux-20261210/` directory of the original repository:
`before/`, `measured/`, `baseline-density/`, `integrity.json`. Iteration folders
remain available. Reference-product screenshots and private novel text are not
committed. The guide includes separately captured synthetic screenshots.

## Integrity and recovery

The original discovery library SHA-256 remains
`2d93f22ddd97c0d69af7612f687a569249baee7b3a86417e753e490c67224d5c`.
Every original row in all 17 tables is retained in both measured libraries,
including original response bytes, saved scripts, reviews, provenance and pins.
Both pass SQLite integrity/foreign-key checks at schema v8. Their downloaded
production TXT bytes match, SHA-256
`abbbc75b6adc852db92d22b2e26051382c23277a9e3d05f43c0d848c6032d772`.

New browser regressions cover selected/prepared/retrieved/evidence-package bindings,
failure retaining the committed inspector, stale source revision rejection,
cross-workspace narration/metadata/files/tokens, raw NFD TXT/JSON exports, focus
return, double Escape, keyboard outlines and 390/768/1440/1920px reflow. Existing
Phase 1–10 assertions remain, including the 327-chapter import/temporal fixtures,
exact comparison actions, independent candidates and production pins. Seven
synthetic migration modes and the connected 19-step journey pass, including actual
server restart and incomplete-task recovery.

One cold-load attempt failed to load two assets; reload recovered before task
measurement or writes. The UI now reports an incomplete load in Vietnamese.
The browser regression blocks `quality.js`, verifies that state, unblocks it and
reloads to a usable shell. A separate Planner review timeout is retained in the
iteration log; the focused scenario and complete rerun passed with exact
review-target/revision diagnostics. No assertion is skipped or weakened.

## Vietnamese typography

For the same NFC/NFD sample, original Georgia metrics were equal on this machine:
width 631.6758px, ascent 17px, descent 4px, line-height 34.2px. The Arial redesign
also has equal NFC/NFD metrics: width 585.9141px, ascent 17px, descent 4px,
line-height 35.1px. The encodings remain different: 103 vs 137 UTF-8 bytes.
Raw NFD survives Script JSON and TXT exports. No stored text is normalized.
The owner's precise displaced-accent case was not reproduced; personal visual
review with their actual font/IME/zoom remains necessary.

## Reproduction and review boundary

Run with the repository's installed test dependencies and local Edge:

```powershell
python -m unittest tests.script_workspace.test_studio tests.script_workspace.test_server
$env:WORKSPACE_PYTHON = (Get-Command python).Source
node tests/script_workspace/browser_smoke.mjs .local/ux-browser
# Separate fresh processes: WORKSPACE_MIGRATION=1 through 7.
# Separate new WORKSPACE_RELEASE_ROOT for the connected synthetic journey.
python -m tools.ci.check
python -m tools.ci.check --coverage --base origin/main
```

Run the two repository gates **sequentially**: their CI self-tests share a scratch
directory. A concurrent first attempt produced Windows WinError 32; the sequential
retry passed. Nine existing environment-gated tests remain declared (optional ML
stack/private corpus); no models were installed or run. Committed-HEAD coverage
and exact-HEAD GitHub CI are recorded in the PR, not inferred from working-tree
results. No schema change, provider call, TTS, GPU, research run or live MCP bridge.

## PR #76 final consistency follow-up · F1

The follow-up is presentation-only. It audits normal labels and success/error
messages in all workspaces: quality identity/critic/catalog, memory review/mapping/
packages, source reader/search/selection/links, Workbench exports/promotion,
editorial history/production pins, handoff and batch controls. Human labels use
filenames where the existing API supplies them, otherwise chapter/cutoff, creation
date and a local display ordinal. Source and memory catalogs do not expose original
filenames; this change does not invent one or change their API. Exact IDs remain
option values, dataset targets and request identities. Duplicate labels are
disambiguated within the displayed catalog, never merged or used as database keys.

Exact metadata remains in initially collapsed native disclosures. Original errors
with IDs stay in error details; the normal message retains the reason/chapter.
No narrative text, immutable output, checksum, source binding, generation prompt,
retrieval behavior, schema or export contract is altered. The displayed ordinal
is local, not a persisted version number or experimental-candidate lineage.

The focused synthetic browser fixture has two same-filename independent
candidates, independent runs, multiple quality reports, source revisions and memory
packages, plus same-name character choices. It checks normal text/options/tooltips,
exact IDs/hashes after opening details, compare/review/export/promotion targets,
download hashes, immutable originals/reports, production pin retention and actual
retrieved evidence/cutoff. Older checks which expected a visible raw identifier now
assert its exact value in technical details as well as the readable normal label.
No domain assertion is removed. Updated screenshots use only this synthetic fixture.

### Proposed dependency/merge plan · requires owner authorization

1. Leave both PRs and branches intact during final review. PR #76 contains exact
   commit `9c552bfe03d38477953085414a20baff6c08f4cc` from still-open #75, followed by
   the UX changes and this focused fix. No rebase, cherry-pick, force push or silent
   retarget is needed.
2. Recommended: after explicit owner authorization and successful CI on the exact
   reviewed HEAD, merge **#76 once with a normal merge commit** into the verified
   base. This integrates #75's exact commit as an ancestor too.
3. Verify actual merge parents, reviewed tree, reachability of `9c552bf` from main,
   and successful post-merge CI. Only then close **#75 as superseded by #76**, with
   the owner-approved disposition/link; do not merge its changes a second time.
4. Retain both feature branch references and all worktrees. This follow-up does not
   execute any merge or PR closure. If the owner instead merges #75 first, verify
   the changed base and rerun checks/review for #76 before its merge.
