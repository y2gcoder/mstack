# Harness interface

Use the harness to carry out the [orchestration rules](orchestration.md). The runtime adapter selects the implementation. A harness may combine operations in a single call.

| Operation | Input | Result | On failure |
| --- | --- | --- | --- |
| Isolate | Task, base workspace, and revision | Separate workspace for the requested revision, where the project adapter's Worktree setup has run | Report the isolation error. Keep edits out of the coordinator's workspace. |
| Start | Brief, workspace or isolation request, runtime, and resolved model and effort when set | Identifiable worker session ready to take the brief | Report the startup blocker and retain any worker or workspace identifiers for recovery. |
| Await | Worker identifiers | `done` with the worker's report or `blocked` with the reason available, such as a question, approval, or stopped worker | Check worker state and report any unresolved wait error. Silence alone proves neither completion nor exit. |
| Read | Worker or run identifier and the state or evidence sought | Worker state, messages, or report with evidence locations | Report the unavailable evidence and its identifier. |
| Instruct | Worker or question identifier and message or authorized answer | Acknowledgment of delivery or queueing | Check the receipt before retrying an uncertain delivery. Report an unresolved error. |
| Release/clean | Exact worker or workspace identifier and authorized cleanup action | Confirmed release or cleanup | Preserve unknown or user-owned resources. Report what is still open. |
