# Orca harness adapter

Load Orca's `orchestration` skill from the session catalog. Follow its version-matched guide for the coordinator, command syntax, receipts, and recovery. Confirm the execution target before creating a worktree. For a pinned revision, pass the exact commit to Isolate and confirm the resulting checkout before the worker mutates it. Apply these mappings to the [harness interface](harness.md).

| Operation | Orca mapping |
| --- | --- |
| Isolate | `worker-start` creates an editing worker's workspace with `--worktree new-child`. |
| Start | Use `worker-start` to open the session and pass the brief in one step. Use the resolved runtime as `--agent`. Pass the resolved model and effort as `--model` and `--effort`. |
| Await | End the turn and let Orca wake the coordinator. Follow `check` when a wake requests it. Use `worker_done` for the report and evidence. Handle questions and escalations as blockers. |
| Read | Use `worker-list` to recover worker state and `worker-show`, `worker-read`, or `inbox` for the details named by the guide. |
| Instruct | Use `send` for instructions and `reply` for answers to worker questions. |
| Release/clean | Follow `worker-list` or receipt `next` actions and the guide's recovery and cleanup reference for `worker-release`. For authorized worktree removal, use `worktree rm` through Orca's `orca-cli` skill. |
