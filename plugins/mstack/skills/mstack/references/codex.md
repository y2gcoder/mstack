# mstack in Codex

Read `<pstack>/skills/<name>/SKILL.md` when the playbook calls another skill. Follow its linked references and run applicable scripts from that checkout. Treat source slash commands as names for the corresponding workflows.

| pstack term | Codex behavior |
| --- | --- |
| Todo list, TodoWrite | Use the plan tool when available. Keep the selected playbook’s steps in working context when it is unavailable. |
| Task, generalPurpose, Explore, `readonly` | Use the session’s subagent tools when available and permitted. Use `worker` for general implementation and `explorer` for investigation. Pass the scope, permitted changes, and success criteria in the brief. A read-only brief is an instruction and the parent session controls the sandbox. |
| `run_in_background`, `resume`, `file_attachments` | Use the session’s available background, follow-up and wait operations. Give each worker the relevant paths. |
| Model, effort, fast | Use the models and effort values the current tool supports. The mstack roles inherit the parent session’s settings by default. Count reviewers as different models only when they actually use different models. |
| AskQuestion | Use the session’s question tool or ask in chat when an answer is needed. |
| Grep, Glob, Read, Bash | Use the session’s file and shell tools. |
| `control-cli`, `control-ui` | Run the affected command or drive the real UI with the session’s browser tools and the repository’s verification workflow. |
| `create-skill`, `.cursor/skills/` | Use Codex’s `skill-creator` and the repository’s `.agents/skills/` convention. |
| `/loop` | Continue the requested iterations with the session’s available tools until the playbook’s stopping condition. Use a persistent automation only when the user requests one. |
| PR operations | Use local git, `gh`, or the available GitHub tools under the repository’s authorization rules. |
| Cursor-only Automations, Bugbot, cloud agents, or external model panels | Use an equivalent when the session provides one. If a step depends on an unavailable capability, record which step was skipped and what that leaves unverified. |

## Native roles

Use `mstack-delegate` for `poteto-agent` and `mstack-comment-review` for `comment-sicko`. Pass the absolute path of the original agent prompt from `<pstack>/agents/` and the absolute path of `poteto-mode/SKILL.md` in each delegate brief. If the named role is unavailable, use its original prompt with the built-in `worker` or `explorer` as appropriate. The parent owns the playbook and final verification.

For `setup-pstack`, use Codex’s model and reasoning settings for the current session. When the user asks to persist settings for a role, use `model` or `model_reasoning_effort` in that role’s installed TOML. Use only values available in the current Codex client. For playbooks that need transcripts, start with the current personal session’s history and read other personal sessions only when the requested workflow calls for it.

When independent review or delegation is unavailable, perform the supported checks and report the resulting limit. Verify at the actual entry point called for by the playbook.
