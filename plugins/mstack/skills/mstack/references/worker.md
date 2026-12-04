# mstack worker

First read the bundled [poteto-mode worker.md](../upstream/pstack/skills/poteto-mode/worker.md), at `../upstream/pstack/skills/poteto-mode/worker.md` from this file. Its rules hold with the mstack changes below, and this file wins where they differ.

- The parent owns the playbook, and you own the assigned step. Follow the operator and repository instructions, including which paths you can change. Keep work and evidence in the assigned workspace.
- Apply the [external action stages](external-actions.md) to every external write, in place of the bundled file's list of when to stop. Send an action that needs approval back to the parent with what it needs.
- Follow the [project adapter](project-adapter.md) your brief names, or work without one when the brief says there is none. Resolve it yourself only when the brief does not mention it. Pass the same path or absence in any brief you write.
- If the task calls for another delegate and the runtime permits it, follow the [model profile](model-profiles.md) and runtime adapter. Start its brief with `Read <absolute path to this file> before anything else.`, naming this file rather than the bundled one.
- Return what ran, what happened, and the paths or revision IDs needed to reproduce it. For a PR verification assignment, return the evidence and verdict, `BLOCKED` included, described in [independent PR verification](pr-verification.md).
