# ADR-0009: 배포 스킬은 직접 호출할 때 실행한다

상태: 채택. [ADR-0001](0001-core-and-project-adapters.md)의 진입 스킬 자동 선택 결정을 대체한다.

## 맥락

자동 선택이 가능한 스킬의 이름과 설명은 요청과 무관해도 모델 컨텍스트에 들어간다. 스킬을 추가하면 기존 요청에서 모델이 고르는 스킬도 달라질 수 있다. [이슈 #122](https://github.com/y2gcoder/mstack/issues/122)

## 결정

`moonpa-mode`를 포함해 배포 스킬은 모두 사용자가 직접 호출한다. 예외는 없다. 프로젝트의 개발 절차가 필요한 요청은 Codex의 `$mstack:moonpa-mode` 또는 Claude Code의 `/mstack:moonpa-mode`로 시작한다.

Claude Code용 `SKILL.md` 앞머리에 `disable-model-invocation: true`를 넣는다. Codex용 `agents/openai.yaml`에는 `policy.allow_implicit_invocation: false`를 넣는다. 배포본의 `agents/openai.yaml`은 두 줄의 `policy` 블록을 사용한다. `mise run check:skill-invocation`으로 두 설정을 검사한다. `verify-mstack`도 이 검사를 도입한 리비전을 head로 비교할 때 모델 세션 시작 전에 실행한다.

## 영향

사용자가 코드 조사나 버그 수정 요청에서도 `moonpa-mode`를 직접 선택한다. 호출하면 프로젝트 어댑터를 찾아 해당 작업에 맞는 플레이북을 실행한다.
