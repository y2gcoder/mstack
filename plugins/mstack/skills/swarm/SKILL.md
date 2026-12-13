---
name: swarm
description: "Split work across workers or race several attempts, then collect the results."
disable-model-invocation: true
argument-hint: "[task and worker slices or race]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# swarm

Follow the [mstack entry point instructions](../mstack/references/run-workflow.md). Run the [swarm workflow](../mstack/workflows/swarm.md) on the user's arguments.
