# mstack in Codex

Read `<pstack>/skills/<name>/SKILL.md` when the playbook calls another skill. Follow its linked references and run applicable scripts from that checkout. Treat source slash commands as names for the corresponding workflows.

| pstack term | Codex behavior |
| --- | --- |
| Todo list, TodoWrite | Use the plan tool when available. Keep the selected playbook’s steps in working context when it is unavailable. |
| Task, generalPurpose, Explore, `readonly` | Use the session’s subagent tools when available and permitted. Use `worker` for general implementation and `explorer` for investigation. Pass the scope, permitted changes, and success criteria in the brief. A read-only brief is an instruction and the parent session controls the sandbox. |
| `run_in_background`, `resume`, `file_attachments` | Use the session’s available background, follow-up and wait operations. Give each worker the relevant paths. |
| Model, effort, fast | Use the [mstack model profile](model-profiles.md) as described below. Count reviewers as different models only when they actually use different models. |
| AskQuestion | Use the session’s question tool or ask in chat when an answer is needed. |
| Grep, Glob, Read, Bash | Use the session’s file and shell tools. |
| `control-cli`, `control-ui` | Run the affected command or drive the real UI with the session’s browser tools and the repository’s verification workflow. |
| `create-skill`, `.cursor/skills/` | Use Codex’s built-in `skill-creator` when the session lists it, or write the `SKILL.md` directly. Follow the repository’s `.agents/skills/` convention. |
| `~/.cursor/skills/` as a user-level destination, such as in `reflect` | The user-level skill directory that Codex loads. Ask the user when it is not established. |
| Another vendor's model, such as a second opinion or the trail review in `show-me-your-work` | Use another model family that the spawn schema accepts, checked as the [model profiles](model-profiles.md#panels-and-cross-judging) describe, and report it when none is available. |
| `.cursor/rules/`, `.cursor/skills/` as agent-facing files in scope, such as the inventory in `no-prose` | Include the Codex instruction files the repository keeps: `AGENTS.md` at any level and `.agents/skills/`, along with any `CLAUDE.md` or `.cursor/` files present. |
| The Eval playbook, including a link to `poteto-mode/playbooks/eval.md` from another skill such as `no-prose`, its `agent-transcripts/` audit, its dispatch-only model, and a judge from another vendor | Follow the [mstack Eval playbook](eval.md). It audits each run's own tool results, scripts the dispatching, and chooses the judge, recording the limitation when no other vendor or family is available. |
| `deslop`, `/deslop` | mstack maps no Codex skill to it. Before commit, review the diff and remove unnecessary comments, dead code, and unrelated edits. |
| `/loop` | Continue the requested iterations with the session’s available tools until the playbook’s stopping condition. Use a persistent automation only when the user requests one. |
| Cursor cloud agent, `environment: "cloud"`, `cloud_base_branch`, a new cloud VM | Give each native subagent its own worktree on the named branch or commit, through the repository's Orca workflow when it has one, and pass the path in the brief. Write state that a playbook keeps in an agent's or project's store to the checkpoint location in [working in long sessions](long-sessions.md#leave-a-checkpoint). |
| A cloud-agent URL in Session pickup | Codex cannot open it. Ask for the pushed branch or the transcript. |
| `/orchestrate`, the separate `orchestrate` plugin, or a request for Orca workers | Only when the operator asks for it. Check both first: `command -v orca` succeeds and the session lists Orca's `orchestration` skill. If both hold, follow [Orca orchestration](orca-orchestration.md). If either is missing, do not open that file or write `orca` commands: say Orca is unavailable and answer with the Multi-phase plan run by native subagents, with each worker's brief and a verifier brief for a subagent that did not write the change. |
| Benny, `make-bot-ui` | Not available. Both run on Cursor Automations, Benny as Slack-triggered routines and `make-bot-ui` as a webhook routine created with `update_state`, and mstack has no counterpart. |
| PR operations | Use local git, `gh`, or the available GitHub tools. Apply the [external action stages](external-actions.md) to each push, PR write, and merge. |
| Other Cursor Automations, Bugbot, or external model panels | Use an equivalent when the session provides one. If a step depends on an unavailable capability, record which step was skipped and what that leaves unverified. |

When the [project adapter](project-adapter.md) fills a slot that covers one of these rows, such as Verification surface for `control-cli` and `control-ui`, Pre-PR review for `deslop`, or Opening a PR for PR operations, the slot applies.

## Native roles

Use `mstack-delegate` for `poteto-agent` and `mstack-comment-review` for `comment-sicko`. Pass the absolute path of the original agent prompt from `<pstack>/agents/` and the absolute path of `poteto-mode/SKILL.md` in each delegate brief. If the named role is unavailable, use its original prompt with the built-in `worker` or `explorer` as appropriate. The parent owns the playbook and final verification.

## Delegation settings

Read [model profiles](model-profiles.md) and apply its [worker kickoff](model-profiles.md#worker-kickoff) at every native spawn. Start a fresh child with `fork_turns: "none"` when that field is available, or with history forking off on tools that use `fork_context`. For a resolved pair, pass the slug as `model` and the effort as `reasoning_effort` in `spawn_agent`. For session inheritance, omit both fields. Use an agent definition without model or effort overrides because definition values can take precedence. If a named agent has conflicting settings, use the appropriate built-in or default child and retain the original role prompt in the brief. Use the native wait operation to collect results.

For Arena eligibility, get the parent's resolved model from current-session metadata. Compare it to the candidate's canonical catalog slug, normalizing any known runtime aliases first. Use model families named by the runtime or its catalog descriptions, for example Sol and Astra across generations. Same-family versions and aliases of the parent are excluded. Check the actual child model when runtime metadata is available. For CLI sessions, Codex rollout `turn_context` records the model and effort for each thread. Use the current thread and its children to match each slot.

## Available settings

Use the active `spawn_agent` schema to check which overrides and models the session can use. When the CLI and `jq` are already available, read the catalog's per-model effort lists with:

```sh
codex debug models | jq -r '
  .models[] | select(.visibility == "list") |
  [.slug, ([.supported_reasoning_levels[].effort] | join(", "))] | @tsv'
```

Check each model against any delegation restrictions in the active schema. Present one row per model with its own effort list. If the CLI catalog is unavailable, use model descriptions when they confirm model-specific combinations. Otherwise ask the user to check `/model` and its effort picker for a model accepted by the spawn schema. The top-level picker alone does not establish that a model can be selected for a subagent. If the spawn schema lacks either override, report the missing field and use the available native inheritance path. A speed or service-tier selector is separate from the model and reasoning pair.

For the recommended profile, take the first confirmed delegatable model in catalog order whose slug ends in `-luna` for lightweight, `-sol` for general-purpose, and `-astra` for judgment. Leave a category without a model when its family has no confirmed entry.

Use the explicit `mstack:setup-mstack` skill for model configuration mentioned by the upstream `setup-pstack` workflow. For playbooks that need transcripts, start with the current personal session’s history and read other personal sessions only when the requested workflow calls for it.

When independent review or delegation is unavailable, perform the supported checks and report the resulting limit. Verify at the actual entry point called for by the playbook.

## Independent PR verification

For the independent verdict in Shipping, Autopilot, or a direct `verify-pr` request, follow [independent PR verification](pr-verification.md). Use a fresh native subagent with history forking disabled and read-only access to the proposed changes. The verifier can write isolated runtime state and evidence when the verification path needs it. Pass the bundled reference path and the revision IDs. If the available tools cannot give the delegate the real execution surface, report a blocked verdict.

## Eval

For an [Eval](eval.md), use an isolated Codex session pointed at the designated plugin installation when testing registration or skill selection. Use the app server’s skill list and skill-picker input for explicit invocations. Start each trial on a new ephemeral thread. Check the current thread’s completed tool results for successful reads, including shell commands that reach outside its working directory and plugin, and its runtime metadata for the model. For the judge, send only the blind packet to a fresh session with history forking off. A Claude Code print session with tools off is the judge from another vendor when Claude Code is installed and authenticated. Otherwise use another family from the catalog and confirm it from the thread metadata.
