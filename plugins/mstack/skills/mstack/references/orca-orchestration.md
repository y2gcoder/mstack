# Orca orchestration

Use this file only when the runtime adapter's `/orchestrate` row sends you here. Load Orca's `orchestration` skill. Follow it for starting workers, messages, waking, and recovery, because its commands change with the Orca version. Add the mstack rules below.

## Coordinator

- Do not edit files or commit in the coordinator's own workspace.
- Give each change to a worker as a task.
- Give each worker that edits files its own workspace with `--worktree new-child`.
- Start tasks that touch the same file one after another.
- Run timing-sensitive measurements one at a time.
- Before any push or PR, read `git status` and the diff in the worker's workspace, because a reported commit is not evidence that the change is in it.

## Worker brief

- Start with `Read <worker.md> before anything else.`, naming mstack's [worker.md](worker.md) at the worker runtime's installed path.
- Then add “First, load the `mstack:moonpa-mode` skill.”
- Then state the goal and the finished state, what to read first, the decisions already made, the scope and prohibitions, and the evidence its `worker_done` must carry.
- Name the [project adapter](project-adapter.md) path or its absence, and copy its Worker prohibitions slot.
- Resolve the stage's role from the [model profile](model-profiles.md) of the runtime the worker runs in.
- Pass the role's pair as `--model` and `--effort`. Omit both for an unset role or an inheritance alias.
- Ask the worker to report the model and effort it ran on.

## External writes

- A worker commits locally and returns.
- Pushes, PRs, and merges stay with the coordinator under the [external action stages](external-actions.md).
- Name an approval in a brief only when the operator's instructions, the repository's instructions, or the adapter's Approval stages slot already give it to you, with its target.
- Keep hard-to-reverse actions with the coordinator.
- Answer a worker's request for approval only within those approvals.
- Ask the operator for anything else.

## Verification and fixes

- Verify each change with a worker that did not author it, in an isolated checkout, following [independent PR verification](pr-verification.md).
- Prefer a worker of the other runtime, which runs another vendor's model.
- Start a new worker for each fix round. Pass it the original brief, the verdict, and the decisions made since.
- Apply step 7 of [independent PR verification](pr-verification.md) to each re-verification.
