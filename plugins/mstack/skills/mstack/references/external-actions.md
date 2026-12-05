# External action stages

These stages decide when an action proceeds in every mstack workflow and runtime. They take precedence over bundled pstack wording such as "external actions proceed without asking." They cover every tool, including `git`, `gh`, forge and tracker CLIs, and MCP tools.

| Class | Examples | Default stage |
| --- | --- | --- |
| Local work and external reads | Edits, local commits, worktrees, tests, reading the forge, tracker, or any MCP source | Proceed |
| External writes within your own work | Pushing your work branch, including `--force-with-lease` after rebasing a branch only you write, opening a PR, editing your own PR's title or body | After approval |
| Writes visible to others | Ticket updates, chat messages, PR comments and review replies, review requests | After approval |
| Hard to reverse | Merging, any other force-push, pushing a shared or protected branch, deploy, release or publish, deleting remote branches or data, changing shared-environment data, customer messages | Only on the operator's explicit request for that operation |

## Stages

- **Proceed.** Do it without asking.
- **After approval.** Propose the action with its target and content, then do it once the operator agrees. Keep working on everything else while it waits.
- **Only on explicit request.** Never initiate the action. When the work is ready for it, report readiness and stop short of the action. An explicit request names the operation and its target, such as "merge PR 12."

## Placing an action

- An action that fits no class, or fits more than one, takes the stricter candidate class.
- Approval for one operation does not extend to another. It does not cover a later push, another PR or target, or a different kind of action.
- Session overrides such as "don't stop," "going to bed," "run until done," or "be fully autonomous" keep you working but do not loosen a stage. Collect the actions that wait and report them together.
- A delegate acts only on the approvals its brief names and sends any other required approval to its parent.

## Changing a stage

The operator's instructions and the repository's instructions, such as `AGENTS.md`, can move an action to a different stage. Tightening needs no particular form. Loosening has two limits:

- Loosening a write visible to others names its targets, for example "update the ticket linked to the task."
- A hard-to-reverse action is loosened only by a statement that names that action explicitly, for example "merge your own PRs once CI and the independent verdict pass." A general grant of autonomy does not loosen it.

A [project adapter](project-adapter.md#slots) places actions only in its Approval stages slot, within these same limits.

## Enforcement

These stages are instructions. The runtime's permission settings and sandbox are what enforce them. In a shared repository, such as an employer's, also block hard-to-reverse actions in the runtime's permission settings. In Claude Code, the plugin's session-start hook puts these limits and the project adapter into the session context, so they apply without an mstack skill, and it blocks nothing. The [setup-project](../../setup-project/SKILL.md#permission-rules) skill proposes the permission rules to add.
