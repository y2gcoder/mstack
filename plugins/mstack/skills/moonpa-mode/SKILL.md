---
name: moonpa-mode
description: "Default engineering workflow for a code repository. Use for code investigation, bug fixes, feature design, refactoring, performance, code review, CI, and project static analysis recommendations. 저장소의 코드 조사·버그 수정·기능 설계·리팩터링·성능 개선·코드 리뷰·CI·정적 분석 추천을 요청할 때 사용한다."
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# moonpa-mode

If the user did not invoke this skill explicitly, resolve the [project adapter](../mstack/references/project-adapter.md) before anything else. It is `<repository root>/.agents/mstack/project.md`, or `<runtime config dir>/mstack/projects/<owner>/<repo>/project.md` when that is absent. If its Automatic selection slot says explicit only, say in one line that mstack is explicit-only in this project. Then handle the request without this skill, under the repository's own instructions. In Claude Code, an explicit invocation puts `<command-name>/mstack:moonpa-mode</command-name>` in the user turn, and an automatic one is a Skill tool call you made. In Codex, an explicit invocation has `$mstack:moonpa-mode` in the user text, and an automatic one is you opening this skill on your own.

mstack starts from Lauren Tan’s full [pstack 0.15.36](https://github.com/cursor/plugins/tree/bb68f2365eceafa0cb2d253112f675acf5f144cc/pstack). The `../mstack/upstream/pstack/` directory contains the source at that commit and its [MIT license](../mstack/upstream/pstack/LICENSE).

Resolve paths relative to this `SKILL.md`. In Claude Code, resolve them from the skill’s base directory and open the bundled files with the `Read` tool. Use `../mstack/upstream/pstack/` as `<pstack>`. On both automatic and explicit invocation, complete these reads before working on the project:

1. Read the adapter for the current runtime, [Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md), the [external action stages](../mstack/references/external-actions.md), and the bundled [`poteto-mode`](../mstack/upstream/pstack/skills/poteto-mode/SKILL.md).
2. Resolve and read the [project adapter](../mstack/references/project-adapter.md).
3. For a request to recommend static analysis tools or rules for this project, follow [Recommend project static analysis](../mstack/references/project-static-analysis.md) and stop after the recommendation.
4. For an explicit Reflect request, read and follow the [shared Reflect workflow](../mstack/upstream/pstack/skills/reflect/SKILL.md) directly. Otherwise use the **Playbooks** section in `poteto-mode` to match the request to a workflow. For Eval, read and follow the [mstack Eval playbook](../mstack/references/eval.md). For other playbooks, read the full file at `<pstack>/skills/poteto-mode/playbooks/<playbook>.md`, for example [`investigation.md`](../mstack/upstream/pstack/skills/poteto-mode/playbooks/investigation.md) for a code walkthrough. When the user requests another individual pstack skill, read `<pstack>/skills/<name>/SKILL.md` and follow it directly.

Apply the selected workflow through the project adapter's slots and read the original skills and references it calls for. Before delegating, read [model profiles](../mstack/references/model-profiles.md) and resolve the role for the actual workflow stage, including routed skills and panels. The profile and runtime adapter govern model selection. Keep the upstream assignments and verification, native tool restrictions, and repository instructions in force. In Orca, use the repository’s Orca workflow for worktrees.

For multi-phase work or a phase with broad searches, long output, or repeated screenshots, apply [working in long sessions](../mstack/references/long-sessions.md) before gathering evidence. Start the brief for an Orca worker that owns an mstack task with “First, load the `mstack:moonpa-mode` skill.”

## External writes

These limits hold on every task, including a small one you finish before the reads above. The [external action stages](../mstack/references/external-actions.md) give the full rule.

- Push, open or change a PR, update a ticket, send a message, or comment where others see it only after the operator approves that action, or when the operator's instructions, the repository's instructions, or the project adapter's Approval stages slot already allow it. Resolve the [project adapter](../mstack/references/project-adapter.md) before any external write, even if you skipped it earlier.
- Merge, force-push anything but your own work branch with `--force-with-lease`, push a shared branch, deploy, release, or delete remote data only when the operator explicitly asks for that operation.
- "Be fully autonomous" and "don't stop" keep you working. They do not grant either permission.
