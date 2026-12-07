### Opening a PR

Invoked at the end of every other playbook.

In mstack, apply the [external action stages](../../../../../references/external-actions.md) before pushing, creating a PR, or changing one. Without that permission, finish the local preparation, report it, and ask for the permission. Where the [project adapter](../../../../../references/project-adapter.md#slots)'s Opening a PR slot names a PR skill or convention, it replaces the title, body, and PR tool choices below.

Work from a git worktree off trunk, and keep unrelated work out of it. Rebase into small, landable commits. Run `/deslop` from `cursor-team-kit` over the diff before commit.
In mstack, a filled Pre-PR review slot in the project adapter replaces `/deslop`. Fix the findings that hold up against the code and report its result.

Title: `type(scope): subject`, naming a real symbol when one carries the change. Body: a one-minute briefing under 40 lines with these `##` headings in order, dropping empty ones: `## Why`, `## What changed`, `## Scope`, `## Tradeoffs` (only rejected alternatives a reviewer would otherwise ask about), `## Blast Radius`, `## Verification`.

Stack follow-ups by base branch. Open PRs ready, through the run's PR tool with `draft: false`. Without one, use `gh pr create` without `--draft`, or `origin pr create --status open` when Origin's CLI resolves the repository. Opening a PR does not start a babysit.
In mstack, when the project adapter's Task tracker slot names a tracker, put the issue in the branch and PR body through the [tracker](../../../../../references/tracker.md)'s Link, and Notify the linked issue once the PR is open.
In mstack, merge readiness follows [independent PR verification](../../../../../references/pr-verification.md).
