---
name: arena
description: "Generate independent candidates for one brief, then judge and combine their work."
disable-model-invocation: true
argument-hint: "[brief and expected artifact]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# arena

Follow the [mstack entry point instructions](../mstack/references/run-workflow.md). Run the [arena workflow](../mstack/workflows/arena.md) on the user's arguments.
