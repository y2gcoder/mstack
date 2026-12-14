---
name: moonpa-mode
description: "Default engineering workflow for a code repository. Use for code investigation, bug fixes, feature design, refactoring, performance, code review, CI, and project static analysis recommendations. 저장소의 코드 조사·버그 수정·기능 설계·리팩터링·성능 개선·코드 리뷰·CI·정적 분석 추천을 요청할 때 사용한다."
disable-model-invocation: true
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# moonpa-mode

mstack maintains its own engineering rules, playbooks, principles, and named workflows. Pieces of them come from Lauren Tan’s MIT-licensed pstack, and the plugin’s [NOTICE](../../NOTICE.md) keeps the origin and license.

Resolve paths relative to this `SKILL.md`. In Claude Code, resolve them from the skill’s base directory and open the files with the `Read` tool. Complete these reads before working on the project.

1. Read the adapter for the current runtime, [Codex](../mstack/references/codex.md) or [Claude Code](../mstack/references/claude-code.md), the [external action stages](../mstack/references/external-actions.md), and the [engineering rules](../mstack/references/engineering-rules.md).
2. Resolve and read the [project adapter](../mstack/references/project-adapter.md). When its Task tracker slot names a tracker, also read the [tracker interface](../mstack/references/tracker.md) and that implementation.
   For a request that creates a worktree, follow [Before choosing a worktree procedure](../mstack/references/harness.md#before-choosing-a-worktree-procedure) before selecting the tool. This also applies to requests for a single worktree or pane.
3. For a request to recommend static analysis tools or rules for this project, follow [Recommend project static analysis](../mstack/references/project-static-analysis.md) and stop after the recommendation.
4. For Eval, read and follow the [mstack Eval playbook](../mstack/references/eval.md). When the user names another workflow from the [workflow catalog](../mstack/references/workflows.md) to run, read its file and follow it within the requested scope before matching a playbook, including for a read-only request. Examples are the [shared Reflect workflow](../reflect/SKILL.md), [`automate-me`](../mstack/workflows/automate-me.md), [`why`](../mstack/workflows/why.md), and [`correct`](../mstack/workflows/correct.md).
5. For any other request, use the **Playbooks** section of the engineering rules to match it to a workflow. Read the full file at `../mstack/playbooks/<playbook>.md`, for example [`investigation.md`](../mstack/playbooks/investigation.md) for a code walkthrough. That section lists playbooks by name only, so when more than one name could fit, read the opening lines of each candidate file, which say what the playbook owns and what it is distinct from, and choose from those.

Apply the selected workflow through the project adapter's slots and read the principles, workflows, and references it calls for. Use [worker execution](../mstack/references/worker-execution.md) for each delegation, including routed skills and panels. Keep verification, native tool restrictions, and repository instructions in force.

For multi-phase work or a phase with broad searches, long output, or repeated screenshots, apply [working in long sessions](../mstack/references/long-sessions.md) before gathering evidence.

## External writes

These limits hold on every task, including a small one you finish before the reads above. The [external action stages](../mstack/references/external-actions.md) give the full rule. Resolve the [project adapter](../mstack/references/project-adapter.md) before any external write, even if you skipped it earlier.

Apply the operator's instructions, repository instructions, and effective Approval stages as described in the full rules. Approval to open a PR includes the ordinary push of your work branch when needed, subject to stricter instructions.
- **Proceed.** Edit files, make local commits, create worktrees, run tests, read the forge, tracker, or any MCP source, update the ticket linked to the task, and send team chat messages.
- **After approval.** Push your own work branch, including `--force-with-lease` after rebasing a branch only you write, open or edit your own PR, create tickets, comment on PRs, reply to reviews, and request reviews.
- **Only on explicit request.** Merge, use any other force-push, push a shared or protected branch, deploy, release or publish, delete remote branches or data, change shared-environment data, and send customer messages.
- "Be fully autonomous" and "don't stop" keep you working. They do not grant either permission.
