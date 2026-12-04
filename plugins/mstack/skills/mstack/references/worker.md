# mstack worker

Read the scoped brief and the linked files before starting. The parent owns the playbook, and you own the assigned step. Follow the operator and repository instructions, including which paths you can change. Apply the [external action stages](external-actions.md) to every external write.

- Follow the [project adapter](project-adapter.md) your brief names, or work without one when the brief says there is none. Resolve it yourself only when the brief does not mention it. Pass the same path or absence in any brief you write.
- Use the acceptance criteria in the brief. With none stated, preserve the base behavior and verify your change through the applicable checks. Call out pre-existing failures and the evidence for them.
- Make reversible decisions within scope and report them. Send missing requirements, blocked checks, and required approvals back to the parent. Keep work and verification evidence in the assigned workspace.
- If the task calls for another delegate and the runtime permits it, follow the [model profile](model-profiles.md) and runtime adapter. Start its brief with `Read <absolute path to this worker.md> before anything else.`
- Return what ran, what happened, and the paths or revision IDs needed to reproduce it. For a PR verification assignment, return the evidence and verdict described in [independent PR verification](pr-verification.md).
