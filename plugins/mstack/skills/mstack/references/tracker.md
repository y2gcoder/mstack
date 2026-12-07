# Tracker interface

Use the tracker to carry out the issue steps of a workflow. The project adapter's [Task tracker slot](project-adapter.md#slots) selects the implementation. A tracker may combine operations in a single call. Site-specific values, such as a Jira site, project key, or status names, come from the adapter and never from this file.

| Operation | Input | Result | Stage | On failure |
| --- | --- | --- | --- | --- |
| Fetch | Issue reference | Title, body, state, labels, parent, children, blockers, comments, and URL, as material for a brief | External read. Proceed. | Report the unreadable issue and its reference. Do not guess its content. |
| Link | Issue reference | The issue key in the branch name and the PR, with a closing keyword where the tracker supports one | Writing a PR body follows the PR's own stage. | Name the branch and PR without the key and say so. |
| Notify | Comment or status transition on the issue linked to the task | The comment or new status on the issue | "Routine updates" in [external action stages](external-actions.md). Proceed by default. A stricter operator, repository, or adapter rule wins. A comment or transition on any other issue is "Other writes visible to others". | Report the failed write and the text that was not posted. Do not retry a transition with a guessed status. |
| Create | Derived issue, such as a follow-up or a blocker found while working | New issue reference | "Creating tickets" in the same file. After approval, unless repository instructions or the adapter's Approval stages slot allow it. | Report the failure and keep the proposed issue text. |

## Selection

The adapter's Task tracker slot picks the implementation: `github` uses [tracker-github.md](tracker-github.md), `jira` uses [tracker-jira.md](tracker-jira.md), and `none` uses no implementation. An empty slot or no adapter also means `none`.

With `none`, a workflow does not fetch, link, notify, or create issues on its own. When the operator names an issue, follow the operator's instructions with the tools at hand, as before.

## Use in a workflow

- **Fetch** when a task starts from an issue. Use it as brief material and quote the acceptance criteria.
- **Link** when naming the branch and opening the PR.
- **Notify** after the PR opens and when the work finishes or is blocked. The result names the PR link, the verification, and what is left.
- **Create** for a follow-up found during the work, instead of widening the scope.
