# Run an mstack workflow

Resolve paths from the installed skill and reference files. This applies to every standalone skill that points here and to any named workflow that `moonpa-mode` runs.

1. Read the adapter for this session ([Codex](codex.md) or [Claude Code](claude-code.md)), the [external action stages](external-actions.md), and the [engineering rules](engineering-rules.md). Resolve and read the [project adapter](project-adapter.md) and apply its slots to the workflow. Then read the workflow in full and run it directly on the user's arguments.
2. Resolve the workflow's own links relative to its file. When it calls a second workflow, open that file. Apply the runtime adapter and project instructions to tool names, paths, and model settings. Apply the external action stages to every external write.
3. Before launching any delegates, resolve each workflow role in [model profiles](model-profiles.md). Use native calls and verify their actual settings where the runtime records them.
4. When giving a follow-up command, use the namespaced entry points in [mstack help](../../help/SKILL.md). For other workflows, show a `moonpa-mode` invocation that names the workflow.
