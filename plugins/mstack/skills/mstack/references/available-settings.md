# Available model settings

The xhigh limit applies when generating recommendations.

## Claude Code

Check which model values and efforts the active `Agent` schema accepts. Confirm each pair against the `/model` picker and effort slider or the [Agent SDK](https://code.claude.com/docs/en/agent-sdk/typescript) `supportedModels()` list. With `claude` and `jq` available, the CLI's SDK initialization can return that list without sending a model prompt. Use the same provider, account and settings as the active session. Get the parent's exact model ID from session metadata or `/status`. Pass that ID to the catalog probe so the response includes the parent's version when the account permits it. Replace the example ID with the active parent model.

```sh
mstack_parent_model='claude-opus-4-6'
printf '%s\n' '{"type":"control_request","request_id":"mstack-models","request":{"subtype":"initialize"}}' |
  env -u CLAUDECODE claude -p --verbose --input-format stream-json --output-format stream-json --no-session-persistence --strict-mcp-config --model "$mstack_parent_model" |
  jq -r --arg parent "$mstack_parent_model" '
    def budgets($levels; $target):
      ["xhigh", "high", "medium", "low"] as $ladder |
      ($ladder | index($target)) as $start |
      [range(3) as $offset |
        ([$start + $offset, 3] | min) as $rung |
        ([$ladder[$rung:][] | . as $effort | select($levels | index($effort))][0]
          // "unavailable")] | join("/");
    select(.type == "control_response" and .response.request_id == "mstack-models") |
    (.response.response.models // []) as $models |
    ["model", "resolved model", "supported efforts", "xhigh large/medium/small", "high large/medium/small"],
    ($models[] | select(.value != "default") | . as $choice |
    if ($choice.value | test("^(opus|sonnet|haiku|fable)$")) and
       ($parent | startswith("claude-" + $choice.value + "-")) then
      ([$models[] | select(.resolvedModel == $parent)][0] // {resolvedModel: $parent})
    else
      $choice
    end |
    (.supportedEffortLevels // []) as $levels |
    [$choice.value, .resolvedModel, ($levels | join(", ")),
     budgets($levels; "xhigh"), budgets($levels; "high")]) | @tsv'
```

Use the last two columns for the role’s original target in the [defaults table](model-profiles.md#roles). Each column gives three independent results in `large/medium/small` order. For Opus 4.6 with no `xhigh`, an `xhigh` target maps to `high/high/medium`. A `high` target maps to `high/medium/low`. If the exact parent ID is unknown, establish the resolved version from the picker or runtime metadata before confirming a same-family pair.

Intersect the confirmed choices with the active `Agent` fields and limits. If the list does not confirm a pair, resolve the default as unavailable. For an explicit setup choice, ask the user to check the picker if needed. Separate model and effort enums in the tool schema do not confirm a pair. See [subagent configuration](https://code.claude.com/docs/en/sub-agents#choose-an-effort-level) and [model configuration](https://code.claude.com/docs/en/model-config#adjust-effort-level). If the active schema lacks a needed field, report it and use the native inheritance path. Session-wide flags and settings can affect unrelated delegates, so leave them alone.

For [role defaults](model-profiles.md#resolve-defaults), check `fable`, `opus`, and `sonnet` against the active delegation tool and the exact model each alias will select. A family alias matching the parent uses the parent's current version. Check that specific model's effort list. Otherwise use the alias's resolved catalog entry, taking runtime allowlists or forced substitutions into account. If you cannot confirm the resolved version or its efforts, treat that pair as unavailable. See [Claude Code alias resolution](https://code.claude.com/docs/en/sub-agents#which-version-a-model-alias-selects).

## Codex

Use the active `spawn_agent` schema to check which overrides and models the session can use. When the CLI and `jq` are already available, read the catalog's per-model effort lists with:

```sh
codex debug models | jq -r '
  .models[] | select(.visibility == "list") |
  [.slug, ([.supported_reasoning_levels[].effort] | join(", "))] | @tsv'
```

Check each model against any delegation restrictions in the active schema. Present one row per model with its own effort list. If the CLI catalog is unavailable, use model descriptions when they confirm model-specific combinations. For an explicit setup choice, ask the user to check `/model` and its effort picker if needed. The top-level picker alone does not establish that a model can be selected for a subagent. If the spawn schema lacks either override, report the missing field and use the available native inheritance path. A speed or service-tier selector is separate from the model and reasoning pair.

For [role defaults](model-profiles.md#resolve-defaults), identify Astra, Sol and Terra by their canonical catalog families (for example, slugs ending in `-astra`, `-sol`, or `-terra`). Normalize runtime aliases before comparing families.
