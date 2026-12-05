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
| The Eval playbook, including a link to `poteto-mode/playbooks/eval.md` from another skill such as `no-prose`, its `agent-transcripts/` audit, its dispatch-only model, and a judge from another vendor | Follow the [mstack Eval playbook](eval.md). It audits each run's own tool results, scripts the dispatching, and chooses the judge, recording the limitation when no other vendor or family is available. |
| `deslop`, `/deslop` | Run the bundled `/simplify`. Then, or without it, review the diff before commit and remove unnecessary comments, dead code, and unrelated edits. |
| `/loop` | Use the bundled `/loop` skill, which repeats only while the session stays open. Otherwise continue the iterations in this session until the playbook's stopping condition. |
| Cursor cloud agent, `environment: "cloud"`, a new cloud VM | Spawn an `Agent` with `isolation: "worktree"` and name the branch or commit, or use the repository's Orca workflow. Write state that a playbook keeps in an agent's or project's store to the checkpoint location in [working in long sessions](long-sessions.md#leave-a-checkpoint). |
| A cloud-agent URL in Session pickup | Claude Code cannot open it. Ask for the pushed branch or the transcript. |
| `/orchestrate`, the separate `orchestrate` plugin, or a request for Orca workers | Only when the operator asks for it. Check both first: `command -v orca` succeeds and the session lists Orca's `orchestration` skill. If both hold, follow [Orca orchestration](orca-orchestration.md). If either is missing, do not open that file or write `orca` commands: say Orca is unavailable and answer with the Multi-phase plan run by native `Agent` delegates, with each worker's brief and a verifier brief for an `Agent` that did not write the change. |
| Benny, `make-bot-ui` | Not available. Both run on Cursor Automations, Benny as Slack-triggered routines and `make-bot-ui` as a webhook routine created with `update_state`, and mstack has no counterpart. |

When the session context already holds a `<project-adapter>` block from the plugin's session-start hook, use it as the adapter and read the file only for a part it marks as truncated.

Follow the repository’s actual verification surface and use its configured Orca workflow when applicable. Continue supported steps when an integration has no counterpart and report which check or operation could not be completed. Apply the [external action stages](external-actions.md) to pushes, PR operations, MCP writes, and every other external write. When the [project adapter](project-adapter.md) fills a slot for this work, such as Verification surface for CLI and browser checks, Pre-PR review for `deslop`, or Opening a PR for PR operations, the slot applies.

## Delegation settings

Read [model profiles](model-profiles.md) and apply its [worker kickoff](model-profiles.md#worker-kickoff) at every native spawn. Use a fresh, non-fork `Agent` call. Some clients list the tool as `Task`. For a resolved pair, pass the accepted model value as `model` and the level as `effort` when both fields are available. For session inheritance, omit both fields and use a role without model or effort pins, such as the bundled mstack agents or `general-purpose`. Use native background execution and collect the result when the runtime supports it.

Check for runtime restrictions such as a model allowlist, a forced subagent model, `CLAUDE_CODE_EFFORT_LEVEL`, `CLAUDE_CODE_SUBAGENT_EFFORT`, or an effort cap. These can affect an override or inheritance. Report any observed difference from the profile.

For Arena eligibility, get the parent's resolved model from current-session metadata, such as the parent transcript's latest assistant model or the model shown in `/status`. Compare the candidate by runtime family, such as Opus, Sonnet or Haiku. A family alias may resolve to the parent's own version. Allowlist fallback can also put a child on the parent model. Review the actual child model using `/tasks`, its transcript, or request telemetry when available. Claude Code [request telemetry](https://code.claude.com/docs/en/monitoring-usage) includes the model and effort applied to each request.

## Available settings

Check which model values and efforts the active `Agent` schema accepts. Confirm each pair against the `/model` picker and effort slider or the [Agent SDK](https://code.claude.com/docs/en/agent-sdk/typescript) `supportedModels()` list. With `claude` and `jq` available, the CLI's SDK initialization can return that list without sending a model prompt. Use the same provider, account and settings as the active session:

```sh
printf '%s\n' '{"type":"control_request","request_id":"mstack-models","request":{"subtype":"initialize"}}' |
  env -u CLAUDECODE claude -p --verbose --input-format stream-json --output-format stream-json --no-session-persistence --strict-mcp-config |
  jq -r 'select(.type == "control_response" and .response.request_id == "mstack-models") |
    .response.response.models[]? | select(.value != "default") |
    [.value, .resolvedModel, ((.supportedEffortLevels // []) | join(", "))] | @tsv'
```

Intersect the confirmed choices with the active `Agent` fields and limits. If the list is unavailable or does not identify a model's supported efforts, ask the user to check the picker. Separate model and effort enums in the tool schema do not confirm a pair. See [subagent configuration](https://code.claude.com/docs/en/sub-agents#choose-an-effort-level) and [model configuration](https://code.claude.com/docs/en/model-config#adjust-effort-level). If the active schema lacks a needed field, report it and use the native inheritance path. Session-wide flags and settings can affect unrelated delegates, so leave them alone.

For the recommended profile, use `haiku` for lightweight, `sonnet` for general-purpose, and `opus` for judgment when the active tool and catalog confirm the alias. Leave a category without a model when its alias is unavailable.

Use the explicit `/mstack:setup-mstack` skill for the model configuration mentioned by the upstream `setup-pstack` workflow.

## Independent PR verification

For the independent verdict in Shipping, Autopilot, or a direct `verify-pr` request, follow [independent PR verification](pr-verification.md). Start a fresh `Agent` without the author's conversation. Give it isolated checkout paths, revision IDs and the bundled reference path. Keep the proposed code read-only for the verifier while allowing the isolated runtime state and evidence required by the real user path. If the agent lacks that execution surface, report a blocked verdict.

## Eval

For an [Eval](eval.md), use a fresh Claude Code session with the designated plugin loaded. The CLI can load a local revision with `--plugin-dir` and record command registration and successful `Read` results with stream JSON. Run each trial as its own print session without session persistence. Limit its tools to those the request needs, so the stream records every read for the contamination audit. Record the assistant model from that session. For the judge, send only the blind packet to a fresh session with tools off. A Codex session is the judge from another vendor when Codex is installed and authenticated. Otherwise pass another family's model and confirm it from the session’s resolved model metadata.
