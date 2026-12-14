---
name: interrogate
description: "Run an adversarial review and reproduce each proposed finding."
disable-model-invocation: true
argument-hint: "[change or design]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# interrogate

Follow the [mstack entry point instructions](../mstack/references/run-workflow.md), using the user's arguments as the task.

Resolve the `interrogate-reviewers` panel through [worker execution](../mstack/references/worker-execution.md). Run the panel for narrow claims too. Reproduce each finding in the parent as this workflow specifies. If a required reviewer or isolated execution surface is unavailable, report the resulting verification limit.

Adversaries try to break a change or a design. A finding survives only when a run proves it. Report the findings. Do not apply fixes.

## Frame

The scope is what the user names. Otherwise it is the branch diff from its merge base with the base branch, through the working tree. State the intent with the [in-your-own-words](../in-your-own-words/SKILL.md) skill, from the user's message, the commits, and the PR description. Ask the user when the intent is unclear.

## Fan out

Run Phase A steps 3 and 4 and Phase B of the [arena](../mstack/workflows/arena.md) workflow, with four changes. Use the `interrogate-reviewers` panel in place of `arena-runners` ([model profiles](../mstack/references/model-profiles.md)). Copy the scope's uncommitted changes into each worktree. Spawn each adversary as a fresh delegate whose kickoff starts with the [worker kickoff](../mstack/references/model-profiles.md#worker-kickoff) line. In place of the arena task and rationale, give each adversary the scope, the intent, and this brief:

> Break this change. Prove each finding with a run against the real code, such as a failing test, a repro script, or command output that shows the wrong behavior. For a design or plan, run a prototype or probe the current tree. Keep repros in your own worktree. Report each finding with a title, the exact command, the output it printed, and the output the intent requires. Leave out anything you did not run. That covers style, naming, structure, and risks that need a future change to matter. No findings is a valid result.

## Verify

Verify each finding per arena Phase F by rerunning its command. Keep a finding when the output shows the failure and the failure breaks the intent. Drop the rest. Merge findings that share a root cause.

Skip arena Phases C, D, and E. Adversaries find different failures, so the verdict keeps every verified finding, not one adversary's list.

## Output

- **Intent**: the restatement.
- **Findings**: for each verified finding, the command, its output, how it breaks the intent, and the adversaries that found it. Say "no verified findings" when none survive.
- **Dropped**: for each adversary, the count of dropped findings and why.
