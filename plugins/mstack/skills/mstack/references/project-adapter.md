# Project adapter

A project adapter names a project's skills, commands, and procedures. Use [setup-project](../../setup-project/SKILL.md) to inspect, create, or migrate one.

## Lookup

Resolve the adapter before choosing a playbook. Run [project-adapter.sh](../scripts/project-adapter.sh) from the installed plugin, passing the current runtime (`codex` or `claude`) and the invoking checkout. For worktree decisions, follow [Before choosing a worktree procedure](harness.md#before-choosing-a-worktree-procedure) to read the tracked adapter at the intended base.

```sh
sh "<installed mstack skill directory>/scripts/project-adapter.sh" codex "$PWD"
```

The resolver returns tab-separated keys and values. Read `error` first. If any error is present, report it and stop. Otherwise, use the path named by `active` (`repository`, `legacy`, or `shared`), then read the `overrides` and `approval` paths if present. Use only the selected sources to determine effective slots and approval stages, and leave the other runtime’s config files unread. Pass the resolved paths or the absence of an adapter in every delegate brief. In Claude Code, use a complete selection already provided by the [session-start hook](claude-code.md#session-start-context) for the current checkout.

1. Use `<repository root>/.agents/mstack/project.md` first.
2. Next, use an existing `<runtime config dir>/mstack/projects/<owner>/<repo>/project.md`. It stays in effect until the operator migrates it. This keeps its restrictions and approvals in force.
3. Otherwise, use `$HOME/.agents/mstack/projects/<host>/<owner>/<repo>/project.md`. The `project` key identifies this directory using the checkout's `origin`, so worktrees and equivalent SSH and HTTPS origins share it. A non-default port leaves only legacy lookup available for that origin. Without a supported origin or an existing legacy file, use the repository adapter.

Only with `shared` active, look for these optional files in `<runtime config dir>/mstack/projects/<host>/<owner>/<repo>/`. The [model profiles reference](model-profiles.md) defines each runtime's config directory.

- `overrides.md` replaces each named operational slot in full. Slot-local references resolve beside the file that supplied the slot. Paths explicitly relative to the checkout resolve from its root.
- `approval.md` starts with `## Approval stages` and contains no other top-level slots. Shared `project.md` and `overrides.md` cannot contain that heading. A missing `approval.md` keeps the core approval stages, subject to user and repository instructions.

An active repository or legacy adapter supplies every slot on its own. If no adapter is active and the resolver emits `peer`, report that the other runtime has a legacy candidate and the current session uses core defaults. Leave the candidate unread. The legacy path identifies only the owner and repository name. Confirm the origin before migrating it.

## Precedence

Operator and repository instructions come first, then the effective project adapter, then bundled playbooks and rules. Who may take an external action comes from those instructions and the effective Approval stages slot. The other slots describe procedure. They may add conditions, checks, and prohibitions, but a statement in them about who merges or which actions proceed without asking does not place an action in a stage. When such a statement differs from a delegation in the repository's instructions, follow the instructions and report the difference. To keep an action stricter than the instructions allow, put it in Approval stages. Only the effective Approval stages slot can loosen an [external action stage](external-actions.md), within the limits in [Changing a stage](external-actions.md#changing-a-stage). Ignore a loosening anywhere else. Keep the stricter external-write limits from both operational files when an override replaces a procedure.

## Slots

Each slot is a `##` heading with one of the names below and free-form markdown under it. Every slot is optional. Ignore any other heading.

- **Approval stages.** Places classes or individual actions from the [external action stages](external-actions.md) into stages. Record a delegation for a repository whose instructions the operator controls in those instructions, where it is versioned and reviewed and every tool reads it. Use this slot where the operator cannot change the repository's instructions, or to keep an action stricter than they allow. Default: the stages in that file.
- **Spec decision.** Whether and how this project writes a spec before implementation, naming the project's spec skill. It runs before implementation in Feature and Bug fix. Default: no separate spec beyond the playbook's design steps.
- **Verification surface.** What drives the real CLI or UI, the project's verification skill, and how to run the real user path here. Follow [verification skill lookup](verification-skills.md#lookup) to read the slot's app and formal workflows alongside its instructions. Use the [verification report](verification-report.md) with existing and newly generated project skills. It informs the shipping-verification trigger in the engineering rules, reproduction and verification steps in every playbook, and the user path in [independent PR verification](pr-verification.md). Default: the runtime adapter's mapping and the repository's instructions.
- **Verification report.** A project-owned skill or command that takes the sanitized manifest and its selected evidence files. Name how to invoke it, whether its output replaces or accompanies local HTML, and any project-approved delivery channel and audience. Default format is local HTML with optional ZIP export. For a requested hosted link, the [verification report workflow](verification-report.md#deliver-the-report) applies project rules first and selects a runtime default when the project leaves the channel open.
- **Pre-PR review.** A review to run before opening a PR, such as the runtime's built-in code-review skill. It runs where Opening a PR runs `deslop`, before commit, and replaces `deslop` and the `no-comments` pass. Default: the runtime adapter's `deslop` row.
- **Opening a PR.** The project's shipping or PR skill and its PR conventions. It replaces the title, body, and PR tool choices in Opening a PR where it names something. Default: the bundled Opening a PR playbook.
- **Review bot.** The author login of the review automation that comments on this project's PRs, and the path of this project's pattern file for dismissable findings, resolved beside the file supplying this slot. Babysit and the bot-review trigger in the [engineering rules](engineering-rules.md) triage that login's comments like Bugbot's, per the [Bugbot triage](bugbot-triage.md) rubric, with the pattern file as dismissal precedent. When a babysit run ends, review its triage decisions once. Add any dismissal pattern worth keeping to the pattern file in the rubric's Learned pattern format, never to the bundled rubric, and report the candidate when the slot names no file. Default: the bundled Bugbot wording.
- **Shipping and merge.** Pre-merge conditions, merge method, and post-merge checks. Who may merge comes from the instructions and the Approval stages slot, so point to them instead of restating it. Before Babysit reports a PR merge-ready, confirm the pre-merge conditions and say who merges under those sources. It also informs Shipping and merge readiness in [independent PR verification](pr-verification.md). Letting the agent merge needs a delegation in the operator's or repository's instructions or in the Approval stages slot. Default: the agent reports merge readiness and stops, merging only on the operator's explicit request for that PR.
- **Plan unit.** Whether a multi-phase plan's unit is a PR or a commit inside one PR. It informs the Multi-phase plan's PR list and its verification per unit. Default: one PR per unit.
- **Worker prohibitions.** Actions and paths delegates must not touch in this project. Copy them into every delegate brief. Default: only the brief's scope and the repository's instructions.
- **Checkpoint location.** Where long-session checkpoints and handoffs are written in this project. It applies to [working in long sessions](long-sessions.md), Pause safely, and Session pickup. Default: the locations those workflows name.
- **Verification baseline.** Whether [independent PR verification](pr-verification.md) runs the baseline every time or head-only, where the baseline runs only on a head failure or to show a bug fix's reproduction. Default: run both the baseline and the head.
- **Harness.** `orca`, `rex`, or `native`. Which [harness](harness.md) implementation orchestration uses here. It takes precedence over the runtime adapter's detection. If the named harness is unavailable in this session, say so and use the detection. An implementation the bundle does not ship yet counts as unavailable. Default: the runtime adapter's detection.
- **Worktree setup.** Commands to run in a new worktree before work starts there, such as `mise trust` or a dependency install. The harness's Isolate runs them. When the harness cannot, the first agent in the worktree runs them before anything else. Default: none beyond the harness's own setup.
- **Task tracker.** `github`, `jira` with the site, project key, and the status names or transitions to use, or `none`. Selects the [tracker](tracker.md) implementation. Default: `none`.
