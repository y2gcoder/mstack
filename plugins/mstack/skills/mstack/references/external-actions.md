# External action stages

These stages decide when an action proceeds in every mstack workflow and runtime. They take precedence over bundled pstack wording such as "external actions proceed without asking." They cover every tool, including `git`, `gh`, forge and tracker CLIs, and MCP tools.

| Class | Examples | Default stage |
| --- | --- | --- |
| Local work and external reads | Edits, local commits, worktrees, tests, reading the forge, tracker, or any MCP source | Proceed |
| External writes within your own work | Pushing your work branch, including `--force-with-lease` after rebasing a branch only you write, opening a PR, editing your own PR's title or body | After approval |
| Routine updates | Updating the ticket linked to the task, sending team chat messages | Proceed |
| Other writes visible to others | Creating tickets, PR comments and review replies, review requests | After approval |
| Hard to reverse | Merging, any other force-push, pushing a shared or protected branch, deploy, release or publish, deleting remote branches or data, changing shared-environment data, customer messages | Only on the operator's explicit request for that operation |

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

The operator's instructions and the repository's instructions, such as `AGENTS.md`, can move an action to a different stage. Follow stricter project instructions for routine updates as well. Tightening needs no particular form. Loosening has two limits:

- Loosening a write visible to others names its targets, for example "update the ticket linked to the task."
- A hard-to-reverse action is loosened only by a statement that names that action explicitly, for example "merge your own PRs once CI and the independent verdict pass." A general grant of autonomy does not loosen it.

## Enforcement

These stages are instructions. The runtime's permission settings and sandbox enforce them, and the [setup-project](../../setup-project/SKILL.md#rules) skill proposes those rules. In Claude Code, a session-start hook adds these limits to the context and blocks nothing.
