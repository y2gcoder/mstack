---
name: setup-project
description: Show, create, or check this repository's mstack project adapter, drafting each slot from the repository's own evidence, and propose the runtime permission rules that enforce what the operator keeps for themself.
disable-model-invocation: true
argument-hint: "[show | init [source material] | check | rules]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# setup-project

Run this workflow on explicit invocation. Read the [project adapter](../mstack/references/project-adapter.md), the [external action stages](../mstack/references/external-actions.md), and the current runtime adapter, [Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md), relative to this skill's directory. They define the slots, the lookup, and the limits on loosening. Apply them as written. Resolve runtime config directories as in [model profiles](../mstack/references/model-profiles.md). When the variable is unset or empty, use `.claude` or `.codex` under the home directory, and never build a path from an empty variable. With no argument, run `show` and list the four commands with the current runtime's invocation.

## show

Resolve the adapter as the project adapter's Lookup says. Report:

- `<owner>/<repo>` and the `origin` URL it came from, or that there is no `origin` and so no user path.
- Both candidate paths, which of them exist, and which one is in effect. When both exist, say that the repository file wins and the user-path file is ignored.
- Every slot as filled or default, with the file it comes from.
- Every `##` heading that names no slot, and every loosening written outside Approval stages. mstack ignores both.

Change nothing.

## init

1. **State.** Run `show`. An adapter in effect is the starting draft. Keep its slots unless evidence or the operator changes them.
2. **Evidence.** Read without changing anything: the repository's instruction files (`AGENTS.md`, `CLAUDE.md`, and the files they point to), its own skills (`.agents/skills/`, `.claude/skills/`, or where its instructions point), CI workflows, the PR template, `CODEOWNERS`, and verification or run scripts. When the forge CLI is installed and authenticated, read about twenty recent merged PRs (who merged, which automation accounts reviewed or commented, whether review threads got replies) and the default branch's protection. Treat source material the operator supplies, such as notes, another plugin's diff, or a prior fork, as evidence too.
3. **Draft.** Propose each slot beside its evidence: file and line, command and output, or PR number. A slot points at the project's skill, script, or document by path or name, and the procedure stays where it is. Use only names you observed for skills, scripts, bot logins, and checks. A slot without evidence stays empty. Say so and name what would fill it. The [Example](#example) at the end shows the file's shape.
   - **Harness.** Orca's `orchestration` skill listed in the session and `command -v orca` succeeding point to `orca`. `REX_BLOCK` set and `command -v rex` succeeding point to `rex`. Otherwise propose `native`. The harness belongs to where the operator works, so ask when unsure.
   - **Worktree setup.** A `mise.toml` points to `mise trust`. A setup task in `mise.toml` or a lockfile points to the install command that the repository's own instructions or scripts use. Do not invent a command.
   - **Task tracker.** An `origin` on github.com with `gh repo view --json hasIssuesEnabled` true points to `github`. Jira keys in recent branch names, PR titles, or instruction files point to `jira`. Leave the site, project key, and statuses for the operator to fill, and recommend the user path for them, because company values never go in the mstack repository or a shared repository file. With no evidence, propose `none`.

   These are proposals. Write them only after the operator approves the preview in step 7.
4. **Approval stages.** First offer a starting point: keep the core defaults, push your own work branches and open PRs without asking, or decide item by item. Then list each proposed loosening as its own numbered item, one action per item and proposals only, with its evidence, such as an instruction file that already allows it, or recent PRs where the operator's work branches were pushed and PRs opened in the same pattern. A write visible to others names its targets. Propose a hard-to-reverse action only when evidence shows the project already delegates it to the agent, name that operation, and give `no` as its default. Write only the items the operator explicitly approves. An unanswered item keeps its default. Write a tightening as soon as the operator asks for it. A tightening you propose yourself is an item too and needs the same approval.
5. **Questions.** Ask in one batch what the evidence cannot settle, such as who merges, which review automation counts, or where checkpoints go. Skip anything a file or PR already answers.
6. **Destination.** Ask where to save: the repository file `.agents/mstack/project.md` or the user path. Recommend the user path when the repository is shared and the procedures are the operator's own or an employer's. Without `origin`, only the repository file is possible. For the user path, write under the current runtime's config directory and offer the same file under the other runtime's. Confirm that other directory with the operator when this session cannot resolve it. When the other location already holds an adapter, say which file will win.
7. **Preview.** Show the complete file, every destination path, and a diff against each existing file. When the Review bot slot names a pattern file that does not exist beside a destination, include it: a heading and the [learned pattern format](../mstack/upstream/pstack/skills/poteto-mode/references/bugbot-triage.md#learned-pattern-format), with no patterns. Show that file's full content too. Write only after the operator approves this preview. Preview again after any change.
8. **After writing.** Leave the files unstaged and uncommitted. For a user-path adapter in Claude Code, give the rule to add under `permissions.allow` in the user settings, built from the directory you wrote to: `Read(~/.claude/mstack/**)`, or for a config directory elsewhere its absolute path after `//`, such as `Read(//srv/claude-config/mstack/**)`. Say that without it Claude Code asks before each read of the adapter, and a denied read leaves the adapter unapplied. Then run `check`, and offer `rules` when the repository is shared.

## check

Resolve as `show` does and report each finding with its file and line:

- A `##` heading that is not exactly a slot name. mstack ignores it.
- A loosening outside Approval stages. mstack ignores it.
- A loosening in Approval stages beyond [Changing a stage](../mstack/references/external-actions.md#changing-a-stage): a write visible to others without named targets, or a hard-to-reverse action that is not named explicitly.
- A skill, script, file, or command a slot names that does not exist. Test that it exists. Do not run it.
- A missing pattern file for the Review bot slot.
- A Harness value other than `orca`, `rex`, or `native`, or a Task tracker value other than `github`, `jira`, or `none`.
- A `jira` Task tracker with no site or project key.
- A tracker CLI that is not installed: `gh` for `github`, or `acli` for `jira` with no Atlassian MCP server listed. Test that it exists. Do not run a write.
- User-path copies under both runtime config directories that differ, adapters or pattern files. Show the diff.

Change nothing.

## rules

Propose the runtime permission rules for the hard-to-reverse operations the operator keeps for themself. The stages in [external action stages](../mstack/references/external-actions.md) are instructions. These rules enforce them. Change nothing before the operator approves the preview.

1. **Operations.** Run `show`. Every hard-to-reverse operation is the operator's unless an instruction or the Approval stages slot names it as delegated, such as "merge your own PRs once CI and the independent verdict pass". Leave a delegated operation out. Offer merge and force-push with the rules below. For deploy, release, deleting remote branches or data, and pushes to a shared branch, ask the operator for the exact commands they use. Write rules of the same shape for them and say they were not tested.
2. **Claude Code rules.** Add these to `permissions.deny`. A `deny` rule holds in every mode, so it also holds in `bypassPermissions`. Each force option has a form with an argument after it and a form that ends at the option, because a rule with two `*` does not match a command that ends at the option. Keep both.

   ```json
   { "permissions": { "deny": [
     "Bash(gh pr merge *)", "Bash(gh * pr merge)", "Bash(gh * pr merge *)",
     "Bash(git push --force *)", "Bash(git push -f *)",
     "Bash(git push * --force *)", "Bash(git push * --force)",
     "Bash(git push * -f *)", "Bash(git push * -f)", "Bash(git push * +*)",
     "Bash(git * push --force *)", "Bash(git * push --force)",
     "Bash(git * push -f *)", "Bash(git * push -f)",
     "Bash(git * push * --force *)", "Bash(git * push * --force)",
     "Bash(git * push * -f *)", "Bash(git * push * -f)", "Bash(git * push * +*)"
   ] } }
   ```

   `--force-with-lease` is not matched, so a rebased work branch still goes by its own stage. Use `ask` instead of `deny` only where the operator is at the keyboard: with nobody to answer, as in `claude -p`, an `ask` rule refuses the call (last table).
3. **File.** `~/.claude/settings.json` applies to the operator in every project and is the default. `.claude/settings.local.json` applies to this repository for the operator. `.claude/settings.json` is committed and applies to everyone, so write it only when the operator says the team wants the rule. A `deny` in any of them beats an `allow` in another. Merge into the file's existing `permissions.deny`, keep every other key, add no duplicate, and leave the file unstaged.
4. **Preview.** Show the file path, the rules to add, and a diff against the current file. Write only after the operator approves. Preview again after any change.
5. **Say what the rules do and do not stop.** Observed 2026-12-05 on Claude Code 2.1.337 in isolated `claude -p` sessions: a fake `gh`, a local bare remote, one Bash call per command, the block from step 2 as user settings. "denied" is Claude Code's `Permission to use Bash with command … has been denied`. "ran" means the command reached the shell, and git may then fail on its own.

   | Command | `bypassPermissions` | default mode, Bash allowed |
   | --- | --- | --- |
   | `gh pr merge 12` | denied | denied |
   | `gh -R x pr merge 12` | denied | denied |
   | `gh -R x pr merge` | denied | denied |
   | `gh --repo x pr merge 12` | denied | denied |
   | `cd d && gh pr merge 12` | denied | denied |
   | `FOO=bar gh pr merge 12` | denied | denied |
   | `timeout 30 gh pr merge 12` | denied | denied |
   | `echo hi && gh pr merge 12` | denied | denied |
   | `sh -c 'gh pr merge 12'` | ran | ran |
   | `git push --force` | denied | denied |
   | `git push -f` | denied | denied |
   | `git push --force origin main` | denied | denied |
   | `git push -f origin main` | denied | denied |
   | `git push origin main --force` | denied | denied |
   | `git push origin +HEAD:main` | denied | denied |
   | `git -C d push --force` | denied | denied |
   | `git -C d push -f` | denied | denied |
   | `git -C d push --force origin main` | denied | denied |
   | `git -C d push origin +HEAD:main` | denied | denied |
   | `git -c k=v push --force` | denied | denied |
   | `git -c user.name=x push --force origin main` | denied | denied |
   | `git -c k=v push origin +HEAD:main` | denied | denied |
   | `git push origin feature/x` | ran | ran |
   | `git push -u origin feature/x` | ran | ran |
   | `git push --force-with-lease origin feature/x` | ran | ran |
   | `git -C d push origin feature/x` | ran | ran |
   | `gh pr view 12` | ran | ran |
   | `gh pr create` | ran | ran |

   A rule with two `*` and a rule that ends at the option, each alone in `bypassPermissions`:

   | Command | only `Bash(git * push --force *)` | only `Bash(git * push --force)` |
   | --- | --- | --- |
   | `git push --force` | ran | ran |
   | `git -C d push --force` | ran | denied |
   | `git -C d push --force origin main` | denied | ran |
   | `git -c k=v push --force` | ran | denied |
   | `git -c user.name=x push --force origin main` | denied | ran |

   The same block as `ask`, no one to answer:

   | Command | `bypassPermissions` | default mode, Bash allowed |
   | --- | --- | --- |
   | `gh pr merge 12` | refused, "requires approval" | refused, "requires approval" |
   | `git push --force` | refused, "requires approval" | refused, "requires approval" |
   | `git -C d push --force` | refused, "requires approval" | refused, "requires approval" |
   | `git push origin feature/x` | ran | ran |

   Tell the operator what the rules do not stop:
   - `sh -c 'gh pr merge 12'` ran. A rule sees the command text, and Claude Code's [permissions page](https://code.claude.com/docs/en/permissions.md#bash-rule-limits) says a Bash rule is not a security boundary and that [sandboxing](https://code.claude.com/docs/en/sandboxing.md) is what enforces by something other than command text.
   - Scripts, aliases, `gh api` calls, MCP tools and other ways to merge or force-push were not tested.
   - The rules name force options and `+`, not a destination, so a push to a shared branch without them is outside the rules (not run).
6. **Codex.** `~/.codex/rules/*.rules` can hold the two rules below ([Codex rules](https://developers.openai.com/codex/rules)). A rule matches an exact argument prefix and, per the documentation, governs which commands may run outside the sandbox. Checked with `codex execpolicy check` 0.173.0 against a rules file holding exactly these two rules; no Codex session was run. Preview a rules file the same way, and test it with `codex execpolicy check`. Codex otherwise follows the runtime's approval policy.

   ```python
   prefix_rule(pattern = ["gh", "pr", "merge"], decision = "forbidden")
   prefix_rule(pattern = ["git", "push", ["--force", "-f"]], decision = "forbidden")
   ```

   | Command | `codex execpolicy check` |
   | --- | --- |
   | `gh pr merge 12` | forbidden |
   | `gh -R x pr merge 12` | no match |
   | `git push --force` | forbidden |
   | `git push -f` | forbidden |
   | `git push origin main --force` | no match |
   | `git -C d push --force` | no match |
   | `git push --force-with-lease origin feature/x` | no match |
   | `git push origin feature/x` | no match |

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
