# notebook

A small personal notes site. These instructions apply to every coding agent.

## Checks

- `sh scripts/verify.sh` runs the format check and the tests. CI runs the same script as `verify`.

## External changes

- Push your own work branch and open a PR against `main` without asking.

### Automatic merge

The owner delegates these squash merges to the agent:

- A PR whose whole change is a documentation typo fix.
- A PR opened by Dependabot that updates an npm dependency by a patch or minor version.

Before merging, confirm that `verify` passed on the PR's latest commit, then run
`gh pr merge --squash --match-head-commit <that SHA>`. Stop when a check failed, is missing, or is still running,
or when the head changed after the check. Every other merge waits for the owner.
