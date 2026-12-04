---
name: verify-mstack
description: "Replay mstack's real skill entry points in isolated Codex and Claude Code sessions, compare revisions, and inspect the evidence."
---

# Verify mstack

Use the [mstack Eval playbook](../../../plugins/mstack/skills/mstack/references/eval.md) and [independent PR verification](../../../plugins/mstack/skills/mstack/references/pr-verification.md) for the evidence and verdict conventions. Choose [sharpen](cases/sharpen/README.md) or [reflect](cases/reflect/README.md).

Run from the repository root with the pinned Python and authenticated local CLIs. On macOS, add `--claude-keychain` if your existing Claude subscription credentials live in Keychain. Use a new evidence directory per run.

```sh
mise exec -- python -B .agents/skills/verify-mstack/run.py \
  --base 2ec6049 --head daf67f3 --runtime both --check-eval HEAD \
  --claude-keychain --evidence .mstack-evidence/sharpen-historical
```

```sh
mise exec -- python -B .agents/skills/verify-mstack/run.py \
  --case reflect --base v0.5.0 --head HEAD --runtime both --check-eval HEAD \
  --claude-keychain --evidence .mstack-evidence/reflect
```

Use `--head HEAD` to verify the current committed version, or select either `--runtime codex` or `--runtime claude`. The `--check-eval REV` option independently checks the installed Eval entry point at that revision, and expects its step 1 to be "Frame and preregister". Add `--trials K` to run each cell in K fresh sessions. Use 2 or more for a promote decision, because skill selection and replies vary between runs. The runner supports Codex file-backed authentication or `OPENAI_API_KEY`, and Claude Code file-backed authentication, macOS Keychain opt-in, `CLAUDE_CODE_OAUTH_TOKEN`, or `ANTHROPIC_API_KEY`. Claude Code also runs the Sonnet judge, including for a Codex-only comparison.

The runner writes `plan.json` before any session starts. It freezes the revisions, runs, trials, rubric and check hashes, exclusion rule, and promote rule. Read `summary.json` next. Its `cells` count every assigned run per cell, `BLOCKED` included, and `pass_k` is the share of cells where every trial passed. An exit of 0 means all required checks passed, 1 means observed behavior failed a check, and 2 means a prerequisite or execution surface was unavailable. Read the individual session evidence and, when present, the blind packet, judge response, and label map. Review every candidate answer against the frozen criteria before using the verdict to recommend a change or report a PR result.
