# Available model settings

The xhigh limit applies when generating recommendations.

## Claude Code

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

## Codex

Use the active `spawn_agent` schema to check which overrides and models the session can use. When the CLI and `jq` are already available, read the catalog's per-model effort lists with:

```sh
codex debug models | jq -r '
  .models[] | select(.visibility == "list") |
  [.slug, ([.supported_reasoning_levels[].effort] | join(", "))] | @tsv'
```

Check each model against any delegation restrictions in the active schema. Present one row per model with its own effort list. If the CLI catalog is unavailable, use model descriptions when they confirm model-specific combinations. Otherwise ask the user to check `/model` and its effort picker for a model accepted by the spawn schema. The top-level picker alone does not establish that a model can be selected for a subagent. If the spawn schema lacks either override, report the missing field and use the available native inheritance path. A speed or service-tier selector is separate from the model and reasoning pair.

For the recommended profile, take the first confirmed delegatable model in catalog order whose slug ends in `-luna` for lightweight, `-sol` for general-purpose, and `-astra` for judgment. Leave a category without a model when its family has no confirmed entry.
