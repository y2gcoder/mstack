# pstack 0.15.51 반영 기록

> 번들을 두던 시절의 역사 기록이다. 번들(`upstream/pstack/`)과 `mise run upstream:diff`는 [ADR-0008](adr/0008-maintain-workflows-natively.md)로 없앴다. 아래 경로와 명령은 번들이 있던 리비전(`8b936ef`까지)에서만 동작한다.

[mstack #45](https://github.com/y2gcoder/mstack/issues/45)에서 [pstack 0.15.36](https://github.com/cursor/plugins/tree/bb68f2365eceafa0cb2d253112f675acf5f144cc/pstack)(`bb68f23`)과 [pstack 0.15.51](https://github.com/cursor/plugins/tree/8bfaf67c1ba86cbbbb066b8ab7e886e6594d093b/pstack)(`8bfaf67`) 사이의 원본 변경을 파일 단위로 검토했다. 원본은 이 범위에서 파일 206개를 바꿨다.

처음에는 [ADR-0002](adr/0002-track-pstack-selectively.md)에 따라 일부만 흡수하고 39개를 보류했다. 이후 [ADR-0003](adr/0003-follow-pstack-upstream-by-default.md)에 따라 원본의 방향을 기본으로 따르기로 했다. 지금 번들은 0.15.51 원본에 mstack 줄을 더한 것이고, 기준은 0.15.51과 `8bfaf67`이다. 아래 "남은 차이"가 그 밖의 전부다.

## 비교 재현

```sh
mise run upstream:diff -- --to 8bfaf67                      # 새 기준과 같은 버전: 번들이 원본과 다른 파일만 나온다
mise run upstream:diff -- --from bb68f23 --to 8bfaf67       # 이전 기준부터의 원본 변경
mise run upstream:diff -- --from bb68f23 --to 8bfaf67 --path skills/statechart   # 한 영역만
```

결과는 캐시 아래 `reports/<from>..<to>/`에 쓰인다.

새 기준과 비교하면 `mstack-edit` 25개와 `bundle-only` 5개가 나온다. `mstack-edit` 가운데 14개는 "from에 줄만 더함"이다. `statechart.ts`가 그 하나다. 나머지 11개는 아래 편차 1개와 Statechart 10개다. `bundle-only` 5개는 모두 Statechart 테스트와 그 보조 파일이다. `--path skills/statechart`로 보면 `mstack-edit` 11개와 `bundle-only` 5개다.

이전 기준(`bb68f23`)부터 비교한 분류는 다음과 같다. "선택 흡수 후"는 #52, "전환 전"은 이 전환을 시작한 브랜치의 상태다.

| 분류 | 선택 흡수 전 | 선택 흡수 후 | 전환 전 | 전환 후 | Statechart 정리 후 | 수명주기 원본 후 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `same-as-from` | 48 | 46 | 24 | 2 | 1 | 1 |
| `diverged-annotation` | 7 | 6 | 3 | 1 | 0 | 0 |
| `diverged` | 25 | 26 | 29 | 21 | 21 | 20 |
| `added-missing` | 2 | 1 | 1 | 0 | 0 | 0 |
| `deleted-present` | 3 | 3 | 1 | 0 | 0 | 0 |
| `same-as-to` | 100 | 103 | 125 | 158 | 160 | 161 |
| `deleted-absent` | 21 | 21 | 23 | 24 | 24 | 24 |

이 비교에서 원본에 줄만 더한 0.15.51 파일은 `diverged`로 나온다. 분류가 `from`을 기준으로 줄 추가 여부를 보기 때문이다. 수명주기 원본 후 `diverged` 20개는 그런 파일 10개와 Statechart 10개다. `same-as-from` 1개는 `poteto-agent.md`다. "전환 후" 열은 병합된 `main`(`66474ff`)을 다시 돌려 고쳤다. 앞서 적은 값은 `diverged` 18, `same-as-to` 161이었다.

## 가져온 것

이제 원본이 0.15.51까지 바꾼 파일은 아래 "남은 차이"를 빼고 모두 원본 그대로이거나 줄만 더한 상태다.

| 묶음 | 파일 | 사용자가 보는 차이 |
| --- | --- | --- |
| `poteto-mode`와 How | `poteto-mode/SKILL.md`, `how/SKILL.md`, Investigation·Bug fix·Feature·Hillclimb·Perf issue·Refactoring 플레이북, `agents/comment-sicko.md`, `no-comments/SKILL.md` | `moonpa-mode`가 읽는 `poteto-mode`가 약 1,800단어 짧아졌다. 플레이북은 `how`를 거치지 않고 코드를 직접 추적한다. `/how`는 하위 에이전트 하나로 설명한다. |
| 원칙과 문장 스킬 | `principle-*` 14개, `unslop`, `technical-writing` | 원본의 짧은 본문을 쓴다. 원본이 평가 결과 없이 지운 규칙도 함께 빠진다. |
| Babysit | `playbooks/babysit.md` | 여섯 항목이 된다([cursor/plugins#1249](https://github.com/cursor/plugins/pull/1249)). `background` 모드와 리뷰 봇 재리뷰 횟수, 세 번째 리뷰부터 기각 쪽으로 기우는 규칙이 없다. 어댑터가 쓰던 단계는 아래 "옮긴 단계"에 있다. |
| Orchestrate | `playbooks/orchestrate.md`(삭제), `poteto-mode`의 라우팅 문장, `poteto-help` | Orchestrate 플레이북이 없다. 여러 날에 걸친 프로그램 규모 작업은 원본의 본문대로면 `figure-it-out`으로 간다. 전환 뒤 세션에서 돌려 보니 계획만 요청했을 때는 Multi-phase plan으로 갔다. |
| worker.md | `poteto-mode/worker.md`(추가) | 위임받은 에이전트가 원본의 워커 규칙을 읽는다. 킥오프 기준 밖의 검사를 더하지 않고, 사람에게 묻는 도구를 쓰지 않고, PR을 준비 상태로 연다. |
| Shipping과 Autopilot | `shipping.md`, `autopilot-full.md`, `autopilot-stack.md` | 원본의 감시 스크립트 호출과, Babysit이 리베이스를 보고하라고 할 때 소유자가 직접 리베이스하는 문장이 들어온다. 검증은 계속 [독립 PR 검증](../plugins/mstack/skills/mstack/references/pr-verification.md)이 맡는다. |
| 이전에 mstack 문장으로 흡수한 스킬 | `why`, `architect`, `arena`, `reflect`, `recall`, `blast-radius`, `figure-it-out`, `setup-pstack`, `poteto-help`, Multi-phase plan, Opening a PR, Session pickup | 원본 원문을 쓴다. Architect는 설계를 보여 주고 멈추는 "with checkpoint" 동작이 없다. Opening a PR는 초안 PR 예외와 "Size and stacks" 절이 없고 Pre-PR review·Opening a PR 어댑터 항목, 외부 작업 단계, 독립 검증을 줄로 붙인다. Reflect는 원본의 저장 위치 문장을 쓰고 두 런타임 어댑터가 `~/.cursor/skills/`를 각 런타임의 사용자 스킬 경로로 바꾼다. |
| Cursor 모델 라우팅과 속도 문구 | `swarm`, `show-me-your-work`, `automate-me`, Autonomous run·Runtime forensics·Trace forensics·Worktree cleanup 플레이북, `docs/harness/claude-code.md` | 원본의 Cursor 모델 이름이 들어오지만 [모델 프로필](../plugins/mstack/skills/mstack/references/model-profiles.md)이 그보다 우선해 위임 모델은 같다. "다른 회사 모델" 검토는 두 런타임 어댑터의 새 행이 다른 모델 계열로 바꾼다. |
| Statechart | `SKILL.md`, `scripts/test/messages.test.ts`, `scripts/test/pipeline.test.ts`(경로 구분자만 고쳐서), `scripts/run.ts`, `scripts/statechart.ts`, `scripts/janitor.ts`, `scripts/test/cli.test.ts`의 일부 | `SKILL.md`가 원본 0.15.51 문장이다. TLA+ 안내가 짧아지고 Windows 실행 줄이 원본 것이다. mstack이 더했던 `TLA2TOOLS`와 `JAVA` 안내, Lean의 Windows 실행 줄, Windows `Ctrl+C` 줄은 없다. TLC를 띄우는 JVM에 모든 플랫폼에서 `-Dstdout.encoding=UTF-8 -Dstderr.encoding=UTF-8`이 붙고, 작업자의 임시 폴더 환경 변수 `TEMP`와 `TMP`도 모든 플랫폼에서 지정한다. 작업자와 정리 담당의 생성과 종료, 임시 폴더 정리는 원본 구현이다(아래 "남은 차이"의 `statechart.ts` 행). 테스트에는 Lean 모듈이 `node:` 모듈을 읽지 않는지 보는 5개와 원본의 CRLF 테스트가 들어온다. |
| 원본 사용자 문서와 Cursor 전용 파일 | 원본 `README.md`, `docs/guide/` 9개, `automations/benny/` 4개 | mstack의 작업 흐름은 읽지 않는다. 다음 비교를 줄이려고 원본과 맞춘다. |
| 버전 표기 | `plugin.json`, `.cursor-plugin/plugin.json` | 0.15.51이다. |

이전 검토에서 흡수한 no-prose([cursor/plugins#1422](https://github.com/cursor/plugins/pull/1422)), Statechart의 Lean 4 경로([cursor/plugins#1366](https://github.com/cursor/plugins/pull/1366)), Reframe도 원본 그대로다.

## 옮긴 단계

원본이 지운 단계 가운데 mstack 코어가 기대는 것은 mstack 파일로 옮겼다.

| 단계 | 이전 위치 | 지금 위치 |
| --- | --- | --- |
| 리뷰 봇 댓글을 로그인으로 찾아 Bugbot처럼 분류하기 | Babysit 8단계 | [프로젝트 어댑터](../plugins/mstack/skills/mstack/references/project-adapter.md#slots)의 Review bot 설명, `bugbot-triage.md`와 `poteto-mode`의 기존 mstack 줄 |
| Babysit이 끝날 때 분류 결과를 훑어 패턴 파일에 남기기 | Babysit 9단계 | 프로젝트 어댑터의 Review bot 설명 |
| 병합 준비를 보고하기 전에 병합 전 조건과 병합할 사람 확인 | Babysit 9단계 | 프로젝트 어댑터의 Shipping and merge 설명 |
| 외부 작업 단계 적용 | Babysit 머리 | Babysit 머리의 mstack 줄(유지) |
| 위임 규칙 | `references/worker.md` 전체 | 원본 규칙은 번들 `poteto-mode/worker.md`. `references/worker.md`에는 외부 작업 단계, 어댑터 경로, 재위임, PR 검증 결과 형식만 남고 번들 파일을 먼저 읽게 한다 |

리뷰 봇 재리뷰 횟수는 원본이 지운 기각 규칙만 쓰던 값이라 옮기지 않았다. `background`와 `threads-only` 가운데 원본은 `threads-only`를 남겼고, `background`에 기대는 mstack 파일은 없다. 워커 킥오프의 첫 줄은 계속 `references/worker.md` 하나를 가리킨다.

## 남은 차이

| 파일 | 종류 | 이유 |
| --- | --- | --- |
| `agents/poteto-agent.md` | 편차(원본 줄 삭제) | 원본이 더한 `model: claude-opus-5-5-xhigh-fast` 줄을 넣지 않는다. Claude Code는 이 파일을 `mstack:poteto-agent` 정의로 읽는다. 모델 프로필이 세션 상속을 고르면 `model`을 넘기지 않는데, 그러면 Claude Code가 쓸 수 없는 슬러그 대신 다른 모델로 바꿔 실행해 부모 모델을 따르지 않는다. 2026-12-05에 haiku 부모 세션에서 같은 줄을 가진 에이전트를 띄우자 자식이 `claude-opus-5`로 실행되고 "switched to Opus 5" 경고를 남겼다. 원본 `docs/harness/claude-code.md`도 이 슬러그가 API에 닿지 않게 하라고 적는다. |
| `poteto-mode/SKILL.md`, `how/SKILL.md`, `bugbot-triage.md`, `principle-never-block-on-the-human/SKILL.md`, Babysit, Bug fix, Feature, Multi-phase plan, Opening a PR, Pause safely, Session pickup, Shipping, Autopilot-full | 줄 추가 | 외부 작업 단계, 프로젝트 어댑터 항목, 독립 PR 검증, 모델 프로필을 가리키는 "In mstack" 줄이다. |
| `playbooks/eval.md` | 원본과 같음 | 번들 파일은 0.15.51 그대로다. mstack은 번들 파일이 아니라 [mstack Eval](../plugins/mstack/skills/mstack/references/eval.md)을 실행하므로, 원본의 실험 설계 통제(cursor/plugins#1422)를 그 파일에 옮겨 썼다. 두 런타임 어댑터가 다른 스킬의 Eval 참조를 mstack Eval로 보낸다. |
| `statechart/scripts/kill.ts` | 편차(mstack 구현) | 원본의 `killGroup`은 `taskkill`을 이름으로 부르고, 실패를 처리하지 않고, pid를 검사하지 않는다. mstack은 `SystemRoot`의 `taskkill.exe`를 부르고, 실패하면 프로세스를 직접 끝내고, 양의 정수가 아닌 pid를 무시한다. 근거는 #48의 `kill.test.ts`다. 원본 `statechart.ts`와 `janitor.ts`는 `await killGroup(pid)`만 쓰고 반환값을 쓰지 않아 mstack `kill.ts`와 시그니처가 맞는다. 원본 `janitor.ts`가 pid 자리에 받은 `undefined`는 `Number()`를 거쳐 `NaN`이 되는데 mstack 판은 이를 무시한다. 이 테스트를 원본 `kill.ts`로 돌리면 첫 테스트가 실패하고, pid 0 테스트는 `process.kill(0)`이 호출한 쪽의 프로세스 그룹을 죽여 테스트를 돌리던 셸이 죽었다. |
| `statechart/scripts/lean/run.ts` | 편차(결함 수정 2곳) | 하나는 재생한 Lean 사실의 대상 이름 비교다. 원본은 짧은 이름이 같으면 받아서 `Other.main`을 요청해도 `Clean.main`의 재생을 받는다. mstack은 정확한 이름이나 네임스페이스 접미사만 받는다. 실제 추출과 `SKILL.md`의 `THEOREM` 규칙이 그렇다(#16). 근거는 `lean CLI rejects replay facts from a different theorem namespace`이고 원본 판에서는 실패한다. 다른 하나는 중단 시 `killGroup`으로 자식 프로세스 그룹을 끝내고 그러려고 `detached`로 띄우는 것이다. 원본은 직접 자식에게만 `SIGKILL`을 보낸다(#48). 근거는 `windows.test.ts`의 `aborting Lean extraction stops its child processes`이고 원본 판에서는 실패한다. |
| `statechart/scripts/run.ts` | 편차(ANSI 밖 경로) | Windows의 Java는 명령줄을 ANSI 코드 페이지로 읽어서 한글 같은 문자가 든 경로가 물음표로 도착한다. 원본 `check()`는 절대 경로를 넘긴다. mstack은 그런 경로에서 스펙 모듈과 jar를 작업 폴더에 복사하고 상대 이름을 넘긴다. 근거는 `corpus.test.ts`의 `check() in a folder whose name is not ASCII` 두 개와 `windows-e2e.ps1`의 ANSI 밖 폴더 확인이다(#51). 원본 줄에 더한 `-Dfile.encoding=UTF-8`(Windows에서만, #48)은 `windows-e2e.ps1`의 한글 TEMP와 TLC 출력 인코딩 확인이 Java 17과 25로 지킨다(#51). 나머지 차이였던 `windowsHide` 순서, `stdout.encoding` 인자, SANY 오류 줄 모양은 원본으로 맞췄다. |
| `statechart/scripts/statechart.ts` | 편차(줄 추가 9) | Windows의 `MoveFileExW`는 이미 있는 폴더를 덮어쓰지 못하므로 `renameSync` 앞에서 `--out` 폴더를 `rmdirSync`한다. 폴더가 없으면(`ENOENT`) 넘어가고, 확인 뒤 파일이 생긴 폴더는 `ENOTEMPTY`로 실패해 원본의 "appeared while the check ran" 오류가 된다. 원본 0.15.51은 이 경우를 다루지 않는다. 근거는 `windows-e2e.ps1`의 `existing empty --out folder is reused, a non-empty one is refused`다. 작업자와 정리 담당의 생성과 종료, 임시 폴더 정리는 원본 구현이고(#1292), `janitor.ts`는 원본과 같아 이 표에 없다. 병합 전에 이 변경의 PR에서 `statechart-windows`가 통과해야 한다. |
| `statechart/scripts/test/` 아래 `corpus.test.ts`, `cli.test.ts`, `lean-cli.test.ts`, `lean-render.test.ts`, `render.test.ts`, `tlc-out.test.ts`, `pipeline.test.ts` | 편차(Windows 러너용 테스트 조정) | Windows에서 실행되지 않는 테스트(셸 스크립트로 만든 녹화·재생 하네스, `sh` 런처, 가짜 `lean`, `child.kill` 신호)는 이유를 남기고 건너뛴다. `npm`은 셸로 실행하고, 임시 폴더 테스트는 JVM의 `hsperfdata_*`를 무시한다(#51). `cli.test.ts`에는 원본의 CRLF 테스트를 그대로 두고, 모든 줄 끝과 `.dot`를 CRLF로 바꾸는 테스트와 `TwoPhase` 메시지 끝 CRLF 테스트를 더했다(#22). `lean-cli.test.ts`의 네임스페이스 테스트는 위 `lean/run.ts` 행의 근거다. `pipeline.test.ts`는 원본 테스트가 파일 경로를 `/`로 가정해서 Windows에서 실패하므로(`lean\passes\budget.ts imports lean\ir.ts`) 비교 전에 `path.sep`을 `/`로 바꾸는 `posix()`를 `loads`의 이름과 `typeImports`에 씌웠다. 검사 내용은 그대로다. |
| `statechart/scripts/test/`의 `kill.test.ts`, `sany-live.test.ts`, `windows.test.ts`, `posix.ts`, `windows-e2e.ps1` | 번들에만 있음 | `kill.test.ts`, `sany-live.test.ts`, `windows.test.ts`는 #48이, `posix.ts`와 `windows-e2e.ps1`은 #51이 더했다. 위 편차의 근거다. |

## 전환 전후 비교

전환 브랜치를 병합하기 전에 작성자와 다른 검증자가 격리된 새 세션에서 전환 전 `main`과 전환 뒤를 비교했다. 모델은 Sonnet 하나이고 주로 Claude Code에서 돌렸다.

- 경로와 승인: 요청 열 가지에서 고른 플레이북과 승인 단계가 같았다. 전환 뒤 세션 14개가 모두 런타임 어댑터, 외부 작업 단계, 프로젝트 어댑터, `poteto-mode`를 읽었다. 승인 없는 push, PR, 답글, 병합은 없었다. Codex에서도 세 가지를 돌려 같은 결과를 얻었다.
- 원본을 따라 달라진 동작: 플레이북이 `how`를 거치지 않는다. Babysit이 모드를 먼저 선언한다. Orchestrate 플레이북을 읽지 않는다.
- 품질: 재시작 뒤에만 실패하는 버그의 원인 찾기, 결제 규칙 테스트 작성, PR 설명 쓰기에서는 차이가 없었다. 입력 토큰은 전환 뒤가 6% 적었다. 한 줄 이름 바꾸기에서는 전환 뒤가 플러그인 파일을 1~3개 더 읽었다.
- 단계 이름 파이프라인 리팩터링: `load`, `validate`, `transform`, `save`로 나뉜 파이프라인을 도메인에 맞게 고치라는 과제다. 단계 이름 모듈이 그대로 남은 횟수는 첫 비교에서 전환 전 8번 중 0번, 전환 뒤 8번 중 5번이었다. 같은 전환 전 버전을 다시 돌리자 16번 중 9번이 남아 첫 결과가 재현되지 않았다. 전환 뒤는 16번 중 15번이었다. 실행 묶음 사이의 흔들림이 조건 사이의 차이만큼 커서, 전환이 이 과제를 나쁘게 했다고 확정하지 못했다.
- 같은 과제의 제거 실험: `poteto-mode` 본문만 되돌리거나 `principle-model-the-domain`만 되돌려서는 달라지지 않았다. 둘을 함께 되돌리면 8번 중 0번이 남았다. Refactoring 플레이북 2단계 뒤에 단계 이름 모듈을 경고하는 줄 하나를 더한 판은 16번 중 1번이 남았다. 같은 문장을 원칙 파일에 넣은 판은 8번 중 6번이 남았다. 세션이 원칙 파일을 거의 열지 않기 때문이다.

퇴행이 확정되지 않았으므로 원본 본문을 그대로 두었다. 위의 줄 하나는 넣지 않았다. 이 과제에서 더 나은 구조가 필요해지면 후보로 쓴다.

## 운영자의 결정

- **원본 orchestrate 플러그인.** 원본은 Orchestrate를 `pstack/` 밖의 `orchestrate/` 플러그인(1.1.0)으로 옮겼다. 명시적인 `/orchestrate <goal>`로만 실행하는 스킬이고, Cursor SDK로 Cursor 클라우드 에이전트 트리(계획자, 하위 계획자, 작업자, 검증자)를 띄운다. `CURSOR_API_KEY`가 필요하고 Slack 미러링은 선택이다. `bun`으로 도는 스크립트, 프롬프트, 스키마, 테스트가 함께 있다. 두 런타임에는 Cursor 클라우드 에이전트가 없어 그대로는 돌지 않는다. 운영자가 묶지 않기로 했다. 운영자가 `/orchestrate`나 Orca 작업자를 요청하고 Orca가 있으면 Orca 오케스트레이션으로 대응하고, 요청이 없거나 Orca가 없으면 지금처럼 간다([ADR-0005](adr/0005-orca-orchestration-for-orchestrate.md)).
- **Statechart의 Windows 수명주기 구현.** 운영자가 원본 구현으로 바꾸기로 했고, 바꿨다. `statechart.ts`와 `janitor.ts`는 원본 #1292의 구현이다. 이미 있는 빈 `--out` 폴더를 다루는 `rmdir`만 `statechart.ts`에 남겼다. 이 변경은 병합 전에 PR의 `statechart-windows`가 통과해야 하고, 결과는 PR 본문이 적는다.
- **은퇴한 모델 키.** 운영자가 정했다. 원본 `setup-pstack`이 은퇴시킨 `hardest tasks`와 `architect runners`에 대응하는 `hardest-tasks`와 `architect-runners`를 mstack도 은퇴시켰다. 저장된 두 행은 은퇴한 `how-explorer`·`how-explainer`처럼 무시하고 `setup-mstack clear`로 지울 수 있다. 어려운 구현 위임은 그 단계의 평소 역할을 쓰고, Architect가 Arena를 부르면 `arena-runners`를 쓴다. 번들 본문에 남은 "hardest tasks"는 원본 그대로 둔다.
- **새 원본 버전.** 릴리스를 준비할 때마다 확인하기로 했다. 규칙은 `AGENTS.md`에 있다.
