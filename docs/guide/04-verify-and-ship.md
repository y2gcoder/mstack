# 검증하고 PR 올리기

바뀐 기능을 사용자가 들어오는 경로에서 실행하세요. CLI라면 실제 명령과 종료 코드를, UI라면 화면에서 한 조작과 관찰한 상태를, 서비스라면 실제 요청과 응답을 남깁니다. 버그 수정은 같은 재현 조건에서 수정 전후를 확인합니다. [Prove It Works](../../plugins/mstack/skills/mstack/principles/prove-it-works.md)

## 자주 쓰는 검증 경로를 스킬로 만들기

Codex의 `$mstack:create-verification-skill` 또는 Claude Code의 `/mstack:create-verification-skill`을 호출하고 앱이나 기능을 지정하세요.

> 알림 설정 화면을 검증하는 스킬을 만들어 줘. 테스트 환경에서 설정값을 바꾸고 새로고침한 뒤 값이 유지되는지 확인해 줘. 실행 증거는 정리 후에도 열 수 있게 남겨줘.

생성한 `verify-<app>`에는 앱 실행, 사용자 경로, 관찰할 결과, 증거 저장 위치, 종료 후 정리 방법이 들어갑니다. 생성 절차는 대표 기능 하나를 직접 실행하고 정리 후에도 증거가 남는지 확인합니다. [검증 스킬 생성 절차](../../plugins/mstack/skills/create-verification-skill/SKILL.md)

## 변경 검토와 독립 PR 검증

- 변경에서 결함을 찾아 실행 결과로 증명하려면 `mstack:interrogate`에 diff와 기대 동작을 주세요. 재현 명령과 결과가 있는 지적을 받습니다. [Interrogate](../../plugins/mstack/skills/interrogate/SKILL.md)
- PR의 동작을 작성과 독립적으로 확인하려면 `mstack:verify-pr`에 PR 번호나 URL과 `run`을 주세요. 작성에 참여하지 않은 검증자가 사용자 경로를 실행하고, 관찰 결과와 판정을 base와 head에 연결합니다. `status`는 현재 리비전에 해당하는 증거가 있는지 확인합니다. [독립 PR 검증 절차](../../plugins/mstack/skills/mstack/references/pr-verification.md)

PR을 올릴 때는 의도한 동작, 실제로 실행한 경로, 관찰한 결과를 본문에 담으세요. 병합 전에 필요한 검사와 병합 담당자는 저장소 지침과 프로젝트 설정을 따릅니다. [PR 열기](../../plugins/mstack/skills/mstack/playbooks/opening-a-pr.md)

다음 [긴 작업 맡기기](05-long-running-work.md)
