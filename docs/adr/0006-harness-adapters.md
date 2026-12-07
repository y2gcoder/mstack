# ADR-0006: 하네스 어댑터

상태: 채택

## 맥락

[ADR-0005](0005-orca-orchestration-for-orchestrate.md)는 명시적인 `/orchestrate` 요청을 Orca에 연결한다. 공통 작업 규칙과 Orca 절차가 한 파일에 있어 Rex를 추가하면 다른 도구에도 같은 규칙을 적어야 한다.

## 결정

mstack 코어는 작업 규칙을 두고, 어댑터는 축마다 공통 동작을 각 도구에 연결한다.

| 축 | 공통 동작 | 구현체 |
| --- | --- | --- |
| 런타임 | 스킬 호출, 위임, 모델 선택을 런타임에 연결 | Claude Code, Codex |
| 하네스 | 작업 공간 격리, 작업자 시작, 대기, 읽기, 지시, 정리 | Orca, 런타임 자체 서브에이전트. Rex는 #73에서 추가 |
| 트래커 | 이슈 가져오기, 연결, 알리기, 만들기 | GitHub Issues, Jira, 없음. 인터페이스와 구현은 #74에서 추가 |

[오케스트레이션 규칙](../../plugins/mstack/skills/mstack/references/orchestration.md)은 코디네이터와 작업자의 역할을 정한다. [하네스 인터페이스](../../plugins/mstack/skills/mstack/references/harness.md)는 작업자가 준비된 시점과 완료·대기 상태를 비롯해 구현체가 돌려줄 결과를 정한다. [Orca 어댑터](../../plugins/mstack/skills/mstack/references/harness-orca.md)는 동작을 설치된 Orca의 스킬과 도구로 연결한다. ADR-0005의 명시 호출과 Orca 가용성 기준을 이어받는다.

## 트레이드오프

별도 저장소와 Go 바이너리는 배포와 버전 관리가 하나씩 늘어난다. 첫 단계는 규칙과 인터페이스 문서로 충분하다. Rex에 빠진 동작은 기존 번들에 스크립트로 추가하고, 실사용에서 스크립트로 감당하기 어려운 동작이 확인되면 그 부분의 구현을 다시 검토한다. [#71](https://github.com/y2gcoder/mstack/issues/71) · [#73](https://github.com/y2gcoder/mstack/issues/73)
