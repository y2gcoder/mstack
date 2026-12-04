# ADR-0002: pstack 원본을 추적하고 선택해서 흡수한다

상태: superseded by [ADR-0003](0003-follow-pstack-upstream-by-default.md)

## 맥락

mstack은 pstack 0.15.36 전체를 `plugins/mstack/skills/mstack/upstream/pstack/`에 묶고 그 위에 변경을 얹는다. 원본은 계속 바뀐다. 0.15.36과 0.15.50 사이에만 파일 204개가 바뀌었다. 원본은 Cursor를 전제로 쓰이고, mstack은 Codex와 Claude Code에서 쓰며 외부 작업 단계와 프로젝트 어댑터를 더했다. 원본을 통째로 따라가면 mstack이 더한 문장이 기대는 단계가 사라질 수 있다.

## 결정

원본을 계속 추적하고, 사용자에게 보이는 동작이 좋아지는 변경만 골라 흡수한다.

- 흡수할 때 원문을 고쳐 쓰지 않는다. 필요한 차이는 "In mstack" 문장이나 런타임 어댑터의 대응표로 더한다.
- 흡수한 변경은 출처 PR과 달라지는 동작을 PR 본문에 적고, 두 런타임의 새 세션에서 확인한다.
- 채택하지 않기로 한 변경과 이유는 아래 목록에 더한다.

지금까지 흡수한 것은 sharpen(#23), reflect(#27), why(#29), architect와 arena(#30), Opening a PR(#32), Multi-phase plan(#35), Statechart의 CRLF 처리(#22), 쓰이지 않는 다단계 계획 검사기 삭제, 0.15.51 검토에서 가져온 no-prose와 도움말·Why·benchmark-checklist 정리다.

채택하지 않은 것은 다음과 같다.

- Babysit을 여섯 항목으로 줄인 개정(cursor/plugins#1249). background 모드, 리뷰 봇의 재리뷰 횟수 세기, 마무리 때의 분류 정리가 빠진다. 프로젝트 어댑터의 Review bot 항목과 병합 전 확인이 그 단계에 기대므로 긴 형태를 유지한다.
- Orchestrate 플레이북의 삭제. 원본은 이 플레이북을 `poteto-mode`에서 빼 별도 플러그인으로 옮겼다. mstack은 조정한 사본을 유지한다.
- 원본의 `poteto-mode/worker.md`. mstack은 자체 `references/worker.md`를 쓴다.
- Shipping과 Autopilot의 검증 절차. `references/pr-verification.md`가 대신한다.
- Cursor 모델 라우팅(cursor/plugins#1249, cursor/plugins#1283, cursor/plugins#1284). Opus 우선 기본값, Fable 예외, `-fast` 이름, `setup-pstack`의 역할 정리, `poteto-agent`의 `model:` 고정은 mstack 모델 프로필이 대신한다. `poteto-agent`는 Claude Code가 그대로 읽으므로 Cursor 모델 이름을 넣지 않는다.
- 다른 회사 모델로 하는 검토(`show-me-your-work`). 한 회사의 모델만 쓰는 런타임에서 할 수 없으므로 다른 모델 계열로 검토하는 기존 문장을 유지한다.
- 플레이북의 "fast or standard speed" 삭제. 모델 프로필이 속도 지시보다 우선하므로 동작이 같다.
- 짧아진 Opening a PR에 맞춰 `autopilot-stack`의 "Size and stacks" 참조를 지운 변경. mstack의 Opening a PR에는 그 절이 남아 있다.
- 원본 README와 `docs/guide/`, Benny 자동화. mstack의 작업 흐름이 읽지 않는다.

0.15.51까지의 파일별 결정과 보류 목록은 [pstack 0.15.51 변경 검토 기록](../pstack-0.15.51.md)에 있다.

## 트레이드오프

원본과의 차이가 커질수록 새 버전을 비교하는 비용이 늘어난다. 대신 mstack이 더한 승인 단계와 어댑터가 원본 개정에 휩쓸려 깨지지 않는다.

## 결과

검토하지 않은 원본 변경과 비교 절차는 #45에서 다룬다.
