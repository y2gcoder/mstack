---
name: interrogate
description: "Run an adversarial review and reproduce each proposed finding."
disable-model-invocation: true
argument-hint: "[change or design]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# interrogate

Follow the [mstack entry point instructions](../mstack/references/run-pstack.md) for [interrogate](../mstack/upstream/pstack/skills/interrogate/SKILL.md), using the user's arguments as the task.
