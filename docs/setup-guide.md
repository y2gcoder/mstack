# mstack 설치와 프로젝트 적용

## 1. 플러그인 설치 또는 업데이트


`y2gcoder/mstack` 저장소는 공개 저장소라서 Git 인증 없이 설치할 수 있다. macOS의 Codex CLI `0.172.0`과 Claude Code `2.1.333`에서 아래 명령을 확인했다.

### Codex

```sh
codex plugin marketplace add https://github.com/y2gcoder/mstack.git --ref main
codex plugin add mstack@mstack
```

업데이트는 `codex plugin marketplace upgrade mstack`을 실행한다. 이 명령은 마켓플레이스와 설치된 플러그인 캐시를 갱신한다.

### Claude Code

```sh
claude plugin marketplace add https://github.com/y2gcoder/mstack.git
claude plugin install mstack@mstack
```

업데이트는 마켓플레이스를 갱신한 뒤 플러그인에 적용한다.

```sh
claude plugin marketplace update mstack
claude plugin update mstack@mstack
```

설치나 업데이트 후 새 세션을 시작하세요. Codex에서 `$`를 입력해 `mstack:help`를 선택하거나 Claude Code에서 `/mstack:help`를 실행해 스킬이 로드됐는지 확인하세요. 업데이트로 추가된 기능이 필요하면 새 세션에서 해당 스킬이나 플레이북도 확인하세요.

격리 환경에서 공개 `main`을 처음 설치했을 때는 두 런타임 모두 설치 캐시에 새 파일을 받았습니다. Rex 어댑터 파일로 이를 확인했습니다. `v0.13.0`을 설치한 뒤 매니페스트 버전이 같은 `main`으로 업데이트한 로컬 원격 실험에서는 Codex가 새 파일을 받았고, Claude Code는 `already latest 0.13.0`을 표시하며 기존 캐시를 유지했습니다. Claude Code의 기존 설치에도 플러그인 변경을 일반 업데이트로 배포하려면 새 플러그인 버전이 필요합니다. [첫 릴리스의 기능과 검증 범위](00-brief.md)

## 2. 위임 모델 설정이 필요하면 프로필 확인

Codex에서 `$mstack:setup-mstack`을 선택하거나 Claude Code에서 `/mstack:setup-mstack`을 입력하고 `show`를 실행하세요. 비어 있는 역할은 현재 세션의 모델과 추론 강도를 상속합니다. 프로필은 런타임 설정 디렉터리의 `mstack/models.conf`에 저장되며 플러그인 업데이트 후에도 유지됩니다. [사용자 모델 프로필 명령](../README.md#사용자-모델-프로필)

## 3. 대상 저장소에서 적용할 절차 확인

대상 저장소에서 Codex는 `$mstack:setup-project`를 선택하고, Claude Code는 `/mstack:setup-project`를 입력하세요.

1. `show`로 적용 중인 어댑터와 항목별 출처를 확인하세요. 어댑터가 없으면 사용자와 저장소의 지침, mstack 기본값, 번들 플레이북으로 시작할 수 있습니다.
2. 기존 프로젝트 절차를 연결할 필요가 있으면 `init`을 실행하세요. 저장소 지침, 스킬, CI, 확인 가능한 최근 PR을 근거로 초안을 만들고 근거로 알 수 없는 항목을 묻습니다. 승인 단계를 완화하는 항목은 하나씩 명시적으로 승인합니다. 저장 위치와 전체 변경 미리보기를 승인하면 파일을 쓰고 unstaged 상태로 둡니다.
3. `check`로 항목 이름, 참조 대상의 존재 여부, 양쪽 런타임의 사용자 경로 사본이 같은지 확인하세요. `init`도 저장 후 이 검사를 실행합니다. [setup-project 명령 정의](../plugins/mstack/skills/setup-project/SKILL.md)

사용자와 저장소 지침이 우선하고, 그다음은 프로젝트 어댑터, 마지막은 번들 pstack입니다. 어댑터는 저장소 루트의 `.agents/mstack/project.md`를 먼저 사용합니다. 이 파일이 없으면 런타임 설정 디렉터리의 `mstack/projects/<owner>/<repo>/project.md`를 사용합니다.

- Codex는 `CODEX_HOME`을 사용하며 기본값은 `~/.codex`입니다. Claude Code는 `CLAUDE_CONFIG_DIR`을 사용하며 기본값은 `~/.claude`입니다.
- `<owner>/<repo>`는 `origin` 주소에서 얻습니다. `origin`이 없는 저장소에서는 저장소 파일을 사용하세요.
- 공유할 수 없는 절차는 사용자 경로에 두세요. 양쪽 런타임에서 쓰려면 각 설정 디렉터리에 같은 파일을 두세요. Claude Code에서 기본 사용자 경로를 쓸 때는 `Read(~/.claude/mstack/**)` 권한으로 읽기를 허용할 수 있습니다. 적용할 파일이 있지만 읽을 수 없으면 mstack은 그 사실을 알리고 작업을 멈춥니다. [프로젝트 어댑터 조회 규칙](../plugins/mstack/skills/mstack/references/project-adapter.md#lookup)

### 필요한 항목만 연결

- `Verification surface`, `Pre-PR review`, `Opening a PR`, `Review bot`, `Shipping and merge`에서 프로젝트가 이미 쓰는 검증 스킬, PR 절차와 병합 조건을 가리키세요. 기존 검증 절차에서 실제 사용자 경로를 확인하고, 독립 PR 검증이 필요하면 `mstack:verify-pr`을 사용하세요. [프로젝트 어댑터 항목](../plugins/mstack/skills/mstack/references/project-adapter.md#slots), [독립 PR 검증](../plugins/mstack/skills/verify-pr/SKILL.md)
- `Approval stages`에는 프로젝트에서 정한 승인 범위를 적으세요. 기본 단계에서 작업 브랜치 push와 PR 생성은 승인을 받고, 병합과 배포처럼 되돌리기 어려운 작업에는 해당 작업에 대한 명시 요청이 필요합니다. 사람이 맡는 작업에 대한 런타임 권한 규칙은 `setup-project rules`로 제안받을 수 있습니다. Claude Code의 세션 시작 훅은 외부 작업 단계와 어댑터를 컨텍스트에 넣습니다. 권한 제한은 런타임 설정과 샌드박스에서 적용하세요. [외부 작업 단계](../plugins/mstack/skills/mstack/references/external-actions.md), [Claude Code 세션 시작 훅](adr/0004-session-start-context-without-a-gate.md)
- 오케스트레이션 환경을 지정해야 하면 `Harness`에 `orca`, `rex`, `native` 중 하나를 적으세요. 비워 두면 런타임이 환경을 감지합니다. 새 워크트리에 준비 단계가 있으면 `Worktree setup`에 저장소가 사용하는 명령을 적으세요. 이슈 연동이 필요하면 `Task tracker`에 `github` 또는 `jira`를 지정하세요. 기본값은 `none`입니다. [하네스](../plugins/mstack/skills/mstack/references/harness.md), [트래커](../plugins/mstack/skills/mstack/references/tracker.md)

## 4. 읽기 전용 작업으로 첫 적용 확인

대상 저장소에서 Codex의 `$mstack:moonpa-mode` 또는 Claude Code의 `/mstack:moonpa-mode`를 직접 선택하고 다음처럼 요청하세요.

> 이 저장소의 실행 진입점 하나와 관련 검증 방법을 찾아 파일 경로와 함께 설명해 주세요. 읽기 전용으로 조사하고, 적용한 어댑터 또는 기본값과 읽은 플레이북을 알려 주세요.

응답에서 저장소 지침, 어댑터 선택, Investigation 플레이북이 적용됐는지 확인하세요. 일반적인 코드 조사 요청에서도 자동 선택되는지 확인하려면 같은 요청을 스킬 이름 없이 보내세요. [moonpa-mode 진입 규칙](../plugins/mstack/skills/moonpa-mode/SKILL.md), [Investigation 플레이북](../plugins/mstack/skills/mstack/upstream/pstack/skills/poteto-mode/playbooks/investigation.md)

### Claude Code에서 직접 호출만 사용하기

자동으로 선택된 `moonpa-mode`도 프로젝트 어댑터를 따릅니다. 직접 호출할 때만 쓰려면 프로젝트의 `.claude/settings.local.json`에 다음 거부 규칙을 추가하세요. 직접 호출인 `/mstack:moonpa-mode`는 계속 사용할 수 있습니다.

```json
{ "permissions": { "deny": ["Skill(mstack:moonpa-mode)"] } }
```

로컬 설정 파일은 전역 gitignore나 `.git/info/exclude`에 추가해 프로젝트 커밋에서 제외하세요. Codex에서는 저장소별 자동 선택만 끄는 옵션을 제공하지 않습니다. [프로젝트별 자동 선택에 관한 결정](adr/0001-core-and-project-adapters.md#결정)
