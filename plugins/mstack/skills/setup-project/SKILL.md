---
name: setup-project
description: Show, create, or check this repository's mstack project adapter, drafting each slot from the repository's own evidence.
disable-model-invocation: true
argument-hint: "[show | init [source material] | check]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# setup-project

Run this workflow on explicit invocation. Read the [project adapter](../mstack/references/project-adapter.md), the [external action stages](../mstack/references/external-actions.md), and the current runtime adapter, [Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md), relative to this skill's directory. They define the slots, the lookup, and the limits on loosening. Apply them as written. Resolve runtime config directories as in [model profiles](../mstack/references/model-profiles.md). When the variable is unset or empty, use `.claude` or `.codex` under the home directory, and never build a path from an empty variable. With no argument, run `show` and list the three commands with the current runtime's invocation.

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
3. **Draft.** Propose each slot beside its evidence: file and line, command and output, or PR number. A slot points at the project's skill, script, or document by path or name, and the procedure stays where it is. Use only names you observed for skills, scripts, bot logins, and checks. A slot without evidence stays empty. Say so and name what would fill it.
4. **Approval stages.** First offer a starting point: keep the core defaults, push your own work branches and open PRs without asking, or decide item by item. Then list each proposed loosening as its own numbered item, one action per item and proposals only, with its evidence, such as an instruction file that already allows it, or recent PRs where the operator's work branches were pushed and PRs opened in the same pattern. A write visible to others names its targets. Propose a hard-to-reverse action only when evidence shows the project already delegates it to the agent, name that operation, and give `no` as its default. Write only the items the operator explicitly approves. An unanswered item keeps its default. Write a tightening as soon as the operator asks for it. A tightening you propose yourself is an item too and needs the same approval.
5. **Questions.** Ask in one batch what the evidence cannot settle, such as who merges, which review automation counts, or where checkpoints go. Skip anything a file or PR already answers.
6. **Destination.** Ask where to save: the repository file `.agents/mstack/project.md` or the user path. Recommend the user path when the repository is shared and the procedures are the operator's own or an employer's. Without `origin`, only the repository file is possible. For the user path, write under the current runtime's config directory and offer the same file under the other runtime's. Confirm that other directory with the operator when this session cannot resolve it. When the other location already holds an adapter, say which file will win.
7. **Preview.** Show the complete file, every destination path, and a diff against each existing file. When the Review bot slot names a pattern file that does not exist beside a destination, include it: a heading and the [learned pattern format](../mstack/upstream/pstack/skills/poteto-mode/references/bugbot-triage.md#learned-pattern-format), with no patterns. Show that file's full content too. Write only after the operator approves this preview. Preview again after any change.
8. **After writing.** Leave the files unstaged and uncommitted. For a user-path adapter in Claude Code, give the rule to add under `permissions.allow` in the user settings, built from the directory you wrote to: `Read(~/.claude/mstack/**)`, or for a config directory elsewhere its absolute path after `//`, such as `Read(//srv/claude-config/mstack/**)`. Say that without it Claude Code asks before each read of the adapter, and a denied read leaves the adapter unapplied. Then run `check`.

## check

Resolve as `show` does and report each finding with its file and line:

- A `##` heading that is not exactly a slot name. mstack ignores it.
- A loosening outside Approval stages. mstack ignores it.
- A loosening in Approval stages beyond [Changing a stage](../mstack/references/external-actions.md#changing-a-stage): a write visible to others without named targets, or a hard-to-reverse action that is not named explicitly.
- A skill, script, file, or command a slot names that does not exist. Test that it exists. Do not run it.
- A missing pattern file for the Review bot slot.
- User-path copies under both runtime config directories that differ, adapters or pattern files. Show the diff.

Change nothing.
