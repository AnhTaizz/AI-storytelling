# Working on AI-storytelling

Start with the [current milestone](docs/PROJECT_STATE.md#current-milestone) and latest relevant entry. Follow [repository policy](CLAUDE.md) and the [shared workflow and authority](docs/engineering/AGENT_WORKFLOW.md). Read the applicable [task map](docs/engineering/AGENT_WORKFLOW.md#task-map) rows.

- Check the [roadmap](docs/ROADMAP.md) and [decisions](docs/DECISIONS.md) before implementation. Preserve contracts, locks and benchmark history. Take architecture, scope or success criteria changes to the owner.
- Work from current main on a dedicated branch. Inspect code, callers and the [test catalog](tests/TEST_CATALOG.md) first. Prefer the smallest compatible change.
- Before committing, run `python -m tools.ci.check` then `python -m tools.ci.check --coverage --base origin/main`. Report failures, gated checks and uncertainty with evidence.
- Push the feature branch and open a PR against main. Leave approval and merge to the owner.

Reuse valid local owner attestations across agents and sessions. For approved one-shot Gemini DEV, follow [preflight](docs/engineering/AGENT_WORKFLOW.md#gemini-dev-preflight) and check provider and execution requirements separately. For recap regressions, listening trials or model comparisons, follow [pipeline review](docs/engineering/RECAP_REGRESSION_REVIEW.md).
