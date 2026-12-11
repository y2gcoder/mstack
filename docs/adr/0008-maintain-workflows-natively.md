# ADR-0008: 가져온 워크플로를 mstack이 직접 관리한다

상태: 채택. 위임 에이전트의 호출 이름은 [ADR-0012](0012-moonpa-agent-name.md)로 대체한다.

[ADR-0003](0003-follow-pstack-upstream-by-default.md)을 대체한다.

## 맥락

ADR-0003은 pstack 0.15.51 전체 사본을 `plugins/mstack/skills/mstack/upstream/pstack/`에 두고 실행 때 그 안의 스킬, 플레이북, 스크립트를 읽게 했다. 그 결과 mstack의 동작이 사본과 원본 버전에 묶였다. `moonpa-mode`와 모든 어댑터가 Cursor 용어로 쓰인 원본 문장을 런타임마다 번역해야 했고, `scripts/upstream_diff.py`와 기준 커밋 파일, 릴리스마다 원본과 비교하는 의무가 따라왔다. 사본 648개 가운데 503개는 Statechart였고, Cursor 전용 문서와 자동화도 그대로 실려 있었다.

운영자는 mstack이 지금 제공하는 동작을 mstack 파일로 직접 유지하고, 원본은 개별 개선을 가져올 때 참고하는 자료로만 두기로 했다.

## 결정

번들을 지우고 필요한 자산을 mstack 소유의 네이티브 파일로 옮긴다. 경로만 바꾼 이름 변경은 아니며, 공개 진입점에서 따라가는 파일만 옮기고 Cursor 어휘는 어댑터의 Cursor 번역 행이 아니라 본문에서 중립 용어로 바꿨다.

- 공개 스킬 `how`, `in-your-own-words`, `interrogate`, `sharpen`, `reflect`, `reframe`, `create-verification-skill`, `create-formal-verification-skill`은 래퍼 대신 본문을 `SKILL.md`에 담는다. `statechart`는 스크립트, 테스트, 참고 문서와 함께 `skills/statechart/`로 옮긴다.
- `poteto-mode`의 활성 규칙은 `references/engineering-rules.md`가, 워커 규칙은 `references/worker.md`가 담는다. `moonpa-mode`는 이 파일을 읽는다.
- 플레이북은 `skills/mstack/playbooks/`, 원칙 24개는 `principles/`, 이름으로 요청하는 워크플로 23개는 `workflows/`, `watch-pr`와 `worktree-audit.sh`는 `scripts/tools/`, 에이전트 프롬프트는 `agents/`에 둔다. 도움말의 워크플로 목록과 프롬프트 안내는 `references/workflows.md`, `prompting.md`, `recipes.md`로 옮겼다.
- 호출 이름(`mstack:moonpa-mode` 같은 공개 스킬, `mstack:poteto-agent`, `mstack:comment-sicko`, Codex의 `mstack-delegate`)과 `mstack/models.conf`의 키, 프로젝트 어댑터 슬롯, 외부 작업 단계는 바꾸지 않는다.
- 원본의 출처와 MIT 저작권·허가 고지는 `plugins/mstack/NOTICE.md`에 전문과 함께 유지한다.

제외한 것은 다음과 같다.

| 제외 | 이유 |
| --- | --- |
| `skills/make-bot-ui`, `automations/benny` | Cursor Automations에서만 돈다. 두 어댑터가 이미 사용 불가로 적었다. |
| `docs/guide/`와 이미지, 원본 `README.md`, `assets/`, `.cursor-plugin/`, 원본 `plugin.json`, `.gitignore` | Cursor 설치와 사용 안내다. mstack의 안내는 `README.md`와 `docs/setup-guide.md`가 맡는다. |
| `skills/setup-pstack` | `setup-mstack`이 대체해 왔다. `models.conf` 형식이 다르다. |
| `skills/poteto-help` | `help`와 `references/workflows.md`가 대체한다. |
| `skills/poteto-mode`, `docs/harness/claude-code.md` | 본문은 엔지니어링 규칙과 두 어댑터로 옮겼다. Cursor 모델 슬러그, 모델 규칙 파일, Cursor 전용 기능 번역은 mstack의 모델 프로필이 이미 앞섰으므로 가져오지 않았다. |
| `playbooks/eval.md` | mstack은 `references/eval.md`를 실행해 왔다. |

## 트레이드오프

원본의 개선이 자동으로 들어오지 않는다. 대신 번들을 읽고 번역하는 어댑터 행, 릴리스마다의 비교, 원본 문장과 mstack 줄의 구분이 없어지고, 규칙을 고칠 때 원본 호환을 따지지 않아도 된다. 원본의 새 변경은 개선 하나의 근거로 읽고, 가져올 때 그 PR이 이유와 출처를 적는다.

## 결과

- `mise run upstream:diff`, `scripts/upstream_diff.py`, `scripts/upstream-base.json`을 없앴다. `upstream:test`는 `scripts:test`가 되어 검사·보고 스크립트의 테스트만 돌린다.
- `AGENTS.md`의 릴리스마다 원본 비교 의무를 지웠다.
- `verify-mstack`은 번들이 있던 이전 리비전과 없는 리비전을 같은 사례로 비교한다. 리비전마다 `sharpen`과 `reflect`의 본문이 있는 경로를 찾아 읽기 증거를 확인한다.
- Claude Code는 매니페스트 버전이 같으면 기존 캐시를 유지한다([설치 가이드](../setup-guide.md)). 이 변경은 두 매니페스트를 0.17.0으로 올려 v0.16.0에서의 업데이트를 새 파일로 확인할 수 있게 한다. 릴리스는 따로 정한다.
- [pstack 0.15.51 기록](../pstack-0.15.51.md)과 [pstack 0.4.0 기록](../pstack-0.4.0.md)은 번들 시절의 역사 기록으로 남긴다.
- `.github/workflows/statechart-windows.yml`의 경로를 `plugins/mstack/skills/statechart`로 바꿨다. 워크플로 변경은 운영자가 병합한다.
