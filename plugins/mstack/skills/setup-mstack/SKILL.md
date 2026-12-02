---
name: setup-mstack
description: List, set, or clear the model and reasoning effort pairs mstack uses for delegation roles, panels, and Arena cross-judging.
disable-model-invocation: true
argument-hint: "[show | set <role> <model> <effort> [<model> <effort> ...] | clear <role>]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# setup-mstack

Run this workflow on explicit invocation. Read [model profiles](../mstack/references/model-profiles.md) and the current runtime adapter, [Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md), relative to this skill's directory.

1. Open the current runtime's profile if it exists. With no arguments or with `show`, list all specific and legacy keys from **Roles**, their saved values in order, and the effective fallback for unset keys. Label an inherited session pair as `current session` unless its values are confirmed. Mark the three panels and the cross-judge pool so users can find the list settings. Use the adapter's **Available settings** to show confirmed efforts per model and any limits of this session. Leave the profile alone when inspecting it.
2. `set <role> <model> <effort>` sets a single pair. For a panel or pool, `set <role> <model> <effort> [<model> <effort> ...]` replaces the complete list in the given order and accepts one or more pairs. Reject unknown keys, incomplete pairs, and extra pairs on single-value roles. Validate every model and its effort against the current runtime's supported combinations before writing anything. Allow `inherit-parent inherit` and `auto inherit` as explicit inheritance pairs. In a cross-judge pool these entries are always skipped. Ask for the exact role or values only when they are missing or cannot be confirmed.
3. For `set` or `clear <role>`, reread the profile just before editing. In one edit, replace or remove only the rows whose first field exactly matches that key, including malformed rows for that key. Preserve the other rows and their order. Clear restores the fallback described in **Resolve at delegation**. Clearing an absent key needs no write. Use ordinary file tools, preserving the runtime's permissions and asking through its normal controls if necessary.
4. Read back and show the affected role, its saved pairs or fallback, and the profile path. The adapters use this file for future delegations, including in new sessions.
