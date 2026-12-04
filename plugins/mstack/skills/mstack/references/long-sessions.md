# Working in long sessions

Use the same delegation and checkpoint rules in Codex and Claude Code. Large files, command output, and images fill the main context in either runtime. Apply each runtime's compaction controls separately.

## Delegate evidence gathering

- Give a worker each independently checkable investigation that spans several files or sources. Examples include documentation research, narrowing a root cause, and tracing an unfamiliar subsystem.
- Delegate test or build runs when the output needs triage. Keep the full log in the worktree or a scratch path. Have the worker return the exit code, failing checks, and log path.
- Delegate screen checks that need multiple screenshots. Have the worker return the tested flow, the result, and paths to the relevant captures. Open only the captures needed for your decision.
- Ask workers for the conclusion and evidence locations, such as `file:line`, a command, or a log path. Keep the main thread responsible for decisions and the checks the active playbook requires it to run directly.

In the main thread, search with `rg` and read the relevant range. Use the prior finding when you already inspected the same revision. Save long output to a file and use the exit code and a short excerpt when you need to run a check yourself. Follow the runtime's permissions when delegation is unavailable.

## Leave a checkpoint

At each phase boundary, update the current plan or checkpoint with the goal, worktree and revision, completed steps, verification commands and results, unresolved decisions, and the exact next action. Write it where the [project adapter](project-adapter.md#slots)'s Checkpoint location slot names when that slot is filled. Update the issue or PR only as the [external action stages](external-actions.md) allow. Use a local note while an update waits for approval.

If the next phase is likely to reach the context limit, write the checkpoint first. In Claude Code, run `/compact` at the phase boundary if the session can issue it. Include the checkpoint path and the next action in the compaction instructions. With auto-compaction, reopen that checkpoint before continuing. See [Claude Code's context-window guide](https://code.claude.com/docs/en/context-window#when-your-context-fills-up).

Use [Pause safely](../upstream/pstack/skills/poteto-mode/playbooks/pause-safely.md) when stopping work and [Session pickup](../upstream/pstack/skills/poteto-mode/playbooks/session-pickup.md) when taking over a prior session. A checkpoint during active work lets the current session continue.
