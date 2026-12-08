# NOTICE

mstack의 워크플로 자료 가운데 `moonpa-mode`의 규칙과 플레이북, 원칙, 이름으로 요청하는 워크플로, 에이전트 프롬프트, 보조 스크립트, `statechart` 스킬과 그 스크립트·테스트는 Lauren Tan의 [pstack](https://github.com/cursor/plugins/tree/8bfaf67c1ba86cbbbb066b8ab7e886e6594d093b/pstack) 0.15.51(`cursor/plugins` 커밋 `8bfaf67c1ba86cbbbb066b8ab7e886e6594d093b`)에서 가져와 mstack이 직접 관리하는 것이다. 원본은 MIT 라이선스로 배포되었고, 아래에 전문과 저작권 고지를 그대로 둔다. 이후 mstack은 원본의 버전을 따라가지 않는다. 저장소의 ADR-0008(`docs/adr/0008-maintain-workflows-natively.md`)이 이유를 적는다.

가져온 파일의 위치는 다음과 같다.

| 영역 | 위치 |
| --- | --- |
| 작업 방식 규칙 | `skills/mstack/references/engineering-rules.md`, `skills/mstack/references/worker.md` |
| 플레이북 | `skills/mstack/playbooks/` |
| 원칙 | `skills/mstack/principles/` |
| 이름으로 요청하는 워크플로 | `skills/mstack/workflows/` |
| 보조 스크립트(`watch-pr`, `worktree-audit.sh`) | `skills/mstack/scripts/tools/` |
| 에이전트 프롬프트 | `agents/` |
| 공개 스킬 `how`, `in-your-own-words`, `interrogate`, `sharpen`, `reflect`, `reframe`, `create-verification-skill`, `create-formal-verification-skill` | `skills/<이름>/SKILL.md` |
| Statechart | `skills/statechart/` |

## pstack 라이선스

MIT License

Copyright (c) 2026 Lauren Tan

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
