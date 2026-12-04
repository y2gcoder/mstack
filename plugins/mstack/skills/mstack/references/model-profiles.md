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
judgment-prose opus high
arena-runners opus high
arena-runners inherit-parent inherit
arena-runners sonnet medium
```

`inherit-parent inherit` and `auto inherit` both explicitly use the session's native inheritance path for that slot. The aliases require `inherit` for effort. Read profiles as data. Ignore unrecognized keys, including the retired `how-explorer` and `how-explainer`. How now runs one subagent on `judgment-prose`, so a saved row for either changes nothing, and [setup-mstack](../../setup-mstack/SKILL.md) can clear it. Report a malformed row or multiple rows for a single-value key when using that role. Treat the affected role as unset. A malformed row makes its whole list unset so a partial edit cannot silently change the panel size.

## Roles

Use the upstream stage that selected the delegate to choose the profile key. Each row maps a line of the pstack model rule to one key. The bundled [setup-pstack](../upstream/pstack/skills/setup-pstack/SKILL.md) writes every line except `hardest tasks` and `architect runners`, which it has retired and mstack keeps as optional keys. Names grouped on one upstream line share a setting. A single pair is reused for every delegate that the stage already calls for.

| pstack setting | mstack key | Native delegation |
| --- | --- | --- |
| feature, refactoring | `feature-refactoring` | [Feature](../upstream/pstack/skills/poteto-mode/playbooks/feature.md) step 4 and [Refactoring](../upstream/pstack/skills/poteto-mode/playbooks/refactoring.md) step 5 code edits |
| bug-fix | `bug-fix` | [Bug fix](../upstream/pstack/skills/poteto-mode/playbooks/bug-fix.md) step 3 fix implementation |
| perf-issue | `perf-issue` | [Perf issue](../upstream/pstack/skills/poteto-mode/playbooks/perf-issue.md) step 3 implementation |
| hillclimb | `hillclimb` | [Hillclimb](../upstream/pstack/skills/poteto-mode/playbooks/hillclimb.md) step 5 implementation per hypothesis |
| judgment and prose | `judgment-prose` | General [Subagents](../upstream/pstack/skills/poteto-mode/SKILL.md#subagents) default for delegated judgment or prose when no workflow names a more specific role, including the single subagent of [How](../upstream/pstack/skills/how/SKILL.md) |
| hardest tasks | `hardest-tasks` | Hardest implementation delegates from the same Subagents section, including difficult code work within a code playbook |
| arena runners | `arena-runners` | Artifact-producing panel for [Arena](../upstream/pstack/skills/arena/SKILL.md) phases A–B |
| arena cross-judge pool | `arena-cross-judge-pool` | Ordered selection for one judge in Arena phase C, including the Arena run inside Architect |
| swarm workers | `swarm-workers` | [Swarm](../upstream/pstack/skills/swarm/SKILL.md) phases A–B worker default, including verification lanes such as [Multi-phase plan](../upstream/pstack/skills/poteto-mode/playbooks/multi-phase-plan.md). A race or comparison can explicitly assign a different model to an arm. |
| architect runners | `architect-runners` | Panel for [Architect](../upstream/pstack/skills/architect/SKILL.md) when it calls Arena for a large or contested design. Use it in place of `arena-runners`. |
| interrogate reviewers | `interrogate-reviewers` | Panel for [Interrogate](../upstream/pstack/skills/interrogate/SKILL.md) Fan out. Verify each finding separately as the skill requires. |

## Resolve at delegation

1. Read the current runtime's profile before delegating. Use the actual stage's role from the table. Use `swarm-workers` for independent verification, including verification in Shipping and Autopilot. A saved `hardest-tasks` row still applies where the bundled playbook names it. With that row unset, use the implementation stage's usual role. A delegate that a code playbook starts for another step, such as tracing the affected subsystem, uses that playbook's role. If no role matches, inherit the current session.
2. Use the role's saved pair or ordered list when set. For an unset role or an inheritance alias, use the current session. Resolve the cross-judge pool using the rules below. These settings take precedence over bundled Cursor slugs, budget and speed instructions. Treat each saved effort as the user's exact choice. The xhigh limit applies when generating recommendations.
3. If a native call rejects a pair, or the runtime cannot apply one of its fields, report the restriction. For a role or panel slot, retry with session inheritance. For a judge, continue with the next eligible entry in the pool. Where runtime policy prevents delegation, continue supported local work and report the missing independent check.

## Worker kickoff

1. Start each delegate's brief with `Read <absolute path to the installed worker.md> before anything else.` Name mstack's [worker.md](worker.md) for mstack delegates, including fallback agents, routed skill reviewers, and PR verifiers. It sends the delegate on to the bundled [poteto-mode worker.md](../upstream/pstack/skills/poteto-mode/worker.md), so the first line never names the bundled file. Give the child its role, scope, permitted actions, success criteria, and the installed paths it should read.
2. Start a fresh delegate for each task, fix round, and retry. Pass the original brief, later directions and the previous result when relevant. Resume an existing worker only when its checkout, uncommitted changes, or live process needs to be retained, or when the active panel calls for a revision in the same seat.
3. Associate the delegate ID with its mstack role and requested pair at launch. Read the runtime's metadata for the actual model and effort when available. Record any fallback or inheritance. Report fields that the runtime did not expose as unverified.

## Panels and cross-judging

- A configured panel fixes the candidate or reviewer count. Launch one delegate per row in the stored order, including duplicate pairs and inheritance entries. Associate each row with its own candidate or reviewer ID before launching. Keep per-delegate scopes, output isolation and upstream verification. If the native concurrency limit is reached, collect results and free slots before continuing launches in order. Completion order can differ from launch order.
- For an unset panel, keep the upstream fan-out and use session inheritance for every slot. Arena and Interrogate each start from two slots. Architect uses the same default when it calls Arena. Arena can add slots for additional directions when its panel is unset.
- When Architect calls Arena, require at least two structurally distinct sketches before synthesis. If its runners converge on one shape or only one sketch is available, ask an existing runner to revise its sketch toward a distinct shape through the runtime's follow-up or resume tool. If that is unavailable, the parent develops the second sketch and reports the loss of an independent perspective. Use the existing runner slots for this step. Interrogate reruns each proposed finding and does not use a cross-judge.
- Count distinct models using the actual child model identifiers recorded by the runtime. Effort differences, duplicate aliases and inherited slots on the same model can produce independent attempts on one model. When metadata is unavailable, report the launches and say which model differences could not be verified. Apply the same check when another upstream workflow requires its verifier to run on a different model family from the author.
- After all Arena runners finish, scan the cross-judge pool in order for the first eligible candidate. Exclude inheritance aliases, the parent's resolved model and models in the same family. Use the adapter’s model families because each native runtime delegates within its own provider. Session inheritance cannot provide a cross-judge. If the parent model or eligibility cannot be established, or no eligible model runs, record that Phase C was skipped and keep the parent's scoring, synthesis and verification. If the runtime falls back to the parent's model or family during a judge run, discard its verdict and continue with the next eligible entry.
