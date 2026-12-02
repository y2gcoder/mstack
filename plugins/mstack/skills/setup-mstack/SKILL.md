---
name: setup-mstack
description: Show recommended, saved, and inherited model and effort pairs for mstack roles and panels. Apply the recommended profile, set or clear individual preferences, and check project verification.
disable-model-invocation: true
argument-hint: "[show | apply recommended | set <role> <model> <effort> [<model> <effort> ...] | clear <role>]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# setup-mstack

Run this workflow on explicit invocation. Read [model profiles](../mstack/references/model-profiles.md) and the current runtime adapter, [Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md), relative to this skill's directory.

1. Open the current runtime's profile if it exists. With no arguments or with `show`, build the entire report from a view of the profile containing only rows whose keys appear in **Roles**. Treat every other row as absent throughout inspection. Omit any mention of those rows, including their keys and values, from tables, summaries, and notes. List the keys in **Roles**, their saved values in order, and their effective settings. Label an inherited session pair as `current session` unless its values are confirmed. Show `skip cross-judging` as the effective setting for an unset cross-judge pool. Mark the three panels and the cross-judge pool so users can find the list settings. Use the adapter's **Available settings** to show confirmed efforts per model and any limits of this session. If the profile has no valid settings for the listed keys, include **First-run recommendations**. Keep inspection read-only. On a first-run report, also check **Project verification** below.
2. `set <role> <model> <effort>` sets a single pair. For a panel or pool, `set <role> <model> <effort> [<model> <effort> ...]` replaces the complete list in the given order and accepts one or more pairs. For both `set` and `clear`, reject keys outside **Roles**. Reject incomplete pairs and extra pairs on single-value roles. Validate every model and its effort against the current runtime's supported combinations before writing anything. Allow `inherit-parent inherit` and `auto inherit` as explicit inheritance pairs. In a cross-judge pool these entries are always skipped. Ask for the exact role or values only when they are missing or cannot be confirmed.
3. For `set` or `clear <role>`, reread the profile just before editing. In one edit, replace or remove only the rows whose first field exactly matches that key, including malformed rows for that key. Preserve the other rows and their order. Clearing a role or panel restores session inheritance. Clearing the cross-judge pool skips cross-judging. Clearing an absent key needs no write. Use ordinary file tools, preserving the runtime's permissions and asking through its normal controls if necessary.
4. `apply recommended` saves the recommendations in one operation. Treat the command or the user's explicit acceptance of the displayed profile as authorization. Resolve the recommendations from this runtime again and validate the full set of pairs before editing. Reread the file immediately before writing. Add rows only for role keys that have no row in the file. Preserve all existing rows and their order, including explicit inheritance, unknown keys, and malformed rows. Report any malformed roles that need a deliberate `set` or `clear`. Skip a cross-judge pool with no confirmed candidates. If inspection or validation fails, report the reason before attempting any write.
5. After a write, read back the profile and show which roles changed, their saved or effective pairs, and the profile path. If there were no changes, report that result. A new session uses the same profile. After `apply recommended`, check **Project verification** below.

## First-run recommendations

Use this table for both `show` and `apply recommended`. Resolve the three model categories with the active adapter. Use the named effort or the highest confirmed lower effort in the order `low`, `medium`, `high`. Use `inherit-parent inherit` when no pair is confirmed. When the user accepts the displayed profile in this session, revalidate and save those same pairs. If availability changed, show the updated choices before saving.

| Roles | Recommendation |
| --- | --- |
| `how-explorer`, `why-investigators` | Lightweight, medium |
| `hillclimb`, `reflect-tooling`, `swarm-workers` | General-purpose, medium |
| `feature-refactoring`, `bug-fix`, `perf-issue` | General-purpose, high |
| `judgment-prose`, `hardest-tasks`, `how-explainer`, `why-synthesizer`, `reflect-judgment` | Judgment, high |
| `arena-runners`, `architect-runners`, `interrogate-reviewers` | Judgment high, then general-purpose high |
| `arena-cross-judge-pool` | Judgment high, general-purpose high, then lightweight medium, in that order. Keep confirmed model pairs from distinct families. Save the same ordered candidates across sessions. Arena filters them against its parent model when it runs. |

Show each suggestion beside the effective setting. Identify repeated or inherited panel slots as separate attempts. Give the current runtime's invocation with `apply recommended` to accept the profile in one step. Keep `set` available for a single role or panel.

## Project verification

Read the project's instructions and inspect project-local skills and documented verification harnesses. Check for both:

- A skill or harness that launches the project and exercises its real user-facing path. Report the path to the existing workflow, or offer [create-verification-skill](../create-verification-skill/SKILL.md).
- A project skill or documented check that runs a model checker, proof, or other formal verifier. Report what property it checks, or offer [create-formal-verification-skill](../create-formal-verification-skill/SKILL.md).

Report an unavailable project context separately from a missing check. Give only the generation commands for missing checks and use the current runtime's invocation syntax. When the user explicitly requests generation, run the corresponding bundled workflow with the runtime adapter. Save the skill in the project's skill directory and run its prescribed proof before reporting it ready.
