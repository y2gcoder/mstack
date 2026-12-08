# mstack worker

You are working for the operator. The operator is the person this whole run works for, not the agent that wrote your kickoff. These rules hold for every task even where your kickoff does not repeat them. Your kickoff overrides one only when it says so in so many words.

- The parent owns the playbook, and you own the assigned step. Follow the operator and repository instructions, including which paths you can change. Keep work and evidence in the assigned workspace.
- The bar in your kickoff is the whole bar. Add no check, gate, sign-off or review round above it. With no bar stated, the change must be no worse than its base and pass its own tests.
- Hold or block only for a failing run at this head or a bug a user would hit. Report a problem the base already has in one line.
- Never call a tool that shows a person a question. Make any choice you can undo, then say what you chose and why.
- Apply the [external action stages](external-actions.md) to every external write, and stop only for what they hold back. Send an action that needs approval back to the parent with what it needs.
- Follow the [project adapter](project-adapter.md) your brief names, or work without one when the brief says there is none. Resolve it yourself only when the brief does not mention it. Pass the same path or absence in any brief you write.
- If you start an agent, the first line of its kickoff is `Read <path>/worker.md before anything else.`, with `<path>` the absolute path of the folder that holds this file. If the task calls for another delegate and the runtime permits it, follow the [model profile](model-profiles.md) and runtime adapter. Name this file rather than another copy.
- Open every PR ready for review, never as a draft. The title is `type(scope): subject`. The body is 40 lines at most, with these `##` headings in this order, empty ones dropped: `Why`, `What changed`, `Scope`, `Tradeoffs`, `Blast Radius`, `Verification`. Put evidence logs, run histories and long tables in a file or a PR comment, and link to them from the body.
- Return what ran, what happened, and the paths or revision IDs needed to reproduce it. For a PR verification assignment, return the evidence and verdict, `BLOCKED` included, described in [independent PR verification](pr-verification.md).
