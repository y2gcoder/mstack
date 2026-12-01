# mstack in Claude Code

Use the [upstream Claude Code mappings](../upstream/pstack/docs/harness/claude-code.md) for `Agent` terminology and Claude Code paths. When a playbook calls a skill, read its file under `<pstack>/skills/` so the workflow follows the mstack version. For a delegation, use the bundled `mstack:poteto-agent` or `mstack:comment-sicko` when the plugin is loaded, or the corresponding installed `pstack:` role and pass the absolute paths to this copy of the role prompt and `poteto-mode/SKILL.md`. If the plugin agent is unavailable, give the same brief and role prompt to an appropriate built-in agent.

Use Claude Code’s own CLI, skill-authoring, and browser tools where the playbook names a tool from the source platform. Follow the personal repository’s actual verification surface and use its configured Orca workflow when applicable. Continue supported steps when an integration has no counterpart and report which check or operation could not be completed.

## Delegation settings

Use the [mstack model profile](model-profiles.md) for model selection and effort. For a configured role, pass the saved alias as `model` and the saved level as `effort` in a fresh, non-fork `Agent` call. Give the child its brief and file paths. For an unconfigured role, omit both fields and use a role that inherits the session, such as the bundled mstack agents or `general-purpose`. Keep the scoped brief and role prompt when using the fallback.

Check for runtime restrictions such as a model allowlist, a forced subagent model, `CLAUDE_CODE_EFFORT_LEVEL` or an effort cap. These can take precedence over mstack's selection. Use the settings the runtime permits and report any difference from the profile you can observe. In an interactive session, Claude Code's `/tasks` shows the native subagent model and any explicit effort setting.

## Available settings

Check the `Agent` schema for model aliases and whether it exposes per-call `effort`. Claude Code's `/model` picker shows the available model families and each model's effort slider. When available, use the runtime-provided model list to show each family's effort levels. The [Agent SDK](https://code.claude.com/docs/en/agent-sdk/typescript) exposes these lists through `supportedModels()`. Otherwise ask the user to check the selected family in the picker. See Claude Code's [subagent configuration](https://code.claude.com/docs/en/sub-agents#choose-an-effort-level) for field availability by version and [model configuration](https://code.claude.com/docs/en/model-config#adjust-effort-level) for model support. Store aliases accepted by `Agent` that the user can access. The session's default model is represented by clearing the role.

Use the explicit `/mstack:setup-mstack` skill for the model configuration mentioned by the upstream `setup-pstack` workflow.
