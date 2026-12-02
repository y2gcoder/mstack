---
name: sharpen
description: "Deepen a task without expanding its scope, then rewrite the prompt."
disable-model-invocation: true
argument-hint: "[prompt to rewrite]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# sharpen

Follow the [mstack entry point instructions](../mstack/references/run-pstack.md) for [sharpen](../mstack/upstream/pstack/skills/sharpen/SKILL.md), using the user's arguments as the prompt to rewrite.
