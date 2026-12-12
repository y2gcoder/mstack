# mstack · Moonpa Stack

로렌 탄의 pstack을 바탕으로 다듬은 Codex와 Claude Code용 개발 흐름 플러그인이다. 어느 프로젝트에서든 그 저장소의 지침을 먼저 따르고, 프로젝트마다 다른 도구와 절차는 프로젝트 어댑터로 연결한다.

**[mstack 사용 가이드](docs/guide/README.md)**에서 첫 요청, 플레이북 선택, 원칙 적용, 검증과 PR, 장시간 작업을 살펴보세요. 설치·업데이트 명령과 설정 경로는 [설치와 프로젝트 적용](docs/setup-guide.md)에 있습니다.

mstack 스킬은 모두 직접 호출해서 쓴다. 코드 조사, 버그 수정, 기능 설계에는 Codex에서 `$`를 입력해 [`mstack:moonpa-mode`](plugins/mstack/skills/moonpa-mode/SKILL.md)를 선택하거나 Claude Code에서 `/mstack:moonpa-mode`를 입력한 뒤 요청을 적는다. `mstack:help`에서 `how`, `in-your-own-words`, `interrogate`, `sharpen`, `reflect`, `reframe`, `statechart`, 프로젝트 검증 스킬 생성과 PR 독립 검증을 직접 호출하는 방법을 볼 수 있다. [0.4.0의 pstack 반영 내역](docs/pstack-0.4.0.md)에 각 기능의 출처를, [pstack 0.15.51 변경 검토 기록](docs/pstack-0.15.51.md)에 0.15.51까지의 원본 변경에서 흡수하거나 건너뛰거나 보류한 것을 정리했다.

세션에서 다시 적용할 교훈을 찾으려면 Codex에서 `$mstack:reflect`를 선택하거나 Claude Code에서 `/mstack:reflect`를 입력한다. `moonpa-mode`에서 `reflect`를 요청해도 [같은 절차](plugins/mstack/skills/reflect/SKILL.md)를 실행한다. 현재 에이전트가 세션을 검토해 기존 스킬의 수정안을 내고, 승인을 받은 뒤 적용한다.

## 사용자 모델 프로필

위임 모델과 추론 강도를 확인하려면 Codex에서 `$mstack:setup-mstack`을 선택하거나 Claude Code에서 `/mstack:setup-mstack`을 입력한다. `show`에서 역할과 현재 도구가 지원하는 모델·추론 조합을 확인한다. 지원되는 역할 설정이 하나도 없으면 역할과 패널별 추천, 프로젝트의 실제 사용 경로와 형식 검증 설정을 함께 확인한다. `apply recommended`로 비어 있는 역할에 추천을 한 번에 저장한다. 낮은 추론 강도를 원하면 `apply recommended medium` 또는 `apply recommended small`을 사용한다. `set <role> <model> <effort>`로 세부 역할을 설정한다. 역할이나 패널 설정을 `clear <role>`로 지우면 현재 세션의 모델과 추론 강도를 상속한다.

`arena-runners`, `interrogate-reviewers`는 입력한 모델·추론 쌍 순서대로 한 명씩 위임한다. `arena-cross-judge-pool`은 같은 입력 형식으로 후보를 저장하고, 부모와 다른 모델 계열에서 판정자 한 명을 선택한다. 풀을 비워 두거나 적격 판정자를 찾지 못하면 교차 판정을 건너뛴다. Claude Code에서 두 후보를 설정하는 예는 `set arena-runners opus high sonnet medium`이다. `inherit-parent inherit` 쌍을 넣으면 그 후보가 세션 설정을 상속한다. [전체 역할 매핑과 상속 규칙](plugins/mstack/skills/mstack/references/model-profiles.md)에 런타임별 프로필 경로와 제약을 정리했다. 프로필은 플러그인 업데이트 후에도 유지된다.

## 스킬과 프롬프트 평가

에이전트 동작에 영향을 주는 스킬이나 프롬프트 변경은 Codex의 `$mstack:eval` 또는 Claude Code의 `/mstack:eval`로 평가한다. [Eval 플레이북](plugins/mstack/skills/mstack/references/eval.md)은 새 세션 실행, 실행 기록 확인, 블라인드 비교 절차를 정한다.

## 로컬 개발

```sh
mise run setup
mise run doctor
claude plugin validate ./plugins/mstack
claude plugin validate .
```

임시 Claude Code 세션에는 `claude --plugin-dir ./plugins/mstack`으로 로드할 수 있다.

세션 시작 훅은 `mise run hooks:test`로 시험한다. 격리된 홈과 스크래치 저장소만 쓰고 네트워크가 없다.

[저장소의 verify-mstack](.agents/skills/verify-mstack/SKILL.md)에서 두 Git 리비전의 `sharpen`과 `reflect`를 실제 Codex와 Claude Code 세션으로 비교하고 로컬 실행 기록을 확인할 수 있다.

### 검사 스크립트

```sh
mise run scripts:test      # scripts/의 스킬 검사와 검증 보고서 스크립트 테스트(네트워크 없음)
mise run check:links       # plugins/mstack/skills의 상대 Markdown 링크 검사
mise run check:hook-sync   # 세션 시작 훅의 외부 쓰기 한계 문구 검사
mise run check:skill-invocation  # 배포 스킬의 명시 호출 설정 검사
mise run verify:test       # verify-mstack 러너 테스트
```

Statechart의 테스트는 `plugins/mstack/skills/statechart/scripts`에서 `npm install --no-package-lock --ignore-scripts`를 한 뒤 `npm test`로 돌린다. Windows 경로는 `statechart-windows` 워크플로가 확인한다.

## 출처와 라이선스

mstack의 규칙·플레이북·원칙·이름으로 요청하는 워크플로·에이전트 프롬프트·보조 스크립트와 `statechart` 스킬은 로렌 탄의 [pstack 0.15.51](https://github.com/cursor/plugins/tree/8bfaf67c1ba86cbbbb066b8ab7e886e6594d093b/pstack)(`8bfaf67`)에서 가져와 mstack이 직접 관리한다. 이후 원본 버전을 따라가지 않는다([ADR-0008](docs/adr/0008-maintain-workflows-natively.md)). 플러그인은 원본 저작권 고지(`Copyright (c) 2026 Lauren Tan`)와 사용 허가 고지가 담긴 MIT 라이선스 전문을 [`plugins/mstack/NOTICE.md`](plugins/mstack/NOTICE.md)에 포함한다. 번들을 두던 시절의 기록은 [pstack 0.15.51 기록](docs/pstack-0.15.51.md)과 [0.4.0 반영 내역](docs/pstack-0.4.0.md)에 남아 있다.
