### Opening a PR

Use this playbook to prepare or open a PR for completed work.

In mstack, where the [project adapter](../../../../../references/project-adapter.md#slots)'s Opening a PR slot names a PR skill or convention, follow it in place of Title and body and of Publish's tool and draft choices. The external action stages still apply.

**Prepare.** Follow the repository's worktree and commit rules. Use a worktree off the intended base and keep unrelated changes out of the PR. Keep commits small and landable. Review the diff for unnecessary comments, dead code, and unrelated edits before committing. In mstack, then run the review the adapter's Pre-PR review slot names, fix the findings that hold up against the code, and report its result in the handoff.

**Title and body.** Use `type(scope): subject`. Name the affected symbol when it identifies the change. Keep the body under 40 lines. Use these headings in order and omit empty sections: `## Why`, `## What changed`, `## Scope`, `## Tradeoffs`, `## Blast Radius`, `## Verification`. Include the observed result of real checks. Link longer logs or receipts when the reviewer needs them.

**Size and stacks.** Base independent PRs on trunk. Base a follow-up that depends on an open PR on that PR's branch. When the parent lands, follow the [Shipping playbook](shipping.md) for retargeting and reverifying the child.

**Publish.** Apply mstack's [external action stages](../../../../../references/external-actions.md) before pushing, creating a PR, or changing an existing PR. A request for a draft of the title and body ends with that local preparation. If the requested delivery requires permission you lack, finish the local preparation and ask for the missing permission.

Use the repository's configured PR tool or the runtime's native PR tool. Otherwise use Origin if it resolves the repository, or `gh` for GitHub. Use the same forge for subsequent PR operations. Open ready by default and honor an explicit request for a draft. For ready PRs, set `draft: false` in a native tool, use `origin pr create --status open`, or omit `--draft` with `gh pr create`. Confirm the resulting URL and state. If the PR opened as a draft when ready was requested, check authorization before marking it ready.

**Handoff.** Report the confirmed URL and state. Opening a PR does not start [Babysit](babysit.md). Continue the assigned work and run Babysit only when separately requested or assigned by the owning Autopilot playbook. For merge readiness, follow [mstack's independent PR verification](../../../../../references/pr-verification.md).
