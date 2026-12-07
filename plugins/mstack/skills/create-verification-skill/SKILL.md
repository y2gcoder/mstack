---
name: create-verification-skill
description: "Create and run a project-local skill that verifies the real user path."
disable-model-invocation: true
argument-hint: "[app or feature]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# create-verification-skill

Follow the [mstack entry point instructions](../mstack/references/run-pstack.md) for [create-verification-skill](../mstack/upstream/pstack/skills/create-verification-skill/SKILL.md), using the user's arguments as the task.

During generation, add the [verification report workflow](../mstack/references/verification-report.md) to the generated skill's Evidence section. Resolve the reporting helper from the installed mstack package at run time, record where the report will survive teardown, and generate and open it in the end-to-end proof. Apply the same reporting workflow when running an existing project verification skill.
