# Orchestration rules

Use the [harness interface](harness.md) through the adapter selected by the runtime.

## Coordinator

- Run work that one agent can finish in one session, such as a single issue, in a work session in the project repository. Use a coordinator only for work spanning multiple issues.
- Give each change to a worker. Keep the coordinator's own workspace free of edits and commits.
- Give each worker that edits files an isolated workspace. Start tasks that touch the same file one after another. Run timing-sensitive measurements one at a time.
- Before any push or PR, inspect `git status` and the diff in the worker's workspace to confirm what the commit contains.

## Worker brief

- Start with `Read <worker.md> before anything else.`, naming mstack's [worker.md](worker.md) at the worker runtime's installed path.
- Use `First, load the mstack:moonpa-mode skill.` as the second line.
- State the goal, completion criteria, what to read first, decisions already made, scope, prohibitions, and evidence the worker must return.
- Name the [project adapter](project-adapter.md) path or its absence. Copy its Worker prohibitions slot when filled.
- Resolve the stage's role from the worker runtime's [model profile](model-profiles.md). Ask the worker to report the model and effort it used.

## External writes

- Workers commit locally and report back. The coordinator handles pushes, PRs, merges, and other hard-to-reverse actions under the [external action stages](external-actions.md).
- Name an approval and its target in a brief only if the operator, repository instructions, or the adapter's Approval stages slot already grants it.
- Answer worker requests within those approvals. Ask the operator for anything else.

## Verification and fixes

- Verify each change in an isolated checkout with a worker who did not author it. Follow [independent PR verification](pr-verification.md). Prefer the other runtime for a different vendor's model.
- Start a fresh worker for each fix round. Pass it the original brief, the verdict, and the decisions made since. Apply step 7 of independent PR verification to each re-verification.

## Stop and resume

- Keep state in issues, PRs, and the harness's workspaces, worker sessions, and reports. At the end of a day or phase, follow [Pause safely](../upstream/pstack/skills/poteto-mode/playbooks/pause-safely.md) to reach a safe boundary. Post a progress comment on the parent issue with completed work, active workers and their locations, open decisions, and the first action on resume. Follow the [checkpoint guidance](long-sessions.md#leave-a-checkpoint) for approvals and the project adapter's Checkpoint location. Then close the coordinator session.
- To resume, start a fresh coordinator. Use [Session pickup](../upstream/pstack/skills/poteto-mode/playbooks/session-pickup.md) with the issue tree, parent issue comment, PR status, and harness worker state as the handoff. Use those records to find the first pending action.
