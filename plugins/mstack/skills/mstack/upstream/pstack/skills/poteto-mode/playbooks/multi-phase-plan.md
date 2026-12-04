### Multi-phase or multi-PR plan

**You own the plan, not the code. The plan is a checklist an owner runs box by box and the operator audits from the evidence.** The plan is the deliverable. Do not implement.

1. When the change is one or two files with an obvious approach, skip the plan. Say so and stop.
2. Settle open questions by prototype before you write, per `playbooks/prototype.md`. Ask the operator only about a product or preference call that no run can settle.
3. Write the plan file. Open with what changes, the PR ids in landing order, and the dependency graph, which says which PRs are independent and branch from trunk, which wait for which, and the files each may touch. Then one section per PR. One PR is one change with its own evidence (the **sequence-verifiable-units** principle skill). Each section has checkboxes for what it depends on, the files it edits, the one change it builds, the result you see, and its verification.
   In mstack, when the [project adapter](../../../../../references/project-adapter.md#slots)'s Plan unit slot makes the unit a commit inside one PR, list commits in landing order in place of PRs, each with the same checkboxes and step 4's checks.
4. Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Each live box drives the real surface with a concrete scenario and a pass predicate. The perf box names the metric, the probe, the trunk baseline measured first, and the number that fails. A PR that changes an interaction waits for the operator's review before merge.
   In mstack, plan merge readiness per [independent PR verification](../../../../../references/pr-verification.md): a fresh verifier runs the live scenario, and its verdict holds only for the PR's exact base and head.
5. Hand back the plan path and stop. Execution starts on the operator's explicit go.
   In mstack, the plan also names who may push, open, review, and merge each PR under the [external action stages](../../../../../references/external-actions.md).

**Reply:** the plan path, the PR ids with their dependencies and the review-gated set, and what stays unproven.
