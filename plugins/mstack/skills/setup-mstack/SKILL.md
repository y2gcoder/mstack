---
name: setup-mstack
description: Show recommended, saved, and inherited model and effort pairs for mstack roles and panels. Apply the recommended profile, set or clear individual preferences, and check project verification.
disable-model-invocation: true
argument-hint: "[show | apply recommended [large|medium|small] | set <role> <model> <effort> [<model> <effort> ...] | clear <role>]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# setup-mstack

Run this workflow on explicit invocation. Read [model profiles](../mstack/references/model-profiles.md) and the current runtime adapter, [Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md), relative to this skill's directory.

1. Open the current runtime's profile if it exists. With no arguments or with `show`, build the entire report from a view of the profile containing only rows whose keys appear in **Roles**. Treat every other row as absent throughout inspection. Omit any mention of those rows, including their keys and values, from tables, summaries, and notes, except rows whose key is one of the retired keys the model profiles name. Keep those out of the tables too. If the profile has any, add one note after the roles table with the number of ignored rows, their keys, and `clear <key>` to remove one, without their values, and add no note when it has none. List the keys in **Roles**, their saved values in order, and their effective settings. Label an inherited session pair as `current session` unless its values are confirmed. Show `skip cross-judging` as the effective setting for an unset cross-judge pool. Mark the two panels and the cross-judge pool so users can find the list settings. Use the current runtime's section of the [available settings](../mstack/references/available-settings.md) to show confirmed efforts per model and any limits of this session. If the profile has no valid settings for the listed keys, include **First-run recommendations**. Keep inspection read-only. Check **Project verification** below.
2. `set <role> <model> <effort>` sets a single pair. For a panel or pool, `set <role> <model> <effort> [<model> <effort> ...]` replaces the complete list in the given order and accepts one or more pairs. For both `set` and `clear`, reject keys outside **Roles**, except that `clear` also accepts the retired keys the model profiles name. Reject incomplete pairs and extra pairs on single-value roles. Validate every model and its effort against the current runtime's supported combinations before writing anything. Allow `inherit-parent inherit` and `auto inherit` as explicit inheritance pairs. In a cross-judge pool these entries are always skipped. Ask for the exact role or values only when they are missing or cannot be confirmed.
3. For `set` or `clear <role>`, reread the profile just before editing. In one edit, replace or remove only the rows whose first field exactly matches that key, including malformed rows for that key. Preserve the other rows and their order. Clearing a role or panel restores session inheritance. Clearing the cross-judge pool skips cross-judging. Clearing an absent key needs no write. Use ordinary file tools, preserving the runtime's permissions and asking through its normal controls if necessary.
4. `apply recommended [large|medium|small]` saves the recommendations in one operation. Default to `large` when the command has no budget or when showing first-run recommendations. Reject an unrecognized budget before editing. Treat the command or the user's explicit acceptance of the displayed profile as authorization. Resolve the recommendations from this runtime again and validate the full set of pairs before editing. Reread the file immediately before writing. Add rows only for role keys that have no row in the file. Preserve all existing rows and their order, including explicit inheritance, unknown keys, and malformed rows. Report any malformed roles that need a deliberate `set` or `clear`. Skip a cross-judge pool with no confirmed candidates. If inspection or validation fails, report the reason before attempting any write.
5. After a write, read back the profile and show which roles changed, their saved or effective pairs, and the profile path. If there were no changes, report that result. A new session uses the same profile. After `apply recommended`, check **Project verification** below.

## First-run recommendations

Use this table for both `show` and `apply recommended`. Resolve the three model categories with the active adapter. Use the effort ladder `xhigh`, `high`, `medium`, `low`. `large` uses the table's effort, `medium` moves down one rung and `small` moves down two, stopping at `low`. For each target, use the highest effort at or below it confirmed for that model. Use `inherit-parent inherit` when no pair is confirmed. When the user accepts the displayed profile in this session, revalidate and save those same pairs. If availability changed, show the updated choices before saving.

| Roles | Recommendation |
| --- | --- |
| `swarm-workers` | General-purpose, high |
| `feature-refactoring`, `bug-fix`, `perf-issue`, `hillclimb`, `judgment-prose` | Judgment, xhigh |
| `arena-runners`, `interrogate-reviewers` | Judgment high, then general-purpose high |
| `arena-cross-judge-pool` | Judgment high, general-purpose high, then lightweight medium, in that order. Keep confirmed model pairs from distinct families. Save the same ordered candidates across sessions. Arena filters them against its parent model when it runs. |

An explicit inheritance row uses the session for that role. Show each suggestion beside the effective setting. Identify repeated or inherited panel slots as separate attempts. Give the current runtime's invocation with `apply recommended` to accept the profile in one step. Keep `set` available for a single role or panel.

## Project verification

For `show`, include the same read-only project adapter report as [setup-project show](../setup-project/SKILL.md#show), including which file supplies each slot and any peer-only adapter warning.

Read the project's instructions and use [verification skill lookup](../mstack/references/verification-skills.md#lookup) to inspect the active adapter, project-local skills, and documented verification harnesses. Check for both:

- A skill or repeatable harness that launches the project, exercises its real user-facing path, and checks an expected result. A usage example alone leaves verification unconfigured. Report the path to the existing workflow, or offer [create-verification-skill](../create-verification-skill/SKILL.md).
- A project skill or documented check that runs a model checker, proof, or other formal verifier. Report what property it checks, or offer [create-formal-verification-skill](../create-formal-verification-skill/SKILL.md).

Report an unavailable project context separately from a missing check. Give only the generation commands for missing checks and use the current runtime's invocation syntax. When the user explicitly requests generation, run the corresponding mstack generator. Follow its placement and proof instructions before reporting it ready.
