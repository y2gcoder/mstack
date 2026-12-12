# mstack 사용 가이드

mstack은 Codex와 Claude Code에서 요청을 작업 절차에 연결합니다. `moonpa-mode`에 목표와 확인할 결과를 주면 작업에 맞는 플레이북을 고르고, 저장소의 실행·검증 절차를 적용합니다.

1. [설치와 첫 요청](01-getting-started.md)에서 플러그인이 로드됐는지 확인합니다.
2. [작업에 맞는 플레이북 고르기](02-moonpa-mode.md)에서 코드 조사, 버그 수정, 기능 개발을 요청하는 방법을 봅니다.
3. [원칙 이름으로 방향 잡기](03-principles.md)에서 작업 중 판단을 짧게 교정합니다.
4. [검증하고 PR 올리기](04-verify-and-ship.md)에서 실제 사용자 경로를 실행하고 증거를 남깁니다.
5. [긴 작업 맡기기](05-long-running-work.md)에서 완료 조건, 권한, 멈출 조건을 정합니다.
6. [프로젝트에 맞추기](06-customize.md)에서 저장소의 도구를 연결하고 반복되는 실수를 줄입니다.

어떤 명령을 쓸지 궁금하면 Codex에서 `$mstack:help`를 선택하거나 Claude Code에서 `/mstack:help`를 실행하세요.

가이드의 구성은 [pstack 사용 가이드](https://github.com/cursor/plugins/tree/main/pstack/docs/guide)를 참고했습니다. 명령과 예시는 mstack의 동작에 맞췄습니다.
