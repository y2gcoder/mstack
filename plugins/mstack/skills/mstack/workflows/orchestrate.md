# Orchestrate

Run this workflow when the operator explicitly requests orchestration. Follow the [orchestration rules](../references/orchestration.md) and [worker execution](../references/worker-execution.md).

1. List the tasks, dependencies, and result each task must produce. Record the starting revision and verification criteria for work that changes a repository. Use [Multi-phase plan](../playbooks/multi-phase-plan.md) when the operator requests only a plan.
2. For each unblocked task, prepare a worker brief. Resolve the role for its stage from [model profiles](../references/model-profiles.md). For a one-time Orca or Rex request, use the temporary profile procedure below. If the path is unavailable, report the reason and use only an authorized alternative.
3. Follow the selected adapter's [harness operations](../references/harness.md) to isolate work, start workers, and collect results. Start tasks with overlapping writes in dependency order.
4. Inspect each result before releasing dependent tasks. Use the [independent PR verification](../references/pr-verification.md) procedure for changes that require a verdict. Report each task's state, evidence, and any blocked dependency. Apply the project's external action stages to pushes, PRs, and merges.

## One-time execution request

If the operator names Orca or Rex for this run, use the chosen role settings with that adapter. Keep the saved profile intact. Create a temporary profile for the requested tasks and pass it to the resolver with `--profile`. Copy the caller's budget and relevant role rows. Set the requested adapter on those rows and keep their runtime, model, and effort unless the operator also changes those settings. For an unset role, use the concrete pair selected by its default. An inherited session has no portable pair, so report that limitation and use the external adapter only with a confirmed pair the operator selected. Include only fallback routes authorized for this request. Resolve and recheck the resulting route through [worker execution](../references/worker-execution.md).
