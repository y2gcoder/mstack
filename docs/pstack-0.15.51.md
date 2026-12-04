# pstack 0.15.51 변경 검토 기록

[mstack #45](https://github.com/y2gcoder/mstack/issues/45)에서 [pstack 0.15.36](https://github.com/cursor/plugins/tree/bb68f2365eceafa0cb2d253112f675acf5f144cc/pstack)(`bb68f23`)과 [pstack 0.15.51](https://github.com/cursor/plugins/tree/8bfaf67c1ba86cbbbb066b8ab7e886e6594d093b/pstack)(`8bfaf67`) 사이의 원본 변경을 파일 단위로 검토했다. 번들은 `main`의 `f3fd8b8` 상태와 비교했다. 원본은 이 범위에서 커밋 10개로 파일 206개를 바꿨다. 그중 번들이 아직 따라가지 않은 85개를 흡수, 건너뜀, 보류로 나눴다.

번들의 기준은 계속 0.15.36이다. 기준은 번들과 원본이 공유하는 마지막 버전이고, 일부를 흡수해도 공유하는 버전은 바뀌지 않는다. 그래서 [`scripts/upstream-base.json`](../scripts/upstream-base.json)과 번들의 `.cursor-plugin/plugin.json`, `plugin.json`은 0.15.36으로 둔다.

## 비교 재현

```sh
mise run upstream:diff -- --from bb68f23 --to 8bfaf67
mise run upstream:diff -- --from bb68f23 --to 8bfaf67 --path skills/poteto-help   # 한 영역만
```

결과는 캐시 아래 `reports/<from>..<to>/`에 쓰인다. 원본의 실제 변경은 캐시한 원본 저장소에서 `git diff bb68f23 8bfaf67 -- pstack/<경로>`로 본다.

| 분류 | 흡수 전 | 흡수 후 |
| --- | --- | --- |
| `same-as-from` | 48 | 46 |
| `diverged-annotation` | 7 | 6 |
| `diverged` | 25 | 26 |
| `added-missing` | 2 | 1 |
| `deleted-present` | 3 | 3 |
| `same-as-to` | 100 | 103 |
| `deleted-absent` | 21 | 21 |

`poteto-help/SKILL.md`는 일부만 가져와 `diverged-annotation`에서 `diverged`로 옮겼다. `why/SKILL.md`는 description만 가져와 `diverged`에 남는다.

## 흡수한 변경

| 파일 | 출처 | 사용자가 보는 차이 |
| --- | --- | --- |
| `skills/no-prose/SKILL.md`(새 파일), `poteto-help`의 no-prose 행과 예시, 두 런타임 어댑터의 행 | [pstack #1422](https://github.com/cursor/plugins/pull/1422) | `moonpa-mode`에 no-prose를 이름으로 부르면 저장소의 에이전트용 문서를 감사한다. 코드·타입·린트로 강제할 수 있는 규칙은 검사로 옮기고 문장을 지운다. 남은 문장은 블라인드 제거 실험을 통과한 것만 남긴다. 직접 부를 때만 실행된다. 어댑터는 `.cursor/` 목록을 각 런타임의 지침 파일로 넓히고, 원본 Eval 링크와 다른 회사 모델 판정자는 [mstack Eval](../plugins/mstack/skills/mstack/references/eval.md)을 따르게 한다. |
| `poteto-help/SKILL.md`의 Statechart 행과 Why 문장, `poteto-help/references/recipes.md`의 `/reframe` 예시 | [pstack #1366](https://github.com/cursor/plugins/pull/1366), [#1236](https://github.com/cursor/plugins/pull/1236), [#1422](https://github.com/cursor/plugins/pull/1422) | `mstack:help`가 다른 워크플로를 찾을 때 읽는 번들 도움말이 Statechart의 Lean 4 경로와 Reframe 예시를 안내한다. 한 파일이 된 Why를 하위 에이전트를 띄우는 스킬로 소개하지 않는다. |
| `why/SKILL.md`의 description | [pstack #1236](https://github.com/cursor/plugins/pull/1236) | #29에서 본문을 바꾼 Why가 description에서 MCP를 찾아 증거 범주마다 병렬로 조회한다고 약속하지 않는다. |
| `benchmark-checklist/SKILL.md` | [pstack #1249](https://github.com/cursor/plugins/pull/1249) | 성능 수치 보고가 #32에서 사라진 Opening a PR의 "대표 수치 하나" 규칙을 가리키지 않는다. |

`poteto-help`에서 Orchestrate 설명, 건너뛴 단계의 `skip:` 표시, Architect의 "with checkpoint" 문장을 지운 원본 변경은 가져오지 않았다. 번들에 그 기능이 남아 있다.

## 건너뛴 변경

| 묶음 | 파일 | 이유 |
| --- | --- | --- |
| ADR-0002에서 이미 정함 | `playbooks/babysit.md`, `playbooks/orchestrate.md`(원본 삭제), `poteto-mode/worker.md`(원본 추가), `playbooks/shipping.md`, `playbooks/autopilot-full.md` | 여섯 항목 Babysit, Orchestrate 삭제, 원본 worker.md, Shipping과 Autopilot의 검증 절차를 따르지 않기로 했다. Shipping의 변경은 짧은 Babysit이 더는 설명하지 않는 감시 스크립트 호출을 다시 쓴 것이고, Autopilot-full이 더한 문장은 짧은 Babysit의 "리베이스를 보고한다"에 맞춰 소유자가 직접 리베이스하고 강제 푸시하게 한다. |
| mstack이 이미 흡수함 | `architect`, `arena`(#30), `reflect`(#27), `recall`, `blast-radius`(#29), `playbooks/multi-phase-plan.md`(#35), `playbooks/opening-a-pr.md`(#32) | 원본 변경은 mstack 형태로 반영되어 있다. 남은 차이는 Cursor 모델 이름, `~/.cursor/` 경로, mstack의 문장이다. |
| Cursor 모델 라우팅 | `setup-pstack/SKILL.md`, `agents/poteto-agent.md`, `swarm/SKILL.md`, `show-me-your-work/SKILL.md`, `docs/harness/claude-code.md` | Opus 우선 기본값, Fable 예외, `-fast` 이름, `# defaults: 3`, 역할 정리는 mstack의 [모델 프로필](../plugins/mstack/skills/mstack/references/model-profiles.md)과 `setup-mstack`이 대신한다. `poteto-agent.md`의 `model:` 줄은 Claude Code가 그대로 읽는 에이전트 파일에 Cursor 모델 이름을 넣는다. `show-me-your-work`의 "다른 회사 모델" 검토는 한 회사의 모델만 쓰는 런타임에서 할 수 없다. 어댑터 문서는 번들 플레이북에 남은 `grok-*` 기본값의 대응 행을 지운다. |
| 속도 문구만 바뀜 | `playbooks/autonomous-run.md`, `runtime-forensics.md`, `trace-forensics.md`, `worktree-cleanup.md`, `session-pickup.md`, `automate-me/SKILL.md`, `figure-it-out/SKILL.md` | "and fast or standard speed"를 지운 변경이다. 모델 프로필이 이미 번들의 속도 지시보다 우선하므로 mstack의 동작은 같다. |
| 번들이 유지하는 절을 가리킴 | `playbooks/autopilot-stack.md` | 원본은 짧아진 Opening a PR에 맞춰 "Size and stacks" 참조를 지웠다. mstack의 Opening a PR에는 그 절이 있다. |
| Cursor 전용 기능 | `automations/benny/` 아래 4개 | Benny는 Cursor Automations에서만 돈다. 두 어댑터가 사용할 수 없다고 적는다. 변경은 `how` 언급을 지운 것뿐이다. |
| 버전 표기 | `plugin.json`, `.cursor-plugin/plugin.json` | 번들의 기준은 0.15.36으로 둔다. |
| 원본 사용자 문서 | `README.md`, `docs/guide/` 아래 9개 | Cursor 사용자를 위한 안내서이고 mstack의 작업 흐름은 읽지 않는다. mstack의 안내는 저장소 README와 `mstack:help`가 맡는다. |

## 보류

| 묶음 | 파일 | 필요한 것 |
| --- | --- | --- |
| `poteto-mode` 개정 | `poteto-mode/SKILL.md` | 아래 "poteto-mode 개정 검토"를 보고 운영자가 정한다. |
| How로 보내지 않기 | `how/SKILL.md`, `how/references/` 아래 2개(원본 삭제), Investigation·Bug fix·Feature·Hillclimb·Perf issue·Refactoring 플레이북, `agents/comment-sicko.md`, `no-comments/SKILL.md` | 원본은 플레이북이 `how`를 부르지 않고 직접 코드를 추적하게 했고, `/how`는 하위 에이전트 하나를 띄우는 짧은 스킬로 줄였다. mstack은 0.4.0에서 How를 유지하고 `how-explainer` 기본과 `how-explorer` 확장을 두기로 했다. 바꾸려면 그 결정을 다시 하고, 플레이북 6개와 두 리뷰 파일을 함께 바꾸고, 모델 프로필의 `how-*` 역할과 Bug fix 행을 고쳐야 한다. |
| 짧아진 원칙과 문장 스킬 | `principle-*` 14개, `unslop/SKILL.md`, `technical-writing/SKILL.md` | 16개 파일이 6,487단어에서 3,398단어로 줄었다. 원본 PR은 평가 결과 없이 "더는 동작을 바꾸지 않는 규칙"을 지웠다고 하고, 인터페이스 깊이에 관한 문장이 빠진다고 스스로 적었다. 빠지는 규칙의 예는 재시작 뒤 실패에서 저장된 상태를 먼저 의심하기, 단계 이름으로 나눈 모듈 경고, 스크립트가 할 일을 위임자에게 나눠 주지 않기다. 원칙을 많이 쓰는 작업 두세 개로 mstack Eval이나 no-prose의 제거 실험을 돌려 동작이 같다는 근거가 필요하다. |
| Eval 실험 설계 | `playbooks/eval.md` | 사전 등록, 대조군과 음성 대조 과제, 하나씩 빼는 제거 실험, 결정적 검사 우선, 순서를 바꾼 쌍 비교, 반복 시행 `k >= 2`, 배정 기준 집계가 좋다. mstack은 번들 파일이 아니라 [mstack Eval](../plugins/mstack/skills/mstack/references/eval.md)을 실행하므로 그 파일에 옮겨 써야 한다. "다른 회사 판정자"와 Cursor 모델 이름을 런타임에 맞게 정해야 한다. |
| Statechart | `statechart/SKILL.md`, `scripts/` 아래 `janitor.ts`, `kill.ts`, `lean/run.ts`, `run.ts`, `statechart.ts`, 테스트 4개 | 다른 작업이 Windows 실행 경로를 바꾸는 중이다. 그 작업이 들어간 뒤 `--path skills/statechart`로 다시 비교한다. |

## poteto-mode 개정 검토

원본 0.15.51의 `poteto-mode`는 1,719단어다. 번들은 0.15.36의 3,397단어에 mstack 문장을 더해 3,524단어다. `moonpa-mode`가 모든 작업에서 이 파일을 읽으므로, 개정을 가져오면 세션마다 약 1,800단어를 덜 읽는다. 이것이 실제 이득이다.

동작이 바뀌는 부분은 다음과 같다.

- 위임 첫 줄에 `worker.md` 읽기를 넣는다. mstack은 [워커 킥오프](../plugins/mstack/skills/mstack/references/model-profiles.md#worker-kickoff)에서 자체 `worker.md`로 같은 일을 한다. 가져올 것이 없다.
- `how` 트리거를 지운다. 위 How 보류에 묶인다.
- Orchestrate를 지우고 프로그램 규모 작업을 `figure-it-out`으로 보낸다. ADR-0002에서 유지하기로 했다.
- Playbooks 절이 플레이북 이름 목록으로 줄어든다. `moonpa-mode`는 이 절로 요청을 플레이북에 맞추는데, "check on PR X" 같은 Babysit 예시, Session pickup과 Autopilot-stack의 구분 문구, `skip: <reason>` 규칙이 사라진다.
- Comments 절이 사라진다. 번들 Feature 플레이북이 이 절을 가리킨다.
- Non-negotiables에서 다음이 빠진다. 증거가 요청한 변경을 배제하면 보여주고 멈추기, 질문 분류의 조사 예외와 완전 자율 위임 처리, 짧은 답 토큰을 요구하지 않기, 처리량 점검, 고장 난 스킬을 별도 PR로 고치기, "PR을 열었다고 Babysit을 시작하지 않는다", Shipping의 "green은 안전이 아니다", 봇 리뷰의 `bugbot-triage.md` 참조.
- Subagents는 Cursor 모델 라우팅으로 바뀌어 모델 프로필이 대신한다. 다만 "poteto-agent로 플레이북 자체를 돌리지 않는다", "역할은 에이전트보다 오래 간다", "끊고 이어 붙인 재개는 지시를 잃는다"가 빠지고, 두 번째 의견은 "다른 회사 모델"이 되어 한 회사 런타임에서 할 수 없다.
- Writing the reply는 일곱 항목이 네 문장이 된다. "간결함은 내용을 빼는 핑계가 아니다", 링크를 지어내지 않기, PR 링크 형식이 빠진다.

mstack 문장 6개는 원본 구조에도 붙일 자리가 있다. Pre-PR review 2개는 `/deslop`과 `no-comments`를 합친 줄에, Verification surface는 control 줄에, Review bot은 봇 리뷰 줄에, 외부 작업 단계와 모델 프로필은 Autonomy와 Subagents에 붙는다. 그러나 봇 리뷰 줄이 `bugbot-triage.md` 참조를 잃어 Review bot 문장이 기대는 분류 절차와의 연결이 약해진다.

권장은 통째로 가져오지 않는 것이다. 얻는 것은 컨텍스트 절감이고, 잃는 것은 라우팅 단서와 안전 문장이다. 다시 볼 때는 How와 짧은 원칙 보류를 먼저 정하고, mstack Eval로 대표 요청 여섯 개(조사, 버그 수정, PR 상태 확인, 스택 착륙, 장시간 작업, 이름으로 부른 스킬)를 두 런타임에서 현재본과 "원본 개정본 + mstack 문장 + Orchestrate 문장"으로 돌린다. 고른 플레이북과 승인 단계가 같을 때만 가져온다.
