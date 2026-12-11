# mstack in Claude Code

mstack's workflow files use runtime-neutral words. This adapter maps them to Claude Code tools and paths. A workflow file is read with `Read` and followed. A bundled skill or plugin skill counts only when the session lists it. A field the tool schema rejects is never passed.

## Tools and fields

| Workflow term | Claude Code behavior |
| --- | --- |
| Delegate, subagent | `Agent`, a fresh non-fork call. For a moonpa-mode delegate, pass `subagent_type: "mstack:moonpa-agent"`. Use `mstack:comment-sicko` for comment review. If the requested role is unavailable, use `general-purpose` for implementation or `Explore` for read-only work and pass the role prompt in the brief. For read-only work, say "do not edit files" in the brief and check `git status` afterward. |
| Run a workflow by name | `Read` its file under `skills/mstack/workflows/` and follow it. Public skills run as `/mstack:<name>`. |
| Plan or todo list | `TodoWrite` if the session offers it. Otherwise keep the list in your reply and update it at each phase. |
| Ask the user | `AskUserQuestion`. In `-p` mode it is absent, so ask in plain text. |
| Search | `Grep` and `Glob`, or `Bash` with `rg` when the session has neither. |
| Background, resume, attachments | Subagents run in the background by default and notify you. To continue earlier work, spawn a new agent and paste the earlier result into its brief. List file paths in the brief. |
| Isolated checkout | `isolation: "worktree"` on the `Agent` call, naming the branch or commit, or the repository's Orca or Rex workflow. |
| Session history and transcripts | `~/.claude/projects/<slug>/<session>.jsonl`. The slug is the workspace path with each `/` and `.` changed to `-`. The newest `.jsonl` directly in that folder is the current session, and its `<session>/subagents/` folder holds subagent transcripts. Read only this workspace's folder. |
| Skill directories | `.claude/skills/` in the repository and `~/.claude/skills/` for the user. Always-applied instructions live in `CLAUDE.md`, or `AGENTS.md` when no `CLAUDE.md` exists. |
| Verifying a CLI or UI path | Use the project's verification skill, or the bundled `/verify` and `/run` skills. Otherwise run the affected command with `Bash` and drive the UI with the session's browser tools. |
| Creating a skill | Use `skill-creator` from the `skill-creator` plugin. Otherwise write the `SKILL.md` as [Claude Code skills](https://code.claude.com/docs/en/skills.md) describes, in the repository's skill directory. |
| A second opinion or review from another vendor's model | Claude Code delegates to Claude models only. Use another model family, checked as the [model profiles](model-profiles.md#panels-and-cross-judging) describe, and report it when none is available. |
| Agent-facing files in scope, such as the inventory in `no-prose` | Include the Claude Code instruction files the repository keeps: `CLAUDE.md`, `AGENTS.md`, `.claude/rules/`, `.claude/skills/` and `.claude/agents/`, along with any other agent instruction files present. |
| The Eval playbook and anything that audits transcripts, dispatches only, or uses a judge from another vendor | Follow the [mstack Eval playbook](eval.md). |
| `deslop` | Run the bundled `/simplify`. Then, or without it, review the diff before commit and remove unnecessary comments, dead code, and unrelated edits. |
| `/loop` | Use the bundled `/loop` skill, which repeats only while the session stays open. Otherwise continue the iterations in this session until the playbook's stopping condition. |
| A cloud agent or cloud VM | Spawn an `Agent` with `isolation: "worktree"` and name the branch or commit, or use the repository's Orca workflow. Write state that a playbook keeps in an agent's or project's store to the checkpoint location in [working in long sessions](long-sessions.md#leave-a-checkpoint). |
| A cloud-agent URL in Session pickup | Claude Code cannot open it. Ask for the pushed branch or the transcript. |
| Orchestration, or a request for Orca or Rex workers | Only on operator request. If the request creates a worktree, follow [Before choosing a worktree procedure](harness.md#before-choosing-a-worktree-procedure) before selecting a harness. Honor the project adapter’s explicit harness choice first. For an explicit request for Orca workers, use the existing Orca availability check and native fallback. On automatic selection, Orca is available when both `command -v orca` succeeds and the session lists Orca’s `orchestration` skill. In an Orca agent session (`ORCA_AGENT_SESSION_ID` set), keep Orca when available. Otherwise select Rex when `REX_BLOCK` is nonempty and `command -v rex` succeeds. Fall back to the existing Orca availability check, then native. On the Rex route, read [orchestration](orchestration.md) and [the Rex adapter](harness-rex.md). On the Orca route, read [orchestration](orchestration.md) and [the Orca adapter](harness-orca.md). If Orca is unavailable, say so and fall back to native. On the native route, skip the orchestration and harness guides and their commands. Use Multi-phase plan with native `Agent` delegates, briefs for each worker and an `Agent` that did not author the change. |
| Scheduled or webhook automations, bot-UI workflows | Not available. Skip the step and say `Skipped in Claude Code: <step>. <reason>.` in your reply. Leave a placeholder for anything a later step needs from it. |
| Review-bot comments | They are ordinary review threads. Triage them with the forge command the step gives. Skip a step that starts, waits for, or configures a bot the PR does not have. |
| A built-in PR tool | Use the forge command the step gives, such as `gh pr create`. |

Continue supported steps when an integration has no counterpart and report which check or operation could not be completed.

## Delegation settings

Use a fresh, non-fork `Agent` call. Some clients list the tool as `Task`. For a resolved pair, pass the accepted model value as `model` (`opus`, `sonnet`, `haiku`, or `fable`) and the level as `effort` when both fields are available. A model slug from another source maps to its family name with the effort kept. For session inheritance, omit both fields and use a role without model or effort pins, such as the bundled mstack agents or `general-purpose`. Use native background execution and collect the result when the runtime supports it.

Check for runtime restrictions such as a model allowlist, a forced subagent model, `CLAUDE_CODE_EFFORT_LEVEL`, `CLAUDE_CODE_SUBAGENT_EFFORT`, or an effort cap. These can affect an override or inheritance. Report any observed difference from the profile.

For Arena eligibility, get the parent's resolved model from current-session metadata, such as the parent transcript's latest assistant model or the model shown in `/status`. Compare the candidate by runtime family, such as Opus, Sonnet or Haiku. A family alias may resolve to the parent's own version. Allowlist fallback can also put a child on the parent model. Review the actual child model using `/tasks`, its transcript, or request telemetry when available. Claude Code [request telemetry](https://code.claude.com/docs/en/monitoring-usage) includes the model and effort applied to each request.

Use the explicit `/mstack:setup-mstack` skill for model configuration.

## Session-start context

When the hook supplies a project adapter selection for the same checkout, use its operational and approval blocks with their reported source paths. Read only blocks marked as truncated. Resolve the adapter again when changing checkouts, after editing adapter files, or when a workflow needs the full list of candidates.
