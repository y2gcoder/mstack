---
name: eval
description: "Evaluate how a skill, prompt, or workflow change affects agent behavior in fresh sessions."
disable-model-invocation: true
argument-hint: "[behavior or variants to evaluate]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# Eval

Read the [mstack Eval playbook](../mstack/references/eval.md) and the active runtime adapter ([Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md)). Use the user's arguments to define the behavior and variants to evaluate.
