# mstack · Moonpa Stack

로렌 탄의 pstack을 바탕으로 다듬은 Codex와 Claude Code용 개발 흐름 플러그인이다. 어느 프로젝트에서든 그 저장소의 지침을 먼저 따르고, 프로젝트마다 다른 도구와 절차는 프로젝트 어댑터로 연결한다.

코드 조사, 버그 수정, 기능 설계 등을 요청하면 기본 스킬 [`moonpa-mode`](plugins/mstack/skills/moonpa-mode/SKILL.md)가 자동으로 선택된다. 직접 실행하려면 Codex에서 `$`를 입력해 `mstack:moonpa-mode`를 선택하거나 Claude Code에서 `/mstack:moonpa-mode`를 입력한 뒤 요청을 적는다. `mstack:help`에서 `how`, `interrogate`, `sharpen`, `reflect`, `reframe`, `statechart`, 프로젝트 검증 스킬 생성과 PR 독립 검증을 직접 호출하는 방법을 볼 수 있다. [0.4.0의 pstack 반영 내역](docs/pstack-0.4.0.md)에 각 기능의 출처를 정리했다.

세션에서 다시 적용할 교훈을 찾으려면 Codex에서 `$mstack:reflect`를 선택하거나 Claude Code에서 `/mstack:reflect`를 입력한다. `moonpa-mode`에서 `reflect`를 요청해도 [같은 절차](plugins/mstack/skills/mstack/upstream/pstack/skills/reflect/SKILL.md)를 실행한다. 현재 에이전트가 세션을 검토해 기존 스킬의 수정안을 내고, 승인을 받은 뒤 적용한다.

위임 모델과 추론 강도를 확인하려면 Codex에서 `$mstack:setup-mstack`을 선택하거나 Claude Code에서 `/mstack:setup-mstack`을 입력한다. `show`에서 역할과 현재 도구가 지원하는 모델·추론 조합을 확인한다. 지원되는 역할 설정이 하나도 없으면 역할과 패널별 추천, 프로젝트의 실제 사용 경로와 형식 검증 설정을 함께 확인한다. `apply recommended`로 비어 있는 역할에 추천을 한 번에 저장한다. 낮은 추론 강도를 원하면 `apply recommended medium` 또는 `apply recommended small`을 사용한다. `set <role> <model> <effort>`로 세부 역할을 설정한다. 역할이나 패널 설정을 `clear <role>`로 지우면 현재 세션의 모델과 추론 강도를 상속한다.

`arena-runners`, `architect-runners`, `interrogate-reviewers`는 입력한 모델·추론 쌍 순서대로 한 명씩 위임한다. `arena-cross-judge-pool`은 같은 입력 형식으로 후보를 저장하고, 부모와 다른 모델 계열에서 판정자 한 명을 선택한다. 풀을 비워 두거나 적격 판정자를 찾지 못하면 교차 판정을 건너뛴다. Claude Code에서 두 후보를 설정하는 예는 `set arena-runners opus high sonnet medium`이다. `inherit-parent inherit` 쌍을 넣으면 그 후보가 세션 설정을 상속한다. [전체 역할 매핑과 상속 규칙](plugins/mstack/skills/mstack/references/model-profiles.md)에 런타임별 프로필 경로와 제약을 정리했다. 프로필은 플러그인 업데이트 후에도 유지된다.

에이전트 동작에 영향을 주는 스킬이나 프롬프트 변경은 Codex의 `$mstack:eval` 또는 Claude Code의 `/mstack:eval`로 평가한다. [Eval 플레이북](plugins/mstack/skills/mstack/references/eval.md)은 새 세션 실행, 실행 기록 확인, 블라인드 비교 절차를 정한다.

## 설치와 업데이트

비공개 `y2gcoder/mstack` 저장소에 접근할 수 있는 Git 인증이 필요하다. HTTPS Git credential helper가 대화형 입력 없이 자격 증명을 제공하도록 설정한다. macOS의 Codex CLI `0.172.0`과 Claude Code `2.1.333`에서 아래 명령을 확인했다.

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

설치나 업데이트를 마치면 새 세션을 시작한다. 첫 릴리스의 기능과 검증 범위는 [개발 개요](docs/00-brief.md)에 있다.

## 자체 절차가 있는 프로젝트에서 쓰기

mstack은 사용자와 저장소의 지침을 먼저 따른다. 그 프로젝트의 검증 도구, PR 절차, 승인 단계는 프로젝트 어댑터 파일 하나에 적는다. mstack은 저장소의 `.agents/mstack/project.md`를 먼저 찾고, 없으면 런타임 설정 디렉터리(Codex는 `~/.codex`, Claude Code는 `~/.claude`)의 `mstack/projects/<owner>/<repo>/project.md`를 찾는다. `<owner>/<repo>`는 `origin` 원격 주소에서 얻는다. 저장소에 넣을 수 없는 절차는 사용자 경로에 두고, 두 도구에서 모두 쓰려면 양쪽 설정 디렉터리에 둔다. 적을 수 있는 항목과 기본값은 [프로젝트 어댑터](plugins/mstack/skills/mstack/references/project-adapter.md)에 있다.

`moonpa-mode`를 직접 호출할 때만 쓰려면 어댑터에 `## Automatic selection` 항목을 만들고 `explicit only`라고 적는다. 그러면 두 도구 모두에서 `moonpa-mode`가 자동으로 선택됐을 때 에이전트가 mstack은 이 프로젝트에서 명시 호출 전용이라고 한 줄로 알리고, mstack 없이 저장소 지침에 따라 요청을 처리한다. 이 항목은 지침이라서 런타임이 강제하지 않는다. Claude Code에서는 프로젝트의 `.claude/settings.local.json`에 아래 거부 규칙을 넣어 모델의 자동 호출을 막을 수 있다. `/mstack:moonpa-mode`로 직접 호출하는 것은 그대로 된다. 이 파일은 그 프로젝트의 내 설정이므로 프로젝트 커밋에 넣지 않는다. 직접 만들었다면 전역 gitignore나 `.git/info/exclude`에 추가한다. Codex에는 저장소별로 자동 선택만 끄는 설정이 없다.

```json
{ "permissions": { "deny": ["Skill(mstack:moonpa-mode)"] } }
```

회사 저장소처럼 여럿이 쓰는 저장소에서는 병합, 배포, 공유 브랜치 push처럼 되돌리기 어려운 작업을 런타임의 권한 설정에서도 막는다. mstack의 [외부 작업 단계](plugins/mstack/skills/mstack/references/external-actions.md)는 지침이고, 강제하는 것은 권한 설정과 샌드박스다.

## 로컬 개발

```sh
mise run setup
mise run doctor
claude plugin validate ./plugins/mstack
claude plugin validate .
```

임시 Claude Code 세션에는 `claude --plugin-dir ./plugins/mstack`으로 로드할 수 있다.

[저장소의 verify-mstack](.agents/skills/verify-mstack/SKILL.md)에서 두 Git 리비전의 `sharpen`과 `reflect`를 실제 Codex와 Claude Code 세션으로 비교하고 로컬 실행 기록을 확인할 수 있다.

## 출처와 라이선스

mstack의 기준 버전은 [pstack 0.15.36](https://github.com/cursor/plugins/tree/bb68f2365eceafa0cb2d253112f675acf5f144cc/pstack)이다. 플러그인은 원본 저작권 고지(`Copyright (c) 2026 Lauren Tan`)와 사용 허가 고지가 담긴 [pstack의 MIT 라이선스 전문](plugins/mstack/skills/mstack/upstream/pstack/LICENSE)을 포함한다.
