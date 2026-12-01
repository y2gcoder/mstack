# mstack in Claude Code

Use the [upstream Claude Code mappings](../upstream/pstack/docs/harness/claude-code.md) for `Agent`, model roles, and Claude Code paths. When a playbook calls a skill, read its file under `<pstack>/skills/` so the workflow follows the mstack version. For a delegation, use the bundled `mstack:poteto-agent` or `mstack:comment-sicko` when the plugin is loaded, or the corresponding installed `pstack:` role and pass the absolute paths to this copy of the role prompt and `poteto-mode/SKILL.md`. If the plugin agent is unavailable, give the same brief and role prompt to an appropriate built-in agent.

Use Claude Code’s own CLI, skill-authoring, and browser tools where the playbook names a tool from the source platform. Follow the personal repository’s actual verification surface and use its configured Orca workflow when applicable. Continue supported steps when an integration has no counterpart and report which check or operation could not be completed.
