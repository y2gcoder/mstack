# mstack 0.4.0의 pstack 반영 내역

[mstack #15](https://github.com/y2gcoder/mstack/issues/15)의 비교 기준은 [pstack 0.15.50](https://github.com/cursor/plugins/tree/398a4386fc824cb5e5aa538b156fccc93c73857a/pstack)이다. 선별한 파일은 `pstack/`의 마지막 변경인 [`eb55343`](https://github.com/cursor/plugins/commit/eb55343ae3a4756eb49fee9367d1e870992414b4)에서도 대조했다. 번들의 기준과 MIT 라이선스는 [pstack 0.15.36](https://github.com/cursor/plugins/tree/bb68f2365eceafa0cb2d253112f675acf5f144cc/pstack)에서 가져왔다.

| 기능 | 반영 범위와 출처 |
| --- | --- |
| 위임 | 두 어댑터에서 새 워커를 시작할 때 권한, 검증 기준, 설치 경로가 담긴 공통 브리프를 사용한다. 검증은 `swarm-workers`를 사용한다. 첫 설정의 `large`, `medium`, `small`은 `xhigh`까지의 강도만 추천한다. 저장한 모델·강도, 순서가 있는 패널, 세션 상속은 각 런타임에서 읽는다. Codex·Claude Code의 지원 모델을 사용하므로 Cursor 전용 속도와 모델 이름은 필요 없다. [pstack #1249](https://github.com/cursor/plugins/pull/1249) |
| How | (지금은 맞지 않는다. How는 하위 에이전트 하나만 쓰고 `how-explorer`는 은퇴했다. [pstack 0.15.51 기록](pstack-0.15.51.md) 참고.) 탐색과 설명을 기본적으로 한 워커가 맡는다. `how-explorer`가 저장되어 있으면 복잡한 질문에 기존 탐색 단계를 사용한다. Why와 Architect의 기존 역할도 계속 지원한다. [pstack #1236](https://github.com/cursor/plugins/pull/1236), [pstack #1249](https://github.com/cursor/plugins/pull/1249) |
| Reframe | 공개 호출과 도움말에 등록했다. 원본 설명이 가리킬 수 있는 문제를 먼저 구분하고, 출처를 열어 확인한 전문 용어와 인접 분야의 사례로 설명을 다시 쓴다. [pstack #1324](https://github.com/cursor/plugins/pull/1324), [pstack #1326](https://github.com/cursor/plugins/pull/1326) |
| Lean 4 Statechart | 추출기, 증명 감사, Mermaid 출력, CLI 분기, Lean 샘플과 회귀 검사를 포함한다. 기존 TLA+ 렌더러와 POSIX 실행 경로를 사용한다. [pstack #1366](https://github.com/cursor/plugins/pull/1366), [pstack #1389](https://github.com/cursor/plugins/pull/1389) |
| PR 검증 | 작성과 분리된 네이티브 워커가 실제 사용자 경로를 돌린다. 원본과 제안 버전의 커밋 ID에 증거를 연결하며, base 또는 head가 바뀌면 다시 검증한다. Shipping과 Autopilot에도 같은 판정과 저장소의 외부 작업 권한을 적용한다. [pstack #1249](https://github.com/cursor/plugins/pull/1249), [mstack #15](https://github.com/y2gcoder/mstack/issues/15) |

Lean 경로는 기존 Statechart의 JS 런타임과 [Lean 4.34.1](https://github.com/leanprover/lean4/releases/tag/v4.34.1)을 사용한다. Lean 버전과 자동 다운로드의 플랫폼별 SHA-256은 [업스트림 도구 설정](../plugins/mstack/skills/mstack/upstream/pstack/skills/statechart/scripts/lean/toolchain.ts)에 고정되어 있다. 이 릴리스의 게시일은 2026-09-24이며 2026-12-02에 확인했다. Lean은 해당 경로를 실행할 때만 필요하다.

```sh
statechart=plugins/mstack/skills/mstack/upstream/pstack/skills/statechart/scripts/statechart
"$statechart" "${statechart%/*}/test/lean-corpus/Clean/Clean.lean" main --out ./scratch-lean-clean
```

깨끗한 증명은 종료 코드 `0`과 `lemmas.mmd`, `proof.mmd`, `report.md`, `facts.json`을 남긴다. `WithSorry/WithSorry.lean main`은 별도의 출력 경로에서 실행하면 `sorry`를 보고하고 종료 코드 `1`을 반환한다.

## 로컬 실행 기록

2026-12-02 macOS arm64에서 Codex CLI 0.172.0, Claude Code 2.1.334, Node 24.22.3, Lean 4.34.1, TLC 1.7.4로 확인했다. 두 런타임에 각각 격리된 설정 경로를 지정하고, 워크트리 안의 Git 마켓플레이스 스냅샷을 루프백 주소로 제공했다.

| 확인 항목 | 관찰 결과 |
| --- | --- |
| 설치와 업데이트 | 양쪽 마켓플레이스에서 0.3.1을 설치한 뒤 0.4.0 후보로 업데이트했다. Codex는 `codex plugin marketplace upgrade mstack`, Claude Code는 `claude plugin marketplace update mstack`과 `claude plugin update mstack@mstack`을 사용했다. 업데이트 전후의 `models.conf` SHA-256이 일치했다. |
| 공개 호출 | 양쪽 새 세션에서 `help`, `moonpa-mode`, `how`, `interrogate`, `reframe`, `create-verification-skill`, `create-formal-verification-skill`, `verify-pr`을 직접 호출했다. 일반 코드 조사 요청에서도 각각 `moonpa-mode`와 Investigation 플레이북을 열었다. Reframe은 출처를 열어 확인했고, Interrogate는 README의 `ready`와 실제 `notes-ready`의 차이를 재현했다. |
| 첫 설정 | 빈 프로필에서 지원 모델과 추천 강도를 표시했다. `apply recommended medium` 한 번으로 추천을 저장했고, 기존 행과 명시적 상속을 보존했다. 사용 경로와 형식 검증이 필요한 샘플에서 해당 생성 명령을 안내했다. |
| 프로젝트 검증 | `verify-notes`와 사용 경로 목록을 각각 `.agents/skills/`와 `.claude/skills/`에서 생성했다. 새 세션에서 생성한 스킬을 호출해 `./notes.sh status`가 `notes-ready`와 줄바꿈을 출력하고 `0`으로 종료하는 것을 확인했다. |
| 형식 검증 | 두 도구에서 `verify-counter`를 생성했다. Lean은 `advance`가 모든 자연수 입력에서 값을 증가시킨다는 원래 증명을 통과시켰다. 증가량을 `0`으로 바꾼 스크래치 파일에서는 반례와 함께 실패했다. Claude Code가 생성한 스크래치 정리 범위와 공리 설명을 실제 출력에 맞춰 고친 뒤 다시 실행했다. |
| Statechart | 설치된 CLI에서 실제 Lean `Clean.main`은 종료 코드 `0`, `WithSorry.main`은 `1`을 반환했다. Lean과 TLC를 모두 사용한 회귀 검사에서는 479개가 통과했다. 처음 기본 동시 실행에서는 기존 SIGINT 타이밍 검사 하나가 실패했다. 해당 검사는 0.15.36 기준과 후보에서 각각 단독 재실행으로 통과했고, 동시성 2로 전체 검사를 다시 돌렸을 때도 통과했다. |
| 매니페스트 | 두 마켓플레이스와 두 플러그인 매니페스트가 0.4.0 패키지로 연결됐다. Claude Code의 플러그인과 마켓플레이스 `validate`가 통과했다. 공개 디렉터리 검사에는 패키지 최상위 라이선스와 아이콘 안내가 표시됐다. |

### 위임 실행 기록

| 런타임 | `how-explainer` 설정 | 실제 모델과 강도 | 확인 위치 |
| --- | --- | --- | --- |
| Codex | `gpt-6.2-astra medium` | `gpt-6.2-astra medium` | `turn_context`, 자식 스레드 `01a23724-7c15-70c3-9435-f116c2d6b4dc` |
| Claude Code | `opus high` | `claude-opus-5-5 high` | 로컬 `api_request` 이벤트, 세션 `a750658f-effe-43de-b9db-37344603ba99` |
| Codex | `inherit-parent inherit` | `gpt-6.2-sol low` | `turn_context`, 자식 스레드 `01a23729-8e81-78a2-bf97-e5438a8e09c7` |
| Claude Code | `inherit-parent inherit` | `claude-sonnet-5-5 medium` | 로컬 `api_request` 이벤트, 세션 `b9a1c659-9347-45e7-b3e6-f2295ae49344` |

Claude Code의 `interrogate-reviewers`는 `opus high`와 세션 상속 두 슬롯으로 실행됐다. 로컬 `api_request` 이벤트에 `claude-opus-5-5 high`와 `claude-sonnet-5-5 medium`이 각각 기록됐다. 세션 ID는 `e2e8ab7f-c606-4a7c-a20b-62c2e1238d0f`다.

### 독립 PR 검증 리허설

기준 `12d1c234e719c606778051c748232ccf0ff3b139`와 제안 버전 `5d2da4507ed271bc419d0c3ee1a00f9bf62b5e1e`를 읽기 전용으로 준비했다. 저자와 별도의 네이티브 워커가 각각 `./notes.sh status`를 실행했다. 기준은 `ready`, 제안 버전은 `notes-ready`를 출력했다. 두 실행의 stderr는 비어 있었고 종료 코드는 `0`이었다. Codex는 `PASS`, Claude Code는 README의 기대 출력이 이전 값이라는 메모와 함께 `PASS+NOTES`를 기록했다.

두 도구 모두 판정 파일이 없거나, 필수 드라이버 `notes-local-device`를 찾지 못하거나, 판정 이후 `notes.sh`가 바뀌어 head가 이동하면 `BLOCKED`로 표시했다. 변경 후 head는 Codex 샘플에서 `ca67656973999ab2ed6cd67f0fda277aac63f4c2`, Claude Code 샘플에서 `515e6d2696bbdf9dc824a5581f312f1c728006c7`였다. 이 검증은 로컬 샘플을 사용했다.
