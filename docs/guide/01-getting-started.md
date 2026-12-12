# 설치와 첫 요청

[설치와 프로젝트 적용](../setup-guide.md#1-플러그인-설치-또는-업데이트)에서 사용하는 런타임의 설치 명령을 실행하세요. 설치나 업데이트가 끝나면 대상 저장소에서 새 세션을 시작합니다.

| 할 일 | Codex | Claude Code |
| --- | --- | --- |
| 로드된 명령 확인 | `$mstack:help` | `/mstack:help` |
| 코드 조사와 개발 시작 | `$mstack:moonpa-mode` | `/mstack:moonpa-mode` |
| 적용 중인 프로젝트 설정 확인 | `$mstack:setup-project`를 선택하고 `show` | `/mstack:setup-project show` |

Codex에서는 입력창에 `$`를 입력하고 목록에서 스킬을 선택합니다. Claude Code에서는 슬래시 명령 뒤에 요청을 붙입니다. mstack 스킬은 사용자가 직접 호출합니다.

첫 요청으로 저장소의 기능 하나를 조사해 보세요. `moonpa-mode`를 호출하고 아래 요청을 넣습니다.

> 이 저장소에서 로그인 요청이 들어오는 진입점과 그 요청을 처리하는 코드를 연결해서 설명해 줘. 파일을 수정하지 말고, 적용한 플레이북과 관련 파일 경로를 알려줘.

로그인 기능이 없는 저장소라면 최근에 쓴 명령이나 메뉴를 대신 넣으세요. 응답에서 조사한 경로와 **Investigation** 플레이북이 요청에 맞는지 확인합니다. 설정을 연결하지 않은 저장소에서는 저장소 지침과 기본값으로 시작할 수 있습니다. [진입 스킬](../../plugins/mstack/skills/moonpa-mode/SKILL.md)

다음 [작업에 맞는 플레이북 고르기](02-moonpa-mode.md)
