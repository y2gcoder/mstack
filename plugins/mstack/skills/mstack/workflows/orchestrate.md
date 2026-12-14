# Orchestrate

Run this workflow when the operator explicitly requests orchestration. Follow the [orchestration rules](../references/orchestration.md) and [worker execution](../references/worker-execution.md).

1. List the tasks, dependencies, and result each task must produce. Record the starting revision and verification criteria for work that changes a repository. Use [Multi-phase plan](../playbooks/multi-phase-plan.md) when the operator requests only a plan.
2. For each unblocked task, prepare a worker brief. Resolve the role for its stage from [model profiles](../references/model-profiles.md). If the operator names a one-run execution target, follow [the adapter procedure](../references/harness.md#use-a-one-run-target). If the path is unavailable, report the reason and use only an authorized alternative.
3. Follow the selected adapter's [harness operations](../references/harness.md) to isolate work, start workers, and collect results. Start tasks with overlapping writes in dependency order.
4. Inspect each result before releasing dependent tasks. Use the [independent PR verification](../references/pr-verification.md) procedure for changes that require a verdict. Report each task's state, evidence, and any blocked dependency. Apply the project's external action stages to pushes, PRs, and merges.
