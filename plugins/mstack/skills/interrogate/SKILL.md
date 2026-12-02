---
name: interrogate
description: "Run an adversarial review and reproduce each proposed finding."
disable-model-invocation: true
argument-hint: "[change or design]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# interrogate

Follow the [mstack entry point instructions](../mstack/references/run-pstack.md) for [interrogate](../mstack/upstream/pstack/skills/interrogate/SKILL.md), using the user's arguments as the task.

Use the `interrogate-reviewers` panel when native delegation is available. Run the panel for narrow claims too. Reproduce each finding in the parent as the bundled playbook specifies. If a required reviewer or isolated execution surface is unavailable, report the resulting verification limit.
