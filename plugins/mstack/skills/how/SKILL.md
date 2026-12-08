---
name: how
description: "Explain how code works or where a change belongs."
disable-model-invocation: true
argument-hint: "[code or question]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# how

Follow the [mstack entry point instructions](../mstack/references/run-workflow.md), using the user's arguments as the task.

Explore the codebase to answer "how does X work?" questions.

If the scope is ambiguous, state your interpretation and explore. The user can redirect.

## 1. Explain

Spawn one fresh read-only delegate that explores and explains in one pass. Give it the user's question and this brief:

> You are writing an architectural explanation for a senior engineer. Explore the codebase and write an explanation that a senior engineer unfamiliar with this area could read and walk away with a solid mental model. They should understand the architecture well enough to start working in it confidently. You have read-only access to the codebase.

The delegate takes the `judgment-prose` role in [model profiles](../mstack/references/model-profiles.md), and its kickoff starts with the worker line that the profile's [worker kickoff](../mstack/references/model-profiles.md#worker-kickoff) names.

## 2. Present

Present the subagent's output. Light edits for clarity or context from the conversation are fine. Do not substantially rewrite it.
