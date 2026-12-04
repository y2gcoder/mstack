# mstack in Claude Code

Use the [upstream Claude Code mappings](../upstream/pstack/docs/harness/claude-code.md) for `Agent` terminology and Claude Code paths. When a playbook calls a skill, read its file under `<pstack>/skills/` so the workflow follows the mstack version. For a delegation, use the bundled `mstack:poteto-agent` or `mstack:comment-sicko` when the playbook calls those roles. Give the child the absolute paths to this copy of the role prompt and `poteto-mode/SKILL.md`. If the bundled role is unavailable, use an appropriate built-in role with the same brief and role prompt.

Use Claude Code’s own CLI, skill-authoring, and browser tools where the playbook names a tool from the source platform. Follow the personal repository’s actual verification surface and use its configured Orca workflow when applicable. Continue supported steps when an integration has no counterpart and report which check or operation could not be completed. Apply the [external action stages](external-actions.md) to pushes, PR operations, MCP writes, and every other external write. When the [project adapter](project-adapter.md) fills a slot for this work, such as Verification surface for CLI and browser checks or Opening a PR for PR operations, the slot applies.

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

For an [Eval](eval.md), use a fresh Claude Code session with the designated plugin loaded. The CLI can load a local revision with `--plugin-dir` and record command registration and successful `Read` results with stream JSON. Record the assistant model from that session. Give a fresh native judge only the blind packet and use the session’s resolved model metadata to verify its model.
