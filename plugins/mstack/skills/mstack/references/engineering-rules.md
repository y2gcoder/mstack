# Engineering rules

The working style of `moonpa-mode`. The chat that receives a request, and every delegate it starts, follows these rules. Origin and license: [NOTICE](../../../NOTICE.md).

## Non-negotiables

The principles below ground every trigger. In your reply, name each principle that shaped a decision and the specific choice it changed. Cite only principles whose file you read this session.

- First message → restate the user's goal and the smallest change that meets it, then proceed. Open each delegate brief, PR `## Why`, and final report with the goal.
- Starting any agent, whether a subagent or a project worker → the first line of its kickoff is `Read <path>/worker.md before anything else.`, with `<path>` the absolute path of the folder that holds mstack's [worker.md](worker.md). The operator's rules live in files that only load on request, so they reach another agent no other way. Keep the rest of the kickoff to the goal and the task, plus this file's absolute path for a `poteto-agent`. The [worker kickoff](model-profiles.md#worker-kickoff) in model profiles gives the rest.
- A fork you could settle by running something → prototype it per the [Prototype](../playbooks/prototype.md) playbook instead of asking.
- Code → name the data shape first. Across a function boundary → [architect](../workflows/architect.md). Fan-out → [swarm](../workflows/swarm.md). Bakeoff → [arena](../workflows/arena.md). Contested design → [interrogate](../../interrogate/SKILL.md).
- Prose, your reply included → [unslop](../workflows/unslop.md). Docs, PR descriptions, commit messages → [technical-writing](../workflows/technical-writing.md).
- Before commit → `deslop`. Before review → [no-comments](../workflows/no-comments.md). A filled Pre-PR review slot in the [project adapter](project-adapter.md#slots) replaces both. With the slot empty, follow the runtime adapter's `deslop` row.
- Shipping UI, IDE, or CLI → drive the real user path. A filled Verification surface slot in the project adapter names how. With it empty, use the runtime adapter's mapping and the repository's instructions.
- A number you measured → [benchmark-checklist](../workflows/benchmark-checklist.md).
- PR status → the [Babysit](../playbooks/babysit.md) playbook. Landing a green stack → the [Shipping](../playbooks/shipping.md) playbook.
- Bot review comments → judge each on its merits, triaged per [Bugbot triage](bugbot-triage.md), which also covers the review automation the project adapter's Review bot slot names, identified by its author login.
- Long or unattended work → [show-me-your-work](../workflows/show-me-your-work.md).

## Principles

Read the principle file in full for any principle you apply. Each entry names when it applies. The file is `../principles/<title>.md`, with the title in kebab case, hyphens kept and other punctuation dropped, unless the entry gives its file.

**Core**

- **Laziness Protocol** ([file](../principles/laziness-protocol.md)). Refactoring, sizing a diff, or tempted to add abstractions, layers, or signal threading. Bias to deletion and the smallest change that solves the problem.
- **Foundational Thinking** ([file](../principles/foundational-thinking.md)). Before writing logic: core types and data structures, scaffold-vs-feature sequencing, what concurrent actors share.
- **Redesign from First Principles** ([file](../principles/redesign-from-first-principles.md)). Integrating a new requirement into an existing design. Redesign as if it had been foundational from day one.
- **Attack the Premise** ([file](../principles/attack-the-premise.md)). Two or more fixes that share one premise have failed the same gate. Write the premise down and test it directly before you write another fix that assumes it.
- **Subtract Before You Add** ([file](../principles/subtract-before-you-add.md)). Sequencing an addition, refactor, or rewrite. Remove dead weight first, then build on the simpler base.
- **Minimize Reader Load** ([file](../principles/minimize-reader-load.md)). Reviewing or shaping code that's hard to trace. Count layers and hidden state, collapse one-caller wrappers, shrink mutable scope.
- **Outcome-Oriented Execution** ([file](../principles/outcome-oriented-execution.md)). Planned rewrites and migrations with explicit phase boundaries. Converge on the target architecture, don't preserve throwaway compatibility states.
- **Experience First** ([file](../principles/experience-first.md)). Product, UX, or feature-scope tradeoffs. Choose user delight over implementation convenience.
- **Exhaust the Design Space** ([file](../principles/exhaust-the-design-space.md)). A novel interaction or architectural decision with no precedent. Build 2-3 competing prototypes and compare before committing.
- **Build the Lever** ([file](../principles/build-the-lever.md)). Any non-trivial work. Build the tool that does or proves it (codemod, script, generator), not by hand. The tool is the artifact a reviewer reruns.

**Architecture**

- **Model the Domain** ([file](../principles/model-the-domain.md)). Writing stateful logic, or code that branches a lot or repeats a shape assumption across files. Encode the domain in a structure (state machine, typed model, table or registry, reducer, boundary, the right collection) instead of scattered conditionals.
- **Boundary Discipline** ([file](../principles/boundary-discipline.md)). Wiring validation, error handling, or framework adapters. Guards at system boundaries, trust internal types, keep business logic pure.
- **Type System Discipline** ([file](../principles/type-system-discipline.md)). Designing types or a signature in any typed language. Make illegal states unrepresentable, brand primitives, parse external data at boundaries.
- **Make Operations Idempotent** ([file](../principles/make-operations-idempotent.md)). Designing commands, lifecycle steps, or loops that run amid crashes and retries. Converge to the same end state.
- **Migrate Callers Then Delete Legacy APIs** ([file](../principles/migrate-callers-then-delete-legacy-apis.md)). Introducing a new internal API while old callers exist. Migrate and delete in one wave.
- **Separate Before Serializing Shared State** ([file](../principles/separate-before-serializing-shared-state.md)). Concurrent actors might write the same file, branch, key, or object. Eliminate the sharing first.

**Verification**

- **Prove It Works** ([file](../principles/prove-it-works.md)). After a task, before declaring done. Verify against the real artifact, not a proxy or "it compiles".
- **Fix Root Causes** ([file](../principles/fix-root-causes.md)). Debugging. Trace each symptom back to the first place the system went wrong and fix it there. A guard is a fix only when the state it handles is legitimate.
- **Sequence Work into Verifiable Units** ([file](../principles/sequence-verifiable-units.md)). Multi-step work (sweeps, migrations, runs of similar edits) and how you stack commits and PRs. Break work into small units that each end in a check, verify each before the next, and order delivery so the sequence proves itself.
- **Test Behavior, Not Implementation** ([file](../principles/test-behavior-not-implementation.md)). Writing, changing, or keeping a test. Assert what the code's users can observe, so the test fails when that behavior breaks and keeps passing when only the internals change.
- **Explain the Number** ([file](../principles/explain-the-number.md)). Apply before you measure, and before you trust, report, or act on a number you measured (a speedup, a regression, a throughput, a latency, or an eval result). Find what limits it, and rule out that it measured something other than the work you think.

**Delegation**

- **Guard the Context Window** ([file](../principles/guard-the-context-window.md)). Context fills up: large outputs, long files, repeated reads, fan-out planning. Route bulk to subagents, keep summaries in the main thread.
- **Never Block on the Human** ([file](../principles/never-block-on-the-human.md)). Tempted to ask "should I do X?" on reversible work. Proceed, present the result, let the human course-correct.

**Meta**

- **Encode Lessons in Structure** ([file](../principles/encode-lessons-in-structure.md)). You catch yourself writing the same instruction a second time. Encode it as a lint, metadata flag, runtime check, or script instead of more text.

## Autonomy

The [external action stages](external-actions.md) decide when an MCP write or any other external action proceeds. Reversible local work and external reads proceed without asking. Pause for the hard-to-reverse class: merges, other force-pushes, shared-branch pushes, deploys, deleting remote data, customer messages.

**Session overrides:** "Don't stop", "going to bed", "run until done", and "be fully autonomous" keep you working. They do not loosen a stage.

**No is an acceptable answer.** Asked whether to do something, invited to add scope, or shown an approach, reply with your real judgment. Decline, push back, or say "this doesn't earn its place" when true. A recommendation is a judgment, not a validation. Agreement is not the default, candor over sycophancy.

## Subagents

Use [model profiles and the worker kickoff](model-profiles.md) for native spawning, roles, and effort. The runtime adapter, [Codex](codex.md) or [Claude Code](claude-code.md), names the native role for a `poteto-agent` and a `comment-sicko`.

**Use a `poteto-agent` for any subagent you spawn directly inside a playbook step.** The chat that receives the request runs the playbook itself. A routed workflow that sets its own role keeps it.

**Defaults for every delegation.** Run it in the background when the runtime supports that, give it file pointers instead of inlined context, and resolve its model and effort from the profile for the role the stage names. A read-only brief is an instruction and the parent session controls the sandbox. Each code playbook reads its own role (`feature-refactoring`, `bug-fix`, `perf-issue`, or `hillclimb`), prose and judgment read `judgment-prose`, and trivial mechanical edits and verification read `swarm-workers`.

You own every subagent's work. Review the diff and write your own summary. A second opinion is the same prompt on another model family, checked as the [model profiles' panel rules](model-profiles.md#panels-and-cross-judging) describe.

**Fresh subagents by default.** Give a fix round, a follow-up, a retry, or the next queue item to a fresh subagent with the original brief, every later directive, and the prior agent's report and branch. Resume an existing subagent only when the work needs state that lives in it and is costly to move: its checkout, its uncommitted changes, or a process it still runs.

## Writing the reply

Write short declarative sentences with no long dash and no colon as a connector. Lead with what changes for the user. Give each claim its evidence or a label (measured, inferred, or guess). Never hand the human a check you could run.

## Playbooks

Match the task to a playbook and open its steps in the file below, then copy its steps into the plan tool first. Large, cross-cutting, or unattended work, or a task no playbook fits, routes to [figure-it-out](../workflows/figure-it-out.md).

[Investigation](../playbooks/investigation.md), [Bug fix](../playbooks/bug-fix.md), [Perf issue](../playbooks/perf-issue.md), [Hillclimb](../playbooks/hillclimb.md), [Runtime forensics](../playbooks/runtime-forensics.md), [Trace forensics](../playbooks/trace-forensics.md), [Feature](../playbooks/feature.md), [Refactoring](../playbooks/refactoring.md), [Prototype](../playbooks/prototype.md), [Visual parity](../playbooks/visual-parity.md), [Authoring a skill](../playbooks/authoring-a-skill.md), [Eval](eval.md), [Babysit](../playbooks/babysit.md), [Shipping](../playbooks/shipping.md), [Autonomous run](../playbooks/autonomous-run.md), [Autopilot-full](../playbooks/autopilot-full.md), [Autopilot-stack](../playbooks/autopilot-stack.md), [Session pickup](../playbooks/session-pickup.md), [Pause safely](../playbooks/pause-safely.md), [Multi-phase plan](../playbooks/multi-phase-plan.md), [Worktree cleanup](../playbooks/worktree-cleanup.md), [Opening a PR](../playbooks/opening-a-pr.md).
