---
name: setup-mstack
description: Show recommended, saved, and inherited model and effort pairs for mstack roles and panels. Set or clear those preferences on request.
disable-model-invocation: true
argument-hint: "[show | set <role> <model> <effort> [<model> <effort> ...] | clear <role>]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# setup-mstack

Run this workflow on explicit invocation. Read [model profiles](../mstack/references/model-profiles.md) and the current runtime adapter, [Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md), relative to this skill's directory.

1. Open the current runtime's profile if it exists. With no arguments or with `show`, build the entire report from a view of the profile containing only rows whose keys appear in **Roles**. Treat every other row as absent throughout inspection. Omit any mention of those rows, including their keys and values, from tables, summaries, and notes. List the keys in **Roles**, their saved values in order, and their effective settings. Label an inherited session pair as `current session` unless its values are confirmed. Show `skip cross-judging` as the effective setting for an unset cross-judge pool. Mark the three panels and the cross-judge pool so users can find the list settings. Use the adapter's **Available settings** to show confirmed efforts per model and any limits of this session. If the profile has no valid settings for the listed keys, include **First-run recommendations**. Keep inspection read-only.
2. `set <role> <model> <effort>` sets a single pair. For a panel or pool, `set <role> <model> <effort> [<model> <effort> ...]` replaces the complete list in the given order and accepts one or more pairs. For both `set` and `clear`, reject keys outside **Roles**. Reject incomplete pairs and extra pairs on single-value roles. Validate every model and its effort against the current runtime's supported combinations before writing anything. Allow `inherit-parent inherit` and `auto inherit` as explicit inheritance pairs. In a cross-judge pool these entries are always skipped. Ask for the exact role or values only when they are missing or cannot be confirmed.
3. For `set` or `clear <role>`, reread the profile just before editing. In one edit, replace or remove only the rows whose first field exactly matches that key, including malformed rows for that key. Preserve the other rows and their order. Clearing a role or panel restores session inheritance. Clearing the cross-judge pool skips cross-judging. Clearing an absent key needs no write. Use ordinary file tools, preserving the runtime's permissions and asking through its normal controls if necessary.
4. Read back and show the affected role, its saved pairs or the setting that applies when unset, and the profile path. The adapters use this file for future delegations, including in new sessions.

## First-run recommendations

Show one recommendation for each role and list key beside its current effective setting. Mark recommendations as suggestions. Use only model and effort pairs confirmed by the active runtime and accepted for delegation.

- Start with a balanced profile. Use a lightweight model at medium effort for routine exploration and evidence collection, a general-purpose model at medium or high for implementation, and a stronger model at high for hard tasks, synthesis, review, and judgment. Choose by the role's assignment and the confirmed catalog. Use the closest supported effort at or below the target. When the catalog confirms no suitable pair, suggest `inherit-parent inherit` for that role.
- Suggest two ordered pairs for each panel. Prefer two confirmed model families when available. Name repeated or inherited slots as separate attempts when they use the same model. For the Arena cross-judge pool, recommend only confirmed models from known families different from the parent. If none can be verified, show that a judge needs a confirmed alternative.
- Explain the recommendation in a few words where it helps choose a setting. End with a copyable `set` example using a suggested pair or list. The existing `set` command validates and saves any choice the user makes.
