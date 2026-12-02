---
name: create-formal-verification-skill
description: "Create a project-local formal verification skill for a specific invariant."
disable-model-invocation: true
argument-hint: "[behavior or invariant]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# create-formal-verification-skill

Follow the [mstack entry point instructions](../mstack/references/run-pstack.md) for [create-formal-verification-skill](../mstack/upstream/pstack/skills/create-formal-verification-skill/SKILL.md), using the user's arguments as the task.

When the generated project skill refers to statechart, use `$mstack:statechart` in Codex or `/mstack:statechart` in Claude Code. Keep the launcher path inside the mstack skill.

Run the original and broken samples in a fresh scratch directory and clean up only that directory. Read back the generated skill and check that its documented outcomes match the actual proof and counterexample.
