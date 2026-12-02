---
name: help
description: "Find mstack skills, invocation syntax, and the entry point for a task."
disable-model-invocation: true
argument-hint: "[task or skill]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# mstack help

Use the table below as the list of standalone commands shipped by this installed copy of mstack. Every table entry is explicitly selectable in the Codex skill picker and callable as a named slash command in Claude Code. A turn’s list of skills eligible for automatic invocation can omit explicitly selectable commands. If authoritative runtime registration metadata is available, use it to check whether the installed commands are enabled in this session. Show the relevant commands for the current runtime. In Codex, select `$mstack:<name>` in the skill picker. In Claude Code, enter `/mstack:<name>`. With no arguments, show the whole list. With a task or question, recommend the matching command and give one invocation the user can send.

| Skill | Use it to |
| --- | --- |
| [moonpa-mode](../moonpa-mode/SKILL.md) | Pick and run the engineering playbook for a task. |
| [setup-mstack](../setup-mstack/SKILL.md) | Configure models and reasoning effort, and find project verification setup. |
| [how](../how/SKILL.md) | Understand code flow or where a change belongs. |
| [interrogate](../interrogate/SKILL.md) | Challenge a change or design and reproduce findings. |
| [sharpen](../sharpen/SKILL.md) | Rewrite a task prompt with concrete methods, evidence, and experiments. |
| [reframe](../reframe/SKILL.md) | Learn expert terms for a problem and rewrite its description with verified sources. |
| [create-verification-skill](../create-verification-skill/SKILL.md) | Create a project skill that drives the real CLI, UI, or service. |
| [create-formal-verification-skill](../create-formal-verification-skill/SKILL.md) | Create a project skill that checks an invariant. |
| [statechart](../statechart/SKILL.md) | Check a TLA+ state model or visualize and audit a Lean 4 proof. |
| [eval](../eval/SKILL.md) | Compare how changes affect agent behavior in fresh sessions. |
| [verify-pr](../verify-pr/SKILL.md) | Run independent PR verification or check whether evidence covers the current revision. |
| [help](SKILL.md) | Find a command. |

For another workflow, read [bundled pstack help](../mstack/upstream/pstack/skills/poteto-help/SKILL.md) and the linked source for that workflow. Show how to name it in a `moonpa-mode` request. Help produces command guidance. Run the workflow when the user invokes it.
