# Run a bundled pstack skill

Resolve paths from the installed skill and reference files. The pstack root is [../upstream/pstack/](../upstream/pstack/).

1. Read the adapter for this session ([Codex](codex.md) or [Claude Code](claude-code.md)), the [external action stages](external-actions.md), and bundled [poteto-mode](../upstream/pstack/skills/poteto-mode/SKILL.md). Resolve and read the [project adapter](project-adapter.md) and apply its slots to the skill. Then read the linked upstream skill in full and run it directly on the user's arguments.
2. Resolve the upstream skill's own links relative to its bundled location. When it calls a second skill, open that bundled file. Apply the runtime adapter and project instructions to tool names, paths, and model settings. Apply the external action stages to every external write.
3. Before launching any delegates, resolve each workflow role in [model profiles](model-profiles.md). Use native calls and verify their actual settings where the runtime records them.
4. When giving a follow-up command, use the namespaced entry points in [mstack help](../../help/SKILL.md). For other bundled workflows, show a `moonpa-mode` invocation that names the workflow.
