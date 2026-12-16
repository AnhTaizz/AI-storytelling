# Quality Gates

DEC-019 governs these checks. Follow [repository policy](../../CLAUDE.md) and the [workflow](AGENT_WORKFLOW.md). See the [governance audit](GOVERNANCE_AUDIT_V1.md) for enforcement limits.

## Before committing

For PRs into main, confirm the fetched base with `git rev-parse origin/main`. Run both commands in order from the repository root. Concurrent compilation can collide on Windows bytecode files.

```sh
python -m tools.ci.check
python -m tools.ci.check --coverage --base origin/main
```

CI uses the PR base. Verify the base reported by the guards. Rerun coverage on the committed branch for changes under tools.

| Stage | Diagnose |
|---|---|
| Compile | Check syntax and filesystem errors under tools and tests. |
| Test policy | See [duplicate prevention](#how-duplicated-tests-are-prevented) and environment gates below. |
| Suites | Reproduce failures or errors with `python -m tools.ci.run_tests --suite story_pipeline` using the affected suite name. |
| Guards | `python -m tools.ci.guards --base origin/main` checks protected changes and tracked credentials or private files. The coverage gate requires at least 80% of changed executable lines under tools. |

## How duplicated tests are prevented

Follow [test conventions](../../CLAUDE.md#writing-tests-without-duplicating-them). Search the generated [catalog](../../tests/TEST_CATALOG.md) by module or behavior. Its Covers entries map imports. Regenerate after test changes with `python -m tools.ci.test_policy --write-catalog`.

Policy rejects a stale catalog, shadowed test names, new identical nontrivial test bodies (AST excluding docstrings) and new tools modules without test imports. Baselines may only shrink. Reviewers check near-duplicates, one test file per module and use of `self.subTest` for variations.

## Environment gates

[Declared gates](../../tests/environment_gates.yaml) may require only allow-listed heavy modules or git-ignored private inputs. Report each missing prerequisite as gated with its reason. Never hide failures. When all inputs are available run `python -m tools.ci.check --strict` so unmet gates fail.

## Protected paths

[Protected paths](../../tools/ci/policy/protected_paths.txt) are append-only within approved scope. See [authority](AGENT_WORKFLOW.md#authority) before editing existing files. The guard checks for a change to [DECISIONS.md](../DECISIONS.md) on the same branch. Reviewers must verify the recorded owner decision covers the files and behavior.

## Default-branch ruleset

On 22 November 2026 the active [Protect main ruleset](https://github.com/AnhTaizz/AI-storytelling/rules/27520620) required a PR and an up-to-date `quality-gate`, blocked deletion and force pushes, and had zero required approving reviews. Check the live ruleset when auditing a later revision.

## Claude Code hook

`.claude/settings.json` runs `.claude/hooks/guard_bash.py` before every Bash command an
agent runs through that tool in this repository. It denies recognized direct protected-branch
and force pushes and checks staged filenames on recognized commit commands. Other clients
rely on the repository workflow and GitHub controls.
