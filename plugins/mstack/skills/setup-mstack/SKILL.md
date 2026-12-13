---
name: setup-mstack
description: Show and configure model, effort, runtime, and execution adapter for mstack roles and panels. Apply a reasoning budget, set or clear individual preferences, and check project verification.
disable-model-invocation: true
argument-hint: "[show | apply recommended [large|medium|small] | set <role> <model> <effort> [<model> <effort> ...] | set <role> --seat '<model> <effort> runtime=<id> harness=<id>' | clear <role>]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# setup-mstack

Run this workflow on explicit invocation. Read [model profiles](../mstack/references/model-profiles.md) and the current runtime adapter, [Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md), relative to this skill's directory.

## Show

With no arguments or with `show`, use [role-execution.py](../mstack/scripts/role-execution.py) through the [shared execution procedure](../mstack/references/worker-execution.md#resolve-a-role). Run `show` in the current project with the active runtime. Pass confirmed native session evidence and any explicit Rex coordinator block as described there. On a local Orca target, use the installed orchestration skill for target and permission checks. Report other targets as unconfirmed until checked on their execution host.

Show the budget, per-budget defaults, saved settings, explicit inheritance and resolved settings. Identify ordered seats and judge candidates. Show each combination's installed, authenticated and target/permission checks where exposed. Label unconfirmed checks and model/effort pairs. `ready` means preflight succeeded for the reported capability. Actual execution is confirmed after launch. Show the reasons for blocked routes and mark active-session values that cannot be observed. Do not create a worker or checkout for inspection. Check **Project verification** below.

## Update

- `set <role> <model> <effort>` keeps the current runtime and native adapter. For a panel or pool, pass complete pairs in order.
- To specify routes, pass one quoted `--seat "MODEL EFFORT runtime=ID harness=ID"` per row. Append `fallback=RUNTIME/HARNESS/EFFORT/MODEL` inside the quoted seat for each permitted alternative in order. Offer only pairs confirmed for the selected combination. Both `inherit-parent inherit` and `auto inherit` work for the invoking runtime's native adapter.
- For `set` and `clear`, run [role-execution.py](../mstack/scripts/role-execution.py) with the same options as `show`. `clear <role>` removes only that role's rows, including malformed rows. A retired role can be cleared. Show the saved path and the updated effective role. For existing profiles, `pr-verifier` now owns independent PR verification. To reuse a former Swarm preference for verification, set the same value once for `pr-verifier`.
- `apply recommended [large|medium|small]` changes the budget for unset roles. With no budget argument, offer the choices and confirm the preview before saving. An explicit budget authorizes the update. Run [update-budget.py](scripts/update-budget.py) with the resolved profile path and budget. Check the result with `show` and check **Project verification** below.

## Project verification

For `show`, include the same read-only project adapter report as [setup-project show](../setup-project/SKILL.md#show), including which file supplies each slot and any peer-only adapter warning.

Read the project's instructions and use [verification skill lookup](../mstack/references/verification-skills.md#lookup) to inspect the active adapter, project-local skills, and documented verification harnesses. Check for both:

- A skill or repeatable harness that launches the project, exercises its real user-facing path, and checks an expected result. A usage example alone leaves verification unconfigured. Report the path to the existing workflow, or offer [create-verification-skill](../create-verification-skill/SKILL.md).
- A project skill or documented check that runs a model checker, proof, or other formal verifier. Report what property it checks, or offer [create-formal-verification-skill](../create-formal-verification-skill/SKILL.md).

Report an unavailable project context separately from a missing check. Give only the generation commands for missing checks and use the current runtime's invocation syntax. When the user explicitly requests generation, run the corresponding mstack generator. Follow its placement and proof instructions before reporting it ready.
