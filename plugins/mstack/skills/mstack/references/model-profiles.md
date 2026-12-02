# mstack model profiles

Resolve the profile path for the current runtime at use time:

| Runtime | User profile |
| --- | --- |
| Codex | `${CODEX_HOME:-$HOME/.codex}/mstack/models.conf` |
| Claude Code | `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/mstack/models.conf` |

Use the runtime's environment to resolve the path before opening the file. In Codex, a shell can resolve it with `printf '%s\n' "${CODEX_HOME:-$HOME/.codex}/mstack/models.conf"`. In Claude Code, run `printenv CLAUDE_CONFIG_DIR` by itself because its Bash tool can require approval for shell variable expansion. If the variable is unset or empty, run `printenv HOME` by itself and use the `.claude` directory within that home. Append `mstack/models.conf` to the resolved Claude Code config directory and open it with the file tools.

If you cannot establish the path, report that the profile is unavailable. Before editing, ask for the runtime's config directory if it is still unknown.

A missing file is an empty profile. Each nonblank row has three whitespace-separated fields: `role model effort`. Single-value roles take one row. A panel or pool takes one row per pair, in file order. Repeated pairs in a list are valid. For example:

```text
investigation sonnet medium
how-explainer opus high
arena-runners opus high
arena-runners inherit-parent inherit
arena-runners sonnet medium
```

`inherit-parent inherit` and `auto inherit` both explicitly use the session's native inheritance path for that slot. The aliases require `inherit` for effort. Read profiles as data. Ignore unrecognized keys, and report a malformed row or multiple rows for a single-value key when using that role. Treat the affected role as unset. A malformed row makes its whole list unset so a partial edit cannot silently change the panel size.

## Roles

Use the upstream stage that selected the delegate to choose the profile key. Each row maps a line in the bundled [setup-pstack](../upstream/pstack/skills/setup-pstack/SKILL.md) to one key. Names grouped on one upstream line share a setting. A single pair is reused for every delegate that the stage already calls for.

| pstack setting | mstack key | Native delegation | Legacy fallback |
| --- | --- | --- | --- |
| feature, refactoring | `feature-refactoring` | [Feature](../upstream/pstack/skills/poteto-mode/playbooks/feature.md) step 4 and [Refactoring](../upstream/pstack/skills/poteto-mode/playbooks/refactoring.md) step 5 code edits | `implementation` |
| bug-fix | `bug-fix` | [Bug fix](../upstream/pstack/skills/poteto-mode/playbooks/bug-fix.md) step 3 fix implementation. Step 2 uses the routed How and Why roles. | `implementation` |
| perf-issue | `perf-issue` | [Perf issue](../upstream/pstack/skills/poteto-mode/playbooks/perf-issue.md) step 3 implementation | `implementation` |
| hillclimb | `hillclimb` | [Hillclimb](../upstream/pstack/skills/poteto-mode/playbooks/hillclimb.md) step 5 implementation per hypothesis | `implementation` |
| judgment and prose | `judgment-prose` | General [Subagents](../upstream/pstack/skills/poteto-mode/SKILL.md#subagents) default for delegated judgment or prose when no workflow names a more specific role | Assignment |
| hardest tasks | `hardest-tasks` | Hardest implementation delegates from the same Subagents section, including difficult code work within a code playbook | `implementation` |
| how explorer | `how-explorer` | [How](../upstream/pstack/skills/how/SKILL.md) step 2, one per angle on complex investigations | `investigation` |
| how explainer | `how-explainer` | How steps 1 and 3, one explainer on either path | `investigation` |
| why investigators | `why-investigators` | [Why](../upstream/pstack/skills/why/SKILL.md) step 3, one per available evidence category | `investigation` |
| why synthesizer | `why-synthesizer` | Why step 4, one evidence synthesizer | `investigation` |
| reflect tooling | `reflect-tooling` | [Reflect](../upstream/pstack/skills/reflect/SKILL.md) step 2 tooling reviewer | `review` |
| reflect judgment, divergent, synthesizer | `reflect-judgment` | Reflect step 2 judgment and divergent reviewers and step 3 synthesizer | `review` |
| arena runners | `arena-runners` | Artifact-producing panel for [Arena](../upstream/pstack/skills/arena/SKILL.md) phases A–B | `implementation` |
| arena cross-judge pool | `arena-cross-judge-pool` | Ordered selection for one judge in Arena phase C, including the Arena run inside Architect | `review` |
| swarm workers | `swarm-workers` | [Swarm](../upstream/pstack/skills/swarm/SKILL.md) phases A–B worker default, including verification lanes such as [Multi-phase plan](../upstream/pstack/skills/poteto-mode/playbooks/multi-phase-plan.md). A race or comparison can explicitly assign a different model to an arm. | Assignment |
| architect runners | `architect-runners` | Panel for [Architect](../upstream/pstack/skills/architect/SKILL.md) phase B, in place of Arena runners. Its phase A grounding uses `how-explorer` and `how-explainer` as called by How, plus the Why roles when Why is called. | `implementation` |
| interrogate reviewers | `interrogate-reviewers` | Panel for [Interrogate](../upstream/pstack/skills/interrogate/SKILL.md) Fan out. Verify each finding separately as the skill requires. | `review` |

For an **Assignment** fallback or a delegation with no specific stage above, choose the legacy key by the delegate's brief:

| Role | Assignment |
| --- | --- |
| `investigation` | Trace existing behavior, gather evidence, or diagnose a problem. |
| `implementation` | Write or change code, tests, or other project artifacts. |
| `review` | Independently assess or verify a proposal, patch, or finding. |

## Resolve at delegation

1. Before the first native delegation, read the current runtime's profile. Resolve each delegate using its specific role above. Use `hardest-tasks` for the hardest code delegates where pstack applies that tier. Use the routed skill's own roles when a playbook calls How, Why, Arena, Architect, Interrogate, Reflect, or Swarm.
2. Use the specific role's pair or ordered list when set. If absent or malformed, use the listed legacy pair, if valid. Otherwise inherit the current session. Use the runtime adapter's native fields and supported pairs in place of Cursor slugs, budget and speed instructions. A configured alias requests session inheritance directly, even if a legacy row exists.
3. If a native call rejects a pair, or the runtime cannot apply one of its fields, report the restriction and fall back through the same order, skipping the failed pair. For a panel, resolve failures within the affected slot. For a judge, try the rest of the pool first. Where runtime policy prevents delegation, continue supported local work and report the missing independent check.

## Panels and cross-judging

- A configured panel fixes the candidate or reviewer count. Launch one delegate per row in the stored order, including duplicate pairs and inheritance entries. Associate each row with its own candidate or reviewer ID before launching. Keep per-delegate scopes, output isolation and upstream verification. If the native concurrency limit is reached, collect results and free slots before continuing launches in order. Completion order can differ from launch order.
- For an unset panel, keep the upstream fan-out and resolve every slot from the panel's legacy fallback in the table. Use session inheritance for those slots if that legacy pair is unset. Arena, Architect, and Interrogate each start from two slots. Arena can add slots for additional directions when its panel is unset.
- Architect requires at least two structurally distinct sketches before synthesis. If its runners converge on one shape or only one sketch is available, ask an existing runner to revise its sketch toward a distinct shape through the runtime's follow-up or resume tool. If that is unavailable, the parent develops the second sketch and reports the loss of an independent perspective. Use the existing runner slots for this step. Interrogate reruns each proposed finding and does not use a cross-judge.
- Count distinct models using the actual child model identifiers recorded by the runtime. Effort differences, duplicate aliases and inherited slots on the same model can produce independent attempts on one model. When metadata is unavailable, report the launches and say which model differences could not be verified. Apply the same check when another upstream workflow requires its verifier to run on a different model family from the author.
- After all Arena runners finish, scan the cross-judge pool in order for the first eligible candidate. Exclude inheritance aliases, the parent's resolved model and models in the same family. The adapter defines how to compare runtime models. If there are no eligible entries or they all fail, try the legacy `review` pair under the same exclusion rule. Session inheritance cannot provide a cross-judge. If the parent model or eligibility cannot be established, or no eligible model runs, record that Phase C was skipped and keep the parent's scoring, synthesis and verification. If the runtime falls back to the parent's model or family during a judge run, discard its verdict and continue with the next eligible entry.
