# Harness interface

Use the harness to carry out the [orchestration rules](orchestration.md). [Worker execution](worker-execution.md) selects the implementation for a role. A harness may combine operations in a single call.

## Identify the caller

Identify the session that owns this request using the runtime's session context. A verified external caller supplies the default for the workflow. When it cannot be verified, use current-session delegation where the runtime supports it. A model from a different runtime then needs a verified execution adapter. The presence of an installed tool or a checkout under its worktree root does not establish caller identity.

- [Rex](harness-rex.md#identify-the-caller) provides a full coordinator block. Pass it as `--caller rex` when the active session independently identifies that pane.
- [Orca](harness-orca.md#identify-the-caller) can identify a managed agent with its own context. The resolver checks that context automatically. Pass `--caller orca` only if the runtime separately supplies the verified handle.
- If the task explicitly names a different execution target, resolve it through its adapter. Keep the verified caller as the default for other seats.

## Before choosing a worktree procedure

1. Use the requested revision or the repository's usual worktree base. For a remote-tracking branch, fetch the matching branch from its configured remote. Pin the base with `git rev-parse --verify --end-of-options "$base^{commit}"`. If the fetch or resolution fails, report the error before creating a worktree.
2. Read the repository instructions and tracked project adapter from the pinned commit. Use `git show <commit>:AGENTS.md` and `git show <commit>:.agents/mstack/project.md` for files present at that commit. Read any other repository instruction files that govern the target from the same commit. Keep operator and global instructions in force. For the worktree decision, apply the [project adapter lookup order](project-adapter.md#lookup) using the tracked adapter at the pinned commit. If that commit has no tracked adapter, look for an untracked repository adapter in the invoking checkout, then use the usual runtime-local and shared lookup.
3. For a role, use its selected execution adapter. For an operator's worktree request without a role, use the runtime adapter's worktree procedure. If a repository instruction at the pinned commit still requires a different harness, report the instruction and resolve the conflict before creating a worktree. Pass the pinned commit to Isolate when it accepts a revision.

## Operations

| Operation | Input | Result | On failure |
| --- | --- | --- | --- |
| Isolate | Task, base workspace, and revision | Separate workspace for the requested revision, where the project adapter's Worktree setup has run | Report the isolation error. Keep edits out of the coordinator's workspace. |
| Start | Brief, workspace or isolation request, runtime, and resolved model and effort when set | Identifiable worker session ready to take the brief | Report the startup blocker and retain any worker or workspace identifiers for recovery. |
| Await | Worker identifiers | `done` with the worker's report or `blocked` with the reason available, such as a question, approval, or stopped worker | Check worker state and report any unresolved wait error. Silence alone proves neither completion nor exit. |
| Read | Worker or run identifier and the state or evidence sought | Worker state, messages, or report with evidence locations | Report the unavailable evidence and its identifier. |
| Instruct | Worker or question identifier and message or authorized answer | Acknowledgment of delivery or queueing | Check the receipt before retrying an uncertain delivery. Report an unresolved error. |
| Release/clean | Exact worker or workspace identifier and authorized cleanup action | Confirmed release or cleanup | Preserve unknown or user-owned resources. Report what is still open. |

## Register another adapter

Register a runtime catalog probe in `RUNTIMES` in [worker_capabilities.py](../scripts/worker_capabilities.py). Confirm authentication and return model identifiers, canonical families and providers, and supported effort levels. Register a worker path separately in `HARNESSES`. Report status, reasons and confirmed operations per runtime for that path. Document how the adapter performs the operations above and obtains actual model and effort metadata. Include the caller's runtime profile path and default families if the new runtime also hosts mstack sessions. Setup and the role resolver use the registry's results for each combination.

## Use a one-run target

If the operator names an execution target for this run, keep the saved profile intact. Create a temporary profile for the affected tasks and pass it to the resolver with `--profile`. Copy the role rows and add the selected adapter on those rows. Keep model and effort unless the operator changes them. For an unset role, use the concrete pair selected by its default. An inherited session has no portable pair. Report that limitation and use an external adapter only with a confirmed pair the operator selected. Include only fallback routes authorized for this run.
