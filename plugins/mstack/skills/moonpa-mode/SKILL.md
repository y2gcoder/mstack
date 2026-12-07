---
name: moonpa-mode
description: "Default engineering workflow for a code repository. Use for code investigation, bug fixes, feature design, refactoring, performance, code review, CI, and project static analysis recommendations. 저장소의 코드 조사·버그 수정·기능 설계·리팩터링·성능 개선·코드 리뷰·CI·정적 분석 추천을 요청할 때 사용한다."
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# moonpa-mode

mstack bundles Lauren Tan’s full [pstack 0.15.51](https://github.com/cursor/plugins/tree/8bfaf67c1ba86cbbbb066b8ab7e886e6594d093b/pstack). The `../mstack/upstream/pstack/` directory contains the source at that commit with mstack's added lines and a few recorded differences, and its [MIT license](../mstack/upstream/pstack/LICENSE).

Resolve paths relative to this `SKILL.md`. In Claude Code, resolve them from the skill’s base directory and open the bundled files with the `Read` tool. Use `../mstack/upstream/pstack/` as `<pstack>`. On both automatic and explicit invocation, complete these reads before working on the project:

1. Read the adapter for the current runtime, [Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md), the [external action stages](../mstack/references/external-actions.md), and the bundled [`poteto-mode`](../mstack/upstream/pstack/skills/poteto-mode/SKILL.md).
2. Resolve and read the [project adapter](../mstack/references/project-adapter.md). When its Task tracker slot names a tracker, also read the [tracker interface](../mstack/references/tracker.md) and that implementation.
3. For a request to recommend static analysis tools or rules for this project, follow [Recommend project static analysis](../mstack/references/project-static-analysis.md) and stop after the recommendation.
4. For Eval, read and follow the [mstack Eval playbook](../mstack/references/eval.md). When the user names another bundled pstack skill to run, read `<pstack>/skills/<name>/SKILL.md` and follow it within the requested scope before matching a playbook, including for a read-only request. Examples are the [shared Reflect workflow](../mstack/upstream/pstack/skills/reflect/SKILL.md), [`automate-me`](../mstack/upstream/pstack/skills/automate-me/SKILL.md), [`why`](../mstack/upstream/pstack/skills/why/SKILL.md), and [`correct`](../mstack/upstream/pstack/skills/correct/SKILL.md).
5. For any other request, use the **Playbooks** section in `poteto-mode` to match it to a workflow. Read the full file at `<pstack>/skills/poteto-mode/playbooks/<playbook>.md`, for example [`investigation.md`](../mstack/upstream/pstack/skills/poteto-mode/playbooks/investigation.md) for a code walkthrough. That section lists playbooks by name only, so when more than one name could fit, read the opening lines of each candidate file, which say what the playbook owns and what it is distinct from, and choose from those.

Apply the selected workflow through the project adapter's slots and read the original skills and references it calls for. Before delegating, read [model profiles](../mstack/references/model-profiles.md) and resolve the role for the actual workflow stage, including routed skills and panels. Keep the upstream assignments and verification, native tool restrictions, and repository instructions in force.

For multi-phase work or a phase with broad searches, long output, or repeated screenshots, apply [working in long sessions](../mstack/references/long-sessions.md) before gathering evidence.

## External writes

These limits hold on every task, including a small one you finish before the reads above. The [external action stages](../mstack/references/external-actions.md) give the full rule. Resolve the [project adapter](../mstack/references/project-adapter.md) before any external write, even if you skipped it earlier.

- Update the task ticket and send team chat messages without separate approval unless the operator, repository, or project adapter requires it.
- Push, open or change a PR, create a ticket, comment on a PR, reply to a review, or request a review only after the operator approves that action, or when the operator's instructions, the repository's instructions, or the project adapter's Approval stages slot already allow it. An explicit request to open a PR also approves the ordinary push of your work branch to the PR’s head repository when needed, subject to stricter project instructions.
- Merge, force-push anything but your own work branch with `--force-with-lease`, push a shared branch, deploy, release, or delete remote data only when the operator explicitly asks for that operation, or when one of those sources names that operation as allowed.
- "Be fully autonomous" and "don't stop" keep you working. They do not grant either permission.
