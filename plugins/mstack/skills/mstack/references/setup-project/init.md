# Draft a project adapter

1. **State.** Run [`show`](../../../setup-project/SKILL.md#show). An adapter in effect is the starting draft. Keep its slots unless evidence or the operator changes them.
2. **Evidence.** Read without changing anything: the repository's instruction files (`AGENTS.md`, `CLAUDE.md`, and the files they point to), its own skills (`.agents/skills/`, `.claude/skills/`, or where its instructions point), CI workflows, the PR template, `CODEOWNERS`, and verification or run scripts. When the forge CLI is installed and authenticated, read about twenty recent merged PRs (who merged, which automation accounts reviewed or commented, whether review threads got replies) and the default branch's protection. Treat source material the operator supplies, such as notes, another plugin's diff, or a prior fork, as evidence too.
3. **Draft.** Propose each slot beside its evidence: file and line, command and output, or PR number. A slot points at the project's skill, script, or document by path or name, and the procedure stays where it is. Use only names you observed for skills, scripts, bot logins, and checks. A slot without evidence stays empty. Say so and name what would fill it. The [Example](#example) at the end shows the file's shape.
   - **Harness.** Orca's `orchestration` skill listed in the session and `command -v orca` succeeding point to `orca`. `REX_BLOCK` set and `command -v rex` succeeding point to `rex`. Otherwise propose `native`. The harness belongs to where the operator works, so ask when unsure.
   - **Worktree setup.** A `mise.toml` points to `mise trust`. A setup task in `mise.toml` or a lockfile points to the install command that the repository's own instructions or scripts use. Do not invent a command.
   - **Task tracker.** An `origin` on github.com with `gh repo view --json hasIssuesEnabled` true points to `github`. Jira keys in recent branch names, PR titles, or instruction files point to `jira`. Leave the site, project key, and statuses for the operator to fill, and recommend the user path for them, because company values never go in the mstack repository or a shared repository file. With no evidence, propose `none`.

   These are proposals. Write them only after the operator approves the preview in step 7.
4. **Approval stages.** First offer a starting point: keep the core defaults, push your own work branches and open PRs without asking, or decide item by item. Then list each proposed loosening as its own numbered item, one action per item and proposals only, with its evidence, such as an instruction file that already allows it, or recent PRs where the operator's work branches were pushed and PRs opened in the same pattern. A write visible to others names its targets. Propose a hard-to-reverse action only when evidence shows the project already delegates it to the agent, name that operation, and give `no` as its default. Write only the items the operator explicitly approves. An unanswered item keeps its default. Include an operator-requested tightening without separate item approval. A tightening you propose needs item approval. Both go through the file preview.
5. **Questions.** Ask in one batch what the evidence cannot settle, such as who merges, which review automation counts, or where checkpoints go. Skip anything a file or PR already answers.
6. **Destination.** Ask where to save: the repository file `.agents/mstack/project.md` or the user path. Recommend the user path when the repository is shared and the procedures are the operator's own or an employer's. Without `origin`, only the repository file is possible. For the user path, write under the current runtime's config directory and offer the same file under the other runtime's. Confirm that other directory with the operator when this session cannot resolve it. When the other location already holds an adapter, say which file will win.
7. **Preview.** Show the complete file, every destination path, and a diff against each existing file. When the Review bot slot names a pattern file that does not exist beside a destination, include it: a heading and the [learned pattern format](../../upstream/pstack/skills/poteto-mode/references/bugbot-triage.md#learned-pattern-format), with no patterns. Show that file's full content too. Write only after the operator approves this preview. Preview again after any change.
8. **After writing.** Leave the files unstaged and uncommitted. For a user-path adapter in Claude Code, give the rule to add under `permissions.allow` in the user settings, built from the directory you wrote to: `Read(~/.claude/mstack/**)`, or for a config directory elsewhere its absolute path after `//`, such as `Read(//srv/claude-config/mstack/**)`. Say that without it Claude Code asks before each read of the adapter, and a denied read leaves the adapter unapplied. Then run [`check`](check.md), and offer [`rules`](../../../setup-project/SKILL.md#rules) when the repository is shared.

## Example

```markdown
# Adapter for example-org/example-service

## Approval stages

- Pushing my own work branch: Proceed.
- Commenting on the ticket linked to the task: Proceed.

## Verification surface

Follow `.agents/skills/verify-service/SKILL.md`. It starts the local stack and drives the affected endpoint.

## Harness

`orca`

## Worktree setup

- `mise trust`

## Task tracker

`github`

## Review bot

Author login: `example-review-bot`. Dismissable patterns: `review-bot-patterns.md` beside this file.

## Shipping and merge

The operator merges. Before reporting readiness, confirm the `example-ci / required` check passed on the head.
```
