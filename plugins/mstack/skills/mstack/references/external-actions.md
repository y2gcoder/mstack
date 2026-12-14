# External action stages

These stages decide when an action proceeds in every mstack workflow and runtime. They take precedence over bundled pstack wording such as "external actions proceed without asking." They cover every tool, including `git`, `gh`, forge and tracker CLIs, and MCP tools.

| Default stage | Actions |
| --- | --- |
| Proceed | Edit files, make local commits, create worktrees, run tests, read the forge, tracker, or any MCP source, update the ticket linked to the task, and send team chat messages. |
| After approval | Push your own work branch, including `--force-with-lease` after rebasing a branch only you write, open or edit your own PR, create tickets, comment on PRs, reply to reviews, and request reviews. |
| Only on explicit request | Merge, use any other force-push, push a shared or protected branch, deploy, release or publish, delete remote branches or data, change shared-environment data, and send customer messages. |

The session-start hook and moonpa-mode summarize this table. Update both summaries when the table changes.

## Stages

- **Proceed.** Do it without asking.
- **After approval.** Propose the action with its target and content, then do it once the operator agrees. Keep working on everything else while it waits.
- **Only on explicit request.** Never initiate the action. When the work is ready for it, report readiness and stop short of the action. An explicit request names the operation and its target, such as "merge PR 12."

## Placing an action

- An action that fits no class, or fits more than one, takes the stricter candidate class.
- An explicit request to open a PR approves opening that PR and the ordinary push of your work branch to the PR’s head repository when needed. If the remote branch already points to the intended commit, skip the push. Follow any stricter operator, repository, or project instructions.
- Keep that approval to the named PR and its work branch. Force-pushing (including with a lease), pushing a shared branch, pushing to another remote or branch, pushing later updates, and merging each follow their own stage.
- Approval for any other operation covers only that operation and target.
- Session overrides such as "don't stop," "going to bed," "run until done," or "be fully autonomous" keep you working but do not loosen a stage. Collect the actions that wait and report them together.
- A delegate acts only on the approvals its brief names and sends any other required approval to its parent.

## Changing a stage

The operator's instructions and the repository's instructions, such as `AGENTS.md`, can move an action to a different stage. The effective project adapter's Approval stages may add stricter limits. Use that slot to record an operator-approved grant where the operator cannot change the repository instructions. Follow stricter instructions from the operator and repository. Tightening needs no particular form. Loosening has two limits:

- Loosening a write visible to others names its targets, for example "update the ticket linked to the task."
- A hard-to-reverse action is loosened only by a statement that names that action explicitly, for example "merge your own PRs once CI and the independent verdict pass." A general grant of autonomy does not loosen it.

## Enforcement

Temporary CI test for #151.

These stages are instructions. The runtime's permission settings and sandbox enforce them, and the [setup-project](../../setup-project/SKILL.md#rules) skill proposes those rules. In Claude Code, a session-start hook adds these limits to the context and blocks nothing.
