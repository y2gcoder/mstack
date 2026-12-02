---
name: reframe
description: "Find the expert terms for what you are building and rewrite your description using verified sources."
disable-model-invocation: true
argument-hint: "[description or files]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# reframe

Follow the [mstack entry point instructions](../mstack/references/run-pstack.md) for [reframe](../mstack/upstream/pstack/skills/reframe/SKILL.md), using the user's arguments as the task. Use the session's available web tools to open each source.
