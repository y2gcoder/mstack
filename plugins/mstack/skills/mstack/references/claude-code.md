# mstack in Claude Code

Use the [upstream Claude Code mappings](../upstream/pstack/docs/harness/claude-code.md) for `Agent` terminology and Claude Code paths. When a playbook calls a skill, read its file under `<pstack>/skills/` so the workflow follows the mstack version. For a delegation, use the bundled `mstack:poteto-agent` or `mstack:comment-sicko` when the playbook calls those roles. Give the child the absolute paths to this copy of the role prompt and `poteto-mode/SKILL.md`. If the bundled role is unavailable, use an appropriate built-in role with the same brief and role prompt.

Where a playbook names a tool from the source platform, use the row below. A bundled skill or plugin skill counts only when the session lists it.

| pstack term | Claude Code behavior |
| --- | --- |
| `control-cli`, `control-ui` | Use the project's verification skill, or the bundled `/verify` and `/run` skills. Otherwise run the affected command with `Bash` and drive the UI with the session's browser tools. |
| `create-skill`, `.cursor/skills/` | Use `skill-creator` from the `skill-creator` plugin. Otherwise write the `SKILL.md` as [Claude Code skills](https://code.claude.com/docs/en/skills.md) describes, in the repository's skill directory. |
| `~/.cursor/skills/` as a user-level destination, such as in `reflect` | `~/.claude/skills/`. |
| Another vendor's model, such as a second opinion or the trail review in `show-me-your-work` | Claude Code delegates to Claude models only. Use another model family, checked as the [model profiles](model-profiles.md#panels-and-cross-judging) describe, and report it when none is available. |
| `.cursor/rules/`, `.cursor/skills/` as agent-facing files in scope, such as the inventory in `no-prose` | Include the Claude Code instruction files the repository keeps: `CLAUDE.md`, `AGENTS.md`, `.claude/rules/`, `.claude/skills/` and `.claude/agents/`, along with any `.cursor/` files present. |
| The Eval playbook, including a link to `poteto-mode/playbooks/eval.md` from another skill such as `no-prose`, its `agent-transcripts/` audit, its dispatch-only model, and a judge from another vendor | Follow the [mstack Eval playbook](eval.md). |
| `deslop`, `/deslop` | Run the bundled `/simplify`. Then, or without it, review the diff before commit and remove unnecessary comments, dead code, and unrelated edits. |
| `/loop` | Use the bundled `/loop` skill, which repeats only while the session stays open. Otherwise continue the iterations in this session until the playbook's stopping condition. |
| Cursor cloud agent, `environment: "cloud"`, a new cloud VM | Spawn an `Agent` with `isolation: "worktree"` and name the branch or commit, or use the repository's Orca workflow. Write state that a playbook keeps in an agent's or project's store to the checkpoint location in [working in long sessions](long-sessions.md#leave-a-checkpoint). |
| A cloud-agent URL in Session pickup | Claude Code cannot open it. Ask for the pushed branch or the transcript. |
| `/orchestrate`, the separate `orchestrate` plugin, or a request for Orca workers | Only on operator request. Honor the project adapter’s explicit harness choice first. For an explicit request for Orca workers, use the existing Orca availability check and native fallback. On automatic selection, Orca is available when both `command -v orca` succeeds and the session lists Orca’s `orchestration` skill. In an Orca agent session (`ORCA_AGENT_SESSION_ID` set), keep Orca when available. Otherwise select Rex when `REX_BLOCK` is nonempty and `command -v rex` succeeds. Fall back to the existing Orca availability check, then native. On the Rex route, read [orchestration](orchestration.md) and [the Rex adapter](harness-rex.md). On the Orca route, read [orchestration](orchestration.md) and [the Orca adapter](harness-orca.md). If Orca is unavailable, say so and fall back to native. On the native route, skip the orchestration and harness guides and their commands. Use Multi-phase plan with native `Agent` delegates, briefs for each worker and an `Agent` that did not author the change. |
| Benny, `make-bot-ui` | Not available. Both run on Cursor Automations. |

When the session context already holds a `<project-adapter>` block from the plugin's session-start hook, use it as the adapter and read the file only for a part it marks as truncated.

Continue supported steps when an integration has no counterpart and report which check or operation could not be completed.

## Delegation settings

Use a fresh, non-fork `Agent` call. Some clients list the tool as `Task`. For a resolved pair, pass the accepted model value as `model` and the level as `effort` when both fields are available. For session inheritance, omit both fields and use a role without model or effort pins, such as the bundled mstack agents or `general-purpose`. Use native background execution and collect the result when the runtime supports it.

Check for runtime restrictions such as a model allowlist, a forced subagent model, `CLAUDE_CODE_EFFORT_LEVEL`, `CLAUDE_CODE_SUBAGENT_EFFORT`, or an effort cap. These can affect an override or inheritance. Report any observed difference from the profile.

For Arena eligibility, get the parent's resolved model from current-session metadata, such as the parent transcript's latest assistant model or the model shown in `/status`. Compare the candidate by runtime family, such as Opus, Sonnet or Haiku. A family alias may resolve to the parent's own version. Allowlist fallback can also put a child on the parent model. Review the actual child model using `/tasks`, its transcript, or request telemetry when available. Claude Code [request telemetry](https://code.claude.com/docs/en/monitoring-usage) includes the model and effort applied to each request.

Use the explicit `/mstack:setup-mstack` skill for the model configuration mentioned by the upstream `setup-pstack` workflow.
