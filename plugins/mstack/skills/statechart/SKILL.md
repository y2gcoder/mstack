---
name: statechart
description: "Check a TLA+ state model or audit a Lean 4 theorem and draw its dependency graph and proof tree."
disable-model-invocation: true
argument-hint: "[feature | SPEC.tla | FILE.lean THEOREM]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# statechart

Follow the [mstack entry point instructions](../mstack/references/run-pstack.md) for [statechart](../mstack/upstream/pstack/skills/statechart/SKILL.md), using the user's arguments as the task.
