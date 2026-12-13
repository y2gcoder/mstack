---
name: setup-mstack
description: Show default, saved, inherited, and effective model and effort pairs for mstack roles and panels. Apply a reasoning budget, set or clear individual preferences, and check project verification.
disable-model-invocation: true
argument-hint: "[show | apply recommended [large|medium|small] | set <role> <model> <effort> [<model> <effort> ...] | clear <role>]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# setup-mstack

Run this workflow on explicit invocation. Read [model profiles](../mstack/references/model-profiles.md) and the current runtime adapter, [Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md), relative to this skill's directory.

## Show

With no arguments or with `show`, read the profile and report the active budget and the confirmed native model/effort choices from [available settings](../mstack/references/available-settings.md). Use [Resolve defaults](../mstack/references/model-profiles.md#resolve-defaults) to show the recommendations for all three budgets and the current budget's default for each role. In the roles table distinguish the default, saved custom pairs, explicit inheritance, and the effective setting. Preserve list order and identify the panel seats and the ordered pool for one judge.

Label an inherited pair as `current session` unless its values are confirmed. Explain missing pairs or rejected overrides and list confirmed alternatives. For the pool, show the effective candidates and the predicted selection or skip reason if parent eligibility is known. Confirm the actual judge only at delegation.

Keep inspection read-only. Keep unknown keys and their values out of the report. If retired keys occur, add one note with the count of those rows, their keys and the `clear <key>` command. Report malformed rows for current roles. Check **Project verification** below.

## Update

- `apply recommended [large|medium|small]` applies the budget to every unset role. With no budget argument, offer those three options with their current recommendations and identify the active budget. Ask for the budget and confirm the preview before applying. An explicit budget on the command or explicit acceptance of the displayed budget and choices authorizes the previewed update. If the catalog changes after preview, show the revised choices before saving. Reject an unknown budget. Show any defaults that will inherit or candidates the pool will omit, with the reason and available alternatives.
- For `apply recommended`, run [update-budget.py](scripts/update-budget.py) with Python 3. Pass the resolved profile path and the selected budget as separate arguments. The script writes the budget with an actual line terminator and preserves every existing role row and its order. If Python is unavailable, use the runtime’s file tools and verify the saved line by parsing the file again. If the command fails, read the error and check the profile before reporting a result. Existing rows from older setup runs count as saved values. Use `clear <role>` to switch a saved role back to the budget's default.
- `set <role> <model> <effort>` replaces one role. A panel or pool takes one or more complete pairs in the requested order. Reject unknown keys, incomplete pairs and extra pairs for single roles. Validate requested pairs against the current native catalog and delegation tool. Allow `inherit-parent inherit` and `auto inherit` as explicit inheritance. Arena skips these entries when choosing a judge.
- `clear <role>` removes only rows for that role, including malformed ones. The role immediately resolves through the default budget. Also accept the explicitly retired keys for cleanup. Clearing an absent key needs no write.

For edits through file tools, reread the current profile before editing. Change only the budget line or role rows targeted by the command in one edit. Preserve unrelated lines and avoid a write when there is no change. After a write, read back the profile and show the updated budget or role, its effective setting, and the path. For a budget change or a clear, run [Resolve defaults](../mstack/references/model-profiles.md#resolve-defaults) for the affected roles before reporting the effective settings. After `apply recommended`, check **Project verification** below.

## Project verification

For `show`, include the same read-only project adapter report as [setup-project show](../setup-project/SKILL.md#show), including which file supplies each slot and any peer-only adapter warning.

Read the project's instructions and use [verification skill lookup](../mstack/references/verification-skills.md#lookup) to inspect the active adapter, project-local skills, and documented verification harnesses. Check for both:

- A skill or repeatable harness that launches the project, exercises its real user-facing path, and checks an expected result. A usage example alone leaves verification unconfigured. Report the path to the existing workflow, or offer [create-verification-skill](../create-verification-skill/SKILL.md).
- A project skill or documented check that runs a model checker, proof, or other formal verifier. Report what property it checks, or offer [create-formal-verification-skill](../create-formal-verification-skill/SKILL.md).

Report an unavailable project context separately from a missing check. Give only the generation commands for missing checks and use the current runtime's invocation syntax. When the user explicitly requests generation, run the corresponding mstack generator. Follow its placement and proof instructions before reporting it ready.
