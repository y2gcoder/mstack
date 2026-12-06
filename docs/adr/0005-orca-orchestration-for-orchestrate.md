# ADR-0005: Orca가 있으면 원본 orchestrate 자리를 Orca 오케스트레이션이 맡는다

상태: 채택

## 맥락

원본 pstack은 Orchestrate를 별도 플러그인 `orchestrate/`로 옮겼다. Cursor SDK로 Cursor 클라우드 에이전트 트리를 띄우는 스킬이라 Codex와 Claude Code에서는 그대로 돌지 않고, 운영자는 묶지 않기로 했다(이슈 #45). [ADR-0003](0003-follow-pstack-upstream-by-default.md)은 런타임에 있을 수 없는 것을 런타임 어댑터의 대응 행으로 다루라고 한다.

Orca가 있는 환경에서는 워크트리, 작업자 세션, 메시지, 작업이 끝났을 때 코디네이터를 깨우는 일을 Orca가 한다. 그런데 코디네이터가 일하는 절차는 인계 문서와 세션의 판단에만 있었다. 작업자를 모드와 함께 띄우는 두 단계 스크립트는 운영자의 개인 저장소에만 있다(이슈 #60).

## 결정

- **대응.** 원본 orchestrate 플러그인의 스크립트·프롬프트·스키마는 묶지 않는다. 운영자가 `/orchestrate`나 Orca 작업자를 요청하고, `orca` CLI가 있고 세션 목록에 Orca의 `orchestration` 스킬이 있으면 Orca 오케스트레이션으로 대응한다. 둘 중 하나라도 없으면 Orca가 없다고 알리고, 새 참조 파일을 열거나 `orca` 명령을 쓰지 않고 Multi-phase plan과 런타임의 자체 서브에이전트로 간다. 요청이 Orca 명령을 써 달라는 것이어도 같다. 두 런타임 어댑터에 대응 행 하나씩을 둔다.
- **참조.** mstack은 Orca의 명령을 복사하지 않고 그 스킬을 가리킨다. mstack의 규칙(코디네이터는 고치지 않는다, 외부 쓰기는 코디네이터가 한다, 작성자와 다른 작업자의 독립 검증, 모델 프로필)만 [`references/orca-orchestration.md`](../../plugins/mstack/skills/mstack/references/orca-orchestration.md)에 둔다. 재검증의 범위와 라운드 상한은 Orca가 없을 때도 같은 이유로 필요해서 [독립 PR 검증](../../plugins/mstack/skills/mstack/references/pr-verification.md) 7단계에 있고, 그 파일은 가리키기만 한다.
- **띄우기.** 작업자는 `worker-start` 한 단계로 띄우고, 지시서의 둘째 줄 `First, load the mstack:moonpa-mode skill.`로 모드를 켠다. 지시서는 Orca가 붙인 안내문 뒤에 와서 `/mstack:moonpa-mode`가 슬래시 명령으로 켜지지 않는다. 슬래시 명령을 보장하는 두 단계 스크립트는 Orca의 응답 형식과 명령 형태에 묶여 있어 mstack으로 옮기지 않는다. 그 스크립트는 운영자의 개인 도구로 남는다.
- **모델.** 새 역할 키를 만들지 않는다. 그 단계의 기존 역할을 작업자가 도는 런타임의 프로필에서 읽어 넘긴다.
- **승인.** `external-actions.md`는 고치지 않는다. 작업자는 로컬 커밋만 하고, 코디네이터는 자기가 가진 승인만 대상과 함께 지시서에 적는다.

## 자동으로 연결하지 않는 이유

- 운영자가 요청하지 않은 프로그램 규모 작업은 Orca로 보내지 않고, 다른 회사 모델이 필요한 단계를 Orca 작업자에 자동으로 잇지도 않는다. Orca는 운영자가 요청할 때만 간다.
- Orca가 있는 환경과 없는 환경에서 같은 요청의 동작이 갈리지 않게 한다. 원본 orchestrate도 명시적 호출만 받고, Orca의 스킬도 긴 작업과 병렬 작업에는 자체 서브에이전트를 권한다.
- Orca가 없는 환경의 동작은 달라지지 않는다. 행의 조건이 거짓이 되어 지금의 경로로 간다.

## 트레이드오프

- Claude 작업자의 모드 로드가 슬래시 명령만큼 보장되지 않는다. Codex는 평문으로 스킬 이름을 대면 호출로 읽는다. 측정은 PR 본문에 있다.
- 작업자 띄우기가 Orca 스킬과 한 단계 명령의 형식을 따른다. mstack 파일에는 세 옵션(`--worktree new-child`, `--model`, `--effort`)의 이름만 남기고, 바뀌면 그 줄만 고친다.
- Orca가 없는 환경에서 다른 런타임의 작업자를 이름으로 요청하면, 세션이 자체 서브에이전트 대신 그 런타임의 CLI를 안내할 수 있다. #69의 두 번째 `FAIL` 뒤 운영자가 받아들인 한계다.
- 슬래시 메뉴에 없는 `/orchestrate`를 쳤을 때 두 런타임이 어떻게 하는지는 확인하지 않았다. 운영자는 평문으로 요청한다.

## 다시 볼 조건

- Orca가 지시서 앞에 명령을 둘 수 있게 하거나 안내문 형식을 바꿀 때.
- 원본이 orchestrate를 다른 런타임으로 옮길 때.
- 작업자가 모드를 로드하지 않은 사례가 관찰될 때.
- Orca의 `orchestration` 스킬이나 `worker-start` 옵션이 바뀌어 세 옵션이 맞지 않을 때.

## 결과

- 새 참조 파일 `references/orca-orchestration.md`가 코디네이터, 지시서, 외부 쓰기, 검증과 수정의 mstack 규칙을 담는다.
- 두 런타임 어댑터에 `/orchestrate`·Orca 작업자 요청 행이 있다. `moonpa-mode`에서는 Orca 작업자 지시서의 첫 줄 문장을 새 파일로 옮겼다.
- [pstack 0.15.51 기록](../pstack-0.15.51.md)의 orchestrate 항목이 이 결정을 가리킨다.
