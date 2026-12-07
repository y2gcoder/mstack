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

Read [Draft a project adapter](../mstack/references/setup-project/init.md). Run `show`, gather evidence, and draft the adapter. Confirm the destination and get explicit approval for each proposed change to Approval stages. Show the complete files, their paths, and diffs against existing files. Write only after the operator approves the preview. Preview again after any change. Leave the files unstaged and uncommitted, then run `check`.

## check

Read [Check a project adapter](../mstack/references/setup-project/check.md). Resolve the adapter as in `show` and report findings with file and line. Test that named tools and files exist without running the named commands. Change nothing.

## rules

Run `show`. Propose permission rules for the hard-to-reverse operations the operator keeps. Leave out operations explicitly delegated by the instructions or the Approval stages slot. Offer rules for merge and force-push. For deploy, release, deleting remote branches or data, and pushes to a shared branch, ask for the operator's exact commands before proposing rules of the same shape. Mark those additional rules as untested.

Read the rules for the current runtime, [Codex](../mstack/references/setup-project/rules-codex.md) or [Claude Code](../mstack/references/setup-project/rules-claude-code.md). Use that reference to prepare the rules and explain their coverage. Show the file path, the rules to add, and a diff against the current file. Write only after the operator approves the preview. Preview again after any change.
