---
name: create-verification-skill
description: "Create and run a project-local skill that verifies the real user path."
disable-model-invocation: true
argument-hint: "[app or feature]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# create-verification-skill

Follow the [mstack entry point instructions](../mstack/references/run-pstack.md) for [create-verification-skill](../mstack/upstream/pstack/skills/create-verification-skill/SKILL.md), using the user's arguments as the task.

During generation, add the [verification report workflow](../mstack/references/verification-report.md) to the generated skill's Evidence section. Have the skill resolve the installed mstack references at run time and follow the active project's Verification report slot when present. Record where local evidence will survive teardown, then generate and open the report in the end-to-end proof. Apply the same workflow and adapter lookup when running an existing project verification skill.
