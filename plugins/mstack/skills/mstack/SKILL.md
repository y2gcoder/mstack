---
name: mstack
description: "Use by default for engineering work in Moonpa's personal projects, including code investigation, bug fixes, feature design, refactoring, performance, reviews, CI, and multi-step work. Activate from the task itself, even when the user does not mention mstack. 개인 프로젝트에서 코드 조사·버그 수정·기능 설계·리팩터링 등 엔지니어링 작업에 자동 적용한다."
---

# mstack · Moonpa Stack

mstack starts from Lauren Tan’s full [pstack 0.15.36](https://github.com/cursor/plugins/tree/bb68f2365eceafa0cb2d253112f675acf5f144cc/pstack). The `upstream/pstack/` directory contains the source at that commit and its [MIT license](upstream/pstack/LICENSE).

1. Pick the adapter for the current runtime. mstack supports [Codex](references/codex.md) and [Claude Code](references/claude-code.md). Resolve `<pstack>` to this skill’s `upstream/pstack/` directory and use that copy for skills, playbooks, scripts, and documentation.
2. Read [`poteto-mode`](upstream/pstack/skills/poteto-mode/SKILL.md) and open the playbook that matches the task. This entry point activates the workflow, so the mode’s manual-only frontmatter does not apply to this entry point. When the user asks for an individual pstack skill, read `upstream/pstack/skills/<name>/SKILL.md` and follow it directly.
3. Apply the selected playbook and read the original skills and references it calls for. Keep native tool availability and the repository’s instructions in force, including authorization for external actions. In Orca, use the repository’s Orca workflow for worktrees.
