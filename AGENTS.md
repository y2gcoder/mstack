# mstack

여러 프로젝트에서 Codex와 Claude Code에 설치해 쓰는 개발 도구다. 첫 릴리스 범위는 `docs/00-brief.md`에, 회사 저장소까지 넓힌 구조는 `docs/adr/0001-core-and-project-adapters.md`에 있다.

이 파일은 Codex와 Claude Code가 둘 다 직접 읽는다. `CLAUDE.md`는 만들지 않는다.

## 시작

- 처음 한 번 `mise run setup`, 작업을 시작할 때마다 `mise run doctor`를 실행한다.
- 비밀값이 필요한 명령은 `op run --env-file=.env.tpl -- <명령>`으로 실행한다. 값은 1Password `mstack` vault에만 둔다.

## 변경 흐름

- 변경은 작업 브랜치에 커밋하고 PR로 낸다. 병합은 "외부 변경"을 따른다.
- 브랜치와 작업 공간은 선택한 하네스의 워크트리 절차에 따라 만든다. [Orca 어댑터](plugins/mstack/skills/mstack/references/harness-orca.md)와 [Rex 어댑터](plugins/mstack/skills/mstack/references/harness-rex.md)의 `Isolate` 항목을 참고한다. Claude Code 서브에이전트 격리 워크트리는 그 세션 안에서 PR로 내거나 지운다.
- 커밋은 lefthook 훅(gitleaks)을 통과시켜서 한다.
- 작업 보고(한 일, 검증, 남은 일)는 PR 본문에 쓴다.
- 이슈를 만들 때 `gh issue create --assignee @me`로 담당자를 지정한다. 담당자를 빠뜨렸으면 같은 세션에서 `gh issue edit <N> --add-assignee @me`로 지정한다.

## 배포와 실행

- 배포본의 원본은 `plugins/mstack/`에서 관리한다. 규칙, 플레이북, 원칙, 이름으로 요청하는 워크플로, 에이전트와 스크립트는 mstack이 직접 유지하고 pstack 원본의 버전을 따라가지 않는다([ADR-0008](docs/adr/0008-maintain-workflows-natively.md)). Codex와 Claude Code의 도구와 경로 차이는 각 어댑터에 반영한다.
- 패키지 안의 스킬과 자료는 상대 경로로 참조해 개발 체크아웃 없이 설치할 수 있게 한다. 모델 프로필처럼 사용자가 고르는 설정은 업데이트 이후에도 읽을 수 있는 패키지 밖 사용자 경로에 둔다.
- mstack이 실행되는 프로젝트의 지침에 따라 빌드·테스트·화면 검증 도구를 선택한다. `create-verification-skill`이 만드는 검증 스킬과 기능 목록은 해당 프로젝트에 둔다. 프로젝트마다 다른 도구와 절차는 이 저장소에 쓰지 않고 그 프로젝트의 어댑터(`plugins/mstack/skills/mstack/references/project-adapter.md`)가 가리키게 한다.
- 원본의 새 버전은 비교하거나 따라가지 않는다. 개별 개선을 가져올 때는 그 변경의 PR이 이유와 출처를 적고 `plugins/mstack/NOTICE.md`의 출처·MIT 고지를 유지한다.

## 플러그인 검증

- 외부 쓰기 규칙을 바꿀 때는 `.agents/skills/verify-mstack/cases/`에 사례를 먼저 쓴다. 변경 전 리비전에서 실패하고 변경한 리비전에서 통과한 로컬 `verify-mstack` 결과를 PR 본문에 남긴다. 사례가 필요 없는 변경은 PR 본문에 `Verify-case: none — <이유>` 한 줄을 적는다. CI에서는 고정 입력 검사만 실행한다.
- 호출과 작업 흐름을 바꾸면 영향을 받는 도구의 새 세션에서 관련 요청을 실행한다. 자동 선택이나 명시 호출 여부와 실제로 읽은 플레이북을 확인한다.
- 배포 구성을 바꾸면 개발 체크아웃이 없는 환경에서 설치·업데이트를 확인한다. 모델 설정을 바꾸면 해당 도구에서 선택한 모델과 추론 강도가 위임에 적용되는지 확인한다.

## 기록

- 되돌리기 어렵고, 맥락 없이 보면 의아하고, 실제 트레이드오프가 있었던 결정은 `docs/adr/NNNN-slug.md`에 짧게 남긴다.
- 그 결정이 걸린 부분을 바꾸기 전에 관련 ADR을 읽는다. 결정을 바꾸면 새 ADR을 쓰고 기존 것은 `superseded by ADR-NNNN`으로 표시한다.

## 의존성과 도구

- 게시 후 7일이 지난 버전만 쓴다. 알려진 취약점을 고친 판은 예외로 바로 올리고, 고정한 줄 옆에 CVE나 이슈 번호를 남긴다.
- 도구 버전은 `mise.toml`에 정확히 고정한다. 호환성 때문에 고른 버전은 근거 URL과 확인일을 주석으로 남긴다.

## 외부 변경

이 저장소에서 push, PR 열기, 외부 게시 등 외부 쓰기는 기본적으로 먼저 승인을 받는다. 운영자가 에이전트에게 위임한 범위는 아래와 같다. 위임 범위를 바꾸는 변경은 운영자가 직접 병합한다.

- 에이전트는 자기 작업 브랜치를 묻지 않고 push하고 PR을 연다. rebase한 자기 작업 브랜치는 `--force-with-lease`로 push한다.
- 에이전트는 다음을 모두 만족하는 자기 PR을 묻지 않고 squash로 병합한다.
  - 작성자와 다른 검증자가 그 head 커밋에 `PASS`나 `PASS+NOTES`를 냈다.
  - 필수 CI가 통과했다.
  - `gh pr merge --squash --match-head-commit <검증한 SHA>`로 병합한다.
- 다음을 건드리는 PR은 에이전트가 병합하지 않고 병합 준비를 보고한다. 운영자가 병합한다.
  - `AGENTS.md`의 이 절(위임 범위)
  - `plugins/mstack/hooks/`
  - `plugins/mstack/skills/mstack/references/external-actions.md`
  - `.github/workflows/`
- 릴리스(`gh release create`, 태그 push), force-push(`--force-with-lease` 없는 것과 자기 것이 아닌 브랜치), `main` 직접 push, 원격 브랜치와 데이터 삭제는 위임하지 않는다. 운영자가 그 작업을 요청할 때만 한다. 단, 병합된 자기 PR의 작업 브랜치 삭제는 병합에 포함한다.
- 이슈는 묻지 않고 만들고 자기 이슈에 진행 상황을 댓글로 남긴다.
