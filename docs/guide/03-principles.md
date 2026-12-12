# 원칙 이름으로 방향 잡기

`moonpa-mode`에 원칙 이름과 그 원칙을 적용할 판단을 함께 적으세요. 이미 `moonpa-mode`로 작업 중이라면 후속 요청 한 줄이면 됩니다.

> Prove It Works를 적용해 줘. 실패한 알림을 실제로 재시도한 뒤 발송 기록이 한 건인지 확인하고, 사용한 명령과 결과를 보여줘.

mstack은 적용할 원칙 파일을 읽고, 답변에서 그 원칙이 어떤 결정을 바꿨는지 밝히도록 지시합니다. 위 요청이라면 어떤 재시도 경로를 실행했고 어디에서 발송 건수를 확인했는지가 답변에 들어갑니다. [원칙 적용 및 답변 규칙](../../plugins/mstack/skills/mstack/references/engineering-rules.md#principles)

| 원칙 | 이렇게 요청할 수 있어요 |
| --- | --- |
| **Laziness Protocol** | 기존 함수에서 해결할 수 있는 가장 작은 변경을 찾아줘. 새 계층이 필요하다고 판단하면 이유를 보여줘. |
| **Prove It Works** | 실제 사용자 경로에서 수정 전과 수정 후의 동작을 확인해 줘. |
| **Fix Root Causes** | 중복이 처음 생기는 위치를 실행 근거로 확인하고 그 지점에서 고쳐줘. |
| **Never Block on the Human** | 되돌릴 수 있는 로컬 실험은 진행하고 선택에 영향을 준 결과를 남겨줘. |
| **Encode Lessons in Structure** | 같은 실수가 반복된 경로를 찾아 타입, 린트, 테스트 중 어떤 수단으로 막을 수 있을지 보여줘. |

되돌릴 수 있는 로컬 실험은 진행할 수 있습니다. Push, PR, 병합 같은 외부 작업에는 사용자 지침, 저장소 지침과 프로젝트 승인 단계가 적용됩니다. [외부 작업 단계](../../plugins/mstack/skills/mstack/references/external-actions.md)

다음 [검증하고 PR 올리기](04-verify-and-ship.md)
