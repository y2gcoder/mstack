---
name: eval
description: "Evaluate how a skill, prompt, or workflow change affects agent behavior in fresh sessions."
disable-model-invocation: true
argument-hint: "[behavior or variants to evaluate]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# Eval

Before writing an Eval plan or starting a run, open the full [mstack Eval playbook](../mstack/references/eval.md) and the active runtime adapter ([Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md)). Resolve the links from this skill's directory and use file tools to read both files. Then use the user's arguments to define the behavior and variants to evaluate.
