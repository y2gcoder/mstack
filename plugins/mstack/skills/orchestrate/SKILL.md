---
name: orchestrate
description: "Coordinate dependent tasks and independent verification across worker sessions."
disable-model-invocation: true
argument-hint: "[goal, tasks, and dependencies]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# orchestrate

Follow the [mstack entry point instructions](../mstack/references/run-workflow.md). Run the [orchestrate workflow](../mstack/workflows/orchestrate.md) on the user's arguments.
