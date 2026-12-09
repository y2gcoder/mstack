---
name: setup-project
description: Show, create, migrate, or check this repository's mstack project adapter, drafting each slot from the repository's own evidence, and propose the runtime permission rules that enforce what the operator keeps for themself.
disable-model-invocation: true
argument-hint: "[show | init [source material] | migrate | check | rules]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# setup-project

Run this workflow on explicit invocation. Read the [project adapter](../mstack/references/project-adapter.md), the [external action stages](../mstack/references/external-actions.md), and the current runtime adapter, [Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md), relative to this skill's directory. They define the slots, the lookup, and the limits on loosening. Apply them as written. Resolve runtime config directories as in [model profiles](../mstack/references/model-profiles.md). When the variable is unset or empty, use `.claude` or `.codex` under the home directory, and never build a path from an empty variable. With no argument, run `show` and list the commands using the current runtime's invocation syntax.

## show

Resolve the adapter as the project adapter's Lookup says. Report the repository and project identity from `origin`, with credentials redacted, or explain why a user path cannot be derived. For the old user path, report the owner/repository key and that it can identify repositories on different hosts.

Show each candidate path, whether it exists, and the source in effect. Label the current runtime's projections as in effect only when the shared adapter supplies the base. If lookup reports a peer-only adapter, report its path and the effective defaults. Use only the existence of that peer file. Suggest running `setup-project show` in its runtime to inspect it. On a lookup error, report the resolver's diagnostic and any affected file it identifies. End the inspection there. Load slot contents only after successful lookup.

For each slot, show its supplying file or the default. Report unknown `##` headings, loosening outside the effective Approval stages slot, and statements outside it about who performs an external action. Omit those entries from the effective slots.

Change nothing.

## init

Read [Draft a project adapter](../mstack/references/setup-project/init.md). Run `show`, gather evidence, and draft the adapter. Get per-grant approvals for proposed Approval stages items and confirmation for the complete file preview. When a new user-path adapter is appropriate, default to the shared location. Offer [migration](#migrate) when the current legacy user adapter is active. Leave the files unstaged and uncommitted, then run `check`.

## migrate

Read [Migrate a legacy user adapter](../mstack/references/setup-project/init.md#migrate-a-legacy-user-adapter). Run `show` and preview the migration of this runtime's active legacy user adapter, including its sidecars and proposed archival path. Confirm each approval grant and the archival in the preview before writing.

## check

Read [Check a project adapter](../mstack/references/setup-project/check.md). Resolve the adapter as in `show` and report findings with file and line. Test that named tools and files exist without running the named commands. Change nothing.

## rules

Run `show`. Propose permission rules for the hard-to-reverse operations the operator keeps. Leave out operations explicitly delegated by the instructions or the Approval stages slot. Offer rules for merge and force-push. For deploy, release, deleting remote branches or data, and pushes to a shared branch, ask for the operator's exact commands before proposing rules of the same shape. Mark those additional rules as untested.

Read the rules for the current runtime, [Codex](../mstack/references/setup-project/rules-codex.md) or [Claude Code](../mstack/references/setup-project/rules-claude-code.md). Use that reference to prepare the rules and explain their coverage. Show the file path, the rules to add, and a diff against the current file. Write only after the operator approves the preview. Preview again after any change.
