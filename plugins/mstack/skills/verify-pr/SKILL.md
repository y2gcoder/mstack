---
name: verify-pr
description: "Run independent verification of a PR's real user path or check whether a saved verdict covers the current changes."
disable-model-invocation: true
argument-hint: "[PR | local base and head refs] [run | status]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# Verify a PR

Read [independent PR verification](../mstack/references/pr-verification.md) and the active runtime adapter ([Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md)). Resolve the [project adapter](../mstack/references/project-adapter.md) and follow the [external action stages](../mstack/references/external-actions.md). Use the supplied PR or local base and head refs. Default to `run`. With `status`, recheck the target and existing evidence without launching a verifier. Use an evidence path when supplied. If there is no readable receipt for the current target, report readiness as blocked.
