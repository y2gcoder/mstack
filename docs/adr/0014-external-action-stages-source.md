# ADR-0014 외부 쓰기 기본 단계의 원본

상태: 채택. [#151](https://github.com/y2gcoder/mstack/issues/151)

사용자 전역 지침에서 저장소별 외부 쓰기 기본값을 뺐다. mstack의 기본 단계는 [외부 쓰기 단계표](../../plugins/mstack/skills/mstack/references/external-actions.md)에 둔다. Claude Code 세션 시작 훅과 두 런타임이 쓰는 moonpa-mode는 그 단계표의 요약을 보여 준다. CI는 둘에 단계표의 행이 빠짐없이 있는지 검사한다.

저장소 지침을 편집할 수 있으면 위임을 그 지침에 둔다. 편집할 수 없는 저장소에서는 운영자가 승인한 위임을 어댑터의 Approval stages에 기록할 수 있다. 어댑터는 상위 지침보다 엄격한 조건도 둘 수 있다. [ADR-0011](0011-authority-in-repository-instructions.md)의 범위를 따른다.

[ADR-0007](0007-routine-ticket-and-team-chat-updates.md)의 티켓 갱신과 팀 채팅 기본값은 운영자가 회사 저장소까지 포함한 적용 범위를 결정할 때 다시 검토한다. 이 변경은 단계표와 요약의 적용 범위를 맞춘다.
