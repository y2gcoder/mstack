---
name: setup-mstack
description: List, set, or clear the models and reasoning effort mstack uses for investigation, implementation, and review delegates.
disable-model-invocation: true
argument-hint: "[show | set <role> <model> <effort> | clear <role>]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# setup-mstack

Run this workflow on explicit invocation. Read [model profiles](../mstack/references/model-profiles.md) and the current runtime adapter, [Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md), relative to this skill's directory.

1. Open the current runtime's profile if it exists. Show the saved model and effort for each of `investigation`, `implementation`, and `review`. Show missing roles as inheriting the session. Use the adapter's **Available settings** section to present or confirm the model and effort pairs that the current runtime can use for delegation.
2. With no arguments or with `show`, display the profile and available choices. If a change is requested, establish the role and either a supported model and effort pair to set or an explicit request to clear that role. Show the pending change and ask for confirmation if the user has yet to specify the exact change. Leave the profile alone when the user is only inspecting it.
3. Before a set, confirm both values for the current runtime and selected model. When you cannot confirm a value, ask the user to check it using the adapter's instructions. Before either change, reread the profile and update only the affected role. For a set, add or replace that row. For a clear, remove that role's rows so it inherits the session again. A clear of a missing role is already satisfied. Use ordinary file tools, preserving the runtime's permissions and asking through its normal controls if necessary.
4. Read back and show the saved role settings and the profile path. The adapter reads that path for work in this and future sessions.
