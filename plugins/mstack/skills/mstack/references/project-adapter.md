# Project adapter

A project adapter is one markdown file per project, written by the operator. Its slots name the project's own skills, commands, and procedures. Read and follow what a slot names at the step it covers. Company procedures live only in the adapter, never in the mstack repository.

## Lookup

Resolve the adapter once, before choosing a playbook. Pass its path, or the fact that there is none, in every delegate brief.

1. Open `<repository root>/.agents/mstack/project.md`. `git rev-parse --show-toplevel` gives the root.
2. If it is absent, open `<runtime config dir>/mstack/projects/<owner>/<repo>/project.md`. Resolve the runtime config dir as in [model profiles](model-profiles.md): `${CODEX_HOME:-$HOME/.codex}` in Codex, `${CLAUDE_CONFIG_DIR:-$HOME/.claude}` in Claude Code.
3. Take `<owner>/<repo>` from `git remote get-url origin`, never from the directory name, because worktree directories have arbitrary names. Use the path after the host, without a leading `/` or a trailing `.git`. Both `https://github.com/acme/widgets.git` and `git@github.com:acme/widgets.git` give `acme/widgets`. With no `origin` remote, there is no user-path adapter.

When both files exist, the repository file wins and the user-path file is ignored. A missing adapter is normal. Use the core defaults and the bundled playbooks. If an adapter file exists but cannot be read, report it and stop, because its slots may restrict what the defaults allow.

## Precedence

Operator and repository instructions come first, then the project adapter, then bundled pstack. The adapter may tighten anything. It loosens an [external action stage](external-actions.md) only in its Approval stages slot, and only within the limits in [Changing a stage](external-actions.md#changing-a-stage). Ignore a loosening anywhere else in the adapter.

## Slots

Each slot is a `##` heading with one of the names below and free-form markdown under it. Every slot is optional. Ignore any other heading.

- **Automatic selection.** `explicit only` means mstack's entry skill, `moonpa-mode`, applies in this project only when the user invokes it explicitly. Default: automatic selection is allowed.
- **Approval stages.** Places classes or individual actions from the [external action stages](external-actions.md) into stages. Default: the stages in that file.
- **Spec decision.** Whether and how this project writes a spec before implementation, naming the project's spec skill. It runs before implementation in Feature and Bug fix. Default: no separate spec beyond the playbook's design steps.
- **Verification surface.** What stands in for `control-cli` and `control-ui`, the project's verification skill, and how to run the real user path here. It informs the control-skill trigger in `poteto-mode`, reproduction and verification steps in every playbook, and the user path in [independent PR verification](pr-verification.md). Default: the runtime adapter's mapping and the repository's instructions.
- **Pre-PR review.** A review to run before opening a PR, such as the runtime's built-in code-review skill. It runs after Opening a PR's Prepare step and before Publish. Default: Prepare's own diff review.
- **Opening a PR.** The project's shipping or PR skill and its PR conventions. It replaces the Title and body and Publish choices in Opening a PR where it names something. Default: the bundled Opening a PR playbook.
- **Review bot.** The author login of the review automation that comments on this project's PRs, and the path of this project's pattern file for dismissable findings, kept beside the adapter and resolved relative to it. It informs the Bugbot triage in `poteto-mode` and Babysit. Default: the bundled Bugbot wording.
- **Shipping and merge.** Who merges, pre-merge conditions, and post-merge checks. It informs Shipping, Babysit's merge-ready report, and merge readiness in [independent PR verification](pr-verification.md). Letting the agent merge still needs the Approval stages slot. Default: the agent reports merge readiness and stops, merging only on the operator's explicit request for that PR.
- **Plan unit.** Whether a multi-phase plan's unit is a PR or a commit inside one PR. It informs the Multi-phase plan's PR list and its verification per unit. Default: one PR per unit.
- **Worker prohibitions.** Actions and paths delegates must not touch in this project. Copy them into every delegate brief. Default: only the brief's scope and the repository's instructions.
- **Checkpoint location.** Where long-session checkpoints and handoffs are written in this project. It applies to [working in long sessions](long-sessions.md), Pause safely, and Session pickup. Default: the locations those workflows name.
- **Verification baseline.** Whether [independent PR verification](pr-verification.md) runs the baseline every time or head-only, where the baseline runs only on a head failure or to show a bug fix's reproduction. Default: run both the baseline and the head.

## Example

```markdown
# Adapter for example-org/example-service

## Approval stages

- Pushing my own work branch: Proceed.
- Commenting on the ticket linked to the task: Proceed.

## Verification surface

Follow `.agents/skills/verify-service/SKILL.md`. It starts the local stack and drives the affected endpoint.

## Review bot

Author login: `example-review-bot`. Dismissable patterns: `review-bot-patterns.md` beside this file.

## Shipping and merge

The operator merges. Before reporting readiness, confirm the `example-ci / required` check passed on the head.
```
