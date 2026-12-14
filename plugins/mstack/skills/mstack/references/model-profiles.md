# mstack model profiles

Resolve the profile path for the current runtime at use time:

| Runtime | User profile |
| --- | --- |
| Codex | `${CODEX_HOME:-$HOME/.codex}/mstack/models.conf` |
| Claude Code | `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/mstack/models.conf` |

Use the runtime's environment to resolve the path before opening the file. In Codex, a shell can resolve it with `printf '%s\n' "${CODEX_HOME:-$HOME/.codex}/mstack/models.conf"`. In Claude Code, run `printenv CLAUDE_CONFIG_DIR` by itself because its Bash tool can require approval for shell variable expansion. If the variable is unset or empty, run `printenv HOME` by itself and use the `.claude` directory within that home. Append `mstack/models.conf` to the resolved Claude Code config directory and open it with the file tools.

If you cannot establish the path, report that the profile is unavailable. Before editing, ask for the runtime's config directory if it is still unknown.

A missing file is an empty profile. An optional `# budget: large`, `# budget: medium`, or `# budget: small` line controls defaults. Other comment lines are ignored. With no budget line, use `large`. Report duplicate or invalid budget lines, and use `large` until explicitly reset. Each role row starts with `role model effort`. A model identifies its runtime through the catalog. For each workflow, use the execution adapter of the verified caller session. Existing rows with explicit `runtime=ID`, `harness=ID`, or ordered `fallback=runtime/harness/effort/model` retain those overrides. Single-value roles take one row. A panel or pool takes one row per pair, in file order. Repeated pairs in a list are valid. For example:

```text
judgment-prose opus high
arena-runners claude-opus-5-5 high
arena-runners gpt-6.2-sol high
arena-runners inherit-parent inherit
```

`inherit-parent inherit` and `auto inherit` both explicitly use the session's native inheritance path for that slot. The aliases require `inherit` for effort and the invoking runtime's native adapter. Read profiles as data. Ignore unrecognized keys, including the retired `how-explorer`, `how-explainer`, `hardest-tasks`, and `architect-runners`. [setup-mstack](../../setup-mstack/SKILL.md) can clear them. Report a malformed row or multiple rows for a single-value key when using that role. Treat malformed legacy model/effort rows as unset. When the role contains route options, block the affected role until the profile is corrected. A parsing error applies to the whole role so a partial edit cannot change the panel size or select an unintended route.

## Roles

Use the workflow stage that selected the delegate to choose the profile key. Stages grouped on one row share a setting. A single pair is reused for every delegate that the stage already calls for.

The table records the [pinned setup-pstack defaults](https://github.com/cursor/plugins/blob/67f6abcbeaa4b549c30f7fd7074424b3f747dcab/pstack/skills/setup-pstack/SKILL.md) and the native family targets for `large`. Read [available settings](available-settings.md) for verified model identifiers and effort levels.

| Stage and native consumer | mstack key | Cursor default | Codex target | Claude Code target | Native mapping rationale |
| --- | --- | --- | --- | --- | --- |
| [Feature](../playbooks/feature.md) step 4 and [Refactoring](../playbooks/refactoring.md) step 5 implementation | `feature-refactoring` | Opus xhigh fast | Astra xhigh | Opus xhigh | Primary reasoning family in each runtime |
| [Bug fix](../playbooks/bug-fix.md) step 3 implementation | `bug-fix` | Opus xhigh fast | Astra xhigh | Opus xhigh | Primary reasoning family in each runtime |
| [Perf issue](../playbooks/perf-issue.md) step 3 implementation | `perf-issue` | Opus xhigh fast | Astra xhigh | Opus xhigh | Primary reasoning family in each runtime |
| [Hillclimb](../playbooks/hillclimb.md) per-hypothesis implementation | `hillclimb` | Opus xhigh fast | Astra xhigh | Opus xhigh | Primary reasoning family in each runtime |
| [Delegated judgment and prose](engineering-rules.md#subagents), including [How](../../how/SKILL.md) | `judgment-prose` | Opus xhigh fast | Astra xhigh | Opus xhigh | Primary reasoning family in each runtime |
| [Swarm](../workflows/swarm.md) worker default | `swarm-workers` | Opus high fast | Astra high | Opus high | Same family as implementation, one rung lower |
| [Independent PR verification](pr-verification.md), including Shipping and Autopilot | `pr-verifier` | mstack role | Astra high | Opus high | Separate from Swarm preferences |
| [Arena](../workflows/arena.md) runners, including [Architect](../workflows/architect.md) when it calls Arena | `arena-runners` | Fable high, Opus high fast, Gemini xhigh | Sol high, Astra high, Terra xhigh | Fable high, Opus high, Sonnet xhigh | Three ordered families. Sonnet takes the Gemini seat in Claude Code. |
| Arena phase C pool, including Architect's Arena run | `arena-cross-judge-pool` | Opus high fast, Gemini xhigh | Astra high, Terra xhigh | Opus high, Sonnet xhigh | Two ordered candidates. Eligibility accepts a different provider or a different canonical family within the same provider. |
| [Interrogate](../../interrogate/SKILL.md) reviewers | `interrogate-reviewers` | Fable high, Opus high fast, Gemini xhigh | Sol high, Astra high, Terra xhigh | Fable high, Opus high, Sonnet xhigh | Three ordered families. Sonnet takes the Gemini seat in Claude Code. |

Cursor's Opus fast slug expresses a speed choice. Keep native speed settings as configured. These profiles select model family and reasoning effort.

## Resolve defaults

1. Use the budget ladder `xhigh > high > medium > low` separately for each target in the table. `large` keeps the target, `medium` lowers it one rung, and `small` lowers it two, stopping at `low`. Start each calculation at the table’s original target. Apply availability after choosing the budget’s target. For a model supporting `high`, `medium` and `low`, an original `xhigh` target yields `high`, `high`, `medium` for the three budgets.
2. Before the first default lookup in a session, obtain model-specific effort levels using the runtime's catalog check in [available settings](available-settings.md). Reuse that result while the session's settings stay the same. The target table and separate tool enums alone cannot verify a pair. For each target family, intersect the catalog with the selected adapter's supported model and effort combinations. Use the highest confirmed effort in the family at or below the adjusted target. For ties, use catalog order. When only a family alias is accepted, check the effort support of the model that alias resolves to. An option supported only in the parent picker cannot confirm a child pair.
3. If no pair qualifies, record the family, target and reason. A single role or panel seat then inherits the session in its original position. Omit an unavailable entry from the cross-judge pool. Setup presents confirmed alternatives and the inheritance aliases as choices. If the caller is verified, the default uses that one execution adapter. A model from another runtime cannot use current-session delegation.

## Resolve at delegation

1. Select the actual stage's role. `pr-verifier` owns independent PR verification. A saved `swarm-workers` row only applies to Swarm. Copy that row to `pr-verifier` once if you used it for both purposes.
2. [Resolve and launch each seat](worker-execution.md) from the invoking runtime's profile. Saved settings and explicit inheritance take precedence over budget defaults. The budget applies only to unset roles. It uses the invoking runtime's role families and the verified caller's execution capabilities.
3. Confirm the route before starting. Try later routes in that seat only when the user explicitly saved them as fallbacks. Preserve a blocked configuration and report the reason. A race may specify its arms in the request, subject to the same capability checks.

## Worker kickoff

1. Start each delegate's brief with `Read <absolute path to the installed worker.md> before anything else.` Name mstack's [worker.md](worker.md) for mstack delegates, including fallback agents, routed skill reviewers, and PR verifiers. Give the child its role, scope, permitted actions, success criteria, and the installed paths it should read.
2. Start a fresh delegate for each task, fix round, and retry. Pass the original brief, later directions and the previous result when relevant. Resume an existing worker only when its checkout, uncommitted changes, or live process needs to be retained, or when the active panel calls for a revision in the same seat.
3. Associate the delegate ID with its mstack role and requested pair at launch. Read the runtime's metadata for the actual model and effort when available. Record any fallback or inheritance. Report fields that the runtime did not expose as unverified.

## Panels and cross-judging

- The resolved panel fixes the candidate or reviewer count. Launch one delegate per resolved seat in order, including duplicate pairs and inheritance entries. Associate each row with its own candidate or reviewer ID before launching. Keep per-delegate scopes, output isolation and the workflow's own verification. If the native concurrency limit is reached, collect results and free slots before continuing launches in order. Completion order can differ from launch order.
- When Architect calls Arena, require at least two structurally distinct sketches before synthesis. If its runners converge on one shape or only one sketch is available, ask an existing runner to revise its sketch toward a distinct shape through the runtime's follow-up or resume tool. If that is unavailable, the parent develops the second sketch and reports the loss of an independent perspective. Use the existing runner slots for this step. Interrogate reruns each proposed finding and does not use a cross-judge.
- Count distinct models using the actual child model identifiers recorded by the runtime. Effort differences, duplicate aliases and inherited slots on the same model can produce independent attempts on one model. When metadata is unavailable, report the launches and say which model differences could not be verified. Apply the same check when another workflow requires its verifier to run on a different model family from the author.
- After all Arena runners finish, [choose a cross-judge](worker-execution.md#choose-a-cross-judge) from the ordered pool. A different provider qualifies. Within a provider the judge must use a different canonical family. Count only a verdict whose observed model meets the constraint.
