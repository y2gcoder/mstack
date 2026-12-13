---
name: help
description: "Find mstack skills, invocation syntax, and the entry point for a task."
disable-model-invocation: true
argument-hint: "[task or skill]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# mstack help

The table below lists the standalone commands registered by this copy of the plugin. When asked whether a named workflow has a standalone command, look up its row and use the row to answer. The skill picker in Codex uses `$mstack:<name>`. Claude Code uses `/mstack:<name>`. Every standalone mstack skill requires explicit invocation.

With no arguments, show the whole table. When asked about a listed command, give the current runtime's invocation and any other invocation route the user requests.

| Skill | Use it to |
| --- | --- |
| [moonpa-mode](../moonpa-mode/SKILL.md) | Pick and run the engineering playbook for a task. |
| [setup-mstack](../setup-mstack/SKILL.md) | Configure role runtimes, execution adapters, models, and reasoning effort. Check project verification setup. |
| [setup-project](../setup-project/SKILL.md) | Create, show, or check this repository's project adapter. |
| [how](../how/SKILL.md) | Understand code flow or where a change belongs. |
| [in-your-own-words](../in-your-own-words/SKILL.md) | Restate the goal and the problem before starting work. |
| [architect](../architect/SKILL.md) | Compare designs before choosing types, interfaces, and module boundaries. |
| [arena](../arena/SKILL.md) | Compare independent attempts at one brief and combine their work. |
| [swarm](../swarm/SKILL.md) | Assign parallel slices or run a race, then collect the results. |
| [orchestrate](../orchestrate/SKILL.md) | Coordinate dependent tasks and independent verification across worker sessions. |
| [interrogate](../interrogate/SKILL.md) | Challenge a change or design and reproduce findings. |
| [sharpen](../sharpen/SKILL.md) | Rewrite a task prompt with concrete methods, evidence, and experiments. |
| [reflect](../reflect/SKILL.md) | Review a session and propose durable improvements to existing skills. You can also ask `moonpa-mode` to run reflect. |
| [reframe](../reframe/SKILL.md) | Learn expert terms for a problem and rewrite its description with verified sources. |
| [create-verification-skill](../create-verification-skill/SKILL.md) | Create a project skill that drives the real CLI, UI, or service. |
| [create-formal-verification-skill](../create-formal-verification-skill/SKILL.md) | Create a project skill that checks an invariant. |
| [statechart](../statechart/SKILL.md) | Check a TLA+ state model or visualize and audit a Lean 4 proof. |
| [eval](../eval/SKILL.md) | Compare how changes affect agent behavior in fresh sessions. |
| [verify-pr](../verify-pr/SKILL.md) | Run independent PR verification or check whether evidence covers the current revision. |
| [share-verification-report](../share-verification-report/SKILL.md) | Share an existing report with a link the intended viewer can open. |
| [help](SKILL.md) | Find a command. |

To connect a project's own tools and procedures, point the user to `setup-project` and the [project adapter](../mstack/references/project-adapter.md).

For project-specific static analysis recommendations, use `moonpa-mode` with a request to inspect the current project and recommend static analysis tools. This workflow returns advice.

For another workflow, read the [workflow catalog](../mstack/references/workflows.md), which lists every workflow a `moonpa-mode` request can name, the close calls between them, and the phrases that name a playbook. Show how to name it in a `moonpa-mode` request. Help produces command guidance. Run the workflow when the user invokes it.

To help word a first prompt, use [word the prompt](../mstack/references/prompting.md) and give at most one example from [prompts worth copying](../mstack/references/recipes.md), then link the file.
