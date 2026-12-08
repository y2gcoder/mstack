# Project adapter

A project adapter is one markdown file per project, written by the operator. Its slots name the project's own skills, commands, and procedures. Read and follow what a slot names at the step it covers. To create, inspect, or validate an adapter, run the [setup-project](../../setup-project/SKILL.md) skill.

## Lookup

Resolve the adapter once, before choosing a playbook. Pass its path, or the fact that there is none, in every delegate brief.

1. Open `<repository root>/.agents/mstack/project.md`. `git rev-parse --show-toplevel` gives the root.
2. If it is absent, open `<runtime config dir>/mstack/projects/<owner>/<repo>/project.md`. Resolve the runtime config dir as in [model profiles](model-profiles.md): `${CODEX_HOME:-$HOME/.codex}` in Codex, `${CLAUDE_CONFIG_DIR:-$HOME/.claude}` in Claude Code.
3. Take `<owner>/<repo>` from `git remote get-url origin`, never from the directory name, because worktree directories have arbitrary names. Use the path after the host, without a leading `/` or a trailing `.git`. Both `https://github.com/acme/widgets.git` and `git@github.com:acme/widgets.git` give `acme/widgets`. With no `origin` remote, there is no user-path adapter.

When both files exist, the repository file wins and the user-path file is ignored. A missing adapter is normal. Use the core defaults and the bundled playbooks. If an adapter file exists but cannot be read, report it and stop, because its slots may restrict what the defaults allow.

## Precedence

Operator and repository instructions come first, then the project adapter, then the bundled playbooks and rules. The adapter may tighten anything. It loosens an [external action stage](external-actions.md) only in its Approval stages slot, and only within the limits in [Changing a stage](external-actions.md#changing-a-stage). Ignore a loosening anywhere else in the adapter.

## Slots

Each slot is a `##` heading with one of the names below and free-form markdown under it. Every slot is optional. Ignore any other heading.

- **Approval stages.** Places classes or individual actions from the [external action stages](external-actions.md) into stages. Default: the stages in that file.
- **Spec decision.** Whether and how this project writes a spec before implementation, naming the project's spec skill. It runs before implementation in Feature and Bug fix. Default: no separate spec beyond the playbook's design steps.
- **Verification surface.** What drives the real CLI or UI, the project's verification skill, and how to run the real user path here. Follow [verification skill lookup](verification-skills.md#lookup) to read the slot's app and formal workflows alongside its instructions. Use the [verification report](verification-report.md) with existing and newly generated project skills. It informs the shipping-verification trigger in the engineering rules, reproduction and verification steps in every playbook, and the user path in [independent PR verification](pr-verification.md). Default: the runtime adapter's mapping and the repository's instructions.
- **Verification report.** A project-owned skill or command that takes the sanitized manifest and its selected evidence files. Name how to invoke it, whether its output replaces or accompanies local HTML, and any project-approved delivery channel and audience. Default format is local HTML with optional ZIP export. For a requested hosted link, the [verification report workflow](verification-report.md#deliver-the-report) applies project rules first and selects a runtime default when the project leaves the channel open.
- **Pre-PR review.** A review to run before opening a PR, such as the runtime's built-in code-review skill. It runs where Opening a PR runs `deslop`, before commit, and replaces `deslop` and the `no-comments` pass. Default: the runtime adapter's `deslop` row.
- **Opening a PR.** The project's shipping or PR skill and its PR conventions. It replaces the title, body, and PR tool choices in Opening a PR where it names something. Default: the bundled Opening a PR playbook.
- **Review bot.** The author login of the review automation that comments on this project's PRs, and the path of this project's pattern file for dismissable findings, kept beside the adapter and resolved relative to it. Babysit and the bot-review trigger in the [engineering rules](engineering-rules.md) triage that login's comments like Bugbot's, per the [Bugbot triage](bugbot-triage.md) rubric, with the pattern file as dismissal precedent. When a babysit run ends, review its triage decisions once. Add any dismissal pattern worth keeping to the pattern file in the rubric's Learned pattern format, never to the bundled rubric, and report the candidate when the slot names no file. Default: the bundled Bugbot wording.
- **Shipping and merge.** Who merges, pre-merge conditions, and post-merge checks. Before Babysit reports a PR merge-ready, confirm the pre-merge conditions and say who merges. It also informs Shipping and merge readiness in [independent PR verification](pr-verification.md). Letting the agent merge still needs the Approval stages slot. Default: the agent reports merge readiness and stops, merging only on the operator's explicit request for that PR.
- **Plan unit.** Whether a multi-phase plan's unit is a PR or a commit inside one PR. It informs the Multi-phase plan's PR list and its verification per unit. Default: one PR per unit.
- **Worker prohibitions.** Actions and paths delegates must not touch in this project. Copy them into every delegate brief. Default: only the brief's scope and the repository's instructions.
- **Checkpoint location.** Where long-session checkpoints and handoffs are written in this project. It applies to [working in long sessions](long-sessions.md), Pause safely, and Session pickup. Default: the locations those workflows name.
- **Verification baseline.** Whether [independent PR verification](pr-verification.md) runs the baseline every time or head-only, where the baseline runs only on a head failure or to show a bug fix's reproduction. Default: run both the baseline and the head.
- **Harness.** `orca`, `rex`, or `native`. Which [harness](harness.md) implementation orchestration uses here. It takes precedence over the runtime adapter's detection. If the named harness is unavailable in this session, say so and use the detection. An implementation the bundle does not ship yet counts as unavailable. Default: the runtime adapter's detection.
- **Worktree setup.** Commands to run in a new worktree before work starts there, such as `mise trust` or a dependency install. The harness's Isolate runs them. When the harness cannot, the first agent in the worktree runs them before anything else. Default: none beyond the harness's own setup.
- **Task tracker.** `github`, `jira` with the site, project key, and the status names or transitions to use, or `none`. Selects the [tracker](tracker.md) implementation. Default: `none`.
