# Model settings interface

Use [role-execution.py](../scripts/role-execution.py) to read and update the invoking runtime's [model profile](model-profiles.md). Run it with the active runtime as `--parent codex` or `--parent claude`. Use [caller session evidence](worker-execution.md#resolve-a-role) for an effective execution preview. The workflow that launches a worker rechecks the actual target.

- `show` reads the profile, catalogs and caller context. Use `capabilities[].models` to list supported pairs by runtime and `roles` to report defaults and saved values. Combine repeated catalog entries. Entries with `explicit_only` are available for saved preferences and stay out of automatic defaults. Codex may list an ID only for explicit use even when the normal picker hides it. Show which runtime catalog or active session confirmed the pair. A model can be saved even when the current session has no way to launch its runtime. Include the blocked reason from that role's attempts. Do not start workers, create worktrees or change profiles.
- `set ROLE MODEL EFFORT [MODEL EFFORT ...]` replaces the role's preferences. The resolver identifies each model's runtime from the catalog. A fully qualified model ID resolves an ambiguous alias. Both inheritance aliases use the invoking session.
- Store the requested models and efforts when a pair is confirmed. If the current execution path is blocked, report its reason and keep the selected models. Add an executor override only when the operator explicitly requests one.
- `clear ROLE` removes only that role's rows. After an update, show the saved path and updated settings.
- Use [update-budget.py](../../setup-mstack/scripts/update-budget.py) with Python 3, the resolved profile path and the selected budget. Then run `show` again.

Claude Code can provide account-specific model IDs for its aliases. The external worker keeps the saved alias, including a supported `[1m]` suffix. `opusplan` follows Claude Code's current permission mode. The native Claude Agent path can use `best` or `default` through a family alias when the active session confirms the same model and effort.

A catalog confirms model and effort metadata. Provider access, workspace restrictions, and the model and effort actually applied are checked when a worker runs.
