---
name: setup-mstack
description: Show and configure models and reasoning effort for mstack roles and panels. Apply a reasoning budget, set or clear individual preferences, and check project verification.
disable-model-invocation: true
argument-hint: "[show | apply recommended [large|medium|small] | set <role> <model> <effort> [<model> <effort> ...] | clear <role>]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# setup-mstack

Run this workflow on explicit invocation. Read [model profiles](../mstack/references/model-profiles.md) for roles and defaults.

## Show

With no arguments or with `show`, use the [model settings interface](../mstack/references/model-settings.md). Group confirmed model choices by runtime. Show the budget, per-budget defaults, saved settings and explicit inheritance. Show how roles would run in the current session and why a saved model is blocked when applicable. Keep ordered panel seats and judge candidates.

## Update

- `set <role> <model> <effort>` stores the chosen model and effort. For a panel or pool, pass complete pairs in order. Seats may use models from different runtimes. Use a canonical model ID if a name is ambiguous.
- `clear <role>` removes only that role's rows, including malformed rows. A retired role can be cleared. Show the saved path and the updated effective role. For existing profiles, copy the old Swarm preference to `pr-verifier` if you want to keep using it for independent PR verification.
- `apply recommended [large|medium|small]` changes the budget for unset roles. With no budget argument, offer the choices and confirm the preview before saving. An explicit budget authorizes the update. Check the result with `show` and check **Project verification** below.

Use the [model settings interface](../mstack/references/model-settings.md) to read and update preferences. Check **Project verification** for `show` and after applying recommendations.

## Project verification

For `show`, include the same read-only project adapter report as [setup-project show](../setup-project/SKILL.md#show), including which file supplies each slot and any peer-only adapter warning.

Read the project's instructions and use [verification skill lookup](../mstack/references/verification-skills.md#lookup) to inspect the active adapter, project-local skills, and documented verification harnesses. Check for both:

- A skill or repeatable harness that launches the project, exercises its real user-facing path, and checks an expected result. A usage example alone leaves verification unconfigured. Report the path to the existing workflow, or offer [create-verification-skill](../create-verification-skill/SKILL.md).
- A project skill or documented check that runs a model checker, proof, or other formal verifier. Report what property it checks, or offer [create-formal-verification-skill](../create-formal-verification-skill/SKILL.md).

Report an unavailable project context separately from a missing check. Give only the generation commands for missing checks and use the current runtime's invocation syntax. When the user explicitly requests generation, run the corresponding mstack generator. Follow its placement and proof instructions before reporting it ready.
