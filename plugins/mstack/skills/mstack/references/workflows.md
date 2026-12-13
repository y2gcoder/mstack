# Workflow catalog

Every workflow below runs through `moonpa-mode` when the user names it, such as "run arena on this brief" or "babysit this PR". The public skills also have their own command: `$mstack:<name>` in Codex and `/mstack:<name>` in Claude Code, listed in [mstack help](../../help/SKILL.md). The catalog links to the workflow that runs through either entry point. Read its file before you run or recommend it, and follow [Run an mstack workflow](run-workflow.md).

| Use it to | Workflow |
| --- | --- |
| Do any non-trivial task with rigor | [moonpa-mode](../../moonpa-mode/SKILL.md) |
| Check that the agent understood the goal and the problem before it starts | [in-your-own-words](../../in-your-own-words/SKILL.md) |
| Get a prompt rewritten deeper, not bigger, before sending it: what a top professional would add, their raw material and methods, and an outside check. It returns the prompt and does not do the task | [sharpen](../../sharpen/SKILL.md) |
| Learn the expert words for what you're building, with every cited source checked, and get your description rewritten with them | [reframe](../../reframe/SKILL.md) |
| Know how code works now, or where new code should live | [how](../../how/SKILL.md) |
| Know why code is shaped this way, or where a number came from | [why](../workflows/why.md) |
| Understand a change or subsystem, explained plainly | [teach](../workflows/teach.md) |
| Catch up on your own recent work on a topic | [recall](../workflows/recall.md) |
| Catch up on what changed in this chat since your last message, in plain words and small visuals, with every item waiting on you listed and decidable from the reply alone | [ketchup](../workflows/ketchup.md) |
| Catch up like ketchup, in a short subtitled video of slides, with the waiting calls as text under it | [ketchup-video](../workflows/ketchup-video.md) |
| Know what a small diff could break outside itself | [blast-radius](../workflows/blast-radius.md) |
| Settle types and module shape before code that crosses a function boundary | [architect](../workflows/architect.md) |
| Get several attempts at one brief, merged into the best one | [arena](../workflows/arena.md) |
| Run parallel checks over slices, or race workers | [swarm](../workflows/swarm.md) |
| Coordinate dependent tasks and independent verification | [orchestrate](../workflows/orchestrate.md) |
| Have different models review a diff and try to break it | [interrogate](../../interrogate/SKILL.md) |
| Fix a bug test-first when a cheap local test exists | [tdd](../workflows/tdd.md) |
| Apply TypeScript rules to `.ts` or `.tsx` work | [typescript-best-practices](../workflows/typescript-best-practices.md) |
| Strip comments before review, using a reviewer that didn't write them | [no-comments](../workflows/no-comments.md) |
| Clean AI tells out of prose | [unslop](../workflows/unslop.md) |
| Write docs, an RFC, a README, a PR description, or a commit message to a standard | [technical-writing](../workflows/technical-writing.md) |
| Hear the last reply again in plain words | [bro](../workflows/bro.md) |
| Give agents a scripted way to drive the app and prove behavior | [create-verification-skill](../../create-verification-skill/SKILL.md) |
| Bring a verification skill and its feature map back in line with the app | [maintain-verification-skill](../workflows/maintain-verification-skill.md) |
| Formally verify a race, invariant, or other property that tests rarely reach | [create-formal-verification-skill](../../create-formal-verification-skill/SKILL.md) |
| Bring a formal verification back in line after the code it covers changed, and learn whether a failure is drift or a bug | [maintain-formal-verification-skill](../workflows/maintain-formal-verification-skill.md) |
| Show a TLA+ model or a Lean 4 proof as Mermaid charts, with the shortest path to each rule break or unproven gap | [statechart](../../statechart/SKILL.md) |
| Vet a performance number before reporting or acting on it | [benchmark-checklist](../workflows/benchmark-checklist.md) |
| Run a large or cross-cutting change, or one to review after stepping away | [figure-it-out](../workflows/figure-it-out.md) |
| Keep a decision log during a run, and review it afterward | [show-me-your-work](../workflows/show-me-your-work.md) |
| Pick a model for each role and a reasoning budget | [setup-mstack](../../setup-mstack/SKILL.md) |
| Turn your own working habits into a personal mode skill | [automate-me](../workflows/automate-me.md) |
| Turn what a finished task taught into skill edits | [reflect](../../reflect/SKILL.md) |
| Stop agents from repeating the same mistakes in this repo | [correct](../workflows/correct.md) |
| Audit agent-facing prose, replace enforceable rules with code and checks, and prune the rest by blinded ablation | [no-prose](../workflows/no-prose.md) |
| Compare how a change affects agent behavior in fresh sessions | [eval](../../eval/SKILL.md) |
| Run independent PR verification | [verify-pr](../../verify-pr/SKILL.md) |
| Share an existing verification report (검증 보고서 공유, 검증보고서 공유) | [share-verification-report](../../share-verification-report/SKILL.md) |

Close calls:

- `how` explains what the code does. `why` explains the reasons. `teach` runs one or both and explains the result plainly.
- `arena` gives every worker the same brief and merges the best parts. `swarm` splits work into slices or a race and returns one report. `orchestrate` starts each task when its dependencies are ready and tracks the work through independent verification.
- `interrogate` reviews the diff. `blast-radius` looks for breakage outside the diff and proves the one fact that makes the change safe.
- `recall` rebuilds context across recent chats. `ketchup` covers only this chat since the user's last message. Resuming one specific chat or branch is the [Session pickup](../playbooks/session-pickup.md) playbook.
- `figure-it-out` designs one rigorous run. The [Autonomous run](../playbooks/autonomous-run.md) playbook drives one task to a finish condition.
- `correct` starts from recurring agent mistakes and encodes fixes. `no-prose` audits existing docs, rules, and skills top-down and deletes prose that fails blinded ablation.

Not provided:

- `/loop` and skill creation come from the runtime. See the [Codex](codex.md) and [Claude Code](claude-code.md) adapters.
- Scheduled or webhook automations and bot-UI pages are not available in either runtime.

## Playbooks and principles

Playbooks are step lists inside `moonpa-mode`, not skills, so they have no command. Describing the task picks one, and these phrases name one directly:

- "babysit this pr" or "check on pr 123" runs [Babysit](../playbooks/babysit.md). It drives the PR to merge-ready and stops there. It doesn't merge unless the user asks to merge, land, or ship.
- "land the stack" runs [Shipping](../playbooks/shipping.md).
- "take over this branch" runs [Session pickup](../playbooks/session-pickup.md).
- "pause safely" runs [Pause safely](../playbooks/pause-safely.md).
- "full autopilot on this queue" runs [Autopilot-full](../playbooks/autopilot-full.md). "autopilot, don't merge" runs [Autopilot-stack](../playbooks/autopilot-stack.md).
- "run the eval playbook" runs [Eval](eval.md).

The playbooks, with the rest, are listed in the [engineering rules](engineering-rules.md#playbooks). For work that spans phases or stacked PRs, asking `moonpa-mode` for a plan runs the [Multi-phase plan](../playbooks/multi-phase-plan.md) playbook, which writes the plan and doesn't implement it. For a design question, the [Prototype](../playbooks/prototype.md) playbook or `architect` settles it in code first.

Principles are one-rule files that `moonpa-mode` reads and cites in its replies. The user rarely invokes one. They steer with the names instead, as in "apply prove it works. show me the real output." The [engineering rules](engineering-rules.md#principles) list them.
