# ADR-0012: moonpa-mode 위임 역할을 moonpa-agent로 부른다

상태: 채택

[ADR-0008](0008-maintain-workflows-natively.md)의 위임 에이전트 이름 결정을 대체한다.

Claude Code를 Orca에서 실행하면 위임 카드에 역할 이름이 표시된다. 사용자가 카드에서 moonpa-mode의 위임을 알아볼 수 있도록 번들 파일과 Claude Code 호출 이름을 각각 `moonpa-agent.md`, `mstack:moonpa-agent`로 맞춘다. Codex는 기존 `mstack-delegate` 역할에 새 경로의 프롬프트를 넘긴다. pstack 출처와 MIT 고지는 [NOTICE](../../plugins/mstack/NOTICE.md)에 둔다.
