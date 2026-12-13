# 작업에 맞는 플레이북 고르기

`moonpa-mode`를 호출하면 에이전트가 런타임 지침과 프로젝트 어댑터를 확인하고 요청에 맞는 플레이북을 읽습니다. 계획 도구가 있으면 플레이북의 단계를 그 도구에 옮깁니다. 단계에서 필요한 원칙과 워크플로는 해당 단계에서 읽습니다. [플레이북 선택 규칙](../../plugins/mstack/skills/mstack/references/engineering-rules.md#playbooks)

| 하고 싶은 일 | `moonpa-mode`에 줄 요청 | 플레이북 |
| --- | --- | --- |
| 코드를 이해하기 | 결제 요청이 라우터에서 저장까지 어떻게 흐르는지 파일 경로로 설명해 줘. | [Investigation](../../plugins/mstack/skills/mstack/playbooks/investigation.md) |
| 버그를 고치기 | 실패한 알림을 재시도하면 같은 알림이 두 번 가. 먼저 재현하고 수정한 뒤 같은 경로에서 한 건만 전송되는 걸 확인해 줘. | [Bug fix](../../plugins/mstack/skills/mstack/playbooks/bug-fix.md) |
| 기능을 추가하기 | 대출한 회원 본인만 대출 기간을 14일 연장할 수 있게 해 줘. 다른 회원의 요청을 거절하는 경우도 실행해서 보여줘. | [Feature](../../plugins/mstack/skills/mstack/playbooks/feature.md) |
| 느린 경로를 개선하기 | 상품 목록이 느려. 같은 데이터로 수정 전후 응답 시간을 측정하고 병목을 설명해 줘. | [Perf issue](../../plugins/mstack/skills/mstack/playbooks/perf-issue.md) |

요청에는 **목표, 지켜야 할 동작, 완료를 판단할 증거**를 넣으세요. 실행 환경이나 변경 범위에 제약이 있으면 함께 적습니다. 플레이북 선택은 에이전트에 맡길 수 있습니다.

특정 워크플로를 원하면 이름을 적으세요. `moonpa-mode`에 “이 설계에 `arena`를 실행해 줘”라고 요청하거나 아래 명령을 직접 호출하세요. 두 경로는 같은 절차와 역할 설정을 사용합니다.

| 할 일 | Codex | Claude Code |
| --- | --- | --- |
| 같은 과제로 여러 후보를 만들고 비교하기 | `$mstack:arena` | `/mstack:arena` |
| 작업을 나누거나 같은 과제로 경쟁 실행하기 | `$mstack:swarm` | `/mstack:swarm` |
| 설계 후보를 비교하고 타입과 모듈 경계 정하기 | `$mstack:architect` | `/mstack:architect` |
| 의존성이 있는 작업을 조율하고 결과 검증하기 | `$mstack:orchestrate` | `/mstack:orchestrate` |

[워크플로 목록과 호출 방식](../../plugins/mstack/skills/mstack/references/workflows.md)

다음 [원칙 이름으로 방향 잡기](03-principles.md)


역할별 모델 설정은 `setup-mstack`을 사용한다. 예를 들어 Arena에 Opus와 Sol을 사용하려면 모델과 추론 강도를 순서대로 지정한다.

```text
$mstack:setup-mstack set arena-runners claude-opus-5-5 high gpt-6.2-sol high
```

Claude Code에서는 `/mstack:setup-mstack`을 쓴다. 모델에 따라 필요한 런타임을 선택한다. 현재 작업 세션이 Rex 또는 Orca에서 열렸음을 확인하면 그 어댑터로 각 런타임의 작업자를 띄운다. 일반 세션에서는 현재 런타임의 서브에이전트 위임을 사용한다. 다른 런타임을 시작할 경로가 확인되지 않으면 이유를 표시한다.
